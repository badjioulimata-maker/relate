#!/usr/bin/env python3
"""Build site/graph.json from the v1 corpus store — signal 1 only.

Temporary builder, used until the full detection output exists
(signals 2-5 + verdicts, mamann/Bathily, calibration 10 Dec). It reads:

- ground truth from data/corpus/ground_truth.json (labels only, to
  colour nodes — the engine itself never reads it),
- co-amplification from query 01 run live against the store
  (queries/01_co_amplification.cypher, threshold 20),
- FOLLOWS relationships touching the coordinated cluster.

What the graph shows, honestly: 645 accounts, 45 coordinated
(c0601-c0645, the planted cluster A), score 1/5 — that is signal 1
only, not the full 5-signal score. No decoys exist in v1. The
benchmark block records signal-1 precision/recall only; the
multi-signal benchmark stays pending until full detection lands.

Usage:
  python site/build_graph_v1.py [--db data/faux-mouvement.rl] [--out site/graph.json]
"""
import argparse
import json
import os
import sys

import relate

THRESHOLD = 20


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="data/faux-mouvement.rl")
    parser.add_argument("--ground-truth", default="data/corpus/ground_truth.json")
    parser.add_argument("--query", default="queries/01_co_amplification.cypher")
    parser.add_argument("--out", default="site/graph.json")
    args = parser.parse_args(argv)

    with open(args.ground_truth, encoding="utf-8") as f:
        gt = json.load(f)
    truth = {r["account_id"]: r for r in gt}
    planted = {k for k, v in truth.items() if v["label"] == "coordonne"}

    with open(args.query, encoding="utf-8") as f:
        q01 = "\n".join(
            line for line in f.read().splitlines()
            if not line.strip().startswith("//")
        )

    db = relate.connect(args.db, read_only=True)
    cur = db.cursor()

    cur.execute(
        "MATCH (a:Account) RETURN a.id AS id, a.handle AS handle, "
        "a.created_at AS created_at ORDER BY a.id"
    )
    accounts = cur.fetchall()

    # Signal 1: co-amplification per (account, link), threshold 20.
    cur.execute(q01)
    coamp = {}  # account -> (best_link, best_co_sharers)
    for row in cur.fetchall():
        # Query 01 output aliases are the frozen French names.
        aid = row.get("compte") or row.get("account")
        link = row.get("lien") or row.get("link")
        n = row.get("co_partageurs") or row.get("co_sharers") or 0
        if n >= THRESHOLD:
            prev = coamp.get(aid)
            if prev is None or n > prev[1]:
                coamp[aid] = (link, n)

    # FOLLOWS touching the cluster (internal + cluster -> organic).
    # Organic-organic follows (8,481) are omitted for readability.
    cur.execute(
        "MATCH (a:Account)-[:FOLLOWS]->(b:Account) "
        "RETURN a.id AS source, b.id AS target"
    )
    follows = [
        (r["source"], r["target"]) for r in cur.fetchall()
        if r["source"] in planted or r["target"] in planted
    ]

    cur.execute(
        "MATCH (a:Account)-[:SHARED]->(p:Post)-[:CONTAINS]->(l:Link) "
        "RETURN a.id AS account, l.url AS url"
    )
    shared = {}
    for r in cur.fetchall():
        shared.setdefault(r["account"], set()).add(r["url"])

    # Devices used by the planted cluster.
    cur.execute(
        "MATCH (a:Account)-[:USES_DEVICE]->(d:Device) "
        "RETURN a.id AS account, d.id AS device"
    )
    dev_planted = {}
    for r in cur.fetchall():
        if r["account"] in planted:
            dev_planted.setdefault(r["device"], set()).add(r["account"])
    db.close()

    nodes = []
    for a in accounts:
        aid = a["id"]
        flagged = aid in coamp
        status = "coordinated" if flagged else "organic"
        sigs = []
        if flagged:
            link, n = coamp[aid]
            sigs.append({
                "signal": "co_amplification",
                "value": n,
                "evidence": {"url": link, "co_sharers": n},
            })
        nodes.append({
            "id": aid,
            "handle": a["handle"],
            "created_at": str(a["created_at"]) if a.get("created_at") else None,
            "status": status,
            "cluster": truth.get(aid, {}).get("cluster"),
            "score": 1 if flagged else 0,
            "score_max": 5,
            "signals": sigs,
            "shared_links": sorted(shared.get(aid, []))[:4],
        })

    flagged = {n["id"] for n in nodes if n["status"] == "coordinated"}
    tp = len(flagged & planted)
    fp = len(flagged - planted)
    fn = len(planted - flagged)

    graph = {
        "meta": {
            "dataset": "v1 corpus (645 accounts)",
            "accounts": len(nodes),
            "coordinated": len(flagged),
            "decoys": 0,
            "organic": len(nodes) - len(flagged),
            "note": "Signal 1 only — full 5-signal detection pending "
                    "(signals 2-5, calibration 10 Dec). No decoys in v1.",
            "follows_shown": len(follows),
            "follows_total": 10030,
            "devices_planted": {
                d: len(s) for d, s in sorted(dev_planted.items())
            },
        },
        "nodes": nodes,
        "edges": [
            {"source": s, "target": t, "kind": "follows"}
            for s, t in follows
        ],
        "benchmark": {
            "dataset": "v1 corpus (645 accounts)",
            "signal_1_only": {
                "precision": round(tp / len(flagged), 4) if flagged else None,
                "recall": round(tp / len(planted), 4) if planted else None,
                "tp": tp, "fp": fp, "fn": fn,
                "flagged": len(flagged), "planted": len(planted),
            },
            "multi_signal": None,
            "multi_signal_note": "Pending full detection (signals 2-5), "
                                 "calibration 10 Dec.",
        },
    }

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(graph, f, indent=2, ensure_ascii=False)
    print(f"wrote {args.out}: {len(nodes)} nodes, {len(follows)} follows edges, "
          f"signal-1 TP={tp} FP={fp} FN={fn}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
