from __future__ import annotations

from agents.base import Agent, compact
from agents.heuristics import strategy_heuristic
from prompts.templates import STRATEGIST_SYSTEM, STRATEGIST_USER
from schemas.models import Strategy


class StrategistAgent(Agent):
    name = "Strategist"
    role = "Defines the strategic purpose, analyses Process/People/Platform/Partners, value, risks and pitfalls, and prioritises initiatives."
    system = STRATEGIST_SYSTEM
    task = "strategy"
    complexity = 4
    criticality = 4
    schema = Strategy

    def user_prompt(self, ctx):
        return STRATEGIST_USER.substitute(case=compact(ctx.case, 2500), canvas=compact(ctx.canvas, 3500), context=ctx.retrieval.context[:2500])

    def heuristic(self, ctx):
        return strategy_heuristic(ctx.case, ctx.canvas)

    def summarise_output(self, o):
        return f"purpose defined; {len(o.risks)} risks; {len(o.shortlist)} prioritised initiatives"
