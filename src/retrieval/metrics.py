from typing import Any, Dict, List


def precision_at_k(actual_source_ids: List[str], expected_source_ids: List[str], k: int) -> float:
    if not expected_source_ids or k <= 0:
        return 1.0
    top = actual_source_ids[:k]
    hits = sum(1 for source_id in top if source_id in expected_source_ids)
    return hits / max(1, min(k, len(top)))


def recall_at_k(actual_source_ids: List[str], expected_source_ids: List[str], k: int) -> float:
    if not expected_source_ids:
        return 1.0
    top = set(actual_source_ids[:k])
    hits = sum(1 for source_id in expected_source_ids if source_id in top)
    return hits / max(1, len(expected_source_ids))


def reciprocal_rank(actual_source_ids: List[str], expected_source_ids: List[str]) -> float:
    if not expected_source_ids:
        return 1.0
    expected = set(expected_source_ids)
    for rank, source_id in enumerate(actual_source_ids, start=1):
        if source_id in expected:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(actual_source_ids: List[str], expected_source_ids: List[str], k: int) -> float:
    if not expected_source_ids:
        return 1.0
    expected = set(expected_source_ids)
    dcg = 0.0
    for index, source_id in enumerate(actual_source_ids[:k], start=1):
        rel = 1.0 if source_id in expected else 0.0
        if rel:
            # log2(rank+1)
            import math
            dcg += rel / math.log2(index + 1)
    ideal_hits = min(len(expected), k)
    if ideal_hits == 0:
        return 0.0
    import math
    idcg = sum(1.0 / math.log2(index + 1) for index in range(1, ideal_hits + 1))
    return dcg / idcg if idcg else 0.0


def retrieval_metrics(actual_sources: List[Dict[str, Any]], expected_source_ids: List[str], k: int = 5) -> Dict[str, float]:
    actual_ids = [str(source.get("source_id")) for source in actual_sources if source.get("source_id")]
    return {
        "precision_at_k": round(precision_at_k(actual_ids, expected_source_ids, k), 4),
        "recall_at_k": round(recall_at_k(actual_ids, expected_source_ids, k), 4),
        "mrr": round(reciprocal_rank(actual_ids, expected_source_ids), 4),
        "ndcg_at_k": round(ndcg_at_k(actual_ids, expected_source_ids, k), 4),
        "source_hit": 1.0 if any(source_id in set(expected_source_ids) for source_id in actual_ids) else 0.0 if expected_source_ids else 1.0,
    }
