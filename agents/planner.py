from __future__ import annotations

from agents.base import Agent, PipelineContext, compact
from agents.heuristics import plan_heuristic
from llm.types import LLMRequest, TaskProfile
from prompts.templates import PLANNER_SYSTEM, PLANNER_USER, SUMMARISER_SYSTEM, SUMMARISER_USER
from schemas.models import CaseAnalysis
from utils.text import shorten

LONG_DOC = 6000   # characters above which the document is condensed first (conditional step)


class PlannerAgent(Agent):
    name = "Planner"
    role = "Understands the business case: facts, problems, opportunities, objectives, constraints and the WHY."
    system = PLANNER_SYSTEM
    task = "extraction"
    complexity = 2
    criticality = 2
    schema = CaseAnalysis
    max_output_tokens = 2048

    def _case_text(self, ctx: PipelineContext) -> str:
        biz = ctx.biz
        if len(biz.document_text) <= LONG_DOC:
            return biz.full_text()
        # Conditional economical summarisation of a long document
        if self.mm.effective_demo():
            ctx.log.append("Long document truncated by rule (demo mode, no summarisation call)")
            short = biz.model_copy(update={"document_text": biz.document_text[:LONG_DOC]})
            return short.full_text()
        try:
            resp, rec = self.mm.complete(TaskProfile(self.name, "summarization", 1, 2),
                                         LLMRequest(SUMMARISER_SYSTEM, SUMMARISER_USER.substitute(text=biz.document_text[:30000]), json_mode=False, max_output_tokens=900))
            ctx.log.append(f"Long document ({len(biz.document_text)} chars) condensed by economical model {rec.model}")
            return biz.model_copy(update={"document_text": resp.text}).full_text()
        except Exception as e:
            if not self.mm.effective_demo():
                raise RuntimeError(
                    f"Planner document summarisation failed in strict live mode: {type(e).__name__}: {e}"
                ) from e
            ctx.warnings.append(
                f"Planner summarisation failed ({type(e).__name__}); document truncated in explicit demo mode"
            )
            return biz.model_copy(update={"document_text": biz.document_text[:LONG_DOC]}).full_text()

    def user_prompt(self, ctx):
        ctx.case_text = self._case_text(ctx)
        return PLANNER_USER.substitute(case=shorten(ctx.case_text, 9000))

    def heuristic(self, ctx):
        return plan_heuristic(ctx.biz.model_copy(update={"document_text": ctx.biz.document_text[:LONG_DOC]}))

    def post(self, obj, ctx):
        from agents.heuristics import detect_budget_cap
        if obj.budget_cap is None:  # trust explicit text over the model when a cap is clearly stated
            obj.budget_cap = detect_budget_cap(ctx.biz.constraints + " " + ctx.biz.description)
        return obj

    def summarise_output(self, o):
        return f"{len(o.problems)} problems, {len(o.opportunities)} opportunities, {len(o.objectives)} objectives, {len(o.why_drivers)} drivers, {len(o.missing_information)} gaps"
