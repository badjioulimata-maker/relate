#!/usr/bin/env python3
"""
Validation d'intégrité du corpus JSON et vérification face à config/seuils.json.
Usage : python3 generator/validate.py --corpus data/corpus --seuils config/seuils.json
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
        raise FileNotFoundError(f"Fichier manquant : {path}")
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


def validate(corpus_dir: Path, seuils_path: Path) -> int:
    errors: List[str] = []
    data = {}
    for name in REQUIRED_FILES:
        try:
            data[name] = load_json(corpus_dir / name)
        except Exception as e:
            print(f"ECHEC : {e}", file=sys.stderr)
            return 1

    seuils = load_json(seuils_path)

    # 1. Accounts
    accounts: Dict[str, Tuple[str, datetime]] = {}
    handles: Set[str] = set()
    for a in data["accounts.json"]:
        aid, handle, ts = a["id"], a["handle"], parse_ts(a["created_at"])
        if aid in accounts:
            errors.append(f"Doublon account id: {aid}")
        if handle in handles:
            errors.append(f"Doublon handle: {handle}")
        accounts[aid] = (handle, ts)
        handles.add(handle)

    # 2. Posts
    posts: Dict[str, Tuple[str, datetime]] = {}
    for p in data["posts.json"]:
        pid, author_id, ts = p["id"], p["author_id"], parse_ts(p["ts"])
        if pid in posts:
            errors.append(f"Doublon post id: {pid}")
        if author_id not in accounts:
            errors.append(f"Auteur inconnu dans posts.json: {author_id}")
        elif ts < accounts[author_id][1]:
            errors.append(f"Post {pid} antérieur à la création de {author_id}")
        posts[pid] = (author_id, ts)

    # 3. Shares
    seen_shares: Set[Tuple[str, str]] = set()
    shares_by_post: Dict[str, List[Tuple[str, datetime]]] = defaultdict(list)
    for s in data["shares.json"]:
        aid, pid, ts = s["account_id"], s["post_id"], parse_ts(s["ts"])
        if aid not in accounts or pid not in posts:
            errors.append(f"Share invalide: {s}")
            continue
        if (aid, pid) in seen_shares:
            errors.append(f"Doublon share: {(aid, pid)}")
        seen_shares.add((aid, pid))
        if ts < posts[pid][1] or ts < accounts[aid][1]:
            errors.append(f"Cohérence temporelle share violée: {aid} -> {pid}")
        shares_by_post[pid].append((aid, ts))

    # 4. Links & co-amplification par lien (identique à queries/01_co_amplification.cypher)
    post_links: Dict[str, Set[str]] = defaultdict(set)
    for l in data["links.json"]:
        pid, url = l["post_id"], l["url"]
        if pid not in posts:
            errors.append(f"Link sur post inconnu: {pid}")
        post_links[pid].add(url)

    sharers_by_link: Dict[str, Set[str]] = defaultdict(set)
    for pid, sharers in shares_by_post.items():
        for url in post_links.get(pid, set()):
            for aid, _ in sharers:
                sharers_by_link[url].add(aid)

    # 5. Hashtags
    for h in data["hashtags.json"]:
        if h["post_id"] not in posts:
            errors.append(f"Hashtag sur post inconnu: {h}")

    # 6. Devices
    dev_users: Dict[str, Set[str]] = defaultdict(set)
    for d in data["devices.json"]:
        did, aid = d["id"], d["account_id"]
        if aid not in accounts:
            errors.append(f"Device sur compte inconnu: {d}")
            continue
        dev_users[did].add(aid)

    # 7. Follows
    seen_follows: Set[Tuple[str, str]] = set()
    out_follows: Dict[str, Set[str]] = defaultdict(set)
    for f in data["follows.json"]:
        src, dst = f["source_id"], f["target_id"]
        if src not in accounts or dst not in accounts:
            errors.append(f"Follow invalide: {f}")
            continue
        if src == dst:
            errors.append(f"Auto-follow: {src}")
        if (src, dst) in seen_follows:
            errors.append(f"Doublon follow: {(src, dst)}")
        seen_follows.add((src, dst))
        out_follows[src].add(dst)

    # 8. Ground truth
    gt: Dict[str, Tuple[str, str, int]] = {}
    for g in data["ground_truth.json"]:
        aid = g["account_id"]
        if aid not in accounts:
            errors.append(f"ground_truth inconnu: {aid}")
        gt[aid] = (g["cluster"] or g["label"], g["label"], g["score_attendu"])
    if set(gt.keys()) != set(accounts.keys()):
        errors.append("ground_truth.json ne couvre pas exactement 100% des comptes")

    if errors:
        print(f"ECHEC : {len(errors)} erreur(s) détectée(s) :", file=sys.stderr)
        for err in errors[:20]:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("OK : Intégrité JSON, références et horodatages validés à 100%.")
    print(f"Seuils (config/seuils.json) : {seuils}\n")

    groups: Dict[str, List[str]] = defaultdict(list)
    for aid, (group_key, label, _) in gt.items():
        if label == "leurre":
            handle = accounts[aid][0]
            if handle.startswith(("@news_fan_", "@fan_")):
                groups["leurre:fans"].append(aid)
            elif handle.startswith(("@finals_supporter_", "@supporter_")):
                groups["leurre:event"].append(aid)
            elif handle.startswith(("@new_dec_", "@nouveau_")):
                groups["leurre:vague"].append(aid)
            else:
                groups["leurre"].append(aid)
        else:
            groups[group_key].append(aid)

    print("=== Diagnostic des 5 signaux par population ===")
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
            f"pic création 24h={peak_24h:2d} (seuil {seuils['rafale_creation']}) | "
            f"max comptes/dev={max_dev:2d} (seuil {seuils['appareil_partage']}) | "
            f"follows internes={internal_ratio:.2f} (seuil {seuils['communaute_fermee']}) | "
            f"max co_sharers/lien={max_co_sharers_link:2d} (seuil {seuils['co_amplification']}) | "
            f"délai médian={median_delay_s:6.0f}s"
        )

    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Valide data/corpus/ selon ingest.py et config/seuils.json")
    parser.add_argument("--corpus", type=Path, default=Path("data/corpus"))
    parser.add_argument("--seuils", type=Path, default=Path("config/seuils.json"))
    args = parser.parse_args()
    sys.exit(validate(args.corpus, args.seuils))


if __name__ == "__main__":
    main()
