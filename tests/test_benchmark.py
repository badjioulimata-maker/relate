"""Tests for agent/benchmark.py (Decoy FPR, fallback to global FPR, no Accuracy)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from agent.benchmark import format_comparison_table, run_benchmark

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestBenchmark(unittest.TestCase):
    def test_benchmark_on_example_dataset(self) -> None:
        result = run_benchmark(
            verdicts_path=REPO_ROOT / "data/example/verdicts.json",
            signals_path=REPO_ROOT / "data/example/signals.jsonl",
            ground_truth_path=REPO_ROOT / "data/example/ground_truth.json",
            thresholds_path=REPO_ROOT / "config/thresholds.json",
        )
        self.assertTrue(result["has_decoys"])
        self.assertEqual(result["multi_signal"]["tp"], 4)
        self.assertEqual(result["multi_signal"]["fp"], 0)
        self.assertEqual(result["multi_signal"]["decoy_fp"], 0)
        self.assertEqual(result["multi_signal"]["decoy_total"], 3)

        self.assertEqual(result["naive_single_signal"]["tp"], 4)
        self.assertEqual(result["naive_single_signal"]["fp"], 3)
        self.assertEqual(result["naive_single_signal"]["decoy_fp"], 3)

        table = format_comparison_table(result)
        self.assertIn("Innocent Decoys Falsely Flagged", table)
        self.assertIn("3/3 (100.0%)", table)
        self.assertIn("0/3 (0.0%)", table)
        self.assertNotIn("accuracy", table.lower())

    def test_benchmark_fallback_without_decoy_labels(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gt_path = Path(tmp) / "gt.json"
            gt_path.write_text(
                json.dumps(
                    [
                        {"account_id": "c0001", "cluster": "A", "label": "coordinated"},
                        {"account_id": "c0002", "cluster": "A", "label": "coordinated"},
                        {"account_id": "c0005", "cluster": None, "label": "organic"},
                    ]
                ),
                encoding="utf-8",
            )
            result = run_benchmark(
                verdicts_path=REPO_ROOT / "data/example/verdicts.json",
                signals_path=REPO_ROOT / "data/example/signals.jsonl",
                ground_truth_path=gt_path,
                thresholds_path=REPO_ROOT / "config/thresholds.json",
            )
            self.assertFalse(result["has_decoys"])
            table = format_comparison_table(result)
            self.assertIn("Global False Positive Rate (FPR", table)
            self.assertNotIn("accuracy", table.lower())


if __name__ == "__main__":
    unittest.main()
