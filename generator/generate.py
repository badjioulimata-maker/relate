#!/usr/bin/env python3
"""
Générateur de corpus synthétique — Projet I2 Relate (rôle de Madix).

Produit les 8 fichiers JSON dans data/corpus/ conformes à ingest.py,
config/seuils.json, queries/01_co_amplification.cypher et agent/CONTRAT_ENTREES.md :
  - accounts.json      : [{id, handle, created_at}]
  - posts.json         : [{id, author_id, ts, text}]
  - shares.json        : [{account_id, post_id, ts}]
  - links.json         : [{post_id, url}]
  - hashtags.json      : [{post_id, name}]
  - devices.json       : [{id, account_id}]
  - follows.json       : [{source_id, target_id}]
  - ground_truth.json  : [{account_id, cluster, label, score_attendu}] (hors Relate)

Jalons :
  - v1   (8 déc.) : 600 comptes organiques + 45 comptes Cluster A (bruyant, 5/5 signaux)
  - full (9 déc.) : ajout des 28 comptes Cluster B (discret, 2/5 signaux)
                   + 60 leurres (25 fans, 20 événement, 15 vague de création, 1/5 chacun)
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

# Fenêtres temporelles (ISO-8601 sans suffixe Z, identique au mini-corpus de ingest.py)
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
        "hashtags": ["tech", "ia", "opensource", "dev", "cyber", "linux", "cloud", "data"],
        "links": [
            f"https://tech-hebdo.example.org/article-{i:02d}" for i in range(1, 81)
        ],
        "templates": [
            "Lecture très intéressante sur l'évolution des outils open source cette année.",
            "On a testé une base de données graphe embarquée au boulot, les perfs sont propres.",
            "Retour d'expérience après deux semaines sur le nouveau déploiement cloud.",
            "Toujours impressionné par la qualité des conférences dev cet automne.",
            "Petit rappel sur les bonnes pratiques de sécurité pour vos dépôts.",
        ],
    },
    "sport": {
        "hashtags": ["sport", "foot", "running", "velo", "basket", "tennis", "marathon", "dakar"],
        "links": [
            f"https://chrono-sport.example.org/analyse-{i:02d}" for i in range(1, 81)
        ],
        "templates": [
            "Sortie de 12 km à la fraîche ce matin, ça fait un bien fou.",
            "Quel match hier soir, le dernier quart-temps était complètement fou.",
            "Objectif semi-marathon au printemps, on reprend sérieusement l'entraînement.",
            "Belle sortie vélo malgré le vent aujourd'hui.",
            "Les jeunes de l'équipe montent vraiment en puissance cette saison.",
        ],
    },
    "culture": {
        "hashtags": ["cinema", "lecture", "musique", "expo", "theatre", "bd", "podcast", "serie"],
        "links": [
            f"https://ecran-culture.example.org/chronique-{i:02d}" for i in range(1, 81)
        ],
        "templates": [
            "Je sors du cinéma, la mise en scène et la bande originale sont remarquables.",
            "Terminé ce roman en deux soirées, je recommande vraiment.",
            "Superbe exposition ce week-end, la scénographie vaut le détour.",
            "Découverte d'un podcast passionnant sur l'histoire de la musique.",
            "Soirée théâtre improvisée, on n'a pas vu le temps passer.",
        ],
    },
    "cuisine": {
        "hashtags": ["cuisine", "recette", "patisserie", "boulangerie", "cafe", "marche", "saison"],
        "links": [
            f"https://table-saison.example.org/recette-{i:02d}" for i in range(1, 81)
        ],
        "templates": [
            "Premier essai de pain au levain maison : la croûte est enfin réussie !",
            "Retour du marché avec des légumes frais pour cuisiner ce soir.",
            "Rien de mieux qu'un bon café filtre pour démarrer la journée.",
            "Recette simple testée et approuvée par toute la table.",
            "J'ai passé l'après-midi à perfectionner ma pâte feuilletée.",
        ],
    },
    "sciences": {
        "hashtags": ["sciences", "climat", "espace", "biologie", "physique", "energie", "recherche"],
        "links": [
            f"https://revue-sciences.example.org/dossier-{i:02d}" for i in range(1, 81)
        ],
        "templates": [
            "Les nouvelles images du télescope sont d'une netteté impressionnante.",
            "Article de vulgarisation très clair sur le stockage d'énergie.",
            "Passionnant de voir comment la biodiversité reprend vite en ville.",
            "Un papier bien sourcé pour comprendre les derniers relevés climatiques.",
            "Conférence publique à la fac ce soir sur la physique quantique.",
        ],
    },
    "voyages": {
        "hashtags": ["voyage", "train", "rando", "montagne", "photo", "patrimoine", "weekend"],
        "links": [
            f"https://carnets-route.example.org/itineraire-{i:02d}" for i in range(1, 81)
        ],
        "templates": [
            "Week-end en train sans voiture, hyper reposant et paysages magnifiques.",
            "Les couleurs d'automne en montagne sont incroyables cette semaine.",
            "Quelques photos prises au lever du jour sur le sentier côtier.",
            "Petit détour par un village découvert un peu par hasard.",
            "Préparation du prochain itinéraire de randonnée pour le pont.",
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

# Campagne coordonnée du Cluster A (bruyant)
CLUSTER_A_HASHTAGS = ["veritecachee", "boycott2026", "scandaleinfo", "reveilcitoyen"]
CLUSTER_A_LINKS = [
    "https://alerte-info-24.example.net/dossier-exclusif-01",
    "https://alerte-info-24.example.net/revelations-choc-02",
    "https://verite-direct.example.net/appel-partage-03",
    "https://verite-direct.example.net/enquete-interdite-04",
]
CLUSTER_A_TEXTS = [
    "URGENT : ce qu'on refuse de vous montrer dans les médias traditionnels, partagez massivement !",
    "Scandale total : les chiffres officiels ne tiennent pas, faites tourner ce lien avant suppression.",
    "Il est temps d'ouvrir les yeux, tout le monde doit voir ce dossier aujourd'hui.",
    "Partagez en masse ! Personne n'en parle mais les preuves sont là.",
    "Alerte générale : boycott immédiat, relayez à tous vos contacts !",
    "Encore une preuve accablante cachée au public. Partage obligatoire !",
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

    # Vérité terrain : account_id -> (cluster, label, score_attendu)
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
        score_attendu: int,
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
        self.ground_truth[acc_id] = (cluster, label, score_attendu)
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
    Génère 600 comptes organiques calibrés sous tous les seuils de config/seuils.json :
    - Création étalée sur ~19 mois (< 10 créations/24h)
    - 1 appareil personnel (+ 15% second appareil) et 6 foyers de 2 personnes (< 3 comptes/device)
    - Communautés thématiques ouvertes (50% même thème, 50% hors thème)
    - Partages étalés sur 5 min à 48 h, liens variés (< 3 co-sharers/lien)
    """
    topic_names = list(TOPICS.keys())
    by_topic: Dict[str, List[str]] = {t: [] for t in topic_names}
    account_topic: Dict[str, str] = {}
    all_organic: List[str] = []

    # 1. Comptes et appareils
    for _ in range(count):
        topic = rng.choice(topic_names)
        created_at = random_dt(rng, ORG_CREATION_START, ORG_CREATION_END)
        acc_id = corpus.add_account(
            handle=make_organic_handle(rng),
            created_at=created_at,
            label="organique",
            cluster=None,
            score_attendu=0,
        )
        all_organic.append(acc_id)
        by_topic[topic].append(acc_id)
        account_topic[acc_id] = topic

        corpus.assign_device(acc_id, corpus.new_device_id())
        if rng.random() < 0.15:
            corpus.assign_device(acc_id, corpus.new_device_id())

    # Bruit réaliste : 6 foyers de 2 comptes partageant un appareil familial (< seuil 3)
    household_sample = rng.sample(all_organic, 12)
    for i in range(0, 12, 2):
        home_dev = corpus.new_device_id()
        corpus.assign_device(household_sample[i], home_dev)
        corpus.assign_device(household_sample[i + 1], home_dev)

    # 2. Graphe FOLLOWS organique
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

    # 3. Publications organiques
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

    # 4. Partages organiques étalés (5 min à 48 h)
    # Cap à 3 partageurs distincts max par lien organique (<= 2 co_sharers, strictement < seuil 3)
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
    Génère le Cluster A (45 comptes, bruyant) dépassant nettement les 5 seuils de config/seuils.json :
    1. rafale_creation (>= 10/24h)          : 45 comptes créés en 25 minutes (2026-12-06 02:10-02:35)
    2. appareil_partage (>= 3 comptes/dev)  : 6 appareils partagés (7-8 comptes par appareil)
    3. communaute_fermee (>= 0.80 interne)  : ~75% densité interne, 1-2 follows externes (> 93% interne)
    4. co_amplification (>= 3 co-sharers)   : 16 posts sur 4 liens cibles, 38-43 co-sharers/lien
    5. synchronisation_fenetres_24h (>= 3)  : 16 vagues de partages groupés en 15-90s (dont 6 en 24h)
    """
    burst_start = datetime(2026, 12, 6, 2, 10, 0)
    burst_end = burst_start + timedelta(minutes=25)

    shared_devices = [corpus.new_device_id() for _ in range(6)]
    prefixes = ["info_flash", "echo_libre", "actu_direct", "citoyen_alerte", "voix_reelle", "pulse_news"]

    cluster_ids: List[str] = []
    for i in range(size):
        created_at = random_dt(rng, burst_start, burst_end)
        handle = f"@{prefixes[i % len(prefixes)]}_{i + 1:02d}"
        acc_id = corpus.add_account(
            handle=handle,
            created_at=created_at,
            label="coordonne",
            cluster="A",
            score_attendu=5,
        )
        cluster_ids.append(acc_id)
        corpus.assign_device(acc_id, shared_devices[i % len(shared_devices)])
        if rng.random() < 0.25:
            corpus.assign_device(acc_id, shared_devices[(i + 1) % len(shared_devices)])

    # Communauté fermée : ~75% de densité interne + 1-2 follows externes max
    for src in cluster_ids:
        for dst in cluster_ids:
            if src != dst and rng.random() < 0.75:
                corpus.add_follow(src, dst)
        for ext in rng.sample(organic_ids, rng.randint(1, 2)):
            corpus.add_follow(src, ext)

    # 16 posts de campagne sur les 6, 7 et 8 déc. (au moins 5 vagues par fenêtre de 24h)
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

    # Co-amplification massive + synchronisation serrée (15 à 90 secondes après publication)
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
    size: int = NUM_CLUSTER_B,
) -> List[str]:
    """
    Génère le Cluster B (28 comptes, discret) : coordonné mais sous le seuil
    d'alerte (score_attendu = 2/5, seuil d'alerte = 3).
    Seuls 2 signaux sont franchis, et de justesse :
    1. communaute_fermee (~0.83, seuil 0.80) : densité interne 0.55 + 3 follows externes
    2. co_amplification (22 co-sharers/lien, seuil 3) : 23 partageurs sur 28 par post
    Les 3 autres restent propres :
    - rafale_creation : créations étalées 24 nov. - 5 déc. (max ~4/24h, seuil 10)
    - appareil_partage : 14 appareils, 2 comptes par appareil (seuil 3)
    - synchronisation : partages étalés de 20 min à 4 h, pas de vague serrée
    Question de calibration du 10 déc. (avec mamann) : B est à 2/5, sous l'alerte
    de 3. Faut-il abaisser l'alerte à 2 (B détecté, leurres à 1 épargnés) ou
    garder 3 et accepter de rater B ? Les leurres sont calibrés à 1/5 chacun
    pour que ce choix se tranche sur des chiffres, pas à l'intuition.
    """
    creation_start = datetime(2026, 11, 24, 0, 0, 0)
    creation_end = datetime(2026, 12, 5, 23, 59, 59)

    shared_devices = [corpus.new_device_id() for _ in range(14)]
    prefixes = ["signal_faible", "bruit_blanc", "onde_douce", "murmure_net"]

    cluster_ids: List[str] = []
    for i in range(size):
        created_at = random_dt(rng, creation_start, creation_end)
        handle = f"@{prefixes[i % len(prefixes)]}_{i + 1:02d}"
        acc_id = corpus.add_account(
            handle=handle,
            created_at=created_at,
            label="coordonne",
            cluster="B",
            score_attendu=2,
        )
        cluster_ids.append(acc_id)
        corpus.assign_device(acc_id, shared_devices[i % len(shared_devices)])

    # Communauté presque fermée : densité interne 0.55 + 3 follows externes
    for src in cluster_ids:
        for dst in cluster_ids:
            if src != dst and rng.random() < 0.55:
                corpus.add_follow(src, dst)
        for ext in rng.sample(organic_ids, 3):
            corpus.add_follow(src, ext)

    # 10 posts de campagne discrets (6-8 déc.), 2 liens cibles, hashtags propres
    b_hashtags = ["dossiervert", "enquetelocale"]
    b_links = [
        "https://regard-citoyen.example.org/note-analyse-01",
        "https://regard-citoyen.example.org/note-analyse-02",
    ]
    b_texts = [
        "Une analyse posée sur un dossier local qui mérite qu'on s'y attarde.",
        "Quelques éléments de contexte avant de se faire une opinion.",
        "On a creusé ce sujet, les sources sont citées dans l'article.",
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
        post_id = corpus.add_post(
            author_id, post_ts, text,
            hashtags=rng.sample(b_hashtags, 2), links=[b_links[k % len(b_links)]],
        )
        campaign_posts.append(post_id)

    # Co-amplification juste au-dessus du seuil + délais étalés (20 min à 4 h).
    # Les partageurs sont tirés dans un vivier fixe de 23 comptes : l'union par
    # lien (ce que mesure le validateur) reste à 22 co-sharers, juste au-dessus
    # du seuil de 20, au lieu de saturer à 27 si on tirait dans tout le cluster.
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
    Génère les 3 leurres (label 'leurre', cluster None, score_attendu = 1) :
    chacun ne déclenche qu'UN seul signal, pour piéger la détection naïve
    à un signal sans jamais atteindre l'alerte multi-signaux (3).
    - fans : 25 comptes qui partagent massivement 1 post organique viral
      -> co_amplification seule (24 co-sharers, seuil 3). Le reste est propre :
      créations étalées, 1 appareil chacun, follows vers des influenceurs.
    - événement : 20 comptes qui partagent 3 posts d'un même événement en
      2-6 minutes -> synchronisation seule (3 vagues/24h, seuil 3).
      Sans lien partagé : 0 co-sharer sur lien (strictement sous le seuil 3).
    - vague : 15 comptes créés le même jour (7 déc., 15 en 24h, seuil 10)
      -> rafale_creation seule. Comportement par ailleurs organique.
    """
    decoys: Dict[str, List[str]] = {"fans": [], "evenement": [], "vague": []}

    # --- Leurres fans : co-amplification seule ---
    # Post viral dédié publié par un compte organique (non partagé par d'autres organiques)
    viral_author = rng.choice(organic_ids)
    viral_ts = datetime(2026, 12, 4, 15, 0, 0)
    viral_post = corpus.add_post(
        viral_author,
        viral_ts,
        "Interview très attendue ce soir, le lien de l'article complet !",
        hashtags=["culture", "actu"],
        links=["https://ecran-culture.example.org/interview-virale-exclusif"],
    )
    for i in range(NUM_DECOY_FANS):
        acc_id = corpus.add_account(
            handle=f"@fan_actu_{i + 1:02d}",
            created_at=random_dt(rng, ORG_CREATION_START, ORG_CREATION_END),
            label="leurre",
            cluster=None,
            score_attendu=1,
        )
        decoys["fans"].append(acc_id)
        corpus.assign_device(acc_id, corpus.new_device_id())
        for dst in rng.sample(organic_ids, rng.randint(4, 8)):
            corpus.add_follow(acc_id, dst)
        delay_s = rng.randint(10 * 60, 3 * 3600)
        share_ts = viral_ts + timedelta(seconds=delay_s)
        if share_ts <= ACTIVITY_END:
            corpus.add_share(acc_id, viral_post, share_ts)

    # --- Leurres événement : synchronisation seule (sans lien pour éviter co_amplification >= 3) ---
    event_ids: List[str] = []
    for i in range(NUM_DECOY_EVENT):
        acc_id = corpus.add_account(
            handle=f"@supporter_finale_{i + 1:02d}",
            created_at=random_dt(rng, ORG_CREATION_START, ORG_CREATION_END),
            label="leurre",
            cluster=None,
            score_attendu=1,
        )
        event_ids.append(acc_id)
        decoys["evenement"].append(acc_id)
        corpus.assign_device(acc_id, corpus.new_device_id())
        for dst in rng.sample(organic_ids, rng.randint(6, 10)):
            corpus.add_follow(acc_id, dst)
    event_start = datetime(2026, 12, 7, 18, 0, 0)
    for k in range(3):
        author_id = event_ids[k]
        post_ts = event_start + timedelta(hours=k * 2)
        post_id = corpus.add_post(
            author_id, post_ts,
            "La finale ce soir, tout le monde devant le match !",
            hashtags=["finale", "sport"], links=[],
        )
        for sharer in event_ids:
            if sharer == author_id:
                continue
            delay_s = rng.randint(120, 360)
            corpus.add_share(sharer, post_id, post_ts + timedelta(seconds=delay_s))

    # --- Leurres vague de création : rafale seule ---
    wave_start = datetime(2026, 12, 7, 9, 0, 0)
    wave_end = wave_start + timedelta(hours=6)
    for i in range(NUM_DECOY_WAVE):
        acc_id = corpus.add_account(
            handle=f"@nouveau_dec_{i + 1:02d}",
            created_at=random_dt(rng, wave_start, wave_end),
            label="leurre",
            cluster=None,
            score_attendu=1,
        )
        decoys["vague"].append(acc_id)
        corpus.assign_device(acc_id, corpus.new_device_id())
        for dst in rng.sample(organic_ids, rng.randint(8, 15)):
            corpus.add_follow(acc_id, dst)
        # 1-3 posts organiques + partages étalés, comme un compte normal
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
            "score_attendu": score,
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
    parser = argparse.ArgumentParser(description="Générateur de corpus synthétique I2 (Relate)")
    parser.add_argument("--stage", choices=["v1", "full"], default="v1", help="Jalon : v1 (8 déc.) ou full (9 déc.)")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help=f"Graine fixe (défaut: {DEFAULT_SEED})")
    parser.add_argument("--out", type=Path, default=Path("data/corpus"), help="Dossier de sortie JSON")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    corpus = Corpus()

    by_topic = generate_organic_population(corpus, rng, count=NUM_ORGANIC)
    organic_ids = [aid for members in by_topic.values() for aid in members]
    generate_cluster_a(corpus, rng, organic_ids=organic_ids, size=NUM_CLUSTER_A)

    if args.stage == "full":
        generate_cluster_b(corpus, rng, organic_ids=organic_ids, size=NUM_CLUSTER_B)
        generate_decoys(corpus, rng, organic_ids=organic_ids)

    counts = export_corpus(corpus, args.out)
    print(f"Corpus '{args.stage}' généré dans {args.out.resolve()} (seed={args.seed})")
    print(json.dumps(counts, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
