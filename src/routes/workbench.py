import json
from pathlib import Path
from typing import Any, Dict, List, Set

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response, StreamingResponse

from src.agent.orchestrator import GovernanceAgentOrchestrator
from src.config import settings
from src.grounding.groundedness import GroundednessChecker
from src.chat_store import ChatStore
from src.projects.project_store import ProjectStore
from src.reviews.review_store import ReviewStore
from src.reports.report_generator import ReportGenerator
from src.reports.quality_gates import ReportQualityGate
from src.prompts.prompt_registry import PromptRegistry
from src.observability.performance import PerformanceAnalytics
from src.observability.costs import CostTracker
from src.audit.audit_logger import AuditLogger
from src.security.auth import UserContext, permission_dependency, roles_overview, auth_enabled
from src.db.database import database
from src.evidence.explorer import EvidenceExplorer
from src.experiments.lab import ExperimentLab
from src.dashboard.summary import DashboardSummary
from src.security.secrets import redact_text, startup_security_report, safe_config_snapshot
from src.ingestion.background_jobs import job_store, run_ingestion_job, save_upload_for_job
from src.multi_agent.review_orchestrator import MultiAgentReviewOrchestrator
from src.demo.seed import seed_demo_workspace
from src.wizard.assessment_wizard import AssessmentWizardStore
from src.wizard.law_guidance import LawGuidanceAdvisor
from src.automation.action_store import AutomationActionStore
from src.observability.otel import OTelTraceAdapter
from src.tools.registry import ToolRegistry
from src.documents.lifecycle import DocumentLifecycleStore
from src.security.red_team import RedTeamLab
from src.security.user_directory import UserDirectory
from src.portfolio.demo_assets import product_tour, portfolio_case_study
from src.retrieval.metrics import retrieval_metrics
from src.agent.structured_outputs import AgentRunResponse
from src.documents.upload_ingestion import ingest_uploaded_document, load_uploaded_sources
from src.guardrails import GuardrailEngine
from src.evaluation.runner import (
    export_evaluation_run,
    get_evaluation_run,
    list_evaluation_runs,
    load_cases,
    run_evaluation,
)
from src.observability.tracing import TraceLogger
from src.providers.gemini_provider import GeminiProvider
from src.rag.loaders import load_sources
from src.rag.pipeline import RagPipeline
from src.schemas import (
    AgentAnalyzeRequest,
    ChatRequest,
    ChatResponse,
    DocumentUploadResponse,
    MetadataOption,
    RagChatRequest,
    RagChatResponse,
    RagMetadataResponse,
    ReviewDecisionRequest,
    ReviewDecisionResponse,
    EvaluationRunRequest,
    ConversationCreateRequest,
    ConversationMessageRequest,
    ConversationRenameRequest,
    ProjectCreateRequest,
    ProjectUpdateRequest,
    ProjectAnalyzeRequest,
    ReviewCreateRequest,
    ReviewTransitionRequest,
    ReportCreateRequest,
    PromptCreateRequest,
    PromptActivateRequest,
    WizardSessionCreateRequest,
    WizardSessionUpdateRequest,
    WizardRunRequest,
    WizardReviewRequest,
    WizardReportRequest,
)

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
STATIC_DIR = WEB_DIR / "static"
REVIEWS_PATH = BASE_DIR / "data" / "reviews.jsonl"

# Shared application services used by this router.
# These used to live in src/api.py before the modular route refactor.
# Keeping them here exposes provider and prompt_registry for /health while
# preventing import-time failures after splitting the API into routers.
provider = GeminiProvider()
rag_pipeline = RagPipeline()
guardrails = GuardrailEngine()
trace_logger = TraceLogger()
chat_store = ChatStore()
project_store = ProjectStore()
review_store = ReviewStore()
report_generator = ReportGenerator()
prompt_registry = PromptRegistry()
groundedness_checker = GroundednessChecker()
performance_analytics = PerformanceAnalytics(trace_logger)
audit_logger = AuditLogger()
agent = GovernanceAgentOrchestrator(provider=provider, guardrails=guardrails, trace_logger=trace_logger)
multi_agent = MultiAgentReviewOrchestrator(base_agent=agent)
evidence_explorer = EvidenceExplorer(store=rag_pipeline.store)
experiment_lab = ExperimentLab(rag_pipeline=rag_pipeline)
dashboard_summary = DashboardSummary(rag_pipeline, trace_logger, project_store, review_store, report_generator, audit_logger)
wizard_store = AssessmentWizardStore()
law_guidance_advisor = LawGuidanceAdvisor()
automation_store = AutomationActionStore()
otel_adapter = OTelTraceAdapter(trace_logger)
tool_registry = ToolRegistry()
document_lifecycle = DocumentLifecycleStore()
red_team_lab = RedTeamLab(guardrails)
user_directory = UserDirectory()
report_quality_gate = ReportQualityGate()
cost_tracker = CostTracker(trace_logger)

