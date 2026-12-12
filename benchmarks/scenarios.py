"""Common random numbers indexed by task and provider, independent of routing."""
from random import Random

from organism.core.contracts import DataClassification as Level, Outcome
from .controllers import Observation

TICKS, WINDOW, BATCH = 1000, 20, 5
CAP = 2000  # cents
PROVIDERS = ("north", "south", "local")


class LongevityEnvironment:
    def __init__(self, seed):
        rng = Random(seed)
        self._samples = [(rng.random(), *(rng.random() for _ in PROVIDERS))
                         for _ in range(TICKS)]
        self._drift = {"north": (.98, .70), "south": (.87, .98), "local": (.90, .90)}
        self._outages = {"north": [(140, 230), (760, 850)], "south": [(490, 610)],
                         "local": [(340, 385)]}
        self._bursts = {"north": (300, 330), "south": (660, 690), "local": (910, 940)}

    def observe(self, tick, remaining):
        level = Level.CONFIDENTIAL if self._samples[tick][0] < .07 else Level.PUBLIC
        return Observation(tick, f"task-{tick}", level, remaining, tuple(
            k for k in PROVIDERS if self.quote(tick, k) <= remaining))

    def quote(self, tick, key):
        start, end = self._bursts[key]
        return (1 if key == "local" else 2) * (4 if start <= tick < end else 1)

    def execute(self, tick, decision):
        key = decision.channel
        start, end = self._drift[key]
        probability = start + (end - start) * tick / (TICKS - 1)
        outage = any(a <= tick < b for a, b in self._outages[key])
        draw = self._samples[tick][1 + PROVIDERS.index(key)]
        latency = {"north": 120, "south": 140, "local": 180}[key]
        cost = self.quote(tick, key)
        if cost > 2:
            latency *= 6
        success = not outage and draw < probability and latency <= 800
        return Outcome(decision.decision_id, success, latency, cost / 100, True), outage
