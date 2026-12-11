# Investigation Report — Hidden Coordination (Relate)

## Executive Summary

- **Execution mode**: `deterministic`
- **Relate database**: `data/fake-movement.rl` (connected read-only)
- **Accounts evaluated**: 733
- **Accounts flagged as coordinated**: 68
- **Clusters detected**: 2

### Active Thresholds (`config/thresholds.json`)

| Parameter | Threshold |
| --- | ---: |
| `alert_score` | 2 |
| `co_amplification` | 3 |
| `sync_windows_24h` | 3 |
| `shared_device` | 3 |
| `creation_burst` | 10 |
| `closed_community` | 0.3 |

## Cluster Dossiers

### Cluster `core_cell` — 45 accounts

#### Structured Proofs (3-Part Format)

- **Signal**: `co_amplification` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0604"})-[:POSTED]->(:Post {id: "p01512"})<-[:SHARED {ts: "2026-12-06T19:10:17"}]-(:Account {id: "c0613"}) ; (:Post {id: "p01512"})-[:CONTAINS]->(:Link {url: "https://truth-direct.example.net/forbidden-investigation-04"})`
  - **Part 2 (Metrics & Facts)**: 16 post(s) amplified by the cluster; on `p01512` (link `https://truth-direct.example.net/forbidden-investigation-04`, hashtag `#boycott2026`), 41 cluster accounts shared within 72 s (median inter-share delta: 1.0 s). Examples: `c0613` (2026-12-06T19:10:17), `c0612` (2026-12-06T19:11:29).
  - **Part 3 (Justification)**: Relate measurement compared against `co_amplification`=3 and `sync_windows_24h`=3 (config/thresholds.json); converges with closed_community, creation_burst, shared_device, sync_windows_24h (score >= alert_score=2).
- **Signal**: `closed_community` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0601"})-[:FOLLOWS]->(:Account {id: "c0603"})`
  - **Part 2 (Metrics & Facts)**: 1500 internal `FOLLOWS` edges / 1577 outgoing (internal ratio: 95.12%, internal density: 75.76%, external edges: 77). Examples: `c0601` -> `c0603`, `c0601` -> `c0604`.
  - **Part 3 (Justification)**: Exceeds threshold `closed_community`=0.3 read from config/thresholds.json; converges with co_amplification, creation_burst, shared_device, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0601"})-[:USES_DEVICE]->(:Device {id: "dev-0690"})<-[:USES_DEVICE]-(:Account {id: "c0607"})`
  - **Part 2 (Metrics & Facts)**: 9 cluster accounts share `dev-0690` (external co-users outside cluster: 0). Examples: `c0601` (@flash_info_01), `c0607` (@flash_info_07).
  - **Part 3 (Justification)**: Exceeds threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0601"})-[:USES_DEVICE]->(:Device {id: "dev-0691"})<-[:USES_DEVICE]-(:Account {id: "c0602"})`
  - **Part 2 (Metrics & Facts)**: 11 cluster accounts share `dev-0691` (external co-users outside cluster: 0). Examples: `c0601` (@flash_info_01), `c0602` (@free_echo_02).
  - **Part 3 (Justification)**: Exceeds threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0603"})-[:USES_DEVICE]->(:Device {id: "dev-0692"})<-[:USES_DEVICE]-(:Account {id: "c0609"})`
  - **Part 2 (Metrics & Facts)**: 10 cluster accounts share `dev-0692` (external co-users outside cluster: 0). Examples: `c0603` (@direct_news_03), `c0609` (@direct_news_09).
  - **Part 3 (Justification)**: Exceeds threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0604"})-[:USES_DEVICE]->(:Device {id: "dev-0693"})<-[:USES_DEVICE]-(:Account {id: "c0610"})`
  - **Part 2 (Metrics & Facts)**: 7 cluster accounts share `dev-0693` (external co-users outside cluster: 0). Examples: `c0604` (@citizen_alert_04), `c0610` (@citizen_alert_10).
  - **Part 3 (Justification)**: Exceeds threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0605"})-[:USES_DEVICE]->(:Device {id: "dev-0694"})<-[:USES_DEVICE]-(:Account {id: "c0611"})`
  - **Part 2 (Metrics & Facts)**: 9 cluster accounts share `dev-0694` (external co-users outside cluster: 0). Examples: `c0605` (@real_voice_05), `c0611` (@real_voice_11).
  - **Part 3 (Justification)**: Exceeds threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0606"})-[:USES_DEVICE]->(:Device {id: "dev-0695"})<-[:USES_DEVICE]-(:Account {id: "c0611"})`
  - **Part 2 (Metrics & Facts)**: 9 cluster accounts share `dev-0695` (external co-users outside cluster: 0). Examples: `c0606` (@pulse_news_06), `c0611` (@real_voice_11).
  - **Part 3 (Justification)**: Exceeds threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `creation_burst` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0639", created_at: "2026-12-06T02:10:51"}) .. (:Account {id: "c0632", created_at: "2026-12-06T02:33:42"})`
  - **Part 2 (Metrics & Facts)**: 45/45 cluster accounts created within a 24h window (total span: 1371 s / 22.9 min, from 2026-12-06T02:10:51 to 2026-12-06T02:33:42). Examples: `c0639` (@direct_news_39), `c0632` (@free_echo_32).
  - **Part 3 (Justification)**: Exceeds threshold `creation_burst`=10 read from config/thresholds.json; converges with closed_community, co_amplification, shared_device, sync_windows_24h (score >= alert_score=2).

