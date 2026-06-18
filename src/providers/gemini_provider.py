from typing import List, Optional, Tuple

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
                    system_instruction = f"{system_instruction}

{message.content}"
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
