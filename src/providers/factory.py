from src.providers.gemini_provider import GeminiProvider


def build_provider(provider_name: str = "gemini"):
    """Factory point for model-provider abstraction.

    Current implementation returns Gemini because this MVP is Gemini-first.
    The interface is ready for OpenAI, Azure OpenAI, Groq or Ollama providers.
    """
    normalized = (provider_name or "gemini").lower()
    if normalized != "gemini":
        raise ValueError(f"Provider '{provider_name}' is not implemented yet. Available: gemini")
    return GeminiProvider()
