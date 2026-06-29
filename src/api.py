import json
from pathlib import Path
from typing import Any, Dict, List

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from src.agent.orchestrator import GovernanceAgentOrchestrator
from src.chat_store import ChatStore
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
)

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
STATIC_DIR = WEB_DIR / "static"
REVIEWS_PATH = BASE_DIR / "data" / "reviews.jsonl"

app = FastAPI(title="AI Governance Agent Workbench", version="1.0.0")
provider = GeminiProvider()
rag_pipeline = RagPipeline()
guardrails = GuardrailEngine()
trace_logger = TraceLogger()
chat_store = ChatStore()
agent = GovernanceAgentOrchestrator(provider=provider, guardrails=guardrails, trace_logger=trace_logger)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    index_file = WEB_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="UI index.html not found.")
    return FileResponse(str(index_file))


@app.get("/health")
def health() -> Dict[str, str]:
    return {
        "status": "ok",
        "provider": provider.provider_name,
        "model": provider.model,
        "app": "AI Governance Agent Workbench",
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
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


@app.get("/rag/stats")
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


@app.get("/rag/metadata", response_model=RagMetadataResponse)
def rag_metadata() -> RagMetadataResponse:
    try:
        sources = load_sources() + load_uploaded_sources()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    options = build_metadata_options(sources)
    return RagMetadataResponse(sources=sources, options=options)


@app.post("/rag/chat", response_model=RagChatResponse)
def rag_chat(request: RagChatRequest) -> RagChatResponse:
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
        trace_logger.add_event(run_id, "retrieval", result.get("retrieval_strategy", {}))
        trace_logger.add_event(run_id, "guardrail_output", output_guardrails)
        result["guardrails"] = {"input": input_guardrails, "output": output_guardrails}
        result["run_steps"] = build_rag_run_steps(result, input_guardrails, output_guardrails)
        trace_logger.add_event(run_id, "run_steps", {"steps": result["run_steps"]})
        result["trace_id"] = run_id
        trace_logger.end_run(
            run_id,
            status="success",
            output={
                "source_count": len(result.get("sources", [])),
                "requires_human_review": input_guardrails.get("requires_human_review") or output_guardrails.get("requires_human_review"),
            },
        )
    except Exception as exc:
        trace_logger.end_run(run_id, status="error", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return RagChatResponse(**result)


@app.post("/agent/analyze", response_model=AgentRunResponse)
def agent_analyze(request: AgentAnalyzeRequest) -> AgentRunResponse:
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


@app.post("/documents/upload", response_model=DocumentUploadResponse)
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
        return DocumentUploadResponse(**result)
    except Exception as exc:
        trace_logger.end_run(run_id, status="error", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/traces")
def list_traces(limit: int = 50) -> List[Dict[str, Any]]:
    return trace_logger.list_traces(limit=limit)


@app.get("/traces/{run_id}")
def get_trace(run_id: str) -> Dict[str, Any]:
    trace = trace_logger.get_trace(run_id)
    if trace is None:
        raise HTTPException(status_code=404, detail="Trace not found")
    return trace


@app.get("/traces/{run_id}/view")
def get_trace_view(run_id: str) -> Dict[str, Any]:
    trace = trace_logger.get_trace_view(run_id)
    if trace is None:
        raise HTTPException(status_code=404, detail="Trace not found")
    return trace


@app.post("/conversations")
def create_conversation(request: ConversationCreateRequest) -> Dict[str, Any]:
    return chat_store.create_conversation(mode=request.mode, title=request.title)


@app.get("/conversations")
def list_conversations(limit: int = 50) -> List[Dict[str, Any]]:
    return chat_store.list_conversations(limit=limit)


@app.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str) -> Dict[str, Any]:
    conversation = chat_store.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@app.post("/conversations/{conversation_id}/messages")
def add_conversation_message(conversation_id: str, request: ConversationMessageRequest) -> Dict[str, Any]:
    try:
        return chat_store.add_message(conversation_id, request.model_dump())
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Conversation not found") from exc


@app.patch("/conversations/{conversation_id}")
def rename_conversation(conversation_id: str, request: ConversationRenameRequest) -> Dict[str, Any]:
    try:
        return chat_store.rename_conversation(conversation_id, request.title)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Conversation not found") from exc


@app.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str) -> Dict[str, Any]:
    deleted = chat_store.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True, "conversation_id": conversation_id}


@app.post("/conversations/{conversation_id}/clear")
def clear_conversation(conversation_id: str) -> Dict[str, Any]:
    try:
        return chat_store.clear_messages(conversation_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Conversation not found") from exc


@app.get("/evals/cases")
def eval_cases() -> List[Dict[str, Any]]:
    try:
        return load_cases()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/evals/run")
def eval_run(request: EvaluationRunRequest) -> Dict[str, Any]:
    run_id = trace_logger.start_run("evaluation", {"case_ids": request.case_ids})
    try:
        result = run_evaluation(case_ids=request.case_ids or None, save=request.save)
        trace_logger.end_run(
            run_id,
            status="success",
            output={"eval_run_id": result.get("run_id"), "summary": result.get("summary", {})},
        )
        return result
    except Exception as exc:
        trace_logger.end_run(run_id, status="error", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/evals/results")
def eval_results(limit: int = 30) -> List[Dict[str, Any]]:
    return list_evaluation_runs(limit=limit)


@app.get("/evals/results/{run_id}")
def eval_result(run_id: str) -> Dict[str, Any]:
    result = get_evaluation_run(run_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    return result


@app.get("/evals/results/{run_id}/export")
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


@app.post("/reviews/decision", response_model=ReviewDecisionResponse)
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
