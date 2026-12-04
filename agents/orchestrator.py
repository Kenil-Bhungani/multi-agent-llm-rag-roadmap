"""Orchestrator: runs the agents in order with conditional execution, caching and tracing."""
from __future__ import annotations

import time
import uuid
from typing import Callable

from agents.base import PipelineContext
from agents.canvas_agent import CanvasAgent
from agents.evaluator import EvaluatorAgent
from agents.planner import PlannerAgent
from agents.retrieval_agent import RetrievalAgent
from agents.roadmap_generator import RoadmapGeneratorAgent
from agents.strategist import StrategistAgent
from llm.model_manager import ModelManager
from llm.router import MODES
from rag.retriever import Retriever
from schemas.models import AgentTrace, AnalysisResult, BusinessInput

AGENT_ORDER = ["Planner", "Retrieval", "Canvas Analysis", "Strategist", "Roadmap Generator", "Evaluator"]
MIN_TEXT = 40


class InputError(ValueError):
    pass


def validate_input(biz: BusinessInput) -> None:
    body = " ".join([biz.description, biz.objectives, biz.challenges, biz.document_text]).strip()
    if len(body) < MIN_TEXT:
        raise InputError(f"Please describe the business case (at least {MIN_TEXT} characters) or upload a company document.")
    if len(biz.company_name.strip()) == 0:
        raise InputError("Company name is required.")
    if len(body) > 200_000:
        raise InputError("Input too large (max 200,000 characters).")


class Orchestrator:
    def __init__(self, mm: ModelManager, retriever: Retriever):
        self.mm, self.retriever = mm, retriever
        self.planner, self.retrieval = PlannerAgent(mm), RetrievalAgent(mm)
        self.canvas, self.strategist = CanvasAgent(mm), StrategistAgent(mm)
        self.roadmap, self.evaluator = RoadmapGeneratorAgent(mm), EvaluatorAgent(mm)

    def run(self, biz: BusinessInput, mode: str = "balanced", progress: Callable[[str, AgentTrace], None] | None = None) -> AnalysisResult:
        if mode not in MODES:
            raise InputError(f"unknown mode '{mode}'")
        validate_input(biz)
        t_start = time.time()
        self.mm.reset_records()
        self.mm.mode = mode
        cache_before = self.mm.cache.hits
        ctx = PipelineContext(biz, mode, self.retriever, self.mm)
        traces = {n: AgentTrace(agent=n) for n in AGENT_ORDER}
        notify = progress or (lambda n, t: None)

        def step(name, fn):
            tr = traces[name]
            tr.status = "running"
            notify(name, tr)
            n0 = len(self.mm.records)
            t0 = time.time()
            try:
                out = fn(tr)
            except Exception as e:  # unexpected failure: record and stop pipeline cleanly
                tr.status, tr.error = "failed", f"{type(e).__name__}: {e}"[:300]
                notify(name, tr)
                raise
            if tr.status == "running":
                tr.status = "done"
            tr.duration_s = tr.duration_s or round(time.time() - t0, 3)
            new = self.mm.records[n0:]
            if new and tr.call_status == "":
                tr.call_status = new[-1].status
            notify(name, tr)
            return out

        failed = None
        try:
            traces["Planner"].input_summary = f"{len(biz.full_text())} chars of business input"
            ctx.case = step("Planner", lambda tr: self.planner.run(ctx, tr))
            traces["Retrieval"].input_summary = "case analysis -> framework queries"
            ctx.retrieval = step("Retrieval", lambda tr: self.retrieval.run(ctx, tr))
            traces["Canvas Analysis"].input_summary = "case analysis + framework excerpts"
            ctx.canvas = step("Canvas Analysis", lambda tr: self.canvas.run(ctx, tr))
            traces["Strategist"].input_summary = "case + canvas analysis + framework excerpts"
            ctx.strategy = step("Strategist", lambda tr: self.strategist.run(ctx, tr))
            traces["Roadmap Generator"].input_summary = "strategy + case + compact context"
            ctx.roadmap = step("Roadmap Generator", lambda tr: self.roadmap.run(ctx, tr))
            ctx.log.append("Two-stage generation: draft created by the economical model")
            self._evaluate_and_refine(ctx, traces, step)
        except Exception as e:
            failed = f"{type(e).__name__}: {e}"
            ctx.warnings.append(f"Pipeline stopped: {failed}")
            if not self.mm.effective_demo():
                # In strict live mode, do not return a seemingly completed partial roadmap.
                raise RuntimeError(f"Strict live analysis stopped: {failed}") from e

        s = self.mm.summary()
        s["cache_hits_this_run"] = self.mm.cache.hits - cache_before
        s["retrieval_cache_hits"] = self.retriever.retrieval_cache_hits
        s["index_loaded_from_disk"] = self.retriever.loaded_from_disk
        s["llm_calls_avoided_by_rules"] = sum(t.status == "skipped" for t in traces.values())
        return AnalysisResult(
            id=uuid.uuid4().hex[:10], input=biz, mode=mode, demo=self.mm.effective_demo(), case=ctx.case, retrieval=ctx.retrieval,
            canvas=ctx.canvas, strategy=ctx.strategy, roadmap=ctx.roadmap, evaluation=ctx.evaluation,
            traces=[traces[n] for n in AGENT_ORDER], calls=self.mm.records_as_dicts(), summary=s,
            optimisation_log=ctx.log, warnings=ctx.warnings, total_seconds=round(time.time() - t_start, 2))

    def _evaluate_and_refine(self, ctx, traces, step):
        ev_tr = traces["Evaluator"]
        det = self.evaluator.deterministic(ctx)
        serious = [i for i in det.issues if i.severity in ("High", "Medium")]
        refine = ctx.mode == "quality" or (ctx.mode == "balanced" and serious) or (ctx.mode == "economy" and any(i.severity == "High" for i in det.issues))
        rg = traces["Roadmap Generator"]
        if refine:
            issues = "\n".join(f"- [{i.severity}] {i.initiative_id} {i.category}: {i.message}" for i in det.issues) or "- no issues found; polish clarity and measurability"
            ctx.roadmap = step("Roadmap Generator", lambda tr: self.roadmap.refine(ctx, rg, issues))
            ctx.log.append(f"Refinement stage executed by stronger model ({len(det.issues)} evaluator findings fed back)")
            det = self.evaluator.deterministic(ctx)
        else:
            ctx.log.append(f"Refinement skipped (mode={ctx.mode}, no blocking issues) - saved 1 LLM call")
        ev_tr.status, ev_tr.role = "running", self.evaluator.role
        ev_tr.input_summary = "roadmap + case facts + deterministic check results"
        run_llm = ctx.mode != "economy" and not self.mm.effective_demo() and (ctx.mode == "quality" or bool(det.issues))
        if run_llm:
            ctx.evaluation = step("Evaluator", lambda tr: self.evaluator.llm_review(ctx, tr, det))
        else:
            ctx.evaluation = det
            ev_tr.model, ev_tr.provider, ev_tr.call_status = "rule-based checks", "local", "none"
            reason = "demo mode: LLM critique not available" if self.mm.effective_demo() else ("economy mode" if ctx.mode == "economy" else "no findings to critique")
            ev_tr.note = f"LLM critique skipped ({reason})"
            ev_tr.status = "skipped" if False else "done"
            ctx.log.append(f"Evaluator LLM critique skipped ({reason}); deterministic checks only")
        ev_tr.output_summary = f"score {ctx.evaluation.overall_score}/100, {len(ctx.evaluation.issues)} findings ({ctx.evaluation.method})"
        if ev_tr.status == "running":
            ev_tr.status = "done"
