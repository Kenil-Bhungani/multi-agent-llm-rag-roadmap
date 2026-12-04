from __future__ import annotations

import streamlit as st

from agents.orchestrator import AGENT_ORDER, InputError
from schemas.models import BusinessInput
from ui import theme
from ui.state import get_service, set_result


def render():
    svc = get_service()
    theme.header("New Business Analysis", "Describe a company or upload a business document, then run the six-agent pipeline")
    if svc.mm.effective_demo():
        theme.demo_banner()
    if "form" not in st.session_state:
        st.session_state["form"] = {}
    f = st.session_state["form"]
    if st.button("Load example: Alexandra's Bikeshop (supplied business document)"):
        ex = svc.example_input()
        st.session_state["form"] = f = ex.model_dump()
        st.rerun()
    left, right = st.columns([3, 2])
    with left:
        name = st.text_input("Company name", f.get("company_name", ""), placeholder="e.g. Alexandra's Bikeshop")
        desc = st.text_area("Company description", f.get("description", ""), height=130, placeholder="What the company does, its size, market and current situation.")
        obj = st.text_area("Business objectives (one per line)", f.get("objectives", ""), height=90)
        chal = st.text_area("Operational challenges (one per line)", f.get("challenges", ""), height=90)
        cons = st.text_area("Constraints (budget, time, skills...)", f.get("constraints", ""), height=80, placeholder="e.g. Budget up to 150,000 EUR; small team")
    with right:
        up = st.file_uploader("Company document (PDF)", type=["pdf"], help="Processed locally. In live mode, relevant text is sent to the selected LLM provider.")
        doc_text, doc_name = f.get("document_text", ""), f.get("document_name", "")
        if up is not None:
            try:
                doc_text, doc_name = svc.extract_pdf_text(up.getvalue(), up.name), up.name
                st.success(f"{up.name}: {len(doc_text):,} characters extracted")
            except Exception as e:
                st.error(f"Could not read this PDF ({type(e).__name__}). Try another file or paste the text.")
        elif doc_name:
            st.info(f"Using {doc_name} ({len(doc_text):,} characters)")
        cur = st.selectbox("Currency", ["EUR", "GBP", "USD", "CHF", "INR"], index=["EUR", "GBP", "USD", "CHF", "INR"].index(f.get("currency", "EUR")) if f.get("currency", "EUR") in ["EUR", "GBP", "USD", "CHF", "INR"] else 0)
        mode = st.radio("Optimization mode", ["economy", "balanced", "quality"], index=1, horizontal=True,
                        help="economy: fewest calls (refinement and critique only when blocking issues). balanced: refine when issues are found. quality: always refine and critique.")
        available_models = sorted(m.model for m in svc.mm.catalogue if m.id in svc.mm.available_ids())
        if svc.mm.effective_demo():
            st.caption("Explicit demo mode: no live model calls will be made.")
        else:
            st.caption("Live models available: " + (", ".join(available_models) or "none — live analysis will stop until a provider is configured"))
    run = st.button("Run analysis", type="primary", width="stretch")
    if run:
        biz = BusinessInput(company_name=name.strip(), description=desc, objectives=obj, challenges=chal, constraints=cons,
                            document_name=doc_name, document_text=doc_text, currency=cur)
        st.session_state["form"] = biz.model_dump()
        board = st.status("Running agents...", expanded=True)
        lines = {}
        slot = board.empty()
        def progress(agent, tr):
            lines[agent] = f"{agent}: {tr.status}" + (f" - {tr.model} ({tr.call_status})" if tr.model else "")
            slot.markdown("\n".join(f"- {lines.get(a, a + ': pending')}" for a in AGENT_ORDER))
        try:
            res = svc.analyse(biz, mode, progress)
        except InputError as e:
            board.update(label="Input needs attention", state="error")
            st.error(str(e))
            return
        except Exception as e:
            board.update(label="Analysis failed", state="error")
            st.error(f"The pipeline stopped: {type(e).__name__}: {str(e)[:1200]}")
            return
        set_result(res)
        board.update(label=f"Analysis complete in {res.total_seconds:.1f}s", state="complete")
        for w in res.warnings:
            st.warning(w)
        st.success("Open 'Roadmap', 'Analysis' or 'Agent Workspace' in the sidebar to explore the results.")
