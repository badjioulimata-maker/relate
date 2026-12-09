# Investigation Report — Hidden Coordination (Relate)

> **DRAFT — v1 corpus, 9 Dec 2026.** Signal 1 measured; signals 2–5, the discreet cluster, the decoys and the full benchmark are pending (calibration 10 Dec). Generated deterministically from Relate measurements — no LLM synthesis yet. Bathily's investigator agent replaces/completes this draft once the full detection output exists.

## Executive Summary

- **Execution mode**: `deterministic` (script-generated from Relate)
- **Relate database**: `data/faux-mouvement.rl` (connected read-only)
- **Corpus**: Madix generator v1 (600 organic + 45 cluster A), `data/corpus/`, fixed seed
- **Accounts evaluated**: 645
- **Accounts flagged as coordinated**: 45
- **Clusters detected**: 1

Signal 1 (co-amplification, threshold 20) flags exactly the 45 planted accounts: 45 true positives, 0 false positives, 0 missed — precision and recall 100% on this signal alone (checked against ground truth).

### Active Thresholds (`config/seuils.json`)

| Parameter | Threshold |
| --- | ---: |
| `score_alerte` | 3 |
| `co_amplification` | 20 |
| `synchronisation_fenetres_24h` | 3 |
| `appareil_partage` | 3 |
| `rafale_creation` | 10 |
| `communaute_fermee` | 0.8 |

## Method

1. **Generator** (Madix): 600 organic accounts, decoys (pending), 2 planted clusters (A delivered, B pending) — fixed seed, 100% script-generated, no real social data.
2. **Ingestion** (`ingest.py --verify`): 645 Account, 1524 Post, 2934 SHARED, 10030 FOLLOWS. Deduplication verified: 749 devices → 695 unique, 2,271 hashtags → 49, 559 links → 328.
3. **Detection**: query 01 (co-amplification) run live against the store. Queries 02–05 pending (mamann).
4. **Verification**: precision/recall checked against `data/corpus/ground_truth.json` (benchmark role — the engine never reads it).

## Cluster Dossiers

### Cluster `A` — 45 accounts

| Account | Handle | Score | Triggered Signals |
| --- | --- | ---: | --- |
| `c0601` | @info_flash_01 | 1 | co_amplification |
| `c0602` | @echo_libre_02 | 1 | co_amplification |
| `c0603` | @actu_direct_03 | 1 | co_amplification |
| `c0604` | @citoyen_alerte_04 | 1 | co_amplification |
| `c0605` | @voix_reelle_05 | 1 | co_amplification |
| `c0606` | @pulse_news_06 | 1 | co_amplification |
| `c0607` | @info_flash_07 | 1 | co_amplification |
| `c0608` | @echo_libre_08 | 1 | co_amplification |
| `c0609` | @actu_direct_09 | 1 | co_amplification |
| `c0610` | @citoyen_alerte_10 | 1 | co_amplification |
| `c0611` | @voix_reelle_11 | 1 | co_amplification |
| `c0612` | @pulse_news_12 | 1 | co_amplification |
| `c0613` | @info_flash_13 | 1 | co_amplification |
| `c0614` | @echo_libre_14 | 1 | co_amplification |
| `c0615` | @actu_direct_15 | 1 | co_amplification |
| `c0616` | @citoyen_alerte_16 | 1 | co_amplification |
| `c0617` | @voix_reelle_17 | 1 | co_amplification |
| `c0618` | @pulse_news_18 | 1 | co_amplification |
| `c0619` | @info_flash_19 | 1 | co_amplification |
| `c0620` | @echo_libre_20 | 1 | co_amplification |
| `c0621` | @actu_direct_21 | 1 | co_amplification |
| `c0622` | @citoyen_alerte_22 | 1 | co_amplification |
| `c0623` | @voix_reelle_23 | 1 | co_amplification |
| `c0624` | @pulse_news_24 | 1 | co_amplification |
| `c0625` | @info_flash_25 | 1 | co_amplification |
| `c0626` | @echo_libre_26 | 1 | co_amplification |
| `c0627` | @actu_direct_27 | 1 | co_amplification |
| `c0628` | @citoyen_alerte_28 | 1 | co_amplification |
| `c0629` | @voix_reelle_29 | 1 | co_amplification |
| `c0630` | @pulse_news_30 | 1 | co_amplification |
| `c0631` | @info_flash_31 | 1 | co_amplification |
| `c0632` | @echo_libre_32 | 1 | co_amplification |
| `c0633` | @actu_direct_33 | 1 | co_amplification |
| `c0634` | @citoyen_alerte_34 | 1 | co_amplification |
| `c0635` | @voix_reelle_35 | 1 | co_amplification |
| `c0636` | @pulse_news_36 | 1 | co_amplification |
| `c0637` | @info_flash_37 | 1 | co_amplification |
| `c0638` | @echo_libre_38 | 1 | co_amplification |
| `c0639` | @actu_direct_39 | 1 | co_amplification |
| `c0640` | @citoyen_alerte_40 | 1 | co_amplification |
| `c0641` | @voix_reelle_41 | 1 | co_amplification |
| `c0642` | @pulse_news_42 | 1 | co_amplification |
| `c0643` | @info_flash_43 | 1 | co_amplification |
| `c0644` | @echo_libre_44 | 1 | co_amplification |
| `c0645` | @actu_direct_45 | 1 | co_amplification |

