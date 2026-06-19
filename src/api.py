from typing import Dict

from fastapi import FastAPI, HTTPException

from src.providers.gemini_provider import GeminiProvider
from src.rag.pipeline import RagPipeline
from src.schemas import ChatRequest, ChatResponse, RagChatRequest, RagChatResponse

app = FastAPI(title="Gemini Agent MVP", version="0.2.0")
provider = GeminiProvider()
rag_pipeline = RagPipeline()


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


@app.post("/rag/chat", response_model=RagChatResponse)
def rag_chat(request: RagChatRequest) -> RagChatResponse:
    try:
        result = rag_pipeline.answer(question=request.question, top_k=request.top_k)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return RagChatResponse(**result)
