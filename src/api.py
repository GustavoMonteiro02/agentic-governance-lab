from pathlib import Path
from typing import Dict

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.providers.gemini_provider import GeminiProvider
from src.rag.pipeline import RagPipeline
from src.schemas import ChatRequest, ChatResponse, RagChatRequest, RagChatResponse

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
STATIC_DIR = WEB_DIR / "static"

app = FastAPI(title="Gemini Agent MVP", version="0.4.0")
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


@app.post("/rag/chat", response_model=RagChatResponse)
def rag_chat(request: RagChatRequest) -> RagChatResponse:
    try:
        result = rag_pipeline.answer(question=request.question, top_k=request.top_k)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return RagChatResponse(**result)
