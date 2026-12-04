"""Google Gemini via the public REST API (free tier available; limits can change)."""
from __future__ import annotations

import time

import requests

from llm.providers.base import Provider
from llm.types import LLMError, LLMRequest, LLMResponse

BASE = "https://generativelanguage.googleapis.com/v1beta"


class GeminiProvider(Provider):
    name = "gemini"

    def __init__(self, api_key: str, timeout: int = 90):
        super().__init__(timeout)
        self._key = api_key

    def is_configured(self) -> bool:
        return bool(self._key)

    def _headers(self):  # key travels in a header, never in the URL (keeps it out of logs)
        return {"x-goog-api-key": self._key, "Content-Type": "application/json"}

    def generate(self, model: str, req: LLMRequest) -> LLMResponse:
        gen_cfg = {"temperature": req.temperature, "maxOutputTokens": req.max_output_tokens}
        if req.json_mode:
            gen_cfg["responseMimeType"] = "application/json"
        body = {"contents": [{"role": "user", "parts": [{"text": req.prompt}]}],
                "systemInstruction": {"parts": [{"text": req.system}]}, "generationConfig": gen_cfg}
        t0 = time.time()
        try:
            r = requests.post(f"{BASE}/models/{model}:generateContent", json=body,
                              headers=self._headers(), timeout=self.timeout)
        except requests.Timeout as e:
            raise LLMError("timeout", "request timed out") from e
        except requests.RequestException as e:
            raise LLMError("network", type(e).__name__) from e
        if r.status_code != 200:
            raise self.map_http(r)
        data = r.json()
        try:
            text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError("bad_response", "no candidates returned (possibly blocked)") from e
        u = data.get("usageMetadata", {})
        return LLMResponse(text, self.name, model, time.time() - t0, u.get("promptTokenCount"),
                           u.get("candidatesTokenCount"))

    def health_check(self):
        if not self._key:
            return False, "GEMINI_API_KEY not set"
        try:
            r = requests.get(f"{BASE}/models?pageSize=1", headers=self._headers(), timeout=10)
            return (r.status_code == 200, "reachable, key accepted" if r.status_code == 200 else f"HTTP {r.status_code}")
        except requests.RequestException as e:
            return False, f"network error: {type(e).__name__}"
