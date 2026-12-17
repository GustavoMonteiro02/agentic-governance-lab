# AI Governance Agent Workbench

An agentic AI portfolio project that started as a Gemini chat MVP and evolved into an **AI governance / AI law agent workbench**.

It demonstrates:

- Gemini chat provider
- Qdrant vector database
- metadata-aware RAG
- real hybrid retrieval: dense vector search + lexical keyword candidate retrieval + RRF fusion
- hybrid reranking: vector score + metadata score + optional Gemini reranker score
- LangGraph agent orchestration with sequential fallback
- typed tool-calling layer
- structured outputs with Pydantic
- guardrails for grounded legal/governance answers
- human-in-the-loop review decision
- observability/tracing dashboard endpoints
- document upload + metadata form
- custom MCP server exposing project tools
- evaluation suite

> This is a technical AI governance prototype, not legal advice.

---

## Architecture

```text
User / UI
  ↓
FastAPI
  ↓
Agent Orchestrator
  ↓
Tool Layer
  ├── classify_ai_system
  ├── search_documents
  └── generate_checklist
  ↓
RAG Pipeline
  ├── Gemini embeddings
  ├── Qdrant dense vector search
  ├── Qdrant payload lexical scan / keyword retrieval
  ├── reciprocal rank fusion
  ├── metadata scoring
  └── optional Gemini reranker
  ↓
Structured assessment + guardrails + human-review decision
  ↓
Trace log + UI response
```

---

## Main features

### 1. LangGraph Agent Orchestrator

The agent workflow is implemented in:

```text
src/agent/orchestrator.py
```

Workflow:

```text
input_guardrails
 → classify_ai_system
 → retrieve_evidence
 → structured_assessment
 → output_guardrails
 → human_review
```

If `langgraph` is not available, the orchestrator falls back to the same sequential workflow so the app remains usable.

### 2. Tool Calling Layer

Implemented in:

```text
src/agent/tools.py
```

Tools:

```text
search_documents
classify_ai_system
generate_checklist
```

These are typed with Pydantic and can be reused by the API, agent, tests and MCP server.

### 3. Custom MCP Server

Implemented in:

```text
mcp_server/ai_law_mcp_server.py
```

Exposes:

```text
search_ai_law_documents
classify_ai_system_risk
list_ai_governance_sources
```

Run:

```bash
python -m mcp_server.ai_law_mcp_server
```

### 4. Human-in-the-loop

The agent returns a human-review decision:

```json
{
  "required": true,
  "reasons": ["Risk level is high; human review recommended."],
  "recommended_reviewer": "AI governance / legal / compliance reviewer",
  "status": "pending_review"
}
```

Review endpoint:

```text
POST /reviews/decision
```

### 5. Guardrails

Implemented in:

```text
src/guardrails.py
```

Checks:

- possible prompt injection
- legal-advice wording
- missing citations
- no retrieved sources
- overconfident compliance claims
- human review triggers

### 6. Evaluation System

Dataset:

```text
evals/questions.json
```

Runner:

```bash
python -m scripts.run_evals
```

It checks:

- expected source retrieval
- expected keywords
- structured output validity
- risk-level expectations for agent cases
- latency

Results are saved to:

```text
data/eval_results/
```

### 7. Observability / Tracing

Implemented in:

```text
src/observability/tracing.py
```

Endpoints:

```text
GET /traces
GET /traces/{run_id}
```

Each run records:

- run type
- input preview
- tool calls
- retrieval strategy
- guardrails
- human-review decision
- latency
- final status

### 8. Document Upload + Metadata Form

Endpoint:

```text
POST /documents/upload
```

UI mode:

```text
Upload Docs
```

Supported files:

```text
PDF
HTML
TXT
Markdown
```

Metadata fields:

```text
title
category
document_type
source_type
jurisdiction
jurisdiction_code
region
publisher
year
language
legal_status
topics
official
```

Uploaded docs are indexed directly into Qdrant and added to:

```text
data/uploaded_sources.json
```

### 9. Advanced Retrieval: Real Hybrid Search

Current retrieval pipeline:

