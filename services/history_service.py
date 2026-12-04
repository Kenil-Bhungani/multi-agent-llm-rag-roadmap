"""Persist analyses as JSON so the dashboard can list, reload and compare them."""
from __future__ import annotations

import json
from pathlib import Path

from schemas.models import AnalysisResult


class HistoryService:
    def __init__(self, directory: Path):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)

    def save(self, r: AnalysisResult) -> Path:
        p = self.dir / f"{r.created_at[:10]}_{r.id}.json"
        p.write_text(r.model_dump_json(indent=1), encoding="utf-8")
        return p

    def list(self) -> list[dict]:
        rows = []
        for p in sorted(self.dir.glob("*.json"), reverse=True):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                rm = d.get("roadmap") or {}
                rows.append({"id": d["id"], "created_at": d["created_at"], "company": d["input"]["company_name"], "mode": d["mode"],
                             "demo": d["demo"], "initiatives": len(rm.get("initiatives", [])), "score": (d.get("evaluation") or {}).get("overall_score"),
                             "seconds": d.get("total_seconds"), "file": p.name})
            except (json.JSONDecodeError, KeyError):
                continue
        return rows

    def load(self, analysis_id: str) -> AnalysisResult | None:
        for p in self.dir.glob(f"*_{analysis_id}.json"):
            return AnalysisResult.model_validate_json(p.read_text(encoding="utf-8"))
        return None

    def delete_all(self) -> int:
        n = 0
        for p in self.dir.glob("*.json"):
            p.unlink(); n += 1
        return n
