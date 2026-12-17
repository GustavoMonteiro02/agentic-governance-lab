import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.db.database import database


class AssessmentWizardStore:
    KIND = "wizard_session"

    """Stores guided assessment sessions.

    The wizard is a product-level workflow that connects project memory,
    RAG/agent analysis, evidence review, human review, report generation and
    auditability. It intentionally stores a compact state object so the UI can
    resume the assessment journey instead of behaving like separate tabs.
    """

    STEPS = [
        {"key": "profile", "label": "AI system profile"},
        {"key": "scope", "label": "Scope & evidence"},
        {"key": "analysis", "label": "Agent assessment"},
        {"key": "evidence", "label": "Evidence verification"},
        {"key": "review", "label": "Human review"},
        {"key": "report", "label": "Report export"},
        {"key": "complete", "label": "Ready for audit"},
    ]

    def __init__(self, base_dir: str = "data/wizard_sessions") -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def create_session(self, payload: Dict[str, Any], project: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        now = time.time()
        session_id = str(uuid.uuid4())
        record = {
            "session_id": session_id,
            "title": payload.get("title") or payload.get("name") or "AI governance assessment",
            "status": "draft",
            "current_step": "profile",
            "completed_steps": [],
            "created_at": now,
            "updated_at": now,
            "project_id": (project or {}).get("project_id") or payload.get("project_id"),
            "profile": {
                "name": payload.get("name") or (project or {}).get("name") or "Untitled AI system",
                "purpose": payload.get("purpose") or (project or {}).get("purpose") or "",
                "description": payload.get("description") or (project or {}).get("description") or "",
                "owner": payload.get("owner") or (project or {}).get("owner") or "",
                "users": payload.get("users") or (project or {}).get("users") or "",
                "data_categories": payload.get("data_categories") or (project or {}).get("data_categories") or "",
                "deployment_context": payload.get("deployment_context") or (project or {}).get("deployment_context") or "",
                "risk_notes": payload.get("risk_notes") or (project or {}).get("risk_notes") or "",
            },
            "scope": {
                "question": payload.get("question") or "Assess this AI system under AI governance, AI Act, GDPR and risk-management obligations.",
                "jurisdiction_code": payload.get("jurisdiction_code") or "",
                "source_id": payload.get("source_id") or "",
                "category": payload.get("category") or "",
                "topic": payload.get("topic") or "",
                "law_selection_mode": payload.get("law_selection_mode") or ("manual" if any(payload.get(k) for k in ["source_id", "category", "jurisdiction_code", "topic"]) else "auto"),
                "law_guidance": payload.get("law_guidance") or {},
                "use_multi_agent_review": bool(payload.get("use_multi_agent_review")),
                "top_k": int(payload.get("top_k") or 5),
                "candidate_k": int(payload.get("candidate_k") or 30),
                "retrieval_mode": payload.get("retrieval_mode") or "hybrid",
            },
            "analysis": None,
            "review": None,
            "report": None,
            "audit": [],
        }
        self._write(record)
        return record

    def list_sessions(self, limit: int = 50) -> List[Dict[str, Any]]:
        records = self._db_list(limit=limit)
        return [self._summary(record) for record in records[:limit]]

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        return self._db_get(session_id)

    def update_session(self, session_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        record = self.require_session(session_id)
        for section in ["profile", "scope"]:
            if section in payload and isinstance(payload[section], dict):
                record.setdefault(section, {}).update({k: v for k, v in payload[section].items() if v is not None})
        for key in ["title", "status", "current_step"]:
            if key in payload and payload[key] is not None:
                record[key] = payload[key]
        record["updated_at"] = time.time()
        self._write(record)
        return record

    def attach_analysis(self, session_id: str, analysis: Dict[str, Any]) -> Dict[str, Any]:
        record = self.require_session(session_id)
        record["analysis"] = analysis
        self._mark_step(record, "analysis", next_step="evidence")
        record["status"] = "analysis_completed"
        self._event(record, "analysis_completed", {"trace_id": analysis.get("trace_id"), "source_count": len(analysis.get("sources") or [])})
        self._write(record)
        return record

    def attach_review(self, session_id: str, review: Dict[str, Any]) -> Dict[str, Any]:
        record = self.require_session(session_id)
        record["review"] = review
        self._mark_step(record, "review", next_step="report")
        record["status"] = "pending_review" if review.get("status") == "pending_review" else "review_created"
        self._event(record, "review_created", {"review_id": review.get("review_id"), "status": review.get("status")})
        self._write(record)
        return record

    def attach_report(self, session_id: str, report: Dict[str, Any]) -> Dict[str, Any]:
        record = self.require_session(session_id)
        record["report"] = report
        self._mark_step(record, "report", next_step="complete")
        record["status"] = "report_generated"
        self._event(record, "report_generated", {"report_id": report.get("report_id"), "format": report.get("format")})
        self._write(record)
        return record

    def finalize(self, session_id: str) -> Dict[str, Any]:
        record = self.require_session(session_id)
        record["status"] = "completed"
        record["current_step"] = "complete"
        record["completed_steps"] = [step["key"] for step in self.STEPS]
        self._event(record, "assessment_completed", {})
        self._write(record)
        return record

    def require_session(self, session_id: str) -> Dict[str, Any]:
        record = self.get_session(session_id)
        if record is None:
            raise FileNotFoundError(session_id)
        return record

    def build_system_description(self, record: Dict[str, Any]) -> str:
        profile = record.get("profile") or {}
        return f"""
AI system name: {profile.get('name', '')}
Purpose: {profile.get('purpose', '')}
Description: {profile.get('description', '')}
Owner/team: {profile.get('owner', '')}
Users/stakeholders: {profile.get('users', '')}
Data categories: {profile.get('data_categories', '')}
Deployment context: {profile.get('deployment_context', '')}
Known risk notes: {profile.get('risk_notes', '')}
Recommended legal scope: {self._law_scope_summary(record)}
""".strip()


    def _law_scope_summary(self, record: Dict[str, Any]) -> str:
        scope = record.get("scope") or {}
        guidance = scope.get("law_guidance") or {}
        sources = guidance.get("recommended_sources") or []
        names = [item.get("title") or item.get("source_id") for item in sources if isinstance(item, dict)]
        signals = guidance.get("risk_signals") or []
        mode = scope.get("law_selection_mode") or "manual"
        return f"mode={mode}; sources={', '.join(names) or 'manual/user-provided'}; signals={', '.join(signals) or 'none'}"

    def build_filters(self, record: Dict[str, Any]) -> Dict[str, Any]:
        scope = record.get("scope") or {}
        filters: Dict[str, Any] = {}
        # Auto law selection intentionally avoids strict filters by default so the
        # system does not exclude relevant frameworks when the user does not know
        # which laws apply. Manual fields still work for expert users.
        if (scope.get("law_selection_mode") or "auto") == "auto":
            return filters
        for key in ["source_id", "category", "jurisdiction_code", "topic"]:
            value = scope.get(key)
            if value:
                filters[key] = value
        return filters

    def _summary(self, record: Dict[str, Any]) -> Dict[str, Any]:
        profile = record.get("profile") or {}
        return {
            "session_id": record.get("session_id"),
            "title": record.get("title"),
            "status": record.get("status"),
            "current_step": record.get("current_step"),
            "project_id": record.get("project_id"),
            "system_name": profile.get("name"),
            "updated_at": record.get("updated_at"),
            "created_at": record.get("created_at"),
            "has_analysis": bool(record.get("analysis")),
            "has_review": bool(record.get("review")),
            "has_report": bool(record.get("report")),
        }

    def _mark_step(self, record: Dict[str, Any], step: str, next_step: str) -> None:
        completed = set(record.get("completed_steps") or [])
        completed.update(["profile", "scope", step])
        record["completed_steps"] = [item for item in [s["key"] for s in self.STEPS] if item in completed]
        record["current_step"] = next_step
        record["updated_at"] = time.time()

    def _event(self, record: Dict[str, Any], action: str, details: Dict[str, Any]) -> None:
        record.setdefault("audit", []).append({"at": time.time(), "action": action, "details": details})

    def _path(self, session_id: str) -> Path:
        return self.base_dir / f"{session_id.replace('/', '_')}.json"

    def _write(self, record: Dict[str, Any]) -> None:
        database.upsert_record(self.KIND, record, external_id=record["session_id"])

    def _db_get(self, session_id: str) -> Optional[Dict[str, Any]]:
        item = database.get_record(session_id)
        if item and item.get("kind") == self.KIND:
            return item.get("payload") or {}
        return None

    def _db_list(self, limit: int) -> List[Dict[str, Any]]:
        return [item.get("payload") or {} for item in database.list_records(kind=self.KIND, limit=limit)]
