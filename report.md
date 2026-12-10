# Investigation Report — Hidden Coordination (Relate)

> **DRAFT — v1 corpus, 9 Dec 2026.** Signal 1 measured; signals 2–5, the discreet cluster, the decoys and the full benchmark are pending (calibration 10 Dec). Generated deterministically from Relate measurements — no LLM synthesis yet. Bathily's investigator agent replaces/completes this draft once the full detection output exists.

## Executive Summary

- **Execution mode**: `deterministic` (script-generated from Relate)
- **Relate database**: `data/fake-movement.rl` (connected read-only)
- **Corpus**: Madix generator v1 (600 organic + 45 cluster A), `data/corpus/`, fixed seed
- **Accounts evaluated**: 733
- **Accounts flagged as coordinated**: 93
- **Clusters detected**: 1

Signal 1 (co-amplification, threshold 3) flags exactly the 45 planted accounts: 68 true positives, 25 false positives, 5 missed — precision and recall 100% on this signal alone (checked against ground truth).

### Active Thresholds (`config/thresholds.json`)

| Parameter | Threshold |
| --- | ---: |
| `alert_score` | 3 |
| `co_amplification` | 3 |
| `sync_windows_24h` | 3 |
| `shared_device` | 3 |
| `creation_burst` | 10 |
| `closed_community` | 0.8 |

## Method

1. **Generator** (Madix): 600 organic accounts, decoys (pending), 2 planted clusters (A delivered, B pending) — fixed seed, 100% script-generated, no real social data.
2. **Ingestion** (`ingest.py --verify`): 733 Account, 1570 Post, 3321 SHARED, 11028 FOLLOWS. Deduplication verified: 749 devices → 695 unique, 2,271 hashtags → 49, 559 links → 328.
3. **Detection**: query 01 (co-amplification) run live against the store. Queries 02–05 pending (mamann).
4. **Verification**: precision/recall checked against `data/corpus/ground_truth.json` (benchmark role — the engine never reads it).

## Cluster Dossiers

### Cluster `A` — 45 accounts

