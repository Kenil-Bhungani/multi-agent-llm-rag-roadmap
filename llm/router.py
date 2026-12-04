"""Explicit, explainable multi-LLM router.

score(model) = quality fit  +  latency preference  +  token-fit  +  eco/mode bias  +  quota spreading
Every term is written into RouteDecision.reason so the UI can show WHY a model was chosen.
"""
from __future__ import annotations

from llm.types import ModelSpec, RouteDecision, TaskProfile

MODES = ("economy", "balanced", "quality")


def required_quality(p: TaskProfile, mode: str) -> int:
    """Quality level the task needs: driven by complexity and criticality, shifted by mode."""
    need = round(0.6 * p.complexity + 0.4 * p.criticality)
    need += {"economy": -1, "balanced": 0, "quality": 1}[mode]
    return max(1, min(5, need))


def score_model(m: ModelSpec, p: TaskProfile, mode: str, load: dict[str, int]) -> tuple[float, list[str]]:
    need = required_quality(p, mode)
    notes = []
    if m.max_input_tokens < p.est_input_tokens + p.est_output_tokens:
        return -999.0, ["context window too small"]
    gap = m.quality - need
    # under-qualified models are penalised hard; over-qualified ones mildly (wasted compute)
    quality_term = 3.0 * gap if gap < 0 else -0.8 * gap
    notes.append(f"quality {m.quality} vs needed {need}")
    latency_w = {"economy": 0.6, "balanced": 0.4, "quality": 0.2}[mode]
    latency_term = -latency_w * m.latency
    eco_term = 0.0
    if m.tier == "local" and p.criticality <= 2:
        eco_term += 1.0
        notes.append("local model suits low-criticality task")
    if mode == "economy" and m.tier in ("economy", "local"):
        eco_term += 0.8
    spread = -0.15 * load.get(m.id, 0)        # spread free-tier quota across models
    if load.get(m.id):
        notes.append(f"{load[m.id]} earlier call(s) on this model")
    return quality_term + latency_term + eco_term + spread, notes


def route(profile: TaskProfile, catalogue: list[ModelSpec], available: set[str], mode: str = "balanced",
          load: dict[str, int] | None = None, simulated: bool = False) -> RouteDecision:
    """Pick the best available model and an ordered fallback chain.

    simulated=True (demo mode): availability is ignored so the routing logic can be demonstrated
    without keys; the decision is marked as simulated and nothing is sent to any model.
    """
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode}")
    load = load or {}
    pool = catalogue if simulated else [m for m in catalogue if m.id in available]
    if not pool:
        raise RuntimeError("no model available: configure a provider or enable demo mode")
    scored = []
    for m in pool:
        sc, notes = score_model(m, profile, mode, load)
        if sc > -900:
            scored.append((sc, m, notes))
    if not scored:
        raise RuntimeError("no model can handle this prompt size")
    scored.sort(key=lambda t: -t[0])
    best_score, best, notes = scored[0]
    distinct = {m.family for _, m, _ in scored}
    reason = (f"{profile.task} (complexity {profile.complexity}/5, criticality {profile.criticality}/5, mode={mode}) -> "
              f"{best.model} [{best.tier}]: " + "; ".join(notes))
    if len(distinct) < 2:
        reason += "; WARNING only one distinct model family available"
    return RouteDecision(best, [m for _, m, _ in scored[1:]], reason, simulated,
                         {m.id: round(sc, 2) for sc, m, _ in scored})
