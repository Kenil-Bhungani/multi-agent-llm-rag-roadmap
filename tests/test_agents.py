import json

import pytest

from agents.heuristics import evaluate_roadmap, repair_roadmap
from agents.orchestrator import InputError, validate_input
from schemas.models import BusinessInput, CaseAnalysis, Initiative, Roadmap
from services.analysis_service import AnalysisService
from utils.text import extract_json


@pytest.fixture()
def svc(settings):
    s = AnalysisService(settings, demo=True)
    s.ensure_index()
    return s


def test_pipeline_demo_end_to_end(svc, biz):
    r = svc.analyse(biz, "balanced")
    assert r.demo and [t.agent for t in r.traces] == ["Planner", "Retrieval", "Canvas Analysis", "Strategist", "Roadmap Generator", "Evaluator"]
    assert all(t.status in ("done", "degraded") for t in r.traces)
    assert len(r.canvas.fields) == 7 and len(r.roadmap.initiatives) >= 5 and r.evaluation.overall_score > 0
    assert r.case.budget_cap == 120000
    assert svc.history.load(r.id) is not None


def test_retrieval_agent_uses_no_llm_and_caps_context(svc, biz):
    r = svc.analyse(biz, "economy")
    t = next(x for x in r.traces if x.agent == "Retrieval")
    assert t.llm_calls == 0 and len(r.retrieval.context) <= svc.s.max_context_chars + 200
    assert {l.citation for l in r.retrieval.framework_links} >= {"Wade (2015)", "Peter (2018)", "Elia et al. (2024)"}


def test_cache_reuse_on_repeat(svc, biz):
    svc.analyse(biz, "balanced")
    r2 = svc.analyse(biz, "balanced")
    assert r2.summary["cache_hits_this_run"] >= 4 and r2.summary["live_llm_calls"] == 0


def test_roadmap_is_structured_and_respects_cap(svc, biz):
    rm = svc.analyse(biz, "balanced").roadmap
    for i in rm.initiatives:
        assert i.kpis and i.owner_role and i.budget_low <= i.budget_high and i.framework_links
    assert sum(i.budget_low for i in rm.initiatives) <= 120000


def test_evaluator_detects_problems():
    rm = Roadmap(initiatives=[
        Initiative(id="I1", name="A", dependencies=["I2"], start_month=0, duration_months=3, budget_low=10, budget_high=5, expected_value="Cuts cost by 77%"),
        Initiative(id="I2", name="B", dependencies=["I1"], start_month=0, duration_months=3, budget_low=1e6, budget_high=2e6, kpis=["done"], canvas_field="Nope")])
    ev = evaluate_roadmap(rm, CaseAnalysis(budget_cap=1000), "no numbers here")
    msgs = " ".join(i.message for i in ev.issues)
    for needle in ("Circular", "Budget high < low", "77%", "cap", "No KPIs", "Unknown canvas"):
        assert needle in msgs, needle
    assert ev.overall_score < 50


def test_repair_fixes_dependencies_and_order():
    rm = Roadmap(initiatives=[Initiative(id="I1", name="A", start_month=0, duration_months=4), Initiative(id="I2", name="B", dependencies=["I1", "I9"], start_month=1, duration_months=2, budget_low=9, budget_high=3)])
    fixed, log = repair_roadmap(rm)
    b = fixed.initiatives[1]
    assert b.dependencies == ["I1"] and b.start_month >= 4 and b.budget_low == 3 and log


def test_input_validation(biz):
    with pytest.raises(InputError):
        validate_input(BusinessInput(company_name="X", description="too short"))
    with pytest.raises(InputError):
        validate_input(BusinessInput(company_name="", description="x" * 100))
    validate_input(biz)


def test_unknown_mode_rejected(svc, biz):
    with pytest.raises(InputError):
        svc.analyse(biz, "turbo")


def test_json_extraction_variants():
    assert extract_json('```json\n{"a": 1,}\n```') == {"a": 1}
    assert extract_json('Sure! {"a": {"b": 2}} done') == {"a": {"b": 2}}
    with pytest.raises(ValueError):
        extract_json("no json")


def test_live_path_with_mocked_llm_and_repair(settings, biz):
    """Mocked 'live' LLMs: first reply invalid JSON -> repair call -> valid; final output is parsed + validated."""
    from llm.types import LLMResponse
    svc = AnalysisService(settings, demo=False)
    svc.ensure_index()
    calls = {"n": 0}
    demo_svc = AnalysisService(settings, demo=True)

    class Mock:
        name = "mock"
        def is_configured(self): return True
        def health_check(self): return True, "mock"
        def generate(self, model, req):
            calls["n"] += 1
            # derive a valid payload by asking the rule-based demo agents (stand-in for an LLM)
            payload = req.demo_payload
            if payload is None:
                from agents import heuristics as h
                payload = {}
            if calls["n"] == 1:
                return LLMResponse("not json at all", "mock", model, 0.01, 5, 5)
            return LLMResponse(json.dumps(payload or {"x": 1}), "mock", model, 0.01, 7, 3)
    for k in ("gemini", "groq"):
        svc.mm.providers[k] = Mock()
    svc.mm.providers["ollama"] = Mock()
    svc.mm.providers["ollama"].is_configured = lambda: False
    res = svc.analyse(biz, "economy")
    # empty payloads validate leniently, pipeline completes, degraded/ok statuses recorded, no crash
    assert res.roadmap is not None and calls["n"] >= 5
    assert res.summary["live_llm_calls"] >= 5 and res.summary["prompt_tokens"] is not None


def test_all_providers_fail_stops_in_strict_live_mode(settings, biz):
    from llm.types import LLMError
    svc = AnalysisService(settings, demo=False)
    svc.ensure_index()
    class Dead:
        def is_configured(self): return True
        def health_check(self): return False, "dead"
        def generate(self, model, req): raise LLMError("auth", "credentials rejected (mock)")
    for k in ("gemini", "groq"):
        svc.mm.providers[k] = Dead()
    svc.mm.providers["ollama"].is_configured = lambda: False
    with pytest.raises(RuntimeError, match="Strict live analysis stopped|Planner stopped|all live models failed"):
        svc.analyse(biz, "balanced")


def test_no_live_models_does_not_auto_enable_demo(settings, biz):
    svc = AnalysisService(settings, demo=False)
    svc.mm.providers["gemini"].is_configured = lambda: False
    svc.mm.providers["groq"].is_configured = lambda: False
    svc.mm.providers["ollama"].is_configured = lambda: False
    assert not svc.mm.effective_demo()
    with pytest.raises(RuntimeError, match="no live models are available"):
        svc.mm.complete(__import__("llm.types", fromlist=["TaskProfile"]).TaskProfile("test", "analysis", 2, 2),
                        __import__("llm.types", fromlist=["LLMRequest"]).LLMRequest("system", "prompt"))