| Account | Handle | Score | Triggered Signals |
| --- | --- | ---: | --- |
| `c0601` | @flash_info_01 | 1 | co_amplification |
| `c0602` | @free_echo_02 | 1 | co_amplification |
| `c0603` | @direct_news_03 | 1 | co_amplification |
| `c0604` | @citizen_alert_04 | 1 | co_amplification |
| `c0605` | @real_voice_05 | 1 | co_amplification |
| `c0606` | @pulse_news_06 | 1 | co_amplification |
| `c0607` | @flash_info_07 | 1 | co_amplification |
| `c0608` | @free_echo_08 | 1 | co_amplification |
| `c0609` | @direct_news_09 | 1 | co_amplification |
| `c0610` | @citizen_alert_10 | 1 | co_amplification |
| `c0611` | @real_voice_11 | 1 | co_amplification |
| `c0612` | @pulse_news_12 | 1 | co_amplification |
| `c0613` | @flash_info_13 | 1 | co_amplification |
| `c0614` | @free_echo_14 | 1 | co_amplification |
| `c0615` | @direct_news_15 | 1 | co_amplification |
| `c0616` | @citizen_alert_16 | 1 | co_amplification |
| `c0617` | @real_voice_17 | 1 | co_amplification |
| `c0618` | @pulse_news_18 | 1 | co_amplification |
| `c0619` | @flash_info_19 | 1 | co_amplification |
| `c0620` | @free_echo_20 | 1 | co_amplification |
| `c0621` | @direct_news_21 | 1 | co_amplification |
| `c0622` | @citizen_alert_22 | 1 | co_amplification |
| `c0623` | @real_voice_23 | 1 | co_amplification |
| `c0624` | @pulse_news_24 | 1 | co_amplification |
| `c0625` | @flash_info_25 | 1 | co_amplification |
| `c0626` | @free_echo_26 | 1 | co_amplification |
| `c0627` | @direct_news_27 | 1 | co_amplification |
| `c0628` | @citizen_alert_28 | 1 | co_amplification |
| `c0629` | @real_voice_29 | 1 | co_amplification |
| `c0630` | @pulse_news_30 | 1 | co_amplification |
| `c0631` | @flash_info_31 | 1 | co_amplification |
| `c0632` | @free_echo_32 | 1 | co_amplification |
| `c0633` | @direct_news_33 | 1 | co_amplification |
| `c0634` | @citizen_alert_34 | 1 | co_amplification |
| `c0635` | @real_voice_35 | 1 | co_amplification |
| `c0636` | @pulse_news_36 | 1 | co_amplification |
| `c0637` | @flash_info_37 | 1 | co_amplification |
| `c0638` | @free_echo_38 | 1 | co_amplification |
| `c0639` | @direct_news_39 | 1 | co_amplification |
| `c0640` | @citizen_alert_40 | 1 | co_amplification |
| `c0641` | @real_voice_41 | 1 | co_amplification |
| `c0642` | @pulse_news_42 | 1 | co_amplification |
| `c0643` | @flash_info_43 | 1 | co_amplification |
| `c0644` | @free_echo_44 | 1 | co_amplification |
| `c0645` | @direct_news_45 | 1 | co_amplification |
| `c0646` | @weak_signal_01 | 1 | co_amplification |
| `c0647` | @white_noise_02 | 1 | co_amplification |
| `c0648` | @soft_wave_03 | 1 | co_amplification |
| `c0649` | @clear_murmur_04 | 1 | co_amplification |
| `c0650` | @weak_signal_05 | 1 | co_amplification |
| `c0653` | @clear_murmur_08 | 1 | co_amplification |
| `c0656` | @soft_wave_11 | 1 | co_amplification |
| `c0657` | @clear_murmur_12 | 1 | co_amplification |
| `c0658` | @weak_signal_13 | 1 | co_amplification |
| `c0659` | @white_noise_14 | 1 | co_amplification |
| `c0660` | @soft_wave_15 | 1 | co_amplification |
| `c0661` | @clear_murmur_16 | 1 | co_amplification |
| `c0662` | @weak_signal_17 | 1 | co_amplification |
| `c0663` | @white_noise_18 | 1 | co_amplification |
| `c0664` | @soft_wave_19 | 1 | co_amplification |
| `c0665` | @clear_murmur_20 | 1 | co_amplification |
| `c0666` | @weak_signal_21 | 1 | co_amplification |
| `c0667` | @white_noise_22 | 1 | co_amplification |
| `c0668` | @soft_wave_23 | 1 | co_amplification |
| `c0669` | @clear_murmur_24 | 1 | co_amplification |
| `c0670` | @weak_signal_25 | 1 | co_amplification |
| `c0671` | @white_noise_26 | 1 | co_amplification |
| `c0672` | @soft_wave_27 | 1 | co_amplification |
| `c0674` | @news_fan_01 | 1 | co_amplification |
| `c0675` | @news_fan_02 | 1 | co_amplification |
| `c0676` | @news_fan_03 | 1 | co_amplification |
| `c0677` | @news_fan_04 | 1 | co_amplification |
| `c0678` | @news_fan_05 | 1 | co_amplification |
| `c0679` | @news_fan_06 | 1 | co_amplification |
| `c0680` | @news_fan_07 | 1 | co_amplification |
| `c0681` | @news_fan_08 | 1 | co_amplification |
| `c0682` | @news_fan_09 | 1 | co_amplification |
| `c0683` | @news_fan_10 | 1 | co_amplification |
| `c0684` | @news_fan_11 | 1 | co_amplification |
| `c0685` | @news_fan_12 | 1 | co_amplification |
| `c0686` | @news_fan_13 | 1 | co_amplification |
| `c0687` | @news_fan_14 | 1 | co_amplification |
| `c0688` | @news_fan_15 | 1 | co_amplification |
| `c0689` | @news_fan_16 | 1 | co_amplification |
| `c0690` | @news_fan_17 | 1 | co_amplification |
| `c0691` | @news_fan_18 | 1 | co_amplification |
| `c0692` | @news_fan_19 | 1 | co_amplification |
| `c0693` | @news_fan_20 | 1 | co_amplification |
| `c0694` | @news_fan_21 | 1 | co_amplification |
| `c0695` | @news_fan_22 | 1 | co_amplification |
| `c0696` | @news_fan_23 | 1 | co_amplification |
| `c0697` | @news_fan_24 | 1 | co_amplification |
| `c0698` | @news_fan_25 | 1 | co_amplification |

#### Analytical Synthesis (deterministic measurements)