<details><summary>Cluster accounts & per-account evidence (45 accounts)</summary>

| Account | Handle | Observed Role | Score | Triggered Signals |
| --- | --- | --- | ---: | --- |
| `c0601` | @flash_info_01 | `source` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0602` | @free_echo_02 | `source` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0603` | @direct_news_03 | `source` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0604` | @citizen_alert_04 | `source` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0605` | @real_voice_05 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0606` | @pulse_news_06 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0607` | @flash_info_07 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0608` | @free_echo_08 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0609` | @direct_news_09 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0610` | @citizen_alert_10 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0611` | @real_voice_11 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0612` | @pulse_news_12 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0613` | @flash_info_13 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0614` | @free_echo_14 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0615` | @direct_news_15 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0616` | @citizen_alert_16 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0617` | @real_voice_17 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0618` | @pulse_news_18 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0619` | @flash_info_19 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0620` | @free_echo_20 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0621` | @direct_news_21 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0622` | @citizen_alert_22 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0623` | @real_voice_23 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0624` | @pulse_news_24 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0625` | @flash_info_25 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0626` | @free_echo_26 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0627` | @direct_news_27 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0628` | @citizen_alert_28 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0629` | @real_voice_29 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0630` | @pulse_news_30 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0631` | @flash_info_31 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0632` | @free_echo_32 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0633` | @direct_news_33 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0634` | @citizen_alert_34 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0635` | @real_voice_35 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0636` | @pulse_news_36 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0637` | @flash_info_37 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0638` | @free_echo_38 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0639` | @direct_news_39 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0640` | @citizen_alert_40 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0641` | @real_voice_41 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0642` | @pulse_news_42 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0643` | @flash_info_43 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0644` | @free_echo_44 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |
| `c0645` | @direct_news_45 | `amplifier` | 5 | co_amplification, sync_windows_24h, shared_device, creation_burst, closed_community |

#### Per-Account Evidence Details

- `c0601` (@flash_info_01) — score `5` : `co_amplification=65`; `sync_windows_24h=10`; `creation_burst=46`; `shared_device=11`; `closed_community=0.7741935483870968`
- `c0602` (@free_echo_02) — score `5` : `co_amplification=66`; `sync_windows_24h=11`; `creation_burst=46`; `shared_device=11`; `closed_community=0.7352941176470589`
- `c0603` (@direct_news_03) — score `5` : `co_amplification=66`; `sync_windows_24h=12`; `creation_burst=46`; `shared_device=10`; `closed_community=0.6923076923076923`
- `c0604` (@citizen_alert_04) — score `5` : `co_amplification=66`; `sync_windows_24h=12`; `creation_burst=46`; `shared_device=7`; `closed_community=0.5833333333333334`
- `c0605` (@real_voice_05) — score `5` : `co_amplification=66`; `sync_windows_24h=16`; `creation_burst=46`; `shared_device=9`; `closed_community=0.8108108108108109`
- `c0606` (@pulse_news_06) — score `5` : `co_amplification=66`; `sync_windows_24h=15`; `creation_burst=46`; `shared_device=9`; `closed_community=0.7058823529411765`
- `c0607` (@flash_info_07) — score `5` : `co_amplification=66`; `sync_windows_24h=14`; `creation_burst=46`; `shared_device=9`; `closed_community=0.85`
- `c0608` (@free_echo_08) — score `5` : `co_amplification=66`; `sync_windows_24h=12`; `creation_burst=46`; `shared_device=11`; `closed_community=0.6944444444444444`
- `c0609` (@direct_news_09) — score `5` : `co_amplification=66`; `sync_windows_24h=16`; `creation_burst=46`; `shared_device=10`; `closed_community=0.7714285714285715`
- `c0610` (@citizen_alert_10) — score `5` : `co_amplification=66`; `sync_windows_24h=14`; `creation_burst=46`; `shared_device=7`; `closed_community=0.7419354838709677`
- `c0611` (@real_voice_11) — score `5` : `co_amplification=66`; `sync_windows_24h=15`; `creation_burst=46`; `shared_device=9`; `closed_community=0.7142857142857143`
- `c0612` (@pulse_news_12) — score `5` : `co_amplification=66`; `sync_windows_24h=13`; `creation_burst=46`; `shared_device=9`; `closed_community=0.7777777777777778`
- `c0613` (@flash_info_13) — score `5` : `co_amplification=66`; `sync_windows_24h=14`; `creation_burst=46`; `shared_device=9`; `closed_community=0.8048780487804879`
- `c0614` (@free_echo_14) — score `5` : `co_amplification=66`; `sync_windows_24h=15`; `creation_burst=46`; `shared_device=11`; `closed_community=0.6285714285714286`
- `c0615` (@direct_news_15) — score `5` : `co_amplification=66`; `sync_windows_24h=13`; `creation_burst=46`; `shared_device=10`; `closed_community=0.7419354838709677`
- `c0616` (@citizen_alert_16) — score `5` : `co_amplification=66`; `sync_windows_24h=15`; `creation_burst=46`; `shared_device=7`; `closed_community=0.5882352941176471`
- `c0617` (@real_voice_17) — score `5` : `co_amplification=66`; `sync_windows_24h=14`; `creation_burst=46`; `shared_device=9`; `closed_community=0.75`
- `c0618` (@pulse_news_18) — score `5` : `co_amplification=66`; `sync_windows_24h=15`; `creation_burst=46`; `shared_device=9`; `closed_community=0.7241379310344828`
- `c0619` (@flash_info_19) — score `5` : `co_amplification=66`; `sync_windows_24h=14`; `creation_burst=46`; `shared_device=9`; `closed_community=0.7714285714285715`
- `c0620` (@free_echo_20) — score `5` : `co_amplification=66`; `sync_windows_24h=13`; `creation_burst=46`; `shared_device=11`; `closed_community=0.8285714285714286`
- `c0621` (@direct_news_21) — score `5` : `co_amplification=66`; `sync_windows_24h=15`; `creation_burst=46`; `shared_device=10`; `closed_community=0.75`
- `c0622` (@citizen_alert_22) — score `5` : `co_amplification=66`; `sync_windows_24h=15`; `creation_burst=46`; `shared_device=9`; `closed_community=0.78125`
- `c0623` (@real_voice_23) — score `5` : `co_amplification=66`; `sync_windows_24h=12`; `creation_burst=46`; `shared_device=9`; `closed_community=0.6363636363636364`
- `c0624` (@pulse_news_24) — score `5` : `co_amplification=66`; `sync_windows_24h=14`; `creation_burst=46`; `shared_device=9`; `closed_community=0.65625`
- `c0625` (@flash_info_25) — score `5` : `co_amplification=66`; `sync_windows_24h=15`; `creation_burst=46`; `shared_device=11`; `closed_community=0.775`
- `c0626` (@free_echo_26) — score `5` : `co_amplification=66`; `sync_windows_24h=14`; `creation_burst=46`; `shared_device=11`; `closed_community=0.6875`
- `c0627` (@direct_news_27) — score `5` : `co_amplification=66`; `sync_windows_24h=13`; `creation_burst=46`; `shared_device=10`; `closed_community=0.525`
- `c0628` (@citizen_alert_28) — score `5` : `co_amplification=66`; `sync_windows_24h=16`; `creation_burst=46`; `shared_device=7`; `closed_community=0.7692307692307693`
- `c0629` (@real_voice_29) — score `5` : `co_amplification=66`; `sync_windows_24h=15`; `creation_burst=46`; `shared_device=9`; `closed_community=0.6857142857142857`
- `c0630` (@pulse_news_30) — score `5` : `co_amplification=66`; `sync_windows_24h=14`; `creation_burst=46`; `shared_device=9`; `closed_community=0.7631578947368421`
- `c0631` (@flash_info_31) — score `5` : `co_amplification=66`; `sync_windows_24h=14`; `creation_burst=46`; `shared_device=9`; `closed_community=0.8918918918918919`
- `c0632` (@free_echo_32) — score `5` : `co_amplification=66`; `sync_windows_24h=15`; `creation_burst=46`; `shared_device=11`; `closed_community=0.7105263157894737`
- `c0633` (@direct_news_33) — score `5` : `co_amplification=66`; `sync_windows_24h=15`; `creation_burst=46`; `shared_device=10`; `closed_community=0.6764705882352942`
- `c0634` (@citizen_alert_34) — score `5` : `co_amplification=66`; `sync_windows_24h=15`; `creation_burst=46`; `shared_device=7`; `closed_community=0.8235294117647058`
- `c0635` (@real_voice_35) — score `5` : `co_amplification=66`; `sync_windows_24h=11`; `creation_burst=46`; `shared_device=9`; `closed_community=0.6285714285714286`
- `c0636` (@pulse_news_36) — score `5` : `co_amplification=66`; `sync_windows_24h=16`; `creation_burst=46`; `shared_device=9`; `closed_community=0.6451612903225806`
- `c0637` (@flash_info_37) — score `5` : `co_amplification=66`; `sync_windows_24h=12`; `creation_burst=46`; `shared_device=9`; `closed_community=0.5945945945945946`
- `c0638` (@free_echo_38) — score `5` : `co_amplification=66`; `sync_windows_24h=13`; `creation_burst=46`; `shared_device=11`; `closed_community=0.7352941176470589`
- `c0639` (@direct_news_39) — score `5` : `co_amplification=66`; `sync_windows_24h=16`; `creation_burst=46`; `shared_device=10`; `closed_community=0.6486486486486487`
- `c0640` (@citizen_alert_40) — score `5` : `co_amplification=66`; `sync_windows_24h=14`; `creation_burst=46`; `shared_device=9`; `closed_community=0.6363636363636364`
- `c0641` (@real_voice_41) — score `5` : `co_amplification=66`; `sync_windows_24h=13`; `creation_burst=46`; `shared_device=9`; `closed_community=0.8`
- `c0642` (@pulse_news_42) — score `5` : `co_amplification=66`; `sync_windows_24h=15`; `creation_burst=46`; `shared_device=9`; `closed_community=0.8055555555555556`
- `c0643` (@flash_info_43) — score `5` : `co_amplification=66`; `sync_windows_24h=13`; `creation_burst=46`; `shared_device=11`; `closed_community=0.6060606060606061`
- `c0644` (@free_echo_44) — score `5` : `co_amplification=66`; `sync_windows_24h=14`; `creation_burst=46`; `shared_device=11`; `closed_community=0.6388888888888888`
- `c0645` (@direct_news_45) — score `5` : `co_amplification=66`; `sync_windows_24h=14`; `creation_burst=46`; `shared_device=10`; `closed_community=0.7948717948717948`

</details>

### Cluster `stealth_cell` — 23 accounts

#### Structured Proofs (3-Part Format)

- **Signal**: `co_amplification` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0646"})-[:POSTED]->(:Post {id: "p01527"})<-[:SHARED {ts: "2026-12-07T00:05:51"}]-(:Account {id: "c0663"}) ; (:Post {id: "p01527"})-[:CONTAINS]->(:Link {url: "https://alert-info-24.example.net/exclusive-file-01"})`
  - **Part 2 (Metrics & Facts)**: 9 post(s) amplified by the cluster; on `p01527` (link `https://alert-info-24.example.net/exclusive-file-01`, hashtag `#greenfile`), 23 cluster accounts shared within 12708 s (median inter-share delta: 612.5 s). Examples: `c0663` (2026-12-07T00:05:51), `c0662` (2026-12-07T03:37:39).
  - **Part 3 (Justification)**: Relate measurement compared against `co_amplification`=3 and `sync_windows_24h`=3 (config/thresholds.json); converges with closed_community, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `closed_community` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0647"})-[:FOLLOWS]->(:Account {id: "c0649"})`
  - **Part 2 (Metrics & Facts)**: 284 internal `FOLLOWS` edges / 423 outgoing (internal ratio: 67.14%, internal density: 56.13%, external edges: 139). Examples: `c0647` -> `c0649`, `c0647` -> `c0652`.
  - **Part 3 (Justification)**: Exceeds threshold `closed_community`=0.3 read from config/thresholds.json; converges with co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).

