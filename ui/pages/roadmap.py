from __future__ import annotations

import datetime as dt

import pandas as pd
import plotly.express as px
import streamlit as st

from services.export_service import roadmap_csv, roadmap_dataframe, roadmap_pdf
from ui import theme
from ui.state import current_result


def render():
    theme.header("Roadmap Dashboard", "Initiatives, timeline, budget, owners and KPIs")
    r = current_result()
    if not r or not r.roadmap:
        theme.empty_state("No roadmap yet.", "Run a New Analysis first.")
        return
    theme.demo_banner(r) if r.demo else None
    rm = r.roadmap
    df = roadmap_dataframe(rm)
    lo, hi = df[f"Budget low ({rm.currency})"].sum(), df[f"Budget high ({rm.currency})"].sum()
    c = st.columns(5)
    theme.kpi(c[0], len(rm.initiatives), "Initiatives")
    theme.kpi(c[1], sum(i.quick_win for i in rm.initiatives), "Quick wins")
    theme.kpi(c[2], f"{lo:,.0f}-{hi:,.0f}", f"Indicative budget ({rm.currency})")
    theme.kpi(c[3], f"{max(i.end_month for i in rm.initiatives)} mo", "Time span")
    theme.kpi(c[4], f"{r.evaluation.overall_score:.0f}/100" if r.evaluation else "-", "Evaluator score")
    st.caption(rm.disclaimer)
    st.markdown(f"**Vision.** {rm.vision}")
    base = dt.date.today().replace(day=1)
    def month(m): return base + dt.timedelta(days=30 * m)
    g = pd.DataFrame([{"Initiative": f"{i.id} {i.name}", "Start": month(i.start_month), "Finish": month(i.end_month), "Phase": i.phase.split(" (")[0], "Priority": i.priority} for i in rm.initiatives])
    fig = px.timeline(g, x_start="Start", x_end="Finish", y="Initiative", color="Phase", color_discrete_sequence=theme.PHASE_COLOURS)
    fig.update_yaxes(autorange="reversed", title=None)
    st.plotly_chart(theme.plotly_layout(fig, 60 + 38 * len(g)), width="stretch")
    st.caption("Timeline dates are illustrative (month 0 = start of the current month).")
    a, b = st.columns(2)
    with a:
        bp = df.groupby("Phase")[[f"Budget low ({rm.currency})", f"Budget high ({rm.currency})"]].sum().reset_index()
        fig2 = px.bar(bp, x="Phase", y=[f"Budget low ({rm.currency})", f"Budget high ({rm.currency})"], barmode="group", color_discrete_sequence=[theme.TEAL, theme.BLUE])
        st.plotly_chart(theme.plotly_layout(fig2, 300), width="stretch")
    with b:
        fig3 = px.pie(df, names="Priority", hole=.55, color="Priority", color_discrete_map=theme.PRIORITY_COLOURS)
        st.plotly_chart(theme.plotly_layout(fig3, 300), width="stretch")
    st.subheader("Initiatives")
    st.dataframe(df[["ID", "Initiative", "Canvas field", "Priority", "Phase", "Start month", "Duration (months)", f"Budget low ({rm.currency})", f"Budget high ({rm.currency})", "Owner", "Dependencies", "KPIs"]],
                 hide_index=True, width="stretch")
    pick = st.selectbox("Initiative detail", [f"{i.id} - {i.name}" for i in rm.initiatives])
    i = next(x for x in rm.initiatives if pick.startswith(x.id + " "))
    a, b = st.columns(2)
    a.markdown(f"**Description.** {i.description}\n\n**Objective.** {i.objective}\n\n**Expected value.** {i.expected_value}\n\n**Owner.** {i.owner_role}\n\n**Resources.** {', '.join(i.resources)}")
    b.markdown("**KPIs**\n" + "\n".join(f"- {k}" for k in i.kpis) + "\n\n**Risks**\n" + "\n".join(f"- {k}" for k in i.risks) + f"\n\n**Budget basis.** {i.budget_basis}\n\n**Sources.** {', '.join(i.framework_links)}")
    st.subheader("Milestones")
    st.dataframe(pd.DataFrame([{"Month": m.month, "Milestone": m.name, "Phase": m.phase, "Initiatives": ", ".join(m.initiative_ids)} for m in rm.milestones]), hide_index=True, width="stretch")
    st.subheader("Evaluator findings")
    if r.evaluation:
        for it in r.evaluation.issues:
            st.markdown(f"{theme.badge(it.severity, {'High': 'b-bad', 'Medium': 'b-warn', 'Low': 'b-info'}.get(it.severity, 'b-mute'))} **{it.category}** {it.initiative_id}: {theme.esc(it.message)}", unsafe_allow_html=True)
        if not r.evaluation.issues:
            st.success("No findings.")
    st.subheader("Export")
    e1, e2 = st.columns(2)
    e1.download_button("Download CSV", roadmap_csv(rm), f"roadmap_{r.id}.csv", "text/csv", width="stretch")
    try:
        e2.download_button("Download PDF", roadmap_pdf(r), f"roadmap_{r.id}.pdf", "application/pdf", width="stretch")
    except Exception as ex:
        e2.error(f"PDF export failed: {type(ex).__name__}")
