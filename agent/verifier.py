"""Deterministic anti-hallucination verifier for LLM investigation narratives.

Extracts every structured entity cited by the LLM (account IDs, handles, device IDs,
post IDs, URLs, hashtags) and checks 100% of them against the verified outputs returned
by the 4 bounded Relate Cypher tools — never against ground_truth.json.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from agent.models import AccountVerdict

_RE_URL = re.compile(r"https?://[^\s,);\"'<>`]+")
_RE_DEVICE = re.compile(r"\bdev[-_][A-Za-z0-9_-]+\b")
_RE_ACCOUNT = re.compile(r"\b(?:c\d{4}|acc[-_]\d+)\b")
_RE_POST = re.compile(r"\bp\d{4,}\b")
_RE_HANDLE = re.compile(r"(?<!\w)@[A-Za-z0-9_]{2,}\b")
_RE_HASHTAG = re.compile(r"(?<!\w)#[A-Za-z0-9_]{2,}\b")


@dataclass(frozen=True)
class GroundingReport:
    """Result of checking every entity cited in an LLM narrative against Relate facts."""

    status: str  # "VERIFIED" | "UNVERIFIED_CLAIMS" | "NO_ENTITIES_CITED"
    verified_entities: tuple[str, ...]
    unverified_entities: tuple[str, ...]

    @property
    def total_cited(self) -> int:
        return len(self.verified_entities) + len(self.unverified_entities)

    @property
    def badge(self) -> str:
        if self.status == "VERIFIED":
            return f"VERIFIED ({len(self.verified_entities)}/{self.total_cited} cited entities grounded in Relate)"
        if self.status == "UNVERIFIED_CLAIMS":
            return (
                f"FLAGGED ({len(self.verified_entities)}/{self.total_cited} grounded; "
                f"unverified: {', '.join(self.unverified_entities)})"
            )
        return "NO_ENTITIES_CITED (narrative contains no explicit IDs/URLs to verify)"


def _collect_allowed_entities(
    members: list[AccountVerdict],
    tool_outputs: dict[str, dict[str, Any]],
) -> set[str]:
    """Build the closed universe of entities returned by Relate tools and cluster verdicts."""
    allowed: set[str] = set()
    for m in members:
        allowed.add(m.account_id)
        if m.handle:
            allowed.add(m.handle)

    prop = tool_outputs.get("inspect_cluster_propagation") or {}
    for post in prop.get("posts") or []:
        if post.get("post_id"):
            allowed.add(str(post["post_id"]))
        if post.get("author_id"):
            allowed.add(str(post["author_id"]))
        if post.get("author_handle"):
            allowed.add(str(post["author_handle"]))
        for u in post.get("links") or []:
            allowed.add(str(u).rstrip("."))
        for h in post.get("hashtags") or []:
            tag = str(h)
            allowed.add(tag if tag.startswith("#") else f"#{tag}")
        for sh in post.get("shares") or []:
            if sh.get("account_id"):
                allowed.add(str(sh["account_id"]))
            if sh.get("handle"):
                allowed.add(str(sh["handle"]))
    for u in prop.get("urls") or []:
        allowed.add(str(u).rstrip("."))

    devs = tool_outputs.get("inspect_shared_devices") or {}
    for dev in devs.get("devices") or []:
        if isinstance(dev, str):
            allowed.add(dev)
        elif isinstance(dev, dict):
            if dev.get("device_id"):
                allowed.add(str(dev["device_id"]))
            for bucket in ("cluster_accounts", "external_accounts"):
                for acc in dev.get(bucket) or []:
                    if acc.get("account_id"):
                        allowed.add(str(acc["account_id"]))
                    if acc.get("handle"):
                        allowed.add(str(acc["handle"]))

    creation = tool_outputs.get("inspect_creation_timeline") or {}
    for acc in creation.get("accounts") or []:
        if acc.get("account_id"):
            allowed.add(str(acc["account_id"]))
        if acc.get("handle"):
            allowed.add(str(acc["handle"]))

    for res in tool_outputs.values():
        for proof in res.get("proofs") or []:
            for text in (proof.graph_path, proof.metrics_and_facts):
                for pat in (_RE_URL, _RE_DEVICE, _RE_ACCOUNT, _RE_POST, _RE_HANDLE, _RE_HASHTAG):
                    for match in pat.findall(text or ""):
                        allowed.add(match.rstrip("."))

    return allowed


def verify_llm_narrative(
    narrative: str,
    members: list[AccountVerdict],
    tool_outputs: dict[str, dict[str, Any]],
) -> GroundingReport:
    """Verify every ID, handle, device, post, URL, and hashtag cited in an LLM narrative."""
    allowed = _collect_allowed_entities(members, tool_outputs)
    cited: set[str] = set()

    urls = [u.rstrip(".") for u in _RE_URL.findall(narrative)]
    cited.update(urls)
    stripped_text = _RE_URL.sub(" ", narrative)

    for pat in (_RE_DEVICE, _RE_ACCOUNT, _RE_POST, _RE_HANDLE, _RE_HASHTAG):
        for match in pat.findall(stripped_text):
            cited.add(match.rstrip("."))

    if not cited:
        return GroundingReport(
            status="NO_ENTITIES_CITED",
            verified_entities=(),
            unverified_entities=(),
        )

    verified = sorted(e for e in cited if e in allowed)
    unverified = sorted(e for e in cited if e not in allowed)
    status = "VERIFIED" if not unverified else "UNVERIFIED_CLAIMS"
    return GroundingReport(
        status=status,
        verified_entities=tuple(verified),
        unverified_entities=tuple(unverified),
    )