<details><summary>Sub-threshold graph observations (11)</summary>

- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0647"})-[:USES_DEVICE]->(:Device {id: "dev-0697"})<-[:USES_DEVICE]-(:Account {id: "c0661"})`
  - **Part 2 (Metrics & Facts)**: 2 cluster accounts share `dev-0697` (external co-users outside cluster: 0). Examples: `c0647` (@white_noise_02), `c0661` (@clear_murmur_16).
  - **Part 3 (Justification)**: Below threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0648"})-[:USES_DEVICE]->(:Device {id: "dev-0698"})<-[:USES_DEVICE]-(:Account {id: "c0662"})`
  - **Part 2 (Metrics & Facts)**: 2 cluster accounts share `dev-0698` (external co-users outside cluster: 0). Examples: `c0648` (@soft_wave_03), `c0662` (@weak_signal_17).
  - **Part 3 (Justification)**: Below threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0649"})-[:USES_DEVICE]->(:Device {id: "dev-0699"})<-[:USES_DEVICE]-(:Account {id: "c0663"})`
  - **Part 2 (Metrics & Facts)**: 2 cluster accounts share `dev-0699` (external co-users outside cluster: 0). Examples: `c0649` (@clear_murmur_04), `c0663` (@white_noise_18).
  - **Part 3 (Justification)**: Below threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0650"})-[:USES_DEVICE]->(:Device {id: "dev-0700"})<-[:USES_DEVICE]-(:Account {id: "c0664"})`
  - **Part 2 (Metrics & Facts)**: 2 cluster accounts share `dev-0700` (external co-users outside cluster: 0). Examples: `c0650` (@weak_signal_05), `c0664` (@soft_wave_19).
  - **Part 3 (Justification)**: Below threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0652"})-[:USES_DEVICE]->(:Device {id: "dev-0702"})<-[:USES_DEVICE]-(:Account {id: "c0666"})`
  - **Part 2 (Metrics & Facts)**: 2 cluster accounts share `dev-0702` (external co-users outside cluster: 0). Examples: `c0652` (@soft_wave_07), `c0666` (@weak_signal_21).
  - **Part 3 (Justification)**: Below threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0653"})-[:USES_DEVICE]->(:Device {id: "dev-0703"})<-[:USES_DEVICE]-(:Account {id: "c0667"})`
  - **Part 2 (Metrics & Facts)**: 2 cluster accounts share `dev-0703` (external co-users outside cluster: 0). Examples: `c0653` (@clear_murmur_08), `c0667` (@white_noise_22).
  - **Part 3 (Justification)**: Below threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0654"})-[:USES_DEVICE]->(:Device {id: "dev-0704"})<-[:USES_DEVICE]-(:Account {id: "c0668"})`
  - **Part 2 (Metrics & Facts)**: 2 cluster accounts share `dev-0704` (external co-users outside cluster: 0). Examples: `c0654` (@weak_signal_09), `c0668` (@soft_wave_23).
  - **Part 3 (Justification)**: Below threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0656"})-[:USES_DEVICE]->(:Device {id: "dev-0706"})<-[:USES_DEVICE]-(:Account {id: "c0670"})`
  - **Part 2 (Metrics & Facts)**: 2 cluster accounts share `dev-0706` (external co-users outside cluster: 0). Examples: `c0656` (@soft_wave_11), `c0670` (@weak_signal_25).
  - **Part 3 (Justification)**: Below threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0657"})-[:USES_DEVICE]->(:Device {id: "dev-0707"})<-[:USES_DEVICE]-(:Account {id: "c0671"})`
  - **Part 2 (Metrics & Facts)**: 2 cluster accounts share `dev-0707` (external co-users outside cluster: 0). Examples: `c0657` (@clear_murmur_12), `c0671` (@white_noise_26).
  - **Part 3 (Justification)**: Below threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `shared_device` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0658"})-[:USES_DEVICE]->(:Device {id: "dev-0708"})<-[:USES_DEVICE]-(:Account {id: "c0672"})`
  - **Part 2 (Metrics & Facts)**: 2 cluster accounts share `dev-0708` (external co-users outside cluster: 0). Examples: `c0658` (@weak_signal_13), `c0672` (@soft_wave_27).
  - **Part 3 (Justification)**: Below threshold `shared_device`=3 read from config/thresholds.json; converges with closed_community, co_amplification, creation_burst, sync_windows_24h (score >= alert_score=2).
