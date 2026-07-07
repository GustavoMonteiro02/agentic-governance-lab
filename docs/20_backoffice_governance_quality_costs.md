# Backoffice, RBAC enforcement, report gates and cost tracking

This update turns the workbench into a more product-like governance platform.

## Added

- **Backoffice UI** for user/role management.
- **Backend role enforcement** for sensitive operations, not only role-aware UI.
- **Report quality gates** before finalization.
- **Cost and token estimates** from saved traces.
- **Deterministic-control audit** to separate required rule-based governance from dynamic AI output.
- **Better report citation rendering** using enriched legal citations.

## Why deterministic controls still exist

The product should not use fake hard-coded outputs. However, some areas must remain deterministic by design:

- RBAC permissions.
- Human-review state transitions.
- Report finalization quality gates.
- Audit logging.
- Secret redaction rules.

These are compliance controls. LLMs are used for analysis, summarization, retrieval support and explanation, not for authorization or final safety decisions.

## New endpoints

```text
GET    /backoffice/users
POST   /backoffice/users
PATCH  /backoffice/users/{username}
DELETE /backoffice/users/{username}
GET    /backoffice/roles
GET    /backoffice/determinism-audit

GET    /costs/summary
GET    /reports/{report_id}/quality-gate
POST   /reports/{report_id}/finalize
```

## Backoffice roles

The demo directory includes:

```text
local_demo_user  -> admin
analyst_demo     -> analyst
reviewer_demo    -> reviewer
viewer_demo      -> viewer
```

When `AUTH_ENABLED=true`, the backend can resolve role from the user directory. In local mode the UI still sends `X-Role` for fast portfolio testing.

## Report finalization gates

A report can only be finalized when the gate passes. Checks include:

- sources are attached;
- groundedness support score is above threshold;
- unsupported claims are zero;
- citations are present;
- trace ID exists;
- prompt versions are recorded;
- human review is completed, when required.

Thresholds:

```env
REPORT_MIN_GROUNDEDNESS=0.70
REPORT_REQUIRE_HUMAN_REVIEW=true
```

## Cost tracking

Costs are estimates, not billing data. They are computed from saved trace text length using:

```text
1 token ~= 4 characters
```

Configurable prices:

```env
COST_INPUT_PER_1M=0.10
COST_OUTPUT_PER_1M=0.40
COST_EMBEDDING_PER_1M=0.10
```

## Demo flow

1. Open **Backoffice**.
2. Refresh users and inspect role permissions.
3. Create a user or change a role.
4. Run **Control audit**.
5. Run **Cost summary** after a few RAG/agent traces.
6. Generate a report and inspect `/reports/{id}/quality-gate`.
7. Try finalizing it; if blocked, inspect the failed checks.
