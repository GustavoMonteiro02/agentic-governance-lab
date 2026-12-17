import uuid

from src.security.user_directory import UserDirectory


def test_signup_login_session_lifecycle():
    directory = UserDirectory()
    username = f"auth_user_{uuid.uuid4().hex[:8]}"
    password = "StrongPass123"

    user = directory.signup({
        "username": username,
        "email": f"{username}@example.local",
        "display_name": "Auth Test User",
        "password": password,
    })

    assert user["username"] == username
    assert user["has_password"] is True
    assert "password_hash" not in user
    assert user["role"] in {"admin", "viewer"}

    logged_in = directory.authenticate(username, password)
    assert logged_in["username"] == username

    session = directory.create_session(username, ttl_seconds=60)
    assert session["access_token"]
    resolved = directory.user_for_session(session["access_token"])
    assert resolved["username"] == username

    assert directory.revoke_session(session["access_token"]) is True
    assert directory.user_for_session(session["access_token"]) is None