- **Signal**: `creation_burst` *(source: relate)*
  - **Part 1 (Relate Path)**: `(:Account {id: "c0647", created_at: "2026-11-24T03:11:02"}) .. (:Account {id: "c0657", created_at: "2026-12-05T20:37:26"})`
  - **Part 2 (Metrics & Facts)**: 6/23 cluster accounts created within a 24h window (total span: 1013184 s / 16886.4 min, from 2026-11-29T01:40:59 to 2026-11-29T23:04:39). Examples: `c0647` (@white_noise_02), `c0657` (@clear_murmur_12).
  - **Part 3 (Justification)**: Below threshold `creation_burst`=10 (observed peak: 6 creations within 24h) read from config/thresholds.json; converges with closed_community, co_amplification, sync_windows_24h (score >= alert_score=2).

</details>

<details><summary>Cluster accounts & per-account evidence (23 accounts)</summary>

| Account | Handle | Observed Role | Score | Triggered Signals |
| --- | --- | --- | ---: | --- |
| `c0657` | @clear_murmur_12 | `amplifier` | 4 | co_amplification, sync_windows_24h, creation_burst, closed_community |
| `c0650` | @weak_signal_05 | `amplifier` | 3 | co_amplification, sync_windows_24h, closed_community |
| `c0652` | @soft_wave_07 | `amplifier` | 3 | co_amplification, sync_windows_24h, closed_community |
| `c0653` | @clear_murmur_08 | `amplifier` | 3 | co_amplification, sync_windows_24h, closed_community |
| `c0654` | @weak_signal_09 | `amplifier` | 3 | co_amplification, sync_windows_24h, closed_community |
| `c0656` | @soft_wave_11 | `amplifier` | 3 | co_amplification, sync_windows_24h, closed_community |
| `c0658` | @weak_signal_13 | `amplifier` | 3 | co_amplification, sync_windows_24h, closed_community |
| `c0659` | @white_noise_14 | `amplifier` | 3 | co_amplification, sync_windows_24h, closed_community |
| `c0660` | @soft_wave_15 | `amplifier` | 3 | co_amplification, sync_windows_24h, closed_community |
| `c0661` | @clear_murmur_16 | `amplifier` | 3 | co_amplification, sync_windows_24h, closed_community |
| `c0664` | @soft_wave_19 | `amplifier` | 3 | co_amplification, sync_windows_24h, closed_community |
| `c0667` | @white_noise_22 | `amplifier` | 3 | co_amplification, sync_windows_24h, closed_community |
| `c0668` | @soft_wave_23 | `amplifier` | 3 | co_amplification, sync_windows_24h, closed_community |
| `c0647` | @white_noise_02 | `source` | 2 | co_amplification, closed_community |
| `c0648` | @soft_wave_03 | `amplifier` | 2 | co_amplification, closed_community |
| `c0649` | @clear_murmur_04 | `amplifier` | 2 | co_amplification, closed_community |
| `c0662` | @weak_signal_17 | `amplifier` | 2 | co_amplification, closed_community |
| `c0663` | @white_noise_18 | `amplifier` | 2 | co_amplification, closed_community |
| `c0665` | @clear_murmur_20 | `amplifier` | 2 | co_amplification, closed_community |
| `c0666` | @weak_signal_21 | `amplifier` | 2 | co_amplification, closed_community |
| `c0670` | @weak_signal_25 | `amplifier` | 2 | co_amplification, closed_community |
| `c0671` | @white_noise_26 | `amplifier` | 2 | co_amplification, closed_community |
| `c0672` | @soft_wave_27 | `amplifier` | 2 | co_amplification, closed_community |

