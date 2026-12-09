# Showcase site (static)

One page that shows the agent's result: the graph with the coordinated
cluster highlighted, the evidence for each account, and the benchmark
(multi-signal vs naive single-signal detection).

## Files

- `index.html` — the page. Vanilla JS, no dependencies, no server needed
  beyond serving the folder (fetch needs http: `python3 -m http.server`).
- `graph.json` — the data the page displays, generated from the Relate
  store + the detection output. Never edited by hand.
- `build_graph.py` — regenerates `graph.json` from a store.

## Rebuild the data

### v1 corpus (current, signal 1 only)

```sh
python site/build_graph_v1.py
```

This rebuilds `graph.json` from the v1 store + ground truth, running
query 01 live against the store. It shows 645 accounts with the 45
cluster-A accounts flagged on signal 1 alone (score 1/5) — no decoys
exist in v1. Rebuild after the freeze this evening (discreet cluster +
decoys) and again once full detection lands.

### Example dataset

```sh
python site/build_graph.py
```

Full corpus (after `ingest.py` has run and the detection output exists):

```sh
python site/build_graph.py --db data/faux-mouvement.rl \
    --verdicts data/verdicts.json --signals data/signaux.jsonl \
    --ground-truth data/corpus/ground_truth.json \
    --out site/graph.json --dataset "full corpus (673 accounts)"
```

Note: the benchmark numbers in `graph.json` are the example benchmark
(`agent/benchmark.py` on `data/exemple/`). Re-run the benchmark on the
full corpus and replace them when rebuilding for the full dataset.
