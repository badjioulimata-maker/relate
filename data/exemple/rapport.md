# Investigation Report — Hidden Coordination (Relate)

## Executive Summary

- **Execution mode**: `llm (gemini-3.5-flash-lite)`
- **Relate database**: `data/exemple/exemple.rl` (connected read-only)
- **Accounts evaluated**: 12
- **Accounts flagged as coordinated**: 4
- **Clusters detected**: 1

### Active Thresholds (`config/seuils.json`)

| Parameter | Threshold |
| --- | ---: |
| `score_alerte` | 3 |
| `co_amplification` | 3 |
| `synchronisation_fenetres_24h` | 3 |
| `appareil_partage` | 3 |
| `rafale_creation` | 10 |
| `communaute_fermee` | 0.8 |

## Cluster Dossiers

### Cluster `A` — 4 accounts

| Account | Handle | Observed Role | Score | Triggered Signals |
| --- | --- | --- | ---: | --- |
| `c0001` | @coord_alpha | `source` | 5 | co_amplification, synchronisation_fenetres_24h, appareil_partage, rafale_creation, communaute_fermee |
| `c0002` | @coord_beta | `source` | 5 | co_amplification, synchronisation_fenetres_24h, appareil_partage, rafale_creation, communaute_fermee |
| `c0003` | @coord_gamma | `amplifier` | 5 | co_amplification, synchronisation_fenetres_24h, appareil_partage, rafale_creation, communaute_fermee |
| `c0004` | @coord_delta | `amplifier` | 5 | co_amplification, synchronisation_fenetres_24h, appareil_partage, rafale_creation, communaute_fermee |

#### Analytical Synthesis (LLM Agent)

*Relate tools invoked by agent:* `inspect_cluster_propagation, inspect_follow_structure, inspect_shared_devices, inspect_creation_timeline`

Cluster `A` consists of four accounts (`c0001`, `c0002`, `c0003`, and `c0004`) that form a closed clique (`communaute_fermee`) with 100% internal density and zero external edges. All four accounts share the exact same device (`dev-0001`), satisfying `appareil_partage`. They were created in close succession between 2026-12-06T02:00:00 and 2026-12-06T02:45:00, though `rafale_creation` does not exceed the global threshold. In terms of propagation, accounts `c0001` and `c0002` authored posts (such as `p0001` containing link `https://example.com/campaign-x`), while all four accounts co-amplified these posts within a 95-second window. The cluster demonstrates coordinated inauthentic behavior combining shared infrastructure, reciprocal following, and synchronized amplification.

#### Structured Proofs (3-Part Format)

- **Signal**: `co_amplification` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0001"})-[:POSTED]->(:Post {id: "p0001"})<-[:SHARED {ts: "2026-12-08T10:01:25"}]-(:Account {id: "c0002"}) ; (:Post {id: "p0001"})-[:CONTAINS]->(:Link {url: "https://example.com/campaign-x"})`
  - **Part 2 (Metrics & Facts)**: 2 post(s) amplified by the cluster; on `p0001` (link `https://example.com/campaign-x`, hashtag `#urgent`), 4 cluster accounts shared within 95 s (median inter-share delta: 30.0 s). Examples: `c0001` (2026-12-08T10:01:00), `c0004` (2026-12-08T10:02:35).
  - **Part 3 (Justification)**: Relate measurement compared against `co_amplification`=3 and `synchronisation_fenetres_24h`=3 (config/seuils.json); converges with appareil_partage, communaute_fermee, rafale_creation, synchronisation_fenetres_24h (score >= score_alerte=3).
- **Signal**: `communaute_fermee` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0001"})-[:FOLLOWS]->(:Account {id: "c0002"})`
  - **Part 2 (Metrics & Facts)**: 12 internal `FOLLOWS` edges / 12 outgoing (internal ratio: 100.00%, internal density: 100.00%, external edges: 0). Examples: `c0001` -> `c0002`, `c0001` -> `c0003`.
  - **Part 3 (Justification)**: Exceeds threshold `communaute_fermee`=0.8 read from config/seuils.json; converges with appareil_partage, co_amplification, rafale_creation, synchronisation_fenetres_24h (score >= score_alerte=3).
- **Signal**: `appareil_partage` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0001"})-[:USES_DEVICE]->(:Device {id: "dev-0001"})<-[:USES_DEVICE]-(:Account {id: "c0002"})`
  - **Part 2 (Metrics & Facts)**: 4 cluster accounts share `dev-0001` (external co-users outside cluster: 0). Examples: `c0001` (@coord_alpha), `c0002` (@coord_beta).
  - **Part 3 (Justification)**: Exceeds threshold `appareil_partage`=3 read from config/seuils.json; converges with co_amplification, communaute_fermee, rafale_creation, synchronisation_fenetres_24h (score >= score_alerte=3).
- **Signal**: `rafale_creation` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0001", created_at: "2026-12-06T02:00:00"}) .. (:Account {id: "c0004", created_at: "2026-12-06T02:45:00"})`
  - **Part 2 (Metrics & Facts)**: 4/4 cluster accounts created within a 24h window (total span: 2700 s / 45.0 min, from 2026-12-06T02:00:00 to 2026-12-06T02:45:00). Examples: `c0001` (@coord_alpha), `c0004` (@coord_delta).
  - **Part 3 (Justification)**: Below threshold `rafale_creation`=10 (observed peak: 4 creations within 24h) read from config/seuils.json; converges with appareil_partage, co_amplification, communaute_fermee, synchronisation_fenetres_24h (score >= score_alerte=3).

#### Per-Account Evidence Details

- `c0001` (@coord_alpha) — score `5` : `co_amplification=6` (url=https://example.com/campaign-x); `synchronisation_fenetres_24h=2`; `appareil_partage=4` (device=dev-0001); `rafale_creation=4` (created_at=2026-12-06T02:00:00, span=2700s); `communaute_fermee=1.0` (follows=3/3)
- `c0002` (@coord_beta) — score `5` : `co_amplification=6` (url=https://example.com/campaign-x); `synchronisation_fenetres_24h=2`; `appareil_partage=4` (device=dev-0001); `rafale_creation=4` (created_at=2026-12-06T02:12:00, span=2700s); `communaute_fermee=1.0` (follows=3/3)
- `c0003` (@coord_gamma) — score `5` : `co_amplification=6` (url=https://example.com/campaign-x); `synchronisation_fenetres_24h=2`; `appareil_partage=4` (device=dev-0001); `rafale_creation=4` (created_at=2026-12-06T02:27:00, span=2700s); `communaute_fermee=1.0` (follows=3/3)
- `c0004` (@coord_delta) — score `5` : `co_amplification=6` (url=https://example.com/campaign-x); `synchronisation_fenetres_24h=2`; `appareil_partage=4` (device=dev-0001); `rafale_creation=4` (created_at=2026-12-06T02:45:00, span=2700s); `communaute_fermee=1.0` (follows=3/3)
