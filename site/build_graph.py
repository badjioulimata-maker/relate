#!/usr/bin/env python3
"""Build site/graph.json from a Relate store + verdicts/signals/ground truth.

Reads the graph (accounts, FOLLOWS) from the .rl store in read-only mode
and the detection results from JSON files — it never writes to the store.

Usage (example dataset, the default):
  python site/build_graph.py

Usage (full corpus, once Madix delivers and ingest.py has run):
  python site/build_graph.py --db data/faux-mouvement.rl \
      --verdicts data/verdicts.json --signals data/signaux.jsonl \
      --ground-truth data/corpus/ground_truth.json \
      --out site/graph.json --dataset "full corpus (673 accounts)"
"""
import argparse
import json
import os
import sys

import relate


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(path):
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="data/exemple/exemple.rl")
    parser.add_argument("--verdicts", default="data/exemple/verdicts.json")
    parser.add_argument("--signals", default="data/exemple/signaux.jsonl")
    parser.add_argument("--ground-truth", default="data/exemple/ground_truth.json")
    parser.add_argument("--out", default="site/graph.json")
    parser.add_argument("--dataset", default="example (12 accounts)")
    args = parser.parse_args(argv)

    verdicts = {v["account_id"]: v for v in load_json(args.verdicts)}
    truth = {t["account_id"]: t for t in load_json(args.ground_truth)}
    signals = load_jsonl(args.signals)
    by_account = {}
    for s in signals:
        if s.get("triggered"):
            by_account.setdefault(s["account_id"], []).append(s)

    db = relate.connect(args.db, read_only=True)
    cur = db.cursor()
    cur.execute("MATCH (a:Account) RETURN a.id AS id, a.handle AS handle, "
                "a.created_at AS created_at ORDER BY a.id")
    accounts = cur.fetchall()
    cur.execute("MATCH (a:Account)-[:FOLLOWS]->(b:Account) "
                "RETURN a.id AS source, b.id AS target ORDER BY source, target")
    follows = cur.fetchall()
    cur.execute("MATCH (a:Account)-[:SHARED]->(p:Post)-[:CONTAINS]->(l:Link) "
                "RETURN a.id AS account, l.url AS url")
    shared = cur.fetchall()
    db.close()

    shared_by_account = {}
    for row in shared:
        shared_by_account.setdefault(row["account"], set()).add(row["url"])

    nodes = []
    for a in accounts:
        aid = a["id"]
        v = verdicts.get(aid, {})
        t = truth.get(aid, {})
        if v.get("is_coordinated"):
            status = "coordinated"
        elif t.get("label") == "leurre":
            status = "decoy"
        else:
            status = "organic"
        sigs = []
        for s in by_account.get(aid, []):
            ev = s.get("evidence") or {}
            sigs.append({
                "signal": s["signal"],
                "value": s.get("value"),
                "evidence": ev,
            })
        nodes.append({
            "id": aid,
            "handle": a["handle"],
            "created_at": str(a["created_at"]) if a.get("created_at") else None,
            "status": status,
            "cluster": v.get("cluster") or t.get("cluster"),
            "score": v.get("score", 0),
            "signals": sigs,
            "shared_links": sorted(shared_by_account.get(aid, [])),
        })

    graph = {
        "meta": {
            "dataset": args.dataset,
            "accounts": len(nodes),
            "coordinated": sum(1 for n in nodes if n["status"] == "coordinated"),
            "decoys": sum(1 for n in nodes if n["status"] == "decoy"),
            "organic": sum(1 for n in nodes if n["status"] == "organic"),
        },
        "nodes": nodes,
        "edges": [
            {"source": e["source"], "target": e["target"], "kind": "follows"}
            for e in follows
        ],
        "benchmark": {
            # Example-dataset benchmark (agent/benchmark.py on data/exemple/).
            # Re-run benchmark.py on the full corpus and replace these
            # numbers when rebuilding graph.json for the full dataset.
            "dataset": "example (12 accounts)",
            "multi_signal": {"precision": 1.0, "recall": 1.0, "f1": 1.0,
                             "tp": 4, "fp": 0, "fn": 0, "decoy_fpr": "0/3"},
            "naive_single_signal": {"precision": 0.571, "recall": 1.0,
                                    "f1": 0.727, "tp": 4, "fp": 3, "fn": 0,
                                    "decoy_fpr": "3/3"},
        },
    }

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(graph, f, indent=2, ensure_ascii=False)
    print(f"wrote {args.out}: {len(nodes)} nodes, {len(follows)} follows edges")
    return 0


if __name__ == "__main__":
    sys.exit(main())
