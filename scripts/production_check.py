import json
import os
import sys
import urllib.request

REQUIRED = ["GEMINI_API_KEY", "QDRANT_URL", "DATABASE_URL", "APP_API_KEY"]


def check_env() -> dict:
    missing = [name for name in REQUIRED if not os.getenv(name) or os.getenv(name, "").startswith("replace_")]
    warnings = []
    if os.getenv("AUTH_ENABLED", "false").lower() != "true":
        warnings.append("AUTH_ENABLED is not true. This is acceptable for local demos but not production.")
    return {"missing": missing, "warnings": warnings, "ok": not missing}


def check_http(url: str) -> dict:
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            data = response.read().decode("utf-8")
            return {"ok": True, "status": response.status, "body": json.loads(data)}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def main() -> int:
    api_url = os.getenv("APP_HEALTH_URL", "http://127.0.0.1:8000/health")
    result = {"environment": check_env(), "api_health": check_http(api_url)}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["environment"]["ok"] and result["api_health"].get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
