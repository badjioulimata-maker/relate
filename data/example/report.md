# Investigation Report — Hidden Coordination (Relate)

## Executive Summary

- **Execution mode**: `llm (gemini-3.5-flash-lite)`
- **Relate database**: `data/example/example.rl` (connected read-only)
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
| `c0001` | @coord_alpha | `source` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0002` | @coord_beta | `source` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0003` | @coord_gamma | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0004` | @coord_delta | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |

#### Analytical Synthesis (LLM Agent)

*Relate tools invoked by agent:* `inspect_creation_timeline, inspect_follow_structure, inspect_shared_devices, inspect_cluster_propagation`

Cluster `A` consists of four accounts (`c0001`, `c0002`, `c0003`, and `c0004`) created in a burst span of 2700 seconds between 2026-12-06T02:00:00 and 2026-12-06T02:45:00, meeting the creation_burst signal while remaining below its global threshold. The accounts form a closed_community topology featuring 12 internal `FOLLOWS` edges and zero external edges (100.00% internal ratio). All four cluster accounts share a single device (`dev-0001`), exceeding the shared_device threshold. In propagation, `c0001` and `c0002` acted as authors while `c0003` and `c0004` acted as amplifiers, jointly amplifying posts such as `p0001` (containing link `https://example.com/campaign-x` and hashtag `#urgent`) with 4 cluster accounts sharing within a 95-second window. This coordinated activity exceeds the global thresholds for co_amplification, sync_windows_24h, closed_community, and shared_device.

#### Structured Proofs (3-Part Format)

- **Signal**: `co_amplification` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0001"})-[:POSTED]->(:Post {id: "p0001"})<-[:SHARED {ts: "2026-12-08T10:01:25"}]-(:Account {id: "c0002"}) ; (:Post {id: "p0001"})-[:CONTAINS]->(:Link {url: "https://example.com/campaign-x"})`
  - **Part 2 (Metrics & Facts)**: 2 post(s) amplified by the cluster; on `p0001` (link `https://example.com/campaign-x`, hashtag `#urgent`), 4 cluster accounts shared within 95 s (median inter-share delta: 30.0 s). Examples: `c0001` (2026-12-08T10:01:00), `c0004` (2026-12-08T10:02:35).
  - **Part 3 (Justification)**: Relate measurement compared against `co_amplification`=3 and `sync_windows_24h`=3 (config/thresholds.json); converges with closed_community, creation_burst, shared_device, sync_windows_24h (score >= alert_score=3).
- **Signal**: `closed_community` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0001"})-[:FOLLOWS]->(:Account {id: "c0002"})`
  - **Part 2 (Metrics & Facts)**: 12 internal `FOLLOWS` edges / 12 outgoing (internal ratio: 100.00%, internal density: 100.00%, external edges: 0). Examples: `c0001` -> `c0002`, `c0001` -> `c0003`.
  - **Part 3 (Justification)**: Exceeds threshold `closed_community`=0.8 read from config/thresholds.json; converges with co_amplification, creation_burst, shared_device, sync_windows_24h (score >= alert_score=3).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0001"})-[:USES_DEVICE]->(:Device {id: "dev-0001"})<-[:USES_DEVICE]-(:Account {id: "c0002"})`
  - **Part 2 (Metrics & Facts)**: 4 cluster accounts share `dev-0001` (external co-users outside cluster: 0). Examples: `c0001` (@coord_alpha), `c0002` (@coord_beta).
  - **Part 3 (Justification)**: Exceeds threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=3).
- **Signal**: `creation_burst` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0001", created_at: "2026-12-06T02:00:00"}) .. (:Account {id: "c0004", created_at: "2026-12-06T02:45:00"})`
  - **Part 2 (Metrics & Facts)**: 4/4 cluster accounts created within a 24h window (total span: 2700 s / 45.0 min, from 2026-12-06T02:00:00 to 2026-12-06T02:45:00). Examples: `c0001` (@coord_alpha), `c0004` (@coord_delta).
  - **Part 3 (Justification)**: Below threshold `creation_burst`=10 (observed peak: 4 creations within 24h) read from config/thresholds.json; converges with closed_community, co_amplification, shared_device, sync_windows_24h (score >= alert_score=3).

#### Per-Account Evidence Details

- `c0001` (@coord_alpha) — score `5` : `co_amplification=6` (url=https://example.com/campaign-x); `sync_windows_24h=2`; `shared_device=4` (device=dev-0001); `creation_burst=4` (created_at=2026-12-06T02:00:00, span=2700s); `closed_community=1.0` (follows=3/3)
- `c0002` (@coord_beta) — score `5` : `co_amplification=6` (url=https://example.com/campaign-x); `sync_windows_24h=2`; `shared_device=4` (device=dev-0001); `creation_burst=4` (created_at=2026-12-06T02:12:00, span=2700s); `closed_community=1.0` (follows=3/3)
- `c0003` (@coord_gamma) — score `5` : `co_amplification=6` (url=https://example.com/campaign-x); `sync_windows_24h=2`; `shared_device=4` (device=dev-0001); `creation_burst=4` (created_at=2026-12-06T02:27:00, span=2700s); `closed_community=1.0` (follows=3/3)
- `c0004` (@coord_delta) — score `5` : `co_amplification=6` (url=https://example.com/campaign-x); `sync_windows_24h=2`; `shared_device=4` (device=dev-0001); `creation_burst=4` (created_at=2026-12-06T02:45:00, span=2700s); `closed_community=1.0` (follows=3/3)
