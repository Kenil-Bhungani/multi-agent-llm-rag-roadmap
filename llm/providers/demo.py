"""Demo provider: returns the agent's rule-based payload. It is NOT a language model and
every response it produces is flagged is_demo=True so the UI can label it."""
from __future__ import annotations

import json

from llm.providers.base import Provider
from llm.types import LLMRequest, LLMResponse


class DemoProvider(Provider):
    name = "demo"

    def is_configured(self) -> bool:
        return True

    def generate(self, model: str, req: LLMRequest) -> LLMResponse:
        payload = req.demo_payload if req.demo_payload is not None else {}
        return LLMResponse(json.dumps(payload, ensure_ascii=False), "demo", "rule-based-demo", 0.0, None, None, is_demo=True)

    def health_check(self):
        return True, "built-in (no network, no LLM)"
