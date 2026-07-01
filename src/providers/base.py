from abc import ABC, abstractmethod
from typing import Any, Dict, List

from src.schemas import ChatMessage


class LLMProvider(ABC):
    """Provider interface so the app can later swap Gemini/OpenAI/Azure/Groq/Ollama."""

    provider_name: str
    model: str

    @abstractmethod
    def chat(self, messages: List[ChatMessage]) -> str:
        raise NotImplementedError

    @abstractmethod
    def chat_json(self, messages: List[ChatMessage]) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def embed_query(self, text: str) -> List[float]:
        raise NotImplementedError
