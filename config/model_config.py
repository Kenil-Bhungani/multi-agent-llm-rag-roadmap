"""Model catalogue. Quality and latency values are editable assumptions."""
from __future__ import annotations

from config.settings import Settings
from llm.types import ModelSpec


def build_catalogue(s: Settings) -> list[ModelSpec]:
    cat = [
        ModelSpec(
            f"gemini:{s.gemini_fast_model}",
            "gemini", s.gemini_fast_model,
            "economy", 3, 1, 900_000, "gemini-flash-lite"
        ),
        ModelSpec(
            f"gemini:{s.gemini_strong_model}",
            "gemini", s.gemini_strong_model,
            "strong", 4, 3, 900_000, "gemini-flash"
        ),
        ModelSpec(
            f"groq:{s.groq_strong_model}",
            "groq", s.groq_strong_model,
            "strong", 4, 2, 100_000, "gpt-oss-120b"
        ),
        ModelSpec(
            f"groq:{s.groq_fast_model}",
            "groq", s.groq_fast_model,
            "economy", 3, 1, 100_000, "gpt-oss-20b"
        ),
        ModelSpec(
            f"ollama:{s.ollama_model}",
            "ollama", s.ollama_model,
            "local", 2, 4, 8_000, "llama-3.2-3b",
            cost_note="local inference (no API cost; uses local CPU/RAM)"
        ),
    ]

    seen, out = set(), []
    for model in cat:
        if model.id not in seen:
            seen.add(model.id)
            out.append(model)

    return out


DEMO_SPEC = ModelSpec(
    "demo:heuristic",
    "demo",
    "rule-based-demo",
    "economy",
    1,
    1,
    10**9,
    "none",
    cost_note="no model - deterministic rules, NOT an LLM"
)