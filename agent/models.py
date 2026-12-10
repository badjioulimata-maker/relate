"""Stable internal data models for the investigative agent and benchmark."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

CANONICAL_SIGNALS: tuple[str, ...] = (
    "co_amplification",
    "sync_windows_24h",
    "shared_device",
    "creation_burst",
    "closed_community",
)


@dataclass(frozen=True)
class Thresholds:
    """Detection thresholds loaded exclusively from config/thresholds.json."""

    shared_device: int
    co_amplification: int
    closed_community: float
    creation_burst: int
    sync_windows_24h: int
    alert_score: int
    raw: dict[str, Any] = field(default_factory=dict)

    def get(self, key: str) -> int | float | None:
        """Return the configured threshold value for a signal or alert key."""
        if key in self.raw:
            return self.raw[key]
        return getattr(self, key, None)


@dataclass(frozen=True)
class AccountVerdict:
    """Canonical representation of one account's detection verdict."""

    account_id: str
    score: int | float
    signals_triggered: tuple[str, ...]
    cluster: str | None
    is_coordinated: bool
    handle: str | None = None


@dataclass(frozen=True)
class SignalRecord:
    """Canonical representation of one raw signal line from signals.jsonl."""

    account_id: str
    signal: str
    triggered: bool
    value: int | float | None = None
    evidence: dict[str, Any] = field(default_factory=dict)
    handle: str | None = None


@dataclass(frozen=True)
class ProofItem:
    """Three-part structured proof (Graph path + Quantified facts + Normative justification)."""

    signal: str
    graph_path: str
    metrics_and_facts: str
    justification: str
    source: str = "relate"
    raw_facts: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TruthRecord:
    """Canonical ground-truth entry read exclusively by agent/benchmark.py."""

    account_id: str
    label: str  # "coordinated" | "decoy" | "organic"
    cluster: str | None = None
    expected_score: int | float | None = None
    raw_label: str = ""

    @property
    def is_coordinated(self) -> bool:
        return self.label == "coordinated"

    @property
    def is_decoy(self) -> bool:
        return self.label == "decoy"
