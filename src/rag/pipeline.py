from typing import Any, Dict, List, Optional, Tuple

from src.config import settings
from src.citations.enricher import enrich_source_citation
from src.providers.gemini_provider import GeminiProvider
from src.rag.hybrid_reranker import HybridReranker
from src.rag.vector_store import MetadataFilters, QdrantVectorStore, SearchResult
from src.schemas import ChatMessage


RagAnswer = Dict[str, Any]


class RagPipeline:
    def __init__(self) -> None:
        self.provider = GeminiProvider()
        self.store = QdrantVectorStore()
        self.reranker = HybridReranker(provider=self.provider)

    def retrieve(
        self,
        question: str,
        top_k: int = 5,
        metadata_filters: Optional[MetadataFilters] = None,
        candidate_k: Optional[int] = None,
        retrieval_mode: str = "hybrid",
        use_reranker: Optional[bool] = None,
        vector_weight: Optional[float] = None,
        metadata_weight: Optional[float] = None,
        reranker_weight: Optional[float] = None,
    ) -> Dict[str, Any]:
        candidate_k = candidate_k or settings.rag_candidate_k
        candidate_k = max(top_k, candidate_k)
        use_reranker = settings.rag_enable_llm_reranker if use_reranker is None else use_reranker
        applied_filters = metadata_filters or {}
        retrieval_mode = (retrieval_mode or "hybrid").lower()

        query_embedding = self.provider.embed_query(question)

        if retrieval_mode == "vector":
            candidates = self.store.search(
                query_embedding=query_embedding,
                top_k=candidate_k,
                metadata_filters=metadata_filters,
            )
            first_stage = {
                "mode": "vector",
                "dense_candidate_count": len(candidates),
                "keyword_candidate_count": 0,
                "fusion": "none",
            }
        else:
            dense_candidates = self.store.search(
                query_embedding=query_embedding,
                top_k=candidate_k,
                metadata_filters=metadata_filters,
            )
            keyword_candidates = self.store.keyword_search(
                query=question,
                top_k=candidate_k,
                metadata_filters=metadata_filters,
                max_scan=settings.rag_keyword_max_scan,
            )
            candidates = self._fuse_dense_and_keyword(dense_candidates, keyword_candidates, limit=candidate_k)
            first_stage = {
                "mode": "hybrid",
                "dense_candidate_count": len(dense_candidates),
                "keyword_candidate_count": len(keyword_candidates),
                "fusion": "reciprocal_rank_fusion",
                "rrf_k": settings.rag_rrf_k,
            }

        if not candidates:
            return {
                "context": "",
                "sources": [],
                "applied_filters": applied_filters,
                "retrieval_strategy": {
                    "type": "hybrid_search_and_reranking",
                    "first_stage": first_stage,
                    "candidate_count": 0,
                    "llm_reranker_status": "skipped_no_candidates",
                },
            }

        results, rerank_strategy = self.reranker.rerank(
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
        rerank_strategy["first_stage"] = first_stage
        rerank_strategy["type"] = "hybrid_search_and_reranking"

        context, sources = self._build_context_and_sources(results)
        return {
            "context": context,
            "sources": sources,
            "applied_filters": applied_filters,
            "retrieval_strategy": rerank_strategy,
        }

    def answer(
        self,
        question: str,
        top_k: int = 5,
        metadata_filters: Optional[MetadataFilters] = None,
        candidate_k: Optional[int] = None,
        retrieval_mode: str = "hybrid",
        use_reranker: Optional[bool] = None,
        vector_weight: Optional[float] = None,
        metadata_weight: Optional[float] = None,
        reranker_weight: Optional[float] = None,
    ) -> RagAnswer:
        retrieval = self.retrieve(
            question=question,
            top_k=top_k,
            metadata_filters=metadata_filters,
            candidate_k=candidate_k,
            retrieval_mode=retrieval_mode,
            use_reranker=use_reranker,
            vector_weight=vector_weight,
            metadata_weight=metadata_weight,
            reranker_weight=reranker_weight,
        )

        if not retrieval["sources"]:
            return {
                "answer": (
                    "I could not find matching indexed documents. "
                    "If you used filters, try relaxing them or run the ingestion script first."
                ),
                "sources": [],
                "applied_filters": retrieval["applied_filters"],
                "retrieval_strategy": retrieval["retrieval_strategy"],
            }

        filter_note = self._format_filter_note(retrieval["applied_filters"])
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
{retrieval['retrieval_strategy']}

Context:
{retrieval['context']}
""".strip()

        answer = self.provider.chat(
            [
                ChatMessage(role="system", content=system_prompt),
                ChatMessage(role="user", content=user_prompt),
            ]
        )
        return {
            "answer": answer,
            "sources": retrieval["sources"],
            "applied_filters": retrieval["applied_filters"],
            "retrieval_strategy": retrieval["retrieval_strategy"],
        }

    def _fuse_dense_and_keyword(
        self,
        dense: List[SearchResult],
        keyword: List[SearchResult],
        limit: int,
    ) -> List[SearchResult]:
        rrf_k = settings.rag_rrf_k
        fused: Dict[str, SearchResult] = {}

        def add_items(items: List[SearchResult], channel: str) -> None:
            for rank, item in enumerate(items, start=1):
                point_id = item["id"]
                current = fused.get(point_id)
                if current is None:
                    current = dict(item)
                    current["rrf_score"] = 0.0
                    current["retrieval_sources"] = []
                    fused[point_id] = current
                current["rrf_score"] += 1.0 / (rrf_k + rank)
                if channel not in current["retrieval_sources"]:
                    current["retrieval_sources"].append(channel)
                if channel == "dense_vector":
                    current["vector_rank"] = rank
                    current["vector_score"] = item.get("vector_score", current.get("vector_score", 0.0))
                if channel == "keyword_lexical":
                    current["keyword_rank"] = rank
                    current["keyword_score"] = item.get("keyword_score", current.get("keyword_score", 0.0))

        add_items(dense, "dense_vector")
        add_items(keyword, "keyword_lexical")
        ranked = sorted(fused.values(), key=lambda item: item.get("rrf_score", 0.0), reverse=True)
        return ranked[:limit]

    def _build_context_and_sources(self, results: List[SearchResult]) -> Tuple[str, List[Dict[str, Any]]]:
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
                f"keyword_score={result.get('keyword_score', 0.0):.4f} | "
                f"metadata_score={result.get('metadata_score', 0.0):.4f} | "
                f"reranker_score={result.get('reranker_score', 0.0):.4f} | "
                f"retrieval_sources={', '.join(result.get('retrieval_sources') or [])}"
            )
            enriched_result = enrich_source_citation(dict(result))
            citation_line = enriched_result.get("citation") or f"{result['title']} | chunk {result['chunk_index']}"
            context_blocks.append(
                f"[{source_label}] {citation_line}\n"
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
                    "chapter": enriched_result.get("chapter"),
                    "language": result.get("language"),
                    "legal_status": result.get("legal_status"),
                    "topics": result.get("topics") or [],
                    "article": enriched_result.get("article"),
                    "section_heading": enriched_result.get("section_heading"),
                    "citation": enriched_result.get("citation"),
                    "chunk_index": result["chunk_index"],
                    "score": result.get("hybrid_score", result.get("score", 0.0)),
                    "hybrid_score": result.get("hybrid_score", 0.0),
                    "vector_score": result.get("vector_score", 0.0),
                    "vector_score_raw": result.get("vector_score_raw", 0.0),
                    "keyword_score": result.get("keyword_score", 0.0),
                    "metadata_score": result.get("metadata_score", 0.0),
                    "reranker_score": result.get("reranker_score", 0.0),
                    "metadata_matched_terms": result.get("metadata_matched_terms", []),
                    "retrieval_sources": result.get("retrieval_sources", []),
                    "preview": result["text"][:350],
                }
            )

        return "\n\n---\n\n".join(context_blocks), sources

    def _format_filter_note(self, filters: MetadataFilters) -> str:
        if not filters:
            return "No filters applied."
        return "\n".join(f"- {key}: {value}" for key, value in filters.items())
