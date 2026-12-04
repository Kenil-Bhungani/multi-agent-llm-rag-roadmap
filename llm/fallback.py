"""Execution with retry, rate-limit handling and ordered provider fallback."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from llm.types import LLMError, LLMRequest, LLMResponse, ModelSpec

MAX_SLEEP = 20.0


@dataclass
class Attempt:
    model: str
    provider: str
    outcome: str            # ok | <error kind>
    detail: str = ""


@dataclass
class ExecResult:
    response: LLMResponse
    spec: ModelSpec
    attempts: list[Attempt] = field(default_factory=list)

    @property
    def fell_back(self) -> bool:
        return len(self.attempts) > 1


class AllModelsFailed(Exception):
    """Raised when every live model in the ordered fallback chain fails."""

    def __init__(self, attempts: list[Attempt]):
        self.attempts = attempts
        if attempts:
            detail = "; ".join(
                f"{a.provider}/{a.model}: {a.outcome}"
                + (f" ({a.detail})" if a.detail else "")
                for a in attempts
            )
        else:
            detail = "no model attempts were made"
        super().__init__(f"All configured live models failed: {detail}")


def execute_with_fallback(chain: list[ModelSpec], providers: dict, req: LLMRequest, max_retries: int = 2,
                          sleep=time.sleep, on_unavailable=None) -> ExecResult:
    """Try each model in order. Retry transient errors with exponential backoff (honouring
    Retry-After, capped); give up on a model immediately for auth/quota/not-found errors."""
    attempts: list[Attempt] = []
    for spec in chain:
        prov = providers[spec.provider]
        for n in range(max_retries + 1):
            try:
                resp = prov.generate(spec.model, req)
                attempts.append(Attempt(spec.model, spec.provider, "ok"))
                return ExecResult(resp, spec, attempts)
            except LLMError as e:
                transient = e.kind in ("rate_limit", "timeout", "network", "unavailable")
                if transient and n < max_retries:
                    sleep(min(e.retry_after or 2 ** (n + 1), MAX_SLEEP))
                    continue
                attempts.append(Attempt(spec.model, spec.provider, e.kind, str(e)[:500]))
                if e.kind in ("auth", "quota", "unavailable") and on_unavailable:
                    on_unavailable(spec, e.kind)
                break
    raise AllModelsFailed(attempts)
