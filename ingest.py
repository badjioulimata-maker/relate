#!/usr/bin/env python3
"""Ingestion — The Fake Spontaneous Movement (DMK's role).

Reads the JSON corpus produced by the generator (Madix) in data/corpus/
(one file per entity type, contracts frozen 8 Dec 2026) and builds the
persistent Relate store data/fake-movement.rl.

Frozen data model (English):
  (:Account {id, handle, created_at})
  (:Post {id, ts, text})
  (:Link {url})  (:Hashtag {name})  (:Device {id})
  (Account)-[:POSTED]->(Post)
  (Account)-[:SHARED {ts}]->(Post)
  (Account)-[:FOLLOWS]->(Account)
  (Account)-[:USES_DEVICE]->(Device)
  (Post)-[:CONTAINS]->(Link)
  (Post)-[:USES]->(Hashtag)

Ground truth (label / cluster / expected_score) lives ONLY in
data/corpus/ground_truth.json — it is never written into the graph.

Usage:
  python ingest.py --corpus data/corpus --out data/fake-movement.rl
  python ingest.py --corpus data/corpus --out data/fake-movement.rl --verify
"""
import argparse
import json
import os
import sys

import relate


def load(corpus_dir, name):
    path = os.path.join(corpus_dir, name)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def ingest(corpus_dir, out_path):
    accounts = load(corpus_dir, "accounts.json")
    posts = load(corpus_dir, "posts.json")
    shares = load(corpus_dir, "shares.json")
    links = load(corpus_dir, "links.json")
    hashtags = load(corpus_dir, "hashtags.json")
    devices = load(corpus_dir, "devices.json")
    follows = load(corpus_dir, "follows.json")

    if os.path.exists(out_path):
        os.remove(out_path)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)

    db = relate.connect(out_path)
    cur = db.cursor()

    for a in accounts:
        cur.execute(
            "CREATE (:Account {id: $id, handle: $handle, "
            "created_at: datetime($created_at)})",
            {"id": a["id"], "handle": a["handle"],
             "created_at": a["created_at"]},
        )
    for p in posts:
        cur.execute(
            "CREATE (:Post {id: $id, ts: datetime($ts), text: $text})",
            {"id": p["id"], "ts": p["ts"], "text": p["text"]},
        )
    seen_links = set()
    for l in links:
        if l["url"] in seen_links:
            continue
        seen_links.add(l["url"])
        cur.execute("CREATE (:Link {url: $url})", {"url": l["url"]})
    seen_tags = set()
    for h in hashtags:
        if h["name"] in seen_tags:
            continue
        seen_tags.add(h["name"])
        cur.execute("CREATE (:Hashtag {name: $name})", {"name": h["name"]})
    seen_devices = set()
    for d in devices:
        if d["id"] in seen_devices:
            continue
        seen_devices.add(d["id"])
        cur.execute("CREATE (:Device {id: $id})", {"id": d["id"]})

    # Relationships — first Post -> entity links, then Account -> Post.
    for p in posts:
        cur.execute(
            "MATCH (a:Account {id: $aid}), (p:Post {id: $pid}) "
            "CREATE (a)-[:POSTED]->(p)",
            {"aid": p["author_id"], "pid": p["id"]},
        )
    for s in shares:
        cur.execute(
            "MATCH (a:Account {id: $aid}), (p:Post {id: $pid}) "
            "CREATE (a)-[:SHARED {ts: datetime($ts)}]->(p)",
            {"aid": s["account_id"], "pid": s["post_id"], "ts": s["ts"]},
        )
    for l in links:
        cur.execute(
            "MATCH (p:Post {id: $pid}), (l:Link {url: $url}) "
            "CREATE (p)-[:CONTAINS]->(l)",
            {"pid": l["post_id"], "url": l["url"]},
        )
    for h in hashtags:
        cur.execute(
            "MATCH (p:Post {id: $pid}), (h:Hashtag {name: $name}) "
            "CREATE (p)-[:USES]->(h)",
            {"pid": h["post_id"], "name": h["name"]},
        )
    for d in devices:
        cur.execute(
            "MATCH (a:Account {id: $aid}), (d:Device {id: $did}) "
            "CREATE (a)-[:USES_DEVICE]->(d)",
            {"aid": d["account_id"], "did": d["id"]},
        )
    for f in follows:
        cur.execute(
            "MATCH (a:Account {id: $sid}), (b:Account {id: $tid}) "
            "CREATE (a)-[:FOLLOWS]->(b)",
            {"sid": f["source_id"], "tid": f["target_id"]},
        )

    db.commit()
    db.close()
    return {
        "accounts": len(accounts), "posts": len(posts),
        "shares": len(shares), "links": len(links),
        "hashtags": len(hashtags), "devices": len(devices),
        "follows": len(follows),
    }


def verify(out_path):
    db = relate.connect(out_path, read_only=True)
    cur = db.cursor()
    cur.execute(
        "MATCH (n) RETURN labels(n)[0] AS label, count(n) AS c "
        "ORDER BY label"
    )
    nodes = {r["label"]: r["c"] for r in cur.fetchall()}
    cur.execute(
        "MATCH ()-[r]->() RETURN type(r) AS rel, count(r) AS c ORDER BY rel"
    )
    rels = {r["rel"]: r["c"] for r in cur.fetchall()}
    db.close()
    return nodes, rels


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", default="data/corpus")
    parser.add_argument("--out", default="data/fake-movement.rl")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)

    counts = ingest(args.corpus, args.out)
    print(f"store written: {args.out}")
    for k, v in counts.items():
        print(f"  {k}: {v}")
    if args.verify:
        nodes, rels = verify(args.out)
        print("verification (read_only re-read):")
        for k, v in nodes.items():
            print(f"  nodes {k}: {v}")
        for k, v in rels.items():
            print(f"  relationships {k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
