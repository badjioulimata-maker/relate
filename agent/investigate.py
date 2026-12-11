#!/usr/bin/env python3
"""Investigative agent for hidden online coordination using Relate 1.4.0.

Reads verdicts.json, signals.jsonl, and config/thresholds.json through agent/adapter.py,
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
import textwrap
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from typing import Any

from agent.adapter import load_signals, load_thresholds, load_verdicts
from agent.cli_ui import Style, box_header, section_rule
from agent.cluster_discovery import discover_graph_clusters
from agent.graph_client import RelateGraphClient
from agent.llm_client import (
    LLMClientError,
    OpenAICompatibleClient,
    build_openai_tool_specs,
    resolve_llm_config,
)
from agent.models import AccountVerdict, ProofItem, SignalRecord, Thresholds
from agent.setup_wizard import REPO_ROOT, is_interactive_stdin, load_dotenv, run_setup_wizard
from agent.tools import TOOL_REGISTRY, run_tool
from agent.verifier import GroundingReport, verify_llm_narrative

_SYSTEM_PROMPT = (
    "You are a forensic graph investigator analyzing suspected coordinated accounts "
    "in a Relate (Neo4j) social graph. You ONLY have 4 bounded Relate tools. "
    "Call the relevant tools to inspect propagation, follow structure, shared devices, "
    "and creation timeline, then write a concise factual analytical synthesis (4-6 sentences) "
    "in plain, readable English for a human judge explaining how the cluster operates. "
    "NEVER invent account IDs, numbers, timestamps, device IDs, or URLs: cite only exact facts "
    "returned by the tools. Never claim a threshold is met or exceeded when exceeds_global_threshold "
    "is false (phrase it naturally, e.g. 'below the global threshold of 10 accounts/24h'). "
    "NEVER mention internal JSON field names like exceeds_global_threshold or posts_authored, "
    "and do NOT use Markdown formatting (no #, **, or backticks). "
    "Distinguish clearly between POSTED (authored) and SHARED (amplified) using posts_authored, "
    "and cite only the 5 canonical signal names (co_amplification, sync_windows_24h, "
    "shared_device, creation_burst, closed_community)."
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
    grounding: GroundingReport | None = (
        verify_llm_narrative(llm_narrative, members, tool_outputs)
        if llm_narrative
        else None
    )
    return {
        "cluster_id": cluster_id,
        "members": sorted(members, key=lambda m: (-m.score, m.account_id)),
        "roles": roles,
        "tool_outputs": tool_outputs,
        "proofs": proofs,
        "llm_narrative": llm_narrative,
        "grounding": grounding,
        "tool_calls_made": tool_calls_made,
    }


def _strip_md(text: str) -> str:
    """Remove inline Markdown syntax (` and **) for clean plain-text terminal output."""
    return text.replace("**", "").replace("`", "")


def _is_below_threshold_proof(proof: ProofItem) -> bool:
    return proof.justification.lower().startswith("below threshold")


def _format_proof_md(proof: ProofItem) -> list[str]:
    return [
        f"- **Signal**: `{proof.signal}` *(source: {proof.source})*",
        f"  - **Part 1 (Relate Path)**: `{proof.graph_path}`",
        f"  - **Part 2 (Metrics & Facts)**: {proof.metrics_and_facts}",
        f"  - **Part 3 (Justification)**: {proof.justification}",
    ]


def format_terminal_summary(
    verdicts: list[AccountVerdict],
    cluster_reports: list[dict[str, Any]],
    thresholds: Thresholds,
    db_path: str | Path | None,
    graph_available: bool,
    unavailable_reason: str | None,
    mode_used: str,
    out_path: str | Path,
    cross_cell_bridges: list[dict[str, Any]] | None = None,
    color: bool | None = None,
) -> str:
    """Render a visually polished CLI summary with Unicode boxes, colors, and zero Markdown noise."""
    st = Style(enabled=color)
    coordinated = [v for v in verdicts if v.is_coordinated]
    db_badge = (
        st.green("● read-only")
        if graph_available
        else st.yellow(f"▲ degraded: {unavailable_reason}")
    )
    lines: list[str] = [""]
    lines.extend(
        box_header(
            "RELATE GRAPH INVESTIGATION",
            "The Fake Spontaneous Movement · Bounded 4-Tool Forensic Dossier",
            style=st,
        )
    )
    lines.extend(
        [
            f"  {st.dim('Mode')}        {st.bold(mode_used)}",
            f"  {st.dim('Store')}       {db_path or 'not provided'}  {db_badge}",
            f"  {st.dim('Flagged')}     {st.red(str(len(coordinated)))} coordinated / {len(verdicts)} evaluated "
            f"({len(cluster_reports)} cell{'s' if len(cluster_reports) != 1 else ''})",
            f"  {st.dim('Thresholds')}  "
            f"alert>={thresholds.alert_score} · co_amp>={thresholds.co_amplification} · "
            f"sync>={thresholds.sync_windows_24h} · device>={thresholds.shared_device} · "
            f"burst>={thresholds.creation_burst} · comm>={thresholds.closed_community}",
        ]
    )

    for report in cluster_reports:
        cid = report["cluster_id"]
        members: list[AccountVerdict] = report["members"]
        proofs: list[ProofItem] = report["proofs"]
        primary_proofs = [p for p in proofs if not _is_below_threshold_proof(p)] or proofs
        below_count = len(proofs) - len(primary_proofs)
        scores = sorted({m.score for m in members})
        score_span = f"{scores[0]}/5" if len(scores) == 1 else f"{scores[0]}–{scores[-1]}/5"

        lines.append("")
        lines.append(section_rule(f"{cid.upper()} · {len(members)} accounts (score {score_span})", style=st, accent="red"))

        if report.get("llm_narrative"):
            calls = ", ".join(report.get("tool_calls_made") or [])
            lines.append(f"  {st.bold('LLM Synthesis')}  {st.dim(f'(tools: {calls})')}")
            grounding = report.get("grounding")
            if grounding is not None:
                badge_styled = (
                    st.green(f"✓ {grounding.badge}")
                    if grounding.status == "VERIFIED"
                    else st.red(f"✗ {grounding.badge}")
                    if grounding.status == "UNVERIFIED_CLAIMS"
                    else st.dim(grounding.badge)
                )
                lines.append(f"  {badge_styled}")
            wrapped = textwrap.fill(
                _strip_md(report["llm_narrative"]),
                width=70,
                initial_indent="  ",
                subsequent_indent="  ",
            )
            lines.append(wrapped)
            lines.append("")

        for p in primary_proofs[:5]:
            fact = _strip_md(p.metrics_and_facts)
            tag = st.yellow(f"[{p.signal}]")
            wrapped_fact = textwrap.fill(
                fact,
                width=70,
                initial_indent=f"  {tag} ",
                subsequent_indent="    ",
            )
            lines.append(wrapped_fact)
            lines.append(f"    {st.dim('Path:')} {st.cyan(p.graph_path)}")
        if len(primary_proofs) > 5:
            lines.append(st.dim(f"  + {len(primary_proofs) - 5} additional proof(s) in {out_path}"))
        if below_count > 0:
            lines.append(st.dim(f"  + {below_count} sub-threshold observation(s) archived in {out_path}"))

    if cross_cell_bridges:
        lines.append("")
        lines.append(section_rule("CROSS-CELL BRIDGES (DISCOVERED IN RELATE)", style=st, accent="cyan"))
        for br in cross_cell_bridges:
            pair = f"{br['left_cell']} ⇄ {br['right_cell']}"
            f_bridges = br.get("follow_bridges") or []
            s_links = br.get("shared_links") or []
            s_devs = br.get("shared_devices") or []
            dev_note = st.green("0 shared devices") if not s_devs else st.red(f"{len(s_devs)} shared devices")
            lines.append(
                f"  {st.bold(pair)}  ·  {st.yellow(f'{len(f_bridges)} mutual FOLLOWS bridges')}  ·  "
                f"{len(s_links)} shared links  ·  {dev_note}"
            )
            for fb in f_bridges[:4]:
                arrow = "⇄" if fb.get("is_mutual") else "→"
                lh = f"({fb['left_handle']})"
                rh = f"({fb['right_handle']})"
                lines.append(
                    f"    {st.cyan(fb['left_id'])} {st.dim(lh)} "
                    f"{st.yellow(arrow)} "
                    f"{st.cyan(fb['right_id'])} {st.dim(rh)}"
                )
            for url in s_links[:3]:
                lines.append(f"    {st.dim('Link:')} {url}")

    lines.append("")
    lines.append(st.dim("─" * 74))
    lines.append(f"  {st.green('✓')} Full Markdown dossier saved to {st.bold(str(out_path))}")
    lines.append("")
    return "\n".join(lines)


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
    cluster_reports: list[dict[str, Any]],
    thresholds: Thresholds,
    db_path: str | Path | None,
    graph_available: bool,
    unavailable_reason: str | None,
    mode_used: str,
    warnings_list: list[str],
    cross_cell_bridges: list[dict[str, Any]] | None = None,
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
        f"- **Clusters detected**: {len(cluster_reports)}",
        "",
        "### Active Thresholds (`config/thresholds.json`)",
        "",
        "| Parameter | Threshold |",
        "| --- | ---: |",
        f"| `alert_score` | {thresholds.alert_score} |",
        f"| `co_amplification` | {thresholds.co_amplification} |",
        f"| `sync_windows_24h` | {thresholds.sync_windows_24h} |",
        f"| `shared_device` | {thresholds.shared_device} |",
        f"| `creation_burst` | {thresholds.creation_burst} |",
        f"| `closed_community` | {thresholds.closed_community} |",
        "",
    ]

    if warnings_list:
        lines.append("### Warnings")
        lines.append("")
        for w in warnings_list:
            lines.append(f"- {w}")
        lines.append("")

    if not cluster_reports:
        lines.append("## Cluster Results")
        lines.append("")
        lines.append("No coordinated accounts detected in the provided verdicts.")
        lines.append("")
        return "\n".join(lines)

    lines.append("## Cluster Dossiers")
    lines.append("")
    for report in cluster_reports:
        cid = report["cluster_id"]
        members: list[AccountVerdict] = report["members"]
        roles: dict[str, str] = report["roles"]
        proofs: list[ProofItem] = report["proofs"]

        lines.append(f"### Cluster `{cid}` — {len(members)} accounts")
        lines.append("")

        if report.get("llm_narrative"):
            calls = ", ".join(report.get("tool_calls_made") or [])
            lines.append("#### Analytical Synthesis (LLM Agent)")
            lines.append("")
            if calls:
                lines.append(f"*Relate tools invoked by agent:* `{calls}`")
                lines.append("")
            grounding = report.get("grounding")
            if grounding is not None:
                lines.append(f"*Grounding check:* `{grounding.badge}`")
                lines.append("")
            lines.append(report["llm_narrative"])
            lines.append("")

        lines.append("#### Structured Proofs (3-Part Format)")
        lines.append("")
        primary_proofs = [p for p in proofs if not _is_below_threshold_proof(p)]
        secondary_proofs = [p for p in proofs if _is_below_threshold_proof(p)]
        if primary_proofs:
            for p in primary_proofs:
                lines.extend(_format_proof_md(p))
        elif not secondary_proofs:
            lines.append("- No graph or signal proof available for this cluster.")
        lines.append("")

        if secondary_proofs:
            lines.append(
                f"<details><summary>Sub-threshold graph observations ({len(secondary_proofs)})</summary>"
            )
            lines.append("")
            for p in secondary_proofs:
                lines.extend(_format_proof_md(p))
            lines.append("")
            lines.append("</details>")
            lines.append("")

        lines.append(f"<details><summary>Cluster accounts & per-account evidence ({len(members)} accounts)</summary>")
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

        lines.append("#### Per-Account Evidence Details")
        lines.append("")
        for m in members:
            lines.append(_format_account_evidence(m, signals_by_account.get(m.account_id, [])))
        lines.append("")
        lines.append("</details>")
        lines.append("")

    if cross_cell_bridges:
        lines.append("## Cross-Cell Bridges & Movement Structure")
        lines.append("")
        lines.append(
            "Discovered purely from Relate graph topology (shared devices, reciprocal `FOLLOWS`, "
            "and shared `Link` targets — never `ground_truth.json`)."
        )
        lines.append("")
        for br in cross_cell_bridges:
            lines.append(f"### `{br['left_cell']}` ↔ `{br['right_cell']}`")
            lines.append("")
            f_bridges = br.get("follow_bridges") or []
            s_links = br.get("shared_links") or []
            s_devs = br.get("shared_devices") or []
            lines.append(
                f"- **Cross-cell `FOLLOWS` bridges**: {len(f_bridges)} "
                f"({sum(1 for x in f_bridges if x.get('is_mutual'))} mutual)"
            )
            for fb in f_bridges:
                arrow = "<-[:FOLLOWS]->" if fb.get("is_mutual") else "-[:FOLLOWS]->"
                lines.append(
                    f"  - `(:Account {{id: \"{fb['left_id']}\", handle: \"{fb['left_handle']}\"}})"
                    f"{arrow}(:Account {{id: \"{fb['right_id']}\", handle: \"{fb['right_handle']}\"}})`"
                )
            lines.append(
                f"- **Shared campaign links**: {len(s_links)}"
                + (f" ({', '.join(f'`{u}`' for u in s_links)})" if s_links else "")
            )
            lines.append(
                f"- **Shared devices across cells**: {len(s_devs)} "
                + ("(operational compartmentalization confirmed)" if not s_devs else ", ".join(s_devs))
            )
            lines.append("")

    return "\n".join(lines)


