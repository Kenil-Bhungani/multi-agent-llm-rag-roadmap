from __future__ import annotations

from agents.base import Agent, compact
from agents.heuristics import canvas_heuristic
from agents.retrieval_agent import RetrievalAgent
from prompts.templates import CANVAS_SYSTEM, CANVAS_USER
from schemas.models import CANVAS_FIELDS, CanvasAnalysis, CanvasField


class CanvasAgent(Agent):
    name = "Canvas Analysis"
    role = "Analyses the company through the seven action fields of the Digital Transformation Canvas."
    system = CANVAS_SYSTEM
    task = "analysis"
    complexity = 3
    criticality = 3
    schema = CanvasAnalysis

    def user_prompt(self, ctx):
        return CANVAS_USER.substitute(case=compact(ctx.case, 3000), context=ctx.retrieval.context)

    def heuristic(self, ctx):
        return canvas_heuristic(ctx.case, ctx.biz, RetrievalAgent.field_sources(ctx.retrieval))

    def post(self, obj, ctx):
        """Guarantee exactly the seven canonical fields, in canonical order."""
        have = {f.field.strip().lower(): f for f in obj.fields}
        out = []
        for name in CANVAS_FIELDS:
            f = have.get(name.lower())
            if f is None:
                f = CanvasField(field=name, current_state="not stated", maturity="Unknown", basis="not stated")
                ctx.warnings.append(f"Canvas: model omitted field '{name}'")
            f.field = name
            if not f.sources:
                src = RetrievalAgent.field_sources(ctx.retrieval).get(name)
                f.sources = [src] if src else []
            out.append(f)
        obj.fields = out
        return obj

    def summarise_output(self, o):
        return "maturity: " + ", ".join(f"{f.field.split()[0]}={f.maturity}" for f in o.fields)
