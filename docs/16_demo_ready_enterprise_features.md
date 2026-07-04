# Demo-ready enterprise features

This release focuses on making the workbench easier to demo, explain, and defend in interviews.

## Added

1. **Better citations**
   - Source cards and RAG context now include richer citation labels.
   - The system detects article, chapter, annex/section/recital and governance-function references where possible.
   - Ingestion stores those references into Qdrant payload metadata.

2. **Evaluation metrics**
   - Evaluation summaries include `precision@k`, `recall@k`, `MRR`, `nDCG@k` and source-hit rate.
   - The UI exposes these metrics in the evaluation detail dashboard.

3. **Streaming improvements**
   - Streaming endpoints now emit more granular agent/RAG execution steps.
   - This is designed to support live UI step-by-step rendering and non-black-box demos.

4. **Database migrations**
   - Added Alembic configuration and a first migration for `app_records`.
   - Added `python -m scripts.db_migrate` and `/db/migrate`.

5. **Role-aware UI foundation**
   - Added a role selector in the top bar.
   - Frontend requests include `X-Role`/`X-User` headers.
   - Viewer mode disables selected write actions in the UI.

6. **Demo workspace / seed data**
   - Added `/demo/workspace` and UI buttons to load demo projects, traces, reviews, reports, chats and audit events.
   - This prevents empty dashboards during portfolio demos.

7. **Landing page**
   - Added a Start Here page that explains the guided demo flow.
   - This makes the product easier to understand before exploring all modules.

8. **Portfolio documentation**
   - Added this document to describe the latest demo-ready improvements.

## Suggested demo flow

1. Open **Start Here**.
2. Click **Load demo workspace**.
3. Open **Dashboard** and show the populated product overview.
4. Open **Agent Workbench** and run a real assessment.
5. Open **Evidence Explorer** and inspect citations/chunks.
6. Open **Evaluations** and show retrieval metrics.
7. Open **Traces** and show the non-black-box execution timeline.
8. Open **Ops** and show database migration/readiness.
9. Open **Security** and demonstrate role/secret configuration.

## Commands

```bash
python -m scripts.db_migrate
uvicorn src.api:app --reload
```

Or use the UI button on **Ops** to run `/db/migrate`.
