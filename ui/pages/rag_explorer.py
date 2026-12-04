from __future__ import annotations

import pandas as pd
import streamlit as st

from ui import theme
from ui.state import current_result, get_service


def _passage(p):
    st.markdown(f'<div class="passage"><div class="src"><b>{theme.esc(p["citation"])}</b>, p.{p["page"]} - {theme.esc(p.get("framework", ""))}'
                f' - score {p["score"]:.3f}</div>{theme.esc(p["text"][:700])}</div>', unsafe_allow_html=True)


def render():
    svc = get_service()
    theme.header("RAG Explorer", "Inspect what the local knowledge base retrieves and where it comes from")
    stt = svc.retriever.status()
    if not stt["ready"]:
        theme.empty_state("The vector index is not built.", "Open Settings > Corpus management and build it.")
        return
    if not stt.get("semantic_embeddings"):
        st.warning("Index uses the lexical fallback embedder (sentence-transformers not available). Retrieval is keyword-based; install "
                   "sentence-transformers and rebuild the index for semantic search.")
    t1, t2 = st.tabs(["Live query", "Retrieval for last analysis"])
    with t1:
        q = st.text_input("Query", "How should a company decide why it needs to transform digitally?")
        c1, c2 = st.columns([1, 3])
        k = c1.slider("Top-k", 1, 10, 5)
        keys = c2.multiselect("Restrict to source", ["wade2015", "peter2018", "elia2024"], format_func=lambda x: {"wade2015": "Wade (2015)", "peter2018": "Peter (2018)", "elia2024": "Elia et al. (2024)"}[x])
        if q.strip():
            for h in svc.retriever.search(q, k, keys or None):
                _passage(h)
    with t2:
        r = current_result()
        if not r or not r.retrieval:
            theme.empty_state("Run an analysis first.")
            return
        rr = r.retrieval
        st.markdown(f"**{len(rr.passages)} passages** injected into agent prompts (context capped at {len(rr.context)} characters).")
        st.dataframe(pd.DataFrame([{"Framework": l.framework, "Source": l.citation, "Role in this analysis": l.why_relevant, "Passages": len(l.passage_ids)} for l in rr.framework_links]),
                     hide_index=True, width="stretch")
        with st.expander("Queries issued"):
            for q in rr.queries:
                st.markdown(f"- {q}")
        for p in rr.passages[:12]:
            _passage(p.model_dump())
