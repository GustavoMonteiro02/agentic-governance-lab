# Product Complement Features

This release adds the next product-maturity layer on top of the AI Governance Agent Workbench.

## Added capabilities

### 1. Automation Center / RPA action layer

The Automation Center models safe enterprise automation:

```text
Agent/assessment outcome
  → recommended automation action
  → human approval when required
  → simulated execution
  → audit log event
```

Supported action templates:

- Create compliance review ticket
- Send reviewer notification
- Trigger UiPath Orchestrator process, connector-ready placeholder
- Trigger Power Automate webhook, connector-ready placeholder
- Generate audit package

Endpoints:

```text
GET  /automation/templates
GET  /automation/actions
POST /automation/actions
POST /automation/actions/{action_id}/approve
POST /automation/actions/{action_id}/reject
POST /automation/actions/{action_id}/execute
```

### 2. OpenTelemetry-style observability

The local trace events are now convertible into span-style observability records.

Endpoints:

```text
GET /otel/summary
GET /otel/traces/{run_id}/spans
```

Each span includes:

- `trace_id`
- `span_id`
- `parent_span_id`
- `kind`, such as `llm`, `vector_db`, `tool`, `guardrail`, `evaluation`, `human_in_the_loop`
- `duration_ms`
- attributes such as retrieval counts or groundedness score

### 3. MCP / Tool Registry page

The tool registry makes the agent's capabilities explicit and governed.

Endpoints:

```text
GET /tools/registry
GET /tools/registry/{tool_name}
```

Each tool exposes:

- name
- description
- category
- protocol
- input schema
- output schema
- risk level
- approval requirement
- enabled/planned status

### 4. Document lifecycle management

RAG sources now have lifecycle metadata outside Qdrant.

Statuses:

```text
active
deprecated
archived
draft
```

Endpoints:

```text
GET  /documents/lifecycle
POST /documents/lifecycle/{source_id}/status
POST /documents/lifecycle/{source_id}/mark-reindexed
GET  /documents/reindex-plan
```

This helps prevent stale or deprecated documents from silently supporting reports.

### 5. Red-Team Lab

The security lab tests practical LLM application risks:

- prompt injection
- legal overconfidence
- malicious document instructions
- excessive agency / tool misuse
- sensitive data leakage

Endpoints:

```text
GET  /redteam/cases
POST /redteam/run
```

### 6. Portfolio / Demo layer

The workbench now includes a portfolio tour and case-study endpoint to make demos easier.

Endpoints:

```text
GET /portfolio/tour
GET /portfolio/case-study
```

## New UI sections

- Portfolio Tour
- Automation Center
- Tool Registry
- Document Lifecycle
- OTel Spans
- Red-Team Lab

## Recommended demo sequence

```text
1. Start Here → Load demo workspace
2. Assessment Wizard → Run an AI governance assessment
3. Evidence Explorer → Inspect sources and chunks
4. OTel Spans → Show execution spans for a trace
5. Tool Registry → Explain governed tool exposure
6. Automation Center → Create approval-based action
7. Red-Team Lab → Run security tests
8. Portfolio Tour → Show demo script/case study
```

## Why this improves the project

This release makes the workbench feel less like a collection of AI/RAG demos and more like a complete enterprise product:

```text
assessment
→ evidence
→ verification
→ review
→ report
→ automation
→ observability
→ audit
→ security validation
```
