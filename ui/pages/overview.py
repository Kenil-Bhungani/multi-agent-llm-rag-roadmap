from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from ui import theme
from ui.state import current_result, get_service


def render():
    svc = get_service()
    theme.header("Overview", "Multi-agent, multi-LLM RAG system for digital transformation roadmaps")
    if svc.mm.effective_demo():
        theme.demo_banner()
    hist = svc.history.list()
    st_idx = svc.retriever.status()
    c = st.columns(4)
    theme.kpi(c[0], len(hist), "Analyses run")
    theme.kpi(c[1], f"{len(svc.mm.available_ids())}/{len(svc.mm.catalogue)}", "Live models available")
    theme.kpi(c[2], st_idx.get("chunks") or 0, "Indexed passages")
    theme.kpi(c[3], hist[0]["score"] if hist and hist[0]["score"] is not None else "-", "Last evaluator score")
    st.write("")
    a, b = st.columns([3, 2])
    with a:
        st.subheader("Recent roadmaps")
        if hist:
            df = pd.DataFrame(hist)[["created_at", "company", "mode", "demo", "initiatives", "score", "seconds"]]
            df.columns = ["Created", "Company", "Mode", "Demo", "Initiatives", "Score", "Seconds"]
            st.dataframe(df.head(8), hide_index=True, width="stretch")
        else:
            theme.empty_state("No analysis yet.", "Open 'New Analysis' and use the example case to see the pipeline.")
    with b:
        st.subheader("Knowledge base")
        emb = st_idx.get("embedder") or "-"
        sem = "semantic" if st_idx.get("semantic_embeddings") else "lexical fallback"
        body = (f"{theme.badge('ready' if st_idx['ready'] else 'not built', 'b-ok' if st_idx['ready'] else 'b-bad')}"
                f"{theme.badge('loaded from disk' if st_idx['loaded_from_disk'] else 'built this session', 'b-info')}"
                f"<p class='sub'>Embedder: {theme.esc(emb)} ({sem})<br>Store: {theme.esc(st_idx.get('backend'))} - built {theme.esc(st_idx.get('built_at'))}<br>"
                f"Documents: {len(st_idx.get('documents') or [])}</p>")
        theme.card("Vector database", body)
    r = current_result()
    st.subheader("Agent status")
    if r:
        cols = st.columns(6)
        for col, t in zip(cols, r.traces):
            col.markdown(f'<div class="card"><h4>{theme.esc(t.agent)}</h4>{theme.badge(t.status)}<div class="sub">{t.duration_s:.2f}s</div></div>', unsafe_allow_html=True)
    else:
        theme.empty_state("Agents are idle.", "Statuses appear after the first analysis.")
    st.subheader("Optimization dashboard")
    if r:
        s = r.summary
        m = st.columns(5)
        theme.kpi(m[0], s.get("live_llm_calls", 0), "Live LLM calls")
        theme.kpi(m[1], s.get("demo_calls", 0), "Demo (rule-based) calls")
        theme.kpi(m[2], s.get("cached", 0), "Cached results (this run)")
        theme.kpi(m[3], f"{r.total_seconds:.2f}s", "Execution time")
        pt = s.get("prompt_tokens")
        theme.kpi(m[4], "n/a" if pt is None else f"{pt + (s.get('completion_tokens') or 0):,}", "Tokens (provider-reported)")
        st.caption("Estimated cost: not shown - free-tier usage and no verified price data (nothing is estimated). Token totals appear only when a provider reports usage.")
        calls = pd.DataFrame(r.calls)
        if not calls.empty:
            g = calls.groupby("model").size().reset_index(name="calls")
            fig = px.bar(g, x="model", y="calls", color_discrete_sequence=[theme.TEAL])
            st.plotly_chart(theme.plotly_layout(fig, 260), width="stretch")
        st.markdown("**Optimization decisions taken in this run**")
        for line in r.optimisation_log or ["none recorded"]:
            st.markdown(f"- {line}")
        st.markdown("**Always-on optimizations:** persistent vector index (built once, reloaded) | prompt templates shared by all agents | "
                    "RAG context capped at a fixed character budget | retrieval + agent-output caching | model routing by complexity/criticality | "
                    "retry/backoff and provider fallback | conditional refinement and critique.")
        with st.expander("Green AI recommendations"):
            st.markdown("- Prefer the *economy* mode for exploratory runs; use *quality* only for final deliverables.\n"
                        "- Re-run on cached inputs instead of regenerating; cached agent outputs cost no tokens.\n"
                        "- Use small or local models for extraction and summarisation; reserve larger models for strategy and refinement.\n"
                        "- Keep the corpus index persistent; rebuild only when the corpus changes.\n"
                        "- Trim inputs: upload only the relevant pages of a company document.")
    else:
        theme.empty_state("No optimisation data yet.")
