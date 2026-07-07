import os
from typing import Any, Dict, List, Optional


class ReportQualityGate:
    """Deterministic report finalization gate.

    This is intentionally deterministic: finalization of governance reports is a
    compliance control, not something an LLM should decide. The gate evaluates
    measurable evidence such as citations, groundedness, review status and trace
    presence.
    """

    def __init__(self) -> None:
        self.min_groundedness = float(os.getenv("REPORT_MIN_GROUNDEDNESS", "0.70"))
        self.require_human_review = os.getenv("REPORT_REQUIRE_HUMAN_REVIEW", "true").lower() in {"1", "true", "yes", "on"}

    def evaluate(self, payload: Dict[str, Any], trace_exists: Optional[bool] = None) -> Dict[str, Any]:
        sources = payload.get("sources") or []
        grounding = payload.get("grounding") or {}
        human_review = payload.get("human_review") or {}
        checks: List[Dict[str, Any]] = []

        support_score = self._to_float(grounding.get("support_score"), default=0.0)
        unsupported_claims = int(grounding.get("unsupported_claims") or 0)
        cited_claims = int(grounding.get("cited_claims") or 0)
        total_claims = int(grounding.get("total_claims") or 0)
        review_status = str(human_review.get("status") or human_review.get("decision") or "").lower()
        trace_id = payload.get("trace_id")
        prompt_versions = payload.get("prompt_versions") or payload.get("active_prompt_versions") or {}

        checks.append(self._check("sources_present", len(sources) > 0, f"{len(sources)} source(s) attached"))
        checks.append(self._check("groundedness_threshold", support_score >= self.min_groundedness, f"support_score={support_score}, threshold={self.min_groundedness}"))
        checks.append(self._check("unsupported_claims", unsupported_claims == 0, f"unsupported_claims={unsupported_claims}"))
        checks.append(self._check("citations_present", total_claims == 0 or cited_claims > 0, f"cited_claims={cited_claims}, total_claims={total_claims}"))
        checks.append(self._check("trace_recorded", bool(trace_id), f"trace_id={trace_id or 'missing'}"))
        if trace_exists is not None:
            checks.append(self._check("trace_resolvable", trace_exists, f"trace exists={trace_exists}"))
        checks.append(self._check("prompt_versions_recorded", bool(prompt_versions), f"prompt_versions={prompt_versions or 'missing'}"))
        if self.require_human_review:
            checks.append(self._check("human_review_completed", review_status in {"approved", "finalized"}, f"review_status={review_status or 'missing'}"))

        blocking = [c for c in checks if not c["passed"]]
        return {
            "status": "pass" if not blocking else "blocked",
            "can_finalize": not blocking,
            "min_groundedness": self.min_groundedness,
            "require_human_review": self.require_human_review,
            "checks": checks,
            "blocking_checks": blocking,
        }

    def _check(self, name: str, passed: bool, detail: str) -> Dict[str, Any]:
        return {"name": name, "passed": bool(passed), "detail": detail}

    def _to_float(self, value: Any, default: float = 0.0) -> float:
        try:
            return float(value)
        except Exception:
            return default
