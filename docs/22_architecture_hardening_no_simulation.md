# Architecture Hardening, SQL Persistence, Permissions and No-Simulation Policy

This version consolidates the project from a broad prototype toward a coherent enterprise product.

## Implemented improvements

### 1. API refactor

`src/api.py` is now a thin FastAPI composition layer. The previous large endpoint file was moved into route modules, starting with:

- `src/routes/workbench.py`
- `src/routes/automation.py`
- `src/routes/backoffice.py`

`src/api.py` now only creates the FastAPI app, serves the static UI, exposes public health checks and includes routers.

### 2. SQL as source of truth for core state

The following business objects now use the SQL persistence layer as the source of truth:

- Projects
- Reviews
- Wizard sessions
- Reports metadata
- Users/roles
- Automation actions
- Document lifecycle records

Qdrant remains the source of truth for vectors, chunks and retrieval metadata. Local JSON files are no longer used as hidden fallback for these core records.

### 3. Backend permission enforcement

The modular workbench router applies backend permission enforcement through FastAPI dependencies. Specific sensitive routes still use explicit permissions such as:

- `manage_users`
- `manage_projects`
- `manage_reviews`
- `generate_reports`
- `manage_prompts`
- `manage_automation`
- `view_audit`

The UI role selector is only a convenience layer. The backend is responsible for enforcement.

### 4. Assessment Wizard as the main product flow

The UI now opens directly on the Assessment Wizard. The wizard is treated as the central product experience:

1. AI system profile
2. Scope and evidence configuration
3. Agentic assessment
4. Evidence verification
5. Human review
6. Report generation
7. Final audit-ready session

Other pages support this flow rather than competing with it.

### 5. Connector scope

No additional external connector work was added in this pass. Existing connector code remains real-only and fails closed when credentials or URLs are not configured.

### 6. Report quality gates

Report metadata now stores a compact `quality_payload` used during finalization. Report finalization checks evidence such as:

- sources present
- groundedness threshold
- unsupported claims
- citations
- trace recorded
- prompt versions recorded
- human review completed, when required

### 7. Legal citation enrichment

The existing citation enrichment remains active and is now more important because reports preserve the quality payload. Citations can include document title, chapter, article, section heading, page range and chunk ID when available.

### 8. No-simulation runtime audit

A new module was added:

```text
src/security/no_simulation.py
```

It scans runtime code for forbidden fake-execution patterns such as:

- `SIM-`
- `fake_result`
- `pretend_success`
- `mock_execution`
- `simulated execution`
- `simulation fallback`

The backoffice exposes:

```text
GET /backoffice/no-simulation-audit
```

A regression test also enforces this:

```text
tests/test_no_simulation_policy.py
```

## Design principle

The product avoids fake deterministic outputs. However, deterministic controls are still correct and required for governance:

- RBAC
- quality gates
- state transitions
- audit logs
- secret redaction
- schema validation

LLMs are used for ambiguous language/reasoning tasks. Deterministic code is used for compliance controls.
