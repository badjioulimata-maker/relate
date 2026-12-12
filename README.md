<p align="center"><img src="logo.png" width="160" alt="TrendBuster logo — green and red eye mark"></p>

# TrendBuster

**Detecting hidden coordinated accounts in a social network from their relationships, not their content: 68 of 73 coordinated accounts flagged, 0 innocent decoys accused.**

A fake "spontaneous" movement leaves no trace in any single post. The evidence is relational: who amplifies whom, in what order, and who shares infrastructure with whom. TrendBuster stores that evidence in an embedded Relate graph, detects coordination with five deterministic signals, and sends a bounded investigation agent to explain every verdict.

## Demo

- **Video (2 min):** https://youtu.be/3I9W5bIBus0
- **Live demo:** https://badjioulimata-maker.github.io/TrendBuster/site/

![TrendBuster home — 733 accounts, 73 coordinated, 60 decoys](docs/screenshots/home.jpg)

![Results panel — 68 / 73 coordinated accounts detected, 100% precision, 93.2% recall](docs/screenshots/results.jpg)

![3D graph — coordinated clusters A and B](docs/screenshots/clusters.jpg)

## Why this problem is hard

For a trust-and-safety analyst, a journalist, or a researcher, the hard question is not "is this trending?" but "is this real, who is behind it, and how sure are you?" There are two ways to fail: miss a coordinated campaign, or accuse an organic movement. A detection system that cannot acquit is not evidence; it is an accusation machine.

So we planted the trap ourselves: 60 decoy accounts engineered to look coordinated — same hashtags, same links, same timing — but with no shared infrastructure and no closed community behind them. Any detector worth trusting must acquit all 60 while still catching the real campaign.

## Benchmark

Measured on the full 733-account corpus (600 organic, 73 coordinated in two clusters, 60 decoys). Ground-truth labels are read only by the benchmark, never by the detector. Reproduce it yourself with `./run.sh --deterministic`.

| Detector | Precision | Recall | F1 | Innocent decoys accused |
| --- | ---: | ---: | ---: | ---: |
| TrendBuster (multi-signal, score ≥ 2) | 100% | 93.2% (68/73) | 96.5% | 0 / 60 |
| Naive baseline (co-amplification alone) | 73.1% | 93.2% (68/73) | 81.9% | 25 / 60 |

Same recall. The entire difference is innocence: one signal accuses 25 organic accounts; requiring two independent signals acquits every decoy and loses nothing.

## How it works

Detection is deterministic and reproducible: five signals — co-amplification, synchronisation windows, creation burst, shared device, closed community — each computed by a Cypher query over account, post, link, hashtag and device relationships, with thresholds calibrated in `config/thresholds.json`. An account is flagged only if it triggers at least two independent signals, never one. That rule is what acquits the decoys. No LLM decides who is coordinated.

The investigation agent then explains the verdicts. It can only call four bounded, read-only tools — never free-form Cypher:

- `inspect_cluster_propagation` — how content spread through a cluster
- `inspect_follow_structure` — who follows whom, inside and outside the cluster
- `inspect_shared_devices` — shared-infrastructure evidence
- `inspect_creation_timeline` — account-creation bursts

It runs fully offline in deterministic mode, or LLM-guided, where the model chooses which bounded tools to call and writes the report. If the LLM call fails, it falls back to deterministic mode automatically.

## How it uses Relate

Mode: persistent single-file store, `data/fake-movement.rl`, committed to this repository. Embedded, no server, no Docker, no account: judges clone, run, and query the exact graph we investigated.

Why Relate: multi-hop traversals are the core operation, not an afterthought. Each detection signal is one Cypher query, and the investigation must be portable and reproducible offline, with the evidence and the reasoning traveling together. A hosted database would split the proof from the claim.

Example — co-amplification evidence for one account:

```cypher
MATCH (a:Account)-[:SHARED]->(p:Post)-[:CONTAINS]->(l:Link)
<-[:CONTAINS]-(p2:Post)<-[:SHARED]-(b:Account)
WHERE a.id = $account_id AND b.id <> a.id
RETURN b.handle, count(DISTINCT l) AS shared_links
ORDER BY shared_links DESC
```

## MCP server

TrendBuster ships a zero-dependency MCP server (JSON-RPC 2.0 over stdio, protocol 2024-11-05) so any MCP-compatible client — Claude Desktop, Cursor, Antigravity, Gemini CLI — can investigate the graph conversationally, through the same bounded tools as the built-in agent.

