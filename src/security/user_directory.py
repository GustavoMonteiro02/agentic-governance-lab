import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

ALLOWED_ROLES = {"admin", "analyst", "reviewer", "viewer"}


class UserDirectory:
    """Small backoffice user directory for local/demo and API-key auth modes.

    It intentionally stores only demo-safe user metadata. Password handling is
    out of scope for this portfolio app; requests are authenticated through the
    existing API-key/header mechanism and roles are enforced on the backend.
    """

    def __init__(self, path: str = "data/backoffice/users.json") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_seeded()

    def _ensure_seeded(self) -> None:
        if self.path.exists():
            return
        now = time.time()
        users = [
            {"user_id": "admin", "username": "local_demo_user", "display_name": "Local Demo Admin", "email": "admin@example.local", "role": "admin", "status": "active", "created_at": now, "updated_at": now},
            {"user_id": "analyst", "username": "analyst_demo", "display_name": "Analyst Demo", "email": "analyst@example.local", "role": "analyst", "status": "active", "created_at": now, "updated_at": now},
            {"user_id": "reviewer", "username": "reviewer_demo", "display_name": "Reviewer Demo", "email": "reviewer@example.local", "role": "reviewer", "status": "active", "created_at": now, "updated_at": now},
            {"user_id": "viewer", "username": "viewer_demo", "display_name": "Viewer Demo", "email": "viewer@example.local", "role": "viewer", "status": "active", "created_at": now, "updated_at": now},
        ]
        self._write(users)

    def _read(self) -> List[Dict[str, Any]]:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _write(self, users: List[Dict[str, Any]]) -> None:
        self.path.write_text(json.dumps(users, ensure_ascii=False, indent=2), encoding="utf-8")

    def list_users(self) -> List[Dict[str, Any]]:
        return sorted(self._read(), key=lambda u: (u.get("role", ""), u.get("username", "")))

    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        for user in self._read():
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
        users = self._read()
        if any(u.get("username") == username for u in users):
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
        users.append(record)
        self._write(users)
        return record

    def update_user(self, username: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        users = self._read()
        for idx, user in enumerate(users):
            if user.get("username") == username or user.get("user_id") == username:
                if "role" in updates and updates["role"]:
                    role = str(updates["role"]).lower()
                    if role not in ALLOWED_ROLES:
                        raise ValueError(f"Unknown role: {role}")
                    user["role"] = role
                for key in ["display_name", "email", "status"]:
                    if key in updates and updates[key] is not None:
                        user[key] = updates[key]
                user["updated_at"] = time.time()
                users[idx] = user
                self._write(users)
                return user
        raise FileNotFoundError(username)

    def delete_user(self, username: str) -> bool:
        users = self._read()
        kept = [u for u in users if u.get("username") != username and u.get("user_id") != username]
        if len(kept) == len(users):
            return False
        self._write(kept)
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
        return {"total_users": len(users), "role_counts": counts, "users": users}