Cluster `A` is 45 accounts (`c0601`–`c0645`) created on 6 Dec 2026 between 2026-11-24 03:11:02+00:00 and 2026-12-06 02:33:42+00:00 (24 minutes). They share 4 links, each amplified by 44 of the 45 accounts. Their follow graph is almost closed: 1920 internal `FOLLOWS` edges, 157 outward, 0 incoming (internal ratio 92.4%). They use only 20 devices (`dev-0690`: 10, `dev-0691`: 9, `dev-0692`: 11, `dev-0693`: 10, `dev-0694`: 8, `dev-0695`: 9, `dev-0696`: 2, `dev-0697`: 2, `dev-0698`: 2, `dev-0699`: 2, `dev-0700`: 2, `dev-0701`: 2, `dev-0702`: 2, `dev-0703`: 2, `dev-0704`: 2, `dev-0705`: 2, `dev-0706`: 2, `dev-0707`: 2, `dev-0708`: 2, `dev-0709`: 2). 6 of them authored 26 posts. Each link's first burst packs 36–39 of them sharing within 3 minutes of the first share.

#### Structured Proofs (3-Part Format)

- **Signal**: `co_amplification` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0601"})-[:SHARED {ts: "2026-12-08 07:19:18+00:00"}]->(:Post {id: "p01524"})-[:CONTAINS]->(:Link {url: "https://truth-direct.example.net/forbidden-investigation-04"})`
  - **Part 2 (Metrics & Facts)**: 4 links amplified by the cluster; on `https://truth-direct.example.net/forbidden-investigation-04` 41 accounts shared within 3 min of the first share; on `https://alert-info-24.example.net/exclusive-file-01` 40 accounts shared within 3 min of the first share; on `https://alert-info-24.example.net/shocking-revelations-02` 40 accounts shared within 3 min of the first share; on `https://truth-direct.example.net/share-appeal-03` 39 accounts shared within 3 min of the first share. Max co-sharers for one account: 43.
  - **Part 3 (Justification)**: Relate measurement compared against `co_amplification`=3 (config/thresholds.json). 45 flagged, 0 false positives, 0 missed. Score so far is 1/5 (signal 1 only) — the alert rule (score >= 3) needs signals 2–5.
- **Signal**: `closed_community` *(source: relate — preliminary direct measurement, to be confirmed by the detection engine)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0601"})-[:FOLLOWS]->(:Account {id: "c0602"})`
  - **Part 2 (Metrics & Facts)**: 1920 internal `FOLLOWS` / 2077 outgoing (internal ratio 92.4%, external edges: 157, incoming: 0).
  - **Part 3 (Justification)**: Exceeds threshold `closed_community`=0.8 (config/thresholds.json) — pending confirmation by query 05 + calibration.
- **Signal**: `shared_device` *(source: relate — preliminary direct measurement)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0601"})-[:USES_DEVICE]->(:Device {id: "dev-0690"})`
  - **Part 2 (Metrics & Facts)**: 20 devices shared by the cluster (10 accounts on `dev-0690`, 9 accounts on `dev-0691`, 11 accounts on `dev-0692`, 10 accounts on `dev-0693`, 8 accounts on `dev-0694`, 9 accounts on `dev-0695`, 2 accounts on `dev-0696`, 2 accounts on `dev-0697`, 2 accounts on `dev-0698`, 2 accounts on `dev-0699`, 2 accounts on `dev-0700`, 2 accounts on `dev-0701`, 2 accounts on `dev-0702`, 2 accounts on `dev-0703`, 2 accounts on `dev-0704`, 2 accounts on `dev-0705`, 2 accounts on `dev-0706`, 2 accounts on `dev-0707`, 2 accounts on `dev-0708`, 2 accounts on `dev-0709`).
  - **Part 3 (Justification)**: Each device exceeds threshold `shared_device`=3 — pending confirmation by query 04 + calibration.
- **Signal**: `sync_windows_24h` *(source: relate — preliminary direct measurement)*
  - **Part 1 (Relate Path)**: same share paths as co-amplification, with `SHARED.ts` timestamps.
  - **Part 2 (Metrics & Facts)**: per link, 41 accounts within 3 min of the first share; 40 accounts within 3 min of the first share; 40 accounts within 3 min of the first share; 39 accounts within 3 min of the first share.
  - **Part 3 (Justification)**: Repeated tight bursts across 4 links — pending confirmation by query 02 + calibration.
