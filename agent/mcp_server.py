#!/usr/bin/env python3
"""Zero-dependency MCP server (JSON-RPC 2.0 over stdio) for Relate 1.4.0.

Exposes 6 bounded, read-only forensic tools directly over `data/fake-movement.rl`
for Claude Desktop, Cursor, Antigravity, Gemini CLI, or any MCP-compatible client:
  1. list_detected_clusters
  2. inspect_account
  3. inspect_cluster_propagation
  4. inspect_follow_structure
  5. inspect_shared_devices
  6. inspect_creation_timeline

Security & integrity guarantees:
  - Read-only access to Relate (`read_only=True`).
  - Zero free-form Cypher execution.
  - NEVER reads or exposes `ground_truth.json`.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from typing import Any, TextIO

from agent.adapter import load_signals, load_thresholds, load_verdicts
from agent.cluster_discovery import discover_graph_clusters
from agent.graph_client import RelateGraphClient
from agent.models import AccountVerdict, ProofItem, SignalRecord, Thresholds
from agent.tools import TOOL_REGISTRY, run_tool

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "relate-fake-movement", "version": "1.0.0"}


def _serialize_proof(p: ProofItem) -> dict[str, Any]:
    return {
        "signal": p.signal,
        "source": p.source,
        "graph_path": p.graph_path,
        "metrics_and_facts": p.metrics_and_facts,
        "justification": p.justification,
    }


def _clean_tool_result(res: dict[str, Any]) -> dict[str, Any]:
    out = dict(res)
    if "proofs" in out:
        out["proofs"] = [
            _serialize_proof(p) if isinstance(p, ProofItem) else p for p in out["proofs"]
        ]
    return out


class RelateMCPServer:
    """In-process JSON-RPC 2.0 MCP server exposing bounded Relate investigation tools."""

    def __init__(
        self,
        db_path: str | Path = "data/fake-movement.rl",
        verdicts_path: str | Path = "data/verdicts.json",
        signals_path: str | Path = "data/signals.jsonl",
        thresholds_path: str | Path = "config/thresholds.json",
    ) -> None:
        self.db_path = Path(db_path)
        self.verdicts_path = Path(verdicts_path)
        self.signals_path = Path(signals_path)
        self.thresholds_path = Path(thresholds_path)

        self.thresholds: Thresholds = load_thresholds(self.thresholds_path)
        self.verdicts: list[AccountVerdict] = load_verdicts(self.verdicts_path, self.thresholds)
        self.signals: list[SignalRecord] = load_signals(self.signals_path)
        self.verdict_by_id = {v.account_id: v for v in self.verdicts}
        self.signals_by_account: dict[str, list[SignalRecord]] = defaultdict(list)
        for s in self.signals:
            self.signals_by_account[s.account_id].append(s)

    def tool_definitions(self) -> list[dict[str, Any]]:
        defs: list[dict[str, Any]] = [
            {
                "name": "list_detected_clusters",
                "description": (
                    "List coordinated clusters/cells discovered from verdicts and Relate graph "
                    "topology (including cross-cell bridges and shared campaign links, without ground truth)."
                ),
                "inputSchema": {"type": "object", "properties": {}, "required": []},
            },
            {
                "name": "inspect_account",
                "description": (
                    "Inspect one Account node in Relate (handle, created_at, activity counts, "
                    "shared devices, and triggered detection signals)."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "account_id": {
                            "type": "string",
                            "description": "Account.id (e.g. 'c0601') or handle (e.g. '@flash_info_01').",
                        }
                    },
                    "required": ["account_id"],
                },
            },
        ]
        for name, meta in TOOL_REGISTRY.items():
            defs.append(
                {
                    "name": name,
                    "description": meta["description"],
                    "inputSchema": meta["parameters"],
                }
            )
        return defs

    def _call_list_detected_clusters(self) -> dict[str, Any]:
        assigned: dict[str, list[AccountVerdict]] = defaultdict(list)
        unassigned: list[AccountVerdict] = []
        for v in self.verdicts:
            if not v.is_coordinated:
                continue
            if v.cluster:
                assigned[v.cluster].append(v)
            else:
                unassigned.append(v)

        bridges: list[dict[str, Any]] = []
        with RelateGraphClient(self.db_path) as client:
            if unassigned:
                discovered, bridges = discover_graph_clusters(client, unassigned, self.thresholds)
                for cid, members in discovered.items():
                    assigned[cid].extend(members)

        clusters_summary = []
        for cid, members in sorted(assigned.items()):
            ordered = sorted(members, key=lambda m: (-m.score, m.account_id))
            clusters_summary.append(
                {
                    "cluster_id": cid,
                    "account_count": len(ordered),
                    "min_score": min(m.score for m in ordered),
                    "max_score": max(m.score for m in ordered),
                    "account_ids": [m.account_id for m in ordered],
                }
            )
        return {
            "total_evaluated": len(self.verdicts),
            "total_coordinated": sum(c["account_count"] for c in clusters_summary),
            "thresholds": asdict(self.thresholds)["raw"],
            "clusters": clusters_summary,
            "cross_cell_bridges": bridges,
        }

    def _call_inspect_account(self, account_id: str) -> dict[str, Any]:
        target_id = account_id.strip()
        if target_id.startswith("@"):
            match = next((v.account_id for v in self.verdicts if v.handle == target_id), None)
            if match is None:
                raise ValueError(f"Account handle '{target_id}' not found.")
            target_id = match

        verdict = self.verdict_by_id.get(target_id)
        if verdict is None:
            raise ValueError(f"Account '{target_id}' not found.")

        sigs = [
            {
                "signal": s.signal,
                "triggered": s.triggered,
                "value": s.value,
                "evidence": s.evidence,
            }
            for s in self.signals_by_account.get(target_id, [])
            if s.triggered
        ]
        graph_info: dict[str, Any] = {"source": "signals_fallback"}
        with RelateGraphClient(self.db_path) as client:
            if client.available:
                rows = client.query(
                    "MATCH (a:Account {id: $id}) RETURN a.id AS id, a.handle AS handle, a.created_at AS created_at",
                    {"id": target_id},
                )
                created_at = str(rows[0]["created_at"]) if rows else "unknown"
                posts = client.query(
                    "MATCH (a:Account {id: $id})-[:POSTED]->(:Post) RETURN count(*) AS c",
                    {"id": target_id},
                )[0]["c"]
                shares = client.query(
                    "MATCH (a:Account {id: $id})-[:SHARED]->(:Post) RETURN count(*) AS c",
                    {"id": target_id},
                )[0]["c"]
                follows_out = client.query(
                    "MATCH (a:Account {id: $id})-[:FOLLOWS]->(:Account) RETURN count(*) AS c",
                    {"id": target_id},
                )[0]["c"]
                devs = client.query(
                    "MATCH (a:Account {id: $id})-[:USES_DEVICE]->(d:Device) "
                    "MATCH (peer:Account)-[:USES_DEVICE]->(d) "
                    "RETURN d.id AS device_id, collect(DISTINCT peer.id) AS users",
                    {"id": target_id},
                )
                graph_info = {
                    "source": "relate",
                    "created_at": created_at,
                    "posts_authored": int(posts),
                    "shares_made": int(shares),
                    "outgoing_follows": int(follows_out),
                    "devices": [
                        {
                            "device_id": r["device_id"],
                            "user_count": len(r["users"]),
                            "users": sorted(r["users"]),
                        }
                        for r in devs
                    ],
                }

        return {
            "account_id": verdict.account_id,
            "handle": verdict.handle,
            "score": verdict.score,
            "is_coordinated": verdict.is_coordinated,
            "signals_triggered": list(verdict.signals_triggered),
            "signal_details": sigs,
            "graph": graph_info,
        }

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        args = arguments or {}
        if name == "list_detected_clusters":
            return self._call_list_detected_clusters()
        if name == "inspect_account":
            acc = args.get("account_id")
            if not isinstance(acc, str) or not acc.strip():
                raise ValueError("Missing required string argument 'account_id'.")
            return self._call_inspect_account(acc)
        if name in TOOL_REGISTRY:
            account_ids = args.get("account_ids")
            if not isinstance(account_ids, list) or not all(isinstance(x, str) for x in account_ids):
                raise ValueError("Missing required string array argument 'account_ids'.")
            fallback: list[SignalRecord] = []
            triggered: set[str] = set()
            for aid in account_ids:
                fallback.extend(self.signals_by_account.get(aid, []))
                v = self.verdict_by_id.get(aid)
                if v:
                    triggered.update(v.signals_triggered)
            with RelateGraphClient(self.db_path) as client:
                res = run_tool(
                    name=name,
                    client=client,
                    account_ids=account_ids,
                    thresholds=self.thresholds,
                    fallback_signals=fallback,
                    triggered_signals=tuple(sorted(triggered)),
                )
            return _clean_tool_result(res)
        raise ValueError(f"Unknown tool '{name}'.")

    def handle_request(self, request: dict[str, Any]) -> dict[str, Any] | None:
        """Process a single JSON-RPC 2.0 request dict and return response dict (or None for notifications)."""
        req_id = request.get("id")
        method = request.get("method")
        params = request.get("params") or {}

        if req_id is None:
            return None

        try:
            if method == "initialize":
                result: dict[str, Any] = {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": SERVER_INFO,
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": self.tool_definitions()}
            elif method == "tools/call":
                tool_name = params.get("name", "")
                tool_args = params.get("arguments") or {}
                try:
                    payload = self.call_tool(tool_name, tool_args)
                    result = {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(payload, ensure_ascii=False, indent=2, default=str),
                            }
                        ],
                        "isError": False,
                    }
                except Exception as exc:
                    result = {
                        "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                        "isError": True,
                    }
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                }
            return {"jsonrpc": "2.0", "id": req_id, "result": result}
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32603, "message": str(exc)},
            }

    def serve_stdio(self, stdin: TextIO | None = None, stdout: TextIO | None = None) -> None:
        """Run the newline-delimited JSON-RPC 2.0 loop on stdio."""
        inp = stdin if stdin is not None else sys.stdin
        out = stdout if stdout is not None else sys.stdout
        for raw_line in inp:
            line = raw_line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError as exc:
                err_resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {exc}"},
                }
                out.write(json.dumps(err_resp) + "\n")
                out.flush()
                continue
            resp = self.handle_request(msg)
            if resp is not None:
                out.write(json.dumps(resp, ensure_ascii=False) + "\n")
                out.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only MCP server exposing bounded Relate investigation tools over stdio."
    )
    parser.add_argument("--db", default="data/fake-movement.rl", help="Relate .rl store path")
    parser.add_argument("--verdicts", default="data/verdicts.json", help="verdicts.json path")
    parser.add_argument("--signals", default="data/signals.jsonl", help="signals.jsonl path")
    parser.add_argument("--thresholds", default="config/thresholds.json", help="thresholds.json path")
    args = parser.parse_args(argv)

    server = RelateMCPServer(
        db_path=args.db,
        verdicts_path=args.verdicts,
        signals_path=args.signals,
        thresholds_path=args.thresholds,
    )
    server.serve_stdio()
    return 0


if __name__ == "__main__":
    sys.exit(main())
