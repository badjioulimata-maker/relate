# Investigation Report — Hidden Coordination (Relate)

## Executive Summary

- **Execution mode**: `deterministic`
- **Relate database**: `data/example/example.rl` (degraded mode: Python package 'relate-db' is not installed in the active environment.)
- **Accounts evaluated**: 12
- **Accounts flagged as coordinated**: 4
- **Clusters detected**: 1

### Active Thresholds (`config/thresholds.json`)

| Parameter | Threshold |
| --- | ---: |
| `alert_score` | 3 |
| `co_amplification` | 3 |
| `sync_windows_24h` | 3 |
| `shared_device` | 3 |
| `creation_burst` | 10 |
| `closed_community` | 0.8 |

## Cluster Dossiers

### Cluster `A` — 4 accounts

| Account | Handle | Observed Role | Score | Triggered Signals |
| --- | --- | --- | ---: | --- |
| `c0001` | @coord_alpha | `undetermined` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0002` | @coord_beta | `undetermined` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0003` | @coord_gamma | `undetermined` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0004` | @coord_delta | `undetermined` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |

#### Structured Proofs (3-Part Format)

- **Signal**: `co_amplification` *(source: signals_fallback)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0001"})-[:SHARED]->(:Post)-[:CONTAINS]->(:Link {url: "https://example.com/campaign-x"})`
  - **Part 2 (Metrics & Facts)**: 4 cluster accounts trigger this signal (max observed value: 6, links: https://example.com/campaign-x).
  - **Part 3 (Justification)**: Reference threshold co_amplification=3 (config/thresholds.json, signals.jsonl fallback mode); converges with closed_community, creation_burst, shared_device, sync_windows_24h (score >= alert_score=3).
- **Signal**: `closed_community` *(source: signals_fallback)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0001"})-[:FOLLOWS]->(:Account)`
  - **Part 2 (Metrics & Facts)**: 4 accounts trigger `closed_community` (mean internal ratio: 1.0).
  - **Part 3 (Justification)**: Threshold `closed_community`=0.8 (config/thresholds.json, signals.jsonl fallback mode); converges with co_amplification, creation_burst, shared_device, sync_windows_24h (score >= alert_score=3).
- **Signal**: `shared_device` *(source: signals_fallback)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0001"})-[:USES_DEVICE]->(:Device {id: "dev-0001"})`
  - **Part 2 (Metrics & Facts)**: 4 cluster accounts flagged on shared device(s) (dev-0001).
  - **Part 3 (Justification)**: Threshold `shared_device`=3 (config/thresholds.json, signals.jsonl fallback mode); converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=3).
- **Signal**: `creation_burst` *(source: signals_fallback)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0001", created_at: "2026-12-06T02:00:00"})`
  - **Part 2 (Metrics & Facts)**: 4 cluster accounts trigger `creation_burst` (window: 2026-12-06T02:00:00 -> 2026-12-06T02:45:00).
  - **Part 3 (Justification)**: Threshold `creation_burst`=10 (config/thresholds.json, signals.jsonl fallback mode); converges with closed_community, co_amplification, shared_device, sync_windows_24h (score >= alert_score=3).

#### Per-Account Evidence Details

- `c0001` (@coord_alpha) — score `5` : `co_amplification=6` (url=https://example.com/campaign-x); `sync_windows_24h=2`; `shared_device=4` (device=dev-0001); `creation_burst=4` (created_at=2026-12-06T02:00:00, span=2700s); `closed_community=1.0` (follows=3/3)
- `c0002` (@coord_beta) — score `5` : `co_amplification=6` (url=https://example.com/campaign-x); `sync_windows_24h=2`; `shared_device=4` (device=dev-0001); `creation_burst=4` (created_at=2026-12-06T02:12:00, span=2700s); `closed_community=1.0` (follows=3/3)
- `c0003` (@coord_gamma) — score `5` : `co_amplification=6` (url=https://example.com/campaign-x); `sync_windows_24h=2`; `shared_device=4` (device=dev-0001); `creation_burst=4` (created_at=2026-12-06T02:27:00, span=2700s); `closed_community=1.0` (follows=3/3)
- `c0004` (@coord_delta) — score `5` : `co_amplification=6` (url=https://example.com/campaign-x); `sync_windows_24h=2`; `shared_device=4` (device=dev-0001); `creation_burst=4` (created_at=2026-12-06T02:45:00, span=2700s); `closed_community=1.0` (follows=3/3)
