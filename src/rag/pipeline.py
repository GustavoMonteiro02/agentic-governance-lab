from typing import Any, Dict, List, Optional

from src.config import settings
from src.providers.gemini_provider import GeminiProvider
from src.rag.hybrid_reranker import HybridReranker
from src.rag.vector_store import MetadataFilters, QdrantVectorStore
from src.schemas import ChatMessage


RagAnswer = Dict[str, Any]


class RagPipeline:
    def __init__(self) -> None:
        self.provider = GeminiProvider()
        self.store = QdrantVectorStore()
        self.reranker = HybridReranker(provider=self.provider)

    def answer(
        self,
        question: str,
        top_k: int = 5,
        metadata_filters: Optional[MetadataFilters] = None,
        candidate_k: Optional[int] = None,
        use_reranker: Optional[bool] = None,
        vector_weight: Optional[float] = None,
        metadata_weight: Optional[float] = None,
        reranker_weight: Optional[float] = None,
    ) -> RagAnswer:
        candidate_k = candidate_k or settings.rag_candidate_k
        candidate_k = max(top_k, candidate_k)
        use_reranker = settings.rag_enable_llm_reranker if use_reranker is None else use_reranker

        query_embedding = self.provider.embed_query(question)
        candidates = self.store.search(
            query_embedding=query_embedding,
            top_k=candidate_k,
            metadata_filters=metadata_filters,
        )

        applied_filters = metadata_filters or {}

        if not candidates:
            return {
                "answer": (
                    "I could not find matching indexed documents. "
                    "If you used filters, try relaxing them or run the ingestion script first."
                ),
                "sources": [],
                "applied_filters": applied_filters,
                "retrieval_strategy": {
                    "type": "hybrid_reranking",
                    "candidate_count": 0,
                    "llm_reranker_status": "skipped_no_candidates",
                },
            }

        results, retrieval_strategy = self.reranker.rerank(
            query=question,
            candidates=candidates,
            top_k=top_k,
            metadata_filters=applied_filters,
            use_llm_reranker=use_reranker,
            reranker_max_candidates=settings.rag_reranker_max_candidates,
            vector_weight=vector_weight if vector_weight is not None else settings.rag_vector_weight,
            metadata_weight=metadata_weight if metadata_weight is not None else settings.rag_metadata_weight,
            reranker_weight=reranker_weight if reranker_weight is not None else settings.rag_reranker_weight,
        )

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
            score_line = (
                f"hybrid_score={result.get('hybrid_score', 0.0):.4f} | "
                f"vector_score={result.get('vector_score', 0.0):.4f} | "
                f"metadata_score={result.get('metadata_score', 0.0):.4f} | "
                f"reranker_score={result.get('reranker_score', 0.0):.4f}"
            )
            context_blocks.append(
                f"[{source_label}] {result['title']} | chunk {result['chunk_index']}\n"
                f"Scores: {score_line}\n"
                f"Metadata: {metadata_line}\n\n{result['text']}"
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
                    "score": result.get("hybrid_score", result.get("score", 0.0)),
                    "hybrid_score": result.get("hybrid_score", 0.0),
                    "vector_score": result.get("vector_score", 0.0),
                    "vector_score_raw": result.get("vector_score_raw", 0.0),
                    "metadata_score": result.get("metadata_score", 0.0),
                    "reranker_score": result.get("reranker_score", 0.0),
                    "metadata_matched_terms": result.get("metadata_matched_terms", []),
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

Retrieval strategy:
{retrieval_strategy}

Context:
{context}
""".strip()

        answer = self.provider.chat(
            [
                ChatMessage(role="system", content=system_prompt),
                ChatMessage(role="user", content=user_prompt),
            ]
        )

        return {
            "answer": answer,
            "sources": sources,
            "applied_filters": applied_filters,
            "retrieval_strategy": retrieval_strategy,
        }

    def _format_filter_note(self, filters: MetadataFilters) -> str:
        if not filters:
            return "No filters applied."

        return "\n".join(f"- {key}: {value}" for key, value in filters.items())
