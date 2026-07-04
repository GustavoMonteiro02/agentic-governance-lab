import re
from typing import Any, Dict, Optional, Tuple

from src.providers.gemini_provider import GeminiProvider
from src.rag.chunking import split_text
from src.rag.loaders import SourceDownloadError, download_source, extract_text, load_sources
from src.rag.vector_store import QdrantVectorStore
from src.citations.enricher import extract_legal_reference


PAGE_PATTERN = re.compile(r"\[Page\s+(\d+)\]")


METADATA_FIELDS = [
    "category",
    "document_type",
    "source_type",
    "jurisdiction",
    "jurisdiction_code",
    "region",
    "publisher",
    "year",
    "language",
    "official",
    "legal_status",
    "topics",
]


def build_source_metadata(source: Dict[str, Any]) -> Dict[str, Any]:
    return {field: source.get(field) for field in METADATA_FIELDS if field in source}


def infer_page_range(chunk: str) -> Tuple[Optional[int], Optional[int]]:
    pages = [int(match) for match in PAGE_PATTERN.findall(chunk)]
    if not pages:
        return None, None
    return min(pages), max(pages)


def main() -> None:
    provider = GeminiProvider()
    store = QdrantVectorStore()
    sources = load_sources()

    print("Clearing old RAG index...")
    store.clear()

    total_chunks = 0

    for source in sources:
        print(f"\nSource: {source['title']}")
        print(
            "Metadata: "
            f"category={source.get('category')} | "
            f"jurisdiction={source.get('jurisdiction_code')} | "
            f"source_type={source.get('source_type')} | "
            f"year={source.get('year')}"
        )

        try:
            path = download_source(source)
            text = extract_text(source, path)
        except SourceDownloadError as exc:
            print(f"  !! skipped source because download/extraction failed: {exc}")
            continue
        except Exception as exc:
            print(f"  !! skipped source because extraction failed: {exc}")
            continue

        chunks = split_text(text)
        metadata = build_source_metadata(source)

        if not chunks:
            print("  !! skipped source because no text chunks were extracted")
            continue

        print(f"Extracted {len(chunks)} chunks")

        for chunk_index, chunk in enumerate(chunks):
            embedding = provider.embed_document(chunk, title=source["title"])
            page_start, page_end = infer_page_range(chunk)
            chunk_metadata = dict(metadata)
            chunk_metadata["page_start"] = page_start
            chunk_metadata["page_end"] = page_end
            chunk_metadata.update({key: value for key, value in extract_legal_reference(chunk).items() if value})

            store.add_chunk(
                source_id=source["id"],
                title=source["title"],
                url=source["url"],
                category=source.get("category"),
                jurisdiction=source.get("jurisdiction"),
                chunk_index=chunk_index,
                text=chunk,
                embedding=embedding,
                metadata=chunk_metadata,
            )
            total_chunks += 1

            if chunk_index % 25 == 0:
                print(f"  indexed chunk {chunk_index}/{len(chunks)}")

    print(f"\nDone. Indexed {total_chunks} chunks.")
    print(f"Qdrant collection now has {store.count_chunks()} chunks.")


if __name__ == "__main__":
    main()
