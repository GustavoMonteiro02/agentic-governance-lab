import json
import time
from typing import Any, Dict, List, Optional

from src.rag.loaders import load_sources
from src.documents.upload_ingestion import load_uploaded_sources
from src.db.database import database


class DocumentLifecycleStore:
    """Document lifecycle catalog for RAG governance.

    Qdrant stores chunks/vectors. This catalog stores lifecycle state: active,
    deprecated, archived, version, reindex recommendations and governance notes.
    """

    KIND = "document_lifecycle"

    def __init__(self, path: str = "data/document_lifecycle.json") -> None:
        self.path = path  # kept only for backwards-compatible constructor calls; SQL is source of truth.

    def list_documents(self) -> List[Dict[str, Any]]:
        catalog = self._read()
        docs = []
        for source in self._all_sources():
            source_id = source.get("id") or source.get("source_id") or source.get("filename")
            state = catalog.get(source_id) or {}
            docs.append({
                "source_id": source_id,
                "title": source.get("title", source_id),
                "publisher": source.get("publisher"),
                "jurisdiction_code": source.get("jurisdiction_code"),
                "category": source.get("category"),
                "source_type": source.get("source_type"),
                "year": source.get("year"),
                "status": state.get("status", "active"),
                "version": state.get("version", 1),
                "last_reindexed_at": state.get("last_reindexed_at"),
                "notes": state.get("notes", ""),
                "url": source.get("url"),
                "topics": source.get("topics", []),
            })
        return sorted(docs, key=lambda item: (item.get("status") != "active", str(item.get("title") or "")))

    def update_status(self, source_id: str, status: str, notes: str = "", actor: str = "local_user") -> Dict[str, Any]:
        if status not in {"active", "deprecated", "archived", "draft"}:
            raise ValueError("status must be active, deprecated, archived or draft")
        catalog = self._read()
        current = catalog.get(source_id, {"version": 1})
        current.update({"status": status, "notes": notes, "updated_by": actor, "updated_at": time.time()})
        catalog[source_id] = current
        self._write(catalog)
        return {"source_id": source_id, **current}

    def mark_reindexed(self, source_id: str, actor: str = "local_user") -> Dict[str, Any]:
        catalog = self._read()
        current = catalog.get(source_id, {"status": "active", "version": 1})
        current["version"] = int(current.get("version") or 1) + 1
        current["last_reindexed_at"] = time.time()
        current["updated_by"] = actor
        current["updated_at"] = time.time()
        catalog[source_id] = current
        self._write(catalog)
        return {"source_id": source_id, **current}

    def reindex_plan(self, source_id: Optional[str] = None) -> Dict[str, Any]:
        docs = self.list_documents()
        if source_id:
            docs = [doc for doc in docs if doc.get("source_id") == source_id]
        candidates = []
        for doc in docs:
            reasons = []
            if doc.get("status") == "deprecated":
                reasons.append("Document is deprecated; old reports using it should be reviewed.")
            if not doc.get("last_reindexed_at"):
                reasons.append("No recorded reindex timestamp.")
            if int(doc.get("year") or 0) < 2020 and doc.get("category") in {"law", "framework"}:
                reasons.append("Older governance source; verify whether a newer version exists.")
            if reasons:
                candidates.append({"source_id": doc.get("source_id"), "title": doc.get("title"), "reasons": reasons, "status": doc.get("status"), "version": doc.get("version")})
        return {"candidate_count": len(candidates), "candidates": candidates}

    def _all_sources(self) -> List[Dict[str, Any]]:
        sources: List[Dict[str, Any]] = []
        try:
            sources.extend(load_sources())
        except Exception:
            pass
        try:
            sources.extend(load_uploaded_sources())
        except Exception:
            pass
        return sources

    def _read(self) -> Dict[str, Any]:
        records = database.list_records(kind=self.KIND, limit=5000)
        return {item.get("external_id") or item.get("record_id"): item.get("payload") or {} for item in records}

    def _write(self, data: Dict[str, Any]) -> None:
        for source_id, payload in data.items():
            database.upsert_record(self.KIND, payload, external_id=source_id)
