# Refactor, SQL persistence, permissions and real connectors

This update focuses on product hardening rather than adding more experimental features.

## What changed

1. **API route modularization started**
   - Automation routes moved to `src/routes/automation.py`.
   - Backoffice, cost and report quality-gate routes moved to `src/routes/backoffice.py`.
   - `src/api.py` still hosts the legacy feature set, but new enterprise routes now live in bounded-context router modules.

2. **Assessment Wizard is now the central product path**
   - The Start Here page points to the Assessment Wizard.
   - The wizard remains the intended main journey: profile → scope → analysis → evidence → review → report → automation/audit.

3. **Backend permissions remain enforced by FastAPI dependencies**
   - Routes use `permission_dependency(...)` instead of UI-only role checks.
   - Backoffice user/role management is guarded by `manage_users`.
   - Automation execution is guarded by `manage_automation`.

4. **Core state is now SQL-backed with file fallback**
   - Projects, reviews, wizard sessions, reports, users and automation actions are persisted to the generic SQL record table via `src/db/database.py`.
   - JSON files remain a local fallback and backward-compatible snapshot, but SQL/PostgreSQL is the primary app-state path when `DATABASE_URL` points to PostgreSQL.
   - Qdrant remains the vector store for document chunks and embeddings.

5. **No simulated automation execution**
   - Automation actions no longer return fake `SIM-*` references.
   - Execution requires a configured real connector.
   - Supported real connectors:
     - `uipath_orchestrator`
     - `power_automate_webhook`
   - If configuration is missing, execution fails closed with a clear error.

## Required connector configuration

### Power Automate

```env
POWER_AUTOMATE_WEBHOOK_URL=https://prod-...logic.azure.com/workflows/.../triggers/manual/paths/invoke?...
```

### UiPath Orchestrator

```env
UIPATH_BASE_URL=https://cloud.uipath.com/{org}/{tenant}/orchestrator_
UIPATH_AUTH_URL=https://cloud.uipath.com/identity_/connect/token
UIPATH_CLIENT_ID=...
UIPATH_CLIENT_SECRET=...
UIPATH_FOLDER_ID=...
UIPATH_SCOPE=OR.Jobs OR.Folders OR.Robots OR.Queues
```

A UiPath action payload must include:

```json
{
  "type": "trigger_uipath_process",
  "payload": {
    "release_key": "<UiPath ReleaseKey>",
    "input_arguments": {
      "report_id": "...",
      "review_id": "..."
    }
  }
}
```

## Design principle

The product should not fake external side effects. The correct enterprise pattern is:

```text
agent recommends action
→ human approves
→ configured real connector executes
→ audit event records outcome
```

If the connector is missing, the system should block execution instead of pretending that it ran.
