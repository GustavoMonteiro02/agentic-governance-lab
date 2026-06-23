import uuid
from typing import Any, Dict, List, Optional, Sequence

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
    """Qdrant-backed vector store for the RAG MVP.

    It stores Gemini embeddings plus rich metadata in Qdrant payloads and
    supports deterministic metadata filters during vector retrieval.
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

    def __init__(self) -> None:
        self.collection_name = settings.qdrant_collection_name
        self.vector_size = settings.embedding_dimensionality
        self.client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key or None,
            timeout=settings.qdrant_timeout_seconds,
        )

    def ensure_collection(self, recreate: bool = False) -> None:
        """Create the collection and payload indexes if needed.

        If recreate=True, the existing collection is deleted and recreated.
        This is useful during local development when you want a clean index.
        """
        exists = self.client.collection_exists(collection_name=self.collection_name)

        if exists and recreate:
            self.client.delete_collection(collection_name=self.collection_name)
            exists = False

        if not exists:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.vector_size,
                    distance=Distance.COSINE,
                ),
            )

        self.ensure_payload_indexes()

    def ensure_payload_indexes(self) -> None:
        """Create indexes for payload fields used in filters.

        Qdrant can filter without indexes, but indexes make filtered retrieval
        more realistic and scalable for an enterprise-style RAG system.
        """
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
            # Usually means the index already exists or the server version uses
            # slightly different semantics. Filtering still works without this.
            pass

    def clear(self) -> None:
        """Delete and recreate the collection."""
        self.ensure_collection(recreate=True)

    def _point_id(self, source_id: str, chunk_index: int) -> str:
        """Create a stable UUID for each source/chunk pair.

        Qdrant point IDs must be unsigned integers or UUIDs. A stable UUID makes
        ingestion idempotent: the same source/chunk is overwritten instead of duplicated.
        """
        key = f"{source_id}:{chunk_index}"
        return str(uuid.uuid5(uuid.NAMESPACE_URL, key))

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

        self.client.upsert(
            collection_name=self.collection_name,
            points=[point],
            wait=True,
        )

    def count_chunks(self) -> int:
        self.ensure_collection()
        result = self.client.count(
            collection_name=self.collection_name,
            exact=True,
        )
        return int(result.count)

    def build_filter(self, metadata_filters: Optional[MetadataFilters] = None) -> Optional[Filter]:
        """Convert API/UI filter values into a Qdrant Filter."""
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
            must_conditions.append(
                FieldCondition(
                    key="year",
                    range=Range(**range_kwargs),
                )
            )

        if not must_conditions:
            return None

        return Filter(must=must_conditions)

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
            conditions.append(
                FieldCondition(
                    key=key,
                    match=MatchValue(value=values[0]),
                )
            )
        else:
            conditions.append(
                FieldCondition(
                    key=key,
                    match=MatchAny(any=values),
                )
            )

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        metadata_filters: Optional[MetadataFilters] = None,
    ) -> List[SearchResult]:
        self.ensure_collection()
        query_filter = self.build_filter(metadata_filters)

        # qdrant-client's newer API uses query_points. Older versions used search.
        # Keeping a fallback makes the MVP more resilient across environments.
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
        for point in points:
            payload = point.payload or {}
            vector_score = float(point.score or 0.0)
            scored.append(
                {
                    "id": str(point.id),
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
                    "language": payload.get("language"),
                    "official": payload.get("official"),
                    "legal_status": payload.get("legal_status"),
                    "topics": payload.get("topics", []),
                    "chunk_index": int(payload.get("chunk_index", 0)),
                    "text": payload.get("text", ""),
                    # Backwards-compatible generic score. The pipeline overwrites
                    # it with hybrid_score after reranking.
                    "score": vector_score,
                    "vector_score": vector_score,
                }
            )

        return scored