```text
Question
 ↓
Gemini query embedding
 ↓
Dense vector search in Qdrant
 +
Lexical keyword candidate retrieval over Qdrant payloads
 ↓
Reciprocal Rank Fusion
 ↓
Hybrid reranking
 ↓
Final chunks
 ↓
Gemini answer
```

The final source cards show:

```text
hybrid_score
vector_score
keyword_score
metadata_score
reranker_score
retrieval_sources
```

### 10. Structured Outputs

Implemented in:

```text
src/agent/structured_outputs.py
```

Main structured model:

```text
AiSystemAssessment
```

Contains:

```text
system_summary
risk_level
confidence
likely_applicable_documents
obligations
missing_information
recommended_next_steps
caveats
```

---

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
# Optional, for MCP server support. Recommended with Python 3.10+.
pip install -r requirements-mcp.txt
cp .env.example .env
```

Edit `.env`:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Recommended Python: **3.10+**. The main app still avoids modern-only syntax and pins LangGraph below v1.0 for Python 3.9 compatibility, but MCP and newer LangGraph versions are better on Python 3.10+.

---

## Start Qdrant

```bash
docker compose up -d qdrant
```

Check connection:

```bash
python -m scripts.check_qdrant
```

---

## Index starter documents

```bash
python -m scripts.download_sources
python -m scripts.ingest_rag
```

Starter corpus:

- EU AI Act — Regulation (EU) 2024/1689
- GDPR — Regulation (EU) 2016/679
- NIST AI Risk Management Framework 1.0
- NIST AI 600-1 Generative AI Profile
- OECD Recommendation on Artificial Intelligence, 2024 update

---

## Run API and UI

```bash
uvicorn src.api:app --reload
```

Open:

```text
http://127.0.0.1:8000
```

API docs:

```text
http://127.0.0.1:8000/docs
```

UI modes:

```text
Agent Workbench
RAG Chat
Normal Chat
Upload Docs
Traces
```

---

## Example agent request

```json
POST /agent/analyze
{
  "system_description": "An AI system screens candidates for software engineering jobs by scoring CVs and ranking applicants.",
  "question": "Assess whether this may be high-risk and list governance next steps.",
  "top_k": 5,
  "candidate_k": 25,
  "retrieval_mode": "hybrid"
}
```

Response includes:

```text
answer
assessment
sources
tool_calls
guardrails
human_review
trace_id
retrieval_strategy
```

---

## Example RAG request

```json
POST /rag/chat
{
  "question": "What does the EU AI Act say about high-risk AI systems?",
  "top_k": 5,
  "candidate_k": 30,
  "retrieval_mode": "hybrid",
  "use_reranker": true,
  "vector_weight": 0.55,
  "metadata_weight": 0.2,
  "reranker_weight": 0.25,
  "filters": {
    "source_id": "eu_ai_act_2024"
  }
}
```

---

## Run evaluations

```bash
python -m scripts.run_evals
```

---

## Project structure

```text
gemini-agent-mvp/
  README.md
  requirements.txt
  docker-compose.yml
  .env.example
  data/
    sources.json
    uploaded_sources.json
    traces/
    eval_results/
  evals/
    questions.json
  mcp_server/
    ai_law_mcp_server.py
  scripts/
    check_qdrant.py
    download_sources.py
    ingest_rag.py
    query_rag.py
    run_evals.py
  src/
    api.py
    chat_cli.py
    config.py
    guardrails.py
    schemas.py
    agent/
      orchestrator.py
      prompts.py
      structured_outputs.py
      tools.py
    documents/
      upload_ingestion.py
    observability/
      tracing.py
    providers/
      gemini_provider.py
    rag/
      chunking.py
      hybrid_reranker.py
      loaders.py
      pipeline.py
      vector_store.py
  web/
    index.html
    static/
      app.js
      styles.css
