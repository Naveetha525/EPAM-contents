"""
Tests for the RAG evaluation module.
"""

import pytest
from unittest.mock import MagicMock, patch
from langchain_core.documents import Document
from src.evaluation import (
    compute_precision_recall,
    print_evaluation_report,
    EvalResult,
    EVAL_DATASET,
)


class TestComputePrecisionRecall:
    def _make_docs(self, texts):
        return [Document(page_content=t) for t in texts]

    def test_perfect_recall(self):
        docs = self._make_docs([
            "SmartPark is open Monday to Friday 6:00 AM to 11:00 PM",
            "Saturday hours are 6:00 AM to Midnight",
        ])
        keywords = ["monday", "friday", "6:00"]
        result = compute_precision_recall(docs, keywords)
        assert result["recall"] == 1.0

    def test_zero_recall(self):
        docs = self._make_docs(["Completely unrelated text about weather"])
        keywords = ["monday", "friday", "6:00"]
        result = compute_precision_recall(docs, keywords)
        assert result["recall"] == 0.0

    def test_partial_recall(self):
        docs = self._make_docs(["SmartPark is open on monday"])
        keywords = ["monday", "friday", "6:00"]
        result = compute_precision_recall(docs, keywords)
        assert 0 < result["recall"] < 1.0

    def test_precision_all_relevant(self):
        docs = self._make_docs([
            "Hourly rate is INR 210 for standard vehicles",
            "Standard parking zone A and B",
        ])
        keywords = ["210", "standard"]
        result = compute_precision_recall(docs, keywords)
        assert result["precision"] == 1.0

    def test_empty_docs(self):
        result = compute_precision_recall([], ["keyword"])
        assert result["precision"] == 0.0
        assert result["recall"] == 0.0

    def test_empty_keywords(self):
        docs = self._make_docs(["some text"])
        result = compute_precision_recall(docs, [])
        assert result["recall"] == 0.0

    def test_case_insensitive_matching(self):
        docs = self._make_docs(["ZONE A has STANDARD vehicles"])
        keywords = ["zone a", "standard"]
        result = compute_precision_recall(docs, keywords)
        assert result["recall"] == 1.0


class TestEvalResult:
    def test_eval_result_creation(self):
        result = EvalResult(
            query="test query",
            retrieved_docs=["doc1", "doc2"],
            expected_keywords=["keyword1"],
            precision_at_k=0.8,
            recall_at_k=0.9,
            latency_ms=150.0,
            relevant_count=1,
            retrieved_count=2,
        )
        assert result.query == "test query"
        assert result.precision_at_k == 0.8
        assert result.recall_at_k == 0.9
        assert result.latency_ms == 150.0


class TestPrintEvaluationReport:
    def _make_results(self):
        return [
            EvalResult(
                query="What are the hours?",
                retrieved_docs=["doc1"],
                expected_keywords=["monday"],
                precision_at_k=0.75,
                recall_at_k=0.80,
                latency_ms=120.0,
                relevant_count=1,
                retrieved_count=1,
            ),
            EvalResult(
                query="What is the price?",
                retrieved_docs=["doc2"],
                expected_keywords=["2.50"],
                precision_at_k=1.0,
                recall_at_k=1.0,
                latency_ms=90.0,
                relevant_count=1,
                retrieved_count=1,
            ),
        ]

    def test_report_contains_summary(self):
        results = self._make_results()
        report = print_evaluation_report(results)
        assert "SUMMARY" in report
        assert "Average Precision" in report
        assert "Average Recall" in report
        assert "Average Latency" in report

    def test_report_contains_all_queries(self):
        results = self._make_results()
        report = print_evaluation_report(results)
        assert "What are the hours?" in report
        assert "What is the price?" in report

    def test_report_correct_average_latency(self):
        results = self._make_results()
        report = print_evaluation_report(results)
        # Average latency should be (120 + 90) / 2 = 105.0
        assert "105.0ms" in report

    def test_eval_dataset_not_empty(self):
        assert len(EVAL_DATASET) > 0
        for item in EVAL_DATASET:
            assert "query" in item
            assert "keywords" in item
            assert len(item["keywords"]) > 0


class TestRunEvaluation:
    def test_run_evaluation_with_mock_retriever(self):
        from src.evaluation import run_evaluation
        mock_retriever = MagicMock()
        mock_retriever.invoke.return_value = [
            Document(page_content="SmartPark is open Monday to Friday 6:00 AM to 11:00 PM"),
            Document(page_content="Hourly rate is INR 210 per hour for standard vehicles"),
        ]
        results = run_evaluation(mock_retriever)
        assert len(results) == len(EVAL_DATASET)
        for r in results:
            assert isinstance(r, EvalResult)
            assert r.latency_ms >= 0
            assert 0.0 <= r.precision_at_k <= 1.0
            assert 0.0 <= r.recall_at_k <= 1.0
