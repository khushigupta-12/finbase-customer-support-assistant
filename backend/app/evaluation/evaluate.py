"""Run the RAG evaluation suite: python -m app.evaluation.evaluate"""
import json
import time
from pathlib import Path

from app.config import get_settings
from app.llm_service import ABSTENTION, LLMService
from app.retriever import Retriever
from app.vector_store import VectorStore

HERE = Path(__file__).resolve().parent
QUESTIONS_PATH = HERE / "test_questions.json"
RESULTS_PATH = HERE / "evaluation_results.json"


def is_abstention(answer: str) -> bool:
    normalized = answer.casefold()
    return any(marker in normalized for marker in (
        "couldn’t find", "couldn't find", "do not provide", "does not provide",
        "not available in the", "not stated in the", "i don't have enough information",
    ))


def compute_metrics(rows: list[dict], k: int = 4) -> dict:
    total = len(rows)
    answerable = [row for row in rows if row["expected_source"]]
    unanswerable = [row for row in rows if not row["expected_source"]]
    relevant_count = sum(row["relevant_retrieved"] for row in answerable)
    reciprocal_ranks = [row["reciprocal_rank"] for row in answerable]
    citation_hits = sum(row["citation_correct"] for row in answerable)
    correct_abstentions = sum(row["abstained"] for row in unanswerable)
    return {
        "questions": total,
        "precision_at_k": relevant_count / (k * total) if total else 0.0,
        "recall_at_k": relevant_count / len(answerable) if answerable else 0.0,
        "mrr": sum(reciprocal_ranks) / len(answerable) if answerable else 0.0,
        "citation_accuracy": citation_hits / len(answerable) if answerable else 0.0,
        "abstention_rate": correct_abstentions / len(unanswerable) if unanswerable else 0.0,
    }


def run_evaluation() -> dict:
    settings = get_settings()
    cases = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    store = VectorStore(settings.vector_store_path, settings.embedding_model)
    indexed_count = store.ensure_indexed(settings.data_path)
    if indexed_count == 0:
        raise RuntimeError(f"No PDF content indexed. Place sample_1.pdf through sample_6.pdf in {settings.data_path} and rerun.")
    retriever = Retriever(store, settings.retrieval_top_k, settings.retrieval_max_distance)
    llm = LLMService(settings.gemini_api_key, settings.gemini_model, settings.conversation_turns)
    rows = []
    for case in cases:
        matches = retriever.retrieve(case["question"])
        answer = llm.answer(case["question"], matches, []) if matches else ABSTENTION
        if matches:
            time.sleep(5)
        expected_source = case["expected_source"]
        ranks = [index for index, item in enumerate(matches, start=1) if item["metadata"].get("source") == expected_source]
        cited_sources = {item["metadata"].get("source") for item in matches}
        answer_lower = answer.casefold()
        rows.append({
            "id": case["id"],
            "type": case["type"],
            "question": case["question"],
            "expected_answer": case["expected_answer"],
            "expected_source": expected_source,
            "retrieved_sources": [item["metadata"].get("source") for item in matches],
            "citation_correct": expected_source in cited_sources if expected_source else False,
            "relevant_retrieved": bool(ranks),
            "reciprocal_rank": 1 / ranks[0] if ranks else 0.0,
            "abstained": is_abstention(answer),
            "expected_keywords_found": [word for word in case["expected_keywords"] if word.casefold() in answer_lower],
            "answer": answer,
        })
    metrics = compute_metrics(rows, settings.retrieval_top_k)
    result = {
        "metrics_definition": {
            "precision_at_k": "Expected-source retrieved count divided by K times all cases.",
            "recall_at_k": "Answerable cases with expected source retrieved divided by answerable cases.",
            "mrr": "Mean reciprocal rank of the expected source over answerable cases.",
            "citation_accuracy": "Answerable cases whose retrieved source includes expected_source divided by answerable cases.",
            "abstention_rate": "Unanswerable cases where the assistant abstained divided by unanswerable cases.",
        },
        "metrics": metrics,
        "results": rows,
    }
    RESULTS_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print("| Metric | Score |\n|---|---:|")
    for metric, value in metrics.items():
        if metric != "questions":
            print(f"| {metric.replace('_', ' ').title()} | {value:.3f} |")
    print(f"\nSaved detailed results to {RESULTS_PATH}")
    return result


if __name__ == "__main__":
    run_evaluation()
