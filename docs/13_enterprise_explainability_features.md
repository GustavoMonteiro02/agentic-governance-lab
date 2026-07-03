# 13 — Enterprise Explainability & Production Features

This version adds the selected next-level features:

1. **PostgreSQL-ready persistence**
   - `src/db/database.py`
   - `DATABASE_URL` controls the SQL backend.
   - Local fallback: `sqlite:///data/app.db`.
   - Docker Compose includes a PostgreSQL service.
   - Qdrant remains responsible for vectors; SQL is for business/application records.

2. **Professional dashboard**
   - Endpoint: `GET /dashboard/summary`
   - UI tab: `Dashboard`
   - Shows indexed chunks, projects, pending reviews, reports, traces, latest evaluations, audit summary and recommended demo flow.

3. **Evidence Explorer**
   - Endpoints:
     - `GET /evidence/documents`
     - `GET /evidence/chunks`
     - `GET /evidence/search`
   - UI tab: `Evidence Explorer`
   - Makes Qdrant visible: users can inspect documents, chunks, metadata, previews and scores directly.

4. **Better citations**
   - Module: `src/citations/enricher.py`
   - Adds citation strings such as:
     - document title
     - article/section when detected
     - page range when available
     - chunk number
   - RAG source cards display `Citation:`.

5. **Claim-level verification**
   - Module: `src/grounding/groundedness.py`
   - Endpoint: `POST /groundedness/claims`
   - The UI shows claim-level statuses:
     - `supported`
     - `weak_support`
     - `unsupported`
     - `unknown_citation`
   - This improves explainability for legal/governance RAG.

6. **Experiment Lab**
   - Module: `src/experiments/lab.py`
   - Endpoints:
     - `POST /experiments/run`
     - `GET /experiments`
     - `GET /experiments/{experiment_id}`
   - UI tab: `Experiment Lab`
   - Compares retrieval settings:
     - hybrid + reranker
     - hybrid without reranker
     - dense vector only
   - Captures latency, source hits, grounding support and winner.

7. **Streaming improvements**
   - Existing SSE endpoints remain:
     - `POST /rag/chat/stream`
     - `POST /agent/analyze/stream`
   - They provide step-level progress before the final answer.

8. **Secrets / API key management**
   - Module: `src/security/secrets.py`
   - Endpoints:
     - `GET /security/config`
     - `GET /security/safe-config`
     - `POST /security/redact`
   - Traces now pass through secret redaction before being saved.

## How to test quickly

1. Start the app.
2. Open the new `Dashboard` tab.
3. Open `Evidence Explorer` and list documents/chunks.
4. Run a RAG question and inspect source citations + claim verification.
5. Open `Experiment Lab` and compare retrieval strategies.
6. Open `Security` and check config/redaction.
7. Open `/db/status` in API docs to verify SQL persistence status.

## Interview explanation

> I extended the RAG/agent workbench with production-grade explainability and persistence. Qdrant remains the vector database, but I added a PostgreSQL-ready SQL layer for application records. I also added an evidence explorer so users can inspect the chunks directly, better citation construction, claim-level grounding checks, an experiment lab for retrieval configuration comparison, and secrets redaction for safe observability.
