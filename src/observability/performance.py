from typing import Any, Dict, List, Optional, Set

from src.observability.tracing import TraceLogger


class PerformanceAnalytics:
    """Aggregates local traces into a performance/cost dashboard."""

    def __init__(self, trace_logger: TraceLogger) -> None:
        self.trace_logger = trace_logger

    def summary(self, limit: int = 200, trace_ids: Optional[Set[str]] = None, scope_label: str = "All project traces") -> Dict[str, Any]:
        traces = self.trace_logger.list_traces(limit=limit)
        if trace_ids is not None:
            traces = [trace for trace in traces if trace.get("run_id") in trace_ids]
        completed = [trace for trace in traces if isinstance(trace.get("duration_ms"), int)]
        by_type: Dict[str, Dict[str, Any]] = {}
        for trace in completed:
            run_type = str(trace.get("run_type") or "unknown")
            bucket = by_type.setdefault(run_type, {"count": 0, "total_duration_ms": 0, "max_duration_ms": 0, "avg_duration_ms": 0})
            duration = int(trace.get("duration_ms") or 0)
            bucket["count"] += 1
            bucket["total_duration_ms"] += duration
            bucket["max_duration_ms"] = max(bucket["max_duration_ms"], duration)
        for bucket in by_type.values():
            if bucket["count"]:
                bucket["avg_duration_ms"] = round(bucket["total_duration_ms"] / bucket["count"], 1)
        slowest = sorted(completed, key=lambda item: int(item.get("duration_ms") or 0), reverse=True)[:10]
        total_duration = sum(int(trace.get("duration_ms") or 0) for trace in completed)
        return {
            "trace_count": len(traces),
            "completed_count": len(completed),
            "avg_duration_ms": round(total_duration / len(completed), 1) if completed else 0,
            "by_type": by_type,
            "slowest_runs": slowest,
            "scope_label": scope_label,
            "scope_trace_ids": len(trace_ids) if trace_ids is not None else None,
            "note": "Token/cost values are intentionally estimates until provider usage metadata is wired in.",
        }
