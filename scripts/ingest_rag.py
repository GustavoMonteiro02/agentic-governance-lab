from src.providers.gemini_provider import GeminiProvider
from src.rag.chunking import split_text
from src.rag.loaders import download_source, extract_text, load_sources
from src.rag.vector_store import QdrantVectorStore


def main() -> None:
    provider = GeminiProvider()
    store = QdrantVectorStore()
    sources = load_sources()

    print("Clearing old RAG index...")
    store.clear()

    total_chunks = 0

    for source in sources:
        print(f"\nSource: {source['title']}")
        path = download_source(source)
        text = extract_text(source, path)
        chunks = split_text(text)

        print(f"Extracted {len(chunks)} chunks")

        for chunk_index, chunk in enumerate(chunks):
            embedding = provider.embed_document(chunk, title=source["title"])
            store.add_chunk(
                source_id=source["id"],
                title=source["title"],
                url=source["url"],
                category=source.get("category"),
                jurisdiction=source.get("jurisdiction"),
                chunk_index=chunk_index,
                text=chunk,
                embedding=embedding,
            )
            total_chunks += 1

            if chunk_index % 25 == 0:
                print(f"  indexed chunk {chunk_index}/{len(chunks)}")

    print(f"\nDone. Indexed {total_chunks} chunks.")
    print(f"Qdrant collection now has {store.count_chunks()} chunks.")


if __name__ == "__main__":
    main()
