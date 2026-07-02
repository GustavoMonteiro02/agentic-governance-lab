import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict

from src.evaluation.runner import run_evaluation


BASE_DIR = Path(__file__).resolve().parent.parent
BASELINE_PATH = BASE_DIR / "evals" / "baseline.json"


def load_baseline() -> Dict[str, Any]:
    if BASELINE_PATH.exists():
        return json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    return {
        "min_pass_rate": 0.80,
        "min_source_hit": 0.75,
        "min_grounded_retrieval": 0.65,
        "max_avg_latency_ms": 20000,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run AI Governance Workbench evals as a CI quality gate.")
    parser.add_argument("--cases", default="", help="Comma-separated case IDs to run")
    parser.add_argument("--save", action="store_true", help="Save the eval run under data/eval_results")
    parser.add_argument("--skip-if-no-api-key", action="store_true", help="Skip instead of failing when GEMINI_API_KEY is absent")
    args = parser.parse_args()

    if args.skip_if_no_api_key and not os.getenv("GEMINI_API_KEY"):
        print("Skipping eval gate: GEMINI_API_KEY is not configured.")
        return 0

    case_ids = [item.strip() for item in args.cases.split(",") if item.strip()] or None
    result = run_evaluation(case_ids=case_ids, save=args.save)
    summary = result.get("summary", {})
    baseline = load_baseline()
    retrieval = summary.get("retrieval", {}) or {}

    checks = {
        "pass_rate": float(summary.get("pass_rate", 0)) >= float(baseline.get("min_pass_rate", 0.8)),
        "source_hit": float(retrieval.get("source_hit") or 0) >= float(baseline.get("min_source_hit", 0.75)),
        "ndcg_at_k": float(retrieval.get("ndcg_at_k") or 0) >= float(baseline.get("min_grounded_retrieval", 0.65)),
        "avg_latency_ms": int(summary.get("avg_latency_ms", 999999)) <= int(baseline.get("max_avg_latency_ms", 20000)),
    }

    print(json.dumps({"summary": summary, "baseline": baseline, "checks": checks}, indent=2))
    if all(checks.values()):
        print("CI eval gate passed.")
        return 0
    print("CI eval gate failed.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
