# 12 — Production Features Added

This version adds the next layer of portfolio-grade capabilities selected by Gustavo:

1. Evaluation CI/CD
2. Background jobs for document ingestion
3. Authentication + roles
5. Advanced retrieval metrics
6. Multi-agent review mode
7. Deployment-ready Docker/Makefile setup
8. Real test suite
10. Audit/compliance log

## 1. Evaluation CI/CD

Files:

```text
.github/workflows/evals.yml
scripts/ci_eval_gate.py
evals/baseline.json
```

Purpose:

- Automatically run evaluation quality gates in CI.
- Compare pass rate, source hit, nDCG and latency against thresholds.
- Prevent prompt/retrieval changes from silently degrading quality.

Local command:

```bash
python -m scripts.ci_eval_gate --save
```

## 2. Background ingestion jobs

Files:

```text
src/ingestion/job_store.py
src/ingestion/background_jobs.py
src/documents/upload_ingestion.py
```

Endpoints:

```text
POST /documents/upload-job
GET  /ingestion/jobs
GET  /ingestion/jobs/{job_id}
```

Purpose:

- Upload documents as asynchronous background jobs.
- Track status, progress, steps and errors.
- Avoid blocking the UI for long extraction/embedding/indexing runs.

## 3. Authentication + roles

Files:

```text
src/security/auth.py
```

Endpoints:

```text
GET /auth/roles
```

Environment variables:

```env
AUTH_ENABLED=false
APP_API_KEY=change_me
AUTH_DEFAULT_ROLE=admin
```

When `AUTH_ENABLED=true`, pass:

```text
X-API-Key: your_key
X-User: gustavo
X-Role: admin
```

Roles:

```text
admin
analyst
reviewer
viewer
```

## 4. Advanced retrieval metrics

Files:

```text
src/retrieval/metrics.py
```

Endpoints:

```text
POST /retrieval/inspect
POST /retrieval/metrics
```

Metrics:

```text
precision@k
recall@k
MRR
nDCG@k
source hit
```

These are also integrated into evaluation summaries.

## 5. Multi-agent review mode

Files:

```text
src/multi_agent/review_orchestrator.py
```

Endpoint:

```text
POST /multi-agent/review
```

Specialists:

```text
AI Act Agent
GDPR Agent
NIST Governance Agent
Critic Agent
```

The orchestrator runs each specialist with a focused prompt, aggregates risk signals and produces a final multi-agent review.

## 6. Deployment-ready setup

Files:

```text
Dockerfile
docker-compose.yml
Makefile
.dockerignore
```

Commands:

```bash
make setup
make run
make docker-up
make ingest
make eval
make eval-gate
make test
```

## 7. Test suite

Files:

```text
tests/
requirements-dev.txt
```

Command:

```bash
pytest -q
```

Current tests cover:

```text
retrieval metrics
auth/role permissions
audit logger
ingestion job lifecycle
```

## 8. Audit/compliance log

Files:

```text
src/audit/audit_logger.py
```

Endpoints:

```text
GET /audit/events
GET /audit/summary
```

The system writes append-only JSONL audit events for actions such as:

```text
project_created
review_created
review_transition
report_created
prompt_version_created
prompt_version_activated
document_uploaded
ingestion_job_created
evaluation_run_completed
multi_agent_review_completed
```

## UI additions

New UI tabs:

```text
Ingestion Jobs
Multi-Agent
Audit Log
Ops
```

These tabs expose the new capabilities visually so the project feels less like a black box and more like an enterprise workbench.
