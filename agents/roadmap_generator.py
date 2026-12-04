"""Roadmap Generator with deterministic constraint validation and transparent repairs."""
from __future__ import annotations

import re
import time

from agents.base import Agent, compact
from agents.heuristics import repair_roadmap, roadmap_heuristic
from llm.types import TaskProfile
from prompts.templates import REFINE_USER, ROADMAP_SYSTEM, ROADMAP_USER
from schemas.models import AgentTrace, CANVAS_FIELDS, Milestone, PHASES, Roadmap


def infer_horizon_months(ctx, default: int = 24) -> int:
    """Read an explicit project horizon from the user's constraints; never infer from goal dates."""
    sources = [getattr(ctx.biz, "constraints", "")]
    if getattr(ctx, "case", None):
        sources.extend(getattr(ctx.case, "constraints", []) or [])
    for source in sources:
        text = source if isinstance(source, str) else " ".join(map(str, source))
        matches = re.findall(r"\b(\d{1,2})\s*[- ]?\s*months?\b", text, flags=re.I)
        if matches:
            value = int(matches[0])
            if 3 <= value <= 60:
                return value
    return default


def canonical_canvas_field(initiative) -> str:
    """Map model-generated labels to the seven exact Peter (2018) Canvas field names."""
    raw = (getattr(initiative, "canvas_field", "") or "").strip().lower()
    aliases = {
        "customer experience": "Customer Centricity",
        "customer data": "Customer Centricity",
        "customer relationship": "Customer Centricity",
        "security & compliance": "Digital Leadership and Culture",
        "security and compliance": "Digital Leadership and Culture",
        "leadership & culture": "Digital Leadership and Culture",
        "technology enablement": "New Technologies",
        "technology": "New Technologies",
        "data & insights": "Cloud and Data",
        "data and insights": "Cloud and Data",
        "operations": "Process Engineering",
        "process engineering": "Process Engineering",
        "digital marketing": "Digital Marketing",
    }
    for canonical in CANVAS_FIELDS:
        if raw == canonical.lower():
            return canonical
    if raw in aliases:
        return aliases[raw]

    text = " ".join([
        getattr(initiative, "name", ""),
        getattr(initiative, "description", ""),
        getattr(initiative, "objective", ""),
        raw,
    ]).lower()
    if any(k in text for k in ("digital marketing", "marketing campaign", "campaign personal", "seo", "digital advertising")):
        return "Digital Marketing"
    if any(k in text for k in ("customer", "crm", "loyalty", "personalisation", "personalization", "customer data")):
        return "Customer Centricity"
    if any(k in text for k in ("e-commerce", "ecommerce", "mobile app", "online sales", "omnichannel", "digital channel")):
        return "Digital Business Development"
    if any(k in text for k in ("data warehouse", "analytics", "forecast", "business intelligence", "reporting", "data platform", "cloud and data")):
        return "Cloud and Data"
    if any(k in text for k in ("cybersecurity", "gdpr", "privacy", "compliance", "change management", "digital skills", "training", "governance")):
        return "Digital Leadership and Culture"
    if any(k in text for k in ("supply chain", "procurement", "inventory process", "workflow", "process engineering", "operations")):
        return "Process Engineering"
    if any(k in text for k in ("erp", "technology", "platform", "system integration", "legacy system", "infrastructure")):
        return "New Technologies"
    return "New Technologies"


def _phase(start_month: int) -> str:
    return PHASES[0] if start_month < 6 else PHASES[1] if start_month < 18 else PHASES[2]


