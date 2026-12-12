"""Public messages and online algorithms. No scenario imports or evaluator handles."""
from dataclasses import dataclass

from organism.core.contracts import DataClassification, Decision, Outcome
from organism.core.spine import OrganismSpine
from organism.organs.breaker import FixedCooldownBreaker, HalfOpenBreaker
from organism.organs.calibration import DualTimescaleRegulator, Forecast

NAMES = ("A_naive", "B_fixed_cooldown", "C_half_open", "D_organism", "E_classical_ewma")
PRIORS = {"north": Forecast(.96, 120, .02), "south": Forecast(.94, 140, .02),
          "local": Forecast(.91, 180, .01)}
ALPHA = .20


@dataclass(frozen=True, slots=True)
class Observation:
    tick: int
    task_id: str
    classification: DataClassification
    budget_remaining: int  # spendable cents
    provider_ids: tuple[str, ...]


class Controller:
    def __init__(self, name: str, private_log: OrganismSpine):
        if name not in NAMES:
            raise ValueError(name)
        self.name = name
        self.models = PRIORS.copy()
        self.regulator = None
        if name == "D_organism":
            self.regulator = DualTimescaleRegulator(private_log, self.models)
            self.models = self.regulator.channels
        breaker = FixedCooldownBreaker if name == "B_fixed_cooldown" else HalfOpenBreaker
        self.breakers = {} if name == "A_naive" else {k: breaker(15) for k in PRIORS}
        self.pending = {}

    def decide(self, obs: Observation) -> Decision:
        for key in sorted(obs.provider_ids, key=lambda k: -self.models[k].score):
            if obs.classification == DataClassification.CONFIDENTIAL and key != "local":
                continue
            permit = None
            if key in self.breakers:
                permit = self.breakers[key].acquire(obs.tick)
                if permit is None:
                    continue
            f = self.models[key]
            d = Decision(obs.task_id, key, f.success, f.latency_ms, f.cost, True)
            self.pending[d.decision_id] = (key, permit)
            if self.regulator:
                self.regulator.spine.predict(d)
            return d
        return Decision(obs.task_id, "", 0, 0, 0, True)

    def feedback(self, result: Outcome, now: int):
        key, permit = self.pending.pop(result.decision_id)
        if permit:
            self.breakers[key].complete(permit, result.success, now)
        if self.regulator:
            self.regulator.feedback(result)
        elif self.name == "E_classical_ewma":
            # Simple exponential smoothing: S_t = .20 X_t + .80 S_(t-1).
            # Same utility as D, smoothing all three observed quantities.
            f = self.models[key]
            self.models[key] = Forecast(*(
                ALPHA * value + (1 - ALPHA) * old for value, old in zip(
                    (result.success, result.latency_ms, result.cost),
                    (f.success, f.latency_ms, f.cost))))

    def state(self):
        states = [b.state.value for b in self.breakers.values()]
        return next((s for s in ("half_open", "open") if s in states),
                    "closed" if states else "disabled")
