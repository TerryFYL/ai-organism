"""Controlled bias, out-of-order feedback and held-out reversals."""
from organism.core.contracts import Outcome
from organism.organs.calibration import DualTimescaleRegulator, Forecast
from tests import LedgerCase


class CalibrationTests(LedgerCase):
    def test_corrects_bias_and_improves_selection(self):
        regulator = DualTimescaleRegulator(self.spine, {
            "poor": Forecast(.95, 10, 0), "good": Forecast(.85, 20, 0)})
        batch = [regulator.select() for _ in range(6)]
        self.assertTrue(all(d.channel == "poor" for d in batch))
        for d in reversed(batch):
            regulator.feedback(Outcome(d.decision_id, False, 500, .3))
        self.assertEqual(regulator.channels["poor"], Forecast(.75, 110, .05))
        regulator.update()
        self.assertEqual(regulator.channels["poor"].success, .75)
        for _ in range(6):
            decision = regulator.select()
            self.assertEqual(decision.channel, "good")
            regulator.feedback(Outcome(decision.decision_id, True, 20, 0))

    def test_holdout_veto_and_reversal_damping(self):
        regulator = DualTimescaleRegulator(self.spine, {"a": Forecast(.5, 0, 0)}, 3)
        for outcomes, expected in [([False, False, True], .5), ([False]*3, .3), ([True]*3, .35)]:
            for success in outcomes:
                regulator.feedback(Outcome(regulator.select().decision_id, success, 0, 0))
            self.assertAlmostEqual(regulator.channels["a"].success, expected)