def run_investigation(
    verdicts_path: str | Path,
    signals_path: str | Path,
    thresholds_path: str | Path = "config/thresholds.json",
    db_path: str | Path | None = None,
    out_path: str | Path = "report.md",
    mode: str = "auto",
    llm_base_url: str | None = None,
    llm_model: str | None = None,
    llm_timeout: float | None = None,
    max_tool_calls: int = 6,
    llm_client: OpenAICompatibleClient | None = None,
    no_prompt: bool = False,
    env_path: str | Path | None = None,
    print_summary: bool = False,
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
    unassigned_coordinated: list[AccountVerdict] = []
    for v in verdicts:
        if v.is_coordinated:
            if v.cluster:
                clusters[v.cluster].append(v)
            else:
                unassigned_coordinated.append(v)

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
                if not no_prompt and is_interactive_stdin():
                    wizard_cfg = run_setup_wizard(
                        env_path=env_path,
                        timeout=llm_timeout,
                    )
                    if wizard_cfg is not None:
                        active_llm = OpenAICompatibleClient(wizard_cfg)
                        mode_used = f"llm ({wizard_cfg.model})"
                if active_llm is None:
                    warnings_list.append(
                        "LLM mode requested but no LLM configuration detected "
                        "(LLM_BASE_URL / GEMINI_API_KEY / OPENAI_API_KEY / GROQ_API_KEY); "
                        "falling back automatically to deterministic mode."
                    )
                    mode_used = "deterministic (fallback from llm)"

    reports: list[dict[str, Any]] = []
    cross_cell_bridges: list[dict[str, Any]] = []
    with RelateGraphClient(db_path) as client:
        graph_available = client.available
        unavailable_reason = client.unavailable_reason
        if unassigned_coordinated:
            discovered_cells, cross_cell_bridges = discover_graph_clusters(
                client=client,
                unassigned_members=unassigned_coordinated,
                thresholds=thresholds,
            )
            for cid, members in discovered_cells.items():
                clusters[cid].extend(members)
        for cluster_id in sorted(clusters):
            if active_llm is not None:
                try:
                    report = investigate_cluster_llm(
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
                    report = investigate_cluster_deterministic(
                        cluster_id=cluster_id,
                        members=clusters[cluster_id],
                        signals_by_account=signals_by_account,
                        client=client,
                        thresholds=thresholds,
                    )
            else:
                report = investigate_cluster_deterministic(
                    cluster_id=cluster_id,
                    members=clusters[cluster_id],
                    signals_by_account=signals_by_account,
                    client=client,
                    thresholds=thresholds,
                )
            reports.append(report)

    report = render_report(
        verdicts=verdicts,
        signals_by_account=signals_by_account,
        cluster_reports=reports,
        thresholds=thresholds,
        db_path=db_path,
        graph_available=graph_available,
        unavailable_reason=unavailable_reason,
        mode_used=mode_used,
        warnings_list=warnings_list,
        cross_cell_bridges=cross_cell_bridges,
    )
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(report, encoding="utf-8")
    if print_summary:
        print(
            format_terminal_summary(
                verdicts=verdicts,
                cluster_reports=reports,
                thresholds=thresholds,
                db_path=db_path,
                graph_available=graph_available,
                unavailable_reason=unavailable_reason,
                mode_used=mode_used,
                out_path=out_file,
                cross_cell_bridges=cross_cell_bridges,
            )
        )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Relate investigative agent (hidden coordination). "
            "Defaults target the committed 733-account corpus (data/fake-movement.rl)."
        )
    )
    parser.add_argument(
        "--verdicts",
        default="data/verdicts.json",
        help="Path to verdicts.json (default: data/verdicts.json)",
    )
    parser.add_argument(
        "--signals",
        default="data/signals.jsonl",
        help="Path to signals.jsonl (default: data/signals.jsonl)",
    )
    parser.add_argument(
        "--thresholds",
        default="config/thresholds.json",
        help="Path to config/thresholds.json (default: config/thresholds.json)",
    )
    parser.add_argument(
        "--db",
        default="data/fake-movement.rl",
        help="Path to Relate .rl database (read-only, default: data/fake-movement.rl; pass 'none' for signals-only fallback)",
    )
    parser.add_argument(
        "--out",
        default="report.md",
        help="Output Markdown report path (default: report.md)",
    )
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
    parser.add_argument(
        "--no-prompt",
        action="store_true",
        help="Never prompt interactively for LLM configuration; fall back to deterministic mode.",
    )
    args = parser.parse_args(argv)

    env_file = REPO_ROOT / ".env"
    load_dotenv(env_file)
    resolved_db = None if args.db in (None, "", "none", "None") else args.db

    run_investigation(
        verdicts_path=args.verdicts,
        signals_path=args.signals,
        thresholds_path=args.thresholds,
        db_path=resolved_db,
        out_path=args.out,
        mode=args.mode,
        llm_base_url=args.llm_base_url,
        llm_model=args.llm_model,
        llm_timeout=args.llm_timeout,
        max_tool_calls=args.max_tool_calls,
        no_prompt=args.no_prompt,
        env_path=env_file,
        print_summary=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
