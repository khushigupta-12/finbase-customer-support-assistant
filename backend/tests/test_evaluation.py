from app.evaluation.evaluate import compute_metrics, is_abstention


def test_abstention_detection():
    assert is_abstention("I couldn’t find that information in the available FinBase documents.")
    assert not is_abstention("The listed fee is stated in the source.")


def test_metrics_calculation():
    rows = [
        {"expected_source": "sample_1.pdf", "relevant_retrieved": True, "reciprocal_rank": 0.5, "citation_correct": True, "abstained": False},
        {"expected_source": "sample_2.pdf", "relevant_retrieved": False, "reciprocal_rank": 0.0, "citation_correct": False, "abstained": False},
        {"expected_source": None, "relevant_retrieved": False, "reciprocal_rank": 0.0, "citation_correct": False, "abstained": True},
    ]
    metrics = compute_metrics(rows, k=2)
    assert metrics["precision_at_k"] == 1 / 6
    assert metrics["recall_at_k"] == 0.5
    assert metrics["mrr"] == 0.25
    assert metrics["citation_accuracy"] == 0.5
    assert metrics["abstention_rate"] == 1.0
