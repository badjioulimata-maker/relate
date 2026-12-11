"""Pure-graph sub-cell and cross-cell bridge discovery in Relate (zero ground truth).

When verdicts.json leaves `cluster` as null (real unlabelled detection output),
this module partitions coordinated accounts strictly from Relate graph topology:
  1. Hardware-bound cells: coordinated accounts connected via shared Device nodes
     exceeding `config/thresholds.json["shared_device"]`.
  2. Behavioral / follow cells: remaining coordinated accounts grouped into
     connected components over reciprocal `FOLLOWS` edges.
  3. Cross-cell bridges: exact `FOLLOWS` bridge pairs, shared `Link` URLs, and
     shared `Device` overlap between discovered cells.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from agent.graph_client import RelateGraphClient
from agent.models import AccountVerdict, Thresholds

_QUERY_SHARED_DEVICE_GROUPS = """
MATCH (a:Account)-[:USES_DEVICE]->(d:Device)
WHERE a.id IN $ids
WITH d, collect(DISTINCT a.id) AS accs
WHERE size(accs) >= $threshold
RETURN d.id AS device_id, accs
ORDER BY d.id
"""

_QUERY_MUTUAL_FOLLOWS = """
MATCH (a:Account)-[:FOLLOWS]->(b:Account)-[:FOLLOWS]->(a)
WHERE a.id IN $ids AND b.id IN $ids AND a.id < b.id
RETURN a.id AS a, b.id AS b
ORDER BY a.id, b.id
"""

_QUERY_CROSS_FOLLOWS = """
MATCH (a:Account)-[:FOLLOWS]->(b:Account)
WHERE a.id IN $left_ids AND b.id IN $right_ids
OPTIONAL MATCH (b)-[rev:FOLLOWS]->(a)
RETURN a.id AS left_id, a.handle AS left_handle,
       b.id AS right_id, b.handle AS right_handle,
       rev IS NOT NULL AS is_mutual
ORDER BY a.id, b.id
"""

_QUERY_CROSS_LINKS = """
MATCH (a:Account)-[:SHARED]->(:Post)-[:CONTAINS]->(l:Link)
WHERE a.id IN $left_ids
WITH collect(DISTINCT l.url) AS left_links
MATCH (b:Account)-[:SHARED]->(:Post)-[:CONTAINS]->(l2:Link)
WHERE b.id IN $right_ids AND l2.url IN left_links
RETURN DISTINCT l2.url AS url
ORDER BY url
"""

_QUERY_CROSS_DEVICES = """
MATCH (a:Account)-[:USES_DEVICE]->(d:Device)<-[:USES_DEVICE]-(b:Account)
WHERE a.id IN $left_ids AND b.id IN $right_ids
RETURN DISTINCT d.id AS device_id
ORDER BY device_id
"""


def _connected_components(node_ids: list[str], edges: list[tuple[str, str]]) -> list[list[str]]:
    parent = {n: n for n in node_ids}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for u, v in edges:
        if u in parent and v in parent:
            union(u, v)

    comps: dict[str, list[str]] = defaultdict(list)
    for n in sorted(node_ids):
        comps[find(n)].append(n)
    return sorted(comps.values(), key=lambda m: (-len(m), m[0]))


def discover_graph_clusters(
    client: RelateGraphClient,
    unassigned_members: list[AccountVerdict],
    thresholds: Thresholds,
) -> tuple[dict[str, list[AccountVerdict]], list[dict[str, Any]]]:
    """Partition unlabelled coordinated accounts into Relate cells and find cross-cell bridges."""
    if not unassigned_members:
        return {}, []

    by_id = {m.account_id: m for m in unassigned_members}
    all_ids = sorted(by_id.keys())

    if not client.available or len(all_ids) < 2:
        return {"detected": sorted(unassigned_members, key=lambda m: (-m.score, m.account_id))}, []

    dev_rows = client.query(
        _QUERY_SHARED_DEVICE_GROUPS,
        {"ids": all_ids, "threshold": thresholds.shared_device},
    )
    hw_ids: set[str] = set()
    hw_edges: list[tuple[str, str]] = []
    for row in dev_rows:
        accs = sorted(row.get("accs") or [])
        hw_ids.update(accs)
        for other in accs[1:]:
            hw_edges.append((accs[0], other))

    hw_list = sorted(hw_ids)
    if len(hw_list) >= 2:
        for row in client.query(_QUERY_MUTUAL_FOLLOWS, {"ids": hw_list}):
            hw_edges.append((row["a"], row["b"]))
    hw_comps = _connected_components(hw_list, hw_edges) if hw_list else []

    rem_list = sorted(set(all_ids) - hw_ids)
    rem_edges: list[tuple[str, str]] = []
    if len(rem_list) >= 2:
        for row in client.query(_QUERY_MUTUAL_FOLLOWS, {"ids": rem_list}):
            rem_edges.append((row["a"], row["b"]))
    rem_comps = _connected_components(rem_list, rem_edges) if rem_list else []

    named_cells: dict[str, list[AccountVerdict]] = {}
    if len(hw_comps) == 1 and len(rem_comps) >= 1:
        named_cells["core_cell"] = [by_id[aid] for aid in hw_comps[0]]
        stealth_ids = [aid for comp in rem_comps for aid in comp]
        named_cells["stealth_cell"] = [by_id[aid] for aid in sorted(stealth_ids)]
    else:
        raw_groups = hw_comps + rem_comps
        if len(raw_groups) <= 1:
            named_cells["detected"] = [by_id[aid] for aid in all_ids]
        else:
            for idx, group in enumerate(raw_groups, 1):
                named_cells[f"cell_{idx}"] = [by_id[aid] for aid in group]

    bridges: list[dict[str, Any]] = []
    cell_names = list(named_cells.keys())
    for i in range(len(cell_names)):
        for j in range(i + 1, len(cell_names)):
            c_left = cell_names[i]
            c_right = cell_names[j]
            left_ids = sorted(m.account_id for m in named_cells[c_left])
            right_ids = sorted(m.account_id for m in named_cells[c_right])

            follow_rows = client.query(
                _QUERY_CROSS_FOLLOWS,
                {"left_ids": left_ids, "right_ids": right_ids},
            )
            link_rows = client.query(
                _QUERY_CROSS_LINKS,
                {"left_ids": left_ids, "right_ids": right_ids},
            )
            dev_rows_cross = client.query(
                _QUERY_CROSS_DEVICES,
                {"left_ids": left_ids, "right_ids": right_ids},
            )
            bridges.append(
                {
                    "left_cell": c_left,
                    "right_cell": c_right,
                    "follow_bridges": [
                        {
                            "left_id": r["left_id"],
                            "left_handle": r["left_handle"],
                            "right_id": r["right_id"],
                            "right_handle": r["right_handle"],
                            "is_mutual": bool(r["is_mutual"]),
                        }
                        for r in follow_rows
                    ],
                    "shared_links": [r["url"] for r in link_rows],
                    "shared_devices": [r["device_id"] for r in dev_rows_cross],
                }
            )

    return named_cells, bridges
