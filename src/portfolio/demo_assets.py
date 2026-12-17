from typing import Any, Dict, List


def product_tour() -> List[Dict[str, Any]]:
    return [
        {"step": 1, "title": "Create an AI-system profile", "mode": "wizard", "description": "Describe the system, users, data, deployment context and risk notes."},
        {"step": 2, "title": "Auto-recommend legal sources", "mode": "wizard", "description": "Use the guidance helper when the user does not know which laws or frameworks apply."},
        {"step": 3, "title": "Run assessment", "mode": "wizard", "description": "Run normal assessment or enable the multi-agent option for deeper specialist review."},
        {"step": 4, "title": "Inspect evidence", "mode": "evidence", "description": "Open retrieved chunks, metadata, citations, article/section hints and source details."},
        {"step": 5, "title": "Human review", "mode": "reviews", "description": "Approve, reject or request changes using an audit-friendly review workflow."},
        {"step": 6, "title": "Generate report", "mode": "reports", "description": "Create an audit-ready governance report after evidence and review checks."},
        {"step": 7, "title": "Observe the run", "mode": "otel", "description": "Inspect improved OpenTelemetry-style summaries, waterfall spans and slowest traces."},
        {"step": 8, "title": "Audit the lifecycle", "mode": "audit", "description": "Confirm who created sessions, ran assessments, approved reviews and finalized reports."},
    ]


def portfolio_case_study() -> Dict[str, Any]:
    return {
        "title": "AI Governance Agent Workbench",
        "subtitle": "Evidence-based AI governance platform for assessment, source recommendation, human review, reporting and observability.",
        "problem": "Organizations adopting AI need grounded risk assessments and auditable review workflows, but users often do not know which laws or frameworks apply to a specific AI system.",
        "solution": "A FastAPI + Gemini + Qdrant workbench with guided legal-source recommendation, RAG, metadata filtering, hybrid retrieval, reranking, multi-agent review option, guardrails, reviews, reports, tracing and evaluation.",
        "architecture_highlights": [
            "Qdrant stores chunks, embeddings and source metadata.",
            "The Assessment Wizard is the main flow: profile, legal-source guidance, analysis, evidence, review and report.",
            "The legal guidance advisor recommends likely sources without pretending to provide legal advice.",
            "Multi-agent review is integrated as an optional wizard setting rather than a separate product page.",
            "Trace logger and OTel adapter expose readable execution timelines and waterfall spans.",
        ],
        "skills_demonstrated": [
            "AI agents", "RAG", "vector databases", "LLMOps", "guardrails", "human-in-the-loop", "observability", "evaluation", "FastAPI", "Docker", "PostgreSQL-ready persistence"],
        "demo_script_minutes": [
            "0:00 Login and open Assessment Wizard",
            "0:45 Describe the AI system",
            "1:15 Click Recommend sources when laws are unknown",
            "1:45 Enable multi-agent review if deeper analysis is needed",
            "2:30 Inspect evidence and citations",
            "3:15 Create human review and report",
            "4:00 Show OTel spans, evaluations and audit log",
        ],
    }
