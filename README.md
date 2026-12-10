# relate

**The Fake Spontaneous Movement** (*Le faux mouvement spontané*): detecting hidden online coordination.

An investigation agent that models a social network as a graph in
Relate (Neo4j) and exposes artificial amplification campaigns:
hundreds of accounts that look independent, but push the same content,
at the same time, in the same way.

> In a table, they are 300 normal accounts; in a graph, they are a single hand.

## How we use Relate, and why

Relate is an **embedded** graph database: it runs as a library inside
the application, with no server to deploy. The whole graph lives in a
single persistent file, `data/faux-mouvement.rl`, committed in this repo —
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
python ingest.py --corpus data/corpus --out data/faux-mouvement.rl --verify
```

`ingest.py` reads the corpus JSON (`data/corpus/`, one file per entity
type, fixed seed `20261212`) and builds the store. The current corpus
is v1: 645 accounts (600 organic + 45 coordinated cluster A),
ingested into `data/faux-mouvement.rl`. The frozen corpus will add a
discreet cluster B (28 accounts) and decoys (~673 accounts total);
it was expected on the evening of 9 Dec and is still pending.

## Current status (10 Dec 2026)

Verified on the v1 corpus (645 accounts):

- **Ingestion**: 645 accounts, 1,524 posts, 2,934 shares, 10,030 follows.
- **Signal 1 — co-amplification (threshold 20)**: flags all 45 planted
  accounts, 0 false positives — precision and recall 100%.
- **Tests**: 13/13 pass.
- **Showcase site** (`site/`): graph rebuilt on the v1 corpus, raw
  terminal style; draft investigation report in `report.md`.

Still pending: the frozen corpus (discreet cluster B + decoys),
signals 2–5 and calibration, the full multi-signal benchmark, the
demo video.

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

Ground truth (`is_planted` / `cluster`) lives only in
`data/corpus/ground_truth.json`, never in the graph.

## Team

- Madix — generator
- DMK — ingestion, repo, visualization
- mamann — detection engine (5 Cypher queries)
- Bathily — investigative agent, benchmark, submission

## Investigative Agent (`agent/`)

The agent ([agent/investigate.py](agent/investigate.py)) reads `verdicts.json`, `signaux.jsonl`, and `config/seuils.json` through a single adapter layer ([agent/adapter.py](agent/adapter.py), see [agent/CONTRAT_ENTREES.md](agent/CONTRAT_ENTREES.md)) and queries the Relate store in read-only mode via 4 bounded Cypher tools ([agent/tools.py](agent/tools.py)):

1. `inspect_cluster_propagation` — `POSTED` sources vs `SHARED` amplifiers, timing deltas in seconds, `Link` and `Hashtag` targets.
2. `inspect_follow_structure` — internal vs external `FOLLOWS` ratio and density.
3. `inspect_shared_devices` — `USES_DEVICE` pivot and detection of co-users outside the cluster.
4. `inspect_creation_timeline` — `created_at` timeline and peak 24-hour creation burst.

Every proof rendered in `rapport.md` follows a **3-part format** (pointable Relate graph path, quantified metrics + exact examples, normative justification against `config/seuils.json`).

- **Deterministic mode (default offline, zero API key)**: runs all 4 Relate tools and generates a 100% reproducible report.
- **LLM Agent mode (optional, zero extra pip dependencies)**: bounded OpenAI-compatible tool-calling loop (max 6 tool calls per cluster, `agent/llm_client.py`) with automatic fallback to deterministic mode on any API error:
  - **Local LFM (Ollama / `llama-server`)**: `LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=lfm3 python -m agent.investigate ... --mode llm`
  - **Gemini**: `GEMINI_API_KEY=... python -m agent.investigate ... --mode llm`
  - **OpenAI / Groq**: `OPENAI_API_KEY=...` or `GROQ_API_KEY=...`

## Benchmark (`agent/benchmark.py`)

Deterministically evaluates multi-signal verdicts (`score >= score_alerte`) against a naive single-signal baseline (`co_amplification` only) on `ground_truth.json` (never loaded into Relate or exposed to the agent). Metrics: **Innocent Decoys Falsely Flagged (Decoy FPR)** (with explicit fallback to global FPR when no decoy labels are present), Precision, Recall, F1, TP/FP/FN.

## Quick Demo and Tests

```bash
# Run the investigative agent and benchmark on the standalone 12-account example dataset
./run.sh --example

# Run the unit test suite
python -m unittest discover -s tests -v
```

Relate by Neo4j Hackathon — closes 11 Dec 18:00 PST / 12 Dec 02:00 Dakar.
