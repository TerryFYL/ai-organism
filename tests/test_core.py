"""Storage, static dependency checks and offline configuration."""
import sqlite3
from pathlib import Path
from queue import Full
from unittest.mock import patch

from organism.adapters.base import CodexAdapter, load_config
from organism.core.bus import EventBus
from organism.core.contracts import DataClassification, Decision, Observation, Outcome
from organism.core.spine import OrganismSpine
from organism.guard import check
from organism.organs.hippocampus import HippocampusOrgan
from tests import LedgerCase


class CoreTests(LedgerCase):
    def test_wal_and_reconciliation(self):
        with self.spine._transaction() as db:
            self.assertEqual(db.execute("PRAGMA journal_mode").fetchone()[0], "wal")
        with self.assertRaises(RuntimeError):
            OrganismSpine(":memory:")
        outcome = Outcome("id", True, 1, 0)
        with self.assertRaises(sqlite3.IntegrityError):
            self.spine.reconcile(outcome)
        decision = Decision("id", "mock", .9, 1, 0)
        self.spine.predict(decision)
        self.spine.reconcile(outcome)
        with self.assertRaises(sqlite3.IntegrityError):
            self.spine.predict(decision)
        with self.assertRaises(sqlite3.IntegrityError):
            self.spine.reconcile(outcome)

    def test_synthetic_guard_and_mode_pinning(self):
        path = self.path.with_name("demo.db")
        item = Observation("example", DataClassification.PUBLIC)
        with OrganismSpine(path, synthetic_only=True) as spine:
            with self.assertRaises(ValueError):
                spine.log("test", item)
            with self.assertRaises(ValueError):
                HippocampusOrgan(spine).ingest("sample", item, 0)
            with self.assertRaises(ValueError):
                spine.predict(Decision("id", "mock", 1, 1, 0))
            with self.assertRaises(ValueError):
                spine.reconcile(Outcome("id", True, 1, 0))
            spine.log("test", Observation("demo", DataClassification.PUBLIC, True))
        with self.assertRaises(ValueError):
            OrganismSpine(path)

    def test_bounded_bus_append_only(self):
        seen = []
        bus = EventBus(self.spine, 1)
        bus.subscribe("test", seen.append)
        item = Observation("example", DataClassification.PUBLIC)
        bus.publish("test", item)
        with self.assertRaises(Full):
            bus.publish("test", item)
        self.assertTrue(bus.dispatch())
        self.assertFalse(bus.dispatch())
        self.assertEqual(seen, [item])
        for sql in ["DELETE FROM events", "UPDATE events SET body='x'"]:
            with self.assertRaises(sqlite3.IntegrityError), self.spine._transaction() as db:
                db.execute(sql)
        self.assertEqual(self.spine.events(), [("test", "example")])

    def test_static_rejections(self):
        root = self.path.parent / "organism"
        for layer in ("core", "organs"):
            (root / layer).mkdir(parents=True)
        (root / "core/a.py").write_text("from .. import policies\nfrom . import b")
        (root / "core/b.py").write_text("import organism.core.a")
        (root / "organs/a.py").write_text("from organism.organs import b")
        errors = " ".join(check(root))
        for marker in ("cycle", "forbidden organism.policies", "forbidden organism.organs.b"):
            self.assertIn(marker, errors)

    def test_config_and_stub(self):
        config = load_config(Path("config/organism.example.yaml"))
        with patch.dict("os.environ", {"CODEX_CLI": "sample"}):
            adapter = CodexAdapter(config)
            self.assertEqual(adapter.command, "sample")
            with self.assertRaises(NotImplementedError):
                adapter.execute(None, None)
