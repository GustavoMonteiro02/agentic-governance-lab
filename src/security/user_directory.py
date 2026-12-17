import hashlib
import hmac
import json
import os
import secrets
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.db.database import database

ALLOWED_ROLES = {"admin", "analyst", "reviewer", "viewer"}
SESSION_KIND = "auth_session"
PASSWORD_ALGORITHM = "pbkdf2_sha256"
PASSWORD_ITERATIONS = 210_000
MIN_PASSWORD_LENGTH = int(os.getenv("AUTH_PASSWORD_MIN_LENGTH", "8"))


class UserDirectory:
    """SQL-backed user directory with password login and role management.

    The directory is used by the Backoffice and the login/signup endpoints. It
    stores password hashes, never plaintext passwords. Existing demo users remain
    useful for local RBAC tests, but they cannot log in until a password is set.
    """

    KIND = "user"

    def __init__(self, path: str = "data/backoffice/users.json") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_seeded()

    def _ensure_seeded(self) -> None:
        if self._db_list(limit=1):
            return
        now = time.time()
        users = [
            {"user_id": "admin", "username": "local_demo_user", "display_name": "Local Demo Admin", "email": "admin@example.local", "role": "admin", "status": "active", "created_at": now, "updated_at": now},
            {"user_id": "analyst", "username": "analyst_demo", "display_name": "Analyst Demo", "email": "analyst@example.local", "role": "analyst", "status": "active", "created_at": now, "updated_at": now},
            {"user_id": "reviewer", "username": "reviewer_demo", "display_name": "Reviewer Demo", "email": "reviewer@example.local", "role": "reviewer", "status": "active", "created_at": now, "updated_at": now},
            {"user_id": "viewer", "username": "viewer_demo", "display_name": "Viewer Demo", "email": "viewer@example.local", "role": "viewer", "status": "active", "created_at": now, "updated_at": now},
        ]
        for user in users:
            self._write_user(user)

    def _read_file(self) -> List[Dict[str, Any]]:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _write_file_snapshot(self, user: Dict[str, Any]) -> None:
        users = [u for u in self._read_file() if u.get("username") != user.get("username") and u.get("user_id") != user.get("user_id")]
        users.append(self.public_user(user))
        self.path.write_text(json.dumps(users, ensure_ascii=False, indent=2), encoding="utf-8")

    def list_users(self) -> List[Dict[str, Any]]:
        users = [self.public_user(u) for u in self._db_list(limit=500)]
        return sorted(users, key=lambda u: (u.get("role", ""), u.get("username", "")))

    def list_users_private(self) -> List[Dict[str, Any]]:
        return self._db_list(limit=500)

    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        lookup = (username or "").strip().lower()
        for user in self.list_users_private():
            if str(user.get("username", "")).lower() == lookup or str(user.get("email", "")).lower() == lookup or user.get("user_id") == username:
                return user
        return None

    def create_user(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        role = (payload.get("role") or "viewer").lower()
        if role not in ALLOWED_ROLES:
            raise ValueError(f"Unknown role: {role}")
        username = (payload.get("username") or payload.get("email") or "").strip()
        if not username:
            raise ValueError("username is required")
        if self.get_user(username):
            raise ValueError(f"User already exists: {username}")
        email = (payload.get("email") or "").strip()
        if email and self.get_user(email):
            raise ValueError(f"Email already exists: {email}")
        now = time.time()
        record = {
            "user_id": str(uuid.uuid4()),
            "username": username,
            "display_name": payload.get("display_name") or username,
            "email": email,
            "role": role,
            "status": payload.get("status") or "active",
            "created_at": now,
            "updated_at": now,
        }
        password = payload.get("password") or payload.get("new_password")
        if password:
            record["password_hash"] = self.hash_password(str(password))
            record["password_set_at"] = now
        self._write_user(record)
        return self.public_user(record)

    def signup(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        password = str(payload.get("password") or "")
        self._validate_password(password)
        role = "admin" if self.password_user_count() == 0 else "viewer"
        clean_payload = {
            "username": (payload.get("username") or payload.get("email") or "").strip(),
            "display_name": payload.get("display_name") or payload.get("username") or payload.get("email"),
            "email": (payload.get("email") or "").strip(),
            "role": role,
            "status": "active",
            "password": password,
        }
        return self.create_user(clean_payload)

    def update_user(self, username: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        user = self.get_user(username)
        if not user:
            raise FileNotFoundError(username)
        if "role" in updates and updates["role"]:
            role = str(updates["role"]).lower()
            if role not in ALLOWED_ROLES:
                raise ValueError(f"Unknown role: {role}")
            user["role"] = role
        for key in ["display_name", "email", "status"]:
            if key in updates and updates[key] is not None:
                user[key] = updates[key]
        if updates.get("password") or updates.get("new_password"):
            password = str(updates.get("password") or updates.get("new_password"))
            self._validate_password(password)
            user["password_hash"] = self.hash_password(password)
            user["password_set_at"] = time.time()
        user["updated_at"] = time.time()
        self._write_user(user)
        return self.public_user(user)

    def delete_user(self, username: str) -> bool:
        user = self.get_user(username)
        if not user:
            return False
        return database.delete_record(user.get("user_id") or username)

    def role_for(self, username: str) -> Optional[str]:
        user = self.get_user(username)
        if not user or user.get("status") != "active":
            return None
        role = user.get("role")
        return str(role).lower() if role in ALLOWED_ROLES else None

    def authenticate(self, username: str, password: str) -> Dict[str, Any]:
        user = self.get_user(username)
        if not user or user.get("status") != "active":
            raise PermissionError("Invalid username or password")
        password_hash = user.get("password_hash")
        if not password_hash or not self.verify_password(password, password_hash):
            raise PermissionError("Invalid username or password")
        user["last_login_at"] = time.time()
        self._write_user(user)
        return self.public_user(user)

    def create_session(self, username: str, ttl_seconds: Optional[int] = None) -> Dict[str, Any]:
        user = self.get_user(username)
        if not user or user.get("status") != "active":
            raise PermissionError("User is not active")
        ttl = ttl_seconds or int(os.getenv("AUTH_SESSION_TTL_SECONDS", str(60 * 60 * 12)))
        token = secrets.token_urlsafe(40)
        token_hash = self._token_hash(token)
        now = time.time()
        payload = {
            "session_id": token_hash,
            "token_hash": token_hash,
            "username": user.get("username"),
            "role": user.get("role"),
            "status": "active",
            "created_at": now,
            "expires_at": now + ttl,
            "last_seen_at": now,
        }
        database.upsert_record(SESSION_KIND, payload, external_id=token_hash)
        return {"access_token": token, "token_type": "bearer", "expires_at": payload["expires_at"], "user": self.public_user(user)}

    def user_for_session(self, token: str) -> Optional[Dict[str, Any]]:
        if not token:
            return None
        token_hash = self._token_hash(token)
        record = database.get_record(token_hash)
        if not record or record.get("kind") != SESSION_KIND:
            return None
        session = record.get("payload") or {}
        if session.get("status") != "active" or float(session.get("expires_at") or 0) < time.time():
            return None
        user = self.get_user(str(session.get("username") or ""))
        if not user or user.get("status") != "active":
            return None
        session["last_seen_at"] = time.time()
        session["role"] = user.get("role")
        database.upsert_record(SESSION_KIND, session, external_id=token_hash)
        return self.public_user(user)

    def revoke_session(self, token: str) -> bool:
        token_hash = self._token_hash(token)
        record = database.get_record(token_hash)
        if not record:
            return False
        session = record.get("payload") or {}
        session["status"] = "revoked"
        session["revoked_at"] = time.time()
        database.upsert_record(SESSION_KIND, session, external_id=token_hash)
        return True

    def password_user_count(self) -> int:
        return sum(1 for user in self.list_users_private() if user.get("password_hash"))

    def overview(self) -> Dict[str, Any]:
        users = self.list_users()
        counts: Dict[str, int] = {role: 0 for role in ALLOWED_ROLES}
        for user in users:
            counts[user.get("role", "viewer")] = counts.get(user.get("role", "viewer"), 0) + 1
        return {"total_users": len(users), "role_counts": counts, "users": users, "persistence": "sql", "password_users": self.password_user_count()}

    @staticmethod
    def hash_password(password: str, salt: Optional[str] = None) -> str:
        salt_value = salt or secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_value.encode("utf-8"), PASSWORD_ITERATIONS)
        return f"{PASSWORD_ALGORITHM}${PASSWORD_ITERATIONS}${salt_value}${digest.hex()}"

    @staticmethod
    def verify_password(password: str, stored_hash: str) -> bool:
        try:
            algorithm, iterations, salt, digest = stored_hash.split("$", 3)
            if algorithm != PASSWORD_ALGORITHM:
                return False
            computed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iterations)).hex()
            return hmac.compare_digest(computed, digest)
        except Exception:
            return False

    @staticmethod
    def public_user(user: Dict[str, Any]) -> Dict[str, Any]:
        clean = {k: v for k, v in (user or {}).items() if k not in {"password_hash"}}
        clean["has_password"] = bool((user or {}).get("password_hash"))
        return clean

    @staticmethod
    def _token_hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def _validate_password(self, password: str) -> None:
        if len(password or "") < MIN_PASSWORD_LENGTH:
            raise ValueError(f"Password must have at least {MIN_PASSWORD_LENGTH} characters")

    def _write_user(self, user: Dict[str, Any]) -> None:
        database.upsert_record(self.KIND, user, external_id=user.get("user_id") or user.get("username"))
        self._write_file_snapshot(user)

    def _db_list(self, limit: int) -> List[Dict[str, Any]]:
        return [item.get("payload") or {} for item in database.list_records(kind=self.KIND, limit=limit)]
