from scripts.production_check import check_env


def test_production_check_reports_missing(monkeypatch):
    for key in ["GEMINI_API_KEY", "QDRANT_URL", "DATABASE_URL", "APP_API_KEY"]:
        monkeypatch.delenv(key, raising=False)
    result = check_env()
    assert not result["ok"]
    assert "GEMINI_API_KEY" in result["missing"]
