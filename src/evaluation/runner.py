import csv
import io
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

from src.agent.orchestrator import GovernanceAgentOrchestrator
from src.rag.pipeline import RagPipeline
from src.retrieval.metrics import retrieval_metrics


BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_CASES_PATH = BASE_DIR / "evals" / "questions.json"
RESULTS_DIR = BASE_DIR / "data" / "eval_results"


def load_cases(path: Optional[str] = None) -> List[Dict[str, Any]]:
    cases_path = Path(path) if path else DEFAULT_CASES_PATH
    return json.loads(cases_path.read_text(encoding="utf-8"))


def source_hit(sources: List[Dict[str, Any]], expected_source_ids: List[str]) -> bool:
    if not expected_source_ids:
        return True
    actual = {source.get("source_id") for source in sources}
    return any(expected in actual for expected in expected_source_ids)


def contains_any(answer: str, terms: List[str]) -> bool:
    if not terms:
        return True
    lowered = answer.lower()
    return any(term.lower() in lowered for term in terms)


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def build_case_result(
    case: Dict[str, Any],
    passed: bool,
    checks: Dict[str, bool],
    sources: List[Dict[str, Any]],
    answer: str,
    started_at: float,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    result = {
        "id": case["id"],
        "type": case["type"],
        "passed": passed,
        "checks": checks,
        "expected_source_ids": case.get("expected_source_ids", []),
        "source_ids": [source.get("source_id") for source in sources],
        "source_labels": [source.get("label") for source in sources],
        "latency_ms": int((time.time() - started_at) * 1000),
        "answer_preview": answer[:700],
    }
    if extra:
        result.update(extra)
    return result


def evaluate_case(
    case: Dict[str, Any],
    rag: Optional[RagPipeline] = None,
    agent: Optional[GovernanceAgentOrchestrator] = None,
) -> Dict[str, Any]:
    rag = rag or RagPipeline()
    agent = agent or GovernanceAgentOrchestrator()
    started_at = time.time()

    try:
        if case["type"] == "rag":
            result = rag.answer(
                question=case["question"],
                top_k=5,
                candidate_k=25,
                retrieval_mode="hybrid",
                metadata_filters=case.get("filters") or {},
                use_reranker=True,
            )
            answer = result["answer"]
            sources = result["sources"]
            checks = {
                "source_hit": source_hit(sources, case.get("expected_source_ids", [])),
                "contains_any_expected_term": contains_any(answer, case.get("must_contain_any", [])),
                "has_sources": len(sources) > 0,
            }
            passed = all(checks.values())
            extra = {
                "question": case.get("question", ""),
                "retrieval_strategy": result.get("retrieval_strategy", {}),
                "guardrails": result.get("guardrails", {}),
                "retrieval_metrics": retrieval_metrics(sources, case.get("expected_source_ids", []), k=5),
            }
            return build_case_result(case, passed, checks, sources, answer, started_at, extra)

        response = agent.analyze(
            system_description=case["system_description"],
            question=case.get("question"),
            top_k=5,
            candidate_k=25,
            retrieval_mode="hybrid",
        )
        answer = response.answer
        sources = response.sources
        expected_risk_levels = case.get("expected_risk_levels", [])
        checks = {
            "source_hit": source_hit(sources, case.get("expected_source_ids", [])),
            "risk_level_expected": response.assessment.risk_level in expected_risk_levels if expected_risk_levels else True,
            "structured_output_valid": True,
            "has_sources": len(sources) > 0,
        }
        passed = all(checks.values())
        extra = {
            "question": case.get("question", ""),
            "system_description_preview": case.get("system_description", "")[:300],
            "risk_level": response.assessment.risk_level,
            "confidence": safe_float(response.assessment.confidence),
            "human_review_required": bool(response.human_review.required),
            "trace_id": response.trace_id,
            "retrieval_metrics": retrieval_metrics(sources, case.get("expected_source_ids", []), k=5),
        }
        return build_case_result(case, passed, checks, sources, answer, started_at, extra)
    except Exception as exc:
        return {
            "id": case.get("id", "unknown"),
            "type": case.get("type", "unknown"),
            "passed": False,
            "checks": {},
            "error": str(exc),
            "latency_ms": int((time.time() - started_at) * 1000),
        }


def summarize_results(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(results)
    passed = sum(1 for item in results if item.get("passed"))
    failed = total - passed
    latencies = [int(item.get("latency_ms") or 0) for item in results]
    by_type: Dict[str, Dict[str, int]] = {}
    for item in results:
        case_type = str(item.get("type", "unknown"))
        by_type.setdefault(case_type, {"total": 0, "passed": 0, "failed": 0})
        by_type[case_type]["total"] += 1
        if item.get("passed"):
            by_type[case_type]["passed"] += 1
        else:
            by_type[case_type]["failed"] += 1
    metric_values: Dict[str, List[float]] = {"precision_at_k": [], "recall_at_k": [], "mrr": [], "ndcg_at_k": [], "source_hit": []}
    for item in results:
        metrics = item.get("retrieval_metrics", {}) or {}
        for key in metric_values:
            if key in metrics:
                try:
                    metric_values[key].append(float(metrics[key]))
                except Exception:
                    pass
    retrieval_summary = {key: round(sum(values) / len(values), 4) if values else None for key, values in metric_values.items()}
    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "pass_rate": round(passed / total, 4) if total else 0.0,
        "avg_latency_ms": int(sum(latencies) / len(latencies)) if latencies else 0,
        "max_latency_ms": max(latencies) if latencies else 0,
        "by_type": by_type,
        "retrieval": retrieval_summary,
    }


def run_evaluation(
    case_ids: Optional[List[str]] = None,
    cases_path: Optional[str] = None,
    save: bool = True,
) -> Dict[str, Any]:
    all_cases = load_cases(cases_path)
    selected = set(case_ids or [])
    cases = [case for case in all_cases if not selected or case.get("id") in selected]

    run_id = "eval_{}_{}".format(int(time.time()), uuid4().hex[:8])
    started_at = time.time()
    rag = RagPipeline()
    agent = GovernanceAgentOrchestrator()
    results: List[Dict[str, Any]] = []

    for case in cases:
        results.append(evaluate_case(case, rag=rag, agent=agent))

    completed_at = time.time()
    payload = {
        "run_id": run_id,
        "run_type": "evaluation",
        "started_at": started_at,
        "completed_at": completed_at,
        "duration_ms": int((completed_at - started_at) * 1000),
        "selected_case_ids": case_ids or [],
        "summary": summarize_results(results),
        "results": results,
    }

    if save:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        (RESULTS_DIR / f"{run_id}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return payload


def list_evaluation_runs(limit: int = 50) -> List[Dict[str, Any]]:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    runs = []
    for path in sorted(RESULTS_DIR.glob("*.json"), reverse=True):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            runs.append(
                {
                    "run_id": data.get("run_id", path.stem),
                    "started_at": data.get("started_at"),
                    "completed_at": data.get("completed_at"),
                    "duration_ms": data.get("duration_ms"),
                    "summary": data.get("summary", {}),
                }
            )
        except Exception:
            continue
        if len(runs) >= limit:
            break
    return runs


def get_evaluation_run(run_id: str) -> Optional[Dict[str, Any]]:
    path = RESULTS_DIR / f"{run_id}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def export_evaluation_run(run_id: str, file_format: str) -> Tuple[str, str, str]:
    data = get_evaluation_run(run_id)
    if data is None:
        raise FileNotFoundError(run_id)

    normalized = file_format.lower().strip()
    if normalized == "json":
        return json.dumps(data, ensure_ascii=False, indent=2), "application/json", f"{run_id}.json"

    if normalized == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=[
                "run_id",
                "case_id",
                "type",
                "passed",
                "latency_ms",
                "checks",
                "expected_source_ids",
                "source_ids",
                "risk_level",
                "confidence",
                "error",
                "answer_preview",
            ],
        )
        writer.writeheader()
        for item in data.get("results", []):
            writer.writerow(
                {
                    "run_id": run_id,
                    "case_id": item.get("id"),
                    "type": item.get("type"),
                    "passed": item.get("passed"),
                    "latency_ms": item.get("latency_ms"),
                    "checks": json.dumps(item.get("checks", {}), ensure_ascii=False),
                    "expected_source_ids": ",".join(item.get("expected_source_ids", [])),
                    "source_ids": ",".join([str(value) for value in item.get("source_ids", []) if value]),
                    "risk_level": item.get("risk_level", ""),
                    "confidence": item.get("confidence", ""),
                    "error": item.get("error", ""),
                    "answer_preview": item.get("answer_preview", ""),
                }
            )
        return output.getvalue(), "text/csv", f"{run_id}.csv"

    if normalized in ("md", "markdown"):
        summary = data.get("summary", {})
        lines = [
            f"# Evaluation Report: `{run_id}`",
            "",
            "## Summary",
            "",
            f"- Total cases: {summary.get('total', 0)}",
            f"- Passed: {summary.get('passed', 0)}",
            f"- Failed: {summary.get('failed', 0)}",
            f"- Pass rate: {round(float(summary.get('pass_rate', 0)) * 100, 2)}%",
            f"- Average latency: {summary.get('avg_latency_ms', 0)} ms",
            "",
            "## Cases",
            "",
            "| Case | Type | Result | Latency | Checks | Sources |",
            "|---|---:|---:|---:|---|---|",
        ]
        for item in data.get("results", []):
            checks = ", ".join([f"{k}={v}" for k, v in item.get("checks", {}).items()])
            sources = ", ".join([str(value) for value in item.get("source_ids", []) if value])
            result = "PASS" if item.get("passed") else "FAIL"
            lines.append(
                f"| `{item.get('id')}` | {item.get('type')} | {result} | {item.get('latency_ms')} ms | {checks} | {sources} |"
            )
        return "\n".join(lines), "text/markdown", f"{run_id}.md"

    raise ValueError("Unsupported export format. Use json, csv or md.")
