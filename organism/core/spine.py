"""One serialized SQLite writer per connection, including across threads."""
import sqlite3
from contextlib import contextmanager
from dataclasses import astuple
from pathlib import Path
from threading import RLock
from typing import Iterator, Self

from .contracts import Decision, Observation, Outcome

_SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions(
 decision_id TEXT PRIMARY KEY NOT NULL, channel TEXT NOT NULL,
 success REAL NOT NULL CHECK(success BETWEEN 0 AND 1),
 latency REAL NOT NULL CHECK(latency>=0), cost REAL NOT NULL CHECK(cost>=0),
 synthetic INTEGER NOT NULL, UNIQUE(decision_id, synthetic));
CREATE TABLE IF NOT EXISTS executions(
 decision_id TEXT PRIMARY KEY REFERENCES decisions(decision_id), digest TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS outcomes(
 decision_id TEXT PRIMARY KEY NOT NULL, success INTEGER NOT NULL CHECK(success IN (0,1)),
 latency REAL NOT NULL CHECK(latency>=0), cost REAL NOT NULL CHECK(cost>=0),
 synthetic INTEGER NOT NULL,
 FOREIGN KEY(decision_id,synthetic) REFERENCES decisions(decision_id,synthetic));
CREATE TABLE IF NOT EXISTS pools(
 name TEXT PRIMARY KEY, cap INTEGER NOT NULL CHECK(cap>=0));
CREATE TABLE IF NOT EXISTS reservations(
 id TEXT PRIMARY KEY, pool TEXT NOT NULL REFERENCES pools(name),
 estimate INTEGER NOT NULL CHECK(estimate>0), actual INTEGER CHECK(actual>=0),
 state TEXT NOT NULL CHECK(state IN ('held','settled','released')));
CREATE TABLE IF NOT EXISTS memories(
 source TEXT NOT NULL, digest TEXT NOT NULL, content TEXT NOT NULL,
 created INTEGER NOT NULL, evidence TEXT, synthetic INTEGER NOT NULL,
 classification TEXT NOT NULL,
 PRIMARY KEY(source,digest));
CREATE TABLE IF NOT EXISTS snapshots(
 version INTEGER PRIMARY KEY, body TEXT NOT NULL, digest TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('staged','verified','active','retired')));
CREATE UNIQUE INDEX IF NOT EXISTS one_active ON snapshots(state) WHERE state='active';
CREATE TABLE IF NOT EXISTS events(
 id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT NOT NULL, body TEXT NOT NULL,
 classification TEXT NOT NULL, synthetic INTEGER NOT NULL,
 recorded TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TRIGGER IF NOT EXISTS immutable_update BEFORE UPDATE ON events
 BEGIN SELECT RAISE(ABORT,'immutable event'); END;
CREATE TRIGGER IF NOT EXISTS immutable_delete BEFORE DELETE ON events
 BEGIN SELECT RAISE(ABORT,'immutable event'); END;
"""


class OrganismSpine:
    """File-backed ledger. Synthetic mode is fixed on first initialization."""

    def __init__(self, path: str | Path, *, synthetic_only: bool = False):
        self._lock = RLock()
        self._synthetic = synthetic_only
        self._db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        try:
            db = self._db
            if db.execute("PRAGMA journal_mode=WAL").fetchone()[0] != "wal":
                raise RuntimeError("WAL required")
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA recursive_triggers=ON")
            with self._transaction() as tx:
                mode = tx.execute("PRAGMA user_version").fetchone()[0]
                expected = 2 if synthetic_only else 1
                if mode == 0:
                    if tx.execute("SELECT 1 FROM sqlite_master").fetchone():
                        raise ValueError("unknown database")
                    tx.execute(f"PRAGMA user_version={expected}")
                elif mode != expected:
                    raise ValueError("incompatible database mode")
            db.executescript(_SCHEMA)
        except BaseException:
            self.close()
            raise

    def guard(self, synthetic: bool) -> None:
        """Require an explicit synthetic assertion on each incoming payload."""
        if self._synthetic and synthetic is not True:
            raise ValueError("synthetic data required")

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        """Internal store access. Never run user callbacks inside a transaction."""
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                yield self._db
                self._db.commit()
            except BaseException:
                self._db.rollback()
                raise

    def predict(self, decision: Decision) -> None:
        self.guard(decision.synthetic)
        with self._transaction() as db:
            db.execute("INSERT INTO decisions VALUES(?,?,?,?,?,?)", astuple(decision))

    def reconcile(self, outcome: Outcome) -> None:
        self.guard(outcome.synthetic)
        with self._transaction() as db:
            db.execute("INSERT INTO outcomes VALUES(?,?,?,?,?)", astuple(outcome))

    def log(self, topic: str, item: Observation) -> None:
        self.guard(item.synthetic)
        with self._transaction() as db:
            db.execute("INSERT INTO events(topic,body,classification,synthetic) VALUES(?,?,?,?)",
                       (topic, item.payload, item.classification.value, item.synthetic))

    def events(self) -> list[tuple[str, str]]:
        with self._lock:
            return self._db.execute("SELECT topic,body FROM events ORDER BY id").fetchall()

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
