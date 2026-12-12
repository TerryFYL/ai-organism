"""Atomic per-pool accounting in integer cents."""
import sqlite3
from decimal import Decimal
from uuid import uuid4

from organism.core.spine import OrganismSpine

Amount = Decimal | str | float | int


def _cents(amount: Amount) -> int:
    value = Decimal(str(amount))
    if not value.is_finite() or not 0 <= value <= 10**15:
        raise ValueError("invalid amount")
    cents = int(value * 100)
    if Decimal(cents) / 100 != value:
        raise ValueError("fractional cent")
    return cents


class QuotaAtlas:
    """Holds reduce spendable credit immediately. Never reset a pool on reopen."""

    def __init__(self, spine: OrganismSpine):
        self.spine = spine

    def create(self, pool: str, cap: Amount) -> None:
        with self.spine._transaction() as db:
            db.execute("INSERT INTO pools VALUES (?,?)", (pool, _cents(cap)))

    @staticmethod
    def _remaining(db: 'sqlite3.Connection', pool: str) -> int:
        row = db.execute("""
            SELECT cap - COALESCE(SUM(CASE state WHEN 'held' THEN estimate
                         WHEN 'settled' THEN actual ELSE 0 END),0)
            FROM pools LEFT JOIN reservations ON name=pool WHERE name=? GROUP BY name
        """, (pool,)).fetchone()
        if not row:
            raise KeyError(pool)
        return row[0]

    def available(self, pool: str) -> Decimal:
        with self.spine._transaction() as db:
            return Decimal(self._remaining(db, pool)) / 100

    def reserve(self, pool: str, estimate: Amount) -> str | None:
        cents = _cents(estimate)
        if not cents:
            raise ValueError("positive hold required")
        with self.spine._transaction() as db:
            if cents > self._remaining(db, pool):
                return None
            key = uuid4().hex
            db.execute("INSERT INTO reservations VALUES(?,?,?,NULL,'held')", (key, pool, cents))
            return key

    def settle(self, key: str, actual: Amount) -> None:
        self._finish(key, _cents(actual))

    def release(self, key: str) -> None:
        self._finish(key, None)

    def _finish(self, key: str, actual: int | None) -> None:
        with self.spine._transaction() as db:
            row = db.execute("SELECT pool,estimate FROM reservations WHERE id=? AND state='held'",
                             (key,)).fetchone()
            if not row:
                raise ValueError("no active hold")
            if actual is not None and actual > row[1] + self._remaining(db, row[0]):
                raise ValueError("hard cap exceeded")
            db.execute("UPDATE reservations SET state=?,actual=? WHERE id=?",
                       ("released" if actual is None else "settled", actual, key))
