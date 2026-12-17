import os
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, Optional

from fastapi import Header, HTTPException, Request


@dataclass
class UserContext:
    username: str
    role: str
    authenticated: bool = True


ROLE_PERMISSIONS: Dict[str, set] = {
    "admin": {
        "read", "chat", "analyze", "upload", "manage_documents", "manage_prompts",
        "run_evals", "manage_reviews", "generate_reports", "view_audit", "manage_users",
        "manage_ingestion", "run_multi_agent", "manage_automation", "view_tools",
        "manage_lifecycle", "run_redteam", "manage_projects", "manage_settings",
        "view_costs",
    },
    "analyst": {
        "read", "chat", "analyze", "upload", "generate_reports", "manage_ingestion",
        "run_multi_agent", "manage_automation", "view_tools", "manage_lifecycle",
        "run_redteam", "manage_projects", "view_costs",
    },
    "reviewer": {
        "read", "chat", "analyze", "manage_reviews", "generate_reports",
        "run_multi_agent", "view_tools", "manage_automation", "view_costs",
    },
    "viewer": {"read", "chat", "view_tools"},
}


def auth_enabled() -> bool:
    return os.getenv("AUTH_ENABLED", "false").lower() in {"1", "true", "yes", "on"}


def signup_enabled() -> bool:
    return os.getenv("AUTH_ALLOW_SIGNUP", "true").lower() in {"1", "true", "yes", "on"}


def default_role() -> str:
    return os.getenv("AUTH_DEFAULT_ROLE", "admin")


def _bearer_token(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None
    return token.strip()


def get_user_context(
    request: Request,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
    x_user: Optional[str] = Header(default=None, alias="X-User"),
    x_role: Optional[str] = Header(default=None, alias="X-Role"),
) -> UserContext:
    from src.security.user_directory import UserDirectory

    directory = UserDirectory()

    if not auth_enabled():
        username = x_user or "local_user"
        role = x_role or directory.role_for(username) or default_role()
        return UserContext(username=username, role=str(role).lower(), authenticated=False)

    token = _bearer_token(authorization)
    if token:
        session_user = directory.user_for_session(token)
        if not session_user:
            raise HTTPException(status_code=401, detail="Invalid or expired login session")
        role = str(session_user.get("role") or default_role()).lower()
        if role not in ROLE_PERMISSIONS:
            raise HTTPException(status_code=403, detail=f"Unknown role: {role}")
        return UserContext(username=str(session_user.get("username")), role=role, authenticated=True)

    expected = os.getenv("APP_API_KEY", "")
    if expected and x_api_key == expected:
        # Service-token fallback for scripts and API clients. The browser login flow
        # uses bearer sessions and does not rely on user-supplied X-Role.
        username = x_user or "api_user"
        role = directory.role_for(username) or default_role()
        role = str(role).lower()
        if role not in ROLE_PERMISSIONS:
            raise HTTPException(status_code=403, detail=f"Unknown role: {role}")
        return UserContext(username=username, role=role, authenticated=True)

    if not expected:
        raise HTTPException(status_code=500, detail="AUTH_ENABLED=true but APP_API_KEY is not configured")
    raise HTTPException(status_code=401, detail="Login required")


def require_permission(user: UserContext, permission: str) -> None:
    if permission not in ROLE_PERMISSIONS.get(user.role, set()):
        raise HTTPException(status_code=403, detail=f"Role '{user.role}' does not have permission '{permission}'")


def permission_dependency(permission: str) -> Callable:
    def _dependency(
        request: Request,
        authorization: Optional[str] = Header(default=None, alias="Authorization"),
        x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
        x_user: Optional[str] = Header(default=None, alias="X-User"),
        x_role: Optional[str] = Header(default=None, alias="X-Role"),
    ) -> UserContext:
        user = get_user_context(request, authorization=authorization, x_api_key=x_api_key, x_user=x_user, x_role=x_role)
        require_permission(user, permission)
        return user
    return _dependency


def roles_overview() -> Dict[str, Iterable[str]]:
    return {role: sorted(perms) for role, perms in ROLE_PERMISSIONS.items()}
