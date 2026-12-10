# Showcase site (static)

One page: a cinematic 3D montage of the investigation. Eight scenes, from
the boring tabular slide to free exploration of the floating accounts.
The 3D cloud is a deterministic schematic (seeded generation from the
frozen-corpus volumes: 600 organic, 73 coordinated in clusters A + B,
60 decoys, 4 campaign links); the headline numbers in the text are the
real corpus volumes and the real 5-signal benchmark (68/73 flagged,
precision 100%, recall 93.2%, 0/60 decoys).

## Files

- `index.html` — the page. D3 + Three.js + Google Fonts from CDN, so it
  needs internet; no server needed beyond serving the folder.
- `graph.json` — data for the previous version of the site, generated
  from the Relate store + the detection output. Not read by the current
  `index.html`. Kept for the data pipeline; rebuild it after the
  detection output is regenerated (see below).
- `build_graph.py` — regenerates `graph.json` from a store.
- `build_graph_v1.py` — older builder (signal 1 only, v1 corpus).

## Rebuild the data

Full corpus (after `ingest.py` has run and the detection output exists):

```sh
python site/build_graph.py --db data/fake-movement.rl \
    --verdicts data/verdicts.json --signals data/signals.jsonl \
    --ground-truth data/corpus/ground_truth.json \
    --out site/graph.json --dataset "full corpus (733 accounts)"
```

Note: `data/verdicts.json` and `data/signals.jsonl` on `main` are the regenerated detection output on the bridge corpus, calibrated at `closed_community = 0.3`, `alert_score = 2`.
