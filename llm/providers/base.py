from __future__ import annotations

from abc import ABC, abstractmethod

import requests

from llm.types import LLMError, LLMRequest, LLMResponse
from utils.security import redact


class Provider(ABC):
    name = "base"

    def __init__(self, timeout: int = 90):
        self.timeout = timeout

    @abstractmethod
    def is_configured(self) -> bool: ...

    @abstractmethod
    def generate(self, model: str, req: LLMRequest) -> LLMResponse: ...

    @abstractmethod
    def health_check(self) -> tuple[bool, str]:
        """Cheap check that does not consume generation quota."""

    # shared HTTP error mapping --------------------------------------
    @staticmethod
    def map_http(resp: requests.Response) -> LLMError:
        retry = resp.headers.get("retry-after")
        try:
            retry_after = float(retry) if retry else None
        except ValueError:
            retry_after = None
        body = redact(resp.text[:700].replace("\n", " "))
        if resp.status_code == 429:
            kind = "quota" if "quota" in body.lower() and ("day" in body.lower() or "limit" in body.lower()) else "rate_limit"
            return LLMError(kind, f"HTTP 429: {body or 'rate limit/quota'}", retry_after)
        if resp.status_code in (401, 403):
            return LLMError("auth", f"HTTP {resp.status_code}: {body or 'credentials rejected'}")
        if resp.status_code == 404:
            return LLMError("unavailable", f"HTTP 404: {body or 'model not found / not available for this key'}")
        if resp.status_code >= 500:
            return LLMError("unavailable", f"HTTP {resp.status_code}: {body or 'provider error'}", retry_after)
        return LLMError("bad_response", f"HTTP {resp.status_code}: {body}")
