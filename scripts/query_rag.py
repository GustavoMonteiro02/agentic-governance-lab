from src.rag.pipeline import RagPipeline


def main() -> None:
    rag = RagPipeline()
    print("RAG CLI with dense+keyword hybrid search and hybrid reranking")
    print("Type 'exit' to quit.\n")

    while True:
        question = input("Question: ").strip()

        if question.lower() in {"exit", "quit", "q"}:
            print("Bye!")
            break

        if not question:
            continue

        result = rag.answer(question, top_k=5, candidate_k=30, retrieval_mode="hybrid", use_reranker=True)
        print("\nAnswer:\n")
        print(result["answer"])
        print("\nRetrieval strategy:")
        print(result["retrieval_strategy"])
        print("\nSources:")
        for source in result["sources"]:
            print(
                f"- [{source['label']}] {source['title']} "
                f"chunk={source['chunk_index']} "
                f"hybrid={source['hybrid_score']:.4f} "
                f"vector={source['vector_score']:.4f} "
                f"keyword={source.get('keyword_score', 0.0):.4f} "
                f"metadata={source['metadata_score']:.4f} "
                f"reranker={source['reranker_score']:.4f}"
            )
        print()


if __name__ == "__main__":
    main()
