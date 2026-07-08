import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.db.database import database
from src.integrations.power_automate import PowerAutomateConnector
from src.integrations.uipath import UiPathOrchestratorConnector


class AutomationActionStore:
    """Automation/RPA action store with real-only connector execution.

    Actions may be drafted and approved locally, but execution never falls back
    to fake/simulated behavior. If a connector is not configured, execution is
    blocked with a clear error and the action remains auditable.
    """

    KIND = "automation_action"

    def __init__(self, path: str = "data/automation_actions.json") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("[]", encoding="utf-8")
        self.uipath = UiPathOrchestratorConnector()
        self.power_automate = PowerAutomateConnector()

    def connector_status(self) -> Dict[str, Any]:
        return {
            "uipath_orchestrator": self.uipath.status(),
            "power_automate_webhook": self.power_automate.status(),
            "execution_policy": "real_connectors_only_no_simulation",
        }

    def templates(self) -> List[Dict[str, Any]]:
        statuses = self.connector_status()
        return [
            {
                "type": "trigger_uipath_process",
                "label": "Trigger UiPath Orchestrator process",
                "description": "Start a real UiPath Orchestrator job after approval. Requires UiPath env vars and payload.release_key.",
                "risk_level": "high",
                "requires_approval": True,
                "connector": "uipath_orchestrator",
                "connector_configured": statuses["uipath_orchestrator"]["configured"],
                "recommended_after": ["approved_review", "final_report"],
                "required_payload_fields": ["release_key", "input_arguments"],
            },
            {
                "type": "trigger_power_automate_webhook",
                "label": "Trigger Power Automate webhook",
                "description": "Call a real Power Automate HTTP trigger with report/review metadata. Requires POWER_AUTOMATE_WEBHOOK_URL.",
                "risk_level": "medium",
                "requires_approval": True,
                "connector": "power_automate_webhook",
                "connector_configured": statuses["power_automate_webhook"]["configured"],
                "recommended_after": ["approved_review", "final_report"],
                "required_payload_fields": ["payload"],
            },
        ]

    def list_actions(self, status: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        records = self._read_records(limit=limit)
        if status:
            records = [record for record in records if record.get("status") == status]
        return sorted(records, key=lambda item: item.get("updated_at", 0), reverse=True)[:limit]

    def create_action(self, payload: Dict[str, Any], actor: str = "local_user") -> Dict[str, Any]:
        template = self._template(payload.get("type") or "trigger_power_automate_webhook")
        now = time.time()
        record = {
            "action_id": str(uuid.uuid4()),
            "type": payload.get("type") or template["type"],
            "label": payload.get("label") or template["label"],
            "description": payload.get("description") or template["description"],
            "connector": payload.get("connector") or template.get("connector"),
            "risk_level": payload.get("risk_level") or template.get("risk_level"),
            "requires_approval": bool(payload.get("requires_approval", template.get("requires_approval", True))),
            "status": "pending_approval" if bool(payload.get("requires_approval", template.get("requires_approval", True))) else "ready",
            "created_by": actor,
            "approved_by": None,
            "executed_by": None,
            "created_at": now,
            "updated_at": now,
            "payload": payload.get("payload") or {},
            "result": None,
            "audit_event_id": payload.get("audit_event_id"),
            "source": payload.get("source") or "ui",
            "execution_policy": "real_connector_required",
        }
        self._write_record(record)
        return record

    def get_action(self, action_id: str) -> Optional[Dict[str, Any]]:
        from_db = self._db_get(action_id)
        if from_db:
            return from_db
        for record in self._read_file():
            if record.get("action_id") == action_id:
                return record
        return None

    def approve_action(self, action_id: str, reviewer: str, notes: str = "") -> Dict[str, Any]:
        return self._transition(action_id, "ready", {"approved_by": reviewer, "approval_notes": notes})

    def reject_action(self, action_id: str, reviewer: str, notes: str = "") -> Dict[str, Any]:
        return self._transition(action_id, "rejected", {"approved_by": reviewer, "rejection_notes": notes})

    def execute_action(self, action_id: str, actor: str = "local_user") -> Dict[str, Any]:
        record = self.get_action(action_id)
        if record is None:
            raise FileNotFoundError(action_id)
        if record.get("requires_approval") and record.get("status") != "ready":
            raise ValueError("Action requires approval before execution.")
        if record.get("status") in {"executed", "rejected"}:
            raise ValueError(f"Action status does not allow execution: {record.get('status')}")

        connector = record.get("connector")
        payload = record.get("payload") or {}
        if connector == "uipath_orchestrator" or record.get("type") == "trigger_uipath_process":
            result = self.uipath.execute(payload)
        elif connector == "power_automate_webhook" or record.get("type") == "trigger_power_automate_webhook":
            result = self.power_automate.execute({"action_id": action_id, "actor": actor, **payload})
        else:
            raise ValueError(f"No real connector configured for action type '{record.get('type')}'.")
        return self._transition(action_id, "executed", {"executed_by": actor, "result": result})

    def _transition(self, action_id: str, status: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        record = self.get_action(action_id)
        if record is None:
            raise FileNotFoundError(action_id)
        record.update(updates)
        record["status"] = status
        record["updated_at"] = time.time()
        self._write_record(record)
        return record

    def _template(self, action_type: str) -> Dict[str, Any]:
        for template in self.templates():
            if template["type"] == action_type:
                return template
        raise ValueError(f"Unsupported real automation action type: {action_type}")

    def _read_records(self, limit: int = 100) -> List[Dict[str, Any]]:
        records = self._db_list(limit=limit)
        if records:
            return records
        return self._read_file()

    def _read_file(self) -> List[Dict[str, Any]]:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _write_file_snapshot(self, record: Dict[str, Any]) -> None:
        records = [r for r in self._read_file() if r.get("action_id") != record.get("action_id")]
        records.append(record)
        self.path.write_text(json.dumps(records, indent=2, ensure_ascii=False, default=str), encoding="utf-8")

    def _write_record(self, record: Dict[str, Any]) -> None:
        try:
            database.upsert_record(self.KIND, record, external_id=record["action_id"])
        except Exception:
            pass
        self._write_file_snapshot(record)

    def _db_get(self, action_id: str) -> Optional[Dict[str, Any]]:
        try:
            item = database.get_record(action_id)
            if item and item.get("kind") == self.KIND:
                return item.get("payload") or {}
        except Exception:
            return None
        return None

    def _db_list(self, limit: int = 100) -> List[Dict[str, Any]]:
        try:
            return [item.get("payload") or {} for item in database.list_records(kind=self.KIND, limit=limit)]
        except Exception:
            return []
