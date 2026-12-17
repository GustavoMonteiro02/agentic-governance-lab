# Guided scope, no automation pages, integrated multi-agent and improved OTel

This version tightens the product into a clearer governance flow.

## Main product flow

The UI now focuses on:

1. Assessment Wizard
2. Documents
3. Evidence
4. Human Review
5. Report
6. Audit Log

Automation and external integration pages are no longer part of the product UI or API router composition.

## Users do not need to know which laws to select

The Assessment Wizard now includes a **Recommend sources** action.

The user describes the AI system, and the backend returns a transparent, rules-based recommendation for likely sources such as:

- EU AI Act
- GDPR
- NIST AI RMF
- NIST GenAI Profile
- OECD AI Principles

The recommendation is not legal advice. It only helps choose a broad evidence scope for RAG retrieval.

By default, auto mode does **not** apply strict filters, because strict filters can accidentally exclude useful sources when the user is unsure which law applies.

## Multi-agent is integrated into the main workflow

Multi-agent review is no longer presented as a separate product page. It is now an option inside the Assessment Wizard:

- normal review: faster single-agent assessment
- multi-agent review: deeper specialist assessment with AI Act, GDPR, NIST and critic perspectives

## OTel spans improved

The OpenTelemetry-style page now shows:

- root span per run
- child spans for events
- duration breakdown
- status counts
- slowest traces
- waterfall timeline
- span attributes inside details blocks

This makes observability more useful for debugging and portfolio explanation.
