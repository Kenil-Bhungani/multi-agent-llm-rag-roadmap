from __future__ import annotations

import pandas as pd
import streamlit as st

from ui import theme
from ui.state import current_result


def render():
    theme.header("Agent Workspace", "Role, routing, timing and output of every agent")
    r = current_result()
    if not r:
        theme.empty_state("No run yet.", "Start a New Analysis.")
        return
    theme.demo_banner(r) if r.demo else None
    for t in r.traces:
        with st.expander(f"{t.agent}  -  {t.status}  -  {t.duration_s:.2f}s", expanded=False):
            st.markdown(theme.badge(t.status) + theme.badge(t.call_status or "none") + (theme.badge(t.tier, "b-info") if t.tier else ""), unsafe_allow_html=True)
            st.markdown(f"**Role:** {t.role}")
            c1, c2 = st.columns(2)
            c1.markdown(f"**Input:** {t.input_summary or '-'}")
            c2.markdown(f"**Output:** {t.output_summary or '-'}")
            st.markdown(f"**Model:** {t.model or '-'} ({t.provider or '-'})  |  **LLM calls:** {t.llm_calls}")
            if t.route_reason:
                st.markdown(f"**Why this model:** {t.route_reason}")
            if t.note:
                st.info(t.note)
            if t.error:
                st.error(t.error)
    st.subheader("Model calls")
    if r.calls:
        df = pd.DataFrame(r.calls)[["agent", "task", "model", "provider", "tier", "status", "latency_s", "prompt_tokens", "completion_tokens", "simulated_routing"]]
        st.dataframe(df, hide_index=True, width="stretch")
        st.caption("Routing is *simulated* in demo mode: the table shows which model the router would choose; no model was called.") if r.demo else None
    for w in r.warnings:
        st.warning(w)
