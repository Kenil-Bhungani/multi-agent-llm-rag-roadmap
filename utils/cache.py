"""Tiny JSON disk cache with hit/miss statistics (used for retrieval + agent outputs)."""
from __future__ import annotations

import json
import time
from pathlib import Path


class DiskCache:
    def __init__(self, directory: Path, enabled: bool = True):
        self.dir = Path(directory)
        self.enabled = enabled
        self.hits = 0
        self.misses = 0
        self.dir.mkdir(parents=True, exist_ok=True)

    def _path(self, namespace: str, key: str) -> Path:
        return self.dir / f"{namespace}__{key}.json"

    def get(self, namespace: str, key: str):
        if not self.enabled:
            return None
        p = self._path(namespace, key)
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                self.hits += 1
                return data["value"]
            except (json.JSONDecodeError, KeyError, OSError):
                p.unlink(missing_ok=True)  # corrupted entry -> treat as miss
        self.misses += 1
        return None

    def set(self, namespace: str, key: str, value) -> None:
        if not self.enabled:
            return
        self._path(namespace, key).write_text(
            json.dumps({"ts": time.time(), "value": value}, ensure_ascii=False), encoding="utf-8")

    def clear(self, namespace: str | None = None) -> int:
        n = 0
        for p in self.dir.glob(f"{namespace}__*.json" if namespace else "*__*.json"):
            p.unlink(missing_ok=True)
            n += 1
        return n

    def stats(self) -> dict:
        files = list(self.dir.glob("*__*.json"))
        return {"entries": len(files), "bytes": sum(f.stat().st_size for f in files),
                "hits": self.hits, "misses": self.misses}
