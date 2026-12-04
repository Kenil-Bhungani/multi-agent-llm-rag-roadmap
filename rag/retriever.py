"""High-level retrieval: build-once / reload index, budgeted context, cached queries."""
from __future__ import annotations

import time
from pathlib import Path

from config.settings import Settings, get_settings
from rag.chunking import chunk_documents
from rag.embeddings import get_embedder
from rag.ingestion import corpus_fingerprint, load_documents
from rag.vector_store import VectorStore
from utils.cache import DiskCache
from utils.text import sha


class Retriever:
    def __init__(self, settings: Settings | None = None, cache: DiskCache | None = None):
        self.s = settings or get_settings()
        self.store = VectorStore(self.s.paths.vector_db)
        self.cache = cache or DiskCache(self.s.paths.cache, self.s.cache_enabled)
        self.embedder = None
        self.embedder_note = ""
        self.last_build_seconds: float | None = None
        self.loaded_from_disk = False
        self.retrieval_cache_hits = 0

    # ---- lifecycle ----------------------------------------------------
    def ensure_index(self, force_rebuild: bool = False) -> str:
        """Load the persisted index if it matches the corpus, otherwise build it once."""
        fp = corpus_fingerprint(self.s.paths.corpus)
        if not force_rebuild and self.store.exists:
            self.store.load()
            if self.store.manifest.get("corpus_fingerprint") == fp and self._attach_embedder():
                self.loaded_from_disk = True
                return "loaded"
        self.build(fp)
        return "built"

    def _attach_embedder(self) -> bool:
        """Re-create the embedder the index was built with; False => index must be rebuilt."""
        built_with = self.store.manifest.get("embedder", "")
        emb, note = get_embedder(self.s.embedding_backend, self.s.embedding_model)
        if emb.name != built_with:
            return False
        emb.load(self.s.paths.vector_db)
        self.embedder, self.embedder_note = emb, note
        return True

    def build(self, fingerprint: str | None = None) -> None:
        t0 = time.time()
        docs = load_documents(self.s.paths.corpus, roles=("knowledge",))
        if not docs:
            raise FileNotFoundError(f"No framework PDFs found in {self.s.paths.corpus}")
        chunks = chunk_documents(docs, self.s.chunk_size, self.s.chunk_overlap)
        emb, note = get_embedder(self.s.embedding_backend, self.s.embedding_model)
        emb.fit([c.text for c in chunks])
        vectors = emb.embed([c.text for c in chunks])
        self.store.clear()
        self.store.build(chunks, vectors, {
            "corpus_fingerprint": fingerprint or corpus_fingerprint(self.s.paths.corpus),
            "embedder": emb.name, "semantic_embeddings": bool(emb.semantic),
            "documents": [d.path.name for d in docs], "chunk_size": self.s.chunk_size,
            "chunk_overlap": self.s.chunk_overlap})
        emb.save(self.s.paths.vector_db)
        self.embedder, self.embedder_note = emb, note
        self.cache.clear("retrieval")  # cached results refer to the old index
        self.last_build_seconds = round(time.time() - t0, 2)
        self.loaded_from_disk = False

    # ---- query ----------------------------------------------------------
    def search(self, query: str, k: int | None = None, source_keys: list[str] | None = None) -> list[dict]:
        """Return [{text, score, citation, page, file, framework, id}] sorted by score."""
        if self.embedder is None:
            self.ensure_index()
        k = k or self.s.top_k
        key = sha(query, str(k), ",".join(source_keys or []), self.store.manifest.get("built_at", ""))
        cached = self.cache.get("retrieval", key)
        if cached is not None:
            self.retrieval_cache_hits += 1
            return cached
        raw = self.store.search(self.embedder.embed([query])[0], k * 3 if source_keys else k)
        hits = []
        for ch, score in raw:
            if source_keys and ch["source_key"] not in source_keys:
                continue
            hits.append({**ch, "score": round(score, 4)})
        hits = hits[:k]
        self.cache.set("retrieval", key, hits)
        return hits

    def multi_search(self, queries: list[str], k_each: int = 3) -> list[dict]:
        """Union of several queries, de-duplicated by chunk id, best score kept."""
        best: dict[str, dict] = {}
        for q in queries:
            for h in self.search(q, k_each):
                if h["id"] not in best or h["score"] > best[h["id"]]["score"]:
                    best[h["id"]] = h
        return sorted(best.values(), key=lambda h: -h["score"])

    def build_context(self, hits: list[dict], max_chars: int | None = None) -> str:
        """Compact, source-tagged context block with a hard character budget."""
        budget = max_chars or self.s.max_context_chars
        parts, used = [], 0
        for h in hits:
            block = f"[{h['citation']}, p.{h['page']}] {h['text']}"
            if used + len(block) > budget:
                block = block[: max(0, budget - used)]
                if len(block) > 80:
                    parts.append(block)
                break
            parts.append(block)
            used += len(block)
        return "\n\n".join(parts)[:budget]   # hard cap including separators

    def status(self) -> dict:
        m = self.store.manifest if self.store.chunks else {}
        return {"ready": bool(self.store.chunks), "chunks": len(self.store.chunks),
                "loaded_from_disk": self.loaded_from_disk, "last_build_seconds": self.last_build_seconds,
                "retrieval_cache_hits": self.retrieval_cache_hits, **{k: m.get(k) for k in
                ("embedder", "semantic_embeddings", "backend", "built_at", "documents", "dim")}}
