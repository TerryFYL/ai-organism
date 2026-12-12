"""Logical time, provenance, snapshot publication and local safety."""
import json

from organism.core.contracts import DataClassification, Observation
from organism.organs.doctor import DoctorOrgan
from organism.organs.hippocampus import HippocampusOrgan
from tests import LedgerCase


class MemoryTests(LedgerCase):
    def setUp(self):
        super().setUp()
        self.memory = HippocampusOrgan(self.spine, 10)
        self.item = Observation("sample", DataClassification.PUBLIC)
        self.key = self.memory.ingest("source-a", self.item, 5)

    def test_duplicates_do_not_refresh(self):
        for tick in range(6, 16):
            self.assertEqual(self.memory.ingest("source-a", self.item, tick), self.key)
            self.assertEqual(self.memory.weight(self.key, 15), .5)
        self.assertEqual(self.memory.weight(self.key, 25), .25)
        self.assertNotEqual(self.memory.ingest("source-b", self.item, 5), self.key)

    def test_provenance_and_atomic_switch(self):
        memory = self.memory
        for bad in ("", "   ", " Default ", "unknown"):
            with self.assertRaises(ValueError):
                memory.promote(self.key, bad)
        old = memory.stage()
        memory.verify(old)
        memory.activate(old)
        self.assertEqual(memory.active(), (old, "[]"))
        memory.promote(self.key, "evidence-1")
        new = memory.stage()
        with self.assertRaises(ValueError):
            memory.activate(new)
        memory.verify(new)
        self.assertEqual(memory.active(), (old, "[]"))
        memory.activate(new)
        version, body = memory.active()
        self.assertEqual(version, new)
        self.assertEqual(json.loads(body)[0][-1], "evidence-1")

    def test_corruption_prevents_flip(self):
        version = self.memory.stage()
        self.memory.verify(version)
        with self.spine._transaction() as db:
            db.execute("UPDATE snapshots SET body='changed'")
        with self.assertRaises(ValueError):
            self.memory.activate(version)
        self.assertIsNone(self.memory.active())


class DoctorTests(LedgerCase):
    def test_restart_requires_independent_approval(self):
        doc = DoctorOrgan(2)
        self.assertFalse(doc.probe(False, True, approved=True).restart_authorized)
        self.assertFalse(doc.probe(True, False).ready)
        self.assertFalse(doc.probe(False, False, approved=True).restart_authorized)
        self.assertFalse(doc.probe(False, False).restart_authorized)
        self.assertTrue(doc.probe(False, False, approved=True).restart_authorized)
        self.assertTrue(doc.probe(True, True).ready)

    def test_preview_no_filesystem_change(self):
        root = self.path.parent
        source = root / "fixture"
        target = root / "absent" / "isolation"
        source.write_bytes(b"sample")
        before = {p: p.stat().st_mtime_ns for p in root.rglob("*")}
        DoctorOrgan.quarantine(source, target, dry_run=True)
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in root.rglob("*")})
        self.assertEqual(source.read_bytes(), b"sample")
        moved = DoctorOrgan.quarantine(source, target, dry_run=False)
        self.assertFalse(source.exists())
        self.assertEqual(moved.read_bytes(), b"sample")
