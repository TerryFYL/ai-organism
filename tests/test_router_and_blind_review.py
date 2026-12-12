"""End-to-end offline routing and adversarial state transitions."""
from dataclasses import replace
import sqlite3
from contextlib import closing

from organism.adapters.base import MockAdapter
from organism.core.contracts import DataClassification, Observation
from organism.organs.calibration import DualTimescaleRegulator, Forecast
from organism.organs.router import OrganismRouter
from organism.policies.egress import EgressPolicy
from tests import LedgerCase


class RoutingTests(LedgerCase):
    def setUp(self):
        super().setUp()
        self.router = OrganismRouter(self.spine)
        self.item = Observation("demo", DataClassification.PUBLIC)
        self.token = self.router.align_open(self.item, "mock")
        self.task = self.router.align_confirm(self.token)
        self.reg = DualTimescaleRegulator(self.spine, {"mock": Forecast(1, 10, 0)})
        self.gate = EgressPolicy(self.spine, ["mock"], redaction_check=lambda _: True)

    def produce(self, text="fixture"):
        self.router.execute(self.task, MockAdapter(), self.reg.select(), self.gate.evaluate)
        return self.router.submit(self.task, text)

    def test_seal_and_token(self):
        with self.assertRaises(KeyError):
            self.router.align_confirm(self.token)
        self.assertEqual(len(self.task.digest), 64)
        forged = replace(self.task, item=replace(self.item, payload="changed"))
        for task in [forged, replace(forged, digest=forged.fingerprint(
                forged.nonce, forged.item, forged.producer_family))]:
            with self.assertRaises(ValueError):
                self.router.execute(task, MockAdapter(), self.reg.select(), self.gate.evaluate)

    def test_prediction_committed_before_execution(self):
        path = self.path
        seen = []

        class Witness(MockAdapter):
            def execute(self, observation, decision):
                with closing(sqlite3.connect(path)) as db:
                    seen.extend(db.execute("""SELECT decision_id FROM decisions
                        JOIN executions USING(decision_id)
                        LEFT JOIN outcomes USING(decision_id) WHERE outcomes.success IS NULL"""))
                return super().execute(observation, decision)

        decision = self.reg.select()
        self.router.execute(self.task, Witness(), decision, self.gate.evaluate)
        self.assertEqual(seen, [(decision.decision_id,)])

    def test_identical_artifacts_cannot_share_reviews(self):
        first = self.produce()
        self.task = self.router.align_confirm(self.router.align_open(self.item, "mock"))
        self.produce()
        with self.assertRaises(ValueError):
            self.router.review(self.task, first, "other", "[VERDICT: PASS]")

    def test_independence_and_terminal_pass(self):
        sub = self.produce()
        self.assertFalse(hasattr(sub, "producer_family"))
        for family, verdict in [(" MOCK ", "[VERDICT: PASS]"), ("other", "PASS"),
                                ("other", "[VERDICT: PASS]\n[VERDICT: FAIL]")]:
            with self.assertRaises(ValueError):
                self.router.review(self.task, sub, family, verdict)
        self.assertEqual(self.router.review(self.task, sub, "other", "[VERDICT: PASS]"), "passed")
        with self.assertRaises(ValueError):
            self.produce()

    def test_rework_once(self):
        first = self.produce()
        fail = "[VERDICT: FAIL]"
        self.assertEqual(self.router.review(self.task, first, "other", fail), "rework")
        second = self.produce("revised")
        with self.assertRaises(ValueError):
            self.router.review(self.task, first, "other", "[VERDICT: PASS]")
        self.assertEqual(self.router.review(self.task, second, "other", fail), "failed")
        with self.assertRaises(ValueError):
            self.produce()

    def test_denied_or_unlogged_never_executes(self):
        prediction = self.reg.select()
        adapter = MockAdapter()
        with self.assertRaises(PermissionError):
            self.router.execute(self.task, adapter, prediction, EgressPolicy(self.spine, []).evaluate)
        with self.assertRaises(ValueError):
            self.router.execute(self.task, adapter, replace(prediction, cost=5), self.gate.evaluate)
        with self.spine._transaction() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM executions").fetchone()[0], 0)
