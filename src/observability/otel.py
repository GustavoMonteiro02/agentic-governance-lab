from typing import Any, Dict, List, Optional
import hashlib


class OTelTraceAdapter:
    """Converts local trace events into an OpenTelemetry-style view.

    The adapter now returns a root span, child event spans, duration breakdown,
    status counts, slowest spans and a compact waterfall model for the UI. It is
    still vendor-neutral: no external collector is required to understand the
    trace shape during local demos.
    """

    def __init__(self, trace_logger: Any) -> None:
        self.trace_logger = trace_logger

    def trace_spans(self, run_id: str) -> Optional[Dict[str, Any]]:
        trace = self.trace_logger.get_trace(run_id)
        if trace is None:
            return None

        started = float(trace.get("started_at") or 0)
        ended = float(trace.get("ended_at") or started)
        duration_ms = int(trace.get("duration_ms") or max(0, (ended - started) * 1000))
        events = trace.get("events") or []

        root_span_id = "0000"
        spans: List[Dict[str, Any]] = [
            {
                "trace_id": run_id,
                "span_id": root_span_id,
                "parent_span_id": None,
                "name": str(trace.get("run_type") or "agent_run"),
                "display_name": self._title(str(trace.get("run_type") or "Agent run")),
                "kind": "root",
                "status": trace.get("status") or "unknown",
                "started_at": started,
                "started_at_iso": trace.get("started_at_iso"),
                "duration_ms": duration_ms,
                "offset_ms": 0,
                "attributes": {
                    "service.name": "ai-governance-agent-workbench",
                    "trace.run_type": trace.get("run_type"),
                    "trace.status": trace.get("status"),
                    "trace.event_count": len(events),
                },
            }
        ]

        previous_timestamp = started
        for index, event in enumerate(events, start=1):
            ts = float(event.get("timestamp") or previous_timestamp)
            next_ts = float(events[index].get("timestamp")) if index < len(events) else ended or ts
            event_duration_ms = max(1, int((next_ts - ts) * 1000)) if duration_ms else 0
            name = str(event.get("name") or "event")
            payload = event.get("payload") or {}
            spans.append(
                {
                    "trace_id": run_id,
                    "span_id": self._span_id(run_id, index),
                    "parent_span_id": root_span_id,
                    "name": name,
                    "display_name": event.get("label") or self._title(name),
                    "kind": self._kind(name),
                    "status": self._status(name, payload),
                    "started_at": ts,
                    "started_at_iso": event.get("timestamp_iso"),
                    "duration_ms": event_duration_ms,
                    "offset_ms": max(0, int((ts - started) * 1000)),
                    "attributes": self._attributes(name, payload),
                }
            )
            previous_timestamp = ts

        stats = self._stats(spans)
        return {
            "trace_id": run_id,
            "run_type": trace.get("run_type"),
            "status": trace.get("status"),
            "duration_ms": duration_ms,
            "span_count": len(spans),
            "stats": stats,
            "waterfall": self._waterfall(spans, duration_ms),
            "slowest_spans": sorted(spans[1:], key=lambda item: item.get("duration_ms") or 0, reverse=True)[:5],
            "spans": spans,
        }

    def summary(self, limit: int = 100) -> Dict[str, Any]:
        traces = self.trace_logger.list_traces(limit=limit)
        span_type_counts: Dict[str, int] = {}
        status_counts: Dict[str, int] = {}
        total_spans = 0
        total_duration = 0
        trace_rows: List[Dict[str, Any]] = []
        for trace in traces:
            detail = self.trace_spans(str(trace.get("run_id")))
            if not detail:
                continue
            total_duration += int(detail.get("duration_ms") or 0)
            for span in detail.get("spans", []):
                total_spans += 1
                kind = span.get("kind") or "internal"
                status = span.get("status") or "unknown"
                span_type_counts[kind] = span_type_counts.get(kind, 0) + 1
                status_counts[status] = status_counts.get(status, 0) + 1
            trace_rows.append({
                "trace_id": detail.get("trace_id"),
                "run_type": detail.get("run_type"),
                "status": detail.get("status"),
                "duration_ms": detail.get("duration_ms"),
                "span_count": detail.get("span_count"),
            })
        trace_rows.sort(key=lambda item: int(item.get("duration_ms") or 0), reverse=True)
        return {
            "trace_count": len(traces),
            "span_count": total_spans,
            "avg_trace_duration_ms": int(total_duration / len(trace_rows)) if trace_rows else 0,
            "span_type_counts": span_type_counts,
            "status_counts": status_counts,
            "slowest_traces": trace_rows[:10],
            "explanation": "Root spans represent each run. Child spans represent retrieval, guardrail, LLM, review and evaluation events produced by the workbench trace logger.",
        }

    def _stats(self, spans: List[Dict[str, Any]]) -> Dict[str, Any]:
        by_kind: Dict[str, int] = {}
        by_status: Dict[str, int] = {}
        for span in spans:
            by_kind[span.get("kind") or "internal"] = by_kind.get(span.get("kind") or "internal", 0) + 1
            by_status[span.get("status") or "unknown"] = by_status.get(span.get("status") or "unknown", 0) + 1
        return {"by_kind": by_kind, "by_status": by_status}

    def _waterfall(self, spans: List[Dict[str, Any]], trace_duration_ms: int) -> List[Dict[str, Any]]:
        total = max(1, trace_duration_ms)
        rows: List[Dict[str, Any]] = []
        for span in spans:
            rows.append({
                "span_id": span.get("span_id"),
                "name": span.get("display_name"),
                "kind": span.get("kind"),
                "status": span.get("status"),
                "offset_ms": span.get("offset_ms") or 0,
                "duration_ms": span.get("duration_ms") or 0,
                "offset_pct": round(((span.get("offset_ms") or 0) / total) * 100, 2),
                "duration_pct": max(1, round(((span.get("duration_ms") or 0) / total) * 100, 2)),
            })
        return rows

    def _kind(self, name: str) -> str:
        lowered = name.lower()
        if "retrieval" in lowered or "qdrant" in lowered or "source" in lowered:
            return "vector_db"
        if "llm" in lowered or "generation" in lowered or "assessment" in lowered or "specialist" in lowered:
            return "llm"
        if "tool" in lowered:
            return "tool"
        if "guardrail" in lowered:
            return "guardrail"
        if "human" in lowered or "review" in lowered:
            return "human_in_the_loop"
        if "ground" in lowered or "eval" in lowered or "quality" in lowered:
            return "evaluation"
        if "prompt" in lowered:
            return "prompt"
        return "internal"

    def _status(self, name: str, payload: Dict[str, Any]) -> str:
        if payload.get("blocked") or payload.get("error") or payload.get("status") == "error":
            return "error"
        if payload.get("warnings") or payload.get("requires_human_review") or payload.get("status") == "warning":
            return "warning"
        return "ok"

    def _attributes(self, name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        attrs: Dict[str, Any] = {"event.name": name}
        if "model" in payload:
            attrs["gen_ai.request.model"] = payload.get("model")
        if "provider" in payload:
            attrs["gen_ai.system"] = payload.get("provider")
        if "candidate_count" in payload:
            attrs["rag.candidate_count"] = payload.get("candidate_count")
        if "source_count" in payload:
            attrs["rag.source_count"] = payload.get("source_count")
        if "support_score" in payload:
            attrs["eval.groundedness_score"] = payload.get("support_score")
        if "warnings" in payload:
            attrs["guardrail.warning_count"] = len(payload.get("warnings") or [])
        if "filters" in payload:
            attrs["rag.filters"] = payload.get("filters")
        if "trace_id" in payload:
            attrs["linked.trace_id"] = payload.get("trace_id")
        return attrs

    def _span_id(self, run_id: str, index: int) -> str:
        digest = hashlib.sha1(f"{run_id}:{index}".encode("utf-8")).hexdigest()
        return digest[:8]

    def _title(self, value: str) -> str:
        return value.replace("_", " ").replace("-", " ").title()
