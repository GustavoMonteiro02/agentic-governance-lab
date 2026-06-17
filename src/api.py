from fastapi import FastAPI, HTTPException

from src.providers.gemini_provider import GeminiProvider
from src.schemas import ChatRequest, ChatResponse

app = FastAPI(title="Gemini Agent MVP", version="0.1.0")
provider = GeminiProvider()


@app.get("/health")
def health() -> dict[str, str]:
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
