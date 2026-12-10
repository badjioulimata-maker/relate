"""Tests for Relate graph tools, degraded mode, and deterministic/LLM agent modes."""

from __future__ import annotations

import inspect
import tempfile
import unittest
from pathlib import Path

from agent import investigate
from agent.adapter import load_ground_truth, load_signals, load_thresholds
from agent.graph_client import RelateGraphClient
from agent.llm_client import LLMClientError, LLMConfig, resolve_llm_config
from agent.tools import TOOL_REGISTRY, run_tool

REPO_ROOT = Path(__file__).resolve().parent.parent


class _MockLLMClient:
    def __init__(self) -> None:
        self.config = LLMConfig("http://localhost:11434/v1", "local", "lfm-test")
        self.calls = 0

    def chat_completions(self, messages, tools=None):
        self.calls += 1
        if self.calls == 1:
            return {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "tc_1",
                                    "type": "function",
                                    "function": {
                                        "name": "inspect_shared_devices",
                                        "arguments": '{"account_ids": ["c0001", "c0002", "c0003", "c0004"]}',
                                    },
                                }
                            ],
                        }
                    }
                ]
            }
        return {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Cluster A shares dev-0001 and amplifies p0001 in a tight burst.",
                    }
                }
            ]
        }


class _FailingLLMClient:
    def __init__(self) -> None:
        self.config = LLMConfig("http://localhost:11434/v1", "local", "lfm-fail")

    def chat_completions(self, messages, tools=None):
        raise LLMClientError("simulated unreachable endpoint")


class TestToolsAndAgent(unittest.TestCase):
    def test_four_tools_on_faux_mouvement_and_example(self) -> None:
        thresholds = load_thresholds(REPO_ROOT / "config/thresholds.json")
        corpus_gt = load_ground_truth(
            REPO_ROOT / "data/corpus/ground_truth.json", warnings_out=[]
        )
        cluster_a_ids = [
            r.account_id for r in corpus_gt if r.is_coordinated and r.cluster == "A"
        ]
        self.assertTrue(cluster_a_ids)
        with RelateGraphClient(REPO_ROOT / "data/fake-movement.rl") as client:
            self.assertTrue(client.available)
            for name in TOOL_REGISTRY:
                res = run_tool(name, client, cluster_a_ids, thresholds)
                self.assertEqual(res["source"], "relate")
                self.assertGreaterEqual(len(res["proofs"]), 1)

        with RelateGraphClient(REPO_ROOT / "data/example/example.rl") as client:
            self.assertTrue(client.available)
            for name in TOOL_REGISTRY:
                res = run_tool(name, client, ["c0001", "c0002", "c0003", "c0004"], thresholds)
                self.assertEqual(res["source"], "relate")
                proof = res["proofs"][0]
                self.assertTrue(proof.graph_path)
                self.assertTrue(proof.metrics_and_facts)
                self.assertTrue(proof.justification)
                if name == "inspect_cluster_propagation":
                    self.assertIn("(:Post", proof.graph_path)
                    self.assertIn(")<-[:SHARED", proof.graph_path)
                    self.assertNotIn("Link", proof.graph_path.split("<-[:SHARED")[0])

    def test_degraded_mode_without_relate_db(self) -> None:
        thresholds = load_thresholds(REPO_ROOT / "config/thresholds.json")
        signals = load_signals(REPO_ROOT / "data/example/signals.jsonl")
        with RelateGraphClient(None) as client:
            self.assertFalse(client.available)
            for name in TOOL_REGISTRY:
                res = run_tool(
                    name,
                    client,
                    ["c0001", "c0002", "c0003", "c0004"],
                    thresholds,
                    fallback_signals=signals,
                )
                self.assertEqual(res["source"], "signals_fallback")
                self.assertGreaterEqual(len(res["proofs"]), 1)

    def test_llm_bounded_loop_and_error_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_llm = Path(tmp) / "report_llm.md"
            report = investigate.run_investigation(
                verdicts_path=REPO_ROOT / "data/example/verdicts.json",
                signals_path=REPO_ROOT / "data/example/signals.jsonl",
                thresholds_path=REPO_ROOT / "config/thresholds.json",
                db_path=REPO_ROOT / "data/example/example.rl",
                out_path=out_llm,
                mode="llm",
                llm_client=_MockLLMClient(),
                max_tool_calls=6,
            )
            self.assertIn("Analytical Synthesis (LLM Agent)", report)
            self.assertIn("Part 1 (Relate Path)", report)
            self.assertIn("dev-0001", report)

            out_fb = Path(tmp) / "report_fb.md"
            report_fb = investigate.run_investigation(
                verdicts_path=REPO_ROOT / "data/example/verdicts.json",
                signals_path=REPO_ROOT / "data/example/signals.jsonl",
                thresholds_path=REPO_ROOT / "config/thresholds.json",
                db_path=REPO_ROOT / "data/example/example.rl",
                out_path=out_fb,
                mode="llm",
                llm_client=_FailingLLMClient(),
            )
            self.assertIn("fallback after llm error", report_fb)
            self.assertIn("Part 1 (Relate Path)", report_fb)

    def test_investigate_never_imports_ground_truth(self) -> None:
        source = inspect.getsource(investigate)
        self.assertNotIn("load_ground_truth", source)

    def test_resolve_llm_config_lan_ollama_and_timeout(self) -> None:
        cfg = resolve_llm_config(
            base_url="http://100.74.239.6:11434/v1",
            model="lfm3:latest",
        )
        self.assertIsNotNone(cfg)
        assert cfg is not None
        self.assertEqual(cfg.api_key, "local")
        self.assertEqual(cfg.timeout, 120.0)

        cfg_custom = resolve_llm_config(
            base_url="http://100.74.239.6:11434/v1",
            model="lfm3:latest",
            timeout=180.0,
        )
        assert cfg_custom is not None
        self.assertEqual(cfg_custom.timeout, 180.0)


if __name__ == "__main__":
    unittest.main()
