"""Persistent local vector store.

FAISS (IndexFlatIP over L2-normalised vectors = cosine similarity) when available,
otherwise a NumPy matrix. Both are saved to disk next to chunks.json and a manifest
that records the corpus fingerprint, so the index is built ONCE and reloaded later.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from rag.chunking import Chunk

try:
    import faiss  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    faiss = None


class VectorStore:
    def __init__(self, directory: Path):
        self.dir = Path(directory)
        self.chunks: list[dict] = []
        self.matrix: np.ndarray | None = None
        self.index = None
        self.manifest: dict = {}

    # ---- persistence -------------------------------------------------
    @property
    def exists(self) -> bool:
        return (self.dir / "manifest.json").exists() and (self.dir / "chunks.json").exists()

    def build(self, chunks: list[Chunk], vectors: np.ndarray, manifest: dict) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        self.chunks = [c.to_dict() for c in chunks]
        self.matrix = np.ascontiguousarray(vectors, dtype=np.float32)
        (self.dir / "chunks.json").write_text(json.dumps(self.chunks, ensure_ascii=False), encoding="utf-8")
        backend = "faiss" if faiss is not None else "numpy"
        if faiss is not None:
            self.index = faiss.IndexFlatIP(self.matrix.shape[1])
            self.index.add(self.matrix)
            faiss.write_index(self.index, str(self.dir / "index.faiss"))
        else:
            np.save(self.dir / "vectors.npy", self.matrix)
        self.manifest = {**manifest, "n_chunks": len(chunks), "dim": int(self.matrix.shape[1]),
                         "backend": backend, "built_at": time.strftime("%Y-%m-%d %H:%M:%S")}
        (self.dir / "manifest.json").write_text(json.dumps(self.manifest, indent=2), encoding="utf-8")

    def load(self) -> None:
        self.manifest = json.loads((self.dir / "manifest.json").read_text(encoding="utf-8"))
        self.chunks = json.loads((self.dir / "chunks.json").read_text(encoding="utf-8"))
        if self.manifest.get("backend") == "faiss" and faiss is not None:
            self.index = faiss.read_index(str(self.dir / "index.faiss"))
        elif (self.dir / "vectors.npy").exists():
            self.matrix = np.load(self.dir / "vectors.npy")
        else:
            raise RuntimeError("index was built with FAISS but faiss is not installed; rebuild the index")

    def clear(self) -> None:
        for f in self.dir.glob("*"):
            if f.name != ".gitkeep":
                f.unlink()
        self.chunks, self.matrix, self.index, self.manifest = [], None, None, {}

    # ---- search ------------------------------------------------------
    def search(self, qvec: np.ndarray, k: int) -> list[tuple[dict, float]]:
        q = np.ascontiguousarray(qvec.reshape(1, -1), dtype=np.float32)
        k = min(k, len(self.chunks))
        if self.index is not None:
            scores, ids = self.index.search(q, k)
            pairs = zip(ids[0], scores[0])
        else:
            sims = (self.matrix @ q[0])
            top = np.argsort(-sims)[:k]
            pairs = ((i, sims[i]) for i in top)
        return [(self.chunks[int(i)], float(s)) for i, s in pairs if i >= 0]
