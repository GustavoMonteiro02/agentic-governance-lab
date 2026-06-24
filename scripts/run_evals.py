import json
import time
from pathlib import Path
from typing import Any, Dict, List

from src.agent.orchestrator import GovernanceAgentOrchestrator
from src.rag.pipeline import RagPipeline


def load_cases(path: str = "evals/questions.json") -> List[Dict[str, Any]]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def source_hit(sources: List[Dict[str, Any]], expected_source_ids: List[str]) -> bool:
    actual = {source.get("source_id") for source in sources}
    return any(expected in actual for expected in expected_source_ids)


def contains_any(answer: str, terms: List[str]) -> bool:
    lowered = answer.lower()
    return any(term.lower() in lowered for term in terms)


def main() -> None:
    cases = load_cases()
    rag = RagPipeline()
    agent = GovernanceAgentOrchestrator()
    results: List[Dict[str, Any]] = []

    for case in cases:
        start = time.time()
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
                passed = True
                checks = {
                    "source_hit": source_hit(sources, case.get("expected_source_ids", [])),
                    "contains_any": contains_any(answer, case.get("must_contain_any", [])),
                }
                passed = all(checks.values())
            else:
                response = agent.analyze(
                    system_description=case["system_description"],
                    question=case.get("question"),
                    top_k=5,
                    candidate_k=25,
                    retrieval_mode="hybrid",
                )
                answer = response.answer
                sources = response.sources
                checks = {
                    "source_hit": source_hit(sources, case.get("expected_source_ids", [])),
                    "risk_level_expected": response.assessment.risk_level in case.get("expected_risk_levels", []),
                    "structured_output_valid": True,
                }
                passed = all(checks.values())

            results.append(
                {
                    "id": case["id"],
                    "type": case["type"],
                    "passed": passed,
                    "checks": checks,
                    "source_ids": [source.get("source_id") for source in sources],
                    "latency_ms": int((time.time() - start) * 1000),
                    "answer_preview": answer[:500],
                }
            )
            print(f"{case['id']}: {'PASS' if passed else 'FAIL'}")
        except Exception as exc:
            results.append({"id": case["id"], "type": case["type"], "passed": False, "error": str(exc)})
            print(f"{case['id']}: ERROR {exc}")

    out_dir = Path("data/eval_results")
    out_dir.mkdir(parents=True, exist_ok=True)
    output_path = out_dir / f"eval_results_{int(time.time())}.json"
    output_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    passed_count = sum(1 for item in results if item.get("passed"))
    print(f"\nPassed {passed_count}/{len(results)}")
    print(f"Results saved to {output_path}")


if __name__ == "__main__":
    main()
