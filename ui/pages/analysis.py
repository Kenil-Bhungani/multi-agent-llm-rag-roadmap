from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from schemas.models import CANVAS_FIELDS
from ui import theme
from ui.state import current_result

MAT = {"Unknown": 0, "Low": 1, "Medium": 2, "High": 3}


def render():
    theme.header("Digital Transformation Analysis", "Why / What / How (Wade, 2015), Canvas fields (Peter, 2018), pillars, value and pitfalls (Elia et al., 2024)")
    r = current_result()
    if not r or not r.strategy:
        theme.empty_state("No analysis available.", "Run a New Analysis first.")
        return
    theme.demo_banner(r) if r.demo else None
    c, s = r.case, r.strategy
    t1, t2, t3, t4 = st.tabs(["Why / What / How", "Canvas (7 fields)", "Pillars, value, pitfalls", "Risks"])
    with t1:
        st.markdown(f"**Strategic purpose.** {s.strategic_purpose}")
        a, b, d = st.columns(3)
        with a: theme.card("WHY transform?", "<br>".join(f"<b>{theme.esc(x.driver)}</b><br><span class='sub'>{theme.esc(x.evidence)}</span>" for x in c.why_drivers) or "not stated")
        with b: theme.card("WHAT to transform?", theme.esc(s.what) + "<br><span class='sub'>" + theme.esc(", ".join(c.what_candidates)) + "</span>")
        with d: theme.card("HOW to transform?", theme.esc(s.how) + "<br><span class='sub'>" + theme.esc(s.trajectory) + "</span>")
        st.markdown("**Missing information (not invented):** " + (", ".join(c.missing_information) or "none flagged"))
    with t2:
        fields = r.canvas.fields
        fig = go.Figure(go.Scatterpolar(r=[MAT.get(f.maturity, 0) for f in fields] + [MAT.get(fields[0].maturity, 0)],
                                        theta=[f.field for f in fields] + [fields[0].field], fill="toself", line_color=theme.TEAL))
        fig.update_layout(polar=dict(radialaxis=dict(range=[0, 3], tickvals=[0, 1, 2, 3], ticktext=["Unknown", "Low", "Medium", "High"])), showlegend=False)
        st.plotly_chart(theme.plotly_layout(fig, 360), width="stretch")
        for f in fields:
            with st.expander(f"{f.field}  -  maturity: {f.maturity}  ({f.basis})"):
                st.markdown(f"**Current state:** {f.current_state}")
                st.markdown("**Gaps:** " + "; ".join(f.gaps))
                st.markdown("**Opportunities:** " + "; ".join(f.opportunities))
                st.caption("Framework source: " + (", ".join(f.sources) or "-"))
    with t3:
        a, b = st.columns(2)
        with a:
            theme.card("Operational pillars", "".join(f"<p><b>{k}.</b> {theme.esc(v)}</p>" for k, v in [("Process", s.process), ("People", s.people), ("Platform", s.platform), ("Partners", s.partners), ("Project", s.project)]))
        with b:
            theme.card("Expected value and pitfalls", "".join(f"<p><b>{k}.</b> {theme.esc(v)}</p>" for k, v in [("Product", s.product_value), ("Performance", s.performance_value), ("Planet", s.planet_value), ("Protection", s.protection), ("Privacy", s.privacy)]))
    with t4:
        for k in s.risks:
            st.markdown(f"{theme.badge(k.severity, {'High': 'b-bad', 'Medium': 'b-warn', 'Low': 'b-info'}.get(k.severity, 'b-mute'))} **{k.risk}** ({k.category})<br><span class='sub'>Mitigation: {theme.esc(k.mitigation)}</span>", unsafe_allow_html=True)