#### Per-Account Evidence Details

- `c0657` (@clear_murmur_12) — score `4` : `co_amplification=66`; `sync_windows_24h=4`; `creation_burst=47`; `closed_community=0.47058823529411764`
- `c0650` (@weak_signal_05) — score `3` : `co_amplification=66`; `sync_windows_24h=3`; `closed_community=0.5263157894736842`
- `c0652` (@soft_wave_07) — score `3` : `co_amplification=66`; `sync_windows_24h=3`; `closed_community=0.3333333333333333`
- `c0653` (@clear_murmur_08) — score `3` : `co_amplification=66`; `sync_windows_24h=4`; `closed_community=0.3157894736842105`
- `c0654` (@weak_signal_09) — score `3` : `co_amplification=66`; `sync_windows_24h=6`; `closed_community=0.4166666666666667`
- `c0656` (@soft_wave_11) — score `3` : `co_amplification=66`; `sync_windows_24h=6`; `closed_community=0.5238095238095238`
- `c0658` (@weak_signal_13) — score `3` : `co_amplification=66`; `sync_windows_24h=3`; `closed_community=0.3157894736842105`
- `c0659` (@white_noise_14) — score `3` : `co_amplification=66`; `sync_windows_24h=5`; `closed_community=0.35294117647058826`
- `c0660` (@soft_wave_15) — score `3` : `co_amplification=66`; `sync_windows_24h=5`; `closed_community=0.42105263157894735`
- `c0661` (@clear_murmur_16) — score `3` : `co_amplification=66`; `sync_windows_24h=6`; `closed_community=0.47619047619047616`
- `c0664` (@soft_wave_19) — score `3` : `co_amplification=66`; `sync_windows_24h=3`; `closed_community=0.6`
- `c0667` (@white_noise_22) — score `3` : `co_amplification=66`; `sync_windows_24h=4`; `closed_community=0.5`
- `c0668` (@soft_wave_23) — score `3` : `co_amplification=66`; `sync_windows_24h=5`; `closed_community=0.3`
- `c0647` (@white_noise_02) — score `2` : `co_amplification=66`; `closed_community=0.65`
- `c0648` (@soft_wave_03) — score `2` : `co_amplification=66`; `closed_community=0.4666666666666667`
- `c0649` (@clear_murmur_04) — score `2` : `co_amplification=66`; `closed_community=0.55`
- `c0662` (@weak_signal_17) — score `2` : `co_amplification=66`; `closed_community=0.5555555555555556`
- `c0663` (@white_noise_18) — score `2` : `co_amplification=66`; `closed_community=0.3157894736842105`
- `c0665` (@clear_murmur_20) — score `2` : `co_amplification=66`; `closed_community=0.4375`
- `c0666` (@weak_signal_21) — score `2` : `co_amplification=66`; `closed_community=0.6111111111111112`
- `c0670` (@weak_signal_25) — score `2` : `co_amplification=66`; `closed_community=0.4375`
- `c0671` (@white_noise_26) — score `2` : `co_amplification=66`; `closed_community=0.3684210526315789`
- `c0672` (@soft_wave_27) — score `2` : `co_amplification=66`; `closed_community=0.5833333333333334`

</details>

## Cross-Cell Bridges & Movement Structure

Discovered purely from Relate graph topology (shared devices, reciprocal `FOLLOWS`, and shared `Link` targets — never `ground_truth.json`).

### `core_cell` ↔ `stealth_cell`

- **Cross-cell `FOLLOWS` bridges**: 2 (2 mutual)
  - `(:Account {id: "c0602", handle: "@free_echo_02"})<-[:FOLLOWS]->(:Account {id: "c0647", handle: "@white_noise_02"})`
  - `(:Account {id: "c0603", handle: "@direct_news_03"})<-[:FOLLOWS]->(:Account {id: "c0648", handle: "@soft_wave_03"})`
- **Shared campaign links**: 2 (`https://alert-info-24.example.net/exclusive-file-01`, `https://alert-info-24.example.net/shocking-revelations-02`)
- **Shared devices across cells**: 0 (operational compartmentalization confirmed)
