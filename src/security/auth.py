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
        "manage_ingestion", "run_multi_agent", "manage_automation", "view_tools", "manage_lifecycle", "run_redteam", "manage_projects", "manage_settings", "view_costs",
    },
    "analyst": {"read", "chat", "analyze", "upload", "generate_reports", "manage_ingestion", "run_multi_agent", "manage_automation", "view_tools", "manage_lifecycle", "run_redteam", "manage_projects", "view_costs"},
    "reviewer": {"read", "chat", "analyze", "manage_reviews", "generate_reports", "run_multi_agent", "view_tools", "manage_automation", "view_costs"},
    "viewer": {"read", "chat", "view_tools"},
}


def auth_enabled() -> bool:
    return os.getenv("AUTH_ENABLED", "false").lower() in {"1", "true", "yes", "on"}


def default_role() -> str:
    return os.getenv("AUTH_DEFAULT_ROLE", "admin")


def get_user_context(
    request: Request,
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
    x_user: Optional[str] = Header(default=None, alias="X-User"),
    x_role: Optional[str] = Header(default=None, alias="X-Role"),
) -> UserContext:
    if not auth_enabled():
        username = x_user or "local_user"
        role = x_role
        if not role:
            try:
                from src.security.user_directory import UserDirectory
                role = UserDirectory().role_for(username)
            except Exception:
                role = None
        return UserContext(username=username, role=role or default_role(), authenticated=False)

    expected = os.getenv("APP_API_KEY", "")
    if not expected:
        raise HTTPException(status_code=500, detail="AUTH_ENABLED=true but APP_API_KEY is not configured")
    if x_api_key != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key")

    try:
        from src.security.user_directory import UserDirectory
        directory_role = UserDirectory().role_for(x_user or "api_user")
    except Exception:
        directory_role = None
    role = (directory_role or x_role or default_role()).lower()
    if role not in ROLE_PERMISSIONS:
        raise HTTPException(status_code=403, detail=f"Unknown role: {role}")
    return UserContext(username=x_user or "api_user", role=role, authenticated=True)


def require_permission(user: UserContext, permission: str) -> None:
    if permission not in ROLE_PERMISSIONS.get(user.role, set()):
        raise HTTPException(status_code=403, detail=f"Role '{user.role}' does not have permission '{permission}'")


def permission_dependency(permission: str) -> Callable:
    def _dependency(
        request: Request,
        x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
        x_user: Optional[str] = Header(default=None, alias="X-User"),
        x_role: Optional[str] = Header(default=None, alias="X-Role"),
    ) -> UserContext:
        user = get_user_context(request, x_api_key=x_api_key, x_user=x_user, x_role=x_role)
        require_permission(user, permission)
        return user
    return _dependency


def roles_overview() -> Dict[str, Iterable[str]]:
    return {role: sorted(perms) for role, perms in ROLE_PERMISSIONS.items()}
