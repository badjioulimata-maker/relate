#!/usr/bin/env python3
"""Investigative agent for hidden online coordination using Relate 1.4.0.

Reads verdicts.json, signaux.jsonl, and config/seuils.json through agent/adapter.py,
queries Relate in read-only mode via the 4 bounded Cypher tools in agent/tools.py,
and writes a structured Markdown investigation report with 3-part proofs.

NEVER reads or imports ground_truth.json.
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from agent.adapter import load_signals, load_thresholds, load_verdicts
from agent.graph_client import RelateGraphClient
from agent.models import AccountVerdict, ProofItem, SignalRecord, Thresholds
from agent.tools import TOOL_REGISTRY, run_tool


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
    }


def _format_proof_md(proof: ProofItem) -> list[str]:
    return [
        f"- **Signal** : `{proof.signal}` *(source : {proof.source})*",
        f"  - **Volet 1 (Chemin Relate)** : `{proof.graph_path}`",
        f"  - **Volet 2 (Mesure & faits)** : {proof.metrics_and_facts}",
        f"  - **Volet 3 (Justification)** : {proof.justification}",
    ]


def _format_account_evidence(
    member: AccountVerdict,
    signals: list[SignalRecord],
) -> str:
    triggered = [s for s in signals if s.triggered]
    if not triggered:
        return (
            f"- `{member.account_id}` ({member.handle or 'N/A'}) : score `{member.score}`, "
            f"signaux déclarés : {', '.join(member.signals_triggered) or 'aucun'}."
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
        "# Rapport d'investigation — Coordination cachée (Relate)",
        "",
        "## Synthèse exécutive",
        "",
        f"- **Mode d'exécution** : `{mode_used}`",
        f"- **Base Relate** : `{db_path or 'non fournie'}` "
        f"({'connectée en lecture seule' if graph_available else f'mode dégradé : {unavailable_reason}'})",
        f"- **Comptes évalués** : {len(verdicts)}",
        f"- **Comptes déclarés coordonnés** : {len(coordinated)}",
        f"- **Clusters détectés** : {len(cluster_dossiers)}",
        "",
        "### Seuils actifs (`config/seuils.json`)",
        "",
        "| Paramètre | Seuil |",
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
        lines.append("### Avertissements de chargement (adaptateur)")
        lines.append("")
        for w in warnings_list:
            lines.append(f"- {w}")
        lines.append("")

    if not cluster_dossiers:
        lines.append("## Résultats par cluster")
        lines.append("")
        lines.append("Aucun compte coordonné détecté selon les verdicts fournis.")
        lines.append("")
        return "\n".join(lines)

    lines.append("## Dossiers par cluster")
    lines.append("")
    for dossier in cluster_dossiers:
        cid = dossier["cluster_id"]
        members: list[AccountVerdict] = dossier["members"]
        roles: dict[str, str] = dossier["roles"]
        proofs: list[ProofItem] = dossier["proofs"]

        lines.append(f"### Cluster `{cid}` — {len(members)} comptes")
        lines.append("")
        lines.append("| Compte | Handle | Rôle observé | Score | Signaux déclenchés |")
        lines.append("| --- | --- | --- | ---: | --- |")
        for m in members:
            role = roles.get(m.account_id, "non déterminé")
            sigs_str = ", ".join(m.signals_triggered) if m.signals_triggered else "aucun"
            lines.append(
                f"| `{m.account_id}` | {m.handle or 'N/A'} | `{role}` | {m.score} | {sigs_str} |"
            )
        lines.append("")

        lines.append("#### Preuves structurées (3 volets)")
        lines.append("")
        if proofs:
            for p in proofs:
                lines.extend(_format_proof_md(p))
        else:
            lines.append("- Aucune preuve graphe ou signal disponible pour ce cluster.")
        lines.append("")

        lines.append("#### Détail des preuves par compte")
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
            clusters[v.cluster or "non_assigne"].append(v)

    mode_used = "deterministic"
    if mode == "llm":
        warnings_list.append(
            "Mode LLM demandé mais fournisseur LLM non encore configuré (Étape 4b) ; "
            "repli automatique sur le mode déterministe."
        )
        mode_used = "deterministic (fallback from llm)"

    dossiers: list[dict[str, Any]] = []
    with RelateGraphClient(db_path) as client:
        graph_available = client.available
        unavailable_reason = client.unavailable_reason
        for cluster_id in sorted(clusters):
            dossiers.append(
                investigate_cluster_deterministic(
                    cluster_id=cluster_id,
                    members=clusters[cluster_id],
                    signals_by_account=signals_by_account,
                    client=client,
                    thresholds=thresholds,
                )
            )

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
    args = parser.parse_args(argv)

    run_investigation(
        verdicts_path=args.verdicts,
        signals_path=args.signals,
        thresholds_path=args.thresholds,
        db_path=args.db,
        out_path=args.out,
        mode=args.mode,
    )
    print(f"Rapport écrit : {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
