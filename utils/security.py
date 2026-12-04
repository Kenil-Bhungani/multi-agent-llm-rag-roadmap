"""Helpers that keep secrets out of logs, UI and exports."""
from __future__ import annotations

import re

_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),      # Google API keys
    re.compile(r"gsk_[0-9A-Za-z]{20,}"),          # Groq keys
    re.compile(r"(?i)(api[_-]?key|token|secret)\s*[=:]\s*\S+"),
    re.compile(r"(?i)key=[0-9A-Za-z_\-]{10,}"),
]


def mask_key(key: str) -> str:
    """Return a safe representation of a key ('configured' / 'missing'). Never the key."""
    return "configured" if key else "missing"


def redact(text: str) -> str:
    """Remove anything that looks like a credential from a string."""
    for p in _PATTERNS:
        text = p.sub("[REDACTED]", text)
    return text
