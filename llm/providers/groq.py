"""Groq via its OpenAI-compatible REST endpoint (free tier available; limits can change)."""
from __future__ import annotations

import time

import requests

from llm.providers.base import Provider
from llm.types import LLMError, LLMRequest, LLMResponse

BASE = "https://api.groq.com/openai/v1"


class GroqProvider(Provider):
    name = "groq"

    def __init__(self, api_key: str, timeout: int = 90):
        super().__init__(timeout)
        self._key = api_key

    def is_configured(self) -> bool:
        return bool(self._key)

    def _headers(self):
        return {"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"}

    def generate(self, model: str, req: LLMRequest) -> LLMResponse:
        body = {"model": model, "temperature": req.temperature, "max_tokens": req.max_output_tokens,
                "messages": [{"role": "system", "content": req.system}, {"role": "user", "content": req.prompt}]}
        if req.json_mode:
            body["response_format"] = {"type": "json_object"}
        t0 = time.time()
        try:
            r = requests.post(f"{BASE}/chat/completions", json=body, headers=self._headers(), timeout=self.timeout)
        except requests.Timeout as e:
            raise LLMError("timeout", "request timed out") from e
        except requests.RequestException as e:
            raise LLMError("network", type(e).__name__) from e
        if r.status_code != 200:
            raise self.map_http(r)
        data = r.json()
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError("bad_response", "unexpected response shape") from e
        u = data.get("usage", {})
        return LLMResponse(text, self.name, model, time.time() - t0, u.get("prompt_tokens"), u.get("completion_tokens"))

    def health_check(self):
        if not self._key:
            return False, "GROQ_API_KEY not set"
        try:
            r = requests.get(f"{BASE}/models", headers=self._headers(), timeout=10)
            return (r.status_code == 200, "reachable, key accepted" if r.status_code == 200 else f"HTTP {r.status_code}")
        except requests.RequestException as e:
            return False, f"network error: {type(e).__name__}"
