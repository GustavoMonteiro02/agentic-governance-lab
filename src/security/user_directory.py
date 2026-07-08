import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.db.database import database

ALLOWED_ROLES = {"admin", "analyst", "reviewer", "viewer"}


class UserDirectory:
    """Backoffice user directory backed by SQL with JSON fallback.

    Password handling is intentionally out of scope. Authentication is still via
    API key/header for this portfolio app, but user/role records are persisted
    centrally and enforced by backend permissions.
    """

    KIND = "user"

    def __init__(self, path: str = "data/backoffice/users.json") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_seeded()

    def _ensure_seeded(self) -> None:
        if self._db_list(limit=1) or self.path.exists():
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
        users.append(user)
        self.path.write_text(json.dumps(users, ensure_ascii=False, indent=2), encoding="utf-8")

    def list_users(self) -> List[Dict[str, Any]]:
        users = self._db_list(limit=500) or self._read_file()
        return sorted(users, key=lambda u: (u.get("role", ""), u.get("username", "")))

    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        for user in self.list_users():
            if user.get("username") == username or user.get("user_id") == username:
                return user
        return None

    def create_user(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        role = (payload.get("role") or "viewer").lower()
        if role not in ALLOWED_ROLES:
            raise ValueError(f"Unknown role: {role}")
        username = (payload.get("username") or payload.get("email") or "").strip()
        if not username:
            raise ValueError("username is required")
        if any(u.get("username") == username for u in self.list_users()):
            raise ValueError(f"User already exists: {username}")
        now = time.time()
        record = {
            "user_id": str(uuid.uuid4()),
            "username": username,
            "display_name": payload.get("display_name") or username,
            "email": payload.get("email") or "",
            "role": role,
            "status": payload.get("status") or "active",
            "created_at": now,
            "updated_at": now,
        }
        self._write_user(record)
        return record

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
        user["updated_at"] = time.time()
        self._write_user(user)
        return user

    def delete_user(self, username: str) -> bool:
        user = self.get_user(username)
        if not user:
            return False
        try:
            database.delete_record(user.get("user_id") or username)
        except Exception:
            pass
        kept = [u for u in self._read_file() if u.get("username") != username and u.get("user_id") != username]
        self.path.write_text(json.dumps(kept, ensure_ascii=False, indent=2), encoding="utf-8")
        return True

    def role_for(self, username: str) -> Optional[str]:
        user = self.get_user(username)
        if not user or user.get("status") != "active":
            return None
        role = user.get("role")
        return str(role).lower() if role in ALLOWED_ROLES else None

    def overview(self) -> Dict[str, Any]:
        users = self.list_users()
        counts: Dict[str, int] = {role: 0 for role in ALLOWED_ROLES}
        for user in users:
            counts[user.get("role", "viewer")] = counts.get(user.get("role", "viewer"), 0) + 1
        return {"total_users": len(users), "role_counts": counts, "users": users, "persistence": "sql_or_file_fallback"}

    def _write_user(self, user: Dict[str, Any]) -> None:
        try:
            database.upsert_record(self.KIND, user, external_id=user.get("user_id") or user.get("username"))
        except Exception:
            pass
        self._write_file_snapshot(user)

    def _db_list(self, limit: int) -> List[Dict[str, Any]]:
        try:
            return [item.get("payload") or {} for item in database.list_records(kind=self.KIND, limit=limit)]
        except Exception:
            return []
