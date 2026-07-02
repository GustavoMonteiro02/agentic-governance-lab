import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4


BASE_DIR = Path(__file__).resolve().parent.parent.parent
JOBS_DIR = BASE_DIR / "data" / "ingestion_jobs"


class IngestionJobStore:
    def __init__(self, directory: Optional[Path] = None) -> None:
        self.directory = directory or JOBS_DIR
        self.directory.mkdir(parents=True, exist_ok=True)

    def create_job(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        job_id = f"ingest_{int(time.time())}_{uuid4().hex[:8]}"
        job = {
            "job_id": job_id,
            "status": "queued",
            "created_at": time.time(),
            "updated_at": time.time(),
            "progress": 0,
            "current_step": "queued",
            "steps": [],
            "payload": payload,
            "result": None,
            "error": None,
        }
        self.save(job)
        return job

    def save(self, job: Dict[str, Any]) -> Dict[str, Any]:
        job["updated_at"] = time.time()
        (self.directory / f"{job['job_id']}.json").write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
        return job

    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        path = self.directory / f"{job_id}.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def update(self, job_id: str, **updates: Any) -> Dict[str, Any]:
        job = self.get(job_id)
        if job is None:
            raise FileNotFoundError(job_id)
        job.update(updates)
        return self.save(job)

    def add_step(self, job_id: str, label: str, status: str = "ok", detail: str = "", progress: Optional[int] = None) -> Dict[str, Any]:
        job = self.get(job_id)
        if job is None:
            raise FileNotFoundError(job_id)
        job.setdefault("steps", []).append({"timestamp": time.time(), "label": label, "status": status, "detail": detail})
        job["current_step"] = label
        if progress is not None:
            job["progress"] = max(0, min(100, int(progress)))
        return self.save(job)

    def list_jobs(self, limit: int = 100) -> List[Dict[str, Any]]:
        jobs: List[Dict[str, Any]] = []
        for path in sorted(self.directory.glob("*.json"), reverse=True):
            try:
                job = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            jobs.append({
                "job_id": job.get("job_id"),
                "status": job.get("status"),
                "created_at": job.get("created_at"),
                "updated_at": job.get("updated_at"),
                "progress": job.get("progress", 0),
                "current_step": job.get("current_step", ""),
                "title": job.get("payload", {}).get("title", ""),
                "filename": job.get("payload", {}).get("filename", ""),
                "error": job.get("error"),
            })
            if len(jobs) >= limit:
                break
        return jobs
