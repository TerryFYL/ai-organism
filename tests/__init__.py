"""Common isolated database fixture."""
import tempfile
import unittest
from pathlib import Path

from organism.core.spine import OrganismSpine


class LedgerCase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(dir=".")
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "ledger.db"
        self.spine = OrganismSpine(self.path)
        self.addCleanup(self.spine.close)
