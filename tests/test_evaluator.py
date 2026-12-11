"""Unit tests for the disagreement dataset and comparison evaluator."""

import json
from pathlib import Path
import unittest

from sp04_semantic_consensus.evaluator import (
    evaluate_cases,
    format_comparison_json,
    format_comparison_markdown,
    load_disagreement_cases,
)

DATASET_PATH = Path(__file__).resolve().parent.parent / "data" / "disagreement_cases.json"


class TestDisagreementEvaluator(unittest.TestCase):
    def test_load_and_evaluate_disagreement_cases(self) -> None:
        cases = load_disagreement_cases(DATASET_PATH)
        self.assertGreaterEqual(len(cases), 5)

        hard_metrics, semantic_metrics = evaluate_cases(cases, seed=42)

        self.assertEqual(hard_metrics.total_cases, len(cases))
        self.assertEqual(hard_metrics.resolved_cases, 0)
        self.assertGreater(semantic_metrics.resolved_cases, hard_metrics.resolved_cases)
        self.assertGreater(semantic_metrics.accuracy, hard_metrics.accuracy)

    def test_evaluation_is_deterministic_across_runs(self) -> None:
        cases = load_disagreement_cases(DATASET_PATH)
        _, first = evaluate_cases(cases, seed=99)
        _, second = evaluate_cases(cases, seed=99)

        self.assertEqual(first, second)

    def test_format_comparison_markdown_contains_both_strategies(self) -> None:
        cases = load_disagreement_cases(DATASET_PATH)
        hard_metrics, semantic_metrics = evaluate_cases(cases, seed=42)

        table = format_comparison_markdown([hard_metrics, semantic_metrics])

        self.assertIn("Hard Vote (baseline)", table)
        self.assertIn("Hard Vote + SP04 Tie-breaker", table)
        self.assertIn("| Strategy |", table)

    def test_format_comparison_json_contains_metrics(self) -> None:
        cases = load_disagreement_cases(DATASET_PATH)
        hard_metrics, semantic_metrics = evaluate_cases(cases, seed=42)

        payload = json.loads(format_comparison_json([hard_metrics, semantic_metrics], seed=42))

        self.assertEqual(payload["seed"], 42)
        self.assertEqual(len(payload["results"]), 2)
        self.assertEqual(payload["results"][1]["accuracy"], 1.0)


if __name__ == "__main__":
    unittest.main()
