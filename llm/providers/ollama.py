"""Ollama local provider (optional). Requires `ollama serve` and a pulled model."""
from __future__ import annotations

import time

import requests

from llm.providers.base import Provider
from llm.types import LLMError, LLMRequest, LLMResponse


class OllamaProvider(Provider):
    name = "ollama"

    def __init__(self, host: str, timeout: int = 180):
        super().__init__(timeout)
        self.host = host.rstrip("/")
        self._reachable: tuple[float, bool] | None = None

    def is_configured(self) -> bool:
        """Configured == server reachable (cached 30 s so the UI stays responsive)."""
        now = time.time()
        if self._reachable and now - self._reachable[0] < 30:
            return self._reachable[1]
        ok = self.health_check()[0]
        self._reachable = (now, ok)
        return ok

    def generate(self, model: str, req: LLMRequest) -> LLMResponse:
        body = {"model": model, "stream": False,
                "messages": [{"role": "system", "content": req.system}, {"role": "user", "content": req.prompt}],
                "options": {"temperature": req.temperature, "num_predict": req.max_output_tokens}}
        if req.json_mode:
            body["format"] = "json"
        t0 = time.time()
        try:
            r = requests.post(f"{self.host}/api/chat", json=body, timeout=self.timeout)
        except requests.Timeout as e:
            raise LLMError("timeout", "local model timed out") from e
        except requests.RequestException as e:
            raise LLMError("network", "Ollama not reachable") from e
        if r.status_code != 200:
            raise self.map_http(r)
        d = r.json()
        return LLMResponse(d.get("message", {}).get("content", ""), self.name, model, time.time() - t0,
                           d.get("prompt_eval_count"), d.get("eval_count"))

    def health_check(self):
        try:
            r = requests.get(f"{self.host}/api/tags", timeout=3)
            return (r.status_code == 200, "server reachable" if r.status_code == 200 else f"HTTP {r.status_code}")
        except requests.RequestException:
            return False, "Ollama server not running (optional provider)"

    def list_models(self) -> list[str]:
        try:
            return [m["name"] for m in requests.get(f"{self.host}/api/tags", timeout=3).json().get("models", [])]
        except Exception:
            return []
