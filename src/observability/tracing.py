import json
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.security.secrets import redact_value


class TraceLogger:
    """Small local tracing store for agent/RAG runs.

    It avoids vendor lock-in while demonstrating the same observability concepts
    used by production agent platforms: run id, timeline, tool calls, retrieval
    details, guardrails, latency and final status.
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
            "started_at_iso": self._iso(now),
            "ended_at": None,
            "ended_at_iso": None,
            "duration_ms": None,
            "inputs": self._safe_json(inputs),
            "events": [],
            "output": None,
            "error": None,
        }
        self._write_trace(trace)
        self.add_event(run_id, "run_started", {"run_type": run_type, "inputs_preview": self._input_preview(inputs)})
        return run_id

    def add_event(self, run_id: str, name: str, payload: Optional[Dict[str, Any]] = None) -> None:
        trace = self.get_trace(run_id)
        if trace is None:
            return
        now = time.time()
        trace.setdefault("events", []).append(
            {
                "timestamp": now,
                "timestamp_iso": self._iso(now),
                "name": name,
                "label": self._event_label(name),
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
        trace["ended_at_iso"] = self._iso(now)
        trace["duration_ms"] = int((now - float(trace.get("started_at", now))) * 1000)
        trace["output"] = self._safe_json(output or {})
        trace["error"] = error
        self._write_trace(trace)

    def get_trace(self, run_id: str) -> Optional[Dict[str, Any]]:
        path = self.trace_dir / f"{run_id}.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def get_trace_view(self, run_id: str) -> Optional[Dict[str, Any]]:
        trace = self.get_trace(run_id)
        if trace is None:
            return None
        return self._to_readable_view(trace)

    def list_traces(self, limit: int = 50) -> List[Dict[str, Any]]:
        traces: List[Dict[str, Any]] = []
        for path in sorted(self.trace_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                trace = json.loads(path.read_text(encoding="utf-8"))
                traces.append(self._summary(trace))
            except Exception:
                continue
            if len(traces) >= limit:
                break
        return traces

    def _summary(self, trace: Dict[str, Any]) -> Dict[str, Any]:
        inputs = trace.get("inputs") or {}
        output = trace.get("output") or {}
        return {
            "run_id": trace.get("run_id"),
            "run_type": trace.get("run_type"),
            "type_label": self._run_type_label(str(trace.get("run_type") or "")),
            "status": trace.get("status"),
            "started_at": trace.get("started_at"),
            "started_at_iso": trace.get("started_at_iso") or self._iso(trace.get("started_at")),
            "duration_ms": trace.get("duration_ms"),
            "event_count": len(trace.get("events", [])),
            "input_preview": self._input_preview(inputs),
            "output_summary": self._output_summary(output),
            "key_metrics": self._key_metrics(output),
        }

    def _to_readable_view(self, trace: Dict[str, Any]) -> Dict[str, Any]:
        inputs = trace.get("inputs") or {}
        output = trace.get("output") or {}
        raw_events = trace.get("events", []) or []
        timeline = [self._event_to_step(index, event) for index, event in enumerate(raw_events, start=1)]
        return {
            **self._summary(trace),
            "ended_at": trace.get("ended_at"),
            "ended_at_iso": trace.get("ended_at_iso"),
            "inputs": inputs,
            "output": output,
            "error": trace.get("error"),
            "timeline": timeline,
            "raw_event_count": len(raw_events),
        }

    def _event_to_step(self, index: int, event: Dict[str, Any]) -> Dict[str, Any]:
        name = str(event.get("name") or "event")
        payload = event.get("payload") or {}
        status = "ok"
        if "guardrail" in name and payload.get("warnings"):
            status = "warning"
        if "human_review" in name and payload.get("required"):
            status = "warning"
        if name == "retrieval" and (payload.get("candidate_count") == 0 or payload.get("source_count") == 0):
            status = "warning"
        if name == "error":
            status = "error"

        details = self._event_details(name, payload)
        return {
            "index": index,
            "name": name,
            "label": self._event_label(name),
            "timestamp": event.get("timestamp"),
            "timestamp_iso": event.get("timestamp_iso") or self._iso(event.get("timestamp")),
            "status": status,
            "details": details,
            "payload": payload,
        }

    def _event_details(self, name: str, payload: Dict[str, Any]) -> str:
        if name == "run_started":
            return str(payload.get("inputs_preview") or "Run started")
        if name == "guardrail_input":
            return f"{len(payload.get('warnings', []) or [])} input warning(s)"
        if name == "guardrail_output":
            return f"{len(payload.get('warnings', []) or [])} output warning(s)"
        if name == "retrieval":
            first = payload.get("first_stage", {}) or {}
            return (
                f"mode={first.get('mode', 'n/a')} · dense={first.get('dense_candidate_count', 'n/a')} · "
                f"keyword={first.get('keyword_candidate_count', 'n/a')} · candidates={payload.get('candidate_count', 'n/a')}"
            )
        if name == "run_steps":
            steps = payload.get("steps") or []
            return f"{len(steps)} visible execution step(s)"
        if name == "tool_call":
            return payload.get("result_summary") or payload.get("name") or payload.get("query_preview", "Tool call")
        if name == "structured_assessment":
            return f"risk={payload.get('risk_level')} · confidence={payload.get('confidence')} · obligations={payload.get('obligation_count')}"
        if name == "final_assessment":
            return f"risk={payload.get('risk_level')} · confidence={payload.get('confidence')} · sources={payload.get('source_count')}"
        if name == "human_review_decision":
            return f"required={payload.get('required')} · status={payload.get('status')}"
        if name == "human_review_submitted":
            return f"approved={payload.get('approved')} · reviewer={payload.get('reviewer')}"
        if name == "review_workflow_transition":
            return f"review={payload.get('review_id')} · action={payload.get('action')} · status={payload.get('status')}"
        if name == "groundedness_check":
            return f"support_score={payload.get('support_score')} · cited={payload.get('cited_claims')}/{payload.get('total_claims')} · warnings={len(payload.get('warnings', []) or [])}"
        if name == "prompt_versions":
            return ", ".join(f"{k}:{v}" for k, v in payload.items())
        return self._preview(payload)

    def _event_label(self, name: str) -> str:
        labels = {
            "run_started": "Run started",
            "guardrail_input": "Input guardrails",
            "guardrail_output": "Output guardrails",
            "retrieval": "Retrieval strategy",
            "run_steps": "Visible execution flow",
            "tool_call": "Tool call",
            "structured_assessment": "Structured assessment",
            "final_assessment": "Final assessment",
            "human_review_decision": "Human review decision",
            "human_review_submitted": "Human review submitted",
            "review_workflow_transition": "Review workflow transition",
            "groundedness_check": "Groundedness check",
            "prompt_versions": "Prompt/policy versions",
        }
        return labels.get(name, name.replace("_", " ").title())

    def _run_type_label(self, run_type: str) -> str:
        labels = {
            "rag_chat": "RAG chat",
            "agent_analysis": "Agent analysis",
            "normal_chat": "Normal chat",
            "document_upload": "Document upload",
            "evaluation": "Evaluation run",
        }
        return labels.get(run_type, run_type.replace("_", " ").title())

    def _input_preview(self, inputs: Dict[str, Any]) -> str:
        return (
            str(inputs.get("question") or "")
            or str(inputs.get("system_description") or "")
            or str(inputs.get("title") or "")
            or str(inputs.get("filename") or "")
            or self._preview(inputs)
        )[:240]

    def _output_summary(self, output: Dict[str, Any]) -> str:
        if not output:
            return "No output yet"
        parts = []
        for key in ["source_count", "risk_level", "confidence", "requires_human_review", "eval_run_id"]:
            if key in output:
                parts.append(f"{key}={output[key]}")
        if not parts and "summary" in output:
            parts.append(self._preview(output.get("summary")))
        return " · ".join(parts) or self._preview(output)

    def _key_metrics(self, output: Dict[str, Any]) -> Dict[str, Any]:
        keys = ["source_count", "risk_level", "confidence", "requires_human_review", "grounding_support_score"]
        return {key: output.get(key) for key in keys if key in output}

    def _preview(self, value: Any, limit: int = 240) -> str:
        try:
            text = json.dumps(value, ensure_ascii=False)
        except TypeError:
            text = str(value)
        return text[:limit] + ("..." if len(text) > limit else "")

    def _write_trace(self, trace: Dict[str, Any]) -> None:
        path = self.trace_dir / f"{trace['run_id']}.json"
        path.write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")

    def _safe_json(self, value: Any) -> Any:
        try:
            json.dumps(value)
            safe = value
        except TypeError:
            safe = json.loads(json.dumps(value, default=str))
        return redact_value(safe)

    def _iso(self, value: Any) -> Optional[str]:
        if value in (None, ""):
            return None
        try:
            return datetime.fromtimestamp(float(value)).isoformat(timespec="seconds")
        except Exception:
            return None
