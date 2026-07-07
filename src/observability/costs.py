import os
from typing import Any, Dict, List, Optional


class CostTracker:
    """Lightweight token/cost estimator over saved traces.

    Provider APIs do not always return token usage in the same shape. For this
    portfolio project we use a transparent estimate: 1 token ~= 4 characters.
    Prices are configurable via env vars and recorded as estimates, not billing.
    """

    def __init__(self, trace_logger: Any) -> None:
        self.trace_logger = trace_logger
        self.input_per_1m = float(os.getenv("COST_INPUT_PER_1M", "0.10"))
        self.output_per_1m = float(os.getenv("COST_OUTPUT_PER_1M", "0.40"))
        self.embedding_per_1m = float(os.getenv("COST_EMBEDDING_PER_1M", "0.10"))

    def summarize(self, limit: int = 200, run_type: str = "") -> Dict[str, Any]:
        traces = self.trace_logger.list_traces(limit=limit)
        rows: List[Dict[str, Any]] = []
        for trace in traces:
            if run_type and trace.get("run_type") != run_type:
                continue
            rows.append(self.estimate_trace(trace))
        totals = {
            "runs": len(rows),
            "estimated_input_tokens": sum(r["estimated_input_tokens"] for r in rows),
            "estimated_output_tokens": sum(r["estimated_output_tokens"] for r in rows),
            "estimated_embedding_tokens": sum(r["estimated_embedding_tokens"] for r in rows),
            "estimated_cost_usd": round(sum(r["estimated_cost_usd"] for r in rows), 6),
        }
        totals["pricing"] = {
            "input_per_1m": self.input_per_1m,
            "output_per_1m": self.output_per_1m,
            "embedding_per_1m": self.embedding_per_1m,
            "note": "Estimated from trace text length; not provider billing data.",
        }
        return {"summary": totals, "runs": rows[:50]}

    def estimate_trace(self, trace: Dict[str, Any]) -> Dict[str, Any]:
        input_text = self._stringify(trace.get("inputs") or {})
        output_text = self._stringify(trace.get("output") or {})
        event_text = self._stringify(trace.get("events") or [])
        input_tokens = self._tokens(input_text)
        output_tokens = self._tokens(output_text)
        embedding_tokens = self._tokens(event_text) if "retrieval" in event_text.lower() or "embedding" in event_text.lower() else 0
        cost = (input_tokens / 1_000_000 * self.input_per_1m) + (output_tokens / 1_000_000 * self.output_per_1m) + (embedding_tokens / 1_000_000 * self.embedding_per_1m)
        return {
            "run_id": trace.get("run_id"),
            "run_type": trace.get("run_type"),
            "status": trace.get("status"),
            "duration_ms": trace.get("duration_ms"),
            "estimated_input_tokens": input_tokens,
            "estimated_output_tokens": output_tokens,
            "estimated_embedding_tokens": embedding_tokens,
            "estimated_cost_usd": round(cost, 6),
        }

    def _tokens(self, text: str) -> int:
        return max(0, int(len(text or "") / 4))

    def _stringify(self, value: Any) -> str:
        try:
            import json
            return json.dumps(value, ensure_ascii=False, default=str)
        except Exception:
            return str(value)
