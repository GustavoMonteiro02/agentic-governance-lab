import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional


class ReviewStore:
    """Simple review workflow store for human-in-the-loop approvals."""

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
        items: List[Dict[str, Any]] = []
        for path in sorted(self.base_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            if status and record.get("status") != status:
                continue
            items.append(self._summary(record))
            if len(items) >= limit:
                break
        return items

    def get_review(self, review_id: str) -> Optional[Dict[str, Any]]:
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
        }

    def _path(self, review_id: str) -> Path:
        safe = review_id.replace("/", "_")
        return self.base_dir / f"{safe}.json"

    def _write(self, record: Dict[str, Any]) -> None:
        self._path(record["review_id"]).write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
