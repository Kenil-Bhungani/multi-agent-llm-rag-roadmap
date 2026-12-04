"""Session/application state helpers shared by all pages."""
from __future__ import annotations

import streamlit as st

from services.analysis_service import AnalysisService


@st.cache_resource(show_spinner="Loading knowledge base...")
def get_service() -> AnalysisService:
    svc = AnalysisService()
    try:
        svc.ensure_index()           # loads the persisted index; builds ONCE if missing/changed
    except Exception as e:           # keep the app usable even if the corpus is broken
        st.session_state["index_error"] = str(e)
    return svc


def current_result():
    return st.session_state.get("result")


def set_result(r):
    st.session_state["result"] = r
