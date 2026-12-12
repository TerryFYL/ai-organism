"""Content-addressed ingestion and atomic publication of verified memories."""
import hashlib
import json

from organism.core.contracts import Observation
from organism.core.spine import OrganismSpine


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _reference(value: str) -> str:
    if value.strip().casefold() in {"", "default", "unknown", "none", "n/a", "null"}:
        raise ValueError("specific provenance required")
    return value.strip()


class HippocampusOrgan:
    def __init__(self, spine: OrganismSpine, half_life: int = 100):
        if half_life <= 0:
            raise ValueError("positive half life required")
        self.spine = spine
        self.half_life = half_life

    def ingest(self, source_id: str, item: Observation, tick: int) -> tuple[str, str]:
        self.spine.guard(item.synthetic)
        key = _reference(source_id), _digest(item.payload)
        with self.spine._transaction() as db:
            db.execute("""INSERT INTO memories VALUES(?,?,?,?,NULL,?,?)
                          ON CONFLICT(source,digest) DO NOTHING""",
                       (*key, item.payload, tick, item.synthetic, item.classification.value))
        return key

    def promote(self, key: tuple[str, str], evidence: str) -> None:
        with self.spine._transaction() as db:
            if not db.execute("""UPDATE memories SET evidence=?
                                 WHERE source=? AND digest=? AND evidence IS NULL""",
                              (_reference(evidence), *key)).rowcount:
                raise ValueError("candidate required")

    def weight(self, key: tuple[str, str], tick: int) -> float:
        with self.spine._transaction() as db:
            row = db.execute("SELECT created FROM memories WHERE source=? AND digest=?",
                             key).fetchone()
        if not row or tick < row[0]:
            raise ValueError("unknown memory or invalid tick")
        return 2 ** (-(tick - row[0]) / self.half_life)

    def stage(self) -> int:
        """Capture only promoted records, leaving the live pointer untouched."""
        with self.spine._transaction() as db:
            rows = db.execute("""SELECT source,digest,content,created,classification,evidence FROM memories
                                 WHERE evidence IS NOT NULL ORDER BY source,digest""").fetchall()
            body = json.dumps(rows)
            cursor = db.execute("""INSERT INTO snapshots(body,digest,state)
                                   VALUES(?,?,'staged')""", (body, _digest(body)))
            assert cursor.lastrowid is not None
            return cursor.lastrowid

    def verify(self, version: int) -> None:
        self._transition(version, "staged", "verified")

    def activate(self, version: int) -> None:
        self._transition(version, "verified", "active")

    def _transition(self, version: int, before: str, after: str) -> None:
        with self.spine._transaction() as db:
            row = db.execute("SELECT body,digest FROM snapshots WHERE version=? AND state=?",
                             (version, before)).fetchone()
            if not row or _digest(row[0]) != row[1]:
                raise ValueError("invalid snapshot")
            if after == "active":
                db.execute("UPDATE snapshots SET state='retired' WHERE state='active'")
            db.execute("UPDATE snapshots SET state=? WHERE version=?", (after, version))

    def active(self) -> tuple[int, str] | None:
        with self.spine._transaction() as db:
            return db.execute("SELECT version,body FROM snapshots WHERE state='active'").fetchone()
