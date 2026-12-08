"""Four bounded, parameterized Cypher investigation tools for Relate 1.4.0.

All Cypher queries strictly target the frozen graph schema and never touch
ground_truth.json. Each tool returns structured facts plus 3-part ProofItem
objects (graph path + quantified facts + normative threshold justification),
with a clean fallback to signaux.jsonl when Relate is unavailable.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from statistics import median
from typing import Any, Callable

from agent.graph_client import RelateGraphClient
from agent.models import ProofItem, SignalRecord, Thresholds

_QUERY_PROPAGATION = """
MATCH (a:Account)-[s:SHARED]->(p:Post)
WHERE a.id IN $ids
OPTIONAL MATCH (author:Account)-[:POSTED]->(p)
OPTIONAL MATCH (p)-[:CONTAINS]->(l:Link)
OPTIONAL MATCH (p)-[:USES]->(h:Hashtag)
RETURN a.id AS account_id, a.handle AS handle, s.ts AS share_ts,
       p.id AS post_id, p.ts AS post_ts,
       author.id AS author_id, author.handle AS author_handle,
       l.url AS link_url, h.name AS hashtag
ORDER BY p.id, s.ts
"""

_QUERY_FOLLOWS = """
MATCH (a:Account)-[:FOLLOWS]->(b:Account)
WHERE a.id IN $ids
RETURN a.id AS source_id, a.handle AS source_handle,
       b.id AS target_id, b.handle AS target_handle,
       b.id IN $ids AS is_internal
ORDER BY a.id, b.id
"""

_QUERY_DEVICES = """
MATCH (a:Account)-[:USES_DEVICE]->(d:Device)
WHERE a.id IN $ids
WITH d, collect(DISTINCT a.id) AS cluster_users
MATCH (all_acc:Account)-[:USES_DEVICE]->(d)
RETURN d.id AS device_id,
       all_acc.id AS account_id,
       all_acc.handle AS handle,
       all_acc.id IN $ids AS in_cluster
