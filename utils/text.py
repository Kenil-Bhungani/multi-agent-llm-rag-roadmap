"""Small text utilities shared across modules."""
from __future__ import annotations

import hashlib
import json
import re


def estimate_tokens(text: str) -> int:
    """Rough token estimate (~4 chars/token). Used ONLY for routing decisions,
    never reported as measured usage."""
    return max(1, len(text) // 4)


def sha(*parts: str, n: int = 16) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p.encode("utf-8", "ignore"))
        h.update(b"\x00")
    return h.hexdigest()[:n]


def clean_text(text: str) -> str:
    """Normalise extracted PDF text: de-hyphenate, drop control chars, collapse blanks."""
    text = text.replace("\u00ad", "").replace("\x07", " ").replace("\xa0", " ")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)            # re-join hyphenated line breaks
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def shorten(text: str, n: int = 160) -> str:
    text = re.sub(r"\s+", " ", str(text)).strip()
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def extract_json(text: str):
    """Parse a JSON object from an LLM reply (handles ```json fences and chatter)."""
    if text is None:
        raise ValueError("empty response")
    t = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if fence:
        t = fence.group(1).strip()
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    start, end = t.find("{"), t.rfind("}")
    if start != -1 and end > start:
        candidate = t[start : end + 1]
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            candidate = re.sub(r",\s*([}\]])", r"\1", candidate)  # trailing commas
            return json.loads(candidate)
    raise ValueError("no JSON object found in response")
