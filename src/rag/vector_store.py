import uuid
from typing import Any, Dict, List, Optional

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from src.config import settings


SearchResult = Dict[str, Any]


class QdrantVectorStore:
    """Qdrant-backed vector store for the RAG MVP.

    The previous MVP used SQLite and calculated cosine similarity in Python.
    This version stores vectors in Qdrant, which is more realistic for RAG apps
    and gives us a clear migration path to production-style retrieval.
    """

    def __init__(self) -> None:
        self.collection_name = settings.qdrant_collection_name
        self.vector_size = settings.embedding_dimensionality
        self.client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key or None,
            timeout=settings.qdrant_timeout_seconds,
        )

    def ensure_collection(self, recreate: bool = False) -> None:
        """Create the collection if needed.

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
    ) -> None:
        self.ensure_collection()

        point = PointStruct(
            id=self._point_id(source_id=source_id, chunk_index=chunk_index),
            vector=embedding,
            payload={
                "source_id": source_id,
                "title": title,
                "url": url,
                "category": category,
                "jurisdiction": jurisdiction,
                "chunk_index": chunk_index,
                "text": text,
            },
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

    def search(self, query_embedding: List[float], top_k: int = 5) -> List[SearchResult]:
        self.ensure_collection()

        # qdrant-client's newer API uses query_points. Older versions used search.
        # Keeping a fallback makes the MVP more resilient across environments.
        if hasattr(self.client, "query_points"):
            result = self.client.query_points(
                collection_name=self.collection_name,
                query=query_embedding,
                limit=top_k,
                with_payload=True,
                with_vectors=False,
            )
            points = result.points
        else:
            points = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=top_k,
                with_payload=True,
                with_vectors=False,
            )

        scored: List[SearchResult] = []
        for point in points:
            payload = point.payload or {}
            scored.append(
                {
                    "id": str(point.id),
                    "source_id": payload.get("source_id", ""),
                    "title": payload.get("title", ""),
                    "url": payload.get("url", ""),
                    "category": payload.get("category"),
                    "jurisdiction": payload.get("jurisdiction"),
                    "chunk_index": int(payload.get("chunk_index", 0)),
                    "text": payload.get("text", ""),
                    "score": float(point.score or 0.0),
                }
            )

        return scored
