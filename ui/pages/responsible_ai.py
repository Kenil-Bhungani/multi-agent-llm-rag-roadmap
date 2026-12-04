from __future__ import annotations

import re

import streamlit as st

from config.settings import get_settings
from ui import theme


def render():
    theme.header("Responsible AI and Governance", "Part 2 - research and design extension (proposed, NOT implemented in the MVP)")
    st.info("Everything on this page is a proposed design. The current MVP implements only the controls listed under 'Implemented today'.")
    path = get_settings().paths.documentation / "responsible_ai.md"
    if not path.exists():
        theme.empty_state("documentation/responsible_ai.md not found.")
        return
    md = path.read_text(encoding="utf-8")
    parts = re.split(r"\n(?=## )", md)
    intro, sections = parts[0], parts[1:]
    st.markdown(intro)
    tabs = st.tabs([re.sub(r"^## \d+\.?\s*", "", s.splitlines()[0])[:28] for s in sections])
    for tab, sec in zip(tabs, sections):
        with tab:
            st.markdown(sec)