router = APIRouter(dependencies=[Depends(permission_dependency("read"))])


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, user: UserContext = Depends(permission_dependency("chat"))) -> ChatResponse:
    preview = " ".join(message.content for message in request.messages if message.role == "user")[-500:]
    run_id = trace_logger.start_run("normal_chat", {"question": preview, "message_count": len(request.messages)})
    try:
        answer = provider.chat(request.messages)
        trace_logger.add_event(run_id, "llm_generation", {"provider": provider.provider_name, "model": provider.model})
        trace_logger.end_run(run_id, status="success", output={"answer_preview": answer[:500]})
    except Exception as exc:
        trace_logger.end_run(run_id, status="error", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return ChatResponse(provider=provider.provider_name, model=provider.model, answer=answer, trace_id=run_id)


@router.get("/rag/stats")
def rag_stats() -> Dict[str, object]:
    try:
        count = rag_pipeline.store.count_chunks()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {
        "vector_store": "qdrant",
        "collection": rag_pipeline.store.collection_name,
        "chunks": count,
        "retrieval": "dense + lexical hybrid search + hybrid reranking",
    }


@router.get("/rag/metadata", response_model=RagMetadataResponse)
def rag_metadata() -> RagMetadataResponse:
    try:
        sources = load_sources() + load_uploaded_sources()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    options = build_metadata_options(sources)
    return RagMetadataResponse(sources=sources, options=options)


@router.post("/rag/chat", response_model=RagChatResponse)
def rag_chat(request: RagChatRequest, user: UserContext = Depends(permission_dependency("chat"))) -> RagChatResponse:
    run_id = trace_logger.start_run(
        "rag_chat",
        {
            "question": request.question,
            "top_k": request.top_k,
            "candidate_k": request.candidate_k,
            "retrieval_mode": request.retrieval_mode,
            "filters": request.filters.cleaned() if request.filters else {},
        },
    )
    try:
        input_guardrails = guardrails.check_input(request.question)
        trace_logger.add_event(run_id, "guardrail_input", input_guardrails)
        metadata_filters = request.filters.cleaned() if request.filters else {}
        result = rag_pipeline.answer(
            question=request.question,
            top_k=request.top_k,
            metadata_filters=metadata_filters,
            candidate_k=request.candidate_k,
            retrieval_mode=request.retrieval_mode,
            use_reranker=request.use_reranker,
            vector_weight=request.vector_weight,
            metadata_weight=request.metadata_weight,
            reranker_weight=request.reranker_weight,
        )
        output_guardrails = guardrails.check_rag_answer(result.get("answer", ""), result.get("sources", []))
        grounding = groundedness_checker.check(result.get("answer", ""), result.get("sources", []))
        trace_logger.add_event(run_id, "retrieval", result.get("retrieval_strategy", {}))
        trace_logger.add_event(run_id, "guardrail_output", output_guardrails)
        trace_logger.add_event(run_id, "groundedness_check", grounding)
        trace_logger.add_event(run_id, "prompt_versions", prompt_registry.get_active_versions())
        result["guardrails"] = {"input": input_guardrails, "output": output_guardrails}
        result["grounding"] = grounding
        result["run_steps"] = build_rag_run_steps(result, input_guardrails, output_guardrails)
        trace_logger.add_event(run_id, "run_steps", {"steps": result["run_steps"]})
        result["trace_id"] = run_id
        trace_logger.end_run(
            run_id,
            status="success",
            output={
                "source_count": len(result.get("sources", [])),
                "grounding_support_score": result.get("grounding", {}).get("support_score"),
                "requires_human_review": input_guardrails.get("requires_human_review") or output_guardrails.get("requires_human_review"),
            },
        )
    except Exception as exc:
        trace_logger.end_run(run_id, status="error", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return RagChatResponse(**result)


@router.post("/agent/analyze", response_model=AgentRunResponse)
def agent_analyze(request: AgentAnalyzeRequest, user: UserContext = Depends(permission_dependency("analyze"))) -> AgentRunResponse:
    try:
        metadata_filters = request.filters.cleaned() if request.filters else {}
        return agent.analyze(
            system_description=request.system_description,
            question=request.question,
            top_k=request.top_k,
            candidate_k=request.candidate_k,
            retrieval_mode=request.retrieval_mode,
            filters=metadata_filters,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    category: str = Form("law"),
    document_type: str = Form("uploaded_document"),
    source_type: str = Form("user_upload"),
    jurisdiction: str = Form("Unknown"),
    jurisdiction_code: str = Form("CUSTOM"),
    region: str = Form("custom"),
    publisher: str = Form("User uploaded"),
    year: int = Form(2026),
    language: str = Form("en"),
    legal_status: str = Form("reference"),
    topics: str = Form("custom"),
    official: bool = Form(False),
    user: UserContext = Depends(permission_dependency("upload")),
) -> DocumentUploadResponse:
    run_id = trace_logger.start_run("document_upload", {"title": title, "filename": file.filename})
    try:
        topic_list = [item.strip() for item in topics.split(",") if item.strip()]
        result = await ingest_uploaded_document(
            file=file,
            title=title,
            category=category,
            document_type=document_type,
            source_type=source_type,
            jurisdiction=jurisdiction,
            jurisdiction_code=jurisdiction_code,
            region=region,
            publisher=publisher,
            year=year,
            language=language,
            legal_status=legal_status,
            topics=topic_list,
            official=official,
        )
        trace_logger.end_run(run_id, status="success", output=result)
        audit_logger.log("document_uploaded", actor=user.username, role=user.role, resource_type="document", resource_id=result.get("source_id"), details={"title": title, "chunks_indexed": result.get("chunks_indexed")})
        return DocumentUploadResponse(**result)
    except Exception as exc:
        trace_logger.end_run(run_id, status="error", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/traces")
def list_traces(limit: int = 50) -> List[Dict[str, Any]]:
    return trace_logger.list_traces(limit=limit)


@router.get("/traces/{run_id}")
def get_trace(run_id: str) -> Dict[str, Any]:
    trace = trace_logger.get_trace(run_id)
    if trace is None:
        raise HTTPException(status_code=404, detail="Trace not found")
    return trace


@router.get("/traces/{run_id}/view")
def get_trace_view(run_id: str) -> Dict[str, Any]:
    trace = trace_logger.get_trace_view(run_id)
    if trace is None:
        raise HTTPException(status_code=404, detail="Trace not found")
    return trace


@router.post("/conversations")
def create_conversation(request: ConversationCreateRequest) -> Dict[str, Any]:
    return chat_store.create_conversation(mode=request.mode, title=request.title)


@router.get("/conversations")
def list_conversations(limit: int = 50) -> List[Dict[str, Any]]:
    return chat_store.list_conversations(limit=limit)


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str) -> Dict[str, Any]:
    conversation = chat_store.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.post("/conversations/{conversation_id}/messages")
def add_conversation_message(conversation_id: str, request: ConversationMessageRequest) -> Dict[str, Any]:
    try:
        return chat_store.add_message(conversation_id, request.model_dump())
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Conversation not found") from exc


@router.patch("/conversations/{conversation_id}")
def rename_conversation(conversation_id: str, request: ConversationRenameRequest) -> Dict[str, Any]:
    try:
        return chat_store.rename_conversation(conversation_id, request.title)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Conversation not found") from exc


@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str) -> Dict[str, Any]:
    deleted = chat_store.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True, "conversation_id": conversation_id}


