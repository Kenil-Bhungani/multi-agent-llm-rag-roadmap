"""Pydantic schemas for every structured agent output (lenient parsing of LLM JSON)."""
from __future__ import annotations

import json
import re
import time
import typing
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

CANVAS_FIELDS = ["Customer Centricity", "New Technologies", "Cloud and Data", "Digital Business Development",
                 "Process Engineering", "Digital Leadership and Culture", "Digital Marketing"]
PHASES = ["Short-term (0-6 months)", "Medium-term (6-18 months)", "Long-term (18-36 months)"]


def parse_amount(v: Any) -> float | None:
    """'£12,000' / '12k' / 12000 -> 12000.0 ; unparsable -> None."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"(\d[\d,\.\s]*)\s*([kKmM])?", str(v))
    if not m:
        return None
    num = m.group(1).replace(",", "").replace(" ", "")
    try:
        x = float(num)
    except ValueError:
        return None
    return x * {"k": 1e3, "m": 1e6}.get((m.group(2) or "").lower(), 1)


class Lenient(BaseModel):
    """Base model that tolerates typical LLM sloppiness: None values, strings where lists are
    expected, lists/dicts where strings are expected."""
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _coerce(cls, data: Any):
        if not isinstance(data, dict):
            return data
        out = {}
        for name, f in cls.model_fields.items():
            if name not in data or data[name] is None:
                continue
            v, ann = data[name], f.annotation
            origin = typing.get_origin(ann)
            if origin is typing.Union:  # Optional[X]
                args = [a for a in typing.get_args(ann) if a is not type(None)]
                ann = args[0] if args else ann
                origin = typing.get_origin(ann)
            if origin is list and not isinstance(v, list):
                v = [x.strip() for x in re.split(r"\n|;", v) if x.strip()] if isinstance(v, str) else [v]
            elif ann is str and not isinstance(v, str):
                v = "; ".join(map(str, v)) if isinstance(v, list) else (json.dumps(v) if isinstance(v, dict) else str(v))
            elif origin is list and typing.get_args(ann) == (str,):
                v = [x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in v]
            out[name] = v
        return out


# ----------------------------- input ---------------------------------
class BusinessInput(Lenient):
    company_name: str = "Unnamed company"
    description: str = ""
    objectives: str = ""
    challenges: str = ""
    constraints: str = ""
    document_name: str = ""
    document_text: str = ""
    currency: str = "EUR"

    def full_text(self) -> str:
        parts = [("Company", self.company_name), ("Description", self.description), ("Objectives", self.objectives),
                 ("Challenges", self.challenges), ("Constraints", self.constraints),
                 (f"Document {self.document_name}".strip(), self.document_text)]
        return "\n".join(f"{k}: {v}" for k, v in parts if v and v.strip())


# ----------------------------- planner -------------------------------
class Driver(Lenient):
    driver: str = ""
    evidence: str = ""


class CaseAnalysis(Lenient):
    company_summary: str = ""
    industry: str = "not stated"
    size: str = "not stated"
    business_model: str = "not stated"
    problems: list[str] = []
    opportunities: list[str] = []
    objectives: list[str] = []
    constraints: list[str] = []
    budget_cap: Optional[float] = None
    why_drivers: list[Driver] = []
    strategic_purpose: str = ""
    what_candidates: list[str] = []
    how_considerations: list[str] = []
    missing_information: list[str] = []


# ----------------------------- retrieval -----------------------------
class Passage(Lenient):
    id: str = ""
    citation: str = ""
    page: int = 0
    file: str = ""
    framework: str = ""
    score: float = 0.0
    text: str = ""
    query: str = ""


class FrameworkLink(Lenient):
    framework: str = ""
    citation: str = ""
    why_relevant: str = ""
    passage_ids: list[str] = []


class RetrievalResult(Lenient):
    queries: list[str] = []
    passages: list[Passage] = []
    framework_links: list[FrameworkLink] = []
    context: str = ""
    index_info: dict = {}


# ----------------------------- canvas --------------------------------
class CanvasField(Lenient):
    field: str = ""
    current_state: str = ""
    gaps: list[str] = []
    opportunities: list[str] = []
    maturity: str = "Unknown"          # Low | Medium | High | Unknown
    basis: str = "inferred"            # stated | inferred | not stated
    sources: list[str] = []


class CanvasAnalysis(Lenient):
    fields: list[CanvasField] = []


# ----------------------------- strategy ------------------------------
class Risk(Lenient):
    risk: str = ""
    category: str = ""
    severity: str = "Medium"
    mitigation: str = ""


class StrategicInitiative(Lenient):
    name: str = ""
    canvas_field: str = ""
    rationale: str = ""
    priority_score: float = 5.0


class Strategy(Lenient):
    strategic_purpose: str = ""
    why: str = ""
    what: str = ""
    how: str = ""
    process: str = ""
    people: str = ""
    platform: str = ""
    partners: str = ""
    project: str = ""
    product_value: str = ""
    performance_value: str = ""
    planet_value: str = ""
    protection: str = ""
    privacy: str = ""
    risks: list[Risk] = []
    shortlist: list[StrategicInitiative] = []
    trajectory: str = ""


# ----------------------------- roadmap -------------------------------
class Initiative(Lenient):
    id: str = ""
    name: str = ""
    description: str = ""
    canvas_field: str = ""
    objective: str = ""
    priority: str = "Medium"           # High | Medium | Low
    phase: str = PHASES[0]
    start_month: int = 0
    duration_months: int = 3
    budget_low: Optional[float] = None
    budget_high: Optional[float] = None
    budget_basis: str = "Indicative planning estimate - to be validated"
    owner_role: str = ""
    resources: list[str] = []
    dependencies: list[str] = []
    kpis: list[str] = []
    expected_value: str = ""
    risks: list[str] = []
    framework_links: list[str] = []
    quick_win: bool = False

    @model_validator(mode="before")
    @classmethod
    def _numbers(cls, d):
        if isinstance(d, dict):
            d = dict(d)
            for k in ("budget_low", "budget_high"):
                if k in d:
                    d[k] = parse_amount(d[k])
            for k in ("start_month", "duration_months"):
                if k in d:
                    p = parse_amount(d[k])
                    d[k] = int(p) if p is not None else (0 if k == "start_month" else 3)
        return d

    @property
    def end_month(self) -> int:
        return self.start_month + max(1, self.duration_months)


class Milestone(Lenient):
    name: str = ""
    month: int = 0
    phase: str = ""
    initiative_ids: list[str] = []


class Roadmap(Lenient):
    title: str = "Digital Transformation Roadmap"
    vision: str = ""
    currency: str = "EUR"
    horizon_months: int = 36
    initiatives: list[Initiative] = []
    milestones: list[Milestone] = []
    assumptions: list[str] = []
    disclaimer: str = ("Budgets are indicative planning estimates produced by an AI system and must be validated "
                       "by the company before any commitment.")


# ----------------------------- evaluation ----------------------------
class Issue(Lenient):
    severity: str = "Medium"          # High | Medium | Low
    category: str = ""
    message: str = ""
    initiative_id: str = ""


class Evaluation(Lenient):
    overall_score: float = 0.0
    dimension_scores: dict = {}
    issues: list[Issue] = []
    missing_information: list[str] = []
    recommendations: list[str] = []
    framework_coverage: dict = {}
    method: str = "deterministic"


# ----------------------------- orchestration -------------------------
class AgentTrace(BaseModel):
    agent: str
    role: str = ""
    status: str = "pending"            # pending | running | done | skipped | degraded | failed
    model: str = ""
    provider: str = ""
    tier: str = ""
    route_reason: str = ""
    call_status: str = ""              # ok | cached | fallback | demo | failed | none
    duration_s: float = 0.0
    input_summary: str = ""
    output_summary: str = ""
    error: str = ""
    note: str = ""
    llm_calls: int = 0


class AnalysisResult(BaseModel):
    id: str
    created_at: str = Field(default_factory=lambda: time.strftime("%Y-%m-%d %H:%M:%S"))
    input: BusinessInput
    mode: str = "balanced"
    demo: bool = False
    case: Optional[CaseAnalysis] = None
    retrieval: Optional[RetrievalResult] = None
    canvas: Optional[CanvasAnalysis] = None
    strategy: Optional[Strategy] = None
    roadmap: Optional[Roadmap] = None
    evaluation: Optional[Evaluation] = None
    traces: list[AgentTrace] = []
    calls: list[dict] = []
    summary: dict = {}
    optimisation_log: list[str] = []
    warnings: list[str] = []
    total_seconds: float = 0.0
