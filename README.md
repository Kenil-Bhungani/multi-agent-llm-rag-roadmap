# Roadmap Studio
### Multi-Agent, Multi-LLM RAG Platform for Digital Transformation Roadmap Generation

Roadmap Studio is an AI-powered application designed to transform business descriptions into structured digital transformation roadmaps. It combines specialised AI agents, Retrieval-Augmented Generation (RAG), multi-provider LLM orchestration and responsible AI principles to support strategic decision-making.

The platform analyses organisational contexts, identifies transformation opportunities, evaluates business capabilities and generates structured implementation roadmaps with initiatives, dependencies, timelines, budget estimates and measurable KPIs.

## Overview

Digital transformation requires organisations to align business objectives, technology investments, operational capabilities and strategic priorities.

Roadmap Studio addresses this challenge through an orchestrated multi-agent architecture that combines knowledge retrieval, analytical reasoning and structured roadmap generation.

The application uses a Streamlit interface to provide an interactive environment for business analysis, knowledge exploration, agent execution and roadmap generation.

## Key Features

### 1. Multi-Agent Architecture

The system uses specialised agents, each responsible for a specific stage of the transformation planning process:

- **Planner Agent:** Organises the analysis workflow and identifies required information.
- **Retrieval Agent:** Retrieves relevant knowledge from the configured document corpus.
- **Canvas Analysis Agent:** Analyses business capabilities and digital transformation dimensions.
- **Strategist Agent:** Identifies strategic priorities and transformation opportunities.
- **Roadmap Generator Agent:** Produces structured initiatives, milestones and implementation plans.
- **Evaluator Agent:** Evaluates roadmap consistency, dependencies, budget constraints and framework coverage.

### 2. Multi-LLM Orchestration

The platform supports multiple model providers through a configurable integration layer.

Supported integrations include:

- Google Gemini
- Groq
- Ollama for optional local model inference

The architecture supports model selection, provider routing, fallback handling and configurable model settings.

### 3. Retrieval-Augmented Generation

The RAG pipeline provides knowledge-grounded context to the AI agents.

Its capabilities include:

- Document ingestion and processing.
- Text extraction and chunking.
- Embedding generation where supported.
- Persistent vector indexing.
- Context retrieval.
- Integration of retrieved information into agent workflows.

The system supports FAISS-based vector retrieval and optional semantic embedding backends, with lexical retrieval fallback where configured.

### 4. Digital Transformation Frameworks

The platform incorporates digital transformation concepts and frameworks, including:

- Wade's Digital Business Strategy framework.
- Marc Peter's Digital Transformation Canvas.

These frameworks support structured analysis of organisational capabilities, strategic alignment and transformation opportunities.

### 5. Intelligent Roadmap Generation

The application generates structured transformation plans containing:

- Strategic initiatives.
- Implementation priorities.
- Dependencies.
- Indicative timelines.
- Milestones.
- Budget ranges.
- Key Performance Indicators (KPIs).

Generated roadmaps are intended to support planning and decision-making rather than replace professional business assessments.

### 6. Roadmap Evaluation

An evaluation layer performs automated checks on generated roadmaps, including:

- Structural consistency.
- Dependency validation.
- Budget constraint checks.
- Framework coverage.
- Strategic alignment.

### 7. Responsible AI

Responsible AI considerations are integrated into the project design.

Key considerations include:

- Human validation of AI-generated recommendations.
- Transparency around generated information.
- Environment-based API key management.
- GDPR considerations.
- Governance and accountability.
- Awareness of computational resource consumption.
- Indicative rather than guaranteed financial estimates.

## System Architecture

The application follows a modular architecture that separates agent orchestration, LLM integrations, knowledge retrieval, business logic and user interaction.

```text
                    BUSINESS INPUT
                          |
                          v
                  PLANNER AGENT
                          |
                          v
                   RETRIEVAL AGENT
                          |
                          v
                 KNOWLEDGE RETRIEVAL
                          |
                          v
               CANVAS ANALYSIS AGENT
                          |
                          v
                  STRATEGIST AGENT
                          |
                          v
               ROADMAP GENERATOR AGENT
                          |
                          v
                  EVALUATOR AGENT
                          |
                          v
                STRUCTURED ROADMAP
                          |
                          v
                  STREAMLIT UI
```

### Architectural Components

