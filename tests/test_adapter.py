"""Tests for agent/adapter.py (strict validation + resilient aliases)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from agent.adapter import (
    AdapterError,
    load_ground_truth,
    load_signals,
    load_thresholds,
    load_verdicts,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestAdapter(unittest.TestCase):
    def test_load_real_thresholds_and_corpus_truth(self) -> None:
        thresholds = load_thresholds(REPO_ROOT / "config/thresholds.json")
        self.assertEqual(thresholds.alert_score, 3)
        self.assertEqual(thresholds.shared_device, 3)
        self.assertEqual(thresholds.co_amplification, 3)
        self.assertAlmostEqual(thresholds.closed_community, 0.8)

        warnings_list: list[str] = []
        truth = load_ground_truth(
            REPO_ROOT / "data/corpus/ground_truth.json",
            warnings_out=warnings_list,
        )
        self.assertGreaterEqual(len(truth), 5)
        self.assertTrue(any(r.is_coordinated for r in truth))
        self.assertTrue(any(not r.is_coordinated for r in truth))
        if not any(r.is_decoy for r in truth):
            self.assertTrue(any("No decoy" in w for w in warnings_list))

    def test_missing_threshold_key_fails_fast(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "thresholds.json"
            p.write_text(json.dumps({"alert_score": 3}), encoding="utf-8")
            with self.assertRaises(AdapterError):
                load_thresholds(p)

    def test_verdicts_alias_and_dynamic_alert_score(self) -> None:
        thresholds = load_thresholds(REPO_ROOT / "config/thresholds.json")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "verdicts.json"
            payload = {
                "verdicts": [
                    {"account": "c0001", "score": 3, "signals": ["shared_device"]},
                    {"account": "c0002", "score": 2, "signals": ["co_amplification"]},
                ]
            }
            p.write_text(json.dumps(payload), encoding="utf-8")
            warnings_list: list[str] = []
            verdicts = load_verdicts(p, thresholds, warnings_out=warnings_list)
            self.assertEqual(len(verdicts), 2)
            self.assertTrue(verdicts[0].is_coordinated)
            self.assertFalse(verdicts[1].is_coordinated)
            self.assertTrue(len(warnings_list) >= 2)

    def test_verdicts_missing_critical_fields_fail_fast(self) -> None:
        thresholds = load_thresholds(REPO_ROOT / "config/thresholds.json")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.json"
            p.write_text(json.dumps([{"account_id": "c0001"}]), encoding="utf-8")
            with self.assertRaises(AdapterError):
                load_verdicts(p, thresholds, warnings_out=[])

    def test_signals_missing_signal_fails_fast(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.jsonl"
            p.write_text(json.dumps({"account_id": "c0001"}) + "\n", encoding="utf-8")
            with self.assertRaises(AdapterError):
                load_signals(p)

    def test_ground_truth_unknown_label_fails_fast(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "gt.json"
            p.write_text(
                json.dumps([{"account_id": "c0001", "label": "mystere"}]),
                encoding="utf-8",
            )
            with self.assertRaises(AdapterError):
                load_ground_truth(p)


if __name__ == "__main__":
    unittest.main()