ORDER BY d.id, all_acc.id
"""

_QUERY_CREATION = """
MATCH (a:Account)
WHERE a.id IN $ids
RETURN a.id AS account_id, a.handle AS handle, a.created_at AS created_at
ORDER BY a.created_at
"""


def _iso(dt: Any) -> str:
    if isinstance(dt, datetime):
        return dt.replace(tzinfo=None).isoformat(timespec="seconds")
    return str(dt) if dt is not None else "unknown"


def _convergence_note(
    current_signal: str,
    triggered_signals: tuple[str, ...],
    thresholds: Thresholds,
) -> str:
    others = [s for s in triggered_signals if s != current_signal]
    if others:
        return (
            f"converges with {', '.join(others)} "
            f"(score >= score_alerte={thresholds.score_alerte})"
        )
    return f"global alert threshold score_alerte={thresholds.score_alerte} (config/seuils.json)"


def _filter_signals(
    fallback_signals: list[SignalRecord] | None,
    account_ids: list[str],
    signal_names: tuple[str, ...],
) -> list[SignalRecord]:
    if not fallback_signals:
        return []
    id_set = set(account_ids)
    return [
        s
        for s in fallback_signals
        if s.account_id in id_set and s.signal in signal_names and s.triggered
    ]


def inspect_cluster_propagation(
    client: RelateGraphClient,
    account_ids: list[str],
    thresholds: Thresholds,
    fallback_signals: list[SignalRecord] | None = None,
    triggered_signals: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Trace POSTED sources vs SHARED amplifiers, timing deltas, Links, and Hashtags."""
    if not account_ids:
        return {"tool": "inspect_cluster_propagation", "source": "empty", "posts": [], "proofs": []}

    if not client.available:
        sigs = _filter_signals(
            fallback_signals,
            account_ids,
            ("co_amplification", "synchronisation_fenetres_24h"),
        )
        urls = sorted(
            {str(s.evidence["url"]) for s in sigs if isinstance(s.evidence, dict) and "url" in s.evidence}
        )
        values = [s.value for s in sigs if s.value is not None]
        proofs: list[ProofItem] = []
        if sigs:
            sample_acc = sigs[0].account_id
            sample_url = urls[0] if urls else "N/A"
            proofs.append(
                ProofItem(
                    signal="co_amplification",
                    graph_path=(
                        f'(:Account {{id: "{sample_acc}"}})-[:SHARED]->(:Post)-[:CONTAINS]->'
                        f'(:Link {{url: "{sample_url}"}})'
                    ),
                    metrics_and_facts=(
                        f"{len({s.account_id for s in sigs})} cluster accounts trigger this signal "
                        f"(max observed value: {max(values) if values else 'N/A'}, "
                        f"links: {', '.join(urls[:2]) if urls else 'N/A'})."
                    ),
                    justification=(
                        f"Reference threshold co_amplification={thresholds.co_amplification} "
                        f"(config/seuils.json, signaux.jsonl fallback mode); "
                        f"{_convergence_note('co_amplification', triggered_signals, thresholds)}."
                    ),
                    source="signals_fallback",
                    raw_facts={"urls": urls, "values": values},
                )
            )
        return {
            "tool": "inspect_cluster_propagation",
            "source": "signals_fallback",
            "unavailable_reason": client.unavailable_reason,
            "posts": [],
            "urls": urls,
            "proofs": proofs,
        }

    rows = client.query(_QUERY_PROPAGATION, {"ids": account_ids})
    posts_map: dict[str, dict[str, Any]] = {}
    for r in rows:
        pid = r["post_id"]
        entry = posts_map.setdefault(
            pid,
            {
                "post_id": pid,
                "post_ts": r["post_ts"],
                "author_id": r["author_id"],
                "author_handle": r["author_handle"],
                "links": set(),
                "hashtags": set(),
                "shares_by_key": {},
            },
        )
        if r["link_url"]:
            entry["links"].add(r["link_url"])
        if r["hashtag"]:
            entry["hashtags"].add(r["hashtag"])
        share_key = (r["account_id"], _iso(r["share_ts"]))
        entry["shares_by_key"][share_key] = {
            "account_id": r["account_id"],
            "handle": r["handle"],
            "share_ts": r["share_ts"],
        }

    post_summaries: list[dict[str, Any]] = []
    roles: dict[str, str] = {}
    for pid, pdata in sorted(posts_map.items()):
        shares = sorted(pdata["shares_by_key"].values(), key=lambda x: x["share_ts"])
        post_ts = pdata["post_ts"]
        if pdata["author_id"] in account_ids:
            roles[pdata["author_id"]] = "source"
        for sh in shares:
            roles.setdefault(sh["account_id"], "amplifier")

        inter_deltas = [
            int((shares[i]["share_ts"] - shares[i - 1]["share_ts"]).total_seconds())
            for i in range(1, len(shares))
        ]
        post_deltas = [
            int((sh["share_ts"] - post_ts).total_seconds())
            for sh in shares
            if isinstance(sh["share_ts"], datetime) and isinstance(post_ts, datetime)
        ]
        span_seconds = (
            int((shares[-1]["share_ts"] - shares[0]["share_ts"]).total_seconds())
            if len(shares) >= 2
            else 0
        )
        post_summaries.append(
            {
                "post_id": pid,
                "post_ts": _iso(post_ts),
                "author_id": pdata["author_id"],
                "author_handle": pdata["author_handle"],
                "links": sorted(pdata["links"]),
                "hashtags": sorted(pdata["hashtags"]),
                "sharer_count": len(shares),
                "span_seconds": span_seconds,
                "inter_share_deltas_seconds": inter_deltas,
                "median_inter_delta_seconds": float(median(inter_deltas)) if inter_deltas else None,
                "min_delay_from_post_seconds": min(post_deltas) if post_deltas else None,
                "shares": [
                    {
                        "account_id": sh["account_id"],
                        "handle": sh["handle"],
                        "share_ts": _iso(sh["share_ts"]),
                    }
                    for sh in shares
                ],
            }
        )

    proofs: list[ProofItem] = []
    if post_summaries:
        primary = max(post_summaries, key=lambda p: p["sharer_count"])
        link_str = primary["links"][0] if primary["links"] else "N/A"
        tag_str = f"#{primary['hashtags'][0]}" if primary["hashtags"] else "none"
        first_share = primary["shares"][0]
        last_share = primary["shares"][-1]
        sample_sharer = next(
            (s for s in primary["shares"] if s["account_id"] != primary["author_id"]),
            first_share,
        )
        author_part = (
            f'(:Account {{id: "{primary["author_id"]}"}})-[:POSTED]->'
            if primary["author_id"]
            else ""
        )
        graph_path = (
            f'{author_part}(:Post {{id: "{primary["post_id"]}"}})'
            f'<-[:SHARED {{ts: "{sample_sharer["share_ts"]}"}}]-'
            f'(:Account {{id: "{sample_sharer["account_id"]}"}}) ; '
            f'(:Post {{id: "{primary["post_id"]}"}})-[:CONTAINS]->'
            f'(:Link {{url: "{link_str}"}})'
        )
        median_str = (
            f"{primary['median_inter_delta_seconds']:.1f} s"
            if primary["median_inter_delta_seconds"] is not None
            else "N/A"
        )
        proofs.append(
            ProofItem(
                signal="co_amplification",
                graph_path=graph_path,
                metrics_and_facts=(
                    f"{len(post_summaries)} post(s) amplified by the cluster; on `{primary['post_id']}` "
                    f"(link `{link_str}`, hashtag `{tag_str}`), {primary['sharer_count']} cluster accounts "
                    f"shared within {primary['span_seconds']} s (median inter-share delta: {median_str}). "
                    f"Examples: `{first_share['account_id']}` ({first_share['share_ts']}), "
                    f"`{last_share['account_id']}` ({last_share['share_ts']})."
                ),
                justification=(
                    f"Relate measurement compared against `co_amplification`={thresholds.co_amplification} "
                    f"and `synchronisation_fenetres_24h`={thresholds.synchronisation_fenetres_24h} "
                    f"(config/seuils.json); "
                    f"{_convergence_note('co_amplification', triggered_signals, thresholds)}."
                ),
                source="relate",
                raw_facts={
                    "post_id": primary["post_id"],
                    "link": link_str,
                    "sharer_count": primary["sharer_count"],
                    "span_seconds": primary["span_seconds"],
                },
            )
        )

    return {
        "tool": "inspect_cluster_propagation",
        "source": "relate",
        "posts": post_summaries,
        "posts_authored": [
            {
                "post_id": p["post_id"],
                "author_id": p["author_id"],
                "shared_by_count": p["sharer_count"],
            }
            for p in post_summaries
        ],
        "exceeds_global_threshold": any(
            (p["sharer_count"] - 1) >= thresholds.co_amplification for p in post_summaries
        ),
        "roles": roles,
        "proofs": proofs,
    }


