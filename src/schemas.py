from typing import List, Literal

from pydantic import BaseModel, Field


Role = Literal["system", "user", "assistant"]


class ChatMessage(BaseModel):
    role: Role
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    messages: List[ChatMessage]


class ChatResponse(BaseModel):
    provider: str
    model: str
    answer: str


class RagChatRequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=10)


class RagSource(BaseModel):
    label: str
    title: str
    url: str
    chunk_index: int
    score: float
    preview: str


class RagChatResponse(BaseModel):
    answer: str
    sources: List[RagSource]
