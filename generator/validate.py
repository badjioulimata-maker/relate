#!/usr/bin/env python3
"""
Corpus JSON integrity validation and check against config/thresholds.json.
Usage: python3 generator/validate.py --corpus data/corpus --thresholds config/thresholds.json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Set, Tuple


REQUIRED_FILES = [
    "accounts.json",
    "posts.json",
    "shares.json",
    "links.json",
    "hashtags.json",
    "devices.json",
    "follows.json",
    "ground_truth.json",
]


def parse_ts(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S")


def load_json(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def max_in_24h(timestamps: List[datetime]) -> int:
    if not timestamps:
        return 0
    ts_sorted = sorted(timestamps)
    best = 1
    left = 0
    for right, t in enumerate(ts_sorted):
        while t - ts_sorted[left] > timedelta(hours=24):
            left += 1
        best = max(best, right - left + 1)
    return best


def validate(corpus_dir: Path, thresholds_path: Path) -> int:
    errors: List[str] = []
    data = {}
    for name in REQUIRED_FILES:
        try:
            data[name] = load_json(corpus_dir / name)
        except Exception as e:
            print(f"FAILED: {e}", file=sys.stderr)
            return 1

    thresholds = load_json(thresholds_path)

    # 1. Accounts
    accounts: Dict[str, Tuple[str, datetime]] = {}
    handles: Set[str] = set()
    for a in data["accounts.json"]:
        aid, handle, ts = a["id"], a["handle"], parse_ts(a["created_at"])
        if aid in accounts:
            errors.append(f"Duplicate account id: {aid}")
        if handle in handles:
            errors.append(f"Duplicate handle: {handle}")
        accounts[aid] = (handle, ts)
        handles.add(handle)

    # 2. Posts
    posts: Dict[str, Tuple[str, datetime]] = {}
    for p in data["posts.json"]:
        pid, author_id, ts = p["id"], p["author_id"], parse_ts(p["ts"])
        if pid in posts:
            errors.append(f"Duplicate post id: {pid}")
        if author_id not in accounts:
            errors.append(f"Unknown author in posts.json: {author_id}")
        elif ts < accounts[author_id][1]:
            errors.append(f"Post {pid} predates the creation of {author_id}")
        posts[pid] = (author_id, ts)

    # 3. Shares
    seen_shares: Set[Tuple[str, str]] = set()
    shares_by_post: Dict[str, List[Tuple[str, datetime]]] = defaultdict(list)
    for s in data["shares.json"]:
        aid, pid, ts = s["account_id"], s["post_id"], parse_ts(s["ts"])
        if aid not in accounts or pid not in posts:
            errors.append(f"Invalid share: {s}")
            continue
        if (aid, pid) in seen_shares:
            errors.append(f"Duplicate share: {(aid, pid)}")
        seen_shares.add((aid, pid))
        if ts < posts[pid][1] or ts < accounts[aid][1]:
            errors.append(f"Share time consistency violated: {aid} -> {pid}")
        shares_by_post[pid].append((aid, ts))

    # 4. Links & per-link co-amplification (same as queries/01_co_amplification.cypher)
    post_links: Dict[str, Set[str]] = defaultdict(set)
    for l in data["links.json"]:
        pid, url = l["post_id"], l["url"]
        if pid not in posts:
            errors.append(f"Link on unknown post: {pid}")
        post_links[pid].add(url)

    sharers_by_link: Dict[str, Set[str]] = defaultdict(set)
    for pid, sharers in shares_by_post.items():
        for url in post_links.get(pid, set()):
            for aid, _ in sharers:
                sharers_by_link[url].add(aid)

    # 5. Hashtags
    post_hashtags: Dict[str, Set[str]] = defaultdict(set)
    for h in data["hashtags.json"]:
        if h["post_id"] not in posts:
            errors.append(f"Hashtag on unknown post: {h}")
        else:
            post_hashtags[h["post_id"]].add(h["name"])

    # 6. Devices
    dev_users: Dict[str, Set[str]] = defaultdict(set)
    for d in data["devices.json"]:
        did, aid = d["id"], d["account_id"]
        if aid not in accounts:
            errors.append(f"Device on unknown account: {d}")
            continue
        dev_users[did].add(aid)

    # 7. Follows
    seen_follows: Set[Tuple[str, str]] = set()
    out_follows: Dict[str, Set[str]] = defaultdict(set)
    for f in data["follows.json"]:
        src, dst = f["source_id"], f["target_id"]
        if src not in accounts or dst not in accounts:
            errors.append(f"Invalid follow: {f}")
            continue
        if src == dst:
            errors.append(f"Self-follow: {src}")
        if (src, dst) in seen_follows:
            errors.append(f"Duplicate follow: {(src, dst)}")
        seen_follows.add((src, dst))
        out_follows[src].add(dst)

    # 8. Ground truth
    gt: Dict[str, Tuple[str, str, int]] = {}
    for g in data["ground_truth.json"]:
        aid = g["account_id"]
        if aid not in accounts:
            errors.append(f"unknown ground_truth: {aid}")
        gt[aid] = (g["cluster"] or g["label"], g["label"], g["expected_score"])
    if set(gt.keys()) != set(accounts.keys()):
        errors.append("ground_truth.json does not cover exactly 100% of accounts")

    if errors:
        print(f"FAILED: {len(errors)} error(s) found:", file=sys.stderr)
        for err in errors[:20]:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("OK: JSON integrity, references and timestamps validated at 100%.")
    print(f"Thresholds (config/thresholds.json): {thresholds}\n")

    groups: Dict[str, List[str]] = defaultdict(list)
    for aid, (group_key, label, _) in gt.items():
        if label == "decoy":
            handle = accounts[aid][0]
            if handle.startswith("@news_fan_"):
                groups["decoy:fans"].append(aid)
            elif handle.startswith("@finals_"):
                groups["decoy:event"].append(aid)
            elif handle.startswith("@new_"):
                groups["decoy:wave"].append(aid)
            else:
                groups["decoy"].append(aid)
        else:
            groups[group_key].append(aid)

    print("=== 5-signal diagnostic per population ===")
    for group_key, members in sorted(groups.items()):
        mset = set(members)
        peak_24h = max_in_24h([accounts[a][1] for a in members])
        max_dev = max((len(users) for users in dev_users.values() if users & mset), default=0)

        internal_f = sum(1 for a in members for dst in out_follows[a] if dst in mset)
        total_f = sum(len(out_follows[a]) for a in members)
        internal_ratio = (internal_f / total_f) if total_f else 0.0

        max_co_sharers_link = max(
            (len(users & mset) - 1 for users in sharers_by_link.values() if users & mset),
            default=0,
        )

        delays = sorted(
            (ts - posts[pid][1]).total_seconds()
            for pid, sharers in shares_by_post.items()
            for a, ts in sharers
            if a in mset
        )
        median_delay_s = delays[len(delays) // 2] if delays else -1

        print(
            f"- {group_key:12s} (n={len(members):3d}) | "
            f"24h creation peak={peak_24h:2d} (threshold {thresholds['creation_burst']}) | "
            f"max accounts/device={max_dev:2d} (threshold {thresholds['shared_device']}) | "
            f"internal follows={internal_ratio:.2f} (threshold {thresholds['closed_community']}) | "
            f"max co_sharers/link={max_co_sharers_link:2d} (threshold {thresholds['co_amplification']}) | "
            f"median delay={median_delay_s:6.0f}s"
        )

    if "A" in groups and "B" in groups:
        a_set, b_set = set(groups["A"]), set(groups["B"])
        a_links = {u for pid, (author, _) in posts.items() if author in a_set for u in post_links.get(pid, set())}
        b_links = {u for pid, (author, _) in posts.items() if author in b_set for u in post_links.get(pid, set())}
        a_tags = {t for pid, (author, _) in posts.items() if author in a_set for t in post_hashtags.get(pid, set())}
        b_tags = {t for pid, (author, _) in posts.items() if author in b_set for t in post_hashtags.get(pid, set())}
        shared_ab_devs = [d for d, users in dev_users.items() if (users & a_set) and (users & b_set)]
        ab_follows = [(s, t) for s, t in seen_follows if s in a_set and t in b_set]
        ba_follows = [(s, t) for s, t in seen_follows if s in b_set and t in a_set]
        decoy_set = {a for k, lst in groups.items() if k.startswith("decoy") for a in lst}
        decoy_links = {u for pid, sharers in shares_by_post.items() for a, _ in sharers if a in decoy_set for u in post_links.get(pid, set())}
        decoy_tags = {t for pid, (author, _) in posts.items() if author in decoy_set for t in post_hashtags.get(pid, set())}
        print("\n=== Cluster A <-> Cluster B linkage ===")
        print(f"- Shared links (A & B):    {len(a_links & b_links)}/{len(a_links)} of A's links ({sorted(a_links & b_links)})")
        print(f"- Shared hashtags (A & B): {len(a_tags & b_tags)}/{len(a_tags)} of A's hashtags ({sorted(a_tags & b_tags)})")
        print(f"- Shared devices (A & B):  {len(shared_ab_devs)}")
        print(f"- Cross-follows (A -> B / B -> A): {len(ab_follows)} / {len(ba_follows)} (bridge accounts: {len({s for s, _ in ab_follows} | {t for _, t in ba_follows})} in A, {len({t for _, t in ab_follows} | {s for s, _ in ba_follows})} in B)")
        print(f"- Decoy overlap with A/B links or hashtags: links={len(decoy_links & (a_links | b_links))}, hashtags={len(decoy_tags & (a_tags | b_tags))}")

    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate data/corpus/ against ingest.py and config/thresholds.json")
    parser.add_argument("--corpus", type=Path, default=Path("data/corpus"))
    parser.add_argument("--thresholds", type=Path, default=Path("config/thresholds.json"))
    args = parser.parse_args()
    sys.exit(validate(args.corpus, args.thresholds))


if __name__ == "__main__":
    main()
