from typing import Any, Dict, Optional

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

from src.audit.audit_logger import AuditLogger
from src.security.auth import auth_enabled, get_user_context, roles_overview, signup_enabled
from src.security.user_directory import UserDirectory

router = APIRouter(tags=["auth"])
user_directory = UserDirectory()
audit_logger = AuditLogger()


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class SignupRequest(BaseModel):
    username: str = Field(..., min_length=2)
    password: str = Field(..., min_length=8)
    email: str = ""
    display_name: str = ""


def _session_response(user: Dict[str, Any]) -> Dict[str, Any]:
    session = user_directory.create_session(str(user.get("username")))
    return {
        "access_token": session["access_token"],
        "token_type": session["token_type"],
        "expires_at": session["expires_at"],
        "user": session["user"],
        "auth_enabled": auth_enabled(),
    }


@router.get("/auth/status")
def auth_status() -> Dict[str, Any]:
    return {
        "auth_enabled": auth_enabled(),
        "signup_enabled": signup_enabled(),
        "password_users": user_directory.password_user_count(),
        "first_signup_role": "admin" if user_directory.password_user_count() == 0 else "viewer",
        "roles": roles_overview(),
    }


@router.post("/auth/signup")
def signup(payload: SignupRequest) -> Dict[str, Any]:
    if not signup_enabled():
        raise HTTPException(status_code=403, detail="Signup is disabled")
    try:
        user = user_directory.signup(payload.model_dump())
        audit_logger.log("auth_signup", actor=str(user.get("username")), role=str(user.get("role")), resource_type="user", resource_id=str(user.get("username")), details={"role": user.get("role")})
        return _session_response(user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/auth/login")
def login(payload: LoginRequest) -> Dict[str, Any]:
    try:
        user = user_directory.authenticate(payload.username, payload.password)
        audit_logger.log("auth_login", actor=str(user.get("username")), role=str(user.get("role")), resource_type="user", resource_id=str(user.get("username")))
        return _session_response(user)
    except PermissionError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@router.post("/auth/logout")
def logout(authorization: Optional[str] = Header(default=None, alias="Authorization")) -> Dict[str, Any]:
    token = None
    if authorization:
        scheme, _, value = authorization.partition(" ")
        if scheme.lower() == "bearer":
            token = value.strip()
    revoked = user_directory.revoke_session(token or "") if token else False
    return {"logged_out": True, "session_revoked": revoked}


@router.get("/auth/me")
def me(
    request: Request,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
    x_user: Optional[str] = Header(default=None, alias="X-User"),
    x_role: Optional[str] = Header(default=None, alias="X-Role"),
) -> Dict[str, Any]:
    context = get_user_context(request, authorization=authorization, x_api_key=x_api_key, x_user=x_user, x_role=x_role)
    user = user_directory.get_user(context.username)
    return {
        "username": context.username,
        "role": context.role,
        "authenticated": context.authenticated,
        "auth_enabled": auth_enabled(),
        "user": user_directory.public_user(user or {"username": context.username, "role": context.role}),
        "permissions": roles_overview().get(context.role, []),
    }


@router.get("/auth/roles")
def roles() -> Dict[str, Any]:
    return {"roles": roles_overview(), "auth_enabled": auth_enabled(), "signup_enabled": signup_enabled()}
