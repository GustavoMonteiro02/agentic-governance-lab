from typing import Any, Dict, List


def product_tour() -> List[Dict[str, Any]]:
    return [
        {"step": 1, "title": "Load demo workspace", "mode": "home", "description": "Create sample projects, traces, reviews, reports and evaluation data for a portfolio demo."},
        {"step": 2, "title": "Run Assessment Wizard", "mode": "wizard", "description": "Create an AI-system profile and run a grounded governance assessment."},
        {"step": 3, "title": "Inspect evidence", "mode": "evidence", "description": "Open retrieved chunks, metadata, citations, article/section hints and source details."},
        {"step": 4, "title": "Verify claims", "mode": "rag", "description": "Check groundedness and claim support before finalizing outputs."},
        {"step": 5, "title": "Human review", "mode": "reviews", "description": "Approve, reject or request changes using an audit-friendly review workflow."},
        {"step": 6, "title": "Automation Center", "mode": "automation", "description": "Create approval-based RPA/actions such as tickets, UiPath triggers or audit packages."},
        {"step": 7, "title": "Observe the run", "mode": "otel", "description": "Inspect OpenTelemetry-style spans for retrieval, LLM calls, guardrails and tools."},
        {"step": 8, "title": "Evaluate quality", "mode": "evals", "description": "Run quality gates and compare retrieval metrics, groundedness and latency."},
    ]


def portfolio_case_study() -> Dict[str, Any]:
    return {
        "title": "AI Governance Agent Workbench",
        "subtitle": "Agentic RAG platform for AI law, governance, human review, evaluation and automation-ready workflows.",
        "problem": "Organizations adopting AI need grounded answers, auditable risk assessments, human review and safe automation actions rather than generic chatbot responses.",
        "solution": "A FastAPI + Gemini + Qdrant workbench with RAG, metadata filtering, hybrid retrieval, reranking, agent orchestration, guardrails, reviews, reports, tracing, evaluation, and automation action governance.",
        "architecture_highlights": [
            "Qdrant stores chunks, embeddings and source metadata.",
            "FastAPI exposes chat, RAG, agent, wizard, review, report, evidence, eval and automation APIs.",
            "Gemini handles generation, embeddings and optional reranking.",
            "Trace logger and OTel adapter expose readable execution timelines.",
            "Human-in-the-loop gates prevent sensitive actions from executing automatically.",
        ],
        "skills_demonstrated": [
            "AI agents", "RAG", "vector databases", "LLMOps", "guardrails", "human-in-the-loop", "observability", "evaluation", "MCP/tool governance", "RPA-ready automation", "FastAPI", "Docker", "PostgreSQL-ready persistence"],
        "demo_script_minutes": [
            "0:00 Start Here and architecture overview",
            "0:45 Load demo workspace",
            "1:15 Run Assessment Wizard",
            "2:15 Inspect sources and claims",
            "3:00 Create human review and report",
            "3:45 Create automation action",
            "4:30 Show traces, OTel spans, evals and audit log",
        ],
    }
