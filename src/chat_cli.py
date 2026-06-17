from src.providers.gemini_provider import GeminiProvider
from src.schemas import ChatMessage


SYSTEM_PROMPT = """
You are the first MVP of an AI Agent project.
For now, you are only a helpful chat assistant.
Answer clearly, avoid hallucinating, and say when you are unsure.
Later you will gain tools, memory, RAG, MCP, and workflow orchestration.
""".strip()


def main() -> None:
    provider = GeminiProvider()
    messages: list[ChatMessage] = [ChatMessage(role="system", content=SYSTEM_PROMPT)]

    print("Gemini Agent MVP")
    print("Type 'exit' to quit.\n")

    while True:
        user_input = input("You: ").strip()

        if user_input.lower() in {"exit", "quit", "q"}:
            print("Bye!")
            break

        if not user_input:
            continue

        messages.append(ChatMessage(role="user", content=user_input))

        try:
            answer = provider.chat(messages)
        except Exception as exc:
            print(f"Assistant error: {exc}")
            continue

        print(f"Assistant: {answer}\n")
        messages.append(ChatMessage(role="assistant", content=answer))


if __name__ == "__main__":
    main()
