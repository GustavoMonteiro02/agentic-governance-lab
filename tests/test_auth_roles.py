from src.security.auth import ROLE_PERMISSIONS, UserContext, require_permission, roles_overview
from fastapi import HTTPException


def test_admin_has_view_audit():
    assert "view_audit" in ROLE_PERMISSIONS["admin"]
    require_permission(UserContext(username="x", role="admin"), "view_audit")


def test_viewer_cannot_manage_reviews():
    try:
        require_permission(UserContext(username="x", role="viewer"), "manage_reviews")
    except HTTPException as exc:
        assert exc.status_code == 403
    else:
        raise AssertionError("viewer should not manage reviews")


def test_roles_overview_contains_roles():
    overview = roles_overview()
    assert "admin" in overview
    assert "viewer" in overview
