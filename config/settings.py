"""Central application settings: paths, environment variables and defaults.

All secrets are read from environment variables (.env). Nothing secret is ever
written to logs, exports or the UI (see utils/security.py).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")  # silently ignored if the file does not exist


def _env_bool(name: str, default: bool) -> bool:
    v = os.getenv(name)
    return default if v is None else v.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Paths:
    root: Path = ROOT
    corpus: Path = ROOT / "data" / "corpus"
    examples: Path = ROOT / "data" / "examples"
    vector_db: Path = ROOT / "data" / "vector_db"
    cache: Path = ROOT / "data" / "cache"
    history: Path = ROOT / "data" / "history"
    exports: Path = ROOT / "exports"
    documentation: Path = ROOT / "documentation"


@dataclass
class Settings:
    paths: Paths = field(default_factory=Paths)
    # --- RAG ---
    chunk_size: int = int(os.getenv("RAG_CHUNK_SIZE", "900"))        # characters
    chunk_overlap: int = int(os.getenv("RAG_CHUNK_OVERLAP", "150"))
    top_k: int = int(os.getenv("RAG_TOP_K", "5"))
    max_context_chars: int = int(os.getenv("RAG_MAX_CONTEXT_CHARS", "3500"))  # hard cap per prompt
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    # "auto": use sentence-transformers if installed, else the built-in lexical embedder
    embedding_backend: str = os.getenv("EMBEDDING_BACKEND", "auto")
    # --- LLM ---
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    ollama_host: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    gemini_fast_model: str = os.getenv("GEMINI_FAST_MODEL", "gemini-2.5-flash-lite")
    gemini_strong_model: str = os.getenv("GEMINI_STRONG_MODEL", "gemini-2.5-flash")
    groq_strong_model: str = os.getenv("GROQ_STRONG_MODEL", "llama-3.3-70b-versatile")
    groq_fast_model: str = os.getenv("GROQ_FAST_MODEL", "llama-3.1-8b-instant")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
    force_demo: bool = _env_bool("FORCE_DEMO_MODE", False)
    request_timeout: int = int(os.getenv("LLM_TIMEOUT_SECONDS", "90"))
    max_retries: int = int(os.getenv("LLM_MAX_RETRIES", "2"))
    # --- misc ---
    default_currency: str = os.getenv("DEFAULT_CURRENCY", "EUR")
    cache_enabled: bool = _env_bool("CACHE_ENABLED", True)


def get_settings() -> Settings:
    """Return a fresh Settings object (re-reads the environment)."""
    return Settings()