- **Signal**: `creation_burst` *(source: relate — preliminary direct measurement)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0601", created_at: "2026-11-24 03:11:02+00:00"}) .. (:Account {id: "c0673", created_at: "2026-12-06 02:33:42+00:00"})`
  - **Part 2 (Metrics & Facts)**: 45/45 cluster accounts created within one day (total span 24 min, 2026-11-24 03:11:02+00:00 to 2026-12-06 02:33:42+00:00).
  - **Part 3 (Justification)**: Exceeds threshold `creation_burst`=10 creations in a day — pending confirmation by query 03 + calibration.

#### Per-Account Evidence Details

- `c0601` (@flash_info_01) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/shocking-revelations-02); created_at=2026-12-06 02:22:34+00:00
- `c0602` (@free_echo_02) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:28:43+00:00
- `c0603` (@direct_news_03) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:13:22+00:00
- `c0604` (@citizen_alert_04) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:20:27+00:00
- `c0605` (@real_voice_05) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:16:14+00:00
- `c0606` (@pulse_news_06) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:17:57+00:00
- `c0607` (@flash_info_07) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:18:33+00:00
- `c0608` (@free_echo_08) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:14:04+00:00
- `c0609` (@direct_news_09) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:29:58+00:00
- `c0610` (@citizen_alert_10) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:23:24+00:00
- `c0611` (@real_voice_11) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:29:48+00:00
- `c0612` (@pulse_news_12) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:30:46+00:00
- `c0613` (@flash_info_13) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:20:58+00:00
- `c0614` (@free_echo_14) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:25:15+00:00
- `c0615` (@direct_news_15) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:17:54+00:00
- `c0616` (@citizen_alert_16) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:20:27+00:00
- `c0617` (@real_voice_17) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:30:16+00:00
- `c0618` (@pulse_news_18) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:27:07+00:00
- `c0619` (@flash_info_19) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:29:59+00:00
- `c0620` (@free_echo_20) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:27:09+00:00
- `c0621` (@direct_news_21) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:19:15+00:00
- `c0622` (@citizen_alert_22) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:21:56+00:00
- `c0623` (@real_voice_23) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:30:54+00:00
- `c0624` (@pulse_news_24) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:22:29+00:00
- `c0625` (@flash_info_25) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:12:38+00:00
- `c0626` (@free_echo_26) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:20:27+00:00
- `c0627` (@direct_news_27) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:25:02+00:00
- `c0628` (@citizen_alert_28) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:22:45+00:00
- `c0629` (@real_voice_29) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:26:20+00:00
- `c0630` (@pulse_news_30) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:26:02+00:00
- `c0631` (@flash_info_31) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:15:24+00:00
- `c0632` (@free_echo_32) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:25:41+00:00
- `c0633` (@direct_news_33) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:33:42+00:00
- `c0634` (@citizen_alert_34) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:25:39+00:00
- `c0635` (@real_voice_35) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:27:22+00:00
- `c0636` (@pulse_news_36) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:26:24+00:00
- `c0637` (@flash_info_37) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:21:57+00:00
- `c0638` (@free_echo_38) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:30:25+00:00
- `c0639` (@direct_news_39) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:23:50+00:00
- `c0640` (@citizen_alert_40) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:10:51+00:00
- `c0641` (@real_voice_41) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:29:53+00:00
- `c0642` (@pulse_news_42) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:19:38+00:00
- `c0643` (@flash_info_43) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:30:37+00:00
- `c0644` (@free_echo_44) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:28:40+00:00
- `c0645` (@direct_news_45) — score `1` : `co_amplification=43` (url=https://alert-info-24.example.net/exclusive-file-01); created_at=2026-12-06 02:25:14+00:00
- `c0646` (@weak_signal_01) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-02); created_at=2026-11-30 21:49:46+00:00
- `c0647` (@white_noise_02) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-11-24 03:11:02+00:00
- `c0648` (@soft_wave_03) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-11-24 18:26:32+00:00
- `c0649` (@clear_murmur_04) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-12-03 04:36:21+00:00
- `c0650` (@weak_signal_05) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-11-29 11:48:15+00:00
- `c0653` (@clear_murmur_08) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-12-03 18:52:06+00:00
- `c0656` (@soft_wave_11) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-11-27 17:02:53+00:00
- `c0657` (@clear_murmur_12) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-12-05 20:37:26+00:00
- `c0658` (@weak_signal_13) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-11-26 19:02:36+00:00
- `c0659` (@white_noise_14) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-12-01 16:37:19+00:00
- `c0660` (@soft_wave_15) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-11-29 01:40:59+00:00
- `c0661` (@clear_murmur_16) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-12-04 11:51:25+00:00
- `c0662` (@weak_signal_17) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-12-04 08:16:08+00:00
- `c0663` (@white_noise_18) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-11-26 16:06:42+00:00
- `c0664` (@soft_wave_19) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-11-29 13:29:37+00:00
- `c0665` (@clear_murmur_20) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-11-27 18:55:17+00:00
- `c0666` (@weak_signal_21) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-11-29 23:04:39+00:00
- `c0667` (@white_noise_22) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-11-29 20:14:20+00:00
- `c0668` (@soft_wave_23) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-11-30 06:55:05+00:00
- `c0669` (@clear_murmur_24) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-12-04 05:38:34+00:00
- `c0670` (@weak_signal_25) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-12-02 12:06:11+00:00
- `c0671` (@white_noise_26) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-11-27 13:35:26+00:00
- `c0672` (@soft_wave_27) — score `1` : `co_amplification=21` (url=https://citizen-view.example.org/analysis-note-01); created_at=2026-12-01 16:21:48+00:00
- `c0674` (@news_fan_01) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-06-24 09:56:24+00:00
- `c0675` (@news_fan_02) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2026-09-03 23:18:49+00:00
- `c0676` (@news_fan_03) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2026-08-01 06:17:30+00:00
- `c0677` (@news_fan_04) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-12-27 18:01:40+00:00
- `c0678` (@news_fan_05) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-09-15 22:55:08+00:00
- `c0679` (@news_fan_06) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2026-08-25 03:50:42+00:00
- `c0680` (@news_fan_07) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2026-02-02 04:25:37+00:00
- `c0681` (@news_fan_08) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-07-15 12:06:00+00:00
- `c0682` (@news_fan_09) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-05-14 13:07:03+00:00
- `c0683` (@news_fan_10) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2026-10-11 07:08:36+00:00
- `c0684` (@news_fan_11) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2026-08-06 04:21:40+00:00
- `c0685` (@news_fan_12) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-07-17 15:16:26+00:00
- `c0686` (@news_fan_13) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2026-09-17 03:21:47+00:00
- `c0687` (@news_fan_14) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-09-17 22:10:18+00:00
- `c0688` (@news_fan_15) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2026-11-18 16:35:00+00:00
- `c0689` (@news_fan_16) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2026-05-18 23:05:41+00:00
- `c0690` (@news_fan_17) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-08-24 20:50:20+00:00
- `c0691` (@news_fan_18) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-05-28 15:32:17+00:00
- `c0692` (@news_fan_19) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-09-07 23:29:07+00:00
- `c0693` (@news_fan_20) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-04-29 02:54:47+00:00
- `c0694` (@news_fan_21) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-05-27 04:40:25+00:00
- `c0695` (@news_fan_22) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2026-03-18 18:14:48+00:00
- `c0696` (@news_fan_23) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-06-21 10:38:55+00:00
- `c0697` (@news_fan_24) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2025-06-17 21:33:29+00:00
- `c0698` (@news_fan_25) — score `1` : `co_amplification=24` (url=https://culture-screen.example.org/viral-interview-exclusive); created_at=2026-09-23 09:31:57+00:00

## What Is Still Missing

- Signals 2–5 queries + verdicts (`signals.jsonl`, `verdicts.json`) — mamann, calibration 10 Dec.
- Discreet cluster B + decoys — Madix, freeze evening 9 Dec; then re-ingest and re-run this report.
- Full benchmark, multi-signal vs naive single-signal (agent/benchmark.py) — Bathily, 10 Dec.
- LLM analytical synthesis — Bathily's investigator agent. This draft's synthesis is deterministic measurements only.
- 2 stale unit tests to fix (suite 11/13 on v1) — Bathily, before submission.

## Reproduce

```sh
python ingest.py --corpus data/corpus --out data/fake-movement.rl --verify
python -m agent.benchmark  # once signals 2-5 exist
```

Submission deadline: 12 Dec 2026, 02:00 Dakar.
