# Architecture

## Layers
| Layer | Package | Responsibility |
|---|---|---|
| Presentation | `app.py`, `ui/` | Streamlit pages; talks only to `services/` |
| Application services | `services/` | `AnalysisService` (API-ready boundary), history, exports |
| Agents | `agents/` | Six agents + orchestrator + shared rule-based logic (`heuristics.py`) |
| RAG | `rag/` | Ingestion, chunking, embeddings, persistent vector store, retriever |
| LLM | `llm/`, `config/model_config.py` | Providers (Gemini, Groq, Ollama, Demo), router, fallback, model manager |
| Contracts | `schemas/`, `prompts/` | Pydantic outputs; reusable prompt templates |
| Cross-cutting | `utils/`, `config/` | Cache, text helpers, secret redaction, settings |

## Data flow
```
User input / PDF
   -> Planner (economical model; condenses long documents conditionally)
   -> Retrieval agent (local vector search, 0 LLM calls, context capped)
   -> Canvas Analysis (7 fields)  -> Strategist (purpose, 4Ps+Project, value, pitfalls)
   -> Roadmap Generator: DRAFT (economical) -> deterministic evaluation
        -> REFINEMENT (strong model, only if findings or quality mode)
   -> Evaluator (deterministic checks always; LLM critique conditionally)
   -> history JSON, roadmap CSV/PDF
```
Every LLM call passes through `ModelManager.complete()`: route -> cache lookup -> execute with retry/fallback -> record.

## RAG design (justifications)
* **Corpus**: the three framework PDFs. The Bikeshop PDF is classified `business_input` and is never indexed.
* **Chunking**: paragraph-aware packing, 900 characters with 150 overlap; page and source metadata on every chunk. Small chunks keep injected context short; overlap preserves sentences cut at boundaries.
* **Embeddings**: `all-MiniLM-L6-v2` (sentence-transformers) when installed; otherwise a dependency-free lexical hashed TF-IDF embedder. The index manifest records which one built it, and the app rebuilds automatically if the embedder changes. The lexical fallback is keyword-based, not semantic - the UI says so.
* **Vector store**: FAISS `IndexFlatIP` over normalised vectors (cosine); NumPy fallback. 190 chunks, so exact search is instantaneous and an approximate index would add complexity without benefit.
* **Persistence**: `data/vector_db/` holds `index.faiss`, `chunks.json`, `manifest.json` (corpus fingerprint, embedder, build time). Start-up loads; it rebuilds only if the fingerprint or embedder differs or on request (Settings).
* **Context budget**: best passage per query first (coverage), then by score, cut at `RAG_MAX_CONTEXT_CHARS`.

## Routing
`score = quality fit + latency + eco/mode bias + token fit + quota spreading`. Required quality = round(0.6 x complexity + 0.4 x criticality) shifted by mode (economy -1, quality +1). Under-qualified models are penalised three times as hard as over-qualified ones. Each decision stores a human-readable reason. Quality and latency numbers are configurable assumptions, not benchmarks.

| Agent / task | complexity / criticality | Typical choice (balanced) |
|---|---|---|
| Planner (extraction) | 2 / 2 | economy (Groq Llama 3.1 8B or Gemini Flash-Lite) |
| Document condensation | 1 / 2 | economy |
| Canvas analysis | 3 / 3 | economy or mid |
| Strategist | 4 / 4 | strong (Gemini Flash or Llama 3.3 70B) |
| Roadmap draft | 3 / 2 | economy |
| Roadmap refinement | 5 / 5 | strong |
| Evaluator critique | 3 / 3 | economy or mid |

Genuine multi-LLM: the catalogue contains distinct model families (Gemini Flash-Lite, Gemini Flash, Llama 3.3 70B, Llama 3.1 8B, Llama 3.2 3B). With only a Gemini key, two different Gemini models are used; the Model Management page reports the number of distinct families available and warns when it is below two.

## Fallback
Transient errors are retried with exponential backoff (Retry-After honoured, capped at 20 s). Auth, quota and 404 errors disable the model for the session and move down the ranked chain. If every model fails, the agent returns rule-based output flagged `degraded` and a warning is shown.

## Optimisation features
Persistent index; shared prompt templates; capped context; retrieval cache; agent-output cache keyed by agent, task, prompt, mode and model; conditional summarisation, refinement and critique; two-stage generation; routing by complexity; retry/backoff; call, cache, latency and provider-reported token tracking. Cost is never estimated (free tiers, no verified pricing).

## Not implemented
REST API (FastAPI) - the service layer is shaped for it; Part 2 governance components (design only); authentication; encryption at rest.
