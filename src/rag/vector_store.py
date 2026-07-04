import math
import re
import uuid
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchAny,
    MatchValue,
    PointStruct,
    Range,
    VectorParams,
)

from src.config import settings


SearchResult = Dict[str, Any]
MetadataFilters = Dict[str, Any]


class QdrantVectorStore:
    """Qdrant-backed vector store for RAG.

    It supports:
    - dense vector search with Gemini embeddings
    - payload metadata filtering
    - app-level lexical keyword search over Qdrant payloads
    - hybrid retrieval by fusing dense and lexical candidates upstream
    """

    KEYWORD_INDEX_FIELDS = [
        "source_id",
        "category",
        "document_type",
        "source_type",
        "jurisdiction_code",
        "region",
        "publisher",
        "language",
        "legal_status",
        "topics",
    ]

    INTEGER_INDEX_FIELDS = ["year", "page_start", "page_end"]
    TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")
    STOPWORDS = {
        "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
        "what", "when", "where", "which", "under", "about", "does", "into", "have",
        "has", "had", "can", "could", "should", "would", "shall", "will", "may", "not",
    }

    def __init__(self) -> None:
        self.collection_name = settings.qdrant_collection_name
        self.vector_size = settings.embedding_dimensionality
        # Local development uses localhost, but the API container must use the
        # Docker Compose service name. This guard prevents the common
        # "connection refused localhost:6333" issue when running in Docker.
        self.qdrant_url = settings.qdrant_url
        if Path("/.dockerenv").exists() and "localhost" in self.qdrant_url:
            self.qdrant_url = "http://qdrant:6333"
        self.client = QdrantClient(
            url=self.qdrant_url,
            api_key=settings.qdrant_api_key or None,
            timeout=settings.qdrant_timeout_seconds,
        )

    def ensure_collection(self, recreate: bool = False) -> None:
        exists = self.client.collection_exists(collection_name=self.collection_name)

        if exists and recreate:
            self.client.delete_collection(collection_name=self.collection_name)
            exists = False

        if not exists:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE),
            )

        self.ensure_payload_indexes()

    def ensure_payload_indexes(self) -> None:
        for field_name in self.KEYWORD_INDEX_FIELDS:
            self._create_payload_index_if_possible(field_name, "keyword")
        for field_name in self.INTEGER_INDEX_FIELDS:
            self._create_payload_index_if_possible(field_name, "integer")

    def _create_payload_index_if_possible(self, field_name: str, field_schema: str) -> None:
        try:
            self.client.create_payload_index(
                collection_name=self.collection_name,
                field_name=field_name,
                field_schema=field_schema,
            )
        except Exception:
            pass

    def clear(self) -> None:
        self.ensure_collection(recreate=True)

    def _point_id(self, source_id: str, chunk_index: int) -> str:
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{source_id}:{chunk_index}"))

    def add_chunk(
        self,
        source_id: str,
        title: str,
        url: str,
        category: Optional[str],
        jurisdiction: Optional[str],
        chunk_index: int,
        text: str,
        embedding: List[float],
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.ensure_collection()
        payload = {
            "source_id": source_id,
            "title": title,
            "url": url,
            "category": category,
            "jurisdiction": jurisdiction,
            "chunk_index": chunk_index,
            "text": text,
        }
        if metadata:
            payload.update(metadata)

        point = PointStruct(
            id=self._point_id(source_id=source_id, chunk_index=chunk_index),
            vector=embedding,
            payload=payload,
        )
        self.client.upsert(collection_name=self.collection_name, points=[point], wait=True)

    def count_chunks(self) -> int:
        self.ensure_collection()
        result = self.client.count(collection_name=self.collection_name, exact=True)
        return int(result.count)

    def build_filter(self, metadata_filters: Optional[MetadataFilters] = None) -> Optional[Filter]:
        if not metadata_filters:
            return None

        must_conditions: List[FieldCondition] = []
        self._add_match_filter(must_conditions, "source_id", metadata_filters.get("source_id"))
        self._add_match_filter(must_conditions, "category", metadata_filters.get("category"))
        self._add_match_filter(must_conditions, "document_type", metadata_filters.get("document_type"))
        self._add_match_filter(must_conditions, "source_type", metadata_filters.get("source_type"))
        self._add_match_filter(must_conditions, "jurisdiction_code", metadata_filters.get("jurisdiction_code"))
        self._add_match_filter(must_conditions, "region", metadata_filters.get("region"))
        self._add_match_filter(must_conditions, "publisher", metadata_filters.get("publisher"))
        self._add_match_filter(must_conditions, "language", metadata_filters.get("language"))
        self._add_match_filter(must_conditions, "legal_status", metadata_filters.get("legal_status"))
        self._add_match_filter(must_conditions, "topics", metadata_filters.get("topic"))

        year_from = metadata_filters.get("year_from")
        year_to = metadata_filters.get("year_to")
        if year_from is not None or year_to is not None:
            range_kwargs: Dict[str, Any] = {}
            if year_from is not None:
                range_kwargs["gte"] = int(year_from)
            if year_to is not None:
                range_kwargs["lte"] = int(year_to)
            must_conditions.append(FieldCondition(key="year", range=Range(**range_kwargs)))

        return Filter(must=must_conditions) if must_conditions else None

    def _add_match_filter(self, conditions: List[FieldCondition], key: str, value: Any) -> None:
        if value is None or value == "" or value == []:
            return
        if isinstance(value, str):
            values = [value]
        elif isinstance(value, Sequence):
            values = [item for item in value if item not in (None, "")]
        else:
            values = [value]
        if not values:
            return
        if len(values) == 1:
            conditions.append(FieldCondition(key=key, match=MatchValue(value=values[0])))
        else:
            conditions.append(FieldCondition(key=key, match=MatchAny(any=values)))

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        metadata_filters: Optional[MetadataFilters] = None,
    ) -> List[SearchResult]:
        self.ensure_collection()
        query_filter = self.build_filter(metadata_filters)

        if hasattr(self.client, "query_points"):
            result = self.client.query_points(
                collection_name=self.collection_name,
                query=query_embedding,
                query_filter=query_filter,
                limit=top_k,
                with_payload=True,
                with_vectors=False,
            )
            points = result.points
        else:
            points = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                query_filter=query_filter,
                limit=top_k,
                with_payload=True,
                with_vectors=False,
            )

        scored: List[SearchResult] = []
        for rank, point in enumerate(points, start=1):
            item = self._payload_to_search_result(point.payload or {}, str(point.id))
            vector_score = float(point.score or 0.0)
            item.update(
                {
                    "score": vector_score,
                    "vector_score": vector_score,
                    "vector_rank": rank,
                    "retrieval_sources": ["dense_vector"],
                }
            )
            scored.append(item)
        return scored

    def keyword_search(
        self,
        query: str,
        top_k: int = 20,
        metadata_filters: Optional[MetadataFilters] = None,
        max_scan: int = 2000,
    ) -> List[SearchResult]:
        """Lexical candidate retrieval over Qdrant payloads.

        This is intentionally simple and local: it scans filtered Qdrant payloads,
        computes a BM25-like term score over title/topics/text, and returns the
        best lexical candidates. It demonstrates real dense+lexical hybrid search
        without requiring a separate search engine.
        """
        self.ensure_collection()
        query_terms = self._tokenize(query)
        if not query_terms:
            return []

        payloads = self._scroll_payloads(metadata_filters=metadata_filters, limit=max_scan)
        if not payloads:
            return []

        docs: List[Tuple[SearchResult, Counter]] = []
        document_frequency: Counter = Counter()
        for item in payloads:
            tokens = self._tokenize(self._lexical_text(item))
            counts = Counter(tokens)
            docs.append((item, counts))
            for term in set(tokens):
                document_frequency[term] += 1

        total_docs = max(1, len(docs))
        scored: List[SearchResult] = []
        for item, counts in docs:
            doc_len = sum(counts.values()) or 1
            score = 0.0
            for term in query_terms:
                tf = counts.get(term, 0)
                if tf <= 0:
                    continue
                df = document_frequency.get(term, 0)
                idf = math.log(1 + (total_docs - df + 0.5) / (df + 0.5))
                # lightweight BM25 formula
                k1 = 1.2
                b = 0.75
                avgdl = 180.0
                score += idf * ((tf * (k1 + 1)) / (tf + k1 * (1 - b + b * doc_len / avgdl)))

            if score <= 0.0:
                continue
            result = dict(item)
            result.update(
                {
                    "keyword_score": float(score),
                    "score": float(score),
                    "retrieval_sources": ["keyword_lexical"],
                }
            )
            scored.append(result)

        scored.sort(key=lambda item: item["keyword_score"], reverse=True)
        max_score = scored[0]["keyword_score"] if scored else 1.0
        for rank, item in enumerate(scored[:top_k], start=1):
            item["keyword_rank"] = rank
            item["keyword_score"] = float(item["keyword_score"] / max_score) if max_score else 0.0
        return scored[:top_k]

    def _scroll_payloads(
        self,
        metadata_filters: Optional[MetadataFilters] = None,
        limit: int = 2000,
    ) -> List[SearchResult]:
        query_filter = self.build_filter(metadata_filters)
        offset = None
        results: List[SearchResult] = []
        while len(results) < limit:
            batch, offset = self.client.scroll(
                collection_name=self.collection_name,
                scroll_filter=query_filter,
                limit=min(256, limit - len(results)),
                with_payload=True,
                with_vectors=False,
                offset=offset,
            )
            for point in batch:
                results.append(self._payload_to_search_result(point.payload or {}, str(point.id)))
            if offset is None:
                break
        return results

    def _payload_to_search_result(self, payload: Dict[str, Any], point_id: str) -> SearchResult:
        return {
            "id": point_id,
            "source_id": payload.get("source_id", ""),
            "title": payload.get("title", ""),
            "url": payload.get("url", ""),
            "category": payload.get("category"),
            "document_type": payload.get("document_type"),
            "source_type": payload.get("source_type"),
            "jurisdiction": payload.get("jurisdiction"),
            "jurisdiction_code": payload.get("jurisdiction_code"),
            "region": payload.get("region"),
            "publisher": payload.get("publisher"),
            "year": payload.get("year"),
            "page_start": payload.get("page_start"),
            "page_end": payload.get("page_end"),
            "chapter": payload.get("chapter"),
            "article": payload.get("article"),
            "section_heading": payload.get("section_heading"),
            "language": payload.get("language"),
            "official": payload.get("official"),
            "legal_status": payload.get("legal_status"),
            "topics": payload.get("topics", []),
            "chunk_index": int(payload.get("chunk_index", 0)),
            "text": payload.get("text", ""),
            "score": 0.0,
            "vector_score": 0.0,
            "keyword_score": 0.0,
        }

    def _lexical_text(self, item: SearchResult) -> str:
        return " ".join(
            [
                str(item.get("title") or ""),
                str(item.get("source_id") or ""),
                str(item.get("category") or ""),
                str(item.get("document_type") or ""),
                str(item.get("jurisdiction_code") or ""),
                str(item.get("publisher") or ""),
                " ".join(item.get("topics") or []),
                str(item.get("text") or ""),
            ]
        )

    def _tokenize(self, text: str) -> List[str]:
        terms = [term.lower() for term in self.TOKEN_RE.findall(text.replace("_", " "))]
        return [term for term in terms if len(term) > 2 and term not in self.STOPWORDS]
