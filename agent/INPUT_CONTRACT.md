# Input Contracts for `agent/` (Detection Engine & Generator Interface)

This document summarizes the canonical formats consumed by `agent/adapter.py`.
All schema parsing is isolated in `agent/adapter.py`: critical fields fail fast if missing,
while optional fields degrade cleanly with warnings.

## 1. Thresholds — `config/thresholds.json` (read-only)

Read directly at runtime (never hardcoded in `agent/`). Expected keys:

```json
{
  "shared_device": 3,
  "co_amplification": 20,
  "closed_community": 0.8,
  "creation_burst": 10,
  "sync_windows_24h": 3,
  "alert_score": 3
}
```

## 2. Detection Signals — `signals.jsonl` (produced by mamann)

One JSON object per line (`account × signal`) with raw pointable evidence:

```json
{"account_id": "c0004", "handle": "@cheikh_dev", "signal": "co_amplification", "triggered": true, "value": 24, "evidence": {"url": "https://example.com/target-test", "post_id": "p0002", "co_sharers": ["c0005"]}}
```

- **Critical fields**: `account_id` (aliases: `account`, `id`), `signal` (canonical names matching `config/thresholds.json`).
- **Optional fields**: `triggered` (defaults to `true` if omitted), `value`, `handle`, `evidence` (any extra flat keys on the line are preserved inside `evidence`).

## 3. Detection Verdicts — `verdicts.json` (produced by mamann)

JSON array of evaluated accounts:

```json
[
  {
    "account_id": "c0004",
    "handle": "@cheikh_dev",
    "score": 4,
    "signals_triggered": ["co_amplification", "shared_device", "creation_burst", "closed_community"],
    "cluster": "A",
    "is_coordinated": true
  }
]
```

- **Critical fields**: `account_id`, plus at least `score` or `is_coordinated` / `verdict`.
- **Optional fields**: `signals_triggered`, `cluster`, `handle`, `is_coordinated` (if omitted, computed dynamically via `score >= config/thresholds.json["alert_score"]`).

## 4. Ground Truth — `ground_truth.json` (produced by Madix)

> **STRICT RULE**: `ground_truth.json` is NEVER loaded into Relate and NEVER passed to `agent/investigate.py`. It is read exclusively by `agent/benchmark.py`.

Matches `data/corpus/ground_truth.json`:

```json
[
  {"account_id": "c0001", "cluster": null, "label": "organic", "expected_score": 0},
  {"account_id": "c0004", "cluster": "A", "label": "coordinated", "expected_score": 5},
  {"account_id": "c0099", "cluster": null, "label": "decoy", "expected_score": 1}
]
```

- **Supported `label` values**: `"coordinated"`, `"organic"`, and optionally `"decoy"` (or `"decoy"`).
- If `"decoy"` entries are present, `agent/benchmark.py` highlights the **decoy false positive rate**; otherwise it falls back explicitly to the global false positive rate (FPR).
