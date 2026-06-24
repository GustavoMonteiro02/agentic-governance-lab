import json
import re
from typing import Any, Dict, List, Optional, Tuple

from google import genai
from google.genai import types

from src.config import settings
from src.schemas import ChatMessage


class GeminiProvider:
    """Small Gemini provider wrapper.

    This keeps Gemini-specific code isolated so later we can add other providers
    such as OpenAI, Groq, Ollama, Azure OpenAI, etc. without changing the app.
    """

    provider_name = "gemini"

    def __init__(self) -> None:
        self.model = settings.gemini_model
        self.embedding_model = settings.gemini_embedding_model
        self.client = genai.Client(api_key=settings.gemini_api_key)

    def _to_gemini_contents(
        self,
        messages: List[ChatMessage],
    ) -> Tuple[Optional[str], List[types.Content]]:
        system_instruction: Optional[str] = None
        contents: List[types.Content] = []

        for message in messages:
            if message.role == "system":
                if system_instruction is None:
                    system_instruction = message.content
                else:
                    system_instruction = f"{system_instruction}\n\n{message.content}"
                continue

            gemini_role = "model" if message.role == "assistant" else "user"
            contents.append(
                types.Content(
                    role=gemini_role,
                    parts=[types.Part.from_text(text=message.content)],
                )
            )

        return system_instruction, contents

    def chat(self, messages: List[ChatMessage]) -> str:
        system_instruction, contents = self._to_gemini_contents(messages)

        config_kwargs = {
            "temperature": settings.llm_temperature,
            "max_output_tokens": settings.llm_max_output_tokens,
        }

        if system_instruction:
            config_kwargs["system_instruction"] = system_instruction

        config = types.GenerateContentConfig(**config_kwargs)

        response = self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=config,
        )

        return response.text or ""


    def chat_json(self, messages: List[ChatMessage]) -> Dict[str, Any]:
        """Call the model and parse a JSON object from the response."""
        text = self.chat(messages)
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.IGNORECASE).strip()
            cleaned = re.sub(r"```$", "", cleaned).strip()

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start == -1 or end == -1 or end <= start:
                raise
            return json.loads(cleaned[start : end + 1])

    def _extract_embedding_values(self, result: object) -> List[float]:
        """Extract embedding values defensively across SDK response shapes."""
        embeddings = getattr(result, "embeddings", None)
        if embeddings:
            first = embeddings[0]
            values = getattr(first, "values", None)
            if values is not None:
                return list(values)

            if isinstance(first, dict):
                values = first.get("values")
                if values is not None:
                    return list(values)

        embedding = getattr(result, "embedding", None)
        if embedding:
            values = getattr(embedding, "values", None)
            if values is not None:
                return list(values)

            if isinstance(embedding, dict):
                values = embedding.get("values")
                if values is not None:
                    return list(values)

        raise RuntimeError("Could not extract embedding values from Gemini response.")

    def embed_text(self, text: str, is_query: bool, title: Optional[str] = None) -> List[float]:
        """Create an embedding for retrieval.

        For this MVP we use gemini-embedding-001 because it is widely available in
        the Gemini API and simple to use from google-genai 1.47.0.
        """
        task_type = "RETRIEVAL_QUERY" if is_query else "RETRIEVAL_DOCUMENT"

        config_kwargs = {
            "task_type": task_type,
            "output_dimensionality": settings.embedding_dimensionality,
        }

        if title and not is_query:
            config_kwargs["title"] = title

        result = self.client.models.embed_content(
            model=self.embedding_model,
            contents=text,
            config=types.EmbedContentConfig(**config_kwargs),
        )

        return self._extract_embedding_values(result)

    def embed_query(self, query: str) -> List[float]:
        return self.embed_text(query, is_query=True)

    def embed_document(self, text: str, title: Optional[str] = None) -> List[float]:
        return self.embed_text(text, is_query=False, title=title)
