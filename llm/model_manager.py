"""ModelManager: single entry point for agents. Routes, caches, executes with fallback,
and records every call for the optimisation dashboard (no fabricated numbers)."""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

from config.model_config import DEMO_SPEC, build_catalogue
from config.settings import Settings, get_settings
from llm.fallback import AllModelsFailed, execute_with_fallback
from llm.providers import DemoProvider, GeminiProvider, GroqProvider, OllamaProvider
from llm.router import route
from llm.types import LLMRequest, LLMResponse, TaskProfile
from utils.cache import DiskCache
from utils.security import redact
from utils.text import sha


@dataclass
class CallRecord:
    agent: str
    task: str
    model: str
    provider: str
    tier: str
    reason: str
    status: str                 # ok | cached | fallback | failed | demo
    latency_s: float
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    est_input_tokens: int = 0
    fallback_from: list[str] = field(default_factory=list)
    simulated_routing: bool = False
    error: str = ""


class ModelManager:
    def __init__(self, settings: Settings | None = None, cache: DiskCache | None = None, demo: bool | None = None):
        self.s = settings or get_settings()
        self.catalogue = build_catalogue(self.s)
        self.providers = {
            "gemini": GeminiProvider(self.s.gemini_api_key, self.s.request_timeout),
            "groq": GroqProvider(self.s.groq_api_key, self.s.request_timeout),
            "ollama": OllamaProvider(self.s.ollama_host, self.s.request_timeout * 2),
            "demo": DemoProvider(),
        }
        self.cache = cache or DiskCache(self.s.paths.cache, self.s.cache_enabled)
        self.records: list[CallRecord] = []
        self.disabled: dict[str, str] = {}      # model id -> reason (auth/quota) for this session
        self.load: dict[str, int] = {}
        self.mode = "balanced"
        self.demo = self.s.force_demo if demo is None else demo

    # ---- availability ----------------------------------------------
    def available_ids(self) -> set[str]:
        return {m.id for m in self.catalogue
                if m.id not in self.disabled and self.providers[m.provider].is_configured()}

    def has_live_models(self) -> bool:
        return bool(self.available_ids())

    def distinct_families(self) -> int:
        return len({m.family for m in self.catalogue if m.id in self.available_ids()})

    def effective_demo(self) -> bool:
        """Demo mode is opt-in only; missing/failed live credentials must not enable it."""
        return bool(self.demo)

    def health(self) -> list[dict]:
        rows = []
        for name in ("gemini", "groq", "ollama"):
            p = self.providers[name]
            ok, msg = p.health_check() if p.is_configured() or name == "ollama" else (False, "API key not set")
            rows.append({"provider": name, "configured": p.is_configured(), "healthy": ok, "detail": msg})
        return rows

    # ---- main call ---------------------------------------------------
    def complete(self, profile: TaskProfile, req: LLMRequest, cache_key_extra: str = "") -> tuple[LLMResponse, CallRecord]:
        profile.est_input_tokens = profile.est_input_tokens or max(1, (len(req.system) + len(req.prompt)) // 4)
        simulated = self.effective_demo()
        available = self.available_ids()
        if not simulated and not available:
            raise RuntimeError(
                "Strict live mode is enabled, but no live models are available. "
                "Configure a working Gemini, Groq or Ollama provider, or explicitly enable demo mode for offline testing."
            )
        decision = route(profile, self.catalogue, available, self.mode, self.load, simulated=simulated)
        key = sha(profile.agent, profile.task, req.system, req.prompt, self.mode, cache_key_extra,
                  "demo" if simulated else decision.chosen.id)
        hit = self.cache.get("agent", key)
        if hit is not None:
            resp = LLMResponse(**hit)
            # A demo response must never satisfy a live-mode request.
            if not simulated and resp.is_demo:
                hit = None
            else:
                rec = CallRecord(profile.agent, profile.task, hit["model"], hit["provider"], decision.chosen.tier,
                             decision.reason, "cached", 0.0, hit.get("prompt_tokens"), hit.get("completion_tokens"),
                                 profile.est_input_tokens, simulated_routing=simulated)
                self.records.append(rec)
                return resp, rec
        t0 = time.time()
        try:
            if simulated:
                resp = self.providers["demo"].generate(DEMO_SPEC.model, req)
                spec, attempts = DEMO_SPEC, []
            else:
                chain = [decision.chosen] + decision.fallbacks
                ex = execute_with_fallback(chain, self.providers, req, self.s.max_retries,
                                           on_unavailable=lambda sp, k: self.disabled.__setitem__(sp.id, k))
                resp, spec, attempts = ex.response, ex.spec, ex.attempts
        except AllModelsFailed as e:
            rec = CallRecord(profile.agent, profile.task, decision.chosen.model, decision.chosen.provider,
                             decision.chosen.tier, decision.reason, "failed", time.time() - t0,
                             est_input_tokens=profile.est_input_tokens,
                             fallback_from=[a.model for a in e.attempts], error=redact(str(e))[:300])
            self.records.append(rec)
            raise
        status = "demo" if simulated else ("fallback" if len(attempts) > 1 else "ok")
        self.load[spec.id] = self.load.get(spec.id, 0) + 1
        rec = CallRecord(profile.agent, profile.task, spec.model, spec.provider, spec.tier, decision.reason, status,
                         resp.latency_s or (time.time() - t0), resp.prompt_tokens, resp.completion_tokens,
                         profile.est_input_tokens, [a.model for a in attempts[:-1]], simulated)
        self.records.append(rec)
        self.cache.set("agent", key, {"text": resp.text, "provider": resp.provider, "model": resp.model,
                                      "latency_s": resp.latency_s, "prompt_tokens": resp.prompt_tokens,
                                      "completion_tokens": resp.completion_tokens, "is_demo": resp.is_demo})
        return resp, rec

    # ---- statistics (measured values only) ------------------------------
    def summary(self) -> dict:
        recs = self.records
        live = [r for r in recs if r.status in ("ok", "fallback")]
        reported = [r for r in live if r.prompt_tokens is not None]
        return {
            "total_calls": len(recs), "live_llm_calls": len(live), "cached": sum(r.status == "cached" for r in recs),
            "demo_calls": sum(r.status == "demo" for r in recs), "failed": sum(r.status == "failed" for r in recs),
            "fallbacks": sum(r.status == "fallback" for r in recs),
            "total_latency_s": round(sum(r.latency_s for r in recs), 2),
            "tokens_reported_for_calls": len(reported),
            "prompt_tokens": sum(r.prompt_tokens or 0 for r in reported) if reported else None,
            "completion_tokens": sum(r.completion_tokens or 0 for r in reported) if reported else None,
            "models_used": sorted({r.model for r in recs}),
            "estimated_cost": None,   # never estimated: free tiers / no reliable pricing data
        }

    def reset_records(self):
        self.records = []
        self.load = {}

    def records_as_dicts(self) -> list[dict]:
        return [asdict(r) for r in self.records]
