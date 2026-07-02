import shutil
from pathlib import Path
from typing import Any, Dict, List

from src.documents.upload_ingestion import ingest_local_document
from src.ingestion.job_store import IngestionJobStore


BASE_DIR = Path(__file__).resolve().parent.parent.parent
UPLOADS_DIR = BASE_DIR / "data" / "pending_uploads"


job_store = IngestionJobStore()


def save_upload_for_job(file_obj, filename: str) -> Path:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = filename.replace("/", "_").replace("\\", "_")
    path = UPLOADS_DIR / safe_name
    with path.open("wb") as handle:
        shutil.copyfileobj(file_obj, handle)
    return path


def run_ingestion_job(job_id: str) -> Dict[str, Any]:
    job = job_store.get(job_id)
    if job is None:
        raise FileNotFoundError(job_id)
    payload = job.get("payload", {})
    try:
        job_store.update(job_id, status="running", progress=5, current_step="starting")
        job_store.add_step(job_id, "Validate upload", "ok", payload.get("filename", ""), 10)
        result = ingest_local_document(
            file_path=Path(payload["file_path"]),
            filename=payload.get("filename", "uploaded_document"),
            title=payload["title"],
            category=payload.get("category", "policy"),
            document_type=payload.get("document_type", "uploaded_document"),
            source_type=payload.get("source_type", "user_upload"),
            jurisdiction=payload.get("jurisdiction", "Unknown"),
            jurisdiction_code=payload.get("jurisdiction_code", "CUSTOM"),
            region=payload.get("region", "custom"),
            publisher=payload.get("publisher", "User uploaded"),
            year=int(payload.get("year", 2026)),
            language=payload.get("language", "en"),
            legal_status=payload.get("legal_status", "reference"),
            topics=payload.get("topics", []),
            official=bool(payload.get("official", False)),
            progress_callback=lambda label, progress, detail="": job_store.add_step(job_id, label, "ok", detail, progress),
        )
        job_store.update(job_id, status="completed", progress=100, current_step="completed", result=result)
        return job_store.get(job_id) or {}
    except Exception as exc:
        job_store.add_step(job_id, "Failed", "error", str(exc), 100)
        job_store.update(job_id, status="failed", error=str(exc), progress=100, current_step="failed")
        return job_store.get(job_id) or {}
