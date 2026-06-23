import json
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from src.providers.gemini_provider import GeminiProvider
from src.schemas import ChatMessage


SearchResult = Dict[str, Any]
MetadataFilters = Dict[str, Any]


class HybridReranker:
    """Hybrid reranker for the RAG pipeline.

    The first-stage retriever, Qdrant, returns candidates by vector similarity.
    This class then combines three signals:

    1. vector_score: semantic similarity returned by Qdrant
    2. metadata_score: lightweight deterministic score from title/topics/etc.
    3. reranker_score: optional Gemini-based relevance score over query + chunk

    The final ordering is controlled by weights, for example:
    final = 0.55 * vector + 0.20 * metadata + 0.25 * reranker
    """

    TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")

    STOPWORDS = {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "how",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "to",
        "under",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
        "does",
        "do",
        "about",
        "say",
        "says",
        "me",
        "give",
        "explain",
    }

    def __init__(self, provider: Optional[GeminiProvider] = None) -> None:
        self.provider = provider or GeminiProvider()

    def rerank(
        self,
        query: str,
        candidates: List[SearchResult],
        top_k: int,
        metadata_filters: Optional[MetadataFilters] = None,
        use_llm_reranker: bool = True,
        reranker_max_candidates: int = 12,
        vector_weight: float = 0.55,
        metadata_weight: float = 0.20,
        reranker_weight: float = 0.25,
    ) -> Tuple[List[SearchResult], Dict[str, Any]]:
        if not candidates:
            return [], self._strategy(
                use_llm_reranker=use_llm_reranker,
                candidate_count=0,
                reranked_count=0,
                vector_weight=vector_weight,
                metadata_weight=metadata_weight,
                reranker_weight=reranker_weight,
                llm_reranker_status="skipped_no_candidates",
            )

        vector_scores = self._normalize_vector_scores(candidates)
        query_terms = self._tokenize(query)
        filters = metadata_filters or {}

        for candidate in candidates:
            candidate_id = candidate["id"]
            candidate["vector_score_raw"] = float(candidate.get("vector_score", candidate.get("score", 0.0)) or 0.0)
            candidate["vector_score"] = vector_scores.get(candidate_id, 0.0)
            metadata_score, matched_terms = self._metadata_score(candidate, query_terms, filters)
            candidate["metadata_score"] = metadata_score
            candidate["metadata_matched_terms"] = matched_terms
            candidate["reranker_score"] = 0.0

        llm_status = "disabled"
        if use_llm_reranker:
            try:
                rerank_scores = self._llm_rerank_scores(
                    query=query,
                    candidates=candidates[: max(1, reranker_max_candidates)],
                )
                for candidate in candidates:
                    label = candidate.get("reranker_label")
                    candidate["reranker_score"] = float(rerank_scores.get(label, 0.0)) if label else 0.0
                llm_status = "ok"
            except Exception as exc:
                # Keep the RAG working even if the second LLM call fails.
                llm_status = f"failed: {exc}"

        normalized_weights = self._normalize_weights(
            vector_weight=vector_weight,
            metadata_weight=metadata_weight,
            reranker_weight=reranker_weight if use_llm_reranker else 0.0,
        )

        for candidate in candidates:
            hybrid_score = (
                normalized_weights["vector_weight"] * candidate["vector_score"]
                + normalized_weights["metadata_weight"] * candidate["metadata_score"]
                + normalized_weights["reranker_weight"] * candidate["reranker_score"]
            )
            candidate["hybrid_score"] = round(float(hybrid_score), 6)
            candidate["score"] = candidate["hybrid_score"]

        ranked = sorted(candidates, key=lambda item: item["hybrid_score"], reverse=True)
        selected = ranked[:top_k]

        return selected, self._strategy(
            use_llm_reranker=use_llm_reranker,
            candidate_count=len(candidates),
            reranked_count=min(len(candidates), max(1, reranker_max_candidates)) if use_llm_reranker else 0,
            vector_weight=normalized_weights["vector_weight"],
            metadata_weight=normalized_weights["metadata_weight"],
            reranker_weight=normalized_weights["reranker_weight"],
            llm_reranker_status=llm_status,
        )

    def _normalize_vector_scores(self, candidates: List[SearchResult]) -> Dict[str, float]:
        raw_scores = [float(candidate.get("vector_score", candidate.get("score", 0.0)) or 0.0) for candidate in candidates]
        min_score = min(raw_scores)
        max_score = max(raw_scores)

        normalized: Dict[str, float] = {}
        for candidate, score in zip(candidates, raw_scores):
            if max_score > min_score:
                value = (score - min_score) / (max_score - min_score)
            else:
                value = self._clamp01(score)
            normalized[candidate["id"]] = self._clamp01(value)

        return normalized

    def _metadata_score(
        self,
        candidate: SearchResult,
        query_terms: Set[str],
        filters: MetadataFilters,
    ) -> Tuple[float, List[str]]:
        metadata_text_parts = [
            candidate.get("source_id", ""),
            candidate.get("title", ""),
            candidate.get("category", ""),
            candidate.get("document_type", ""),
            candidate.get("source_type", ""),
            candidate.get("jurisdiction", ""),
            candidate.get("jurisdiction_code", ""),
            candidate.get("region", ""),
            candidate.get("publisher", ""),
            candidate.get("language", ""),
            candidate.get("legal_status", ""),
            " ".join(candidate.get("topics") or []),
            str(candidate.get("year") or ""),
        ]

        metadata_terms = self._tokenize(" ".join(str(part).replace("_", " ") for part in metadata_text_parts))
        matched_terms = sorted(query_terms.intersection(metadata_terms))

        if not query_terms:
            lexical_score = 0.0
        else:
            lexical_score = min(1.0, len(matched_terms) / max(1, min(len(query_terms), 8)))

        # Deterministic boosts for trustworthy governance/legal sources.
        trust_bonus = 0.0
        if candidate.get("official") is True:
            trust_bonus += 0.05
        if str(candidate.get("legal_status") or "").lower() in {"binding", "official", "standard", "recommendation"}:
            trust_bonus += 0.05

        # If the user explicitly filtered by metadata, preserve a small quality signal
        # for matching those filters. Qdrant already filters, this just makes score
        # explanations easier to understand in the UI.
        filter_bonus = 0.0
        for field, value in filters.items():
            if field in {"year_from", "year_to"}:
                continue
            actual_field = "topics" if field == "topic" else field
            actual = candidate.get(actual_field)
            if isinstance(actual, list) and value in actual:
                filter_bonus += 0.02
            elif actual == value:
                filter_bonus += 0.02

        return self._clamp01(lexical_score + trust_bonus + min(filter_bonus, 0.10)), matched_terms

    def _llm_rerank_scores(self, query: str, candidates: List[SearchResult]) -> Dict[str, float]:
        labeled_candidates = []
        for index, candidate in enumerate(candidates, start=1):
            label = f"R{index}"
            candidate["reranker_label"] = label
            labeled_candidates.append(
                {
                    "id": label,
                    "title": candidate.get("title", ""),
                    "metadata": {
                        "source_id": candidate.get("source_id"),
                        "category": candidate.get("category"),
                        "document_type": candidate.get("document_type"),
                        "source_type": candidate.get("source_type"),
                        "jurisdiction_code": candidate.get("jurisdiction_code"),
                        "publisher": candidate.get("publisher"),
                        "year": candidate.get("year"),
                        "topics": candidate.get("topics") or [],
                    },
                    "text_preview": (candidate.get("text") or "")[:900],
                }
            )

        system_prompt = """
You are a precise retrieval reranker for an AI law and governance RAG system.
Score each candidate chunk from 0.0 to 1.0 for how directly it can answer the user's question.
Use 1.0 only when the chunk directly answers the question.
Use 0.0 when it is unrelated or only superficially similar.
Return JSON only. No markdown. No prose.
""".strip()

        user_prompt = json.dumps(
            {
                "question": query,
                "instructions": "Return exactly this shape: {\"scores\": [{\"id\": \"R1\", \"score\": 0.0, \"reason\": \"short reason\"}]}",
                "candidates": labeled_candidates,
            },
            ensure_ascii=False,
        )

        response = self.provider.chat(
            [
                ChatMessage(role="system", content=system_prompt),
                ChatMessage(role="user", content=user_prompt),
            ]
        )

        payload = self._extract_json(response)
        scores: Dict[str, float] = {}
        for item in payload.get("scores", []):
            candidate_id = str(item.get("id", "")).strip()
            if not candidate_id:
                continue
            scores[candidate_id] = self._clamp01(float(item.get("score", 0.0)))

        return scores

    def _extract_json(self, text: str) -> Dict[str, Any]:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?", "", cleaned.strip(), flags=re.IGNORECASE).strip()
            cleaned = re.sub(r"```$", "", cleaned.strip()).strip()

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start == -1 or end == -1 or end <= start:
                raise
            return json.loads(cleaned[start : end + 1])

    def _tokenize(self, text: str) -> Set[str]:
        terms = {term.lower() for term in self.TOKEN_RE.findall(text.replace("_", " "))}
        return {term for term in terms if len(term) > 2 and term not in self.STOPWORDS}

    def _normalize_weights(
        self,
        vector_weight: float,
        metadata_weight: float,
        reranker_weight: float,
    ) -> Dict[str, float]:
        vector_weight = max(0.0, float(vector_weight))
        metadata_weight = max(0.0, float(metadata_weight))
        reranker_weight = max(0.0, float(reranker_weight))
        total = vector_weight + metadata_weight + reranker_weight

        if total <= 0.0:
            return {
                "vector_weight": 1.0,
                "metadata_weight": 0.0,
                "reranker_weight": 0.0,
            }

        return {
            "vector_weight": round(vector_weight / total, 4),
            "metadata_weight": round(metadata_weight / total, 4),
            "reranker_weight": round(reranker_weight / total, 4),
        }

    def _strategy(
        self,
        use_llm_reranker: bool,
        candidate_count: int,
        reranked_count: int,
        vector_weight: float,
        metadata_weight: float,
        reranker_weight: float,
        llm_reranker_status: str,
    ) -> Dict[str, Any]:
        return {
            "type": "hybrid_reranking",
            "first_stage": "qdrant_vector_search",
            "second_stage": "weighted_hybrid_reranking",
            "use_llm_reranker": use_llm_reranker,
            "candidate_count": candidate_count,
            "llm_reranked_count": reranked_count,
            "weights": {
                "vector": vector_weight,
                "metadata": metadata_weight,
                "reranker": reranker_weight,
            },
            "llm_reranker_status": llm_reranker_status,
        }

    def _clamp01(self, value: float) -> float:
        return max(0.0, min(1.0, float(value)))
