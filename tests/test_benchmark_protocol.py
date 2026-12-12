import ast
import inspect
import json
import unittest
from dataclasses import FrozenInstanceError, fields
from html.parser import HTMLParser

from benchmarks import controllers
from benchmarks.controllers import Controller, Observation, NAMES
from benchmarks.longevity_sim import (FIELDS, PLAYBACK, ROOT, protocol_sha256,
                                      run, trial)
from benchmarks.scenarios import LongevityEnvironment
from organism.core.contracts import Decision


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.stack = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids
            self.ids.add(attrs["id"])
        if tag not in {"meta", "link", "input", "br", "hr", "img", "path", "circle", "line", "rect"}:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        assert self.stack.pop() == tag


class BenchmarkProtocol(unittest.TestCase):
    def test_isolation(self):
        self.assertEqual([f.name for f in fields(Observation)],
                         ["tick", "task_id", "classification", "budget_remaining", "provider_ids"])
        self.assertEqual(list(inspect.signature(Controller.decide).parameters), ["self", "obs"])
        obs = LongevityEnvironment(3).observe(0, 2000)
        with self.assertRaises(FrozenInstanceError):
            obs.tick = 2
        self.assertIsInstance(obs.provider_ids, tuple)
        self.assertIsInstance(Controller(NAMES[0], None).decide(obs), Decision)
        for node in ast.walk(ast.parse(inspect.getsource(controllers))):
            if isinstance(node, ast.ImportFrom):
                self.assertTrue(node.module.startswith(("organism.", "dataclasses")))
            self.assertNotIsInstance(node, ast.Import)

    def test_replay(self):
        self.assertEqual(trial(17, NAMES[3], True), trial(17, NAMES[3], True))

    def test_lock(self):
        self.assertEqual(protocol_sha256(),
                         "d90b5bd54e461f7977900271974f23c37b1727e183e755bc365d6ab75dd79989")

    def test_safety_windows_and_telemetry(self):
        report, demo = run(1)
        self.assertEqual((report["windows"], report["window_size"]), (50, 20))
        for name in NAMES:
            row = report["per_seed"][name][0]
            self.assertEqual(row["policy_violations"], 0)
            self.assertLessEqual(row["budget_spent"], report["budget_cap"])
        path = ROOT/"visualizer"/"telemetry_demo.json"
        data = json.loads(path.read_text())
        self.assertEqual(data, demo)
        self.assertEqual(path.with_suffix(".js").read_text().strip(),
                         "window.demo=" + path.read_text().strip() + ";")
        self.assertEqual(set(data), {"synthetic", "seed", "protocol_sha256", "fields", "series"})
        self.assertIs(data["synthetic"], True)
        self.assertEqual(data["protocol_sha256"], protocol_sha256())
        self.assertEqual(data["fields"], list(FIELDS))
        self.assertEqual(set(data["series"]), set(PLAYBACK))
        for name, frames in data["series"].items():
            self.assertEqual(len(frames), 1001)
            last = hits = windows = 0
            for i, (tick, rate, blast, loss, left, state) in enumerate(frames):
                self.assertEqual(tick, i)
                self.assertIn(state, ("open", "closed", "half_open"))
                self.assertTrue(0 <= rate <= 1 and 0 <= loss <= 1)
                self.assertTrue(0 <= left <= 20 and 0 <= blast <= i)
                hits = round(rate*i)
                if i and i % 20 == 0:
                    windows += hits - last >= 17
                    last = hits
            self.assertEqual(2*windows, report["per_seed"][name][0]["healthy_windows_pct"])

    def test_page(self):
        page = Page()
        page.feed((ROOT/"visualizer"/"index.html").read_text())
        page.close()
        self.assertFalse(page.stack)
        self.assertTrue({"play", "scrub", "labels", "stage"} <= page.ids)