@router.post("/conversations/{conversation_id}/clear")
def clear_conversation(conversation_id: str) -> Dict[str, Any]:
    try:
        return chat_store.clear_messages(conversation_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Conversation not found") from exc


@router.get("/evals/cases")
def eval_cases() -> List[Dict[str, Any]]:
    try:
        return load_cases()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/evals/run")
def eval_run(request: EvaluationRunRequest, user: UserContext = Depends(permission_dependency("run_evals"))) -> Dict[str, Any]:
    run_id = trace_logger.start_run("evaluation", {"case_ids": request.case_ids})
    try:
        result = run_evaluation(case_ids=request.case_ids or None, save=request.save)
        trace_logger.end_run(
            run_id,
            status="success",
            output={"eval_run_id": result.get("run_id"), "summary": result.get("summary", {})},
        )
        audit_logger.log("evaluation_run_completed", resource_type="evaluation", resource_id=result.get("run_id"), details={"summary": result.get("summary", {})})
        return result
    except Exception as exc:
        trace_logger.end_run(run_id, status="error", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/evals/results")
def eval_results(limit: int = 30) -> List[Dict[str, Any]]:
    return list_evaluation_runs(limit=limit)


@router.get("/evals/results/{run_id}")
def eval_result(run_id: str) -> Dict[str, Any]:
    result = get_evaluation_run(run_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    return result


@router.get("/evals/results/{run_id}/export")
def eval_export(run_id: str, format: str = "json") -> Response:
    try:
        content, media_type, filename = export_evaluation_run(run_id, format)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Evaluation run not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/reviews/decision", response_model=ReviewDecisionResponse)
def review_decision(request: ReviewDecisionRequest) -> ReviewDecisionResponse:
    REVIEWS_PATH.parent.mkdir(parents=True, exist_ok=True)
    record = request.model_dump()
    REVIEWS_PATH.open("a", encoding="utf-8").write(json.dumps(record, ensure_ascii=False) + "\n")
    trace_logger.add_event(
        request.trace_id,
        "human_review_submitted",
        {"approved": request.approved, "reviewer": request.reviewer, "notes": request.notes},
    )
    return ReviewDecisionResponse(
        trace_id=request.trace_id,
        approved=request.approved,
        status="approved" if request.approved else "rejected_or_needs_changes",
    )



# ---------------------------------------------------------------------------
# Next-level portfolio features: auth, audit, background ingestion jobs,
# retrieval metrics, multi-agent review mode and deployment/ops support.
# ---------------------------------------------------------------------------

@router.post("/demo/workspace")
def seed_demo(user: UserContext = Depends(permission_dependency("manage_settings"))) -> Dict[str, Any]:
    # In local mode this is intentionally available to simplify portfolio demos.
    # When AUTH_ENABLED=true, restrict it to admin through role permissions later.
    result = seed_demo_workspace(project_store, review_store, report_generator, trace_logger, chat_store, audit_logger)
    audit_logger.log("demo_workspace_loaded", actor=user.username, role=user.role, resource_type="demo", resource_id="workspace", details=result)
    return result

@router.get("/audit/events")
def audit_events(limit: int = 100, action: str = "", resource_type: str = "", user: UserContext = Depends(permission_dependency("view_audit"))) -> List[Dict[str, Any]]:
    return audit_logger.list_events(limit=limit, action=action or None, resource_type=resource_type or None)


@router.get("/audit/summary")
def audit_summary(user: UserContext = Depends(permission_dependency("view_audit"))) -> Dict[str, Any]:
    return audit_logger.summary()


@router.post("/documents/upload-job")
async def upload_document_job(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(...),
    category: str = Form("policy"),
    document_type: str = Form("uploaded_document"),
    source_type: str = Form("user_upload"),
    jurisdiction: str = Form("Unknown"),
    jurisdiction_code: str = Form("CUSTOM"),
    region: str = Form("custom"),
    publisher: str = Form("User uploaded"),
    year: int = Form(2026),
    language: str = Form("en"),
    legal_status: str = Form("reference"),
    topics: str = Form("custom"),
    official: bool = Form(False),
    user: UserContext = Depends(permission_dependency("manage_ingestion")),
) -> Dict[str, Any]:
    file_path = save_upload_for_job(file.file, file.filename or "uploaded_document.txt")
    payload = {
        "file_path": str(file_path),
        "filename": file.filename or file_path.name,
        "title": title,
        "category": category,
        "document_type": document_type,
        "source_type": source_type,
        "jurisdiction": jurisdiction,
        "jurisdiction_code": jurisdiction_code,
        "region": region,
        "publisher": publisher,
        "year": year,
        "language": language,
        "legal_status": legal_status,
        "topics": [item.strip() for item in topics.split(",") if item.strip()],
        "official": official,
    }
    job = job_store.create_job(payload)
    audit_logger.log("ingestion_job_created", actor=user.username, role=user.role, resource_type="ingestion_job", resource_id=job["job_id"], details={"title": title, "filename": payload["filename"]})
    background_tasks.add_task(run_ingestion_job, job["job_id"])
    return job


@router.get("/ingestion/jobs")
def list_ingestion_jobs(limit: int = 50, user: UserContext = Depends(permission_dependency("read"))) -> List[Dict[str, Any]]:
    return job_store.list_jobs(limit=limit)


@router.get("/ingestion/jobs/{job_id}")
def get_ingestion_job(job_id: str, user: UserContext = Depends(permission_dependency("read"))) -> Dict[str, Any]:
    job = job_store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Ingestion job not found")
    return job


@router.post("/retrieval/inspect")
def inspect_retrieval(request: RagChatRequest, user: UserContext = Depends(permission_dependency("read"))) -> Dict[str, Any]:
    filters = request.filters.cleaned() if request.filters else {}
    retrieval = rag_pipeline.retrieve(
        question=request.question,
        top_k=request.top_k,
        metadata_filters=filters,
        candidate_k=request.candidate_k,
        retrieval_mode=request.retrieval_mode,
        use_reranker=request.use_reranker,
        vector_weight=request.vector_weight,
        metadata_weight=request.metadata_weight,
        reranker_weight=request.reranker_weight,
    )
    return {
        "question": request.question,
        "sources": retrieval.get("sources", []),
        "applied_filters": retrieval.get("applied_filters", {}),
        "retrieval_strategy": retrieval.get("retrieval_strategy", {}),
        "diagnostics": {
            "source_count": len(retrieval.get("sources", [])),
            "dense_candidates": (retrieval.get("retrieval_strategy", {}).get("first_stage", {}) or {}).get("dense_candidate_count", 0),
            "keyword_candidates": (retrieval.get("retrieval_strategy", {}).get("first_stage", {}) or {}).get("keyword_candidate_count", 0),
            "fusion": (retrieval.get("retrieval_strategy", {}).get("first_stage", {}) or {}).get("fusion"),
        },
    }


@router.post("/retrieval/metrics")
def retrieval_metrics_endpoint(payload: Dict[str, Any], user: UserContext = Depends(permission_dependency("read"))) -> Dict[str, Any]:
    sources = payload.get("sources", []) or []
    expected = payload.get("expected_source_ids", []) or []
    k = int(payload.get("k", 5))
    return retrieval_metrics(sources, expected, k=k)


@router.post("/multi-agent/review")
def multi_agent_review(request: AgentAnalyzeRequest, user: UserContext = Depends(permission_dependency("run_multi_agent"))) -> Dict[str, Any]:
    filters = request.filters.cleaned() if request.filters else {}
    run_id = trace_logger.start_run("multi_agent_review", {"question": request.question, "system_description_preview": request.system_description[:500]})
    try:
        result = multi_agent.review(
            system_description=request.system_description,
            question=request.question,
            top_k=min(request.top_k, 5),
            candidate_k=request.candidate_k,
            retrieval_mode=request.retrieval_mode,
            filters=filters,
        )
        trace_logger.add_event(run_id, "multi_agent_specialists", {"count": len(result.get("specialist_results", []))})
        trace_logger.end_run(run_id, status="success", output={"final_risk_level": result.get("final_risk_level"), "source_count": len(result.get("sources", []))})
        result["trace_id"] = run_id
        audit_logger.log("multi_agent_review_completed", actor=user.username, role=user.role, resource_type="multi_agent_review", resource_id=result.get("review_id"), details={"risk": result.get("final_risk_level"), "trace_id": run_id})
        return result
    except Exception as exc:
        trace_logger.end_run(run_id, status="error", error=str(exc))
        audit_logger.log("multi_agent_review_failed", actor=user.username, role=user.role, resource_type="multi_agent_review", status="error", details={"error": str(exc)})
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/deployment/readiness/basic")
def deployment_readiness_basic() -> Dict[str, Any]:
    """Lightweight readiness diagnostic kept for quick local debugging.

    The main production-style endpoint is /deployment/readiness near the end
    of this module. Keeping this under /basic avoids route shadowing.
    """
    from src.config import settings

    checks: Dict[str, Any] = {
        "api": "ok",
        "qdrant": "unknown",
        "qdrant_url": getattr(rag_pipeline.store, "qdrant_url", settings.qdrant_url),
        "rag_chunks": 0,
        "auth_enabled": auth_enabled(),
        "qdrant_hint": "Qdrant should be reachable from the API process. Local uvicorn usually uses http://localhost:6333; Docker API should use http://qdrant:6333.",
    }
    try:
        checks["rag_chunks"] = rag_pipeline.store.count_chunks()
        checks["qdrant"] = "ok"
    except Exception as exc:
        checks["qdrant"] = f"error: {exc}"
        checks["qdrant_error_type"] = exc.__class__.__name__
    checks["ready"] = checks["api"] == "ok" and checks["qdrant"] == "ok"
    return checks



# ---------------------------------------------------------------------------
# Enterprise transparency features: SQL persistence, dashboard, evidence
# explorer, experiment lab, citation/claim verification and secrets diagnostics.
# ---------------------------------------------------------------------------

@router.on_event("startup")
def startup_init_database() -> None:
    # Create SQL tables on startup. SQLite is used for local demos; PostgreSQL
    # is used automatically when DATABASE_URL points to postgres/postgresql.
    try:
        database.init()
    except Exception:
        # Keep the app usable even if optional DB is temporarily unavailable.
        pass




@router.post("/db/migrate")
def db_migrate(user: UserContext = Depends(permission_dependency("view_audit"))) -> Dict[str, Any]:
    try:
        from alembic.config import Config
        from alembic import command
        cfg = Config(str(BASE_DIR / "alembic.ini"))
        command.upgrade(cfg, "head")
        audit_logger.log("db_migration_completed", actor=user.username, role=user.role, resource_type="database", resource_id="alembic_head")
        return {"status": "ok", "migration": "head"}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}

@router.get("/db/status")
def db_status(user: UserContext = Depends(permission_dependency("read"))) -> Dict[str, Any]:
    return database.status()


@router.post("/db/records/{kind}")
def db_upsert_record(kind: str, payload: Dict[str, Any], user: UserContext = Depends(permission_dependency("read"))) -> Dict[str, Any]:
    result = database.upsert_record(kind=kind, payload=payload, external_id=payload.get("record_id") or payload.get("id"))
    audit_logger.log("db_record_upserted", actor=user.username, role=user.role, resource_type="db_record", resource_id=result.get("record_id"), details={"kind": kind})
    return result


@router.get("/db/records")
def db_list_records(kind: str = "", limit: int = 100, user: UserContext = Depends(permission_dependency("read"))) -> List[Dict[str, Any]]:
    return database.list_records(kind=kind or None, limit=limit)


@router.get("/dashboard/summary")
def dashboard() -> Dict[str, Any]:
    return dashboard_summary.build()


@router.get("/evidence/documents")
def evidence_documents(limit: int = 2000, user: UserContext = Depends(permission_dependency("read"))) -> List[Dict[str, Any]]:
    return evidence_explorer.list_documents(limit=limit)


@router.get("/evidence/chunks")
def evidence_chunks(source_id: str = "", limit: int = 200, user: UserContext = Depends(permission_dependency("read"))) -> List[Dict[str, Any]]:
    return evidence_explorer.list_chunks(source_id=source_id or None, limit=limit)


@router.get("/evidence/chunks/{source_id}/{chunk_index}")
def evidence_chunk_detail(source_id: str, chunk_index: int, window: int = 1, user: UserContext = Depends(permission_dependency("read"))) -> Dict[str, Any]:
    return evidence_explorer.chunk_detail(source_id=source_id, chunk_index=chunk_index, window=window)


@router.get("/evidence/search")
def evidence_search(query: str, source_id: str = "", limit: int = 10, user: UserContext = Depends(permission_dependency("read"))) -> Dict[str, Any]:
    if not query.strip():
        raise HTTPException(status_code=400, detail="query is required")
    return evidence_explorer.lexical_search(query=query, source_id=source_id or None, limit=limit)


@router.post("/experiments/run")
def run_experiment(payload: Dict[str, Any], user: UserContext = Depends(permission_dependency("run_evals"))) -> Dict[str, Any]:
    question = payload.get("question") or ""
    if not question.strip():
        raise HTTPException(status_code=400, detail="question is required")
    filters = payload.get("filters") or {}
    result = experiment_lab.run(
        question=question,
        expected_source_ids=payload.get("expected_source_ids") or [],
        filters=filters,
        configs=payload.get("configs") or None,
        generate_answers=bool(payload.get("generate_answers", True)),
    )
    audit_logger.log("experiment_run_completed", actor=user.username, role=user.role, resource_type="experiment", resource_id=result.get("experiment_id"), details={"winner": result.get("winner")})
    return result


@router.get("/experiments")
def list_experiments(limit: int = 30, user: UserContext = Depends(permission_dependency("read"))) -> List[Dict[str, Any]]:
    return experiment_lab.list_runs(limit=limit)


@router.get("/experiments/{experiment_id}")
def get_experiment(experiment_id: str, user: UserContext = Depends(permission_dependency("read"))) -> Dict[str, Any]:
    run = experiment_lab.get_run(experiment_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return run


@router.post("/groundedness/claims")
def claim_level_verification(payload: Dict[str, Any], user: UserContext = Depends(permission_dependency("read"))) -> Dict[str, Any]:
    return groundedness_checker.check(payload.get("answer", ""), payload.get("sources", []) or [])


@router.get("/security/config")
def security_config(user: UserContext = Depends(permission_dependency("view_audit"))) -> Dict[str, Any]:
    return startup_security_report()


@router.post("/security/redact")
def security_redact(payload: Dict[str, Any], user: UserContext = Depends(permission_dependency("view_audit"))) -> Dict[str, Any]:
    text = str(payload.get("text") or "")
    return {"redacted": redact_text(text)}


@router.get("/security/safe-config")
def security_safe_config(user: UserContext = Depends(permission_dependency("view_audit"))) -> Dict[str, Any]:
    return safe_config_snapshot()


def build_rag_run_steps(result: Dict[str, Any], input_guardrails: Dict[str, Any], output_guardrails: Dict[str, Any]) -> List[Dict[str, Any]]:
    strategy = result.get("retrieval_strategy", {}) or {}
    first_stage = strategy.get("first_stage", {}) or {}
    sources = result.get("sources", []) or []
    return [
        {
            "label": "Input guardrails",
            "status": "warning" if input_guardrails.get("warnings") else "ok",
            "detail": f"{len(input_guardrails.get('warnings', []) or [])} warning(s)",
        },
        {
            "label": "Query embedding",
            "status": "ok",
            "detail": "Gemini embedding generated for semantic search",
        },
        {
            "label": "Qdrant dense search",
            "status": "ok" if first_stage.get("dense_candidate_count", 0) else "warning",
            "detail": f"{first_stage.get('dense_candidate_count', 0)} dense candidate(s)",
        },
        {
            "label": "Lexical keyword search",
            "status": "ok" if first_stage.get("keyword_candidate_count", 0) else "warning",
            "detail": f"{first_stage.get('keyword_candidate_count', 0)} keyword candidate(s)",
        },
        {
            "label": "Fusion + reranking",
            "status": "ok" if sources else "warning",
            "detail": f"{strategy.get('llm_reranker_status', 'unknown')} · final sources={len(sources)}",
        },
        {
            "label": "Answer grounding",
            "status": "ok" if sources else "warning",
            "detail": "answer generated from retrieved context" if sources else "no sources available",
        },
        {
            "label": "Output guardrails",
            "status": "warning" if output_guardrails.get("warnings") else "ok",
            "detail": f"{len(output_guardrails.get('warnings', []) or [])} warning(s)",
        },
    ]

def build_metadata_options(sources: List[Dict[str, Any]]) -> Dict[str, List[MetadataOption]]:
    return {
        "source_id": [MetadataOption(value=source["id"], label=source.get("title", source["id"])) for source in sources],
        "category": unique_options(sources, "category"),
        "document_type": unique_options(sources, "document_type"),
        "source_type": unique_options(sources, "source_type"),
        "jurisdiction_code": unique_options(sources, "jurisdiction_code"),
        "region": unique_options(sources, "region"),
        "publisher": unique_options(sources, "publisher"),
        "language": unique_options(sources, "language"),
        "legal_status": unique_options(sources, "legal_status"),
        "topic": unique_topic_options(sources),
    }


def unique_options(sources: List[Dict[str, Any]], field: str) -> List[MetadataOption]:
    values = sorted({str(source.get(field)) for source in sources if source.get(field) is not None})
    return [MetadataOption(value=value, label=humanize(value)) for value in values]


def unique_topic_options(sources: List[Dict[str, Any]]) -> List[MetadataOption]:
    topics = set()
    for source in sources:
        for topic in source.get("topics", []):
            topics.add(str(topic))
    return [MetadataOption(value=value, label=humanize(value)) for value in sorted(topics)]


def humanize(value: str) -> str:
    return value.replace("_", " ").replace("/", " / ").title()


# ---------------------------------------------------------------------------
# Portfolio-grade feature endpoints: project memory, reviews, reports,
# prompt versioning, performance analytics, streaming, and groundedness.
# ---------------------------------------------------------------------------

@router.post("/projects")
def create_project(request: ProjectCreateRequest, user: UserContext = Depends(permission_dependency("manage_projects"))) -> Dict[str, Any]:
    project = project_store.create_project(request.model_dump())
    audit_logger.log("project_created", resource_type="project", resource_id=project.get("project_id"), details={"name": project.get("name")})
    return project


@router.get("/projects")
def list_projects(limit: int = 100) -> List[Dict[str, Any]]:
    return project_store.list_projects(limit=limit)


@router.get("/projects/{project_id}")
def get_project(project_id: str) -> Dict[str, Any]:
    project = project_store.get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.patch("/projects/{project_id}")
def update_project(project_id: str, request: ProjectUpdateRequest, user: UserContext = Depends(permission_dependency("manage_projects"))) -> Dict[str, Any]:
    try:
        return project_store.update_project(project_id, request.model_dump(exclude_unset=True))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Project not found") from exc


@router.delete("/projects/{project_id}")
def delete_project(project_id: str, user: UserContext = Depends(permission_dependency("manage_projects"))) -> Dict[str, Any]:
    deleted = project_store.delete_project(project_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"deleted": True, "project_id": project_id}


@router.post("/projects/{project_id}/analyze", response_model=AgentRunResponse)
def analyze_project(project_id: str, request: ProjectAnalyzeRequest, user: UserContext = Depends(permission_dependency("analyze"))) -> AgentRunResponse:
    project = project_store.get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    system_description = project_store.build_system_description(project)
    metadata_filters = request.filters.cleaned() if request.filters else {}
    result = agent.analyze(
        system_description=system_description,
        question=request.question or "Assess this saved AI system profile for AI governance, AI Act, GDPR and risk-management obligations.",
        top_k=request.top_k,
        candidate_k=request.candidate_k,
        retrieval_mode=request.retrieval_mode,
        filters=metadata_filters,
    )
    project_store.add_assessment(
        project_id,
        {
            "trace_id": result.trace_id,
            "assessment": result.assessment.model_dump(),
            "human_review": result.human_review.model_dump(),
            "source_count": len(result.sources),
            "grounding": result.grounding,
        },
    )
    return result


@router.post("/reviews")
def create_review(request: ReviewCreateRequest, user: UserContext = Depends(permission_dependency("manage_reviews"))) -> Dict[str, Any]:
    review = review_store.create_review(request.model_dump())
    if review.get("project_id"):
        project_store.add_review(review["project_id"], review)
    audit_logger.log("review_created", resource_type="review", resource_id=review.get("review_id"), details={"status": review.get("status"), "risk_level": review.get("risk_level")})
    return review


@router.get("/reviews")
def list_reviews(status: str = "", limit: int = 100) -> List[Dict[str, Any]]:
    return review_store.list_reviews(status=status or None, limit=limit)


@router.get("/reviews/{review_id}")
def get_review(review_id: str) -> Dict[str, Any]:
    review = review_store.get_review(review_id)
    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")
    return review


def _transition_review(review_id: str, action: str, request: ReviewTransitionRequest) -> Dict[str, Any]:
    try:
        review = review_store.transition(review_id, action=action, reviewer=request.reviewer, notes=request.notes or "")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Review not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if review.get("trace_id"):
        trace_logger.add_event(review["trace_id"], "review_workflow_transition", {"review_id": review_id, "action": action, "status": review.get("status"), "reviewer": request.reviewer})
    if review.get("project_id"):
        project_store.add_review(review["project_id"], review)
    audit_logger.log("review_transition", actor=request.reviewer, resource_type="review", resource_id=review_id, details={"action": action, "status": review.get("status")})
    return review


@router.post("/reviews/{review_id}/approve")
def approve_review(review_id: str, request: ReviewTransitionRequest, user: UserContext = Depends(permission_dependency("manage_reviews"))) -> Dict[str, Any]:
    return _transition_review(review_id, "approve", request)


@router.post("/reviews/{review_id}/reject")
def reject_review(review_id: str, request: ReviewTransitionRequest, user: UserContext = Depends(permission_dependency("manage_reviews"))) -> Dict[str, Any]:
    return _transition_review(review_id, "reject", request)


@router.post("/reviews/{review_id}/request-changes")
def request_review_changes(review_id: str, request: ReviewTransitionRequest, user: UserContext = Depends(permission_dependency("manage_reviews"))) -> Dict[str, Any]:
    return _transition_review(review_id, "request_changes", request)


@router.post("/reviews/{review_id}/finalize")
def finalize_review(review_id: str, request: ReviewTransitionRequest, user: UserContext = Depends(permission_dependency("manage_reviews"))) -> Dict[str, Any]:
    return _transition_review(review_id, "finalize", request)


@router.post("/reports")
def create_report(request: ReportCreateRequest, user: UserContext = Depends(permission_dependency("generate_reports"))) -> Dict[str, Any]:
    payload = dict(request.payload or {})
    payload.setdefault("project_id", request.project_id)
    payload.setdefault("trace_id", request.trace_id)
    payload.setdefault("title", request.title)
    payload.setdefault("prompt_versions", prompt_registry.get_active_versions())
    trace_exists = bool(payload.get("trace_id") and trace_logger.get_trace(str(payload.get("trace_id"))))
    payload["quality_gate"] = report_quality_gate.evaluate(payload, trace_exists=trace_exists)
    report = report_generator.create_report(payload, fmt=request.format)
    if request.project_id:
        project_store.add_report(request.project_id, report)
    audit_logger.log("report_created", resource_type="report", resource_id=report.get("report_id"), details={"format": request.format, "title": request.title})
    return report


@router.get("/reports")
def list_reports(limit: int = 100) -> List[Dict[str, Any]]:
    return report_generator.list_reports(limit=limit)


@router.get("/reports/{report_id}/download")
def download_report(report_id: str) -> Response:
    try:
        content, media_type, filename = report_generator.get_report_file(report_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Report not found") from exc
    return Response(content=content, media_type=media_type, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/prompts")
def list_prompts() -> List[Dict[str, Any]]:
    return prompt_registry.list_prompts()


@router.get("/prompts/active")
def active_prompts() -> Dict[str, str]:
    return prompt_registry.get_active_versions()


@router.post("/prompts")
def create_prompt_version(request: PromptCreateRequest, user: UserContext = Depends(permission_dependency("manage_prompts"))) -> Dict[str, Any]:
    try:
        prompt = prompt_registry.create_prompt_version(request.model_dump())
        audit_logger.log("prompt_version_created", resource_type="prompt", resource_id=f"{request.name}:{request.version}", details={"name": request.name, "version": request.version})
        return prompt
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/prompts/activate")
def activate_prompt(request: PromptActivateRequest, user: UserContext = Depends(permission_dependency("manage_prompts"))) -> Dict[str, Any]:
    try:
        result = prompt_registry.set_active(request.name, request.version)
        audit_logger.log("prompt_version_activated", resource_type="prompt", resource_id=f"{request.name}:{request.version}", details={"name": request.name, "version": request.version})
        return result
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Prompt version not found") from exc


@router.get("/performance/summary")
def performance_summary(limit: int = 200, scope: str = "all", conversation_id: str = "") -> Dict[str, Any]:
    if scope == "conversation":
        if not conversation_id:
            return performance_analytics.summary(limit=limit, trace_ids=set(), scope_label="Current conversation · no conversation selected")
        conversation = chat_store.get_conversation(conversation_id)
        if conversation is None:
            return performance_analytics.summary(limit=limit, trace_ids=set(), scope_label="Current conversation · not found")
        trace_ids: Set[str] = {
            str(message.get("trace_id"))
            for message in conversation.get("messages", []) or []
            if message.get("trace_id")
        }
        title = conversation.get("title") or conversation_id
        return performance_analytics.summary(limit=limit, trace_ids=trace_ids, scope_label=f"Current conversation · {title}")
    return performance_analytics.summary(limit=limit, scope_label="All project traces")


@router.post("/groundedness/check")
def check_groundedness(payload: Dict[str, Any]) -> Dict[str, Any]:
    return groundedness_checker.check(payload.get("answer", ""), payload.get("sources", []) or [])


@router.post("/rag/chat/stream")
def rag_chat_stream(request: RagChatRequest) -> StreamingResponse:
    def events():
        import json as _json
        import time as _time
        def send(event: str, data: Dict[str, Any]) -> str:
            return f"event: {event}\ndata: {_json.dumps(data, ensure_ascii=False, default=str)}\n\n"
        planned = [
            "Input guardrails",
            "Query embedding",
            "Qdrant dense retrieval",
            "Lexical/BM25 retrieval",
            "Fusion and reranking",
            "Answer generation",
            "Claim-level grounding check",
            "Trace and chat persistence",
        ]
        for label in planned[:5]:
            yield send("step", {"label": label, "status": "running"})
            _time.sleep(0.03)
        result = rag_chat(request)
        for label in planned[5:]:
            yield send("step", {"label": label, "status": "ok", "trace_id": result.trace_id})
            _time.sleep(0.02)
        yield send("final", result.model_dump())
    return StreamingResponse(events(), media_type="text/event-stream")


@router.post("/agent/analyze/stream")
def agent_analyze_stream(request: AgentAnalyzeRequest) -> StreamingResponse:
    def events():
        import json as _json
        import time as _time
        def send(event: str, data: Dict[str, Any]) -> str:
            return f"event: {event}\ndata: {_json.dumps(data, ensure_ascii=False, default=str)}\n\n"
        planned = [
            "Input guardrails",
            "Classify AI system",
            "Build governance retrieval query",
            "Call search_documents tool",
            "Generate structured assessment",
            "Output guardrails",
            "Human review decision",
            "Trace and audit persistence",
        ]
        for label in planned[:4]:
            yield send("step", {"label": label, "status": "running"})
            _time.sleep(0.03)
        result = agent_analyze(request)
        for label in planned[4:]:
            yield send("step", {"label": label, "status": "ok", "trace_id": result.trace_id})
            _time.sleep(0.02)
        yield send("final", result.model_dump())
    return StreamingResponse(events(), media_type="text/event-stream")


# ---------------------------------------------------------------------------
# Product complement features: automation, OTel spans, tool registry,
# document lifecycle, red-team lab and portfolio/demo packaging.
# ---------------------------------------------------------------------------

# Automation routes moved to src/routes/automation.py


@router.get("/otel/summary")
def otel_summary(limit: int = 100) -> Dict[str, Any]:
    return otel_adapter.summary(limit=limit)


@router.get("/otel/traces/{run_id}/spans")
def otel_trace_spans(run_id: str) -> Dict[str, Any]:
    detail = otel_adapter.trace_spans(run_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Trace not found")
    return detail


@router.get("/tools/registry")
def tools_registry(category: str = "", enabled_only: bool = False, user: UserContext = Depends(permission_dependency("view_tools"))) -> Dict[str, Any]:
    return {"categories": tool_registry.categories(), "tools": tool_registry.list_tools(category=category or None, enabled_only=enabled_only)}


@router.get("/tools/registry/{tool_name}")
def get_tool_registry_item(tool_name: str, user: UserContext = Depends(permission_dependency("view_tools"))) -> Dict[str, Any]:
    tool = tool_registry.get_tool(tool_name)
    if tool is None:
        raise HTTPException(status_code=404, detail="Tool not found")
    return tool


@router.get("/documents/lifecycle")
def document_lifecycle_list(user: UserContext = Depends(permission_dependency("read"))) -> List[Dict[str, Any]]:
    return document_lifecycle.list_documents()


@router.post("/documents/lifecycle/{source_id}/status")
def update_document_lifecycle_status(source_id: str, payload: Dict[str, Any], user: UserContext = Depends(permission_dependency("manage_lifecycle"))) -> Dict[str, Any]:
    try:
        record = document_lifecycle.update_status(source_id, status=payload.get("status", "active"), notes=payload.get("notes", ""), actor=user.username)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    audit_logger.log("document_lifecycle_status_changed", actor=user.username, role=user.role, resource_type="document", resource_id=source_id, details=record)
    return record


@router.post("/documents/lifecycle/{source_id}/mark-reindexed")
def mark_document_reindexed(source_id: str, user: UserContext = Depends(permission_dependency("manage_lifecycle"))) -> Dict[str, Any]:
    record = document_lifecycle.mark_reindexed(source_id, actor=user.username)
    audit_logger.log("document_marked_reindexed", actor=user.username, role=user.role, resource_type="document", resource_id=source_id, details=record)
    return record


@router.get("/documents/reindex-plan")
def document_reindex_plan(source_id: str = "") -> Dict[str, Any]:
    return document_lifecycle.reindex_plan(source_id=source_id or None)


@router.get("/redteam/cases")
def redteam_cases() -> List[Dict[str, Any]]:
    return red_team_lab.cases()


@router.post("/redteam/run")
def redteam_run(payload: Dict[str, Any], user: UserContext = Depends(permission_dependency("run_redteam"))) -> Dict[str, Any]:
    result = red_team_lab.run(case_ids=payload.get("case_ids") or None)
    audit_logger.log("redteam_run_completed", actor=user.username, role=user.role, resource_type="redteam", resource_id=result.get("run_id"), details={"pass_rate": result.get("pass_rate"), "total": result.get("total")})
    return result


@router.get("/portfolio/tour")
def portfolio_tour_endpoint() -> List[Dict[str, Any]]:
    return product_tour()


@router.get("/portfolio/case-study")
def portfolio_case_study_endpoint() -> Dict[str, Any]:
    return portfolio_case_study()



# Backoffice, quality gate and cost routes moved to src/routes/backoffice.py

# ---------------------------------------------------------------------------
# Guided assessment wizard and production deployment support
# ---------------------------------------------------------------------------

@router.post("/wizard/legal-guidance")
def wizard_legal_guidance(payload: Dict[str, Any], user: UserContext = Depends(permission_dependency("analyze"))) -> Dict[str, Any]:
    profile = payload.get("profile") if isinstance(payload.get("profile"), dict) else payload
    result = law_guidance_advisor.recommend(profile or {})
    audit_logger.log("wizard_legal_guidance_requested", actor=user.username, role=user.role, resource_type="wizard", resource_id="legal_guidance", details={"source_count": len(result.get("recommended_sources") or [])})
    return result

@router.post("/wizard/sessions")
def create_wizard_session(request: WizardSessionCreateRequest) -> Dict[str, Any]:
    payload = request.model_dump()
    if (payload.get("law_selection_mode") or "auto") == "auto" and not payload.get("law_guidance"):
        guidance = law_guidance_advisor.recommend(payload)
        payload["law_guidance"] = guidance
        payload["question"] = payload.get("question") or guidance.get("recommended_question")
    project = None
    if request.create_project:
        project = project_store.create_project({
            "name": request.name,
            "purpose": request.purpose,
            "description": request.description,
            "owner": request.owner,
            "users": request.users,
            "data_categories": request.data_categories,
            "deployment_context": request.deployment_context,
            "risk_notes": request.risk_notes,
            "status": "assessment_wizard",
        })
        audit_logger.log("wizard_project_created", resource_type="project", resource_id=project.get("project_id"), details={"name": project.get("name")})
    session = wizard_store.create_session(payload, project=project)
    audit_logger.log("wizard_session_created", resource_type="wizard_session", resource_id=session.get("session_id"), details={"title": session.get("title"), "project_id": session.get("project_id")})
    return session


@router.get("/wizard/sessions")
def list_wizard_sessions(limit: int = 50) -> List[Dict[str, Any]]:
    return wizard_store.list_sessions(limit=limit)


@router.get("/wizard/sessions/{session_id}")
def get_wizard_session(session_id: str) -> Dict[str, Any]:
    session = wizard_store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Wizard session not found")
    return session


@router.patch("/wizard/sessions/{session_id}")
def update_wizard_session(session_id: str, request: WizardSessionUpdateRequest) -> Dict[str, Any]:
    try:
        return wizard_store.update_session(session_id, request.model_dump(exclude_unset=True))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Wizard session not found") from exc


@router.post("/wizard/sessions/{session_id}/run")
def run_wizard_assessment(session_id: str, request: WizardRunRequest) -> Dict[str, Any]:
    session = wizard_store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Wizard session not found")
    scope = session.get("scope") or {}
    question = request.question or scope.get("question") or "Assess this AI system under AI governance obligations."
    top_k = request.top_k or int(scope.get("top_k") or 5)
    candidate_k = request.candidate_k or int(scope.get("candidate_k") or 30)
    retrieval_mode = request.retrieval_mode or scope.get("retrieval_mode") or "hybrid"
    filters = wizard_store.build_filters(session)
    system_description = wizard_store.build_system_description(session)
    if bool(scope.get("use_multi_agent_review")):
        multi_result = multi_agent.review(
            system_description=system_description,
            question=question,
            top_k=min(top_k, 5),
            candidate_k=candidate_k,
            retrieval_mode=retrieval_mode,
            filters=filters,
        )
        analysis = {
            "answer": multi_result.get("final_answer", ""),
            "assessment": {
                "system_summary": system_description[:1200],
                "risk_level": multi_result.get("final_risk_level") or "unknown",
                "confidence": 0.70,
                "likely_applicable_documents": [src.get("title") or src.get("source_id") for src in (multi_result.get("sources") or [])[:8]],
                "obligations": [],
                "missing_information": [],
                "recommended_next_steps": ["Review specialist findings", "Verify cited evidence", "Approve or request changes in Human Review"],
                "caveats": ["Multi-agent review is decision support and not legal advice."],
            },
            "sources": multi_result.get("sources") or [],
            "tool_calls": [],
            "guardrails": {},
            "human_review": {
                "required": bool(multi_result.get("human_review_recommended")),
                "reasons": multi_result.get("warnings") or ["Multi-agent review should be validated by a human reviewer."],
                "recommended_reviewer": "AI governance / legal / compliance reviewer",
                "status": "pending_human_review" if multi_result.get("human_review_recommended") else "optional",
            },
            "trace_id": multi_result.get("trace_id") or multi_result.get("review_id"),
            "retrieval_strategy": {"mode": "multi_agent_review", "filters": filters},
            "grounding": {},
            "run_steps": [
                {"label": "Legal scope recommended", "status": "ok"},
                {"label": "Specialist agents executed", "status": "ok", "count": len(multi_result.get("specialist_results") or [])},
                {"label": "Findings aggregated", "status": "ok", "risk": multi_result.get("final_risk_level")},
            ],
            "multi_agent": multi_result,
        }
    else:
        result = agent.analyze(
            system_description=system_description,
            question=question,
            top_k=top_k,
            candidate_k=candidate_k,
            retrieval_mode=retrieval_mode,
            filters=filters,
        )
        analysis = result.model_dump()
    updated = wizard_store.attach_analysis(session_id, analysis)
    if updated.get("project_id"):
        project_store.add_assessment(
            updated["project_id"],
            {
                "trace_id": analysis.get("trace_id"),
                "assessment": analysis.get("assessment"),
                "human_review": analysis.get("human_review"),
                "source_count": len(analysis.get("sources") or []),
                "grounding": analysis.get("grounding"),
                "wizard_session_id": session_id,
            },
        )
    audit_logger.log("wizard_assessment_run", resource_type="wizard_session", resource_id=session_id, details={"trace_id": analysis.get("trace_id"), "sources": len(analysis.get("sources") or [])})
    return updated


@router.post("/wizard/sessions/{session_id}/review")
def create_wizard_review(session_id: str, request: WizardReviewRequest) -> Dict[str, Any]:
    session = wizard_store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Wizard session not found")
    analysis = session.get("analysis") or {}
    assessment = analysis.get("assessment") or {}
    review = review_store.create_review({
        "project_id": session.get("project_id"),
        "trace_id": analysis.get("trace_id"),
        "title": f"Wizard review · {session.get('title')}",
        "risk_level": assessment.get("risk_level") or "unknown",
        "confidence": assessment.get("confidence"),
        "reviewer": request.reviewer,
        "notes": request.notes or "Created from guided assessment wizard.",
        "payload": {"wizard_session_id": session_id, "analysis": analysis},
    })
    if review.get("project_id"):
        project_store.add_review(review["project_id"], review)
    updated = wizard_store.attach_review(session_id, review)
    audit_logger.log("wizard_review_created", resource_type="review", resource_id=review.get("review_id"), details={"wizard_session_id": session_id, "status": review.get("status")})
    return updated


@router.post("/wizard/sessions/{session_id}/report")
def create_wizard_report(session_id: str, request: WizardReportRequest) -> Dict[str, Any]:
    session = wizard_store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Wizard session not found")
    analysis = session.get("analysis") or {}
    payload = {
        "title": request.title,
        "project_id": session.get("project_id"),
        "trace_id": analysis.get("trace_id"),
        "wizard_session_id": session_id,
        "system_description": wizard_store.build_system_description(session),
        "assessment": analysis.get("assessment") or {},
        "human_review": (session.get("review") or analysis.get("human_review") or {}),
        "sources": analysis.get("sources") or [],
        "tool_calls": analysis.get("tool_calls") or [],
        "grounding": analysis.get("grounding") or {},
        "prompt_versions": prompt_registry.get_active_versions(),
    }
    payload["quality_gate"] = report_quality_gate.evaluate(payload, trace_exists=bool(payload.get("trace_id") and trace_logger.get_trace(str(payload.get("trace_id")))))
    report = report_generator.create_report(payload, fmt=request.format)
    if session.get("project_id"):
        project_store.add_report(session["project_id"], report)
    updated = wizard_store.attach_report(session_id, report)
    audit_logger.log("wizard_report_created", resource_type="report", resource_id=report.get("report_id"), details={"wizard_session_id": session_id, "format": request.format})
    return updated


@router.post("/wizard/sessions/{session_id}/finalize")
def finalize_wizard_session(session_id: str) -> Dict[str, Any]:
    try:
        session = wizard_store.finalize(session_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Wizard session not found") from exc
    audit_logger.log("wizard_session_finalized", resource_type="wizard_session", resource_id=session_id, details={"status": session.get("status")})
    return session


@router.get("/deployment/readiness")
def deployment_readiness() -> Dict[str, Any]:
    qdrant_status: Dict[str, Any]
    try:
        qdrant_status = {"indexed_chunks": rag_pipeline.store.count_chunks(), "collection": rag_pipeline.store.collection_name}
    except Exception as exc:
        qdrant_status = {"status": "error", "error": str(exc), "indexed_chunks": 0}
    security_report = startup_security_report()
    db_status = database.status()
    checks = [
        {"name": "API health", "status": "ok", "detail": "FastAPI application is running."},
        {"name": "Qdrant vector store", "status": "ok" if not qdrant_status.get("error") else "warning", "detail": qdrant_status.get("error") or f"{qdrant_status.get('indexed_chunks', 0)} chunks indexed."},
        {"name": "App database", "status": "ok" if db_status.get("status") == "ok" else "warning", "detail": f"{db_status.get('url_type')} · {db_status.get('record_count', 0)} records"},
        {"name": "Secrets redaction", "status": "ok", "detail": "Safe config endpoint redacts sensitive values."},
        {"name": "Authentication", "status": "ok" if auth_enabled() else "warning", "detail": "AUTH_ENABLED=false for local demo." if not auth_enabled() else "API key auth enabled."},
        {"name": "Evaluation gate", "status": "ok", "detail": "Use make prod-eval-gate before deployment."},
    ]
    ready = all(item["status"] == "ok" for item in checks[:4])
    return {
        "ready": ready,
        "environment": "local/prod-ready",
        "checks": checks,
        "safe_config": safe_config_snapshot(),
        "security": security_report,
        "recommended_commands": [
            "cp .env.production.example .env.production",
            "make prod-up",
            "make prod-check",
            "make prod-eval-gate",
        ],
    }
