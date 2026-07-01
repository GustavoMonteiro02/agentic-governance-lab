# Selected portfolio-grade features

This version adds the next learning layer on top of the AI Governance Agent Workbench.

## Implemented features

### 1. Project Memory / AI System Profiles

The project now has persistent AI-system profiles stored in `data/projects/`.

This teaches the difference between:

- chat history;
- short-term conversation context;
- persistent business-object memory.

New endpoints:

- `POST /projects`
- `GET /projects`
- `GET /projects/{project_id}`
- `PATCH /projects/{project_id}`
- `DELETE /projects/{project_id}`
- `POST /projects/{project_id}/analyze`

UI tab:

- `Projects`

### 2. Real Human Review Workflow

Human review is now a workflow with persisted review records stored in `data/reviews/`.

Supported states/actions:

- `pending_review`
- `approved`
- `rejected`
- `needs_changes`
- `finalized`

New endpoints:

- `POST /reviews`
- `GET /reviews`
- `GET /reviews/{review_id}`
- `POST /reviews/{review_id}/approve`
- `POST /reviews/{review_id}/reject`
- `POST /reviews/{review_id}/request-changes`
- `POST /reviews/{review_id}/finalize`

UI tab:

- `Reviews`

### 3. Report Generation

Reports can now be generated and downloaded from agent/RAG outputs.

Supported formats:

- Markdown
- JSON
- CSV

New endpoints:

- `POST /reports`
- `GET /reports`
- `GET /reports/{report_id}/download`

UI tab:

- `Reports`

### 4. Prompt & Policy Versioning

The app now keeps a simple prompt/policy version registry in `data/prompts/prompts.json`.

This helps explain LLMOps concepts such as:

- prompt versions;
- active prompt configuration;
- traceability;
- regression testing with evals.

New endpoints:

- `GET /prompts`
- `GET /prompts/active`
- `POST /prompts`
- `POST /prompts/activate`

UI tab:

- `Prompts`

### 6. Cost / Latency / Performance Dashboard

The app aggregates local traces and shows latency by run type.

New endpoint:

- `GET /performance/summary`

UI tab:

- `Performance`

Current version estimates performance from traces. Provider token/cost metadata can be added later.

### 7. Model Provider Abstraction

A provider abstraction interface was added:

- `src/providers/base.py`
- `src/providers/factory.py`

Gemini is still the only implemented provider, but the architecture is now ready for:

- OpenAI
- Azure OpenAI
- Groq
- Ollama

### 8. Streaming Responses

Streaming-style SSE endpoints were added:

- `POST /rag/chat/stream`
- `POST /agent/analyze/stream`

They stream execution steps and then the final result. This is intentionally simple and can later evolve into true token streaming.

### 11. Groundedness Checker / Citation Verifier

A lightweight groundedness checker was added:

- `src/grounding/groundedness.py`

It checks:

- number of factual-looking claims;
- how many claims cite `[S1]`, `[S2]`, etc.;
- whether the cited labels exist in retrieved sources;
- whether the answer used sources but did not cite them.

The groundedness result is shown in the UI and saved in traces.

## Recommended test order

1. Run a normal RAG question.
2. Confirm the answer shows `Groundedness`.
3. Run an Agent Workbench analysis.
4. Go to `Reports` and create a Markdown report from the latest response.
5. Go to `Reviews` and create a review from the latest response.
6. Approve/request changes/reject the review.
7. Create a Project in `Projects`.
8. Analyze the saved project.
9. Go to `Prompts`, create `agent_risk_assessment v2`, then activate it.
10. Go to `Performance` and inspect latency by run type.
11. Open `Traces` and confirm the run includes groundedness and prompt-version events.

## Why these features matter

These additions move the project from a RAG demo to an enterprise-style agentic platform:

- persistent case memory;
- human approvals;
- reportable outputs;
- prompt versioning;
- performance observability;
- provider abstraction;
- streaming UX foundation;
- anti-hallucination checks.
