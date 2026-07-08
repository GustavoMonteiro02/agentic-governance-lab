from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException

from src.audit.audit_logger import AuditLogger
from src.automation.action_store import AutomationActionStore
from src.security.auth import UserContext, permission_dependency

router = APIRouter(prefix="/automation", tags=["automation"])
automation_store = AutomationActionStore()
audit_logger = AuditLogger()


@router.get("/connectors")
def automation_connectors(user: UserContext = Depends(permission_dependency("view_tools"))) -> Dict[str, Any]:
    return automation_store.connector_status()


@router.get("/templates")
def automation_templates(user: UserContext = Depends(permission_dependency("view_tools"))) -> List[Dict[str, Any]]:
    return automation_store.templates()


@router.get("/actions")
def automation_actions(status: str = "", limit: int = 100, user: UserContext = Depends(permission_dependency("read"))) -> List[Dict[str, Any]]:
    return automation_store.list_actions(status=status or None, limit=limit)


@router.post("/actions")
def create_automation_action(payload: Dict[str, Any], user: UserContext = Depends(permission_dependency("manage_automation"))) -> Dict[str, Any]:
    try:
        action = automation_store.create_action(payload, actor=user.username)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    audit_logger.log("automation_action_created", actor=user.username, role=user.role, resource_type="automation_action", resource_id=action.get("action_id"), details={"type": action.get("type"), "status": action.get("status"), "connector": action.get("connector")})
    return action


@router.post("/actions/{action_id}/approve")
def approve_automation_action(action_id: str, payload: Dict[str, Any], user: UserContext = Depends(permission_dependency("manage_automation"))) -> Dict[str, Any]:
    try:
        action = automation_store.approve_action(action_id, reviewer=payload.get("reviewer") or user.username, notes=payload.get("notes", ""))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Automation action not found") from exc
    audit_logger.log("automation_action_approved", actor=user.username, role=user.role, resource_type="automation_action", resource_id=action_id, details={"status": action.get("status")})
    return action


@router.post("/actions/{action_id}/reject")
def reject_automation_action(action_id: str, payload: Dict[str, Any], user: UserContext = Depends(permission_dependency("manage_automation"))) -> Dict[str, Any]:
    try:
        action = automation_store.reject_action(action_id, reviewer=payload.get("reviewer") or user.username, notes=payload.get("notes", ""))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Automation action not found") from exc
    audit_logger.log("automation_action_rejected", actor=user.username, role=user.role, resource_type="automation_action", resource_id=action_id, details={"status": action.get("status")})
    return action


@router.post("/actions/{action_id}/execute")
def execute_automation_action(action_id: str, user: UserContext = Depends(permission_dependency("manage_automation"))) -> Dict[str, Any]:
    try:
        action = automation_store.execute_action(action_id, actor=user.username)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Automation action not found") from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    audit_logger.log("automation_action_executed", actor=user.username, role=user.role, resource_type="automation_action", resource_id=action_id, details={"status": action.get("status"), "result": action.get("result")})
    return action
