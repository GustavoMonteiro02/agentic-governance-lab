from src.rag.vector_store import QdrantVectorStore


def main() -> None:
    store = QdrantVectorStore()
    store.ensure_collection()
    print("Qdrant connection OK")
    print(f"Collection: {store.collection_name}")
    print(f"Vector size: {store.vector_size}")
    print(f"Indexed chunks: {store.count_chunks()}")


if __name__ == "__main__":
    main()
