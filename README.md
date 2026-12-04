# Roadmap Studio

**A Multi-Agent, Multi-LLM RAG Platform for Digital Transformation Roadmap Generation**

Roadmap Studio is a Streamlit application that transforms a business description into a structured digital transformation roadmap. It combines local Retrieval-Augmented Generation (RAG), specialised AI agents, multi-provider model routing and responsible AI principles.

## Project overview

The application follows this workflow:

`Business Input → Planner → Retrieval → Canvas Analysis → Strategist → Roadmap Generator → Evaluator`

Its objective is to help organisations structure digital transformation initiatives, identify gaps, define priorities and generate an indicative implementation roadmap.

## Key features

- **Multi-agent architecture:** Planner, Retrieval, Canvas Analysis, Strategist, Roadmap Generator and Evaluator.
- **Multi-LLM routing:** Gemini and Groq providers, with optional local Ollama integration.
- **Local RAG:** Retrieval from a configurable knowledge corpus using a persistent vector index.
- **Digital transformation frameworks:** Wade's framework and the Marc Peter Digital Transformation Canvas.
- **Roadmap generation:** Initiatives, dependencies, timelines, milestones, budget ranges and KPIs.
- **Evaluation:** Automated checks for consistency, budget constraints, dependencies and framework coverage.
- **Optimisation:** Caching, context limits, model selection, retry handling and conditional refinement.
- **Responsible AI:** Governance, GDPR considerations, transparency and sustainability principles.
- **Streamlit interface:** Interactive pages for analysis, RAG exploration, agent activity, roadmaps and model management.

## Architecture

| Component | Responsibility |
|---|---|
| `agents/` | Specialised agents and orchestration |
| `config/` | Application settings and model configuration |
| `llm/` | Provider integrations, model routing and fallback |
| `prompts/` | Reusable agent prompt templates |
| `rag/` | Document ingestion, chunking, embeddings and retrieval |
| `schemas/` | Structured data models |
| `services/` | Analysis, export and history services |
| `ui/` | Streamlit application and pages |
| `utils/` | Caching, security and text utilities |
| `tests/` | Automated test suite |
| `documentation/` | Architecture, experiments and Responsible AI documentation |

## Technology stack

- Python
- Streamlit
- Gemini API
- Groq API
- Optional Ollama
- FAISS / NumPy vector retrieval
- Sentence Transformers (optional semantic embedding backend)
- Pydantic
- Pytest

## Requirements

- Python 3.10–3.12
- 4–8 GB RAM recommended
- Internet connection for hosted LLM providers
- API keys for Gemini and/or Groq when using live provider mode

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/roadmap-studio-multi-llm-rag.git
cd roadmap-studio-multi-llm-rag
```

Create and activate a virtual environment:

**Windows PowerShell**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
python -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create your local environment file:

```bash
# Windows
Copy-Item .env.example .env

# macOS / Linux
cp .env.example .env
```

Add your own API keys to `.env`. Never commit this file.

## Model configuration

The project supports Gemini and Groq, with optional Ollama for local inference.

Example model configuration:

```dotenv
GEMINI_API_KEY=
GROQ_API_KEY=

GEMINI_FAST_MODEL=gemini-3.5-flash-lite
GEMINI_STRONG_MODEL=gemini-3.5-flash

GROQ_FAST_MODEL=openai/gpt-oss-20b
GROQ_STRONG_MODEL=openai/gpt-oss-120b

FORCE_DEMO_MODE=false
CACHE_ENABLED=true
```

Model availability and API quotas can change. Check the provider's current model catalogue and your account access if a model is unavailable.

## Running the application

```bash
streamlit run app.py
```

Open the local address displayed in the terminal, normally:

`http://localhost:8501`

For a demonstration, use the example business case included in `data/examples/example_case.txt`.

## Knowledge corpus

The application uses a local document corpus for retrieval.

The original reference PDFs and generated vector database are not included in this public repository. This avoids redistributing source materials without confirming their licences and keeps generated index files out of version control.

To use document-grounded retrieval:

1. Obtain the relevant reference documents with permission to use them.
2. Add them through the application's supported corpus workflow.
3. Rebuild the index from the application settings.
4. Verify retrieval results in the RAG Explorer.

The application may use a lexical fallback if the optional semantic embedding dependencies are unavailable.

## Testing

Run the automated test suite:

```bash
python -m pytest -q
```

**Development verification:** 44 automated tests passed in the local development environment. The test suite uses mocked LLM responses for offline testing; passing tests do not guarantee that every external provider interaction will work.

Gemini and Groq live provider calls were also tested during development.

## Responsible AI

Roadmap Studio incorporates responsible AI considerations into its design:

- Local retrieval to support source-grounded outputs.
- Explicit handling of missing information.
- Evaluation checks for roadmap consistency.
- Human review of generated recommendations.
- Environment-based API key management.
- Consideration of GDPR, governance and sustainability.
- Indicative budgets and timelines rather than guaranteed estimates.

Generated roadmaps should be reviewed by qualified business stakeholders before implementation. Do not submit confidential or personal information to external LLM providers without appropriate authorisation and safeguards.

See `documentation/responsible_ai.md` for further details.

## Current limitations

- Generated recommendations require human validation.
- Budget estimates are indicative, not commercial quotations.
- Semantic retrieval depends on the selected embedding backend and its availability.
- External model availability, quotas and behaviour depend on provider services.
- The application is a prototype and does not provide production-grade user authentication or encryption at rest.
- Energy consumption and actual inference costs are not comprehensively measured.

## Repository structure

```text
roadmap-studio-multi-llm-rag/
├── agents/
├── config/
├── data/
│   └── examples/
├── documentation/
├── exports/
├── llm/
├── prompts/
├── rag/
├── schemas/
├── scripts/
├── services/
├── tests/
├── tools/
├── ui/
├── utils/
├── .env.example
├── .gitignore
├── app.py
├── pytest.ini
├── requirements.txt
└── README.md
```

## Academic context

Developed as an MSc AI project for the subject **Multi-LLM Architectures & Eco-Responsible AI**, ECE Paris, academic year 2026–2027.

## License

No open-source licence has been added yet. Unless a licence is added, the default copyright rules apply; reuse and redistribution are not automatically permitted.