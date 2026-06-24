import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional


class TraceLogger:
    """Small local tracing store for agent/RAG runs.

    This intentionally avoids vendor lock-in while demonstrating the same
    observability concepts used by production agent platforms: run id, timeline,
    tool calls, retrieval details, guardrails, latency and final status.
    """

    def __init__(self, trace_dir: str = "data/traces") -> None:
        self.trace_dir = Path(trace_dir)
        self.trace_dir.mkdir(parents=True, exist_ok=True)

    def start_run(self, run_type: str, inputs: Dict[str, Any]) -> str:
        run_id = str(uuid.uuid4())
        now = time.time()
        trace = {
            "run_id": run_id,
            "run_type": run_type,
            "status": "running",
            "started_at": now,
            "ended_at": None,
            "duration_ms": None,
            "inputs": self._safe_json(inputs),
            "events": [],
            "output": None,
            "error": None,
        }
        self._write_trace(trace)
        self.add_event(run_id, "run_started", {"run_type": run_type})
        return run_id

    def add_event(self, run_id: str, name: str, payload: Optional[Dict[str, Any]] = None) -> None:
        trace = self.get_trace(run_id)
        if trace is None:
            return
        trace.setdefault("events", []).append(
            {
                "timestamp": time.time(),
                "name": name,
                "payload": self._safe_json(payload or {}),
            }
        )
        self._write_trace(trace)

    def end_run(
        self,
        run_id: str,
        status: str = "success",
        output: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
    ) -> None:
        trace = self.get_trace(run_id)
        if trace is None:
            return
        now = time.time()
        trace["status"] = status
        trace["ended_at"] = now
        trace["duration_ms"] = int((now - float(trace.get("started_at", now))) * 1000)
        trace["output"] = self._safe_json(output or {})
        trace["error"] = error
        self._write_trace(trace)

    def get_trace(self, run_id: str) -> Optional[Dict[str, Any]]:
        path = self.trace_dir / f"{run_id}.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def list_traces(self, limit: int = 50) -> List[Dict[str, Any]]:
        traces: List[Dict[str, Any]] = []
        for path in sorted(self.trace_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                trace = json.loads(path.read_text(encoding="utf-8"))
                traces.append(
                    {
                        "run_id": trace.get("run_id"),
                        "run_type": trace.get("run_type"),
                        "status": trace.get("status"),
                        "started_at": trace.get("started_at"),
                        "duration_ms": trace.get("duration_ms"),
                        "event_count": len(trace.get("events", [])),
                        "question": (trace.get("inputs") or {}).get("question")
                        or (trace.get("inputs") or {}).get("system_description")
                        or "",
                    }
                )
            except Exception:
                continue
            if len(traces) >= limit:
                break
        return traces

    def _write_trace(self, trace: Dict[str, Any]) -> None:
        path = self.trace_dir / f"{trace['run_id']}.json"
        path.write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")

    def _safe_json(self, value: Any) -> Any:
        try:
            json.dumps(value)
            return value
        except TypeError:
            return json.loads(json.dumps(value, default=str))
