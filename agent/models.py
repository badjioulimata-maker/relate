"""Stable internal data models for the investigative agent and benchmark."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

CANONICAL_SIGNALS: tuple[str, ...] = (
    "co_amplification",
    "synchronisation_fenetres_24h",
    "appareil_partage",
    "rafale_creation",
    "communaute_fermee",
)


@dataclass(frozen=True)
class Thresholds:
    """Detection thresholds loaded exclusively from config/seuils.json."""

    appareil_partage: int
    co_amplification: int
    communaute_fermee: float
    rafale_creation: int
    synchronisation_fenetres_24h: int
    score_alerte: int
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
    """Canonical representation of one raw signal line from signaux.jsonl."""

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
    label: str  # "coordonne" | "leurre" | "organique"
    cluster: str | None = None
    expected_score: int | float | None = None
    raw_label: str = ""

    @property
    def is_coordinated(self) -> bool:
        return self.label == "coordonne"

    @property
    def is_decoy(self) -> bool:
        return self.label == "leurre"
