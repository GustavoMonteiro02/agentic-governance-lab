from pathlib import Path
from src.ingestion.job_store import IngestionJobStore


def test_ingestion_job_lifecycle(tmp_path: Path):
    store = IngestionJobStore(directory=tmp_path)
    job = store.create_job({"title": "Test", "filename": "test.txt"})
    assert job["status"] == "queued"
    store.add_step(job["job_id"], "Extract", "ok", "done", 50)
    updated = store.get(job["job_id"])
    assert updated["progress"] == 50
    assert updated["steps"][0]["label"] == "Extract"
    assert store.list_jobs()[0]["job_id"] == job["job_id"]
