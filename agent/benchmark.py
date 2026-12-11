#!/usr/bin/env python3
"""100% deterministic benchmark comparing multi-signal Relate detection vs naive baseline.

This is the ONLY module allowed to read ground_truth.json.
Never computes or displays Accuracy (misleading under class imbalance).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from agent.adapter import load_ground_truth, load_signals, load_thresholds, load_verdicts
from agent.cli_ui import Style, box_header, progress_bar, section_rule
from agent.models import TruthRecord


def evaluate_detector(
    truth_records: list[TruthRecord],
    predicted_coordinated: set[str],
) -> dict[str, Any]:
    """Compute Precision, Recall, F1, TP/FP/FN, and Decoy FPR / global FPR."""
    tp = 0
    fp = 0
    fn = 0
    tn = 0
    decoy_total = 0
    decoy_fp = 0

    for record in truth_records:
        pred_pos = record.account_id in predicted_coordinated
        if record.is_coordinated:
            if pred_pos:
                tp += 1
            else:
                fn += 1
        else:
            if pred_pos:
                fp += 1
            else:
                tn += 1
            if record.is_decoy:
                decoy_total += 1
                if pred_pos:
                    decoy_fp += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    non_coord_total = fp + tn
    global_fpr = fp / non_coord_total if non_coord_total > 0 else 0.0
    decoy_fpr = (decoy_fp / decoy_total) if decoy_total > 0 else None

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "decoy_total": decoy_total,
        "decoy_fp": decoy_fp,
        "decoy_fpr": decoy_fpr,
        "non_coord_total": non_coord_total,
        "global_fpr": global_fpr,
    }


def run_benchmark(
    verdicts_path: str | Path,
    signals_path: str | Path,
    ground_truth_path: str | Path,
    thresholds_path: str | Path = "config/thresholds.json",
    naive_signal: str = "co_amplification",
) -> dict[str, Any]:
    """Evaluate multi-signal verdicts vs single-signal naive detector on ground truth."""
    warnings_list: list[str] = []
    thresholds = load_thresholds(thresholds_path)
    verdicts = load_verdicts(verdicts_path, thresholds, warnings_out=warnings_list)
    signals = load_signals(signals_path, warnings_out=warnings_list)
    truth = load_ground_truth(ground_truth_path, warnings_out=warnings_list)

    multi_predicted = {v.account_id for v in verdicts if v.is_coordinated}
    naive_predicted = {
        s.account_id for s in signals if s.signal == naive_signal and s.triggered
    }

    multi_metrics = evaluate_detector(truth, multi_predicted)
    naive_metrics = evaluate_detector(truth, naive_predicted)
    has_decoys = multi_metrics["decoy_total"] > 0

    return {
        "alert_score": thresholds.alert_score,
        "naive_signal": naive_signal,
        "total_accounts": len(truth),
        "coordinated_total": sum(1 for r in truth if r.is_coordinated),
        "has_decoys": has_decoys,
        "multi_signal": multi_metrics,
        "naive_single_signal": naive_metrics,
        "warnings": warnings_list,
    }


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def format_comparison_table(result: dict[str, Any]) -> str:
    """Render a concise Markdown comparison table (never includes Accuracy)."""
    multi = result["multi_signal"]
    naive = result["naive_single_signal"]
    naive_sig = result["naive_signal"]

    lines: list[str] = [
        f"## Benchmark — Relate Multi-Signal (score >= {result['alert_score']}) "
        f"vs Naive Detector (`{naive_sig}` only)",
        "",
        f"Evaluated universe: {result['total_accounts']} accounts "
        f"({result['coordinated_total']} coordinated, "
        f"{multi['decoy_total']} innocent decoys).",
        "",
        f"| Metric | Naive Detector (`{naive_sig}`) | Relate Multi-Signal |",
        "| --- | ---: | ---: |",
    ]

    if result["has_decoys"]:
        naive_decoy = f"{naive['decoy_fp']}/{naive['decoy_total']} ({_pct(naive['decoy_fpr'])})"
        multi_decoy = f"{multi['decoy_fp']}/{multi['decoy_total']} ({_pct(multi['decoy_fpr'])})"
        lines.append(
            f"| **Innocent Decoys Falsely Flagged (Decoy FPR)** | **{naive_decoy}** | **{multi_decoy}** |"
        )
    else:
        naive_fpr = f"{naive['fp']}/{naive['non_coord_total']} ({_pct(naive['global_fpr'])})"
        multi_fpr = f"{multi['fp']}/{multi['non_coord_total']} ({_pct(multi['global_fpr'])})"
        lines.append(
            f"| **Global False Positive Rate (FPR — fallback without decoy labels)** | **{naive_fpr}** | **{multi_fpr}** |"
        )

    lines.extend(
        [
            f"| Precision | {_pct(naive['precision'])} | {_pct(multi['precision'])} |",
            f"| Recall | {_pct(naive['recall'])} | {_pct(multi['recall'])} |",
            f"| F1 | {_pct(naive['f1'])} | {_pct(multi['f1'])} |",
            f"| True Positives (TP) | {naive['tp']} | {multi['tp']} |",
            f"| False Positives (FP) | {naive['fp']} | {multi['fp']} |",
            f"| False Negatives (FN) | {naive['fn']} | {multi['fn']} |",
        ]
    )

    if result["warnings"]:
        lines.append("")
        lines.append("Warnings:")
        for w in result["warnings"]:
            lines.append(f"- {w}")

    return "\n".join(lines)


def format_terminal_benchmark(result: dict[str, Any], *, color: bool | None = None) -> str:
    """Render a clean visual terminal benchmark with progress bars and aligned Unicode table."""
    st = Style(enabled=color)
    multi = result["multi_signal"]
    naive = result["naive_single_signal"]
    naive_sig = result["naive_signal"]

    lines: list[str] = [""]
    lines.extend(
        box_header(
            "RELATE MULTI-SIGNAL BENCHMARK",
            f"{result['total_accounts']} accounts "
            f"({result['coordinated_total']} coordinated · {multi['decoy_total']} decoys) · "
            f"alert_score >= {result['alert_score']}",
            style=st,
        )
    )

    if result["has_decoys"]:
        lines.append("")
        lines.append(section_rule("INNOCENT DECOYS FALSELY FLAGGED (DECOY FPR)", style=st, accent="red"))
        n_bar = progress_bar(naive["decoy_fpr"], color="red", style=st)
        m_bar = progress_bar(multi["decoy_fpr"], color="green", style=st)
        n_txt = f"{naive['decoy_fp']}/{naive['decoy_total']} ({_pct(naive['decoy_fpr'])})"
        m_txt = f"{multi['decoy_fp']}/{multi['decoy_total']} ({_pct(multi['decoy_fpr'])})"
        lines.append(f"  {'Naive (' + naive_sig + ')':<24}  {n_bar}  {st.red(n_txt)}")
        lines.append(f"  {'Relate Multi-Signal':<24}  {m_bar}  {st.green(m_txt + ' ✓')}")
    else:
        lines.append("")
        lines.append(section_rule("GLOBAL FALSE POSITIVE RATE (FPR)", style=st, accent="red"))
        n_bar = progress_bar(naive["global_fpr"], color="red", style=st)
        m_bar = progress_bar(multi["global_fpr"], color="green", style=st)
        n_fpr = f"{naive['fp']}/{naive['non_coord_total']} ({_pct(naive['global_fpr'])})"
        m_fpr = f"{multi['fp']}/{multi['non_coord_total']} ({_pct(multi['global_fpr'])})"
        lines.append(f"  {'Naive (' + naive_sig + ')':<24}  {n_bar}  {st.red(n_fpr)}")
        lines.append(f"  {'Relate Multi-Signal':<24}  {m_bar}  {st.green(m_fpr)}")

    lines.append("")
    lines.append(section_rule("DETECTION METRICS (NO ACCURACY)", style=st, accent="cyan"))
    h_metric = f"{'Metric':<30}"
    h_naive = f"{'Naive':>12}"
    h_multi = f"{'Relate Multi-Signal':>20}"
    lines.append(f"  {st.dim(h_metric)}  {st.dim(h_naive)}   {st.dim(h_multi)}")
    lines.append("  " + st.dim("─" * 68))

    rows = [
        ("Precision", _pct(naive["precision"]), _pct(multi["precision"]), True),
        ("Recall", _pct(naive["recall"]), _pct(multi["recall"]), True),
        ("F1 Score", _pct(naive["f1"]), _pct(multi["f1"]), True),
        ("True Positives (TP)", str(naive["tp"]), str(multi["tp"]), False),
        ("False Positives (FP)", str(naive["fp"]), str(multi["fp"]), True),
        ("False Negatives (FN)", str(naive["fn"]), str(multi["fn"]), False),
    ]
    for label, nv, mv, highlight in rows:
        mv_fmt = st.green(f"{mv:>20}") if highlight else st.bold(f"{mv:>20}")
        lines.append(f"  {label:<30}  {nv:>12}   {mv_fmt}")

    if result["warnings"]:
        lines.append("")
        lines.append(st.yellow("  Warnings:"))
        for w in result["warnings"]:
            lines.append(f"    - {w}")

    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Deterministic benchmark: Relate multi-signal vs naive single-signal detector. "
            "Defaults target the committed 733-account corpus."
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
        "--ground-truth",
        default="data/corpus/ground_truth.json",
        help="Path to ground_truth.json (default: data/corpus/ground_truth.json)",
    )
    parser.add_argument(
        "--thresholds",
        default="config/thresholds.json",
        help="Path to config/thresholds.json (default: config/thresholds.json)",
    )
    parser.add_argument(
        "--naive-signal",
        default="co_amplification",
        help="Single signal used for naive baseline (default: co_amplification)",
    )
    parser.add_argument(
        "--json-out",
        default=None,
        help="Optional path to write raw benchmark metrics as JSON",
    )
    args = parser.parse_args(argv)

    result = run_benchmark(
        verdicts_path=args.verdicts,
        signals_path=args.signals,
        ground_truth_path=args.ground_truth,
        thresholds_path=args.thresholds,
        naive_signal=args.naive_signal,
    )
    print(format_terminal_benchmark(result))

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    return 0


if __name__ == "__main__":
    sys.exit(main())
