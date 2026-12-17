# Product-flow UI simplification

This update turns the workbench from a feature-heavy agent demo into a clearer governance product flow.

## Removed from navigation

- Portfolio Tour
- Normal Chat

Those routes can still exist in the backend for compatibility, but they are no longer part of the product UI because the product is not meant to feel like a generic chatbot or a portfolio explainer page.

## Main flow

The sidebar now prioritizes one lifecycle:

1. Assessment Wizard
2. Documents
3. Evidence
4. Human Review
5. Report
6. Automation

Supporting pages are grouped under Operate, Advanced tools and Admin.

## Page copilot removed from default pages

The right-side Q&A composer no longer appears on normal workflow pages. This prevents the interface from using most of the output area for explanations. Results, status, reports, evidence and workflow outputs now occupy that space.

The composer is only kept for legacy Agent/RAG modes if they are accessed programmatically.

## Why

The previous UI exposed too many pages at once and made the user decide where to start. The product now starts from the Assessment Wizard and makes every page support the governance lifecycle.
