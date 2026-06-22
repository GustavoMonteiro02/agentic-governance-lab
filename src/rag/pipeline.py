from typing import Any, Dict, List, Optional

from src.providers.gemini_provider import GeminiProvider
from src.rag.vector_store import MetadataFilters, QdrantVectorStore
from src.schemas import ChatMessage


RagAnswer = Dict[str, Any]


class RagPipeline:
    def __init__(self) -> None:
        self.provider = GeminiProvider()
        self.store = QdrantVectorStore()

    def answer(
        self,
        question: str,
        top_k: int = 5,
        metadata_filters: Optional[MetadataFilters] = None,
    ) -> RagAnswer:
        query_embedding = self.provider.embed_query(question)
        results = self.store.search(
            query_embedding=query_embedding,
            top_k=top_k,
            metadata_filters=metadata_filters,
        )

        applied_filters = metadata_filters or {}

        if not results:
            return {
                "answer": (
                    "I could not find matching indexed documents. "
                    "If you used filters, try relaxing them or run the ingestion script first."
                ),
                "sources": [],
                "applied_filters": applied_filters,
            }

        context_blocks: List[str] = []
        sources: List[Dict[str, Any]] = []

        for index, result in enumerate(results, start=1):
            source_label = f"S{index}"
            metadata_line = (
                f"source_id={result.get('source_id')} | "
                f"category={result.get('category')} | "
                f"document_type={result.get('document_type')} | "
                f"source_type={result.get('source_type')} | "
                f"jurisdiction={result.get('jurisdiction_code')} | "
                f"publisher={result.get('publisher')} | "
                f"year={result.get('year')} | "
                f"pages={result.get('page_start')}-{result.get('page_end')} | "
                f"legal_status={result.get('legal_status')} | "
                f"topics={', '.join(result.get('topics') or [])}"
            )
            context_blocks.append(
                f"[{source_label}] {result['title']} | chunk {result['chunk_index']} | "
                f"score {result['score']:.4f}\nMetadata: {metadata_line}\n\n{result['text']}"
            )
            sources.append(
                {
                    "label": source_label,
                    "title": result["title"],
                    "url": result["url"],
                    "source_id": result["source_id"],
                    "category": result.get("category"),
                    "document_type": result.get("document_type"),
                    "source_type": result.get("source_type"),
                    "jurisdiction": result.get("jurisdiction"),
                    "jurisdiction_code": result.get("jurisdiction_code"),
                    "region": result.get("region"),
                    "publisher": result.get("publisher"),
                    "year": result.get("year"),
                    "page_start": result.get("page_start"),
                    "page_end": result.get("page_end"),
                    "language": result.get("language"),
                    "legal_status": result.get("legal_status"),
                    "topics": result.get("topics") or [],
                    "chunk_index": result["chunk_index"],
                    "score": result["score"],
                    "preview": result["text"][:350],
                }
            )

        context = "\n\n---\n\n".join(context_blocks)
        filter_note = self._format_filter_note(applied_filters)

        system_prompt = """
You are a careful AI governance and AI regulation assistant.
Use ONLY the provided context to answer.
If the answer is not in the context, say that the indexed documents do not contain enough information.
Do not pretend to provide legal advice.
When making a claim, cite the source labels like [S1] or [S2].
Respect the metadata filters that were applied.
Answer clearly and practically.
""".strip()

        user_prompt = f"""
Question:
{question}

Applied metadata filters:
{filter_note}

Context:
{context}
""".strip()

        answer = self.provider.chat(
            [
                ChatMessage(role="system", content=system_prompt),
                ChatMessage(role="user", content=user_prompt),
            ]
        )

        return {"answer": answer, "sources": sources, "applied_filters": applied_filters}

    def _format_filter_note(self, filters: MetadataFilters) -> str:
        if not filters:
            return "No filters applied."

        return "\n".join(f"- {key}: {value}" for key, value in filters.items())
