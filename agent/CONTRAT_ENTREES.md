# Input Contracts for `agent/` (Detection Engine & Generator Interface)

This document summarizes the canonical formats consumed by `agent/adapter.py`.
All schema parsing is isolated in `agent/adapter.py`: critical fields fail fast if missing,
while optional fields degrade cleanly with warnings.

## 1. Thresholds — `config/seuils.json` (read-only)

Read directly at runtime (never hardcoded in `agent/`). Expected keys:

```json
{
  "appareil_partage": 3,
  "co_amplification": 20,
  "communaute_fermee": 0.8,
  "rafale_creation": 10,
  "synchronisation_fenetres_24h": 3,
  "score_alerte": 3
}
```

## 2. Detection Signals — `signaux.jsonl` (produced by mamann)

One JSON object per line (`account × signal`) with raw pointable evidence:

```json
{"account_id": "c0004", "handle": "@cheikh_dev", "signal": "co_amplification", "triggered": true, "value": 24, "evidence": {"url": "https://example.com/cible-test", "post_id": "p0002", "co_sharers": ["c0005"]}}
```

- **Critical fields**: `account_id` (aliases: `compte`, `id`), `signal` (canonical names matching `config/seuils.json`).
- **Optional fields**: `triggered` (defaults to `true` if omitted), `value`, `handle`, `evidence` (any extra flat keys on the line are preserved inside `evidence`).

## 3. Detection Verdicts — `verdicts.json` (produced by mamann)

JSON array of evaluated accounts:

```json
[
  {
    "account_id": "c0004",
    "handle": "@cheikh_dev",
    "score": 4,
    "signals_triggered": ["co_amplification", "appareil_partage", "rafale_creation", "communaute_fermee"],
    "cluster": "A",
    "is_coordinated": true
  }
]
```

- **Critical fields**: `account_id`, plus at least `score` or `is_coordinated` / `verdict`.
- **Optional fields**: `signals_triggered`, `cluster`, `handle`, `is_coordinated` (if omitted, computed dynamically via `score >= config/seuils.json["score_alerte"]`).

## 4. Ground Truth — `ground_truth.json` (produced by Madix)

> **STRICT RULE**: `ground_truth.json` is NEVER loaded into Relate and NEVER passed to `agent/investigate.py`. It is read exclusively by `agent/benchmark.py`.

Matches `data/corpus/ground_truth.json`:

```json
[
  {"account_id": "c0001", "cluster": null, "label": "organique", "score_attendu": 0},
  {"account_id": "c0004", "cluster": "A", "label": "coordonne", "score_attendu": 5},
  {"account_id": "c0099", "cluster": null, "label": "leurre", "score_attendu": 1}
]
```

- **Supported `label` values**: `"coordonne"`, `"organique"`, and optionally `"leurre"` (or `"decoy"`).
- If `"leurre"` entries are present, `agent/benchmark.py` highlights the **decoy false positive rate**; otherwise it falls back explicitly to the global false positive rate (FPR).
