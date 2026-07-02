from src.retrieval.metrics import retrieval_metrics


def test_retrieval_metrics_expected_source_hit():
    sources = [{"source_id": "eu_ai_act_2024"}, {"source_id": "gdpr_2016_679"}]
    metrics = retrieval_metrics(sources, ["gdpr_2016_679"], k=2)
    assert metrics["source_hit"] == 1.0
    assert metrics["recall_at_k"] == 1.0
    assert metrics["mrr"] == 0.5


def test_retrieval_metrics_no_expected_sources_is_perfect():
    metrics = retrieval_metrics([], [], k=5)
    assert metrics["precision_at_k"] == 1.0
    assert metrics["recall_at_k"] == 1.0
