import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.sanitize_audit import NAMES, ROOT, audit, findings


class AuditTests(unittest.TestCase):
    def test_patterns(self):
        groups = {
            "private_path": ["/" + "Users/guest", "/home/" + "ter" + "ry/file",
                             "C:" + "\\Users\\guest"],
            "credential": ["sk" + "-", "AI" + "za", "gh" + "p_", "xo" + "xb-",
                           "-----BEGIN " + "PRIVATE KEY"],
            "internal_name": [name.upper() for name in NAMES],
            "email": ["demo" + "@invalid.test", "demo" + "@example.com.invalid"],
            "phone": ["1" + "2" * 10, "(000) " + "000-0000", "+00 " + "0" * 11],
        }
        for category, samples in groups.items():
            for sample in samples:
                self.assertIn(category, set(findings(sample)))
        self.assertFalse(list(findings("demo@example.com demo@apache.org task-1")))

    def test_hidden_files_and_redaction(self):
        with TemporaryDirectory(dir=ROOT) as directory:
            root = Path(directory)
            secret = "gh" + "p_" + "synthetic"
            for name in (".env", "note.gif", "sanitize_audit.py"):
                (root / name).write_text(secret)
            report = audit(root)
            self.assertEqual(report["violations"], 3)
            self.assertNotIn(secret, json.dumps(report))