def enforce_roadmap_constraints(roadmap: Roadmap, ctx) -> tuple[Roadmap, list[str]]:
    """Apply explicit horizon and budget constraints; log every material adjustment."""
    log: list[str] = []
    horizon = infer_horizon_months(ctx)
    if roadmap.horizon_months != horizon:
        log.append(f"Roadmap horizon set to {horizon} months from business constraints (was {roadmap.horizon_months}).")
    roadmap.horizon_months = horizon

    # Normalise model-generated Canvas labels to the exact seven framework dimensions.
    for initiative in roadmap.initiatives:
        canonical = canonical_canvas_field(initiative)
        if initiative.canvas_field != canonical:
            log.append(f"{initiative.id or initiative.name}: Canvas field '{initiative.canvas_field}' mapped to '{canonical}'.")
            initiative.canvas_field = canonical

    # A labelled quick win must finish within the first three months.
    for initiative in roadmap.initiatives:
        if initiative.quick_win or "quick win" in initiative.name.lower():
            initiative.quick_win = True
            if initiative.start_month != 0:
                log.append(f"{initiative.id}: quick win moved to month 0.")
                initiative.start_month = 0
            if initiative.duration_months > 3:
                log.append(f"{initiative.id}: quick-win duration reduced to 3 months.")
                initiative.duration_months = 3

    # Keep dependency sequencing feasible inside the stated horizon.
    by_id = {i.id: i for i in roadmap.initiatives}
    for _ in range(max(1, len(roadmap.initiatives) + 1)):
        changed = False
        for initiative in roadmap.initiatives:
            valid_deps = [by_id[d] for d in initiative.dependencies if d in by_id and d != initiative.id]
            impossible = [d.id for d in valid_deps if d.end_month >= horizon]
            if impossible:
                initiative.dependencies = [d for d in initiative.dependencies if d not in impossible]
                log.append(f"{initiative.id}: removed dependencies {impossible} that cannot finish before the horizon.")
                changed = True
                valid_deps = [d for d in valid_deps if d.id not in impossible]
            required_start = max((d.end_month for d in valid_deps), default=0)
            start = max(0, initiative.start_month, required_start)
            if start >= horizon:
                start = max(0, horizon - 1)
            duration = max(1, initiative.duration_months)
            duration = min(duration, horizon - start)
            if (start, duration) != (initiative.start_month, initiative.duration_months):
                log.append(f"{initiative.id}: schedule adjusted to month {start}, duration {duration} (within {horizon}-month horizon).")
                initiative.start_month, initiative.duration_months = start, duration
                changed = True
            initiative.phase = _phase(initiative.start_month)
        if not changed:
            break

    # Enforce the stated upper budget cap by proportionally normalising estimates.
    cap = getattr(getattr(ctx, "case", None), "budget_cap", None)
    if cap and roadmap.initiatives and all(i.budget_high is not None and i.budget_low is not None for i in roadmap.initiatives):
        total_high = sum(float(i.budget_high or 0) for i in roadmap.initiatives)
        if total_high > float(cap) and total_high > 0:
            factor = float(cap) / total_high
            for initiative in roadmap.initiatives:
                initiative.budget_low = round(float(initiative.budget_low or 0) * factor, 2)
                initiative.budget_high = round(float(initiative.budget_high or 0) * factor, 2)
            # Correct rounding drift on the final initiative so the aggregate upper bound does not exceed cap.
            excess = sum(float(i.budget_high or 0) for i in roadmap.initiatives) - float(cap)
            if excess > 0:
                last = roadmap.initiatives[-1]
                last.budget_high = max(float(last.budget_low or 0), float(last.budget_high or 0) - excess)
            log.append(f"Initiative budget ranges proportionally normalised to the stated {cap:,.0f} {roadmap.currency} cap.")
            roadmap.assumptions.append("Initiative budget ranges were proportionally normalised to fit the stated budget cap; validate each estimate with supplier quotes.")
    elif cap and any(i.budget_high is None or i.budget_low is None for i in roadmap.initiatives):
        log.append("Budget cap could not be mechanically enforced because one or more initiative estimates are missing.")
        ctx.warnings.append("Budget cap validation requires complete low/high estimates for every initiative.")

    # Ensure a real milestone schedule exists and that every milestone is inside the horizon.
    valid_ids = set(by_id)
    milestones = []
    for milestone in roadmap.milestones:
        month = min(horizon, max(1, int(milestone.month or 1)))
        ids = [iid for iid in milestone.initiative_ids if iid in valid_ids]
        milestones.append(Milestone(name=milestone.name or f"Project milestone - month {month}",
                                    month=month, phase=_phase(max(0, month - 1)), initiative_ids=ids))
    seen = {(m.name.lower(), m.month) for m in milestones}
    for initiative in roadmap.initiatives:
        if initiative.quick_win or initiative.priority == "High":
            month = min(horizon, max(1, initiative.end_month))
            name = f"{initiative.name} completed"
            if (name.lower(), month) not in seen:
                milestones.append(Milestone(name=name, month=month, phase=_phase(max(0, month - 1)),
                                            initiative_ids=[initiative.id] if initiative.id else []))
                seen.add((name.lower(), month))
    for month in sorted({m for m in (6, 12, 18, horizon) if 1 <= m <= horizon}):
        name = f"Phase gate review - month {month}"
        if (name.lower(), month) not in seen:
            milestones.append(Milestone(name=name, month=month, phase=_phase(max(0, month - 1)),
                                        initiative_ids=[i.id for i in roadmap.initiatives if i.start_month < month <= i.end_month]))
            seen.add((name.lower(), month))
    roadmap.milestones = sorted(milestones, key=lambda m: (m.month, m.name))
    return roadmap, log


