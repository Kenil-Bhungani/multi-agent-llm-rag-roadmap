"""Embedding backends.

* SentenceTransformerEmbedder - all-MiniLM-L6-v2 (preferred; ~90 MB, CPU friendly).
* LexicalEmbedder - dependency-free fallback (hashed uni+bi-gram TF-IDF, numpy only).
  It is a *lexical* representation, not a semantic one. It is used automatically
  when sentence-transformers or the model download is unavailable, and the UI shows
  which backend built the index.
"""
from __future__ import annotations

import json
import math
import re
import zlib
from pathlib import Path

import numpy as np

_STOP = set("a an and are as at be by for from has have in is it its of on or that the this to was were will with we our you your their they them i not but can may more most also into than then these those which who how what why".split())


def _tokens(text: str) -> list[str]:
    words = [w for w in re.findall(r"[a-zA-Z][a-zA-Z\-']+", text.lower()) if w not in _STOP and len(w) > 2]
    words = [w[:-1] if w.endswith("s") and len(w) > 4 else w for w in words]  # crude plural stemming
    return words + [f"{a}_{b}" for a, b in zip(words, words[1:])]


class LexicalEmbedder:
    name = "lexical-hashed-tfidf"
    semantic = False

    def __init__(self, dim: int = 2048):
        self.dim = dim
        self.idf = np.ones(dim, dtype=np.float32)

    def _hash(self, tok: str) -> tuple[int, float]:
        h = zlib.crc32(tok.encode())
        return h % self.dim, 1.0 if (h >> 31) & 1 else -1.0

    def _tf(self, text: str) -> np.ndarray:
        v = np.zeros(self.dim, dtype=np.float32)
        for t in _tokens(text):
            i, s = self._hash(t)
            v[i] += s
        return np.sign(v) * np.log1p(np.abs(v))

    def fit(self, texts: list[str]) -> None:
        df = np.zeros(self.dim, dtype=np.float32)
        for t in texts:
            df += (self._tf(t) != 0).astype(np.float32)
        self.idf = (np.log((1 + len(texts)) / (1 + df)) + 1).astype(np.float32)

    def embed(self, texts: list[str]) -> np.ndarray:
        m = np.vstack([self._tf(t) * self.idf for t in texts]) if texts else np.zeros((0, self.dim), np.float32)
        norms = np.linalg.norm(m, axis=1, keepdims=True)
        return (m / np.maximum(norms, 1e-9)).astype(np.float32)

    def save(self, folder: Path) -> None:
        np.save(Path(folder) / "idf.npy", self.idf)

    def load(self, folder: Path) -> None:
        self.idf = np.load(Path(folder) / "idf.npy")


class SentenceTransformerEmbedder:
    semantic = True

    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer  # heavy import, lazy

        self.model = SentenceTransformer(model_name)
        self.name = model_name
        self.dim = self.model.get_sentence_embedding_dimension()

    def fit(self, texts):  # nothing to fit
        return None

    def embed(self, texts: list[str]) -> np.ndarray:
        return np.asarray(self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False), dtype=np.float32)

    def save(self, folder):
        return None

    def load(self, folder):
        return None


def get_embedder(backend: str = "auto", model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
    """Return (embedder, note). Falls back to the lexical embedder with an explicit note."""
    if backend in ("auto", "sentence-transformers"):
        try:
            return SentenceTransformerEmbedder(model_name), "sentence-transformers"
        except Exception as exc:  # ImportError, network failure, missing model ...
            if backend == "sentence-transformers":
                raise
            return LexicalEmbedder(), f"fallback to lexical embedder ({type(exc).__name__})"
    return LexicalEmbedder(), "lexical embedder (forced)"
