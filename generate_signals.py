#!/usr/bin/env python3
"""Generate signals.jsonl + verdicts.json from the 5 Cypher queries.

Role 3 (mamann / Oulimata) - I2 "The Fake Spontaneous Movement".
English renaming update - 10 Dec 2026.

Usage (from the repo root, on Windows):
    py -3.13 generate_signals.py

What the script does, in order:
  1. Opens the graph data/fake-movement.rl read-only.
  2. Runs the 5 queries queries/01_...cypher to queries/05_...cypher,
     one by one, and counts how many accounts each one flags.
  3. Also runs the 2 diagnostics (01b common posts, 05b pairs)
     for calibration - they do NOT count in the score.
  4. Writes data/signals.jsonl (one object per account x signal:
     account_id, handle, signal, triggered, value, evidence)
     and data/verdicts.json (one verdict per account:
     account_id, handle, score, signals_triggered, cluster,
     is_coordinated; score = number of triggered signals,
     coordinated when score >= alert_score).
  5. Prints the calibration table to report back.

Rules:
  - Thresholds live in the queries, aligned with
    config/thresholds.json. The script does not reinvent them;
    it only reads alert_score from thresholds.json.
  - Safety dedupe: signals.jsonl holds exactly one object
    per account x signal. If a query ever returns the same
    (account_id, signal) twice, only the row with the
    highest numeric value is kept (list evidence merged),
    and the calibration table counts distinct accounts.
  - The script NEVER reads data/corpus/ground_truth.json:
    the ground truth belongs to Madix and the benchmark.
  - cluster stays null in verdicts.json: Oulimata does not
    know the clusters without the ground truth and must not
    guess them. The agent (role 4) works from the scores.
"""

import datetime
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUERIES_DIR = ROOT / "queries"
DATA_DIR = ROOT / "data"
THRESHOLDS_PATH = ROOT / "config" / "thresholds.json"
DB_PATH = DATA_DIR / "fake-movement.rl"

SIGNAL_FILES = [
    "01_co_amplification.cypher",
    "02_sync_windows_24h.cypher",
    "03_creation_burst.cypher",
    "04_shared_device.cypher",
    "05_closed_community.cypher",
]
DIAGNOSTIC_FILES = [
    "01b_co_amplification_posts.cypher",
    "05b_closed_community_pairs.cypher",
]
CANONICAL_ORDER = [
    "co_amplification",
    "sync_windows_24h",
    "shared_device",
    "creation_burst",
    "closed_community",
]


def clean_query(text):
    """Strip // comments and keep the query up to the first ; ."""
    lines = [line for line in text.splitlines()
             if not line.strip().startswith("//")]
    query = "\n".join(lines)
    pos = query.find(";")
    return query[: pos + 1] if pos != -1 else query


def jsonable(value):
    """Make a Relate value writable as JSON."""
    if isinstance(value, (datetime.datetime, datetime.date)):
        return value.isoformat()
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: jsonable(item) for key, item in value.items()}
    if hasattr(value, "isoformat"):  # Duration or other temporal
        return str(value)
    return value


def flatten(items):
    """Flatten a list of lists (e.g. post_ids per partner)."""
    flat = []
    for item in items:
        if isinstance(item, (list, tuple)):
            flat.extend(flatten(item))
        else:
            flat.append(item)
    return list(dict.fromkeys(flat))  # unique, order kept


def numeric_value(entry):
    """Numeric value of a signal row, for dedupe comparison."""
    value = entry.get("value")
    return value if isinstance(value, (int, float)) else float("-inf")


def merge_evidence(kept, extra):
    """Merge extra evidence into kept: union of list values."""
    for key, item in extra.items():
        if key not in kept:
            kept[key] = item
        elif isinstance(kept[key], list) and isinstance(item, list):
            kept[key] = list(dict.fromkeys(kept[key] + item))
    return kept


