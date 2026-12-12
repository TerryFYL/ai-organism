"""Disclosure and privileged action regressions."""
import json
import unittest

from organism.core.contracts import DataClassification as Level, Observation
from organism.policies.egress import EgressPolicy
from organism.policies.sovereign import Breakpoint, SovereignGate
from tests import LedgerCase


class EgressTests(LedgerCase):
    def test_read_only_never_exempts_sensitive_data(self):
        gate = EgressPolicy(self.spine, ["remote", "local"], ["local"], lambda _: True)
        for level in (Level.CONFIDENTIAL, Level.RESTRICTED):
            item = Observation("hidden content", level)
            for destination, external in [("remote", True), ("remote", False), ("local", True)]:
                self.assertFalse(gate.evaluate(item, destination, external=external,
                                               read_only=True).allowed)
            self.assertTrue(gate.evaluate(item, "local", external=False).allowed)
        events = self.spine.events()
        self.assertEqual(len(events), 8)
        self.assertNotIn(item.payload, str(events))
        self.assertTrue(json.loads(events[0][1])["read_only"])

    def test_allowlist_classification_and_redaction(self):
        item = Observation("fixture", Level.PUBLIC)
        gate = EgressPolicy(self.spine, ["ok"], redaction_check=lambda x: x == "fixture")
        self.assertFalse(gate.evaluate(item, "other").allowed)
        self.assertFalse(gate.evaluate(Observation("", None), "ok").allowed)
        self.assertFalse(gate.evaluate(Observation("unsafe", Level.INTERNAL), "ok").allowed)
        self.assertTrue(gate.evaluate(item, "ok").allowed)
        for check in (None, lambda _: 1/0):
            self.assertFalse(EgressPolicy(self.spine, ["ok"], redaction_check=check)
                             .evaluate(item, "ok").allowed)


class ApprovalTests(unittest.TestCase):
    def test_all_five_default_deny(self):
        self.assertEqual(len(Breakpoint), 5)
        for action in Breakpoint:
            self.assertFalse(SovereignGate().evaluate(action, "request").allowed)

    def test_only_explicit_approval(self):
        gate = SovereignGate(lambda action, detail: action == Breakpoint.SEND and detail == "one")
        self.assertTrue(gate.evaluate(Breakpoint.SEND, "one").allowed)
        self.assertFalse(gate.evaluate(Breakpoint.SPEND, "one").allowed)
        self.assertFalse(gate.evaluate(Breakpoint.SEND, "two").allowed)