def inspect_follow_structure(
    client: RelateGraphClient,
    account_ids: list[str],
    thresholds: Thresholds,
    fallback_signals: list[SignalRecord] | None = None,
    triggered_signals: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Measure internal vs external FOLLOWS density to reveal closed cliques or hidden coordination."""
    n = len(account_ids)
    if not account_ids:
        return {"tool": "inspect_follow_structure", "source": "empty", "proofs": []}

    if not client.available:
        sigs = _filter_signals(fallback_signals, account_ids, ("communaute_fermee",))
        ratios = [float(s.value) for s in sigs if s.value is not None]
        avg_ratio = round(sum(ratios) / len(ratios), 4) if ratios else None
        proofs: list[ProofItem] = []
        if sigs:
            sample = sigs[0]
            proofs.append(
                ProofItem(
                    signal="communaute_fermee",
                    graph_path=f'(:Account {{id: "{sample.account_id}"}})-[:FOLLOWS]->(:Account)',
                    metrics_and_facts=(
                        f"{len(sigs)} accounts trigger `communaute_fermee` "
                        f"(mean internal ratio: {avg_ratio if avg_ratio is not None else 'N/A'})."
                    ),
                    justification=(
                        f"Threshold `communaute_fermee`={thresholds.communaute_fermee} (config/seuils.json, "
                        f"signaux.jsonl fallback mode); "
                        f"{_convergence_note('communaute_fermee', triggered_signals, thresholds)}."
                    ),
                    source="signals_fallback",
                    raw_facts={"avg_ratio": avg_ratio},
                )
            )
        return {
            "tool": "inspect_follow_structure",
            "source": "signals_fallback",
            "unavailable_reason": client.unavailable_reason,
            "internal_ratio": avg_ratio,
            "proofs": proofs,
        }

    rows = client.query(_QUERY_FOLLOWS, {"ids": account_ids})
    internal_edges = [r for r in rows if r["is_internal"]]
    external_edges = [r for r in rows if not r["is_internal"]]
    total_outgoing = len(rows)
    internal_ratio = round(len(internal_edges) / total_outgoing, 4) if total_outgoing > 0 else 0.0
    max_possible = n * (n - 1) if n > 1 else 0
    internal_density = round(len(internal_edges) / max_possible, 4) if max_possible > 0 else 0.0

    if total_outgoing == 0:
        topology = "hidden_no_follow"
    elif internal_ratio >= thresholds.communaute_fermee:
        topology = "closed_clique"
    else:
        topology = "mixed"

    proofs: list[ProofItem] = []
    if internal_edges:
        ex1 = internal_edges[0]
        graph_path = (
            f'(:Account {{id: "{ex1["source_id"]}"}})-[:FOLLOWS]->'
            f'(:Account {{id: "{ex1["target_id"]}"}})'
        )
        examples = ", ".join(
            f"`{e['source_id']}` -> `{e['target_id']}`" for e in internal_edges[:2]
        )
    else:
        graph_path = f'(:Account {{id: "{account_ids[0]}"}})-[:FOLLOWS]->(:Account) [0 internal edges]'
        examples = "no internal edges"

    exceeds = internal_ratio >= thresholds.communaute_fermee
    status_phrase = (
        f"Exceeds threshold `communaute_fermee`={thresholds.communaute_fermee}"
        if exceeds
        else f"Below threshold `communaute_fermee`={thresholds.communaute_fermee} (topology `{topology}`)"
    )
    proofs.append(
        ProofItem(
            signal="communaute_fermee",
            graph_path=graph_path,
            metrics_and_facts=(
                f"{len(internal_edges)} internal `FOLLOWS` edges / {total_outgoing} outgoing "
                f"(internal ratio: {internal_ratio:.2%}, internal density: {internal_density:.2%}, "
                f"external edges: {len(external_edges)}). Examples: {examples}."
            ),
            justification=(
                f"{status_phrase} read from config/seuils.json; "
                f"{_convergence_note('communaute_fermee', triggered_signals, thresholds)}."
            ),
            source="relate",
            raw_facts={
                "internal_edges": len(internal_edges),
                "external_edges": len(external_edges),
                "total_outgoing": total_outgoing,
                "internal_ratio": internal_ratio,
                "internal_density": internal_density,
                "topology": topology,
            },
        )
    )

    return {
        "tool": "inspect_follow_structure",
        "source": "relate",
        "internal_edges": len(internal_edges),
        "external_edges": len(external_edges),
        "total_outgoing": total_outgoing,
        "internal_ratio": internal_ratio,
        "internal_density": internal_density,
        "topology": topology,
        "exceeds_global_threshold": exceeds,
        "proofs": proofs,
    }


def inspect_shared_devices(
    client: RelateGraphClient,
    account_ids: list[str],
    thresholds: Thresholds,
    fallback_signals: list[SignalRecord] | None = None,
    triggered_signals: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Pivot on USES_DEVICE to list shared devices and any external co-users outside the cluster."""
    if not account_ids:
        return {"tool": "inspect_shared_devices", "source": "empty", "devices": [], "proofs": []}

    if not client.available:
        sigs = _filter_signals(fallback_signals, account_ids, ("appareil_partage",))
        devices_seen = sorted(
            {
                str(s.evidence["device_id"])
                for s in sigs
                if isinstance(s.evidence, dict) and "device_id" in s.evidence
            }
        )
        proofs: list[ProofItem] = []
        if sigs:
            dev_id = devices_seen[0] if devices_seen else "N/A"
            proofs.append(
                ProofItem(
                    signal="appareil_partage",
                    graph_path=(
                        f'(:Account {{id: "{sigs[0].account_id}"}})-[:USES_DEVICE]->'
                        f'(:Device {{id: "{dev_id}"}})'
                    ),
                    metrics_and_facts=(
                        f"{len({s.account_id for s in sigs})} cluster accounts flagged on "
                        f"shared device(s) ({', '.join(devices_seen[:2]) if devices_seen else 'N/A'})."
                    ),
                    justification=(
                        f"Threshold `appareil_partage`={thresholds.appareil_partage} (config/seuils.json, "
                        f"signaux.jsonl fallback mode); "
                        f"{_convergence_note('appareil_partage', triggered_signals, thresholds)}."
                    ),
                    source="signals_fallback",
                    raw_facts={"devices": devices_seen},
                )
            )
        return {
            "tool": "inspect_shared_devices",
            "source": "signals_fallback",
            "unavailable_reason": client.unavailable_reason,
            "devices": devices_seen,
            "proofs": proofs,
        }

    rows = client.query(_QUERY_DEVICES, {"ids": account_ids})
    by_device: dict[str, dict[str, dict[str, str]]] = defaultdict(
        lambda: {"cluster": {}, "external": {}}
    )
    for r in rows:
        bucket = "cluster" if r["in_cluster"] else "external"
        by_device[r["device_id"]][bucket][r["account_id"]] = r["handle"] or ""

    device_summaries: list[dict[str, Any]] = []
    proofs: list[ProofItem] = []
    for dev_id, buckets in sorted(by_device.items()):
        cluster_accs = sorted(buckets["cluster"].items())
        external_accs = sorted(buckets["external"].items())
        summary = {
            "device_id": dev_id,
            "cluster_count": len(cluster_accs),
            "external_count": len(external_accs),
            "cluster_accounts": [{"account_id": aid, "handle": h} for aid, h in cluster_accs],
            "external_accounts": [{"account_id": aid, "handle": h} for aid, h in external_accs],
        }
        device_summaries.append(summary)

        if len(cluster_accs) >= 2:
            a1, h1 = cluster_accs[0]
            a2, h2 = cluster_accs[1]
            graph_path = (
                f'(:Account {{id: "{a1}"}})-[:USES_DEVICE]->(:Device {{id: "{dev_id}"}})'
                f'<-[:USES_DEVICE]-(:Account {{id: "{a2}"}})'
            )
            total_users = len(cluster_accs) + len(external_accs)
            exceeds = total_users >= thresholds.appareil_partage
            status_phrase = (
                f"Exceeds threshold `appareil_partage`={thresholds.appareil_partage}"
                if exceeds
                else f"Below threshold `appareil_partage`={thresholds.appareil_partage}"
            )
            proofs.append(
                ProofItem(
                    signal="appareil_partage",
                    graph_path=graph_path,
                    metrics_and_facts=(
                        f"{len(cluster_accs)} cluster accounts share `{dev_id}` "
                        f"(external co-users outside cluster: {len(external_accs)}). "
                        f"Examples: `{a1}` ({h1}), `{a2}` ({h2})."
                    ),
                    justification=(
                        f"{status_phrase} read from config/seuils.json; "
                        f"{_convergence_note('appareil_partage', triggered_signals, thresholds)}."
                    ),
                    source="relate",
                    raw_facts=summary,
                )
            )

    return {
        "tool": "inspect_shared_devices",
        "source": "relate",
        "devices": device_summaries,
        "exceeds_global_threshold": any(
            (d["cluster_count"] + d["external_count"]) >= thresholds.appareil_partage
            for d in device_summaries
        ),
        "proofs": proofs,
    }


def inspect_creation_timeline(
    client: RelateGraphClient,
    account_ids: list[str],
    thresholds: Thresholds,
    fallback_signals: list[SignalRecord] | None = None,
    triggered_signals: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Analyze Account.created_at timestamps and compute the tightest 24h creation burst."""
    if not account_ids:
        return {"tool": "inspect_creation_timeline", "source": "empty", "accounts": [], "proofs": []}

    if not client.available:
        sigs = _filter_signals(fallback_signals, account_ids, ("rafale_creation",))
        proofs: list[ProofItem] = []
        if sigs:
            ev = sigs[0].evidence if isinstance(sigs[0].evidence, dict) else {}
            proofs.append(
                ProofItem(
                    signal="rafale_creation",
                    graph_path=(
                        f'(:Account {{id: "{sigs[0].account_id}", '
                        f'created_at: "{ev.get("created_at", "N/A")}"}})'
                    ),
                    metrics_and_facts=(
                        f"{len(sigs)} cluster accounts trigger `rafale_creation` "
                        f"(window: {ev.get('window_start', 'N/A')} -> {ev.get('window_end', 'N/A')})."
                    ),
                    justification=(
                        f"Threshold `rafale_creation`={thresholds.rafale_creation} (config/seuils.json, "
                        f"signaux.jsonl fallback mode); "
                        f"{_convergence_note('rafale_creation', triggered_signals, thresholds)}."
                    ),
                    source="signals_fallback",
                    raw_facts=ev,
                )
            )
        return {
            "tool": "inspect_creation_timeline",
            "source": "signals_fallback",
            "unavailable_reason": client.unavailable_reason,
            "accounts": [],
            "proofs": proofs,
        }

    rows = client.query(_QUERY_CREATION, {"ids": account_ids})
    dated = [r for r in rows if isinstance(r.get("created_at"), datetime)]
    dated.sort(key=lambda r: r["created_at"])

    if not dated:
        return {
            "tool": "inspect_creation_timeline",
            "source": "relate",
            "accounts": [],
            "proofs": [],
        }

    earliest = dated[0]
    latest = dated[-1]
    total_span_seconds = int((latest["created_at"] - earliest["created_at"]).total_seconds())

    # Sliding 24-hour window for peak creation burst inside the cluster.
    best_burst_count = 0
    best_window_start = earliest["created_at"]
    best_window_end = earliest["created_at"]
    right = 0
    for left in range(len(dated)):
        limit = dated[left]["created_at"] + timedelta(hours=24)
        while right < len(dated) and dated[right]["created_at"] <= limit:
            right += 1
        count = right - left
        if count > best_burst_count:
            best_burst_count = count
            best_window_start = dated[left]["created_at"]
            best_window_end = dated[right - 1]["created_at"]

    exceeds = best_burst_count >= thresholds.rafale_creation
    status_phrase = (
        f"Exceeds threshold `rafale_creation`={thresholds.rafale_creation}"
        if exceeds
        else f"Below threshold `rafale_creation`={thresholds.rafale_creation} (observed peak: {best_burst_count} creations within 24h)"
    )
    proof = ProofItem(
        signal="rafale_creation",
        graph_path=(
            f'(:Account {{id: "{earliest["account_id"]}", created_at: "{_iso(earliest["created_at"])}"}}) '
            f'.. (:Account {{id: "{latest["account_id"]}", created_at: "{_iso(latest["created_at"])}"}})'
        ),
        metrics_and_facts=(
            f"{best_burst_count}/{len(dated)} cluster accounts created within a 24h window "
            f"(total span: {total_span_seconds} s / {total_span_seconds / 60:.1f} min, "
            f"from {_iso(best_window_start)} to {_iso(best_window_end)}). "
            f"Examples: `{earliest['account_id']}` ({earliest['handle']}), "
            f"`{latest['account_id']}` ({latest['handle']})."
        ),
        justification=(
            f"{status_phrase} read from config/seuils.json; "
            f"{_convergence_note('rafale_creation', triggered_signals, thresholds)}."
        ),
        source="relate",
        raw_facts={
            "earliest": _iso(earliest["created_at"]),
            "latest": _iso(latest["created_at"]),
            "total_span_seconds": total_span_seconds,
            "max_burst_24h": best_burst_count,
        },
    )

    return {
        "tool": "inspect_creation_timeline",
        "source": "relate",
        "earliest": _iso(earliest["created_at"]),
        "latest": _iso(latest["created_at"]),
        "total_span_seconds": total_span_seconds,
        "max_burst_24h": best_burst_count,
        "exceeds_global_threshold": exceeds,
        "accounts": [
            {
                "account_id": r["account_id"],
                "handle": r["handle"],
                "created_at": _iso(r["created_at"]),
            }
            for r in dated
        ],
        "proofs": [proof],
    }


TOOL_REGISTRY: dict[str, dict[str, Any]] = {
    "inspect_cluster_propagation": {
        "fn": inspect_cluster_propagation,
        "description": (
            "Query Relate to trace POSTED sources vs SHARED amplifiers, exact share "
            "timestamps/deltas in seconds, and targeted Links and Hashtags."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of Account.id values belonging to the cluster.",
                }
            },
            "required": ["account_ids"],
        },
    },
    "inspect_follow_structure": {
        "fn": inspect_follow_structure,
        "description": (
            "Query Relate to measure internal vs external FOLLOWS edges and density "
            "within a cluster (closed clique vs hidden coordination)."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of Account.id values belonging to the cluster.",
                }
            },
            "required": ["account_ids"],
        },
    },
    "inspect_shared_devices": {
        "fn": inspect_shared_devices,
        "description": (
            "Query Relate on USES_DEVICE to identify devices shared by cluster accounts "
            "and detect any co-users outside the cluster."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of Account.id values belonging to the cluster.",
                }
            },
            "required": ["account_ids"],
        },
    },
    "inspect_creation_timeline": {
        "fn": inspect_creation_timeline,
        "description": (
            "Query Relate for Account.created_at timestamps to measure creation span "
            "and peak 24-hour creation bursts."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of Account.id values belonging to the cluster.",
                }
            },
            "required": ["account_ids"],
        },
    },
}


def run_tool(
    name: str,
    client: RelateGraphClient,
    account_ids: list[str],
    thresholds: Thresholds,
    fallback_signals: list[SignalRecord] | None = None,
    triggered_signals: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Dispatch one bounded tool by name (used by both deterministic and LLM modes)."""
    if name not in TOOL_REGISTRY:
        raise ValueError(f"Unknown tool '{name}'. Allowed: {', '.join(TOOL_REGISTRY)}")
    fn: Callable[..., dict[str, Any]] = TOOL_REGISTRY[name]["fn"]
    return fn(
        client=client,
        account_ids=account_ids,
        thresholds=thresholds,
        fallback_signals=fallback_signals,
        triggered_signals=triggered_signals,
    )
