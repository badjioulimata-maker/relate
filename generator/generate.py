#!/usr/bin/env python3
"""
Synthetic corpus generator — Relate I2 Project (Madix's role).

Produces the 8 JSON files in data/corpus/ matching ingest.py,
config/thresholds.json, queries/01_co_amplification.cypher and agent/INPUT_CONTRACT.md:
  - accounts.json      : [{id, handle, created_at}]
  - posts.json         : [{id, author_id, ts, text}]
  - shares.json        : [{account_id, post_id, ts}]
  - links.json         : [{post_id, url}]
  - hashtags.json      : [{post_id, name}]
  - devices.json       : [{id, account_id}]
  - follows.json       : [{source_id, target_id}]
  - ground_truth.json  : [{account_id, cluster, label, expected_score}] (outside Relate)

Milestones:
  - v1   (8 Dec): 600 organic accounts + 45 Cluster A accounts (noisy, 5/5 signals)
  - full (9 Dec): adds 28 Cluster B accounts (discreet, 2/5 signals)
                   + 60 decoys (25 fans, 20 event, 15 creation wave, 1/5 each)
"""

from __future__ import annotations

import argparse
import json
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple


DEFAULT_SEED = 20261212

# Time windows (ISO-8601 without a Z suffix, same as the mini-corpus in ingest.py)
ORG_CREATION_START = datetime(2025, 4, 1, 0, 0, 0)
ORG_CREATION_END = datetime(2026, 11, 20, 23, 59, 59)
ACTIVITY_START = datetime(2026, 11, 1, 0, 0, 0)
ACTIVITY_END = datetime(2026, 12, 8, 23, 59, 59)

NUM_ORGANIC = 600
NUM_CLUSTER_A = 45
NUM_CLUSTER_B = 28
NUM_DECOY_FANS = 25
NUM_DECOY_EVENT = 20
NUM_DECOY_WAVE = 15

TOPICS: Dict[str, Dict[str, List[str]]] = {
    "tech": {
        "hashtags": ["tech", "ai", "opensource", "dev", "cyber", "linux", "cloud", "data"],
        "links": [
            f"https://tech-weekly.example.org/article-{i:02d}" for i in range(1, 81)
        ],
        "templates": [
            "A very interesting read on how open source tools have evolved this year.",
            "We tested an embedded graph database at work, and the performance is clean.",
            "Lessons learned after two weeks on the new cloud deployment.",
            "Still impressed by the quality of the dev talks this autumn.",
            "A quick reminder about security best practices for your repositories.",
        ],
    },
    "sport": {
        "hashtags": ["sport", "football", "running", "cycling", "basket", "tennis", "marathon", "dakar"],
        "links": [
            f"https://sport-watch.example.org/analysis-{i:02d}" for i in range(1, 81)
        ],
        "templates": [
            "A 12 km run in the cool morning air today, it feels amazing.",
            "What a match last night, the final quarter was completely wild.",
            "Half-marathon goal this spring, training seriously again.",
            "A great bike ride despite the wind today.",
            "The young players on the team are really stepping up this season.",
        ],
    },
    "culture": {
        "hashtags": ["cinema", "reading", "music", "exhibition", "theatre", "comics", "podcast", "series"],
        "links": [
            f"https://culture-screen.example.org/review-{i:02d}" for i in range(1, 81)
        ],
        "templates": [
            "Just out of the cinema, the direction and soundtrack are remarkable.",
            "Finished this novel in two evenings, I really recommend it.",
            "A superb exhibition this weekend, the scenography is worth the trip.",
            "Discovered a fascinating podcast on the history of music.",
            "An improvised theatre evening, we did not see the time pass.",
        ],
    },
    "food": {
        "hashtags": ["food", "recipe", "pastry", "bakery", "coffee", "market", "season"],
        "links": [
            f"https://seasonal-table.example.org/recipe-{i:02d}" for i in range(1, 81)
        ],
        "templates": [
            "First attempt at homemade sourdough bread: the crust finally worked!",
            "Back from the market with fresh vegetables to cook tonight.",
            "Nothing beats a good filter coffee to start the day.",
            "A simple recipe, tested and approved by everyone at the table.",
            "I spent the afternoon perfecting my puff pastry.",
        ],
    },
    "science": {
        "hashtags": ["science", "climate", "space", "biology", "physics", "energy", "research"],
        "links": [
            f"https://science-review.example.org/report-{i:02d}" for i in range(1, 81)
        ],
        "templates": [
            "The new telescope images are impressively sharp.",
            "A very clear popular-science article on energy storage.",
            "Fascinating to see how quickly biodiversity bounces back in the city.",
            "A well-sourced paper to understand the latest climate readings.",
            "A public lecture at the university tonight on quantum physics.",
        ],
    },
    "travel": {
        "hashtags": ["travel", "train", "hiking", "mountain", "photo", "heritage", "weekend"],
        "links": [
            f"https://travel-notes.example.org/route-{i:02d}" for i in range(1, 81)
        ],
        "templates": [
            "A car-free weekend by train, very relaxing with beautiful landscapes.",
            "The autumn colours in the mountains are incredible this week.",
            "A few photos taken at dawn on the coastal trail.",
            "A small detour through a village discovered almost by chance.",
            "Planning the next hiking route for the long weekend.",
        ],
    },
}

