from __future__ import annotations

import pandas as pd
import streamlit as st

from llm.router import MODES, route
from llm.types import TaskProfile
from ui import theme
from utils.security import mask_key
from ui.state import get_service


def render():
    svc = get_service()
    s = svc.s
    theme.header("Model Management", "Providers, models, routing policy and fallback behaviour (API keys are never displayed)")
    avail = svc.mm.available_ids()
    st.subheader("Providers")
    rows = [{"Provider": "Gemini", "Key (GEMINI_API_KEY)": mask_key(s.gemini_api_key), "Role": "economy + strong tiers"},
            {"Provider": "Groq", "Key (GROQ_API_KEY)": mask_key(s.groq_api_key), "Role": "economy + strong tiers"},
            {"Provider": "Ollama", "Key (GEMINI_API_KEY)": "n/a (local)", "Role": "local tier"}]
    rows[2] = {"Provider": "Ollama", "Key (GROQ_API_KEY)": "n/a (local)", "Role": "local tier"}
    st.dataframe(pd.DataFrame([{"Provider": r["Provider"], "Credential": list(r.values())[1], "Role": r["Role"]} for r in rows]), hide_index=True, width="stretch")
    if st.button("Run provider health checks"):
        st.dataframe(pd.DataFrame(svc.mm.health()), hide_index=True, width="stretch")
        st.caption("Health checks list models / ping the server; they do not consume generation quota.")
    st.subheader("Model catalogue")
    st.dataframe(pd.DataFrame([{"Model": m.model, "Provider": m.provider, "Tier": m.tier, "Family": m.family, "Quality (assumed)": m.quality, "Latency (assumed)": m.latency,
                                "Available": m.id in avail, "Cost note": m.cost_note} for m in svc.mm.catalogue]), hide_index=True, width="stretch")
    n_fam = svc.mm.distinct_families()
    (st.success if n_fam >= 2 else st.warning)(f"{n_fam} distinct model families available. At least 2 are required for genuine multi-LLM routing."
                                                + ("" if n_fam >= 2 else " Add a second provider key (e.g. both Gemini and Groq) or start Ollama."))
    st.caption("Quality/latency values are configurable assumptions in config/model_config.py, not benchmarks. Free-tier models and quotas can change at any time.")
    st.subheader("Routing preview")
    mode = st.radio("Mode", MODES, index=1, horizontal=True)
    tasks = [("Planner", "extraction", 2, 2), ("Canvas Analysis", "analysis", 3, 3), ("Strategist", "strategy", 4, 4), ("Roadmap draft", "generation", 3, 2),
             ("Roadmap refinement", "refinement", 5, 5), ("Evaluator", "evaluation", 3, 3)]
    out = []
    for a, t, cx, cr in tasks:
        try:
            d = route(TaskProfile(a, t, cx, cr), svc.mm.catalogue, avail, mode, simulated=not avail)
            out.append({"Agent": a, "Task": t, "Complexity": cx, "Criticality": cr, "Chosen": d.chosen.model, "Fallbacks": ", ".join(m.model for m in d.fallbacks[:2]), "Simulated": d.simulated})
        except RuntimeError as e:
            out.append({"Agent": a, "Task": t, "Chosen": str(e)})
    st.dataframe(pd.DataFrame(out), hide_index=True, width="stretch")
    st.subheader("Fallback policy")
    st.markdown(f"- Transient errors (rate limit, timeout, 5xx) are retried up to **{s.max_retries}** times with exponential backoff (honouring Retry-After, capped at 20 s).\n"
                "- Authentication, quota-exhausted or model-not-found errors disable that model for the session and move to the next model in the ranked chain.\n"
                "- If all models fail, the agent falls back to rule-based output and the run is flagged 'degraded'.")
