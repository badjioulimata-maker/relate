#!/usr/bin/env python3
"""Investigative agent for hidden online coordination using Relate 1.4.0.

Reads verdicts.json, signaux.jsonl, and config/seuils.json through agent/adapter.py,
queries Relate in read-only mode via the 4 bounded Cypher tools in agent/tools.py,
and writes a structured Markdown investigation report with 3-part proofs.

Supports two execution modes over the exact same 4 bounded Relate tools:
  - deterministic: 100% offline, reproducible, zero API keys required.
  - llm: bounded OpenAI-compatible tool-calling loop (local LFM, Gemini, OpenAI,
    Groq) with automatic fallback to deterministic mode on any API error.

NEVER reads or imports ground_truth.json.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from typing import Any

from agent.adapter import load_signals, load_thresholds, load_verdicts
from agent.graph_client import RelateGraphClient
from agent.llm_client import (
    LLMClientError,
    OpenAICompatibleClient,
    build_openai_tool_specs,
    resolve_llm_config,
)
from agent.models import AccountVerdict, ProofItem, SignalRecord, Thresholds
from agent.tools import TOOL_REGISTRY, run_tool

_SYSTEM_PROMPT = (
    "You are a forensic graph investigator analyzing suspected coordinated accounts "
    "in a Relate (Neo4j) social graph. You ONLY have 4 bounded Relate tools. "
    "Call the relevant tools to inspect propagation, follow structure, shared devices, "
    "and creation timeline, then write a concise factual analytical synthesis (4-6 sentences) "
    "in English explaining how the cluster operates. NEVER invent account IDs, numbers, "
    "timestamps, device IDs, or URLs: cite only exact facts returned by the tools. "
    "Never claim a threshold is met or exceeded when exceeds_global_threshold is false; "
    "distinguish clearly between POSTED (authored) and SHARED (amplified) using posts_authored; "
    "cite only the 5 canonical signal names (co_amplification, synchronisation_fenetres_24h, "
    "appareil_partage, rafale_creation, communaute_fermee)."
)


def _serialize_tool_result(result: dict[str, Any]) -> str:
    """Convert a tool result into a compact JSON summary for the LLM context."""
    compact: dict[str, Any] = {
        "tool": result.get("tool"),
        "source": result.get("source"),
    }
    for key in (
        "roles",
        "posts_authored",
        "exceeds_global_threshold",
        "topology",
        "internal_edges",
        "external_edges",
        "internal_ratio",
        "earliest",
        "latest",
        "total_span_seconds",
        "max_burst_24h",
    ):
        if key in result:
            compact[key] = result[key]
    compact["proofs"] = [
        {
            "signal": p.signal,
            "graph_path": p.graph_path,
            "metrics_and_facts": p.metrics_and_facts,
            "justification": p.justification,
        }
        for p in result.get("proofs", [])
    ]
    return json.dumps(compact, ensure_ascii=False, default=str)


def investigate_cluster_deterministic(
    cluster_id: str,
    members: list[AccountVerdict],
    signals_by_account: dict[str, list[SignalRecord]],
    client: RelateGraphClient,
    thresholds: Thresholds,
) -> dict[str, Any]:
    """Run all 4 bounded tools on one coordinated cluster in deterministic mode."""
    account_ids = sorted(m.account_id for m in members)
    cluster_signals: list[SignalRecord] = []
    triggered_union: set[str] = set()
    for m in members:
        cluster_signals.extend(signals_by_account.get(m.account_id, []))
        triggered_union.update(m.signals_triggered)
    triggered_tuple = tuple(sorted(triggered_union))

    tool_outputs: dict[str, dict[str, Any]] = {}
    proofs: list[ProofItem] = []
    for tool_name in TOOL_REGISTRY:
        res = run_tool(
            name=tool_name,
            client=client,
            account_ids=account_ids,
            thresholds=thresholds,
            fallback_signals=cluster_signals,
            triggered_signals=triggered_tuple,
        )
        tool_outputs[tool_name] = res
        proofs.extend(res.get("proofs", []))

    roles: dict[str, str] = tool_outputs.get("inspect_cluster_propagation", {}).get("roles", {})
    return {
        "cluster_id": cluster_id,
        "members": sorted(members, key=lambda m: (-m.score, m.account_id)),
        "roles": roles,
        "tool_outputs": tool_outputs,
        "proofs": proofs,
        "llm_narrative": None,
        "tool_calls_made": list(TOOL_REGISTRY.keys()),
    }


def investigate_cluster_llm(
    cluster_id: str,
    members: list[AccountVerdict],
    signals_by_account: dict[str, list[SignalRecord]],
    client: RelateGraphClient,
    thresholds: Thresholds,
    llm_client: OpenAICompatibleClient,
    max_tool_calls: int = 6,
) -> dict[str, Any]:
    """Run a bounded LLM tool-calling loop over the 4 pre-written Relate tools."""
    account_ids = sorted(m.account_id for m in members)
    account_set = set(account_ids)
    cluster_signals: list[SignalRecord] = []
    triggered_union: set[str] = set()
    for m in members:
        cluster_signals.extend(signals_by_account.get(m.account_id, []))
        triggered_union.update(m.signals_triggered)
    triggered_tuple = tuple(sorted(triggered_union))

    tool_specs = build_openai_tool_specs()
    user_brief = (
        f"Investigate cluster `{cluster_id}` ({len(account_ids)} accounts: "
        f"{', '.join(account_ids)}). Triggered signals: {', '.join(triggered_tuple) or 'none'}. "
        f"Use the available Relate tools to examine the cluster, then write your synthesis."
    )
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": user_brief},
    ]

    tool_outputs: dict[str, dict[str, Any]] = {}
    proofs: list[ProofItem] = []
    tool_calls_made: list[str] = []
    llm_narrative: str | None = None
    max_turns = max_tool_calls + 2

    for _ in range(max_turns):
        remaining = max_tool_calls - len(tool_calls_made)
        uncalled_specs = [
            spec
            for spec in tool_specs
            if spec["function"]["name"] not in tool_outputs
        ]
        active_tools = uncalled_specs if (remaining > 0 and uncalled_specs) else None
        resp = llm_client.chat_completions(
            messages=messages,
            tools=active_tools,
        )
        msg = resp["choices"][0].get("message", {})
        tool_calls = msg.get("tool_calls") or []

        if not tool_calls or remaining <= 0 or active_tools is None:
            content = (msg.get("content") or "").strip()
            llm_narrative = content or None
            break

        messages.append(
            {
                "role": "assistant",
                "content": msg.get("content") or "",
                "tool_calls": tool_calls,
            }
        )
        for call in tool_calls:
            if len(tool_calls_made) >= max_tool_calls:
                break
            fn_info = call.get("function") or {}
            tool_name = fn_info.get("name", "")
            call_id = call.get("id", f"call_{len(tool_calls_made) + 1}")

            if tool_name not in TOOL_REGISTRY:
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call_id,
                        "content": json.dumps(
                            {"error": f"Tool '{tool_name}' is not allowed."}
                        ),
                    }
                )
                continue

            # Scope account_ids strictly to verified members of this cluster.
            scoped_ids = account_ids
            raw_args = fn_info.get("arguments")
            if isinstance(raw_args, str):
                try:
                    parsed_args = json.loads(raw_args)
                except json.JSONDecodeError:
                    parsed_args = {}
            elif isinstance(raw_args, dict):
                parsed_args = raw_args
            else:
                parsed_args = {}

            requested = parsed_args.get("account_ids")
            if isinstance(requested, list):
                filtered = [a for a in requested if isinstance(a, str) and a in account_set]
                if filtered:
                    scoped_ids = sorted(set(filtered))

            res = run_tool(
                name=tool_name,
                client=client,
                account_ids=scoped_ids,
                thresholds=thresholds,
                fallback_signals=cluster_signals,
                triggered_signals=triggered_tuple,
            )
            tool_calls_made.append(tool_name)
            tool_outputs[tool_name] = res
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call_id,
                    "content": _serialize_tool_result(res),
                }
            )

    # Guarantee complete deterministic 3-part proofs even if the LLM skipped a tool.
    for tool_name in TOOL_REGISTRY:
        if tool_name not in tool_outputs:
            tool_outputs[tool_name] = run_tool(
                name=tool_name,
                client=client,
                account_ids=account_ids,
                thresholds=thresholds,
                fallback_signals=cluster_signals,
                triggered_signals=triggered_tuple,
            )
        proofs.extend(tool_outputs[tool_name].get("proofs", []))

    roles: dict[str, str] = tool_outputs.get("inspect_cluster_propagation", {}).get("roles", {})
    return {
        "cluster_id": cluster_id,
        "members": sorted(members, key=lambda m: (-m.score, m.account_id)),
        "roles": roles,
        "tool_outputs": tool_outputs,
        "proofs": proofs,
        "llm_narrative": llm_narrative,
        "tool_calls_made": tool_calls_made,
    }


def _format_proof_md(proof: ProofItem) -> list[str]:
    return [
        f"- **Signal**: `{proof.signal}` *(source: {proof.source})*",
        f"  - **Part 1 (Relate Path)**: `{proof.graph_path}`",
        f"  - **Part 2 (Metrics & Facts)**: {proof.metrics_and_facts}",
        f"  - **Part 3 (Justification)**: {proof.justification}",
    ]


def _format_account_evidence(
    member: AccountVerdict,
    signals: list[SignalRecord],
) -> str:
    triggered = [s for s in signals if s.triggered]
    if not triggered:
        return (
            f"- `{member.account_id}` ({member.handle or 'N/A'}): score `{member.score}`, "
            f"declared signals: {', '.join(member.signals_triggered) or 'none'}."
        )
    parts: list[str] = []
    for sig in triggered:
        val_str = f"={sig.value}" if sig.value is not None else ""
        ev_bits: list[str] = []
        if isinstance(sig.evidence, dict):
            if "url" in sig.evidence:
                ev_bits.append(f"url={sig.evidence['url']}")
            if "device_id" in sig.evidence:
                ev_bits.append(f"device={sig.evidence['device_id']}")
            if "created_at" in sig.evidence:
                ev_bits.append(f"created_at={sig.evidence['created_at']}")
            if "span_seconds" in sig.evidence:
                ev_bits.append(f"span={sig.evidence['span_seconds']}s")
            if "internal_follows" in sig.evidence and "total_follows" in sig.evidence:
                ev_bits.append(
                    f"follows={sig.evidence['internal_follows']}/{sig.evidence['total_follows']}"
                )
        ev_suffix = f" ({', '.join(ev_bits)})" if ev_bits else ""
        parts.append(f"`{sig.signal}{val_str}`{ev_suffix}")
    return (
        f"- `{member.account_id}` ({member.handle or 'N/A'}) — score `{member.score}` : "
        + "; ".join(parts)
    )


def render_report(
    verdicts: list[AccountVerdict],
    signals_by_account: dict[str, list[SignalRecord]],
    cluster_dossiers: list[dict[str, Any]],
    thresholds: Thresholds,
    db_path: str | Path | None,
    graph_available: bool,
    unavailable_reason: str | None,
    mode_used: str,
    warnings_list: list[str],
) -> str:
    """Render the complete Markdown investigation report."""
    coordinated = [v for v in verdicts if v.is_coordinated]
    lines: list[str] = [
        "# Investigation Report — Hidden Coordination (Relate)",
        "",
        "## Executive Summary",
        "",
        f"- **Execution mode**: `{mode_used}`",
        f"- **Relate database**: `{db_path or 'not provided'}` "
        f"({'connected read-only' if graph_available else f'degraded mode: {unavailable_reason}'})",
        f"- **Accounts evaluated**: {len(verdicts)}",
        f"- **Accounts flagged as coordinated**: {len(coordinated)}",
        f"- **Clusters detected**: {len(cluster_dossiers)}",
        "",
        "### Active Thresholds (`config/seuils.json`)",
        "",
        "| Parameter | Threshold |",
        "| --- | ---: |",
        f"| `score_alerte` | {thresholds.score_alerte} |",
        f"| `co_amplification` | {thresholds.co_amplification} |",
        f"| `synchronisation_fenetres_24h` | {thresholds.synchronisation_fenetres_24h} |",
        f"| `appareil_partage` | {thresholds.appareil_partage} |",
        f"| `rafale_creation` | {thresholds.rafale_creation} |",
        f"| `communaute_fermee` | {thresholds.communaute_fermee} |",
        "",
    ]

    if warnings_list:
        lines.append("### Warnings")
        lines.append("")
        for w in warnings_list:
            lines.append(f"- {w}")
        lines.append("")

    if not cluster_dossiers:
        lines.append("## Cluster Results")
        lines.append("")
        lines.append("No coordinated accounts detected in the provided verdicts.")
        lines.append("")
        return "\n".join(lines)

    lines.append("## Cluster Dossiers")
    lines.append("")
    for dossier in cluster_dossiers:
        cid = dossier["cluster_id"]
        members: list[AccountVerdict] = dossier["members"]
        roles: dict[str, str] = dossier["roles"]
        proofs: list[ProofItem] = dossier["proofs"]

        lines.append(f"### Cluster `{cid}` — {len(members)} accounts")
        lines.append("")
        lines.append("| Account | Handle | Observed Role | Score | Triggered Signals |")
        lines.append("| --- | --- | --- | ---: | --- |")
        for m in members:
            role = roles.get(m.account_id, "undetermined")
            sigs_str = ", ".join(m.signals_triggered) if m.signals_triggered else "none"
            lines.append(
                f"| `{m.account_id}` | {m.handle or 'N/A'} | `{role}` | {m.score} | {sigs_str} |"
            )
        lines.append("")

        if dossier.get("llm_narrative"):
            calls = ", ".join(dossier.get("tool_calls_made") or [])
            lines.append("#### Analytical Synthesis (LLM Agent)")
            lines.append("")
            if calls:
                lines.append(f"*Relate tools invoked by agent:* `{calls}`")
                lines.append("")
            lines.append(dossier["llm_narrative"])
            lines.append("")

        lines.append("#### Structured Proofs (3-Part Format)")
        lines.append("")
        if proofs:
            for p in proofs:
                lines.extend(_format_proof_md(p))
        else:
            lines.append("- No graph or signal proof available for this cluster.")
        lines.append("")

        lines.append("#### Per-Account Evidence Details")
        lines.append("")
        for m in members:
            lines.append(_format_account_evidence(m, signals_by_account.get(m.account_id, [])))
        lines.append("")

    return "\n".join(lines)


def run_investigation(
    verdicts_path: str | Path,
    signals_path: str | Path,
    thresholds_path: str | Path = "config/seuils.json",
    db_path: str | Path | None = None,
    out_path: str | Path = "rapport.md",
    mode: str = "auto",
    llm_base_url: str | None = None,
    llm_model: str | None = None,
    llm_timeout: float | None = None,
    max_tool_calls: int = 6,
    llm_client: OpenAICompatibleClient | None = None,
) -> str:
    """Run the full investigation workflow and write the Markdown report."""
    warnings_list: list[str] = []
    thresholds = load_thresholds(thresholds_path)
    verdicts = load_verdicts(verdicts_path, thresholds, warnings_out=warnings_list)
    signals = load_signals(signals_path, warnings_out=warnings_list)

    signals_by_account: dict[str, list[SignalRecord]] = defaultdict(list)
    for sig in signals:
        signals_by_account[sig.account_id].append(sig)

    clusters: dict[str, list[AccountVerdict]] = defaultdict(list)
    for v in verdicts:
        if v.is_coordinated:
            clusters[v.cluster or "unassigned"].append(v)

    active_llm: OpenAICompatibleClient | None = None
    mode_used = "deterministic"

    if mode in ("auto", "llm"):
        if llm_client is not None:
            active_llm = llm_client
            mode_used = f"llm ({llm_client.config.model})"
        else:
            cfg = resolve_llm_config(
                base_url=llm_base_url,
                model=llm_model,
                timeout=llm_timeout,
            )
            if cfg is not None:
                active_llm = OpenAICompatibleClient(cfg)
                mode_used = f"llm ({cfg.model})"
            elif mode == "llm":
                warnings_list.append(
                    "LLM mode requested but no LLM configuration detected "
                    "(LLM_BASE_URL / GEMINI_API_KEY / OPENAI_API_KEY / GROQ_API_KEY); "
                    "falling back automatically to deterministic mode."
                )
                mode_used = "deterministic (fallback from llm)"

    dossiers: list[dict[str, Any]] = []
    with RelateGraphClient(db_path) as client:
        graph_available = client.available
        unavailable_reason = client.unavailable_reason
        for cluster_id in sorted(clusters):
            if active_llm is not None:
                try:
                    dossier = investigate_cluster_llm(
                        cluster_id=cluster_id,
                        members=clusters[cluster_id],
                        signals_by_account=signals_by_account,
                        client=client,
                        thresholds=thresholds,
                        llm_client=active_llm,
                        max_tool_calls=max_tool_calls,
                    )
                except (LLMClientError, Exception) as exc:
                    warnings_list.append(
                        f"Cluster `{cluster_id}`: LLM error ({exc}); "
                        "falling back automatically to deterministic mode."
                    )
                    mode_used = "deterministic (fallback after llm error)"
                    dossier = investigate_cluster_deterministic(
                        cluster_id=cluster_id,
                        members=clusters[cluster_id],
                        signals_by_account=signals_by_account,
                        client=client,
                        thresholds=thresholds,
                    )
            else:
                dossier = investigate_cluster_deterministic(
                    cluster_id=cluster_id,
                    members=clusters[cluster_id],
                    signals_by_account=signals_by_account,
                    client=client,
                    thresholds=thresholds,
                )
            dossiers.append(dossier)

    report = render_report(
        verdicts=verdicts,
        signals_by_account=signals_by_account,
        cluster_dossiers=dossiers,
        thresholds=thresholds,
        db_path=db_path,
        graph_available=graph_available,
        unavailable_reason=unavailable_reason,
        mode_used=mode_used,
        warnings_list=warnings_list,
    )
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(report, encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Relate investigative agent (hidden coordination).")
    parser.add_argument("--verdicts", required=True, help="Path to verdicts.json")
    parser.add_argument("--signals", required=True, help="Path to signaux.jsonl")
    parser.add_argument(
        "--thresholds",
        default="config/seuils.json",
        help="Path to config/seuils.json (default: config/seuils.json)",
    )
    parser.add_argument(
        "--db",
        default=None,
        help="Optional path to Relate .rl database (read-only). Falls back to signals if omitted.",
    )
    parser.add_argument("--out", default="rapport.md", help="Output Markdown report path")
    parser.add_argument(
        "--mode",
        choices=("auto", "deterministic", "llm"),
        default="auto",
        help="Execution mode (default: auto)",
    )
    parser.add_argument("--llm-base-url", default=None, help="Override LLM_BASE_URL")
    parser.add_argument("--llm-model", default=None, help="Override LLM_MODEL")
    parser.add_argument(
        "--llm-timeout",
        type=float,
        default=None,
        help="Override LLM_TIMEOUT in seconds (default: 120 for local/Ollama, 45 for cloud)",
    )
    parser.add_argument(
        "--max-tool-calls",
        type=int,
        default=6,
        help="Maximum Relate tool calls per cluster in LLM mode (default: 6)",
    )
    args = parser.parse_args(argv)

    run_investigation(
        verdicts_path=args.verdicts,
        signals_path=args.signals,
        thresholds_path=args.thresholds,
        db_path=args.db,
        out_path=args.out,
        mode=args.mode,
        llm_base_url=args.llm_base_url,
        llm_model=args.llm_model,
        llm_timeout=args.llm_timeout,
        max_tool_calls=args.max_tool_calls,
    )
    print(f"Report written: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
