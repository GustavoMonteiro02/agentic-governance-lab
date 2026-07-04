import time
from typing import Any, Dict, List

from src.audit.audit_logger import AuditLogger
from src.chat_store import ChatStore
from src.observability.tracing import TraceLogger
from src.projects.project_store import ProjectStore
from src.reports.report_generator import ReportGenerator
from src.reviews.review_store import ReviewStore
from src.db.database import database


def seed_demo_workspace(
    project_store: ProjectStore,
    review_store: ReviewStore,
    report_generator: ReportGenerator,
    trace_logger: TraceLogger,
    chat_store: ChatStore,
    audit_logger: AuditLogger,
) -> Dict[str, Any]:
    """Create a portfolio-ready demo workspace with realistic records.

    This intentionally avoids calling external LLMs. It makes the UI look alive
    for demos even before the user runs real RAG/agent workflows.
    """
    created: Dict[str, List[str]] = {"projects": [], "reviews": [], "reports": [], "traces": [], "conversations": [], "audit_events": []}

    project_payloads = [
        {
            "name": "Recruitment Screening Assistant",
            "purpose": "Scores CVs, ranks applicants and recommends interview shortlists.",
            "description": "An internal HR AI system used by recruiters to triage software-engineering applicants using CV parsing, skills extraction and scoring.",
            "users": "Recruiters, hiring managers",
            "data_categories": "CVs, work history, education, interview notes, candidate personal data",
            "deployment_context": "EU company, internal recruitment workflow, candidate ranking before interview decisions",
            "risk_notes": "Bias, transparency, GDPR, automated decision-making, explainability and human oversight",
        },
        {
            "name": "Meeting Intelligence Copilot",
            "purpose": "Records meetings, generates transcripts, extracts action items and highlights participant insights.",
            "description": "A workplace productivity assistant that processes meeting audio and participant interactions to generate summaries and follow-up actions.",
            "users": "Project managers, team leads, operations teams",
            "data_categories": "Voice recordings, transcripts, employee names, decisions, action items",
            "deployment_context": "Internal EU enterprise collaboration environment",
            "risk_notes": "Personal data, employee monitoring, transparency, consent and retention controls",
        },
        {
            "name": "Customer Support Triage Agent",
            "purpose": "Classifies tickets, suggests replies and escalates high-risk cases.",
            "description": "A support automation agent that reads customer messages, retrieves policy context and recommends next actions for human agents.",
            "users": "Support agents, team leads, quality reviewers",
            "data_categories": "Customer messages, account metadata, support history",
            "deployment_context": "Customer service workflow with human approval for sensitive replies",
            "risk_notes": "Hallucinated policy statements, incorrect escalation, personal data leakage",
        },
    ]

    for payload in project_payloads:
        project = project_store.create_project(payload)
        created["projects"].append(project["project_id"])
        try:
            database.upsert_record("project", project, external_id=project["project_id"])
        except Exception:
            pass

    # Synthetic traces with realistic performance values.
    trace_specs = [
        ("rag_chat", "success", 1480, {"source_count": 5, "grounding_support_score": 0.86}),
        ("agent_analysis", "success", 3920, {"source_count": 4, "requires_human_review": True, "grounding_support_score": 0.79}),
        ("evaluation", "success", 7120, {"eval_run_id": "demo_eval_001", "summary": {"total": 8, "passed": 7}}),
        ("multi_agent_review", "success", 9800, {"final_risk_level": "high", "source_count": 6}),
    ]
    now = time.time()
    for index, (run_type, status, duration_ms, output) in enumerate(trace_specs):
        run_id = trace_logger.start_run(run_type, {"demo": True, "sequence": index + 1})
        trace_logger.add_event(run_id, "demo_step", {"message": "Seeded demo trace for portfolio walkthrough."})
        trace_logger.end_run(run_id, status=status, output=output)
        trace = trace_logger.get_trace(run_id)
        if trace:
            trace["started_at"] = now - ((index + 1) * 600)
            trace["ended_at"] = trace["started_at"] + duration_ms / 1000
            trace["duration_ms"] = duration_ms
            trace_logger._write_trace(trace)  # local store helper
        created["traces"].append(run_id)

    for project_id in created["projects"][:2]:
        review = review_store.create_review({
            "project_id": project_id,
            "trace_id": created["traces"][1],
            "title": "Demo governance review",
            "risk_level": "high" if project_id == created["projects"][0] else "medium",
            "summary": "Seeded demo review item requiring human validation before deployment.",
            "status": "pending_review",
        })
        created["reviews"].append(review["review_id"])

    report = report_generator.create_report({
        "title": "Demo AI Governance Assessment Report",
        "project_id": created["projects"][0],
        "trace_id": created["traces"][1],
        "summary": "Demonstration report showing grounded assessment, evidence, review status and recommendations.",
        "risk_level": "high",
        "sources": ["EU AI Act", "GDPR", "NIST AI RMF"],
    }, fmt="md")
    created["reports"].append(report["report_id"])

    conversation = chat_store.create_conversation(mode="agent", title="Demo governance assessment conversation")
    created["conversations"].append(conversation["conversation_id"])
    chat_store.add_message(conversation["conversation_id"], {"role": "user", "content": "Assess the Recruitment Screening Assistant under AI governance obligations.", "mode": "agent"})
    chat_store.add_message(conversation["conversation_id"], {"role": "assistant", "content": "Demo answer: likely high governance sensitivity due to recruitment use, personal data and ranking effects. Human review is required.", "mode": "agent", "trace_id": created["traces"][1]})

    event = audit_logger.log("demo_workspace_seeded", resource_type="demo", resource_id="workspace", details=created)
    created["audit_events"].append(event.get("event_id", "demo_workspace_seeded"))
    try:
        database.upsert_record("demo_workspace", created, external_id="demo_workspace")
    except Exception:
        pass
    return {"status": "seeded", "created": created}