#### Analytical Synthesis (deterministic measurements)

Cluster `A` is 45 accounts (`c0601`–`c0645`) created on 6 Dec 2026 between 2026-12-06 02:10:18+00:00 and 2026-12-06 02:34:34+00:00 (24 minutes). They share 4 links, each amplified by 44 of the 45 accounts. Their follow graph is almost closed: 1484 internal `FOLLOWS` edges, 65 outward, 0 incoming (internal ratio 95.8%). They use only 6 devices (`dev-0690`: 10, `dev-0691`: 9, `dev-0692`: 11, `dev-0693`: 10, `dev-0694`: 7, `dev-0695`: 7). 4 of them authored 16 posts. Each link's first burst packs 36–39 of them sharing within 3 minutes of the first share.

#### Structured Proofs (3-Part Format)

- **Signal**: `co_amplification` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0601"})-[:SHARED {ts: "2026-12-08 07:22:16+00:00"}]->(:Post {id: "p01524"})-[:CONTAINS]->(:Link {url: "https://verite-direct.example.net/enquete-interdite-04"})`
  - **Part 2 (Metrics & Facts)**: 4 links amplified by the cluster; on `https://alerte-info-24.example.net/dossier-exclusif-01` 39 accounts shared within 3 min of the first share; on `https://alerte-info-24.example.net/revelations-choc-02` 37 accounts shared within 3 min of the first share; on `https://verite-direct.example.net/appel-partage-03` 36 accounts shared within 3 min of the first share; on `https://verite-direct.example.net/enquete-interdite-04` 36 accounts shared within 3 min of the first share. Max co-sharers for one account: 43.
  - **Part 3 (Justification)**: Relate measurement compared against `co_amplification`=20 (config/seuils.json). 45 flagged, 0 false positives, 0 missed. Score so far is 1/5 (signal 1 only) — the alert rule (score >= 3) needs signals 2–5.
- **Signal**: `communaute_fermee` *(source: relate — preliminary direct measurement, to be confirmed by the detection engine)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0601"})-[:FOLLOWS]->(:Account {id: "c0602"})`
  - **Part 2 (Metrics & Facts)**: 1484 internal `FOLLOWS` / 1549 outgoing (internal ratio 95.8%, external edges: 65, incoming: 0).
  - **Part 3 (Justification)**: Exceeds threshold `communaute_fermee`=0.8 (config/seuils.json) — pending confirmation by query 05 + calibration.
- **Signal**: `appareil_partage` *(source: relate — preliminary direct measurement)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0601"})-[:USES_DEVICE]->(:Device {id: "dev-0690"})`
  - **Part 2 (Metrics & Facts)**: 6 devices shared by the cluster (10 accounts on `dev-0690`, 9 accounts on `dev-0691`, 11 accounts on `dev-0692`, 10 accounts on `dev-0693`, 7 accounts on `dev-0694`, 7 accounts on `dev-0695`).
  - **Part 3 (Justification)**: Each device exceeds threshold `appareil_partage`=3 — pending confirmation by query 04 + calibration.
- **Signal**: `synchronisation_fenetres_24h` *(source: relate — preliminary direct measurement)*
  - **Part 1 (Relate Path)**: same share paths as co-amplification, with `SHARED.ts` timestamps.
  - **Part 2 (Metrics & Facts)**: per link, 39 accounts within 3 min of the first share; 37 accounts within 3 min of the first share; 36 accounts within 3 min of the first share; 36 accounts within 3 min of the first share.
  - **Part 3 (Justification)**: Repeated tight bursts across 4 links — pending confirmation by query 02 + calibration.
