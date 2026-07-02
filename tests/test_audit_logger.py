from pathlib import Path
from src.audit.audit_logger import AuditLogger


def test_audit_logger_writes_and_summarizes(tmp_path: Path):
    logger = AuditLogger(path=tmp_path / "audit.jsonl")
    logger.log("thing_created", actor="tester", role="admin", resource_type="thing", resource_id="1")
    events = logger.list_events()
    assert len(events) == 1
    assert events[0]["action"] == "thing_created"
    summary = logger.summary()
    assert summary["total"] == 1
    assert summary["by_action"]["thing_created"] == 1
