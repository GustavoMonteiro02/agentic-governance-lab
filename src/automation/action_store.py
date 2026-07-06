import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional


class AutomationActionStore:
    """Local automation/RPA action store.

    The first implementation is intentionally safe: actions are created as
    records, require approval when they could have side effects, and execution
    is simulated unless an external connector is added later. This models the
    production pattern for agentic automation: recommend -> approve -> execute
    -> audit.
    """

    def __init__(self, path: str = "data/automation_actions.json") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("[]", encoding="utf-8")

    def templates(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "create_compliance_ticket",
                "label": "Create compliance review ticket",
                "description": "Create a Jira/ServiceNow-style ticket for governance review.",
                "risk_level": "medium",
                "requires_approval": True,
                "connector": "simulated_ticketing",
                "recommended_after": ["high_risk_assessment", "unsupported_claims", "pending_review"],
            },
            {
                "type": "send_reviewer_notification",
                "label": "Send reviewer notification",
                "description": "Notify a governance reviewer that an assessment requires action.",
                "risk_level": "low",
                "requires_approval": False,
                "connector": "simulated_email_or_teams",
                "recommended_after": ["review_created"],
            },
            {
                "type": "trigger_uipath_process",
                "label": "Trigger UiPath Orchestrator process",
                "description": "Start an RPA workflow such as creating a compliance task package.",
                "risk_level": "high",
                "requires_approval": True,
                "connector": "uipath_orchestrator_ready",
                "recommended_after": ["approved_review", "final_report"],
            },
            {
                "type": "trigger_power_automate_webhook",
                "label": "Trigger Power Automate webhook",
                "description": "Call a Power Automate flow with report/review metadata.",
                "risk_level": "medium",
                "requires_approval": True,
                "connector": "power_automate_ready",
                "recommended_after": ["approved_review", "final_report"],
            },
            {
                "type": "generate_audit_package",
                "label": "Generate audit package",
                "description": "Bundle report, evidence, trace, review status and audit events for export.",
                "risk_level": "low",
                "requires_approval": False,
                "connector": "local_package_generator",
                "recommended_after": ["finalized_wizard", "approved_report"],
            },
        ]

    def list_actions(self, status: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        records = self._read()
        if status:
            records = [record for record in records if record.get("status") == status]
        return sorted(records, key=lambda item: item.get("updated_at", 0), reverse=True)[:limit]

    def create_action(self, payload: Dict[str, Any], actor: str = "local_user") -> Dict[str, Any]:
        template = self._template(payload.get("type") or "create_compliance_ticket")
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
        }
        records = self._read()
        records.append(record)
        self._write(records)
        return record

    def get_action(self, action_id: str) -> Optional[Dict[str, Any]]:
        for record in self._read():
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
        result = {
            "mode": "simulated",
            "connector": record.get("connector"),
            "message": f"Simulated execution for {record.get('type')}",
            "external_reference": f"SIM-{action_id[:8].upper()}",
        }
        return self._transition(action_id, "executed", {"executed_by": actor, "result": result})

    def _transition(self, action_id: str, status: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        records = self._read()
        for index, record in enumerate(records):
            if record.get("action_id") == action_id:
                record.update(updates)
                record["status"] = status
                record["updated_at"] = time.time()
                records[index] = record
                self._write(records)
                return record
        raise FileNotFoundError(action_id)

    def _template(self, action_type: str) -> Dict[str, Any]:
        for template in self.templates():
            if template["type"] == action_type:
                return template
        return self.templates()[0]

    def _read(self) -> List[Dict[str, Any]]:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _write(self, records: List[Dict[str, Any]]) -> None:
        self.path.write_text(json.dumps(records, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
