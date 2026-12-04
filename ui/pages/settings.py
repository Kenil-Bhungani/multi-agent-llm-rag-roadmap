from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from rag.ingestion import classify, extract_zip
from ui import theme
from ui.state import get_service

ENV_HELP = """**API configuration**
1. Copy `.env.example` to `.env` (same folder as `app.py`).
2. Gemini: create a key in Google AI Studio, set `GEMINI_API_KEY=...`.
3. Groq: create a key in the Groq console, set `GROQ_API_KEY=...`.
4. Optional local model: install Ollama, run `ollama pull llama3.2:3b`, keep `ollama serve` running.
5. Restart the app. Keys are read from the environment only and never displayed or logged.

Free-tier models and quotas change over time - verify them on the provider websites."""


def render():
    svc = get_service()
    s = svc.s
    theme.header("Settings", "Corpus, vector database, caches and API configuration")
    t1, t2, t3, t4 = st.tabs(["Corpus and vector database", "Cache", "Application", "API configuration"])
    with t1:
        rows = []
        for p in sorted(s.paths.corpus.rglob("*.pdf")):
            role, meta = classify(p)
            rows.append({"File": p.name, "Role": role, "Citation": meta.get("citation"), "Size (KB)": round(p.stat().st_size / 1024)})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch") if rows else theme.empty_state("No PDF in data/corpus.")
        stt = svc.retriever.status()
        st.markdown(f"Index: **{stt.get('chunks')}** passages, embedder `{stt.get('embedder')}`, store `{stt.get('backend')}`, built {stt.get('built_at')}")
        c1, c2 = st.columns(2)
        if c1.button("Rebuild index now"):
            with st.spinner("Re-indexing corpus..."):
                svc.ensure_index(force=True)
            st.success(f"Index rebuilt in {svc.retriever.last_build_seconds}s")
        zp = c2.file_uploader("Replace corpus with a ZIP of PDFs", type=["zip"])
        if zp is not None and st.button("Extract ZIP and rebuild"):
            with tempfile.TemporaryDirectory() as td:
                zf = Path(td) / "c.zip"; zf.write_bytes(zp.getvalue())
                try:
                    pdfs = extract_zip(zf, s.paths.corpus / "uploaded")
                    svc.ensure_index(force=True)
                    st.success(f"{len(pdfs)} PDFs extracted; index rebuilt.")
                except Exception as e:
                    st.error(f"ZIP could not be processed: {type(e).__name__}")
    with t2:
        cs = svc.cache.stats()
        st.markdown(f"Cache entries: **{cs['entries']}** ({cs['bytes'] / 1024:.0f} KB). Hits/misses this session: {cs['hits']}/{cs['misses']}.")
        if st.button("Clear cache (retrieval + agent outputs)"):
            st.success(f"{svc.cache.clear()} entries removed")
        if st.button("Delete analysis history"):
            st.success(f"{svc.history.delete_all()} analyses removed")
    with t3:
        st.markdown(f"- Chunk size / overlap: {s.chunk_size} / {s.chunk_overlap} characters\n- Top-k: {s.top_k}, context budget: {s.max_context_chars} characters\n"
                    f"- Default currency: {s.default_currency}\n- Cache enabled: {s.cache_enabled}\n- Forced demo mode: {s.force_demo}\n\nChange these in `.env` (see `.env.example`).")
        svc.mm.demo = st.toggle("Demo mode (rule-based, no LLM)", value=svc.mm.demo, help="Automatically active when no provider is configured.")
    with t4:
        st.markdown(ENV_HELP)
