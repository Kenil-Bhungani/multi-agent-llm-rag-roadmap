"""Base agent: prompt building, routed LLM call, JSON parsing, repair retry, graceful degradation."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field

from pydantic import ValidationError

from llm.fallback import AllModelsFailed
from llm.model_manager import ModelManager
from llm.types import LLMRequest, TaskProfile
from schemas.models import AgentTrace, BusinessInput
from utils.text import extract_json, shorten


@dataclass
class PipelineContext:
    biz: BusinessInput
    mode: str
    retriever: object
    mm: ModelManager
    case: object = None
    retrieval: object = None
    canvas: object = None
    strategy: object = None
    roadmap: object = None
    evaluation: object = None
    case_text: str = ""
    log: list = field(default_factory=list)
    warnings: list = field(default_factory=list)


class Agent:
    name = "Agent"
    role = ""
    system = ""
    task = "analysis"
    complexity = 3
    criticality = 3
    schema = None
    max_output_tokens = 4096

    def __init__(self, mm: ModelManager):
        self.mm = mm

    # ---- to override -------------------------------------------------
    def user_prompt(self, ctx: PipelineContext) -> str: raise NotImplementedError
    def heuristic(self, ctx: PipelineContext) -> dict: raise NotImplementedError
    def post(self, obj, ctx: PipelineContext): return obj
    def summarise_output(self, obj) -> str: return ""

    # ---- shared ----------------------------------------------------------
    def profile(self) -> TaskProfile:
        return TaskProfile(self.name, self.task, self.complexity, self.criticality, est_output_tokens=self.max_output_tokens // 2)

    def call_llm(self, ctx: PipelineContext, trace: AgentTrace, prompt: str, heuristic_fn=None, schema=None,
                 profile: TaskProfile | None = None, label: str = ""):
        """Route + execute + parse. Returns (object, degraded_flag)."""
        schema = schema or self.schema
        profile = profile or self.profile()
        demo_payload = heuristic_fn() if (self.mm.effective_demo() and heuristic_fn) else None
        req = LLMRequest(self.system, prompt, True, 0.3, self.max_output_tokens, demo_payload)
        attempts = 0
        err = ""
        while attempts < 2:               # 1 normal call + at most 1 repair call
            attempts += 1
            try:
                resp, rec = self.mm.complete(profile, req)
                trace.llm_calls += 1
                trace.model, trace.provider, trace.tier = rec.model, rec.provider, rec.tier
                trace.route_reason, trace.call_status = rec.reason, rec.status
                if rec.fallback_from:
                    trace.note = f"fell back from {', '.join(rec.fallback_from)}"
                obj = schema.model_validate(extract_json(resp.text))
                return obj, False
            except AllModelsFailed as e:
                err = f"all live models failed: {e}"
                trace.error = err
                trace.call_status = "failed"
                if not self.mm.effective_demo():
                    # Strict live mode: never disguise a provider outage as AI output.
                    raise RuntimeError(f"{self.name} stopped: {err}") from e
                break
            except (ValueError, ValidationError, json.JSONDecodeError) as e:
                err = f"invalid structured output ({type(e).__name__})"
                req = LLMRequest(self.system, prompt + "\n\nYour previous reply was not valid JSON for the required schema. "
                                 "Reply again with ONLY the corrected JSON object.", True, 0.1, self.max_output_tokens, demo_payload)
        trace.error = err
        trace.call_status = "failed"
        if not self.mm.effective_demo():
            # Invalid JSON/schema after the repair attempt is also a hard failure in live mode.
            raise RuntimeError(f"{self.name} stopped: {err}; no heuristic substitution in strict live mode")
        if heuristic_fn is None:
            raise RuntimeError(err)
        ctx.warnings.append(f"{self.name}: {err}; used rule-based fallback output (explicit demo mode)")
        return schema.model_validate(heuristic_fn()), True

    def run(self, ctx: PipelineContext, trace: AgentTrace):
        trace.status, trace.role = "running", self.role
        t0 = time.time()
        prompt = self.user_prompt(ctx)
        obj, degraded = self.call_llm(ctx, trace, prompt, lambda: self.heuristic(ctx))
        obj = self.post(obj, ctx)
        trace.status = "degraded" if degraded else "done"
        trace.duration_s = round(time.time() - t0, 3)
        trace.output_summary = self.summarise_output(obj)
        return obj


def compact(obj, limit: int = 3500) -> str:
    """Compact JSON for prompts (saves tokens)."""
    return shorten(json.dumps(obj.model_dump() if hasattr(obj, "model_dump") else obj, ensure_ascii=False, separators=(",", ":")), limit)
