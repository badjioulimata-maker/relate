"""Tests for pure-graph cluster/bridge discovery, anti-hallucination verifier, and MCP server."""

from __future__ import annotations

import inspect
import io
import json
import unittest
from pathlib import Path

from agent import cluster_discovery, mcp_server, verifier
from agent.adapter import load_thresholds, load_verdicts
from agent.graph_client import RelateGraphClient
from agent.mcp_server import RelateMCPServer
from agent.models import AccountVerdict, ProofItem
from agent.verifier import verify_llm_narrative

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestDiscoveryVerifierAndMCP(unittest.TestCase):
    def test_pure_graph_cluster_and_bridge_discovery_on_bridge_corpus(self) -> None:
        # Ensure neither discovery nor MCP ever imports ground_truth.
        self.assertNotIn("load_ground_truth", inspect.getsource(cluster_discovery))
        self.assertNotIn("load_ground_truth", inspect.getsource(mcp_server))
        self.assertNotIn("load_ground_truth", inspect.getsource(verifier))

        thresholds = load_thresholds(REPO_ROOT / "config/thresholds.json")
        verdicts = load_verdicts(REPO_ROOT / "data/verdicts.json", thresholds)
        coord = [v for v in verdicts if v.is_coordinated]

        with RelateGraphClient(REPO_ROOT / "data/fake-movement.rl") as client:
            cells, bridges = cluster_discovery.discover_graph_clusters(client, coord, thresholds)

        self.assertEqual(set(cells.keys()), {"core_cell", "stealth_cell"})
        self.assertEqual(len(cells["core_cell"]), 45)
        self.assertEqual(len(cells["stealth_cell"]), 23)
        self.assertEqual(len(bridges), 1)
        br = bridges[0]
        self.assertEqual(len(br["follow_bridges"]), 2)
        self.assertTrue(all(fb["is_mutual"] for fb in br["follow_bridges"]))
        self.assertEqual(len(br["shared_links"]), 2)
        self.assertEqual(br["shared_devices"], [])

    def test_llm_narrative_grounding_verifier_passes_and_catches_hallucinations(self) -> None:
        members = [
            AccountVerdict("c0001", "@coord_alpha", 5, ("shared_device",), "A", True),
            AccountVerdict("c0002", "@coord_beta", 5, ("shared_device",), "A", True),
        ]
        tool_outputs = {
            "inspect_shared_devices": {
                "devices": [
                    {
                        "device_id": "dev-0001",
                        "cluster_accounts": [
                            {"account_id": "c0001", "handle": "@coord_alpha"},
                            {"account_id": "c0002", "handle": "@coord_beta"},
                        ],
                        "external_accounts": [],
                    }
                ],
                "proofs": [],
            },
            "inspect_cluster_propagation": {
                "posts": [
                    {
                        "post_id": "p0001",
                        "author_id": "c0001",
                        "author_handle": "@coord_alpha",
                        "links": ["https://example.com/campaign-x"],
                        "hashtags": ["urgent"],
                        "shares": [],
                    }
                ],
                "proofs": [
                    ProofItem(
                        signal="co_amplification",
                        graph_path='(:Post {id: "p0001"})',
                        metrics_and_facts="Shared https://example.com/campaign-x #urgent",
                        justification="ok",
                    )
                ],
            },
        }

        good = (
            "Accounts c0001 (@coord_alpha) and c0002 (@coord_beta) share dev-0001 "
            "and amplify p0001 linking to https://example.com/campaign-x with #urgent."
        )
        rep_good = verify_llm_narrative(good, members, tool_outputs)
        self.assertEqual(rep_good.status, "VERIFIED")
        self.assertEqual(rep_good.unverified_entities, ())
        self.assertIn("VERIFIED", rep_good.badge)

        hallucinated = (
            "Account c0001 shares dev-9999 with c9999 and links to https://fake.example.org/nope."
        )
        rep_bad = verify_llm_narrative(hallucinated, members, tool_outputs)
        self.assertEqual(rep_bad.status, "UNVERIFIED_CLAIMS")
        self.assertEqual(
            set(rep_bad.unverified_entities),
            {"c9999", "dev-9999", "https://fake.example.org/nope"},
        )
        self.assertIn("FLAGGED", rep_bad.badge)

    def test_mcp_server_protocol_and_stdio_roundtrip(self) -> None:
        server = RelateMCPServer(
            db_path=REPO_ROOT / "data/fake-movement.rl",
            verdicts_path=REPO_ROOT / "data/verdicts.json",
            signals_path=REPO_ROOT / "data/signals.jsonl",
            thresholds_path=REPO_ROOT / "config/thresholds.json",
        )

        # Stdio JSON-RPC round-trip: initialize + notification + tools/list + tools/call
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "list_detected_clusters", "arguments": {}},
            },
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "inspect_account", "arguments": {"account_id": "@flash_info_01"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "unknown_tool", "arguments": {}},
            },
        ]
        stdin = io.StringIO("\n".join(json.dumps(r) for r in requests) + "\n")
        stdout = io.StringIO()
        server.serve_stdio(stdin=stdin, stdout=stdout)

        responses = [json.loads(line) for line in stdout.getvalue().splitlines() if line.strip()]
        self.assertEqual(len(responses), 5)  # notification produces no response

        # 1. initialize
        self.assertEqual(responses[0]["result"]["serverInfo"]["name"], "relate-fake-movement")
        # 2. tools/list
        tool_names = [t["name"] for t in responses[1]["result"]["tools"]]
        self.assertEqual(len(tool_names), 6)
        self.assertIn("list_detected_clusters", tool_names)
        self.assertIn("inspect_shared_devices", tool_names)
        # 3. list_detected_clusters
        clusters_payload = json.loads(responses[2]["result"]["content"][0]["text"])
        self.assertEqual(clusters_payload["total_coordinated"], 68)
        self.assertEqual(len(clusters_payload["clusters"]), 2)
        self.assertEqual(len(clusters_payload["cross_cell_bridges"]), 1)
        # 4. inspect_account (@flash_info_01 -> c0601, zero ground-truth fields)
        acc_payload = json.loads(responses[3]["result"]["content"][0]["text"])
        self.assertEqual(acc_payload["account_id"], "c0601")
        self.assertEqual(acc_payload["score"], 5)
        self.assertNotIn("label", acc_payload)
        self.assertNotIn("expected_score", acc_payload)
        # 5. unknown tool returns isError=True cleanly
        self.assertTrue(responses[4]["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
