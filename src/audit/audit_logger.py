import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4


BASE_DIR = Path(__file__).resolve().parent.parent.parent
AUDIT_DIR = BASE_DIR / "data" / "audit"
AUDIT_PATH = AUDIT_DIR / "audit_log.jsonl"


class AuditLogger:
    """Append-only local audit log for enterprise-style traceability.

    This is intentionally simple for a portfolio project: one JSONL event per line.
    It can later be replaced by PostgreSQL, Elasticsearch/OpenSearch, or a SIEM sink.
    """

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or AUDIT_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        action: str,
        actor: str = "local_user",
        role: str = "admin",
        resource_type: str = "system",
        resource_id: Optional[str] = None,
        status: str = "success",
        details: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        event = {
            "event_id": f"audit_{int(time.time())}_{uuid4().hex[:8]}",
            "timestamp": time.time(),
            "action": action,
            "actor": actor,
            "role": role,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "status": status,
            "details": details or {},
        }
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        return event

    def list_events(self, limit: int = 100, action: Optional[str] = None, resource_type: Optional[str] = None) -> List[Dict[str, Any]]:
        if not self.path.exists():
            return []
        events: List[Dict[str, Any]] = []
        for line in reversed(self.path.read_text(encoding="utf-8").splitlines()):
            try:
                event = json.loads(line)
            except Exception:
                continue
            if action and event.get("action") != action:
                continue
            if resource_type and event.get("resource_type") != resource_type:
                continue
            events.append(event)
            if len(events) >= limit:
                break
        return events

    def summary(self, limit: int = 1000) -> Dict[str, Any]:
        events = self.list_events(limit=limit)
        by_action: Dict[str, int] = {}
        by_status: Dict[str, int] = {}
        by_role: Dict[str, int] = {}
        for event in events:
            by_action[event.get("action", "unknown")] = by_action.get(event.get("action", "unknown"), 0) + 1
            by_status[event.get("status", "unknown")] = by_status.get(event.get("status", "unknown"), 0) + 1
            by_role[event.get("role", "unknown")] = by_role.get(event.get("role", "unknown"), 0) + 1
        return {"total": len(events), "by_action": by_action, "by_status": by_status, "by_role": by_role}
