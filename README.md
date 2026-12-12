<p align="center"><img src="logo.png" width="160" alt="TrendBuster logo — green and red eye mark"></p>

# TrendBuster

Detecting hidden coordinated accounts in a social network from their relationships, not their content: 68 of 73 coordinated accounts flagged, 0 innocent decoys accused.

## Demo video

Watch the 2-minute demo: https://youtu.be/3I9W5bIBus0

Live demo: https://badjioulimata-maker.github.io/TrendBuster/site/

## Screenshots

![TrendBuster home — 733 accounts, 73 coordinated, 60 decoys](docs/screenshots/home.jpg)

![Results panel — 68 / 73 coordinated accounts detected, 100% precision, 93.2% recall](docs/screenshots/results.jpg)

![3D graph — coordinated clusters A and B](docs/screenshots/clusters.jpg)

## Use case

A fake "spontaneous" movement leaves no trace in any single post. The evidence is relational: who amplifies whom, in what order, and who shares infrastructure with whom.

For a trust-and-safety analyst, a journalist, or a researcher, the hard question is not "is this trending?" but "is this real, who is behind it, and how sure are you?" There are two ways to fail: miss a coordinated campaign, or accuse an organic movement. A detection system that cannot acquit is not evidence; it is an accusation machine.

TrendBuster stores the evidence in an embedded graph and reasons over it to flag coordinated accounts, rank their participation, and prove that look-alike organic accounts are innocent. An account is flagged only if it triggers at least two independent signals, never one: co-amplification, synchronisation windows, creation burst, shared device, closed community. That rule is what acquits the decoys.

## How it uses Relate

Mode: persistent single-file store, `data/fake-movement.rl`, committed to this repository. Embedded, no server, no Docker, no account: judges clone, run, and query the exact graph we investigated.

Why Relate: multi-hop traversals are the core operation, not an afterthought. Each detection signal is one Cypher query over account, post, link, hashtag and device relationships, and the investigation must be portable and reproducible offline, with the evidence and the reasoning traveling together. A hosted database would split the proof from the claim.

Example, co-amplification evidence for one account:

```cypher
MATCH (a:Account)-[:SHARED]->(p:Post)-[:CONTAINS]->(l:Link)
      <-[:CONTAINS]-(p2:Post)<-[:SHARED]-(b:Account)
WHERE a.id = $account_id AND b.id <> a.id
RETURN b.handle, count(DISTINCT l) AS shared_links
ORDER BY shared_links DESC
```

## Setup and run

```sh
pip install -r requirements.txt
python ingest.py --corpus data/corpus --out data/fake-movement.rl --verify
python generate_signals.py
python -m agent.benchmark --verdicts data/verdicts.json --signals data/signals.jsonl --ground-truth data/corpus/ground_truth.json --thresholds config/thresholds.json
python -m agent.investigate --verdicts data/verdicts.json --signals data/signals.jsonl --thresholds config/thresholds.json --db data/fake-movement.rl --out report.md --mode deterministic
python -m http.server 8000 --directory site
```

Then open http://localhost:8000 for the showcase site.

Or run the full investigation and benchmark in one command:

```sh
./run.sh                  # 733-account investigation + benchmark (LLM if configured, else offline deterministic)
./run.sh --deterministic  # strictly offline, no API key needed
./run.sh --example        # standalone 12-account example
```

## Where data lives

- `data/fake-movement.rl` — the Relate graph store, committed to this repository
- `data/corpus/` — the generated corpus: 733 accounts (600 organic, 45 noisy coordinated, 28 discreet coordinated, 60 decoys), posts, shares, links, hashtags, devices, follows
- `data/corpus/ground_truth.json` — known labels, read only by the benchmark, never by the detector
- `data/signals.jsonl` and `data/verdicts.json` — detection output, one row per account and signal, one verdict per account
- `config/thresholds.json` — calibrated thresholds: alert score 2, closed community 0.3, co-amplification 3, synchronisation 3, creation burst 10, shared device 3
- `report.md` — the investigation report generated from the verdicts
