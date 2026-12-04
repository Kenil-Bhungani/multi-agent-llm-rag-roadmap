"""Runs the example case in DEMO mode in an isolated temp workspace and records REAL measurements
(index build/reload time, retrieval time, pipeline time per mode, cache effect). Also writes the
sample outputs to data/examples/sample_output/.  Usage: python scripts/run_demo_and_collect_metrics.py"""
from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import Paths, Settings  # noqa: E402
from rag.retriever import Retriever  # noqa: E402
from services.analysis_service import AnalysisService  # noqa: E402
from services.export_service import roadmap_csv, roadmap_pdf  # noqa: E402


def main():
    tmp = Path(tempfile.mkdtemp())
    s = Settings(paths=Paths(vector_db=tmp / "v", cache=tmp / "c", history=tmp / "h", exports=tmp / "e"))
    s.gemini_api_key = s.groq_api_key = ""
    m: dict = {"environment": "demo mode (no API keys); lexical embedder fallback unless sentence-transformers installed"}
    r = Retriever(s)
    t = time.time(); r.ensure_index(); m["index_build_s"] = round(time.time() - t, 2)
    m["chunks"], m["embedder"], m["vector_backend"] = len(r.store.chunks), r.store.manifest["embedder"], r.store.manifest["backend"]
    m["documents"] = r.store.manifest["documents"]
    r2 = Retriever(s, r.cache); t = time.time(); status = r2.ensure_index(); m["index_reload_s"], m["second_start"] = round(time.time() - t, 3), status
    queries = {"Why transform": "why should a company transform digitally customer pressure competition",
               "Canvas fields": "seven action fields customer centricity cloud and data process engineering",
               "Pillars/pitfalls": "process people platform partners protection privacy pitfalls",
               "Roadmap": "digital roadmap implementation phases change management"}
    m["retrieval"] = []
    for name, q in queries.items():
        t = time.time(); h = r2.search(q, 5); dt = (time.time() - t) * 1000
        m["retrieval"].append({"query": name, "ms": round(dt, 1), "top_score": h[0]["score"], "sources": sorted({x["citation"] for x in h})})
    svc = AnalysisService(s, demo=True)
    biz = svc.example_input()
    m["pipeline"] = {}
    for mode in ("economy", "balanced", "quality"):
        svc.cache.clear("agent")
        res = svc.analyse(biz, mode)
        m["pipeline"][mode] = {"seconds": res.total_seconds, "model_calls_recorded": res.summary["total_calls"], "demo_calls": res.summary["demo_calls"],
                               "live_llm_calls": res.summary["live_llm_calls"], "initiatives": len(res.roadmap.initiatives), "evaluator_score": res.evaluation.overall_score,
                               "findings": len(res.evaluation.issues), "log": res.optimisation_log}
    t0 = time.time(); again = svc.analyse(biz, "quality")
    m["repeat_run_quality"] = {"seconds": again.total_seconds, "cached_calls": again.summary["cached"], "cache_hits": again.summary["cache_hits_this_run"]}
    out = ROOT / "data" / "examples" / "sample_output"
    out.mkdir(parents=True, exist_ok=True)
    (out / "bikeshop_demo_analysis.json").write_text(again.model_dump_json(indent=1), encoding="utf-8")
    (out / "bikeshop_demo_roadmap.csv").write_bytes(roadmap_csv(again.roadmap))
    (out / "bikeshop_demo_roadmap.pdf").write_bytes(roadmap_pdf(again))
    m["sample_output_note"] = "DEMO MODE (rule-based, not LLM) output on the supplied Bikeshop business document."
    (ROOT / "documentation" / "experiments.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print(json.dumps(m, indent=2)[:3000])


if __name__ == "__main__":
    main()