```

---

## Portfolio positioning

Suggested project name:

```text
AI Governance Agent Workbench
```

Suggested subtitle:

```text
An agentic RAG platform for AI law, governance, risk assessment and compliance automation.
```

What it demonstrates:

```text
LLMs
RAG
Qdrant
hybrid search
reranking
LangGraph orchestration
tool calling
MCP
structured outputs
guardrails
human-in-the-loop
observability
evaluations
document ingestion
FastAPI + UI engineering
```

---

## Evaluation Dashboard in the UI

The evaluation system is now available from the web UI.

Open:

```text
http://127.0.0.1:8000
```

Then choose:

```text
Evaluations
```

From there you can:

```text
Run evaluations
View pass/fail metrics
Inspect each test case
See expected source checks
See latency per case
Export the latest/selected run as JSON, CSV or Markdown
```

Evaluation API endpoints:

```text
GET  /evals/cases
POST /evals/run
GET  /evals/results
GET  /evals/results/{run_id}
GET  /evals/results/{run_id}/export?format=json
GET  /evals/results/{run_id}/export?format=csv
GET  /evals/results/{run_id}/export?format=md
```

The CLI runner still works:

```bash
python -m scripts.run_evals
```

Results are saved in:

```text
data/eval_results/
```

This makes the project stronger for portfolio review because quality is no longer hidden in the terminal: the UI shows retrieval correctness, expected source hits, structured-output checks, risk-level checks, latency and downloadable reports.


## Troubleshooting ingestion/downloads

If a previous download failed and left empty files, clean the local raw folder before re-ingesting:

```bash
rm -rf data/raw
python -m scripts.download_sources
python -m scripts.ingest_rag
```

The downloader validates file content before saving. If one official source blocks automated downloads, the script now skips that source instead of stopping the whole ingestion.

This project pins the local Qdrant Docker image to `qdrant/qdrant:v1.16.1` to match `qdrant-client==1.16.1` and avoid client/server compatibility warnings.

### Filter tip

If you select a specific document in the UI, the app now sends only `source_id` as the metadata filter. This avoids impossible combinations such as `source_id=nist_ai_rmf_1_0` together with `category=principles` and `jurisdiction_code=EU`. NIST AI RMF is indexed as `category=framework` and `jurisdiction_code=US`, while `principles`/`OECD` belong to the OECD document.

## Latest UX / Agent Transparency Fixes

This version adds extra visual feedback so the UI is not a black box:

- Every RAG answer now shows an **Execution flow** panel: input guardrails, query embedding, dense search, keyword search, fusion/reranking, grounding, and output guardrails.
- Every Agent Workbench answer now shows an **Execution flow** panel: input guardrails, system classification, document-search tool, hybrid reranking, structured assessment, output guardrails, and human-review decision.
- While a request is running, the UI shows a temporary animated pipeline card.
- Agent Workbench retrieval was strengthened so short questions like “Is this okay by AI laws?” still retrieve broader AI Act, GDPR, NIST AI RMF and OECD governance context.
- The agent now transparently retries document retrieval without stale filters if a filtered search returns zero results.
- PDF/text chunking is now sentence/word-aware to avoid chunks starting with broken words such as `nizational`.

After this update, rebuild the Qdrant index so the cleaner chunking is applied:

```bash
rm -rf data/raw
python -m scripts.download_sources
python -m scripts.ingest_rag
```

Then run the UI:

```bash
uvicorn src.api:app --reload
```

## Persistent chats and readable traces

This version adds a local conversation store and a more readable observability layer.

### Saved chats

The UI now keeps conversations in:

```text
data/chats/
```

Each saved chat contains the full UI message payload, including:

```text
mode
user/assistant messages
RAG sources
applied filters
retrieval strategy
run steps
guardrails
human-review decision
tool calls
trace id
```

Use the **Saved chats** bar in the UI to:

```text
create a new chat
load old chats
delete a chat
refresh chat history
```

The **Clear view** button only clears the current screen view. It does not delete the saved chat from `data/chats`.

### Readable traces

The Trace dashboard now has two levels:

```text
Trace list: high-level cards with run type, status, duration and key metrics
Trace detail: readable timeline with inputs, retrieval metrics, guardrails, tool calls and output
```

Useful endpoints:

```text
GET /traces
GET /traces/{run_id}
GET /traces/{run_id}/view
```

The `/view` endpoint converts raw trace JSON into a UI-friendly timeline so the project no longer feels like a black box.

### Conversation endpoints

```text
POST   /conversations
GET    /conversations
GET    /conversations/{conversation_id}
POST   /conversations/{conversation_id}/messages
PATCH  /conversations/{conversation_id}
DELETE /conversations/{conversation_id}
POST   /conversations/{conversation_id}/clear
```

---

## Deep technical documentation

I added a complete deep-dive documentation package in `docs/`.

Start with:

```text
docs/00_START_HERE.md
```

It includes architecture diagrams, RAG flow, agent orchestration, tool/MCP explanation, guardrails, traces, evaluations, saved chats, dependency map and interview explanations.


## Latest enterprise explainability features

See `docs/13_enterprise_explainability_features.md` for PostgreSQL-ready persistence, dashboard, Evidence Explorer, better citations, claim-level verification, Experiment Lab, streaming/security improvements.


## Latest demo-ready enterprise improvements

See `docs/16_demo_ready_enterprise_features.md` for the latest additions: better citations, retrieval metrics, streaming steps, Alembic migrations, role-aware UI, demo workspace seed data, and the new Start Here landing page.

## Guided assessment and production deployment

This version includes an **Assessment Wizard** and production deployment profile.

- Open **Assessment Wizard** in the UI to run the complete governance journey: profile → scope → agent assessment → evidence → review → report → finalize.
- Use `docker-compose.prod.yml`, `.env.production.example`, and the Makefile production commands for a deployment-style setup.

Useful commands:

```bash
cp .env.production.example .env.production
make prod-up
make prod-migrate
make prod-check
make prod-eval-gate
```

Detailed notes: `docs/17_assessment_wizard_and_production_deployment.md`.


## Latest review pass

See `docs/18_full_project_review_fixes.md` for the latest project-wide review notes. The main reliability fixes were:

- fixed duplicate `/deployment/readiness` route shadowing;
- changed local Docker Compose so `docker compose up -d` starts only Qdrant/Postgres by default;
- added `make docker-app-up` for full API-in-Docker execution;
- added route integrity regression coverage.

## Latest product complement layer

This version includes an additional product-maturity layer:

- Automation Center / RPA-ready action workflow
- OpenTelemetry-style trace spans
- MCP-ready Tool Registry
- Document Lifecycle Management
- Red-Team / Agent Security Lab
- Portfolio Tour and Case Study endpoints

See `docs/19_product_complement_features.md`.

## Latest addition: Backoffice, quality gates and cost tracking

This version adds a product backoffice for managing users/roles, backend RBAC enforcement for sensitive actions, report finalization quality gates, deterministic-control audit, and cost/token estimates from traces.

See `docs/20_backoffice_governance_quality_costs.md`.

## Latest hardening pass

This version adds architecture hardening, SQL-first persistence for core business state, backend permission enforcement, Assessment Wizard as the central product flow, stricter report quality gates, and a no-simulation runtime audit.

See: `docs/22_architecture_hardening_no_simulation.md`

## Latest update — Login screen and signup

The project now includes a browser login/signup flow with SQL-backed user sessions and backend RBAC enforcement.

Key points:

- `AUTH_ENABLED=true` shows the login/signup screen before the workbench.
- The first password-based signup becomes `admin`; later signups become `viewer`.
- Frontend requests use `Authorization: Bearer <session_token>`.
- Backoffice can create users, assign roles, and optionally set initial passwords.
- `APP_API_KEY` remains available for service clients and scripts, but normal UI usage no longer requires manually editing browser local storage.

See `docs/23_login_signup_auth.md` for setup and test instructions.


## Product-flow UI simplification

The UI now prioritizes one clear workflow: Assessment Wizard → Documents → Evidence → Human Review → Report → Automation. Portfolio Tour and Normal Chat are removed from the main navigation, and the default page copilot area is hidden so results and workflow outputs use the main space. See `docs/24_product_flow_ui_simplification.md`.


## Latest simplification: guided scope and no automation pages

The product is now centered on the governance lifecycle: Assessment Wizard → Documents → Evidence → Human Review → Report → Audit Log.

Users no longer need to know which laws/frameworks to select manually. The wizard can recommend relevant sources from the AI system description and keep retrieval broad when the legal scope is uncertain.

Multi-agent review is integrated as an optional setting inside the Assessment Wizard instead of a separate page.

Automation and external integration pages are removed from the main product experience. The improved OTel page now shows root spans, child spans, slowest traces and a waterfall timeline.

See `docs/25_guided_scope_no_automation_otel.md`.
