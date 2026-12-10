# relate

**The Fake Spontaneous Movement**: detecting hidden online coordination.

An investigation agent that models a social network as a graph in
Relate (Neo4j) and exposes artificial amplification campaigns:
hundreds of accounts that look independent, but push the same content,
at the same time, in the same way.

> In a table, they are 300 normal accounts; in a graph, they are a single hand.

## How we use Relate, and why

Relate is an **embedded** graph database: it runs as a library inside
the application, with no server to deploy. The whole graph lives in a
single persistent file, `data/fake-movement.rl`, committed in this repo —
judges open it and investigate for themselves, with nothing else to
install besides Python. We never ship `:memory:`: the data would vanish
on shutdown.

Coordination only exists in the relationships: shared targets,
synchronisation, shared devices, closed community. That is exactly
what a graph database is built to reveal — 5 Cypher queries, one
per signal, traversing 2 to 4 hops.

## Run in one command

```bash
pip install -r requirements.txt
python ingest.py --corpus data/corpus --out data/fake-movement.rl --verify
python generate_signals.py
./run.sh
```

`ingest.py` reads the corpus JSON (`data/corpus/`, one file per entity
type, fixed seed `20261212`) and builds the persistent Relate store
`data/fake-movement.rl` (733 accounts: 600 organic, 45 coordinated
Cluster A, 28 discreet Cluster B linked to A via 3 bridge accounts and
shared narrative with 0 shared devices, plus 60 innocent decoys).
`generate_signals.py` runs the 5 Cypher signals (`queries/01..05*.cypher`)
against `config/thresholds.json`, and `./run.sh` runs the investigative
agent (`report.md`) and deterministic benchmark.

## Current status (10 Dec 2026)

Verified on the frozen bridge corpus (733 accounts, clean-clone tested):

- **Ingestion (`data/fake-movement.rl`)**: 733 accounts, 1,569 posts, 3,348 `SHARED`, 11,045 `FOLLOWS`, 769 devices, 838 `USES_DEVICE`, 331 links, 54 hashtags.
- **5-Signal Engine (`queries/01..05b`, `generate_signals.py`)**: calibrated thresholds in `config/thresholds.json` (`alert_score = 2`, `closed_community = 0.5`, `co_amplification = 3`, `sync_windows_24h = 3`, `shared_device = 3`, `creation_burst = 10`).
- **Benchmark on the bridge store** (Relate multi-signal `score >= 2` vs naive `co_amplification` only):

| Metric | Naive (`co_amplification` only) | Relate Multi-Signal (`score >= 2`) |
| --- | ---: | ---: |
| **Innocent Decoys Falsely Flagged (Decoy FPR)** | **25/60 (41.7%)** | **0/60 (0.0%)** |
| Precision | 73.1% | **100.0%** |
| Recall | 93.2% | 86.3% |
| F1 | 81.9% | **92.6%** |
| True Positives (TP) / False Positives (FP) / False Negatives (FN) | 68 / 25 / 5 | 63 / 0 / 10 |

- **Tests**: 13/13 pass (`unittest` and `pytest`, verified from a fresh clean clone).
- **Showcase site (`site/`)**: static 8-scene 3D montage in English (`site/index.html`, Three.js + D3) covering the 733-account corpus and 5-signal benchmark (`python3 -m http.server 8080 --directory site`).

Still pending: committing regenerated `data/verdicts.json` and `data/signals.jsonl` on the bridge store (currently pre-bridge on `main`), demo video, and Devpost submission.

## Data model

```
(:Account {id, handle, created_at})
(:Post {id, ts, text})
(:Link {url})
(:Hashtag {name})
(:Device {id})

(Account)-[:POSTED]->(Post)
(Account)-[:SHARED {ts}]->(Post)
(Account)-[:FOLLOWS]->(Account)
(Account)-[:USES_DEVICE]->(Device)
(Post)-[:CONTAINS]->(Link)
(Post)-[:USES]->(Hashtag)
```

Ground truth (`label` / `cluster` / `expected_score`) lives only in
`data/corpus/ground_truth.json`, never in the graph.

## Team

- Madix — generator
- DMK — ingestion, repo, visualization
- mamann — detection engine (5 Cypher queries)
- Bathily — investigative agent, benchmark, submission

## Investigative Agent (`agent/`)

The agent ([agent/investigate.py](agent/investigate.py)) reads `verdicts.json`, `signals.jsonl`, and `config/thresholds.json` through a single adapter layer ([agent/adapter.py](agent/adapter.py), see [agent/INPUT_CONTRACT.md](agent/INPUT_CONTRACT.md)) and queries the Relate store in read-only mode via 4 bounded Cypher tools ([agent/tools.py](agent/tools.py)):

1. `inspect_cluster_propagation` — `POSTED` sources vs `SHARED` amplifiers, timing deltas in seconds, `Link` and `Hashtag` targets.
2. `inspect_follow_structure` — internal vs external `FOLLOWS` ratio and density.
3. `inspect_shared_devices` — `USES_DEVICE` pivot and detection of co-users outside the cluster.
4. `inspect_creation_timeline` — `created_at` timeline and peak 24-hour creation burst.

Every proof rendered in `report.md` follows a **3-part format** (pointable Relate graph path, quantified metrics + exact examples, normative justification against `config/thresholds.json`).

- **Deterministic mode (default offline, zero API key)**: runs all 4 Relate tools and generates a 100% reproducible report.
- **LLM Agent mode (optional, zero extra pip dependencies)**: bounded OpenAI-compatible tool-calling loop (max 6 tool calls per cluster, `agent/llm_client.py`) with automatic fallback to deterministic mode on any API error:
  - **Local LFM (Ollama / `llama-server`)**: `LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=lfm3 python -m agent.investigate ... --mode llm`
  - **Gemini**: `GEMINI_API_KEY=... python -m agent.investigate ... --mode llm`
  - **OpenAI / Groq**: `OPENAI_API_KEY=...` or `GROQ_API_KEY=...`

## Benchmark (`agent/benchmark.py`)

Deterministically evaluates multi-signal verdicts (`score >= alert_score`) against a naive single-signal baseline (`co_amplification` only) on `ground_truth.json` (never loaded into Relate or exposed to the agent). Metrics: **Innocent Decoys Falsely Flagged (Decoy FPR)** (with explicit fallback to global FPR when no decoy labels are present), Precision, Recall, F1, TP/FP/FN.

## Quick Demo and Tests

```bash
# Run the investigative agent and benchmark on the standalone 12-account example dataset
./run.sh --example

# Run the full unit test suite (13/13)
python -m unittest discover -s tests -v

# Serve the static 3D showcase site locally
python3 -m http.server 8080 --directory site
```

Relate by Neo4j Hackathon — closes 11 Dec 18:00 PST / 12 Dec 02:00 Dakar.
