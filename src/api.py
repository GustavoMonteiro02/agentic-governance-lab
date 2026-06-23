from pathlib import Path
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.providers.gemini_provider import GeminiProvider
from src.rag.loaders import load_sources
from src.rag.pipeline import RagPipeline
from src.schemas import (
    ChatRequest,
    ChatResponse,
    MetadataOption,
    RagChatRequest,
    RagChatResponse,
    RagMetadataResponse,
)

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
STATIC_DIR = WEB_DIR / "static"

app = FastAPI(title="Gemini Agent MVP", version="0.6.0")
provider = GeminiProvider()
rag_pipeline = RagPipeline()

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """Serve the simple testing UI."""
    index_file = WEB_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="UI index.html not found.")
    return FileResponse(str(index_file))


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "provider": provider.provider_name, "model": provider.model}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        answer = provider.chat(request.messages)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return ChatResponse(
        provider=provider.provider_name,
        model=provider.model,
        answer=answer,
    )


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
    }


@app.get("/rag/metadata", response_model=RagMetadataResponse)
def rag_metadata() -> RagMetadataResponse:
    """Return available metadata values from the source catalog.

    The UI uses this to populate filters before querying Qdrant.
    """
    try:
        sources = load_sources()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    options = build_metadata_options(sources)
    return RagMetadataResponse(sources=sources, options=options)


@app.post("/rag/chat", response_model=RagChatResponse)
def rag_chat(request: RagChatRequest) -> RagChatResponse:
    try:
        metadata_filters = request.filters.cleaned() if request.filters else {}
        result = rag_pipeline.answer(
            question=request.question,
            top_k=request.top_k,
            metadata_filters=metadata_filters,
            candidate_k=request.candidate_k,
            use_reranker=request.use_reranker,
            vector_weight=request.vector_weight,
            metadata_weight=request.metadata_weight,
            reranker_weight=request.reranker_weight,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return RagChatResponse(**result)


def build_metadata_options(sources: List[Dict[str, Any]]) -> Dict[str, List[MetadataOption]]:
    return {
        "source_id": [
            MetadataOption(value=source["id"], label=source["title"])
            for source in sources
        ],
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
    values = sorted({str(source[field]) for source in sources if source.get(field) is not None})
    return [MetadataOption(value=value, label=humanize(value)) for value in values]


def unique_topic_options(sources: List[Dict[str, Any]]) -> List[MetadataOption]:
    topics = set()
    for source in sources:
        for topic in source.get("topics", []):
            topics.add(str(topic))
    return [MetadataOption(value=value, label=humanize(value)) for value in sorted(topics)]


def humanize(value: str) -> str:
    return value.replace("_", " ").replace("/", " / ").title()
