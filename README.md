<p align="center"><img src="logo.png" width="160" alt="TrendBuster logo — green and red eye mark"></p>

# TrendBuster

**TrendBuster**: detecting hidden online coordination.

An investigation agent that models a social network as a graph in
Relate (Neo4j) and exposes artificial amplification campaigns:
hundreds of accounts that look independent, but push the same content,
at the same time, in the same way.

> In a table, they are 300 normal accounts; in a graph, they are a single hand.

## Demo video

[![TrendBuster — demo video](https://img.youtube.com/vi/3I9W5bIBus0/0.jpg)](https://youtu.be/3I9W5bIBus0)

Watch the 2-minute demo: https://youtu.be/3I9W5bIBus0

Live demo: https://badjioulimata-maker.github.io/relate/site

## Screenshots

![TrendBuster home — 733 accounts, 73 coordinated, 60 decoys](docs/screenshots/home.jpg)

![Results panel — 68 / 73 coordinated accounts detected, 100% precision, 93.2% recall](docs/screenshots/results.jpg)

![3D graph — coordinated clusters A and B](docs/screenshots/clusters.jpg)

![Suspect profile — @c0620, Cluster A, 100% coordinated neighbours](docs/screenshots/suspect.jpg)

**Architecture at a glance:** deterministic multi-signal detection directly on the Relate graph guarantees 100% reproducibility, paired with an investigative LLM agent bounded to 4 read-only Cypher tools to assemble 3-part graph proofs and produce the final dossier.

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

## Reproduce

Clone the repository and run the full pipeline — you will obtain the exact same numbers down to the last account:

- **Committed persistent graph store**: `data/fake-movement.rl` (Relate 1.4.0, never `:memory:`).
- **Fixed deterministic seed**: `20261212` in `generator/generate.py`.
- **Externalized thresholds**: `config/thresholds.json` (never hardcoded in the agent or benchmark).

```bash
git clone https://github.com/badjioulimata-maker/relate.git
cd relate
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# One command: run investigative agent + deterministic benchmark on the committed 733-account store
./run.sh
```

To rebuild every artifact from scratch (corpus ingestion → 5-signal Cypher engine → agent + benchmark):

```bash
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

## Current status (12 Dec 2026)

Verified on the frozen bridge corpus (733 accounts, clean-clone tested):

- **Ingestion (`data/fake-movement.rl`)**: 733 accounts, 1,569 posts, 3,348 `SHARED`, 11,045 `FOLLOWS`, 769 devices, 838 `USES_DEVICE`, 331 links, 54 hashtags.
- **5-Signal Engine (`queries/01..05b`, `generate_signals.py`)**: calibrated thresholds in `config/thresholds.json` (`alert_score = 2`, `closed_community = 0.3`, `co_amplification = 3`, `sync_windows_24h = 3`, `shared_device = 3`, `creation_burst = 10`).
- **Benchmark on the bridge store** (Relate multi-signal `score >= 2` vs naive `co_amplification` only):

| Metric | Naive (`co_amplification` only) | Relate Multi-Signal (`score >= 2`) |
| --- | ---: | ---: |
| **Innocent Decoys Falsely Flagged (Decoy FPR)** | **25/60 (41.7%)** | **0/60 (0.0%)** |
| Precision | 73.1% | **100.0%** |
| Recall | 93.2% | **93.2%** |
| F1 | 81.9% | **96.5%** |
| True Positives (TP) / False Positives (FP) / False Negatives (FN) | 68 / 25 / 5 | 68 / 0 / 5 |

- **Tests**: 21/21 pass (`unittest` and `pytest`, verified from a fresh clean clone).
- **Showcase site (`site/`)**: interactive 3D Explorer & Investigation in English (`site/index.html`, Three.js + D3) — editorial home, animated 4-step investigation, Results panel, and an explorable 3D graph covering the 733-account corpus and 5-signal benchmark (`python3 -m http.server 8080 --directory site`).

Demo video: published 12 Dec 2026 (2:00, https://youtu.be/3I9W5bIBus0). Devpost submission due 12 Dec 2026, 02:00 Dakar.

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

Every proof rendered in `report.md` follows a **3-part format** (pointable Relate graph path, quantified metrics + exact examples, normative justification against `config/thresholds.json`). When `verdicts.json` leaves cluster labels unassigned, [agent/cluster_discovery.py](agent/cluster_discovery.py) automatically partitions coordinated accounts into `core_cell` (45) and `stealth_cell` (23) purely from Relate topology and exposes the cross-cell `FOLLOWS` bridges and shared campaign links (zero ground truth). In LLM mode, [agent/verifier.py](agent/verifier.py) deterministically checks every cited account, device, post, URL, and hashtag against the Relate tool outputs (`VERIFIED (X/X cited entities grounded in Relate)`).

- **Deterministic mode (default offline, zero API key)**: runs all 4 Relate tools, prints a clean plain-text executive summary to the terminal, and writes the full 3-part proof dossier to `report.md`.
- **LLM Agent mode (optional, zero extra pip dependencies)**: bounded OpenAI-compatible tool-calling loop (max 6 tool calls per cluster, `agent/llm_client.py`) with an interactive CLI setup wizard (`agent/setup_wizard.py`, saves optionally to `.env` with `chmod 600`), and automatic fallback to deterministic mode on any API error or non-interactive terminal (`--no-prompt`).

Both `python -m agent.investigate` and `python -m agent.benchmark` default to the committed 733-account store (`data/fake-movement.rl`, `data/verdicts.json`, `data/signals.jsonl`, `config/thresholds.json`), so every command below works as-is from the repo root (Linux, macOS, and Windows):

```bash
# Offline deterministic investigation (zero API key required)
python -m agent.investigate --mode deterministic

# Interactive LLM setup wizard (prompts provider, masked API key, optional .env save)
python -m agent.investigate --mode llm
# (or on Linux/macOS: ./run.sh --llm)

# Google Gemini
GEMINI_API_KEY="your-key" python -m agent.investigate --mode llm

# OpenAI
OPENAI_API_KEY="your-key" python -m agent.investigate --mode llm

# Groq
GROQ_API_KEY="your-key" python -m agent.investigate --mode llm

# Local Ollama / llama-server (no API key required)
LLM_BASE_URL="http://localhost:11434/v1" LLM_MODEL="lfm3" python -m agent.investigate --mode llm

# Any OpenAI-compatible endpoint
LLM_BASE_URL="https://api.example.com/v1" LLM_API_KEY="your-key" LLM_MODEL="your-model" \
  python -m agent.investigate --mode llm
```

## MCP Server (`agent/mcp_server.py`)

A zero-dependency JSON-RPC 2.0 MCP server (`stdio`) exposes 6 bounded, read-only Relate tools directly over `data/fake-movement.rl` (`list_detected_clusters`, `inspect_account`, `inspect_cluster_propagation`, `inspect_follow_structure`, `inspect_shared_devices`, `inspect_creation_timeline`) — zero free-form Cypher, zero ground truth:

```bash
python -m agent.mcp_server
```

Example MCP client configuration (Claude Desktop / Cursor / Gemini CLI):

```json
{
  "mcpServers": {
    "relate-fake-movement": {
      "command": "python",
      "args": ["-m", "agent.mcp_server"]
    }
  }
}
```

## Benchmark (`agent/benchmark.py`)

Deterministically evaluates multi-signal verdicts (`score >= alert_score`) against a naive single-signal baseline (`co_amplification` only) on `ground_truth.json` (never loaded into Relate or exposed to the agent). Metrics: **Innocent Decoys Falsely Flagged (Decoy FPR)** (with explicit fallback to global FPR when no decoy labels are present), Precision, Recall, F1, TP/FP/FN.

```bash
python -m agent.benchmark
```

## Quick Demo and Tests

```bash
# Install dependencies
pip install -r requirements.txt

# Run full 733-account investigation + benchmark (deterministic offline by default)
./run.sh

# Run with interactive LLM setup wizard
./run.sh --llm

# Run on the compact 12-account example dataset
./run.sh --example

# Run the full unit test suite (21/21)
python -m unittest discover -s tests -v

# Serve the static 3D showcase site locally
python3 -m http.server 8080 --directory site
```

Relate by Neo4j Hackathon — closes 11 Dec 18:00 PST / 12 Dec 02:00 Dakar.
