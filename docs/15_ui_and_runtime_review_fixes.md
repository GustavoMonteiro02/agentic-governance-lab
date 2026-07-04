# UI and Runtime Review Fixes

This revision focuses on making the application easier to understand during demos and less fragile in local/Docker deployments.

## Fixed areas

### 1. Page copilot available in every section
The composer is no longer hidden outside Agent/RAG/Chat. On operational pages such as Ingestion Jobs, Performance, Ops, Evidence Explorer, Experiment Lab and Security, the composer now acts as a contextual page copilot.

This means the user can ask questions such as:

- "Why is this ingestion job failing?"
- "What does this Qdrant error mean?"
- "Which step should I test next?"
- "Explain these performance metrics."

### 2. Performance statistics scope
Performance statistics now support a configurable scope:

- All project traces
- Current saved chat

This avoids the confusion between global system metrics and the current conversation/session.

### 3. Qdrant Docker resilience
The Qdrant configuration now handles the common Docker issue where `localhost` inside the API container points to the API container itself instead of the Qdrant service. When the API runs inside Docker and the configured URL is localhost, the vector store automatically uses `http://qdrant:6333`.

Docker Compose also includes health checks for Qdrant and PostgreSQL, and the API waits for healthy dependencies.

### 4. Ops readiness readability
The Ops page no longer shows only raw JSON first. It now presents service cards for API, Qdrant, RAG chunks and auth, followed by raw diagnostics for debugging.

### 5. Ingestion Jobs readability
The Ingestion Jobs page now shows a clear dashboard with job status cards, progress bar, current step and errors. It also explicitly tells the user that the page copilot can explain failed statuses.

### 6. Responsive dashboard layout
Performance and dashboard panels were adjusted to avoid horizontal overflow and oversized cards on medium screens. KPI cards, workflow cards and analytics panels now use safer responsive grids.

## Files changed

- `web/index.html`
- `web/static/app.js`
- `web/static/styles.css`
- `src/api.py`
- `src/observability/performance.py`
- `src/rag/vector_store.py`
- `docker-compose.yml`

## Validation

The revision was validated with:

```bash
node --check web/static/app.js
python -m compileall -q src scripts tests
PYTHONPATH=. pytest -q
```

Result:

```text
7 passed
```
