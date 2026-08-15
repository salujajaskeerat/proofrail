"""SQLite append-only event store with tamper-evident hash chaining."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from proofrail.models import AuditEvent

GENESIS_HASH = "0" * 64


def _canonical(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)


def _event_hash(
    run_id: str,
    sequence: int,
    event_type: str,
    payload: dict[str, Any],
    previous_hash: str,
) -> str:
    material = f"{run_id}|{sequence}|{event_type}|{_canonical(payload)}|{previous_hash}"
    return hashlib.sha256(material.encode()).hexdigest()


class EventStore:
    """Persist and verify ordered workflow events using only the Python standard library."""

    def __init__(self, path: Path | str) -> None:
        self._path = str(path)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_events (
                    run_id TEXT NOT NULL,
                    sequence INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL UNIQUE,
                    PRIMARY KEY (run_id, sequence)
                )
                """
            )

    def append(self, run_id: str, event_type: str, payload: dict[str, Any]) -> AuditEvent:
        """Atomically append one event and bind it to the preceding event hash."""

        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            previous = connection.execute(
                "SELECT sequence, event_hash FROM audit_events WHERE run_id = ? "
                "ORDER BY sequence DESC LIMIT 1",
                (run_id,),
            ).fetchone()
            sequence = int(previous["sequence"]) + 1 if previous else 1
            previous_hash = str(previous["event_hash"]) if previous else GENESIS_HASH
            event_hash = _event_hash(run_id, sequence, event_type, payload, previous_hash)
            created_at = datetime.now(UTC)
            connection.execute(
                "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    run_id,
                    sequence,
                    event_type,
                    _canonical(payload),
                    created_at.isoformat(),
                    previous_hash,
                    event_hash,
                ),
            )
        return AuditEvent(
            run_id=run_id,
            sequence=sequence,
            event_type=event_type,
            payload=payload,
            created_at=created_at,
            previous_hash=previous_hash,
            event_hash=event_hash,
        )

    def events(self, run_id: str) -> tuple[AuditEvent, ...]:
        """Return a run in its only authoritative order."""

        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM audit_events WHERE run_id = ? ORDER BY sequence",
                (run_id,),
            ).fetchall()
        return tuple(
            AuditEvent(
                run_id=row["run_id"],
                sequence=row["sequence"],
                event_type=row["event_type"],
                payload=json.loads(row["payload"]),
                created_at=datetime.fromisoformat(row["created_at"]),
                previous_hash=row["previous_hash"],
                event_hash=row["event_hash"],
            )
            for row in rows
        )

    @staticmethod
    def verify(events: Iterable[AuditEvent]) -> bool:
        """Recompute the chain without trusting hashes stored alongside the events."""

        previous_hash = GENESIS_HASH
        for expected_sequence, event in enumerate(events, start=1):
            if event.sequence != expected_sequence or event.previous_hash != previous_hash:
                return False
            expected_hash = _event_hash(
                event.run_id,
                event.sequence,
                event.event_type,
                event.payload,
                previous_hash,
            )
            if event.event_hash != expected_hash:
                return False
            previous_hash = event.event_hash
        return True