FIRST_NAMES = [
    "ana", "moussa", "aissatou", "cheikh", "fatou", "mamadou", "aminata", "ibrahima",
    "camille", "lucas", "lea", "hugo", "chloe", "nathan", "emma", "louis",
    "manon", "theo", "jade", "arthur", "clara", "jules", "ines", "gabriel",
    "sarah", "raphael", "alice", "adam", "louise", "paul", "eva", "maelle",
    "omar", "mariama", "ousmane", "ndeye", "abdoulaye", "khady", "souleymane", "binta",
    "tom", "lina", "noah", "romane", "sacha", "axel", "nina", "maxime",
    "antoine", "jeanne", "romain", "elodie", "baptiste", "marine", "quentin", "celine",
    "nicolas", "sophie", "mathieu", "audrey", "benjamin", "claire", "florian", "laura",
]

LAST_NAMES = [
    "diop", "ndiaye", "fall", "seck", "ba", "sall", "faye", "gueye",
    "sy", "sarr", "diallo", "mbaye", "cisse", "kane", "thiam", "niang",
    "martin", "bernard", "thomas", "petit", "robert", "richard", "durand", "dubois",
    "moreau", "laurent", "simon", "michel", "lefevre", "leroy", "roux", "david",
    "bertrand", "morel", "fournier", "girard", "bonnet", "dupont", "lambert", "fontaine",
    "rousseau", "vincent", "muller", "faure", "andre", "mercier", "blanc", "guerin",
]

# Coordinated Cluster A campaign (noisy)
CLUSTER_A_HASHTAGS = ["hiddentruth", "boycott2026", "scandalinfo", "citizenawakening"]
CLUSTER_A_LINKS = [
    "https://alert-info-24.example.net/exclusive-file-01",
    "https://alert-info-24.example.net/shocking-revelations-02",
    "https://truth-direct.example.net/share-appeal-03",
    "https://truth-direct.example.net/forbidden-investigation-04",
]
CLUSTER_A_TEXTS = [
    "URGENT: what they refuse to show you in the mainstream media, share it widely!",
    "Total scandal: the official figures do not add up, pass this link around before it is taken down.",
    "Time to open your eyes, everyone must see this file today.",
    "Share it widely! Nobody talks about it, but the proof is there.",
    "General alert: boycott now, forward it to all your contacts!",
    "Yet another damning piece of evidence hidden from the public. Sharing is a must!",
]


