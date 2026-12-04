import pytest

from config.model_config import build_catalogue
from llm.fallback import AllModelsFailed, execute_with_fallback
from llm.model_manager import ModelManager
from llm.router import route
from llm.types import LLMError, LLMRequest, LLMResponse, TaskProfile


class FakeProvider:
    def __init__(self, name, outcomes):
        self.name, self.outcomes, self.calls = name, list(outcomes), 0

    def is_configured(self): return True

    def generate(self, model, req):
        self.calls += 1
        o = self.outcomes.pop(0) if self.outcomes else "ok"
        if isinstance(o, LLMError): raise o
        return LLMResponse('{"ok": true}', self.name, model, 0.01, 10, 5)

    def health_check(self): return True, "fake"


def test_routing_simple_vs_complex(settings):
    cat = build_catalogue(settings)
    simple = route(TaskProfile("p", "extraction", 1, 2), cat, set(), "balanced", simulated=True)
    hard = route(TaskProfile("r", "refinement", 5, 5), cat, set(), "balanced", simulated=True)
    assert simple.chosen.tier in ("economy", "local") and hard.chosen.tier == "strong"
    assert simple.reason and "quality" in simple.reason


def test_routing_modes_shift_choice(settings):
    cat = build_catalogue(settings)
    p = TaskProfile("c", "analysis", 3, 3)
    eco = route(p, cat, set(), "economy", simulated=True).chosen
    qual = route(p, cat, set(), "quality", simulated=True).chosen
    assert eco.quality <= qual.quality


def test_two_distinct_model_families(settings):
    assert len({m.family for m in build_catalogue(settings)}) >= 2


def test_routing_respects_availability(settings):
    cat = build_catalogue(settings)
    only = {cat[2].id}
    assert route(TaskProfile("x", "analysis", 2, 2), cat, only).chosen.id == cat[2].id
    with pytest.raises(RuntimeError):
        route(TaskProfile("x", "analysis", 2, 2), cat, set())


def test_fallback_after_auth_error(settings):
    cat = build_catalogue(settings)
    provs = {"gemini": FakeProvider("gemini", [LLMError("auth", "bad key")]), "groq": FakeProvider("groq", [])}
    chain = [cat[0], cat[2]]
    res = execute_with_fallback(chain, provs, LLMRequest("s", "p"), sleep=lambda s: None)
    assert res.fell_back and res.spec.provider == "groq" and res.attempts[0].outcome == "auth"


def test_retry_on_rate_limit_then_success(settings):
    cat = build_catalogue(settings)
    p = FakeProvider("gemini", [LLMError("rate_limit", "429"), "ok"])
    slept = []
    res = execute_with_fallback([cat[0]], {"gemini": p}, LLMRequest("s", "p"), max_retries=2, sleep=slept.append)
    assert p.calls == 2 and slept and not res.fell_back


def test_all_models_failed(settings):
    cat = build_catalogue(settings)
    p = FakeProvider("gemini", [LLMError("auth", "x")] * 5)
    with pytest.raises(AllModelsFailed):
        execute_with_fallback([cat[0]], {"gemini": p}, LLMRequest("s", "p"), sleep=lambda s: None)


def test_manager_demo_mode_is_labelled(settings):
    mm = ModelManager(settings, demo=True)
    assert mm.effective_demo()
    resp, rec = mm.complete(TaskProfile("a", "extraction", 1, 1), LLMRequest("s", "p", demo_payload={"x": 1}))
    assert resp.is_demo and rec.status == "demo" and rec.simulated_routing


def test_manager_cache_and_stats(settings):
    mm = ModelManager(settings, demo=True)
    req = LLMRequest("s", "p", demo_payload={"x": 1})
    mm.complete(TaskProfile("a", "extraction", 1, 1), req)
    _, rec = mm.complete(TaskProfile("a", "extraction", 1, 1), req)
    s = mm.summary()
    assert rec.status == "cached" and s["cached"] == 1 and s["estimated_cost"] is None and s["prompt_tokens"] is None


def test_manager_live_with_fake_providers(settings):
    mm = ModelManager(settings, demo=False)
    mm.providers["gemini"] = FakeProvider("gemini", [])
    mm.providers["groq"] = FakeProvider("groq", [])
    mm.providers["ollama"] = FakeProvider("ollama", [])
    resp, rec = mm.complete(TaskProfile("a", "analysis", 4, 4), LLMRequest("s", "p"))
    assert not resp.is_demo and rec.status == "ok" and mm.summary()["prompt_tokens"] == 10


def test_no_secret_in_summary_or_records(settings):
    settings.gemini_api_key = "AIzaSyFAKEKEYFAKEKEYFAKEKEYFAKEKEY123"
    from utils.security import redact
    mm = ModelManager(settings, demo=True)
    assert "AIza" not in str(mm.records_as_dicts()) and "AIza" not in str(mm.summary())
    assert "AIza" not in redact("error key=AIzaSyFAKEKEYFAKEKEYFAKEKEYFAKEKEY123 happened")