class RoadmapGeneratorAgent(Agent):
    name = "Roadmap Generator"
    role = "Transforms analysis and strategy into a structured, phased roadmap with explicit budget and horizon controls."
    system = ROADMAP_SYSTEM
    task = "generation"
    complexity = 3
    criticality = 2
    schema = Roadmap
    max_output_tokens = 6000

    def user_prompt(self, ctx):
        horizon = infer_horizon_months(ctx)
        prompt = ROADMAP_USER.substitute(case=compact(ctx.case, 2200), strategy=compact(ctx.strategy, 3200),
                                         context=ctx.retrieval.context[:2000], currency=ctx.biz.currency, horizon=horizon, n_initiatives=8)
        return prompt

    def heuristic(self, ctx):
        return roadmap_heuristic(ctx.case, ctx.canvas, ctx.strategy, ctx.biz)

    def post(self, obj, ctx):
        obj.currency = obj.currency or ctx.biz.currency
        obj, repair_log = repair_roadmap(obj)
        obj, constraint_log = enforce_roadmap_constraints(obj, ctx)
        ctx.log.extend(f"Auto-repair: {entry}" for entry in repair_log)
        ctx.log.extend(f"Constraint repair: {entry}" for entry in constraint_log)
        return obj

    def refine(self, ctx, trace: AgentTrace, issues_text: str) -> Roadmap:
        t0 = time.time()
        prof = TaskProfile(self.name, "refinement", 5, 5, est_output_tokens=3000)
        prompt = REFINE_USER.substitute(
            roadmap=compact(ctx.roadmap, 6000),
            issues=issues_text[:1800],
            constraints=f"horizon={ctx.roadmap.horizon_months} months; budget_cap={ctx.case.budget_cap}; {'; '.join(ctx.case.constraints)}"[:900],
        )
        def rule_refine():
            import copy
            rm, _ = repair_roadmap(copy.deepcopy(ctx.roadmap))
            rm, _ = enforce_roadmap_constraints(rm, ctx)
            return rm.model_dump()
        obj, degraded = self.call_llm(ctx, trace, prompt, rule_refine, Roadmap, prof)
        obj = self.post(obj, ctx)
        trace.status = "degraded" if degraded else (trace.status if trace.status == "degraded" else "done")
        trace.output_summary = self.summarise_output(obj) + " (after refinement)"
        trace.duration_s += round(time.time() - t0, 3)
        return obj

    def summarise_output(self, o):
        total_high = sum(i.budget_high or 0 for i in o.initiatives)
        return f"{len(o.initiatives)} initiatives, {len(o.milestones)} milestones, horizon {o.horizon_months} months, total upper budget {total_high:,.0f} {o.currency}"
