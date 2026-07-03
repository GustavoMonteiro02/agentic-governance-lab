import uuid
from datetime import datetime
from pathlib import Path
import json
from typing import Any, Dict, List, Optional

from src.grounding.groundedness import GroundednessChecker
from src.rag.pipeline import RagPipeline
from src.rag.vector_store import MetadataFilters

EXPERIMENT_DIR = Path("data/experiments")
EXPERIMENT_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_CONFIGS = [
    {"name": "hybrid_reranker_on", "retrieval_mode": "hybrid", "use_reranker": True, "top_k": 5, "candidate_k": 30},
    {"name": "hybrid_reranker_off", "retrieval_mode": "hybrid", "use_reranker": False, "top_k": 5, "candidate_k": 30},
    {"name": "vector_only", "retrieval_mode": "vector", "use_reranker": False, "top_k": 5, "candidate_k": 30},
]


class ExperimentLab:
    def __init__(self, rag_pipeline: Optional[RagPipeline] = None) -> None:
        self.rag_pipeline = rag_pipeline or RagPipeline()
        self.grounding = GroundednessChecker()

    def run(self, question: str, expected_source_ids: Optional[List[str]] = None, filters: Optional[MetadataFilters] = None, configs: Optional[List[Dict[str, Any]]] = None, generate_answers: bool = True) -> Dict[str, Any]:
        run_id = str(uuid.uuid4())
        configs = configs or DEFAULT_CONFIGS
        expected_source_ids = expected_source_ids or []
        results: List[Dict[str, Any]] = []
        for config in configs:
            started = datetime.utcnow()
            if generate_answers:
                answer_result = self.rag_pipeline.answer(
                    question=question,
                    top_k=int(config.get("top_k", 5)),
                    candidate_k=int(config.get("candidate_k", 30)),
                    retrieval_mode=str(config.get("retrieval_mode", "hybrid")),
                    use_reranker=bool(config.get("use_reranker", True)),
                    metadata_filters=filters,
                )
                answer = answer_result.get("answer", "")
                sources = answer_result.get("sources", [])
                strategy = answer_result.get("retrieval_strategy", {})
                grounding = self.grounding.check(answer, sources)
            else:
                retrieved = self.rag_pipeline.retrieve(
                    question=question,
                    top_k=int(config.get("top_k", 5)),
                    candidate_k=int(config.get("candidate_k", 30)),
                    retrieval_mode=str(config.get("retrieval_mode", "hybrid")),
                    use_reranker=bool(config.get("use_reranker", True)),
                    metadata_filters=filters,
                )
                answer = ""
                sources = retrieved.get("sources", [])
                strategy = retrieved.get("retrieval_strategy", {})
                grounding = {}
            elapsed_ms = int((datetime.utcnow() - started).total_seconds() * 1000)
            source_ids = [source.get("source_id") for source in sources]
            expected_hits = [sid for sid in expected_source_ids if sid in source_ids]
            results.append({
                "name": config.get("name"),
                "config": config,
                "latency_ms": elapsed_ms,
                "source_count": len(sources),
                "source_ids": source_ids,
                "expected_source_hits": expected_hits,
                "source_hit_rate": round(len(expected_hits) / max(1, len(expected_source_ids)), 3) if expected_source_ids else None,
                "grounding_support_score": grounding.get("support_score"),
                "warnings": grounding.get("warnings", []),
                "answer_preview": answer[:800],
                "sources": sources,
                "retrieval_strategy": strategy,
            })
        winner = self._choose_winner(results)
        payload = {
            "experiment_id": run_id,
            "created_at": datetime.utcnow().isoformat(timespec="seconds"),
            "question": question,
            "expected_source_ids": expected_source_ids,
            "filters": filters or {},
            "winner": winner,
            "results": results,
        }
        (EXPERIMENT_DIR / f"{run_id}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return payload

    def list_runs(self, limit: int = 30) -> List[Dict[str, Any]]:
        runs = []
        for path in sorted(EXPERIMENT_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            data = json.loads(path.read_text(encoding="utf-8"))
            runs.append({
                "experiment_id": data.get("experiment_id"),
                "created_at": data.get("created_at"),
                "question": data.get("question"),
                "winner": data.get("winner"),
                "result_count": len(data.get("results", [])),
            })
            if len(runs) >= limit:
                break
        return runs

    def get_run(self, experiment_id: str) -> Optional[Dict[str, Any]]:
        path = EXPERIMENT_DIR / f"{experiment_id}.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def _choose_winner(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        def score(item: Dict[str, Any]) -> float:
            hit = item.get("source_hit_rate")
            support = item.get("grounding_support_score")
            source_score = len(item.get("source_ids") or []) / 10
            latency_penalty = min(0.2, (item.get("latency_ms") or 0) / 100000)
            return (hit if hit is not None else 0.5) * 0.4 + (support if support is not None else 0.5) * 0.4 + source_score * 0.2 - latency_penalty
        if not results:
            return {}
        best = max(results, key=score)
        return {"name": best.get("name"), "score": round(score(best), 3), "reason": "Best weighted blend of source hits, groundedness and latency."}
