import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.db.database import database


class ReviewStore:
    """Human-in-the-loop review workflow store backed by SQL with file fallback."""

    KIND = "review"

    def __init__(self, base_dir: str = "data/reviews") -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def create_review(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        now = time.time()
        review_id = str(uuid.uuid4())
        record = {
            "review_id": review_id,
            "project_id": payload.get("project_id"),
            "trace_id": payload.get("trace_id"),
            "title": payload.get("title") or "AI governance review",
            "risk_level": payload.get("risk_level") or "unknown",
            "confidence": payload.get("confidence"),
            "status": payload.get("status") or "pending_review",
            "reviewer": payload.get("reviewer") or "AI governance / legal / compliance reviewer",
            "notes": payload.get("notes") or "",
            "payload": payload.get("payload") or {},
            "history": [{"at": now, "action": "created", "by": "system", "notes": payload.get("notes") or ""}],
            "created_at": now,
            "updated_at": now,
        }
        self._write(record)
        return record

    def list_reviews(self, status: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        records = self._db_list(limit=limit) or self._file_list(limit=limit)
        if status:
            records = [record for record in records if record.get("status") == status]
        return [self._summary(record) for record in records[:limit]]

    def get_review(self, review_id: str) -> Optional[Dict[str, Any]]:
        from_db = self._db_get(review_id)
        if from_db:
            return from_db
        path = self._path(review_id)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def transition(self, review_id: str, action: str, reviewer: str, notes: str = "") -> Dict[str, Any]:
        record = self.get_review(review_id)
        if record is None:
            raise FileNotFoundError(review_id)
        status_by_action = {
            "approve": "approved",
            "reject": "rejected",
            "request_changes": "needs_changes",
            "finalize": "finalized",
            "reopen": "pending_review",
        }
        if action not in status_by_action:
            raise ValueError("Unsupported review action")
        now = time.time()
        record["status"] = status_by_action[action]
        record["reviewer"] = reviewer or record.get("reviewer")
        record["notes"] = notes or record.get("notes", "")
        record["updated_at"] = now
        record.setdefault("history", []).append({"at": now, "action": action, "by": reviewer or "human_reviewer", "notes": notes})
        self._write(record)
        return record

    def _summary(self, record: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "review_id": record.get("review_id"),
            "project_id": record.get("project_id"),
            "trace_id": record.get("trace_id"),
            "title": record.get("title"),
            "risk_level": record.get("risk_level"),
            "confidence": record.get("confidence"),
            "status": record.get("status"),
            "reviewer": record.get("reviewer"),
            "updated_at": record.get("updated_at"),
            "created_at": record.get("created_at"),
            "notes_preview": (record.get("notes") or "")[:180],
            "persistence": "sql_or_file_fallback",
        }

    def _path(self, review_id: str) -> Path:
        return self.base_dir / f"{review_id.replace('/', '_')}.json"

    def _write(self, record: Dict[str, Any]) -> None:
        try:
            database.upsert_record(self.KIND, record, external_id=record["review_id"])
        except Exception:
            pass
        self._path(record["review_id"]).write_text(json.dumps(record, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    def _db_get(self, review_id: str) -> Optional[Dict[str, Any]]:
        try:
            item = database.get_record(review_id)
            if item and item.get("kind") == self.KIND:
                return item.get("payload") or {}
        except Exception:
            return None
        return None

    def _db_list(self, limit: int) -> List[Dict[str, Any]]:
        try:
            return [item.get("payload") or {} for item in database.list_records(kind=self.KIND, limit=limit)]
        except Exception:
            return []

    def _file_list(self, limit: int) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        for path in sorted(self.base_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                items.append(json.loads(path.read_text(encoding="utf-8")))
            except Exception:
                continue
            if len(items) >= limit:
                break
        return items
