import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional


class ChatStore:
    """Small local JSON conversation store for the UI.

    It keeps the project dependency-light while demonstrating persistent chat
    sessions, saved RAG/agent metadata, and replayable conversations.
    """

    def __init__(self, chat_dir: str = "data/chats") -> None:
        self.chat_dir = Path(chat_dir)
        self.chat_dir.mkdir(parents=True, exist_ok=True)

    def create_conversation(self, mode: str = "agent", title: Optional[str] = None) -> Dict[str, Any]:
        now = time.time()
        conversation_id = str(uuid.uuid4())
        conversation = {
            "conversation_id": conversation_id,
            "title": title or f"New {mode} conversation",
            "mode": mode,
            "created_at": now,
            "updated_at": now,
            "messages": [],
        }
        self._write(conversation)
        return conversation

    def list_conversations(self, limit: int = 50) -> List[Dict[str, Any]]:
        conversations: List[Dict[str, Any]] = []
        for path in sorted(self.chat_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                conversation = json.loads(path.read_text(encoding="utf-8"))
                conversations.append(self._summary(conversation))
            except Exception:
                continue
            if len(conversations) >= limit:
                break
        return conversations

    def get_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        path = self._path(conversation_id)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def add_message(self, conversation_id: str, message: Dict[str, Any]) -> Dict[str, Any]:
        conversation = self.get_conversation(conversation_id)
        if conversation is None:
            raise FileNotFoundError(conversation_id)

        now = time.time()
        safe_message = self._safe_json(dict(message))
        safe_message.setdefault("message_id", str(uuid.uuid4()))
        safe_message.setdefault("created_at", now)
        conversation.setdefault("messages", []).append(safe_message)
        conversation["updated_at"] = now

        if self._should_autotitle(conversation):
            conversation["title"] = self._title_from_message(safe_message)
            conversation["mode"] = safe_message.get("mode") or conversation.get("mode") or "agent"

        self._write(conversation)
        return safe_message

    def clear_messages(self, conversation_id: str) -> Dict[str, Any]:
        conversation = self.get_conversation(conversation_id)
        if conversation is None:
            raise FileNotFoundError(conversation_id)
        conversation["messages"] = []
        conversation["updated_at"] = time.time()
        self._write(conversation)
        return conversation

    def rename_conversation(self, conversation_id: str, title: str) -> Dict[str, Any]:
        conversation = self.get_conversation(conversation_id)
        if conversation is None:
            raise FileNotFoundError(conversation_id)
        conversation["title"] = title.strip() or conversation.get("title") or "Untitled conversation"
        conversation["updated_at"] = time.time()
        self._write(conversation)
        return conversation

    def delete_conversation(self, conversation_id: str) -> bool:
        path = self._path(conversation_id)
        if not path.exists():
            return False
        path.unlink()
        return True

    def _path(self, conversation_id: str) -> Path:
        safe_id = conversation_id.replace("/", "_").replace("..", "_")
        return self.chat_dir / f"{safe_id}.json"

    def _write(self, conversation: Dict[str, Any]) -> None:
        self._path(conversation["conversation_id"]).write_text(
            json.dumps(self._safe_json(conversation), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _summary(self, conversation: Dict[str, Any]) -> Dict[str, Any]:
        messages = conversation.get("messages", []) or []
        last_message = messages[-1] if messages else {}
        return {
            "conversation_id": conversation.get("conversation_id"),
            "title": conversation.get("title") or "Untitled conversation",
            "mode": conversation.get("mode") or "agent",
            "created_at": conversation.get("created_at"),
            "updated_at": conversation.get("updated_at"),
            "message_count": len(messages),
            "last_message_preview": str(last_message.get("content") or "")[:180],
        }

    def _should_autotitle(self, conversation: Dict[str, Any]) -> bool:
        title = str(conversation.get("title") or "")
        return len(conversation.get("messages", [])) <= 2 and title.lower().startswith("new ")

    def _title_from_message(self, message: Dict[str, Any]) -> str:
        content = str(message.get("content") or "").strip().replace("\n", " ")
        if not content:
            return "Untitled conversation"
        return content[:70] + ("..." if len(content) > 70 else "")

    def _safe_json(self, value: Any) -> Any:
        try:
            json.dumps(value)
            return value
        except TypeError:
            return json.loads(json.dumps(value, default=str))
