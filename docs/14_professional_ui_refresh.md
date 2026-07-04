# 14 — Professional UI Refresh

This version refreshes the UI to make the workbench feel like a professional enterprise agent platform instead of a prototype.

## What changed

- Replaced the crowded horizontal tab bar with a grouped left sidebar navigation.
- Added an enterprise-style top bar with API health, model/provider status and user avatar.
- Added a dynamic page header that changes title, icon and subtitle for each mode.
- Kept all previous functionality and IDs, so existing JavaScript and endpoints continue to work.
- Redesigned the Performance screen with KPI cards, workflow latency cards, slowest-run cards and trace-open actions.
- Improved glassmorphism panels, spacing, typography, focus states, and responsive layout.

## Navigation groups

- Workspace: Agent Workbench, RAG Chat, Normal Chat.
- Knowledge: Upload Docs, Ingestion Jobs, Evidence Explorer.
- Governance: Projects, Reviews, Reports, Multi-Agent.
- Observability: Dashboard, Performance, Traces, Evaluations, Experiment Lab, Audit Log, Ops.
- Security: Prompts, Security.

## Why this matters

A portfolio project is judged not only by backend depth, but also by how easily a reviewer can understand the system. This UI makes the system more demonstrable:

1. The sidebar shows the platform scope immediately.
2. The page header explains the selected mode.
3. The status pill makes API health visible.
4. The Performance screen looks like an enterprise observability dashboard.
5. The interface better supports screenshots, demos and interviews.

## Reference screenshot

See:

```text
docs/images/ui_professional_performance_reference.png
```
