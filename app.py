"""Digital Transformation Roadmap Studio - Streamlit entry point.  Run:  streamlit run app.py"""
import streamlit as st

st.set_page_config(page_title="Roadmap Studio", page_icon=":material/route:", layout="wide", initial_sidebar_state="expanded")

from ui import theme  # noqa: E402
from ui.pages import agent_workspace, analysis, models, new_analysis, overview, rag_explorer, responsible_ai, roadmap, settings  # noqa: E402
from ui.state import get_service  # noqa: E402

theme.inject()
svc = get_service()
with st.sidebar:
    st.markdown("### Roadmap Studio\nMulti-agent, multi-LLM RAG")
    live = svc.mm.has_live_models()
    st.markdown(theme.badge("live models" if live and not svc.mm.demo else "demo mode", "b-ok" if live and not svc.mm.demo else "b-warn"), unsafe_allow_html=True)
    st.caption("ECE Paris - MSc AI - Multi-LLM Architectures & Eco-Responsible AI")

pages = [
    st.Page(overview.render, title="Overview", icon=":material/dashboard:", url_path="overview", default=True),
    st.Page(new_analysis.render, title="New Analysis", icon=":material/add_circle:", url_path="new-analysis"),
    st.Page(rag_explorer.render, title="RAG Explorer", icon=":material/manage_search:", url_path="rag-explorer"),
    st.Page(agent_workspace.render, title="Agent Workspace", icon=":material/hub:", url_path="agents"),
    st.Page(analysis.render, title="Transformation Analysis", icon=":material/insights:", url_path="analysis"),
    st.Page(roadmap.render, title="Roadmap", icon=":material/timeline:", url_path="roadmap"),
    st.Page(responsible_ai.render, title="Responsible AI", icon=":material/verified_user:", url_path="responsible-ai"),
    st.Page(models.render, title="Model Management", icon=":material/memory:", url_path="models"),
    st.Page(settings.render, title="Settings", icon=":material/settings:", url_path="settings"),
]
st.navigation(pages).run()
