from typing import Any, Dict, List, Optional


class OTelTraceAdapter:
    """Converts local trace events into OpenTelemetry-style spans.

    This is vendor-neutral and intentionally lightweight. It teaches the same
    concepts used in production observability: trace_id, span_id, parent span,
    attributes, duration, and span kind.
    """

    def __init__(self, trace_logger: Any) -> None:
        self.trace_logger = trace_logger

    def trace_spans(self, run_id: str) -> Optional[Dict[str, Any]]:
        trace = self.trace_logger.get_trace(run_id)
        if trace is None:
            return None
        started = float(trace.get("started_at") or 0)
        events = trace.get("events") or []
        spans: List[Dict[str, Any]] = []
        previous_timestamp = started
        for index, event in enumerate(events, start=1):
            ts = float(event.get("timestamp") or previous_timestamp)
            next_ts = float(events[index].get("timestamp")) if index < len(events) else float(trace.get("ended_at") or ts)
            duration_ms = max(0, int((next_ts - ts) * 1000))
            name = str(event.get("name") or "event")
            payload = event.get("payload") or {}
            spans.append({
                "trace_id": run_id,
                "span_id": f"{index:04d}",
                "parent_span_id": "0000",
                "name": name,
                "display_name": event.get("label") or name.replace("_", " ").title(),
                "kind": self._kind(name),
                "status": self._status(name, payload),
                "started_at": ts,
                "started_at_iso": event.get("timestamp_iso"),
                "duration_ms": duration_ms,
                "attributes": self._attributes(name, payload),
            })
        return {
            "trace_id": run_id,
            "run_type": trace.get("run_type"),
            "status": trace.get("status"),
            "duration_ms": trace.get("duration_ms"),
            "span_count": len(spans),
            "spans": spans,
        }

    def summary(self, limit: int = 100) -> Dict[str, Any]:
        traces = self.trace_logger.list_traces(limit=limit)
        span_type_counts: Dict[str, int] = {}
        total_spans = 0
        for trace in traces:
            detail = self.trace_spans(str(trace.get("run_id")))
            if not detail:
                continue
            for span in detail.get("spans", []):
                total_spans += 1
                kind = span.get("kind") or "internal"
                span_type_counts[kind] = span_type_counts.get(kind, 0) + 1
        return {"trace_count": len(traces), "span_count": total_spans, "span_type_counts": span_type_counts}

    def _kind(self, name: str) -> str:
        lowered = name.lower()
        if "retrieval" in lowered or "qdrant" in lowered:
            return "vector_db"
        if "llm" in lowered or "generation" in lowered or "assessment" in lowered:
            return "llm"
        if "tool" in lowered:
            return "tool"
        if "guardrail" in lowered:
            return "guardrail"
        if "human" in lowered or "review" in lowered:
            return "human_in_the_loop"
        if "ground" in lowered or "eval" in lowered:
            return "evaluation"
        return "internal"

    def _status(self, name: str, payload: Dict[str, Any]) -> str:
        if payload.get("blocked") or payload.get("error"):
            return "error"
        if payload.get("warnings") or payload.get("requires_human_review"):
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
        return attrs