| Component | Responsibility |
|---|---|
| `agents/` | Specialised AI agents and orchestration |
| `config/` | Application settings and model configuration |
| `llm/` | LLM providers, routing and fallback mechanisms |
| `prompts/` | Reusable agent prompt templates |
| `rag/` | Document processing, indexing and retrieval |
| `schemas/` | Structured data models and validation |
| `services/` | Application services, analysis and exports |
| `tools/` | Agent tools and supporting integrations |
| `ui/` | Streamlit application and interface pages |
| `utils/` | Shared utilities, caching and security |
| `tests/` | Automated test suite |
| `documentation/` | Technical and Responsible AI documentation |
| `scripts/` | Supporting development and execution scripts |

## Technology Stack

**Programming Language**
- Python

**Artificial Intelligence and Machine Learning**
- Large Language Models
- Multi-Agent Systems
- Retrieval-Augmented Generation
- FAISS
- NumPy
- Sentence Transformers (optional)

**LLM Providers**
- Google Gemini
- Groq
- Ollama

**Application Development**
- Streamlit
- Pydantic
- Pandas
- Plotly

**Document Processing**
- PyMuPDF
- ReportLab

**Development and Testing**
- Git
- GitHub
- Pytest
- Python Virtual Environments

## Requirements

- Python 3.10–3.12
- 4–8 GB RAM recommended
- Internet connectivity for hosted LLM providers
- Gemini and/or Groq API credentials for live provider usage
- Ollama installation and a compatible local model for local inference

Actual resource requirements depend on the selected models and retrieval configuration.

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/Kenil-Bhungani/multi-agent-llm-rag-roadmap.git
cd multi-agent-llm-rag-roadmap
```

### 2. Create a Virtual Environment

**Windows PowerShell**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create your local environment file:

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS**

```bash
cp .env.example .env
```

Configure the required API credentials in `.env`.

Example:

```dotenv
GEMINI_API_KEY=
GROQ_API_KEY=

GEMINI_FAST_MODEL=your_fast_model
GEMINI_STRONG_MODEL=your_strong_model

GROQ_FAST_MODEL=your_fast_model
GROQ_STRONG_MODEL=your_strong_model

FORCE_DEMO_MODE=false
CACHE_ENABLED=true
```

Use model identifiers supported by your provider account and the application's configuration.

**Security:** Never commit `.env` or expose API keys, tokens or private credentials in source code.

### 5. Run the Application

```bash
streamlit run app.py
```

Open the local application:

```text
http://localhost:8501
```

## Knowledge Base and RAG Configuration

Roadmap Studio uses a configurable knowledge corpus to provide relevant context during business analysis.

The original reference documents and generated vector database are not distributed with the repository.

To configure your own knowledge base:

1. Obtain appropriate reference documents.
2. Add documents through the supported application workflow.
3. Process and index the documents.
4. Configure the retrieval backend.
5. Verify retrieved information through the RAG Explorer.

The application may use a lexical retrieval fallback when optional semantic embedding dependencies are unavailable.

## Testing

The project includes an automated test suite covering core application components and workflows.

Execute the tests using:

```bash
python -m pytest -q
```

**Development verification:** 44 automated tests passed in the original local development environment.

The tests use mocked LLM responses for offline verification. This does not guarantee that external API integrations, provider quotas or live model responses will always work.

## Responsible AI and Limitations

Roadmap Studio is designed as a decision-support prototype.

Important considerations:

- Generated recommendations require human review.
- Budget estimates are indicative and are not commercial quotations.
- Timelines depend on organisational circumstances and implementation capacity.
- External LLM providers may process submitted information according to their respective policies.
- Confidential business information should not be submitted without appropriate authorisation.
- The application does not currently provide production-grade user authentication or encryption at rest.
- Energy consumption and actual inference costs are not comprehensively measured.

For additional information, refer to the documentation in the `documentation/` directory.

## Project Context

Developed as part of the MSc Artificial Intelligence programme at **ECE Paris**, for the academic subject:

**Multi-LLM Architectures & Eco-Responsible AI**

Academic Year: 2026–2027

## Future Development

Potential development directions include:

- Enhanced agent coordination and orchestration.
- Improved retrieval and document-grounding mechanisms.
- Expanded LLM provider integrations.
- More comprehensive roadmap evaluation.
- Advanced observability and execution tracing.
- Reproducible performance and cost evaluation.
- Improved deployment and security capabilities.

## License

No open-source licence has currently been assigned to this project.

Unless a licence is added, the project remains subject to default copyright rules. Reuse, modification and redistribution are not automatically permitted.

## Author

**Kenil Bhungani**

MSc Artificial Intelligence Student  
ECE Paris, France

GitHub: [Kenil-Bhungani](https://github.com/Kenil-Bhungani)