Six read-only forensic tools over `data/fake-movement.rl`:

| Tool | What it answers |
|---|---|
| `list_detected_clusters` | Which coordinated clusters were detected, including cross-cluster bridges and shared campaign links |
| `inspect_account` | One account in detail: handle, creation date, activity counts, shared devices, triggered signals (by id, e.g. `c0601`, or handle) |
| `inspect_cluster_propagation` | Who posted vs who amplified, exact share timestamps and deltas, targeted links and hashtags |
| `inspect_follow_structure` | Internal vs external follow edges and density: closed clique or hidden coordination? |
| `inspect_shared_devices` | Devices shared by cluster accounts, and any co-users outside the cluster |
| `inspect_creation_timeline` | Account creation span and peak 24-hour creation bursts |

Guarantees: read-only access to Relate, zero free-form Cypher execution — the model can only call these six bounded tools — and the server never reads or exposes `ground_truth.json`, so an MCP client cannot cheat its way to the labels.

Start it directly:

```sh
python -m agent.mcp_server
python -m agent.mcp_server --db data/fake-movement.rl --verdicts data/verdicts.json --signals data/signals.jsonl --thresholds config/thresholds.json
```

Or register it in your MCP client config:

```json
{
  "mcpServers": {
    "trendbuster": {
      "command": "python",
      "args": ["-m", "agent.mcp_server"],
      "cwd": "/path/to/TrendBuster"
    }
  }
}
```

Then ask your client things like: "List the detected clusters", "Inspect account @flash_info_01", "Which devices does this cluster share, and who else uses them?"

## Setup and run

```sh
pip install -r requirements.txt
./run.sh # 733-account investigation + benchmark (LLM if configured, else offline deterministic)
./run.sh --llm # LLM mode; launches an interactive setup wizard if no key is configured
./run.sh --deterministic # strictly offline, no API key needed
./run.sh --example # standalone 12-account example
./run.sh --example --llm # standalone example in LLM mode
./run.sh --help # show all options
```

Or step by step:

```sh
python ingest.py --corpus data/corpus --out data/fake-movement.rl --verify
python generate_signals.py
python -m agent.benchmark --verdicts data/verdicts.json --signals data/signals.jsonl --ground-truth data/corpus/ground_truth.json --thresholds config/thresholds.json
python -m agent.investigate --verdicts data/verdicts.json --signals data/signals.jsonl --thresholds config/thresholds.json --db data/fake-movement.rl --out report.md --mode deterministic
python -m http.server 8000 --directory site # then open http://localhost:8000
```

## Using your own LLM key

Run `./run.sh --llm` and the setup wizard walks you through provider choice and key entry (Gemini, OpenAI, Groq, local Ollama, or any OpenAI-compatible endpoint). Or set environment variables directly:

```sh
GEMINI_API_KEY=... ./run.sh --llm # Google Gemini
OPENAI_API_KEY=... ./run.sh --llm # OpenAI
GROQ_API_KEY=... ./run.sh --llm # Groq
LLM_BASE_URL=... LLM_API_KEY=... LLM_MODEL=... ./run.sh --llm # any OpenAI-compatible endpoint (OpenRouter, Mistral, Ollama, ...)
```

No key? `./run.sh --deterministic` runs the whole investigation and benchmark offline.

## Tests

```sh
python -m pytest tests/
```

The suite covers the graph adapter, the benchmark, the bounded tools and agent, the setup wizard, and the MCP server and verifier.

## Where data lives

- `data/fake-movement.rl` — the Relate graph store, committed to this repository
- `data/corpus/` — the generated corpus: 733 accounts (600 organic, 45 noisy coordinated, 28 discreet coordinated, 60 decoys), posts, shares, links, hashtags, devices, follows
- `data/corpus/ground_truth.json` — known labels, read only by the benchmark, never by the detector
- `data/signals.jsonl` and `data/verdicts.json` — detection output, one row per account and signal, one verdict per account
- `config/thresholds.json` — calibrated thresholds: alert score 2, closed community 0.3, co-amplification 3, synchronisation 3, creation burst 10, shared device 3
- `report.md` — the investigation report generated from the verdicts

## Limitations

The corpus is synthetic and generated by us, so the benchmark proves the method separates planted coordination from planted innocence — it does not prove the same thresholds transfer to a real platform, where signals are noisier and adversaries adapt. Five coordinated accounts (the most discreet) escape detection; catching them without accusing decoys is the open problem this prototype frames.

## License

MIT — see LICENSE.
