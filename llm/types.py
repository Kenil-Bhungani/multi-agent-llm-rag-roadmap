"""Shared LLM data types."""
from __future__ import annotations

from dataclasses import dataclass, field


class LLMError(Exception):
    """Provider failure. kind: rate_limit | quota | auth | unavailable | timeout | network | bad_response"""

    def __init__(self, kind: str, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.kind = kind
        self.retry_after = retry_after


@dataclass
class LLMRequest:
    system: str
    prompt: str
    json_mode: bool = True
    temperature: float = 0.3
    max_output_tokens: int = 4096
    demo_payload: dict | None = None      # used ONLY by the demo provider (heuristic output)


@dataclass
class LLMResponse:
    text: str
    provider: str
    model: str
    latency_s: float
    prompt_tokens: int | None = None      # None => provider did not report usage
    completion_tokens: int | None = None
    is_demo: bool = False


@dataclass
class TaskProfile:
    """Describes a task so the router can pick a model."""
    agent: str
    task: str                 # extraction | classification | summarization | analysis | strategy | generation | refinement | evaluation
    complexity: int           # 1 (trivial) .. 5 (hard reasoning)
    criticality: int          # 1 (throw-away) .. 5 (final deliverable)
    est_input_tokens: int = 0
    est_output_tokens: int = 800


@dataclass
class ModelSpec:
    id: str                   # unique key, e.g. "groq:llama-3.3-70b-versatile"
    provider: str             # gemini | groq | ollama | demo
    model: str                # provider model name
    tier: str                 # economy | strong | local
    quality: int              # 1..5 - configured ASSUMPTION used by the router, not a benchmark
    latency: int              # 1 (fast) .. 5 (slow) - configured assumption
    max_input_tokens: int
    family: str               # underlying model family (used to prove models are genuinely different)
    cost_note: str = "free tier (quota-limited; no price data used)"
    price_per_1m_in: float | None = None    # None => unknown; cost is never estimated without it
    price_per_1m_out: float | None = None


@dataclass
class RouteDecision:
    chosen: ModelSpec
    fallbacks: list[ModelSpec]
    reason: str
    simulated: bool = False   # True in demo mode: shows what the router WOULD pick
    scores: dict = field(default_factory=dict)
