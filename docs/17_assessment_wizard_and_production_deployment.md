# 17 — Assessment Wizard and Production Deployment

This release adds two productization features that connect the platform into a more coherent enterprise workflow.

## 1. Assessment Wizard

The Assessment Wizard turns independent modules into one guided journey:

```text
AI system profile
  -> scope and evidence configuration
  -> grounded agent assessment
  -> evidence verification
  -> human review
  -> report generation
  -> audit-ready completion
```

### Why it matters

Before this feature, a user could use Projects, Agent Workbench, Reviews, Reports and Evidence Explorer separately. The wizard gives a recruiter/interviewer a single flow to understand the product.

### New backend module

```text
src/wizard/assessment_wizard.py
```

The `AssessmentWizardStore` keeps local JSON state in:

```text
data/wizard_sessions/
```

Each session stores:

```text
session_id
project_id
profile
scope
analysis
review
report
status
current_step
completed_steps
audit events
```

### New endpoints

```text
POST   /wizard/sessions
GET    /wizard/sessions
GET    /wizard/sessions/{session_id}
PATCH  /wizard/sessions/{session_id}
POST   /wizard/sessions/{session_id}/run
POST   /wizard/sessions/{session_id}/review
POST   /wizard/sessions/{session_id}/report
POST   /wizard/sessions/{session_id}/finalize
```

### UI

A new sidebar item appears:

```text
Workspace -> Assessment Wizard
```

The UI lets you:

1. create a guided assessment session;
2. persist a linked AI System Project;
3. configure retrieval scope;
4. run the agent;
5. see source evidence;
6. create a review;
7. generate a report;
8. finalize the session.

## 2. Production deployment

This release also adds a production deployment layer.

### New files

```text
.env.production.example
docker-compose.prod.yml
scripts/production_check.py
```

### New Makefile commands

```bash
make prod-up
make prod-down
make prod-logs
make prod-migrate
make prod-check
make prod-eval-gate
```

### New endpoint

```text
GET /deployment/readiness
```

This endpoint checks:

```text
API health
Qdrant availability
App database availability
Safe config redaction
Authentication mode
Evaluation gate readiness
```

### Recommended production workflow

```bash
cp .env.production.example .env.production
# edit secrets and passwords
make prod-up
make prod-migrate
make prod-check
make prod-eval-gate
```

## Portfolio value

These additions make the project easier to demo:

```text
Start Here -> Assessment Wizard -> Evidence -> Review -> Report -> Deployment
```

They also show enterprise engineering maturity:

```text
case workflow
stateful assessment sessions
report/review lifecycle
release checklist
dockerized production profile
readiness endpoint
eval gate before deployment
```
