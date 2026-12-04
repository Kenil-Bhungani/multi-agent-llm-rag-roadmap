"""Evaluator Agent: deterministic checks (always) + optional LLM critique (conditional)."""
from __future__ import annotations

import time

from agents.base import Agent, compact
from agents.heuristics import evaluate_roadmap
from prompts.templates import EVALUATOR_SYSTEM, EVALUATOR_USER
from schemas.models import AgentTrace, Evaluation, Issue
from pydantic import BaseModel


class _LLMReview(Evaluation):
    pass


class EvaluatorAgent(Agent):
    name = "Evaluator"
    role = "Checks consistency, completeness, budget realism, unsupported claims and framework alignment; never invents missing company data."
    system = EVALUATOR_SYSTEM
    task = "evaluation"
    complexity = 3
    criticality = 3
    schema = _LLMReview

    def deterministic(self, ctx) -> Evaluation:
        return evaluate_roadmap(ctx.roadmap, ctx.case, ctx.biz.full_text(), ctx.retrieval.context if ctx.retrieval else "")

    def llm_review(self, ctx, trace: AgentTrace, det: Evaluation) -> Evaluation:
        checks = "\n".join(f"- [{i.severity}] {i.category}: {i.message}" for i in det.issues) or "none"
        prompt = EVALUATOR_USER.substitute(case=compact(ctx.case, 1800), roadmap=compact(ctx.roadmap, 4500), checks=checks[:1500])
        try:
            rev, degraded = self.call_llm(ctx, trace, prompt, None, _LLMReview)
        except Exception as e:
            if not ctx.mm.effective_demo():
                trace.error = f"Strict live evaluator stopped: {type(e).__name__}: {e}"
                trace.call_status = "failed"
                raise RuntimeError(trace.error) from e
            trace.error = f"Demo-mode LLM review unavailable: {type(e).__name__}"
            ctx.warnings.append("Evaluator: LLM critique unavailable; deterministic checks only (explicit demo mode)")
            return det
        det.issues += [Issue(severity=i.severity, category=i.category or "LLM review", message=i.message, initiative_id=i.initiative_id) for i in rev.issues]
        det.missing_information = list(dict.fromkeys(det.missing_information + rev.missing_information))
        det.recommendations = list(dict.fromkeys(det.recommendations + rev.recommendations))
        det.method = "deterministic + LLM critique"
        pen = {"High": 12, "Medium": 5, "Low": 2}
        det.overall_score = max(0.0, round(100 - sum(pen.get(i.severity, 5) for i in det.issues), 1))
        return det
