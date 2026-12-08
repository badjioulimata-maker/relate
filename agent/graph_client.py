"""Isolated read-only Relate 1.4.0 graph client with clean degraded mode."""

from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    import relate as _relate_mod
except ImportError:  # pragma: no cover - exercised in degraded mode tests
    _relate_mod = None


class RelateGraphClient:
    """Read-only wrapper around a persistent Relate `.rl` store.

    Never opens a store in write mode and degrades cleanly when no store path
    is provided, the file does not exist, or `relate-db` is unavailable.
    """

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path: Path | None = Path(db_path) if db_path is not None else None
        self._conn: Any = None
        self.available: bool = False
        self.unavailable_reason: str | None = None

        if self.db_path is None:
            self.unavailable_reason = "No Relate database path provided (--db omitted)."
            return
        if not self.db_path.exists():
            self.unavailable_reason = f"Relate database file not found: {self.db_path}"
            return
        if _relate_mod is None:
            self.unavailable_reason = (
                "Python package 'relate-db' is not installed in the active environment."
            )
            return

        try:
            self._conn = _relate_mod.connect(str(self.db_path), read_only=True)
            self.available = True
        except Exception as exc:  # pragma: no cover - defensive runtime guard
            self.unavailable_reason = f"Failed to open Relate database {self.db_path}: {exc}"
            self._conn = None
            self.available = False

    def query(self, cypher: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Execute a read-only parameterized Cypher query and return dict rows."""
        if not self.available or self._conn is None:
            raise RuntimeError(
                f"RelateGraphClient is unavailable: {self.unavailable_reason}"
            )
        cur = self._conn.cursor()
        cur.execute(cypher, params or {})
        return [dict(row) for row in cur.fetchall()]

    def close(self) -> None:
        if self._conn is not None:
            try:
                self._conn.close()
            finally:
                self._conn = None
                self.available = False

    def __enter__(self) -> RelateGraphClient:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()