def main():
    try:
        import relate
    except ImportError:
        print("ERREUR : le module 'relate' est introuvable.")
        print("Lance d'abord : py -3.13 -m pip install -r requirements.txt")
        return 1

    if not DB_PATH.exists():
        print(f"ERREUR : graphe introuvable : {DB_PATH}")
        print("Lance d'abord l'ingestion :")
        print("  py -3.13 ingest.py --corpus data/corpus "
              "--out data/fake-movement.rl --verify")
        return 1

    thresholds = json.loads(THRESHOLDS_PATH.read_text(encoding="utf-8"))
    alert_score = int(thresholds["alert_score"])
    print(f"Seuils lus dans config/thresholds.json : {thresholds}")
    print(f"Graphe : {DB_PATH}")

    db = relate.connect(str(DB_PATH), read_only=True)
    cur = db.cursor()

    cur.execute("MATCH (a:Account) RETURN a.id AS account_id, "
                "a.handle AS handle ORDER BY a.id")
    accounts = {row["account_id"]: row.get("handle")
                for row in cur.fetchall()}
    print(f"Comptes dans le graphe : {len(accounts)}")

    best = {}  # (account_id, signal) -> kept row of signals.jsonl
    duplicates_removed = 0

    for filename in SIGNAL_FILES:
        path = QUERIES_DIR / filename
        if not path.exists():
            print(f"ERREUR : requete manquante : {path}")
            return 1
        cur.execute(clean_query(path.read_text(encoding="utf-8")))
        rows = cur.fetchall()
        for row in rows:
            signal = row["signal"]
            if signal not in CANONICAL_ORDER:
                print(f"ATTENTION : nom de signal non canonique "
                      f"'{signal}' dans {filename} - ligne ignoree.")
                continue
            account = row["account_id"]
            value = jsonable(row.get("value"))
            evidence = {}
            for key, item in row.items():
                if key in ("account_id", "handle", "signal", "value"):
                    continue
                if key in ("post_ids", "co_sharer_ids",
                           "accounts_on_device"):
                    evidence[key] = flatten(jsonable(item))
                else:
                    evidence[key] = jsonable(item)
            entry = {
                "account_id": account,
                "handle": row.get("handle") or accounts.get(account),
                "signal": signal,
                "triggered": True,
                "value": value,
                "evidence": evidence,
            }
            # Safety dedupe: one row per account x signal, keep
            # the highest numeric value, merge list evidence.
            key = (account, signal)
            if key not in best:
                best[key] = entry
            else:
                duplicates_removed += 1
                kept = best[key]
                if numeric_value(entry) > numeric_value(kept):
                    entry["evidence"] = merge_evidence(
                        entry["evidence"], kept["evidence"])
                    best[key] = entry
                else:
                    kept["evidence"] = merge_evidence(
                        kept["evidence"], entry["evidence"])
        print(f"  {filename} : {len(rows)} ligne(s)")

    signals = list(best.values())
    if duplicates_removed:
        print(f"  Doublons compte x signal fusionnes : "
              f"{duplicates_removed} ligne(s) en trop retiree(s)")
    # Calibration counts distinct accounts per signal: after
    # dedupe each entry is a unique account x signal pair.
    per_signal = Counter()
    values = defaultdict(list)
    for entry in signals:
        per_signal[entry["signal"]] += 1
        if isinstance(entry["value"], (int, float)):
            values[entry["signal"]].append(entry["value"])

    # Diagnostics (do not count in the score).
    diagnostics = {}
    for filename in DIAGNOSTIC_FILES:
        path = QUERIES_DIR / filename
        if not path.exists():
            continue
        cur.execute(clean_query(path.read_text(encoding="utf-8")))
        rows = cur.fetchall()
        involved_ids = set()
        for row in rows:
            for key in ("account_id", "partner"):
                if row.get(key):
                    involved_ids.add(row[key])
        diagnostics[filename] = len(involved_ids)
        print(f"  {filename} (diagnostic) : {len(rows)} ligne(s), "
              f"{diagnostics[filename]} compte(s) implique(s)")

    # Verdicts: one per account, score = number of distinct signals.
    triggered = defaultdict(set)
    for entry in signals:
        triggered[entry["account_id"]].add(entry["signal"])
    verdicts = []
    for account in sorted(accounts):
        account_signals = [signal for signal in CANONICAL_ORDER
                           if signal in triggered.get(account, set())]
        score = len(account_signals)
        verdicts.append({
            "account_id": account,
            "handle": accounts.get(account),
            "score": score,
            "signals_triggered": account_signals,
            "cluster": None,
            "is_coordinated": score >= alert_score,
        })

    DATA_DIR.mkdir(exist_ok=True)
    with open(DATA_DIR / "signals.jsonl", "w", encoding="utf-8") as handle:
        for entry in signals:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    with open(DATA_DIR / "verdicts.json", "w", encoding="utf-8") as handle:
        json.dump(verdicts, handle, ensure_ascii=False, indent=2)

    print()
    print("=== Calibration : comptes declenches par signal ===")
    for signal in CANONICAL_ORDER:
        signal_values = values.get(signal, [])
        summary = (f"valeur min {min(signal_values)}, "
                   f"max {max(signal_values)}"
                   if signal_values else "pas de valeur numerique")
        print(f"  {signal} : {per_signal.get(signal, 0)} compte(s) "
              f"- {summary}")
    for filename, count in diagnostics.items():
        print(f"  {filename} (diagnostic) : {count} compte(s)")

    distribution = Counter(verdict["score"] for verdict in verdicts)
    print("=== Repartition des scores ===")
    for score in sorted(distribution):
        print(f"  score {score} : {distribution[score]} compte(s)")
    coordinated = [verdict for verdict in verdicts
                   if verdict["is_coordinated"]]
    print(f"Comptes coordonnes (score >= {alert_score}) : "
          f"{len(coordinated)}")
    for verdict in coordinated:
        print(f"  {verdict['account_id']} ({verdict['handle']}) : "
              f"score {verdict['score']} - "
              f"{', '.join(verdict['signals_triggered'])}")
    print()
    print("Fichiers ecrits : data/signals.jsonl, data/verdicts.json")
    print("Ensuite, avec Bathily : py -3.13 -m agent.benchmark "
          "--verdicts data/verdicts.json --signals data/signals.jsonl "
          "--ground-truth data/corpus/ground_truth.json "
          "--thresholds config/thresholds.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