def fmt_ts(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


def random_dt(rng: random.Random, start: datetime, end: datetime) -> datetime:
    delta_s = int((end - start).total_seconds())
    if delta_s <= 0:
        return start
    return start + timedelta(seconds=rng.randint(0, delta_s))


@dataclass
class Corpus:
    accounts: Dict[str, Tuple[str, datetime]] = field(default_factory=dict)  # id -> (handle, created_at)
    posts: Dict[str, Tuple[str, datetime, str]] = field(default_factory=dict)  # id -> (author_id, ts, text)
    shares: Dict[Tuple[str, str], datetime] = field(default_factory=dict)    # (account_id, post_id) -> ts
    links: Set[Tuple[str, str]] = field(default_factory=set)                 # (post_id, url)
    hashtags: Set[Tuple[str, str]] = field(default_factory=set)              # (post_id, name)
    devices: Set[Tuple[str, str]] = field(default_factory=set)               # (device_id, account_id)
    follows: Set[Tuple[str, str]] = field(default_factory=set)               # (source_id, target_id)

    # Ground truth: account_id -> (cluster, label, expected_score)  # labels and field names follow the agent contract (English since 10 Dec 2026)
    ground_truth: Dict[str, Tuple[Optional[str], str, int]] = field(default_factory=dict)

    _next_acc: int = 1
    _next_post: int = 1
    _next_dev: int = 1
    _used_handles: Set[str] = field(default_factory=set)

    def add_account(
        self,
        handle: str,
        created_at: datetime,
        label: str,
        cluster: Optional[str],
        expected_score: int,
    ) -> str:
        acc_id = f"c{self._next_acc:04d}"
        self._next_acc += 1
        clean = handle if handle.startswith("@") else f"@{handle}"
        base = clean
        suffix = 2
        while clean in self._used_handles:
            clean = f"{base}_{suffix}"
            suffix += 1
        self._used_handles.add(clean)
        self.accounts[acc_id] = (clean, created_at)
        self.ground_truth[acc_id] = (cluster, label, expected_score)
        return acc_id

    def new_device_id(self) -> str:
        dev_id = f"dev-{self._next_dev:04d}"
        self._next_dev += 1
        return dev_id

    def assign_device(self, account_id: str, device_id: str) -> None:
        self.devices.add((device_id, account_id))

    def add_follow(self, src_id: str, dst_id: str) -> None:
        if src_id != dst_id:
            self.follows.add((src_id, dst_id))

    def add_post(
        self,
        author_id: str,
        ts: datetime,
        text: str,
        hashtags: Optional[List[str]] = None,
        links: Optional[List[str]] = None,
    ) -> str:
        author_created = self.accounts[author_id][1]
        if ts < author_created:
            ts = author_created + timedelta(minutes=5)
        post_id = f"p{self._next_post:05d}"
        self._next_post += 1
        self.posts[post_id] = (author_id, ts, text)
        for tag in hashtags or []:
            clean_tag = tag.strip().lower().lstrip("#")
            if clean_tag:
                self.hashtags.add((post_id, clean_tag))
        for url in links or []:
            clean_url = url.strip()
            if clean_url:
                self.links.add((post_id, clean_url))
        return post_id

    def add_share(self, account_id: str, post_id: str, ts: datetime) -> bool:
        acc_created = self.accounts[account_id][1]
        post_ts = self.posts[post_id][1]
        min_ts = max(acc_created, post_ts)
        if ts < min_ts:
            return False
        key = (account_id, post_id)
        if key not in self.shares:
            self.shares[key] = ts
            return True
        return False


def make_organic_handle(rng: random.Random) -> str:
    style = rng.random()
    fn = rng.choice(FIRST_NAMES)
    ln = rng.choice(LAST_NAMES)
    if style < 0.40:
        return f"@{fn}_{ln}{rng.randint(1, 99)}"
    if style < 0.70:
        return f"@{fn}_{ln[:3]}{rng.randint(10, 99)}"
    if style < 0.88:
        return f"@{fn}{ln[:2]}_{rng.randint(85, 99)}"
    return f"@{fn}_{rng.choice(['dakar', 'sn', 'paris', 'lyon', 'nantes', 'dev', 'tech'])}{rng.randint(1, 99)}"


def generate_organic_population(corpus: Corpus, rng: random.Random, count: int = NUM_ORGANIC) -> Dict[str, List[str]]:
    """
    Generates 600 organic accounts calibrated below every threshold in config/thresholds.json:
    - Creation spread over ~19 months (< 10 creations/24h)
    - 1 personal device (+ 15% second device) and 6 households of 2 people (< 3 accounts/device)
    - Open topic communities (50% same topic, 50% other topics)
    - Shares spread over 5 min to 48 h, varied links (< 3 co-sharers/link)
    """
    topic_names = list(TOPICS.keys())
    by_topic: Dict[str, List[str]] = {t: [] for t in topic_names}
    account_topic: Dict[str, str] = {}
    all_organic: List[str] = []

    # 1. Accounts and devices
    for _ in range(count):
        topic = rng.choice(topic_names)
        created_at = random_dt(rng, ORG_CREATION_START, ORG_CREATION_END)
        acc_id = corpus.add_account(
            handle=make_organic_handle(rng),
            created_at=created_at,
            label="organic",
            cluster=None,
            expected_score=0,
        )
        all_organic.append(acc_id)
        by_topic[topic].append(acc_id)
        account_topic[acc_id] = topic

        corpus.assign_device(acc_id, corpus.new_device_id())
        if rng.random() < 0.15:
            corpus.assign_device(acc_id, corpus.new_device_id())

    # Realistic noise: 6 households of 2 accounts sharing a family device (< threshold 3)
    household_sample = rng.sample(all_organic, 12)
    for i in range(0, 12, 2):
        home_dev = corpus.new_device_id()
        corpus.assign_device(household_sample[i], home_dev)
        corpus.assign_device(household_sample[i + 1], home_dev)

    # 2. Organic FOLLOWS graph
    influencers_by_topic: Dict[str, List[str]] = {
        topic: rng.sample(members, min(3, len(members)))
        for topic, members in by_topic.items()
    }

    for acc_id in all_organic:
        topic = account_topic[acc_id]
        same_topic = by_topic[topic]
        num_follows = rng.randint(8, 18)
        n_same = num_follows // 2
        n_cross = num_follows - n_same

        for inf in rng.sample(influencers_by_topic[topic], rng.randint(1, 2)):
            corpus.add_follow(acc_id, inf)
        for dst in rng.sample(same_topic, min(n_same, len(same_topic))):
            corpus.add_follow(acc_id, dst)
        for dst in rng.sample(all_organic, min(n_cross, len(all_organic))):
            corpus.add_follow(acc_id, dst)

    following_map: Dict[str, List[str]] = {a: [] for a in all_organic}
    for src, dst in corpus.follows:
        if src in following_map:
            following_map[src].append(dst)

    # 3. Organic posts
    posts_by_author: Dict[str, List[str]] = {a: [] for a in all_organic}
    all_influencers = {inf for lst in influencers_by_topic.values() for inf in lst}
    organic_posts_by_topic: Dict[str, List[str]] = {t: [] for t in topic_names}

    for acc_id in all_organic:
        topic = account_topic[acc_id]
        cfg = TOPICS[topic]
        n_posts = rng.randint(4, 8) if acc_id in all_influencers else rng.randint(1, 4)
        start_ts = max(ACTIVITY_START, corpus.accounts[acc_id][1] + timedelta(hours=1))
        if start_ts >= ACTIVITY_END - timedelta(hours=2):
            continue
        for _ in range(n_posts):
            ts = random_dt(rng, start_ts, ACTIVITY_END - timedelta(hours=2))
            text = rng.choice(cfg["templates"])
            tags = rng.sample(cfg["hashtags"], rng.randint(1, 2))
            links = [rng.choice(cfg["links"])] if rng.random() < 0.35 else []
            post_id = corpus.add_post(acc_id, ts, text, hashtags=tags, links=links)
            posts_by_author[acc_id].append(post_id)
            organic_posts_by_topic[topic].append(post_id)

    # 4. Organic shares, spread out (5 min to 48 h)
    # Cap at 3 distinct sharers per organic link (<= 2 co_sharers, strictly below threshold 3)
    post_to_links: Dict[str, List[str]] = {}
    for pid, url in corpus.links:
        post_to_links.setdefault(pid, []).append(url)
    organic_link_sharers: Dict[str, Set[str]] = {}

    for acc_id in all_organic:
        topic = account_topic[acc_id]
        candidates: List[str] = []
        for dst in following_map[acc_id]:
            candidates.extend(posts_by_author.get(dst, []))
        if not candidates:
            candidates = organic_posts_by_topic[topic]
        if not candidates:
            continue

        n_shares = rng.randint(2, 6)
        rng.shuffle(candidates)
        shared_count = 0
        for post_id in candidates:
            if shared_count >= n_shares:
                break
            urls = post_to_links.get(post_id, [])
            if any(len(organic_link_sharers.get(u, set()) | {acc_id}) > 3 for u in urls):
                continue
            post_ts = corpus.posts[post_id][1]
            delay_s = int(rng.uniform(300, 48 * 3600))
            share_ts = post_ts + timedelta(seconds=delay_s)
            if share_ts <= ACTIVITY_END and corpus.add_share(acc_id, post_id, share_ts):
                shared_count += 1
                for u in urls:
                    organic_link_sharers.setdefault(u, set()).add(acc_id)

    return by_topic


def generate_cluster_a(
    corpus: Corpus,
    rng: random.Random,
    organic_ids: List[str],
    size: int = NUM_CLUSTER_A,
) -> List[str]:
    """
    Generates Cluster A (45 accounts, noisy), clearly above the 5 thresholds in config/thresholds.json:
    1. creation_burst (>= 10/24h)          : 45 accounts created in 25 minutes (2026-12-06 02:10-02:35)
    2. shared_device (>= 3 accounts/dev) : 6 shared devices (7-8 accounts per device)
    3. closed_community (>= 0.80 internal) : ~75% internal density, 1-2 external follows (> 93% internal)
    4. co_amplification (>= 3 co-sharers)   : 16 posts on 4 target links, 38-43 co-sharers/link
    5. sync_windows_24h (>= 3)  : 16 groupd share waves in 15-90s (6 of them in 24h)
    """
    burst_start = datetime(2026, 12, 6, 2, 10, 0)
    burst_end = burst_start + timedelta(minutes=25)

    shared_devices = [corpus.new_device_id() for _ in range(6)]
    prefixes = ["flash_info", "free_echo", "direct_news", "citizen_alert", "real_voice", "pulse_news"]

    cluster_ids: List[str] = []
    for i in range(size):
        created_at = random_dt(rng, burst_start, burst_end)
        handle = f"@{prefixes[i % len(prefixes)]}_{i + 1:02d}"
        acc_id = corpus.add_account(
            handle=handle,
            created_at=created_at,
            label="coordinated",
            cluster="A",
            expected_score=5,
        )
        cluster_ids.append(acc_id)
        corpus.assign_device(acc_id, shared_devices[i % len(shared_devices)])
        if rng.random() < 0.25:
            corpus.assign_device(acc_id, shared_devices[(i + 1) % len(shared_devices)])

    # Closed community: ~75% internal density + 1-2 external follows max
    for src in cluster_ids:
        for dst in cluster_ids:
            if src != dst and rng.random() < 0.75:
                corpus.add_follow(src, dst)
        for ext in rng.sample(organic_ids, rng.randint(1, 2)):
            corpus.add_follow(src, ext)

    # 16 campaign posts on 6, 7 and 8 Dec (at least 5 waves per 24h window)
    pilots = cluster_ids[:4]
    campaign_start = datetime(2026, 12, 6, 9, 0, 0)
    campaign_posts: List[Tuple[str, str]] = []

    for k in range(16):
        author_id = pilots[k % len(pilots)]
        post_ts = campaign_start + timedelta(hours=k * 3 + rng.randint(0, 1), minutes=rng.randint(0, 40))
        if post_ts > ACTIVITY_END - timedelta(minutes=5):
            post_ts = ACTIVITY_END - timedelta(minutes=10 + k)
        text = CLUSTER_A_TEXTS[k % len(CLUSTER_A_TEXTS)]
        tags = rng.sample(CLUSTER_A_HASHTAGS, 2)
        links = [CLUSTER_A_LINKS[k % len(CLUSTER_A_LINKS)]]
        post_id = corpus.add_post(author_id, post_ts, text, hashtags=tags, links=links)
        campaign_posts.append((post_id, author_id))

    # Massive co-amplification + tight synchronisation (15 to 90 seconds after posting)
    for post_id, author_id in campaign_posts:
        post_ts = corpus.posts[post_id][1]
        potential_sharers = [c for c in cluster_ids if c != author_id]
        n_sharers = rng.randint(int(len(potential_sharers) * 0.82), int(len(potential_sharers) * 0.95))
        for sharer in rng.sample(potential_sharers, n_sharers):
            delay_s = rng.randint(15, 90)
            corpus.add_share(sharer, post_id, post_ts + timedelta(seconds=delay_s))

    return cluster_ids


def generate_cluster_b(
    corpus: Corpus,
    rng: random.Random,
    organic_ids: List[str],
    cluster_a_ids: List[str],
    size: int = NUM_CLUSTER_B,
) -> List[str]:
    """
    Generates Cluster B (28 accounts, discreet cell of the same fake movement as A):
    coordinated with expected_score = 2/5 (co_amplification + closed_community).
    Lightly linked to Cluster A:
    - Same narrative: amplifies half of A's campaign links (2/4) and hashtags (2/4)
      at a spaced-out pace (20 min to 4 h delays, 7 h between posts)
    - Minimal direct link: 0 shared devices with A, only 3 bridge accounts in cross-follows
    - Stays discreet: spread-out creations (24 Nov - 5 Dec, < 10/24h), 2 accounts/device (< 3),
      no tight synchronisation, less closed community than A (~0.82 vs ~0.95).
    """
    creation_start = datetime(2026, 11, 24, 0, 0, 0)
    creation_end = datetime(2026, 12, 5, 23, 59, 59)

    shared_devices = [corpus.new_device_id() for _ in range(14)]
    prefixes = ["weak_signal", "white_noise", "soft_wave", "clear_murmur"]

    cluster_ids: List[str] = []
    for i in range(size):
        created_at = random_dt(rng, creation_start, creation_end)
        handle = f"@{prefixes[i % len(prefixes)]}_{i + 1:02d}"
        acc_id = corpus.add_account(
            handle=handle,
            created_at=created_at,
            label="coordinated",
            cluster="B",
            expected_score=2,
        )
        cluster_ids.append(acc_id)
        corpus.assign_device(acc_id, shared_devices[i % len(shared_devices)])

    # Less closed community than A: internal density 0.55 + 3 organic follows
    for src in cluster_ids:
        for dst in cluster_ids:
            if src != dst and rng.random() < 0.55:
                corpus.add_follow(src, dst)
        for ext in rng.sample(organic_ids, 3):
            corpus.add_follow(src, ext)

    # Minimal direct link to Cluster A: 3 bridge accounts in cross-follows (0 shared devices)
    for b_bridge, a_bridge in zip(cluster_ids[:3], cluster_a_ids[:3]):
        corpus.add_follow(b_bridge, a_bridge)
        corpus.add_follow(a_bridge, b_bridge)

    # 10 discreet campaign posts (6-8 Dec):
    # Shared movement narrative: half of A's campaign links (2/4) and hashtags (2/4),
    # blended with B's own softer framing links/hashtags, at a spaced-out pace.
    shared_a_links = CLUSTER_A_LINKS[:2]
    shared_a_hashtags = CLUSTER_A_HASHTAGS[:2]
    b_own_hashtags = ["greenfile", "localinquiry"]
    b_own_links = [
        "https://citizen-view.example.org/analysis-note-01",
        "https://citizen-view.example.org/analysis-note-02",
    ]
    b_texts = [
        "A measured analysis of a local file that deserves a closer look.",
        "Some context before forming an opinion on this dossier.",
        "We dug into this topic, the sources are cited in the article.",
    ]
    pilots = cluster_ids[:2]
    campaign_start = datetime(2026, 12, 6, 9, 0, 0)
    campaign_posts: List[str] = []
    for k in range(10):
        author_id = pilots[k % len(pilots)]
        post_ts = campaign_start + timedelta(hours=k * 7, minutes=rng.randint(0, 50))
        if post_ts > ACTIVITY_END - timedelta(minutes=5):
            post_ts = ACTIVITY_END - timedelta(minutes=10 + k)
        text = b_texts[k % len(b_texts)]
        if k % 5 < 3:
            # 6/10 posts amplify half of Cluster A's campaign links & hashtags
            tags = [shared_a_hashtags[k % len(shared_a_hashtags)], b_own_hashtags[k % len(b_own_hashtags)]]
            links = [shared_a_links[k % len(shared_a_links)]]
        else:
            # 4/10 posts use B's own discreet framing links & hashtags
            tags = list(b_own_hashtags)
            links = [b_own_links[k % len(b_own_links)]]
        post_id = corpus.add_post(author_id, post_ts, text, hashtags=tags, links=links)
        campaign_posts.append(post_id)

    # Co-amplification above threshold + spread-out delays (20 min to 4 h).
    # Sharers are drawn from a fixed pool of 23 accounts: the union per link
    # stays at 22 co-sharers instead of saturating at 27.
    campaign_pool = rng.sample(cluster_ids, 23)
    for post_id in campaign_posts:
        post_ts = corpus.posts[post_id][1]
        n_sharers = rng.randint(21, 23)
        for sharer in rng.sample(campaign_pool, n_sharers):
            if sharer == corpus.posts[post_id][0]:
                continue
            delay_s = rng.randint(20 * 60, 4 * 3600)
            share_ts = post_ts + timedelta(seconds=delay_s)
            if share_ts <= ACTIVITY_END:
                corpus.add_share(sharer, post_id, share_ts)

    return cluster_ids


def generate_decoys(
    corpus: Corpus,
    rng: random.Random,
    organic_ids: List[str],
) -> Dict[str, List[str]]:
    """
    Generates the 3 decoys (label 'decoy', cluster None, expected_score = 1):
    each triggers only ONE signal, to trap naive single-signal detection
    without ever reaching the multi-signal alert (3).
    - fans: 25 accounts sharing massively 1 dedicated viral organic post
      -> co_amplification only (24 co-sharers, threshold 3). The rest is clean:
      spread-out creations, 1 device each, follows to influencers.
    - event: 20 accounts sharing 3 linkless posts of the same event within
      2-6 minutes -> synchronisation only (3 waves/24h, threshold 3).
      No shared link: 0 co-sharers on links (strictly below threshold 3).
    - wave: 15 accounts created on the same day (7 Dec, 15 in 24h, threshold 10)
      -> creation_burst only. Otherwise organic behaviour.
    """
    decoys: Dict[str, List[str]] = {"fans": [], "event": [], "wave": []}

    # --- Fan decoys: co-amplification only ---
    # Dedicated viral post by an organic account (not shared by other organics)
    viral_author = rng.choice(organic_ids)
    viral_ts = datetime(2026, 12, 4, 15, 0, 0)
    viral_post = corpus.add_post(
        viral_author,
        viral_ts,
        "Highly anticipated interview tonight, here is the full article!",
        hashtags=["culture", "news"],
        links=["https://culture-screen.example.org/viral-interview-exclusive"],
    )
    for i in range(NUM_DECOY_FANS):
        acc_id = corpus.add_account(
            handle=f"@news_fan_{i + 1:02d}",
            created_at=random_dt(rng, ORG_CREATION_START, ORG_CREATION_END),
            label="decoy",
            cluster=None,
            expected_score=1,
        )
        decoys["fans"].append(acc_id)
        corpus.assign_device(acc_id, corpus.new_device_id())
        for dst in rng.sample(organic_ids, rng.randint(4, 8)):
            corpus.add_follow(acc_id, dst)
        delay_s = rng.randint(10 * 60, 3 * 3600)
        share_ts = viral_ts + timedelta(seconds=delay_s)
        if share_ts <= ACTIVITY_END:
            corpus.add_share(acc_id, viral_post, share_ts)

    # --- Event decoys: synchronisation only (no link so co_amplification stays 0 < 3) ---
    event_ids: List[str] = []
    for i in range(NUM_DECOY_EVENT):
        acc_id = corpus.add_account(
            handle=f"@finals_supporter_{i + 1:02d}",
            created_at=random_dt(rng, ORG_CREATION_START, ORG_CREATION_END),
            label="decoy",
            cluster=None,
            expected_score=1,
        )
        event_ids.append(acc_id)
        decoys["event"].append(acc_id)
        corpus.assign_device(acc_id, corpus.new_device_id())
        for dst in rng.sample(organic_ids, rng.randint(6, 10)):
            corpus.add_follow(acc_id, dst)
    event_start = datetime(2026, 12, 7, 18, 0, 0)
    for k in range(3):
        author_id = event_ids[k]
        post_ts = event_start + timedelta(hours=k * 2)
        post_id = corpus.add_post(
            author_id, post_ts,
            "The final tonight, everyone in front of the match!",
            hashtags=["final", "sport"], links=[],
        )
        for sharer in event_ids:
            if sharer == author_id:
                continue
            delay_s = rng.randint(120, 360)
            corpus.add_share(sharer, post_id, post_ts + timedelta(seconds=delay_s))

    # --- Creation-wave decoys: burst only ---
    wave_start = datetime(2026, 12, 7, 9, 0, 0)
    wave_end = wave_start + timedelta(hours=6)
    for i in range(NUM_DECOY_WAVE):
        acc_id = corpus.add_account(
            handle=f"@new_dec_{i + 1:02d}",
            created_at=random_dt(rng, wave_start, wave_end),
            label="decoy",
            cluster=None,
            expected_score=1,
        )
        decoys["wave"].append(acc_id)
        corpus.assign_device(acc_id, corpus.new_device_id())
        for dst in rng.sample(organic_ids, rng.randint(8, 15)):
            corpus.add_follow(acc_id, dst)
        # 1-3 organic posts + spread-out shares, like a normal account
        start_ts = max(ACTIVITY_START, corpus.accounts[acc_id][1] + timedelta(hours=1))
        for _ in range(rng.randint(1, 3)):
            ts = random_dt(rng, start_ts, ACTIVITY_END - timedelta(hours=2))
            cfg = TOPICS["sport"]
            corpus.add_post(
                acc_id, ts, rng.choice(cfg["templates"]),
                hashtags=rng.sample(cfg["hashtags"], 1),
            )

    return decoys


def write_json(path: Path, data: List[Dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def export_corpus(corpus: Corpus, out_dir: Path) -> Dict[str, int]:
    accounts_out = [
        {"id": aid, "handle": handle, "created_at": fmt_ts(ts)}
        for aid, (handle, ts) in sorted(corpus.accounts.items())
    ]
    posts_out = [
        {"id": pid, "author_id": author_id, "ts": fmt_ts(ts), "text": text}
        for pid, (author_id, ts, text) in sorted(corpus.posts.items())
    ]
    shares_out = [
        {"account_id": aid, "post_id": pid, "ts": fmt_ts(ts)}
        for (aid, pid), ts in sorted(corpus.shares.items())
    ]
    links_out = [
        {"post_id": pid, "url": url}
        for pid, url in sorted(corpus.links)
    ]
    hashtags_out = [
        {"post_id": pid, "name": name}
        for pid, name in sorted(corpus.hashtags)
    ]
    devices_out = [
        {"id": did, "account_id": aid}
        for did, aid in sorted(corpus.devices)
    ]
    follows_out = [
        {"source_id": src, "target_id": dst}
        for src, dst in sorted(corpus.follows)
    ]
    gt_out = [
        {
            "account_id": aid,
            "cluster": cluster,
            "label": label,
            "expected_score": score,
        }
        for aid, (cluster, label, score) in sorted(corpus.ground_truth.items())
    ]

    write_json(out_dir / "accounts.json", accounts_out)
    write_json(out_dir / "posts.json", posts_out)
    write_json(out_dir / "shares.json", shares_out)
    write_json(out_dir / "links.json", links_out)
    write_json(out_dir / "hashtags.json", hashtags_out)
    write_json(out_dir / "devices.json", devices_out)
    write_json(out_dir / "follows.json", follows_out)
    write_json(out_dir / "ground_truth.json", gt_out)

    return {
        "accounts": len(accounts_out),
        "posts": len(posts_out),
        "shares": len(shares_out),
        "links": len(links_out),
        "hashtags": len(hashtags_out),
        "devices": len(devices_out),
        "follows": len(follows_out),
        "ground_truth": len(gt_out),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Synthetic corpus generator I2 (Relate)")
    parser.add_argument("--stage", choices=["v1", "full"], default="v1", help="Milestone: v1 (8 Dec) or full (9 Dec)")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help=f"Fixed seed (default: {DEFAULT_SEED})")
    parser.add_argument("--out", type=Path, default=Path("data/corpus"), help="JSON output folder")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    corpus = Corpus()

    by_topic = generate_organic_population(corpus, rng, count=NUM_ORGANIC)
    organic_ids = [aid for members in by_topic.values() for aid in members]
    cluster_a_ids = generate_cluster_a(corpus, rng, organic_ids=organic_ids, size=NUM_CLUSTER_A)

    if args.stage == "full":
        generate_cluster_b(corpus, rng, organic_ids=organic_ids, cluster_a_ids=cluster_a_ids, size=NUM_CLUSTER_B)
        generate_decoys(corpus, rng, organic_ids=organic_ids)

    counts = export_corpus(corpus, args.out)
    print(f"Corpus '{args.stage}' generated in {args.out.resolve()} (seed={args.seed})")
    print(json.dumps(counts, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
