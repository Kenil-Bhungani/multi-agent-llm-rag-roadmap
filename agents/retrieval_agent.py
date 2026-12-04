"""Retrieval / Framework Agent - non-generative by design (0 LLM calls): local semantic search,
framework classification and compact, source-tagged context."""
from __future__ import annotations

import time

from agents.base import PipelineContext
from agents.heuristics import GUIDE
from schemas.models import CANVAS_FIELDS, AgentTrace, FrameworkLink, Passage, RetrievalResult

ROLE_NOTE = {
    "wade2015": "Structures the Why / What / How to transform reading",
    "peter2018": "Provides the seven Digital Transformation Canvas action fields and guiding questions",
    "elia2024": "Provides strategic purpose, operational pillars (4Ps+Project), value and pitfalls (protection, privacy)",
}


class RetrievalAgent:
    name = "Retrieval"
    role = "Retrieves relevant framework passages from the local corpus, classifies them by framework and prepares compact context."

    def __init__(self, mm=None):
        self.mm = mm

    def queries(self, ctx: PipelineContext) -> list[str]:
        c = ctx.case
        drivers = " ".join(d.driver for d in c.why_drivers) or "reasons for digital transformation"
        qs = [f"why transform digitally: {drivers}", "what to transform: customer experience operational processes business models",
              "how to transform: roadmap implementation change management",
              "strategic purpose operational pillars process people platform partners project",
              "value product performance planet and pitfalls protection privacy"]
        qs += [f"{f} action field: {GUIDE[f]}" for f in CANVAS_FIELDS]
        return qs

    def run(self, ctx: PipelineContext, trace: AgentTrace) -> RetrievalResult:
        t0 = time.time()
        trace.status, trace.role, trace.call_status = "running", self.role, "none"
        r = ctx.retriever
        if not r.store.chunks:
            r.ensure_index()
        qs = self.queries(ctx)
        by_q, hits_cache = {}, 0
        for q in qs:
            by_q[q] = r.search(q, 2)
        # context selection: best passage per query first (coverage), then fill by score; hard budget
        picked, seen = [], set()
        for q, hs in by_q.items():
            for h in hs:
                if h["id"] not in seen:
                    seen.add(h["id"]); picked.append({**h, "query": q}); break
        for h in sorted((h for hs in by_q.values() for h in hs), key=lambda h: -h["score"]):
            if h["id"] not in seen:
                seen.add(h["id"]); picked.append({**h, "query": next(q for q, hs in by_q.items() if h in hs)})
        ctx_hits = picked
        context = r.build_context(sorted(ctx_hits, key=lambda h: -h["score"]), ctx.retriever.s.max_context_chars)
        links = []
        for key in ("wade2015", "peter2018", "elia2024"):
            ps = [p for p in ctx_hits if p["source_key"] == key]
            if ps:
                links.append(FrameworkLink(framework=ps[0]["framework"], citation=ps[0]["citation"], why_relevant=ROLE_NOTE[key],
                                           passage_ids=[p["id"] for p in ps]))
        res = RetrievalResult(queries=qs, passages=[Passage(**{k: p[k] for k in ("id", "citation", "page", "file", "framework", "score", "text", "query")}) for p in ctx_hits],
                              framework_links=links, context=context, index_info=r.status())
        trace.status, trace.duration_s = "done", round(time.time() - t0, 3)
        trace.model, trace.provider = "none (local vector search)", "local"
        trace.input_summary = f"{len(qs)} queries derived from the case analysis"
        trace.output_summary = f"{len(ctx_hits)} passages from {len(links)} frameworks; context {len(context)} chars (cap {r.s.max_context_chars})"
        return res

    @staticmethod
    def field_sources(res: RetrievalResult) -> dict[str, str]:
        """Best passage citation per canvas field (used to ground Canvas output)."""
        out = {}
        for p in res.passages:
            for f in CANVAS_FIELDS:
                if p.query.startswith(f) and f not in out:
                    out[f] = f"{p.citation}, p.{p.page}"
        return out
