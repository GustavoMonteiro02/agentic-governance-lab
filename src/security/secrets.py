import os
import re
from typing import Any, Dict, List

from src.config import settings

SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
    re.compile(r"sk-[0-9A-Za-z_\-]{20,}"),
    re.compile(r"(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*[^\s,}]+"),
]

SENSITIVE_SETTING_NAMES = {
    "gemini_api_key",
    "qdrant_api_key",
    "app_api_key",
    "database_url",
}


def redact_text(text: str) -> str:
    if not text:
        return text
    redacted = text
    for pattern in SECRET_PATTERNS:
        redacted = pattern.sub(lambda m: m.group(0).split("=")[0] + "=***" if "=" in m.group(0) else "***", redacted)
    for key in [getattr(settings, "gemini_api_key", None), getattr(settings, "qdrant_api_key", None), getattr(settings, "app_api_key", None)]:
        if key and isinstance(key, str) and len(key) > 6:
            redacted = redacted.replace(key, key[:4] + "***" + key[-3:])
    return redacted


def redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    if isinstance(value, dict):
        return {k: ("***" if str(k).lower() in SENSITIVE_SETTING_NAMES else redact_value(v)) for k, v in value.items()}
    return value


def startup_security_report() -> Dict[str, Any]:
    required = ["GEMINI_API_KEY"]
    missing: List[str] = [name for name in required if not os.getenv(name)]
    warnings: List[str] = []
    if getattr(settings, "app_api_key", "") in {"", "change_me_for_local_demo"}:
        warnings.append("APP_API_KEY is using a demo value. Set a strong value before any shared deployment.")
    if str(getattr(settings, "auth_enabled", False)).lower() == "false":
        warnings.append("AUTH_ENABLED=false. This is fine for local demos, not for production.")
    if not getattr(settings, "database_url", ""):
        warnings.append("DATABASE_URL is empty. The SQL layer will use local SQLite fallback instead of PostgreSQL.")
    return {
        "status": "fail" if missing else "warning" if warnings else "ok",
        "missing_required_env": missing,
        "warnings": warnings,
        "safe_config": safe_config_snapshot(),
    }


def safe_config_snapshot() -> Dict[str, Any]:
    raw = {
        "gemini_model": settings.gemini_model,
        "gemini_embedding_model": settings.gemini_embedding_model,
        "embedding_dimensionality": settings.embedding_dimensionality,
        "qdrant_url": settings.qdrant_url,
        "qdrant_collection_name": settings.qdrant_collection_name,
        "database_url": getattr(settings, "database_url", ""),
        "auth_enabled": getattr(settings, "auth_enabled", False),
        "rag_candidate_k": settings.rag_candidate_k,
        "rag_enable_llm_reranker": settings.rag_enable_llm_reranker,
    }
    return redact_value(raw)
