"""Single adapter layer translating external JSON/JSONL inputs into stable models.

All external file parsing (config/seuils.json, verdicts.json, signaux.jsonl,
and ground_truth.json) is isolated here so last-minute schema adjustments from
teammates only require editing this module.
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import Any

from agent.models import (
    CANONICAL_SIGNALS,
    AccountVerdict,
    SignalRecord,
    Thresholds,
    TruthRecord,
)

REQUIRED_THRESHOLD_KEYS: tuple[str, ...] = (
    "appareil_partage",
    "co_amplification",
    "communaute_fermee",
    "rafale_creation",
    "synchronisation_fenetres_24h",
    "score_alerte",
)

_COORDINATED_LABELS = {
    "coordonne",
    "coordonné",
    "coordinated",
    "planted",
    "astroturf",
    "bot",
    "alerte",
    "positif",
    "positive",
}
_DECOY_LABELS = {
    "leurre",
    "decoy",
    "bait",
    "viral_innocent",
    "faux_positif_cible",
}
_ORGANIC_LABELS = {
    "organique",
    "organic",
    "normal",
    "innocent",
    "negatif",
    "negative",
    "benign",
}


class AdapterError(ValueError):
    """Raised immediately when a critical input field is missing or invalid."""


def _emit_warning(message: str, warnings_out: list[str] | None) -> None:
    if warnings_out is not None:
        warnings_out.append(message)
    else:
        warnings.warn(message, UserWarning, stacklevel=3)


def _extract_field(
    obj: dict[str, Any],
    canonical: str,
    aliases: tuple[str, ...],
    context: str,
    warnings_out: list[str] | None,
) -> tuple[bool, Any]:
    """Return (found, value) for canonical key or fallback aliases."""
    if canonical in obj:
        return True, obj[canonical]
    for alias in aliases:
        if alias in obj:
            _emit_warning(
                f"[{context}] Using alias '{alias}' for canonical field '{canonical}'.",
                warnings_out,
            )
            return True, obj[alias]
    return False, None


def _require_number(value: Any, name: str, context: str) -> int | float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise AdapterError(
            f"[{context}] Field '{name}' must be a number, got {type(value).__name__}."
        )
    return value


def _parse_bool_verdict(value: Any, context: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        norm = value.strip().lower()
        if norm in _COORDINATED_LABELS or norm in {"true", "yes", "oui", "1"}:
            return True
        if norm in _ORGANIC_LABELS or norm in _DECOY_LABELS or norm in {"false", "no", "non", "0"}:
            return False
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    raise AdapterError(f"[{context}] Cannot interpret verdict value: {value!r}.")


def load_thresholds(path: str | Path) -> Thresholds:
    """Load and validate detection thresholds from config/seuils.json."""
    file_path = Path(path)
    if not file_path.exists():
        raise AdapterError(f"Thresholds file not found: {file_path}")
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise AdapterError(f"Invalid JSON in thresholds file {file_path}: {exc}") from exc

    if not isinstance(data, dict):
        raise AdapterError(f"Thresholds file {file_path} must contain a JSON object.")

    missing = [k for k in REQUIRED_THRESHOLD_KEYS if k not in data]
    if missing:
        raise AdapterError(
            f"Thresholds file {file_path} is missing required keys: {', '.join(missing)}"
        )

    for key in REQUIRED_THRESHOLD_KEYS:
        _require_number(data[key], key, str(file_path))

    return Thresholds(
        appareil_partage=int(data["appareil_partage"]),
        co_amplification=int(data["co_amplification"]),
        communaute_fermee=float(data["communaute_fermee"]),
        rafale_creation=int(data["rafale_creation"]),
        synchronisation_fenetres_24h=int(data["synchronisation_fenetres_24h"]),
        score_alerte=int(data["score_alerte"]),
        raw=dict(data),
    )


def _unwrap_list(
    data: Any,
    wrapper_keys: tuple[str, ...],
    context: str,
    warnings_out: list[str] | None,
) -> list[dict[str, Any]]:
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        items = None
        for key in wrapper_keys:
            if key in data and isinstance(data[key], list):
                _emit_warning(
                    f"[{context}] Unwrapped list from top-level key '{key}'.",
                    warnings_out,
                )
                items = data[key]
                break
        if items is None:
            raise AdapterError(
                f"[{context}] Expected a JSON list or an object containing one of {wrapper_keys}."
            )
    else:
        raise AdapterError(f"[{context}] Expected JSON list or object, got {type(data).__name__}.")

    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            raise AdapterError(f"[{context}] Entry #{idx} must be a JSON object.")
    return items


def load_verdicts(
    path: str | Path,
    thresholds: Thresholds,
    warnings_out: list[str] | None = None,
) -> list[AccountVerdict]:
    """Load account verdicts from verdicts.json using score_alerte from thresholds."""
    file_path = Path(path)
    if not file_path.exists():
        raise AdapterError(f"Verdicts file not found: {file_path}")
    try:
        raw_data = json.loads(file_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise AdapterError(f"Invalid JSON in verdicts file {file_path}: {exc}") from exc

    entries = _unwrap_list(
        raw_data, ("verdicts", "accounts", "comptes", "results"), str(file_path), warnings_out
    )

    records: list[AccountVerdict] = []
    seen_ids: set[str] = set()
    for idx, entry in enumerate(entries):
        ctx = f"{file_path.name}#{idx}"
        found_id, raw_id = _extract_field(
            entry, "account_id", ("compte", "id", "account"), ctx, warnings_out
        )
        if not found_id or not isinstance(raw_id, str) or not raw_id.strip():
            raise AdapterError(f"[{ctx}] Missing or invalid critical field 'account_id'.")
        account_id = raw_id.strip()
        if account_id in seen_ids:
            _emit_warning(f"[{ctx}] Duplicate account_id '{account_id}' in verdicts.", warnings_out)
        seen_ids.add(account_id)

        found_signals, raw_signals = _extract_field(
            entry,
            "signals_triggered",
            ("signaux_declenches", "signaux", "signals", "triggered_signals"),
            ctx,
            warnings_out,
        )
        if found_signals:
            if not isinstance(raw_signals, list) or not all(isinstance(s, str) for s in raw_signals):
                raise AdapterError(f"[{ctx}] Field 'signals_triggered' must be a list of strings.")
            signals_triggered = tuple(s.strip() for s in raw_signals if s.strip())
        else:
            signals_triggered = ()
            _emit_warning(
                f"[{ctx}] Optional field 'signals_triggered' missing for '{account_id}'; defaulting to empty.",
                warnings_out,
            )

        found_score, raw_score = _extract_field(entry, "score", ("total_score",), ctx, warnings_out)
        found_verdict, raw_verdict = _extract_field(
            entry,
            "is_coordinated",
            ("verdict", "coordinated", "coordonne", "alerte"),
            ctx,
            warnings_out,
        )

        if not found_score and not found_verdict:
            raise AdapterError(
                f"[{ctx}] Missing critical fields: at least 'score' or 'verdict'/'is_coordinated' is required."
            )

        if found_score:
            score = _require_number(raw_score, "score", ctx)
        else:
            score = len(signals_triggered)
            _emit_warning(
                f"[{ctx}] Field 'score' missing for '{account_id}'; derived {score} from triggered signals.",
                warnings_out,
            )

        if found_verdict:
            is_coordinated = _parse_bool_verdict(raw_verdict, ctx)
        else:
            is_coordinated = score >= thresholds.score_alerte

        _, raw_cluster = _extract_field(
            entry, "cluster", ("cluster_id", "groupe"), ctx, warnings_out
        )
        cluster = str(raw_cluster).strip() if raw_cluster not in (None, "") else None

        _, raw_handle = _extract_field(entry, "handle", ("username",), ctx, warnings_out)
        handle = str(raw_handle).strip() if raw_handle not in (None, "") else None

        records.append(
            AccountVerdict(
                account_id=account_id,
                score=score,
                signals_triggered=signals_triggered,
                cluster=cluster,
                is_coordinated=is_coordinated,
                handle=handle,
            )
        )

    return records


def load_signals(
    path: str | Path,
    warnings_out: list[str] | None = None,
) -> list[SignalRecord]:
    """Load raw per-account signal evidence from signaux.jsonl."""
    file_path = Path(path)
    if not file_path.exists():
        raise AdapterError(f"Signals file not found: {file_path}")

    text = file_path.read_text(encoding="utf-8").strip()
    if not text:
        _emit_warning(f"[{file_path.name}] Signals file is empty.", warnings_out)
        return []

    raw_entries: list[dict[str, Any]] = []
    if text.startswith("["):
        _emit_warning(
            f"[{file_path.name}] Expected JSONL but found JSON array; parsing as list.",
            warnings_out,
        )
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as exc:
            raise AdapterError(f"Invalid JSON in signals file {file_path}: {exc}") from exc
        raw_entries = _unwrap_list(parsed, ("signals", "signaux"), str(file_path), warnings_out)
    else:
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                obj = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise AdapterError(
                    f"Invalid JSON on line {lineno} of {file_path}: {exc}"
                ) from exc
            if not isinstance(obj, dict):
                raise AdapterError(
                    f"Line {lineno} of {file_path} must be a JSON object."
                )
            raw_entries.append(obj)

    known_meta_keys = {
        "account_id",
        "compte",
        "id",
        "account",
        "signal",
        "type",
        "signal_name",
        "nom_signal",
        "triggered",
        "declenche",
        "active",
        "flag",
        "value",
        "valeur",
        "count",
        "metric",
        "evidence",
        "preuves",
        "preuve",
        "details",
        "facts",
        "handle",
        "username",
    }

    records: list[SignalRecord] = []
    for idx, entry in enumerate(raw_entries):
        ctx = f"{file_path.name}#{idx + 1}"
        found_id, raw_id = _extract_field(
            entry, "account_id", ("compte", "id", "account"), ctx, warnings_out
        )
        if not found_id or not isinstance(raw_id, str) or not raw_id.strip():
            raise AdapterError(f"[{ctx}] Missing or invalid critical field 'account_id'.")
        account_id = raw_id.strip()

        found_sig, raw_sig = _extract_field(
            entry, "signal", ("signal_name", "nom_signal", "type"), ctx, warnings_out
        )
        if not found_sig or not isinstance(raw_sig, str) or not raw_sig.strip():
            raise AdapterError(f"[{ctx}] Missing or invalid critical field 'signal'.")
        signal = raw_sig.strip()
        if signal not in CANONICAL_SIGNALS:
            _emit_warning(
                f"[{ctx}] Unrecognized signal name '{signal}' (known: {', '.join(CANONICAL_SIGNALS)}).",
                warnings_out,
            )

        found_trig, raw_trig = _extract_field(
            entry, "triggered", ("declenche", "active", "flag"), ctx, warnings_out
        )
        if found_trig:
            if not isinstance(raw_trig, bool):
                raise AdapterError(f"[{ctx}] Field 'triggered' must be boolean, got {raw_trig!r}.")
            triggered = raw_trig
        else:
            triggered = True
            _emit_warning(
                f"[{ctx}] Field 'triggered' omitted for ({account_id}, {signal}); defaulting to True.",
                warnings_out,
            )

        found_val, raw_val = _extract_field(
            entry, "value", ("valeur", "count", "metric"), ctx, warnings_out
        )
        value: int | float | None = None
        if found_val and raw_val is not None:
            value = _require_number(raw_val, "value", ctx)

        found_ev, raw_ev = _extract_field(
            entry, "evidence", ("preuves", "preuve", "details", "facts"), ctx, warnings_out
        )
        evidence: dict[str, Any] = {}
        if found_ev:
            if isinstance(raw_ev, dict):
                evidence.update(raw_ev)
            else:
                evidence["items"] = raw_ev

        for key, val in entry.items():
            if key not in known_meta_keys and key not in evidence:
                evidence[key] = val

        _, raw_handle = _extract_field(entry, "handle", ("username",), ctx, warnings_out)
        handle = str(raw_handle).strip() if raw_handle not in (None, "") else None

        records.append(
            SignalRecord(
                account_id=account_id,
                signal=signal,
                triggered=triggered,
                value=value,
                evidence=evidence,
                handle=handle,
            )
        )

    return records


def load_ground_truth(
    path: str | Path,
    warnings_out: list[str] | None = None,
) -> list[TruthRecord]:
    """Load ground truth for benchmark evaluation ONLY (never loaded into Relate)."""
    file_path = Path(path)
    if not file_path.exists():
        raise AdapterError(f"Ground truth file not found: {file_path}")
    try:
        raw_data = json.loads(file_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise AdapterError(f"Invalid JSON in ground truth file {file_path}: {exc}") from exc

    entries = _unwrap_list(
        raw_data, ("ground_truth", "accounts", "comptes"), str(file_path), warnings_out
    )

    records: list[TruthRecord] = []
    has_decoy = False
    for idx, entry in enumerate(entries):
        ctx = f"{file_path.name}#{idx}"
        found_id, raw_id = _extract_field(
            entry, "account_id", ("compte", "id", "account"), ctx, warnings_out
        )
        if not found_id or not isinstance(raw_id, str) or not raw_id.strip():
            raise AdapterError(f"[{ctx}] Missing or invalid critical field 'account_id'.")
        account_id = raw_id.strip()

        found_label, raw_label = _extract_field(
            entry, "label", ("category", "categorie", "classe"), ctx, warnings_out
        )
        found_planted, raw_planted = _extract_field(
            entry, "is_planted", ("is_coordinated", "coordonne"), ctx, warnings_out
        )

        if found_label and isinstance(raw_label, str) and raw_label.strip():
            norm = raw_label.strip().lower()
            if norm in _COORDINATED_LABELS:
                canonical_label = "coordonne"
            elif norm in _DECOY_LABELS:
                canonical_label = "leurre"
                has_decoy = True
            elif norm in _ORGANIC_LABELS:
                canonical_label = "organique"
            else:
                raise AdapterError(
                    f"[{ctx}] Unsupported ground-truth label '{raw_label}' for '{account_id}'."
                )
            raw_label_str = raw_label.strip()
        elif found_planted and isinstance(raw_planted, bool):
            canonical_label = "coordonne" if raw_planted else "organique"
            raw_label_str = str(raw_planted)
        else:
            raise AdapterError(
                f"[{ctx}] Missing critical field 'label' (or boolean 'is_planted') for '{account_id}'."
            )

        _, raw_cluster = _extract_field(
            entry, "cluster", ("cluster_id", "groupe"), ctx, warnings_out
        )
        cluster = str(raw_cluster).strip() if raw_cluster not in (None, "") else None

        _, raw_expected = _extract_field(
            entry, "score_attendu", ("expected_score",), ctx, warnings_out
        )
        expected_score = (
            _require_number(raw_expected, "score_attendu", ctx)
            if raw_expected is not None
            else None
        )

        records.append(
            TruthRecord(
                account_id=account_id,
                label=canonical_label,
                cluster=cluster,
                expected_score=expected_score,
                raw_label=raw_label_str,
            )
        )

    if records and not has_decoy:
        _emit_warning(
            f"[{file_path.name}] No decoy ('leurre') labels found; benchmark will fall back to global FPR.",
            warnings_out,
        )

    return records
