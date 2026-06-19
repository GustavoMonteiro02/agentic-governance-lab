from src.rag.pipeline import RagPipeline


def main() -> None:
    rag = RagPipeline()
    print("RAG CLI")
    print("Type 'exit' to quit.\n")

    while True:
        question = input("Question: ").strip()

        if question.lower() in {"exit", "quit", "q"}:
            print("Bye!")
            break

        if not question:
            continue

        result = rag.answer(question, top_k=5)
        print("\nAnswer:\n")
        print(result["answer"])
        print("\nSources:")
        for source in result["sources"]:
            print(
                f"- [{source['label']}] {source['title']} "
                f"chunk={source['chunk_index']} score={source['score']:.4f}"
            )
        print()


if __name__ == "__main__":
    main()
