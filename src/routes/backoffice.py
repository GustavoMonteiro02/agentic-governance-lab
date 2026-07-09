from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException

from src.audit.audit_logger import AuditLogger
from src.observability.costs import CostTracker
from src.observability.tracing import TraceLogger
from src.reports.quality_gates import ReportQualityGate
from src.reports.report_generator import ReportGenerator
from src.security.auth import UserContext, permission_dependency, roles_overview
from src.security.user_directory import UserDirectory
from src.security.no_simulation import run_no_simulation_audit

router = APIRouter(tags=["backoffice"])
user_directory = UserDirectory()
audit_logger = AuditLogger()
trace_logger = TraceLogger()
report_generator = ReportGenerator()
report_quality_gate = ReportQualityGate()
cost_tracker = CostTracker(trace_logger)


@router.get("/backoffice/users")
def backoffice_users(user: UserContext = Depends(permission_dependency("manage_users"))) -> Dict[str, Any]:
    return user_directory.overview()


@router.post("/backoffice/users")
def backoffice_create_user(payload: Dict[str, Any], user: UserContext = Depends(permission_dependency("manage_users"))) -> Dict[str, Any]:
    try:
        created = user_directory.create_user(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    audit_logger.log("backoffice_user_created", actor=user.username, role=user.role, resource_type="user", resource_id=created.get("username"), details={"role": created.get("role")})
    return created


@router.patch("/backoffice/users/{username}")
def backoffice_update_user(username: str, payload: Dict[str, Any], user: UserContext = Depends(permission_dependency("manage_users"))) -> Dict[str, Any]:
    try:
        updated = user_directory.update_user(username, payload)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    audit_logger.log("backoffice_user_updated", actor=user.username, role=user.role, resource_type="user", resource_id=updated.get("username"), details={"role": updated.get("role"), "status": updated.get("status")})
    return updated


@router.delete("/backoffice/users/{username}")
def backoffice_delete_user(username: str, user: UserContext = Depends(permission_dependency("manage_users"))) -> Dict[str, Any]:
    deleted = user_directory.delete_user(username)
    if not deleted:
        raise HTTPException(status_code=404, detail="User not found")
    audit_logger.log("backoffice_user_deleted", actor=user.username, role=user.role, resource_type="user", resource_id=username)
    return {"deleted": True, "username": username}


@router.get("/backoffice/roles")
def backoffice_roles(user: UserContext = Depends(permission_dependency("manage_users"))) -> Dict[str, Any]:
    return {"roles": roles_overview(), "users": user_directory.overview()}


@router.get("/backoffice/determinism-audit")
def backoffice_determinism_audit(user: UserContext = Depends(permission_dependency("manage_settings"))) -> Dict[str, Any]:
    checks = [
        {"area": "RBAC permissions", "type": "deterministic_control", "status": "expected", "reason": "Authorization must be rule-based and auditable."},
        {"area": "Report quality gates", "type": "deterministic_control", "status": "expected", "reason": "Finalization gates should not rely on LLM judgement."},
        {"area": "Audit logging", "type": "deterministic_control", "status": "expected", "reason": "Sensitive actions are logged with fixed event schemas."},
        {"area": "RAG retrieval", "type": "dynamic_runtime_data", "status": "ok", "reason": "Sources come from Qdrant and current metadata filters."},
        {"area": "Automation execution", "type": "real_connector_only", "status": "ok", "reason": "External actions fail closed unless UiPath/Power Automate credentials are configured."},
    ]
    no_sim = run_no_simulation_audit()
    checks.append({"area": "No fake runtime execution", "type": "static_runtime_audit", "status": no_sim["status"], "reason": f"{no_sim['finding_count']} forbidden runtime pattern(s) found."})
    return {"summary": "Deterministic logic is kept only for governance controls; product outputs and connector executions use runtime data only.", "checks": checks, "no_simulation_audit": no_sim}


@router.get("/backoffice/no-simulation-audit")
def backoffice_no_simulation_audit(user: UserContext = Depends(permission_dependency("manage_settings"))) -> Dict[str, Any]:
    return run_no_simulation_audit()


@router.get("/costs/summary")
def costs_summary(limit: int = 200, run_type: str = "", user: UserContext = Depends(permission_dependency("view_costs"))) -> Dict[str, Any]:
    return cost_tracker.summarize(limit=limit, run_type=run_type)


@router.get("/reports/{report_id}/quality-gate")
def report_quality_gate_endpoint(report_id: str, user: UserContext = Depends(permission_dependency("generate_reports"))) -> Dict[str, Any]:
    try:
        index = report_generator.get_report_index(report_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Report not found") from exc
    trace_exists = bool(index.get("trace_id") and trace_logger.get_trace(str(index.get("trace_id"))))
    gate_payload = index.get("quality_payload") or index
    gate = index.get("quality_gate") or report_quality_gate.evaluate(gate_payload, trace_exists=trace_exists)
    return {"report_id": report_id, "quality_gate": gate}


@router.post("/reports/{report_id}/finalize")
def finalize_report(report_id: str, user: UserContext = Depends(permission_dependency("generate_reports"))) -> Dict[str, Any]:
    try:
        index = report_generator.get_report_index(report_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Report not found") from exc
    gate_payload = index.get("quality_payload") or index
    gate = index.get("quality_gate") or report_quality_gate.evaluate(gate_payload, trace_exists=bool(index.get("trace_id") and trace_logger.get_trace(str(index.get("trace_id")))))
    try:
        finalized = report_generator.finalize_report(report_id, gate)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"message": str(exc), "quality_gate": gate}) from exc
    audit_logger.log("report_finalized", actor=user.username, role=user.role, resource_type="report", resource_id=report_id, details={"quality_gate": gate.get("status")})
    return finalized
