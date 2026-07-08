import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.db.database import database


class ProjectStore:
    """Persistent AI system profiles backed by SQL with file fallback."""

    KIND = "project"

    def __init__(self, base_dir: str = "data/projects") -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def create_project(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        now = time.time()
        project_id = str(uuid.uuid4())
        record = {
            "project_id": project_id,
            "name": payload.get("name") or "Untitled AI system",
            "purpose": payload.get("purpose") or "",
            "description": payload.get("description") or "",
            "owner": payload.get("owner") or "",
            "users": payload.get("users") or "",
            "data_categories": payload.get("data_categories") or "",
            "deployment_context": payload.get("deployment_context") or "",
            "risk_notes": payload.get("risk_notes") or "",
            "status": payload.get("status") or "draft",
            "created_at": now,
            "updated_at": now,
            "assessments": [],
            "reviews": [],
            "reports": [],
        }
        self._write(record)
        return record

    def list_projects(self, limit: int = 100) -> List[Dict[str, Any]]:
        records = self._db_list(limit=limit) or self._file_list(limit=limit)
        return [self._summary(record) for record in records[:limit]]

    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        from_db = self._db_get(project_id)
        if from_db:
            return from_db
        path = self._path(project_id)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def update_project(self, project_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        record = self.get_project(project_id)
        if record is None:
            raise FileNotFoundError(project_id)
        for key in ["name", "purpose", "description", "owner", "users", "data_categories", "deployment_context", "risk_notes", "status"]:
            if key in payload and payload[key] is not None:
                record[key] = payload[key]
        record["updated_at"] = time.time()
        self._write(record)
        return record

    def delete_project(self, project_id: str) -> bool:
        deleted = False
        try:
            deleted = database.delete_record(project_id)
        except Exception:
            pass
        path = self._path(project_id)
        if path.exists():
            path.unlink()
            deleted = True
        return deleted

    def add_assessment(self, project_id: str, assessment: Dict[str, Any]) -> Dict[str, Any]:
        record = self.get_project(project_id)
        if record is None:
            raise FileNotFoundError(project_id)
        item = {"assessment_id": str(uuid.uuid4()), "created_at": time.time(), **assessment}
        record.setdefault("assessments", []).append(item)
        record["updated_at"] = time.time()
        self._write(record)
        return item

    def add_review(self, project_id: str, review: Dict[str, Any]) -> None:
        record = self.get_project(project_id)
        if record is None:
            return
        record.setdefault("reviews", []).append(review)
        record["updated_at"] = time.time()
        self._write(record)

    def add_report(self, project_id: str, report: Dict[str, Any]) -> None:
        record = self.get_project(project_id)
        if record is None:
            return
        record.setdefault("reports", []).append(report)
        record["updated_at"] = time.time()
        self._write(record)

    def build_system_description(self, record: Dict[str, Any]) -> str:
        return f"""
AI system name: {record.get('name', '')}
Purpose: {record.get('purpose', '')}
Description: {record.get('description', '')}
Owner/team: {record.get('owner', '')}
Users/stakeholders: {record.get('users', '')}
Data categories: {record.get('data_categories', '')}
Deployment context: {record.get('deployment_context', '')}
Known risk notes: {record.get('risk_notes', '')}
""".strip()

    def _summary(self, record: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "project_id": record.get("project_id"),
            "name": record.get("name"),
            "status": record.get("status"),
            "updated_at": record.get("updated_at"),
            "created_at": record.get("created_at"),
            "assessment_count": len(record.get("assessments", []) or []),
            "review_count": len(record.get("reviews", []) or []),
            "report_count": len(record.get("reports", []) or []),
            "preview": (record.get("description") or record.get("purpose") or "")[:220],
            "persistence": "sql_or_file_fallback",
        }

    def _path(self, project_id: str) -> Path:
        return self.base_dir / f"{project_id.replace('/', '_')}.json"

    def _write(self, record: Dict[str, Any]) -> None:
        try:
            database.upsert_record(self.KIND, record, external_id=record["project_id"])
        except Exception:
            pass
        self._path(record["project_id"]).write_text(json.dumps(record, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    def _db_get(self, project_id: str) -> Optional[Dict[str, Any]]:
        try:
            item = database.get_record(project_id)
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
