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

    def _to_gemini_contents(self, messages: list[ChatMessage]) -> tuple[str | None, list[types.Content]]:
        system_instruction: str | None = None
        contents: list[types.Content] = []

        for message in messages:
            if message.role == "system":
                system_instruction = message.content if system_instruction is None else f"{system_instruction}\n\n{message.content}"
                continue

            gemini_role = "model" if message.role == "assistant" else "user"
            contents.append(
                types.Content(
                    role=gemini_role,
                    parts=[types.Part.from_text(text=message.content)],
                )
            )

        return system_instruction, contents

    def chat(self, messages: list[ChatMessage]) -> str:
        system_instruction, contents = self._to_gemini_contents(messages)

        config = types.GenerateContentConfig(
            temperature=settings.llm_temperature,
            max_output_tokens=settings.llm_max_output_tokens,
            system_instruction=system_instruction,
        )

        response = self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=config,
        )

        return response.text or ""
