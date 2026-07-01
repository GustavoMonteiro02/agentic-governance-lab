import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_PROMPTS = [
    {
        "name": "rag_answer_generation",
        "version": "v1",
        "status": "active",
        "description": "Grounded answer generation for RAG chat.",
        "text": "Use only retrieved context, cite source labels, and avoid legal advice.",
    },
    {
        "name": "agent_risk_assessment",
        "version": "v1",
        "status": "active",
        "description": "Structured AI-system governance assessment.",
        "text": "Classify risk, extract obligations, collect missing information, and recommend next steps.",
    },
    {
        "name": "groundedness_policy",
        "version": "v1",
        "status": "active",
        "description": "Citation and unsupported-claim policy.",
        "text": "Flag answers with factual claims but no source labels or no retrieved sources.",
    },
]


class PromptRegistry:
    """Local prompt and policy version registry for LLMOps demos."""

    def __init__(self, path: str = "data/prompts/prompts.json") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            now = time.time()
            data = [{**item, "created_at": now, "updated_at": now} for item in DEFAULT_PROMPTS]
            self._write(data)

    def list_prompts(self) -> List[Dict[str, Any]]:
        return self._read()

    def get_active_versions(self) -> Dict[str, str]:
        active: Dict[str, str] = {}
        for item in self._read():
            if item.get("status") == "active":
                active[item["name"]] = item["version"]
        return active

    def create_prompt_version(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        data = self._read()
        name = payload.get("name")
        version = payload.get("version")
        if not name or not version:
            raise ValueError("name and version are required")
        if any(item.get("name") == name and item.get("version") == version for item in data):
            raise ValueError("Prompt version already exists")
        now = time.time()
        record = {
            "name": name,
            "version": version,
            "status": payload.get("status") or "draft",
            "description": payload.get("description") or "",
            "text": payload.get("text") or "",
            "created_at": now,
            "updated_at": now,
        }
        data.append(record)
        self._write(data)
        return record

    def set_active(self, name: str, version: str) -> Dict[str, Any]:
        data = self._read()
        found: Optional[Dict[str, Any]] = None
        now = time.time()
        for item in data:
            if item.get("name") == name:
                item["status"] = "draft"
                item["updated_at"] = now
            if item.get("name") == name and item.get("version") == version:
                item["status"] = "active"
                item["updated_at"] = now
                found = item
        if found is None:
            raise FileNotFoundError(f"{name}:{version}")
        self._write(data)
        return found

    def _read(self) -> List[Dict[str, Any]]:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, data: List[Dict[str, Any]]) -> None:
        self.path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
