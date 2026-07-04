from collections import defaultdict
from typing import Any, Dict, List, Optional

from src.rag.vector_store import QdrantVectorStore
from src.citations.enricher import enrich_source_citation


class EvidenceExplorer:
    """Read-only explorer for indexed RAG evidence.

    This makes Qdrant visible to the user: documents, chunks, metadata,
    source usage and lexical search can be inspected without going through a
    generated answer.
    """

    def __init__(self, store: Optional[QdrantVectorStore] = None) -> None:
        self.store = store or QdrantVectorStore()

    def list_documents(self, limit: int = 2000) -> List[Dict[str, Any]]:
        chunks = self.store._scroll_payloads(limit=limit)
        grouped: Dict[str, Dict[str, Any]] = {}
        for chunk in chunks:
            sid = chunk.get("source_id") or "unknown"
            current = grouped.setdefault(
                sid,
                {
                    "source_id": sid,
                    "title": chunk.get("title"),
                    "url": chunk.get("url"),
                    "category": chunk.get("category"),
                    "document_type": chunk.get("document_type"),
                    "source_type": chunk.get("source_type"),
                    "jurisdiction_code": chunk.get("jurisdiction_code"),
                    "publisher": chunk.get("publisher"),
                    "year": chunk.get("year"),
                    "topics": chunk.get("topics") or [],
                    "chunk_count": 0,
                    "page_start": None,
                    "page_end": None,
                    "sample_preview": "",
                },
            )
            current["chunk_count"] += 1
            if not current["sample_preview"]:
                current["sample_preview"] = (chunk.get("text") or "")[:300]
            ps, pe = chunk.get("page_start"), chunk.get("page_end")
            if ps is not None:
                current["page_start"] = ps if current["page_start"] is None else min(current["page_start"], ps)
            if pe is not None:
                current["page_end"] = pe if current["page_end"] is None else max(current["page_end"], pe)
        return sorted(grouped.values(), key=lambda item: (str(item.get("title") or ""), str(item.get("source_id") or "")))

    def list_chunks(self, source_id: Optional[str] = None, limit: int = 200) -> List[Dict[str, Any]]:
        filters = {"source_id": source_id} if source_id else None
        chunks = self.store._scroll_payloads(metadata_filters=filters, limit=limit)
        chunks.sort(key=lambda item: (str(item.get("source_id") or ""), int(item.get("chunk_index") or 0)))
        return [self._visible_chunk(chunk) for chunk in chunks]

    def lexical_search(self, query: str, source_id: Optional[str] = None, limit: int = 10) -> Dict[str, Any]:
        filters = {"source_id": source_id} if source_id else None
        results = self.store.keyword_search(query=query, top_k=limit, metadata_filters=filters)
        return {
            "query": query,
            "source_id": source_id,
            "count": len(results),
            "chunks": [self._visible_chunk(item) for item in results],
        }

    def chunk_detail(self, source_id: str, chunk_index: int, window: int = 1) -> Dict[str, Any]:
        """Return a selected chunk plus neighboring context for RAG debugging."""
        chunks = self.list_chunks(source_id=source_id, limit=5000)
        selected = None
        neighbors = []
        for item in chunks:
            idx = int(item.get("chunk_index") or 0)
            if idx == chunk_index:
                selected = item
            if abs(idx - chunk_index) <= max(0, int(window)):
                neighbors.append(item)
        if selected is None:
            return {"source_id": source_id, "chunk_index": chunk_index, "found": False, "neighbors": []}
        return {
            "source_id": source_id,
            "chunk_index": chunk_index,
            "found": True,
            "selected": selected,
            "neighbors": sorted(neighbors, key=lambda item: int(item.get("chunk_index") or 0)),
            "explainability_note": "Neighbor chunks help verify whether the selected evidence was retrieved with enough surrounding context.",
        }

    def _visible_chunk(self, item: Dict[str, Any]) -> Dict[str, Any]:
        enriched = enrich_source_citation(dict(item))
        text = enriched.get("text") or ""
        return {
            "id": enriched.get("id"),
            "source_id": enriched.get("source_id"),
            "title": enriched.get("title"),
            "url": enriched.get("url"),
            "chunk_index": enriched.get("chunk_index"),
            "page_start": enriched.get("page_start"),
            "page_end": enriched.get("page_end"),
            "chapter": enriched.get("chapter"),
            "section_heading": enriched.get("section_heading"),
            "article": enriched.get("article"),
            "citation": enriched.get("citation"),
            "category": enriched.get("category"),
            "jurisdiction_code": enriched.get("jurisdiction_code"),
            "topics": enriched.get("topics") or [],
            "keyword_score": enriched.get("keyword_score", 0.0),
            "vector_score": enriched.get("vector_score", 0.0),
            "preview": text[:700],
        }