- **Signal**: `rafale_creation` *(source: relate — preliminary direct measurement)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0601", created_at: "2026-12-06 02:10:18+00:00"}) .. (:Account {id: "c0645", created_at: "2026-12-06 02:34:34+00:00"})`
  - **Part 2 (Metrics & Facts)**: 45/45 cluster accounts created within one day (total span 24 min, 2026-12-06 02:10:18+00:00 to 2026-12-06 02:34:34+00:00).
  - **Part 3 (Justification)**: Exceeds threshold `rafale_creation`=10 creations in a day — pending confirmation by query 03 + calibration.

#### Per-Account Evidence Details

- `c0601` (@info_flash_01) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/revelations-choc-02); created_at=2026-12-06 02:23:37+00:00
- `c0602` (@echo_libre_02) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:18:25+00:00
- `c0603` (@actu_direct_03) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:30:03+00:00
- `c0604` (@citoyen_alerte_04) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:11:44+00:00
- `c0605` (@voix_reelle_05) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:22:57+00:00
- `c0606` (@pulse_news_06) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:27:19+00:00
- `c0607` (@info_flash_07) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:34:34+00:00
- `c0608` (@echo_libre_08) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:28:34+00:00
- `c0609` (@actu_direct_09) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:16:45+00:00
- `c0610` (@citoyen_alerte_10) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:12:08+00:00
- `c0611` (@voix_reelle_11) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:23:18+00:00
- `c0612` (@pulse_news_12) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:24:26+00:00
- `c0613` (@info_flash_13) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:15:05+00:00
- `c0614` (@echo_libre_14) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:15:42+00:00
- `c0615` (@actu_direct_15) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:18:44+00:00
- `c0616` (@citoyen_alerte_16) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:23:43+00:00
- `c0617` (@voix_reelle_17) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:10:18+00:00
- `c0618` (@pulse_news_18) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:23:23+00:00
- `c0619` (@info_flash_19) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:34:16+00:00
- `c0620` (@echo_libre_20) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:30:18+00:00
- `c0621` (@actu_direct_21) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:18:29+00:00
- `c0622` (@citoyen_alerte_22) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:20:42+00:00
- `c0623` (@voix_reelle_23) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:14:52+00:00
- `c0624` (@pulse_news_24) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:23:49+00:00
- `c0625` (@info_flash_25) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:18:35+00:00
- `c0626` (@echo_libre_26) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:23:18+00:00
- `c0627` (@actu_direct_27) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:18:16+00:00
- `c0628` (@citoyen_alerte_28) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:16:42+00:00
- `c0629` (@voix_reelle_29) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:29:28+00:00
- `c0630` (@pulse_news_30) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:14:12+00:00
- `c0631` (@info_flash_31) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:16:01+00:00
- `c0632` (@echo_libre_32) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:24:45+00:00
- `c0633` (@actu_direct_33) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:22:35+00:00
- `c0634` (@citoyen_alerte_34) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:24:38+00:00
- `c0635` (@voix_reelle_35) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:13:44+00:00
- `c0636` (@pulse_news_36) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:12:41+00:00
- `c0637` (@info_flash_37) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:12:23+00:00
- `c0638` (@echo_libre_38) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:27:25+00:00
- `c0639` (@actu_direct_39) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:11:04+00:00
- `c0640` (@citoyen_alerte_40) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:19:33+00:00
- `c0641` (@voix_reelle_41) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:16:34+00:00
- `c0642` (@pulse_news_42) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:27:31+00:00
- `c0643` (@info_flash_43) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:15:35+00:00
- `c0644` (@echo_libre_44) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:20:28+00:00
- `c0645` (@actu_direct_45) — score `1` : `co_amplification=43` (url=https://alerte-info-24.example.net/dossier-exclusif-01); created_at=2026-12-06 02:31:48+00:00

## What Is Still Missing

- Signals 2–5 queries + verdicts (`signaux.jsonl`, `verdicts.json`) — mamann, calibration 10 Dec.
- Discreet cluster B + decoys — Madix, freeze evening 9 Dec; then re-ingest and re-run this report.
- Full benchmark, multi-signal vs naive single-signal (agent/benchmark.py) — Bathily, 10 Dec.
- LLM analytical synthesis — Bathily's investigator agent. This draft's synthesis is deterministic measurements only.
- 2 stale unit tests to fix (suite 11/13 on v1) — Bathily, before submission.

## Reproduce

```sh
python ingest.py --corpus data/corpus --out data/faux-mouvement.rl --verify
python -m agent.benchmark  # once signals 2-5 exist
```

Submission deadline: 12 Dec 2026, 02:00 Dakar.
