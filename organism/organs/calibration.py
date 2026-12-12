"""Fast predicted utility and periodic, holdout-checked forecast correction."""
from dataclasses import dataclass
from statistics import fmean
from uuid import uuid4

from organism.core.contracts import Decision, Outcome
from organism.core.spine import OrganismSpine


@dataclass(frozen=True)
class Forecast:
    success: float
    latency_ms: float
    cost: float

    @property
    def score(self) -> float:
        return self.success - self.latency_ms / 10000 - self.cost


class DualTimescaleRegulator:
    """Online estimates are session-local. Reconcile only fresh completed samples."""

    def __init__(self, spine: OrganismSpine, channels: dict[str, Forecast], period: int = 6):
        if period < 3 or not channels:
            raise ValueError("need channels and at least three observations")
        self.spine = spine
        self.channels = dict(channels)
        self.period = period
        self._cursor: dict[str, int] = {}
        self._previous: dict[tuple[str, int], float] = {}

    def select(self, *, synthetic: bool = False) -> Decision:
        name = max(self.channels, key=lambda key: self.channels[key].score)
        model = self.channels[name]
        decision = Decision(uuid4().hex, name, model.success, model.latency_ms,
                            model.cost, synthetic)
        self.spine.predict(decision)
        return decision

    def feedback(self, outcome: Outcome) -> None:
        self.spine.reconcile(outcome)
        self.update()

    def update(self) -> None:
        """Every third completion is held out. Reject steps increasing validation loss."""
        for name, forecast in self.channels.items():
            with self.spine._transaction() as db:
                rows = db.execute("""
                    SELECT o.rowid,o.success,o.latency,o.cost,d.success,d.latency,d.cost
                    FROM outcomes o JOIN decisions d USING(decision_id)
                    WHERE d.channel=? AND o.rowid>? ORDER BY o.rowid
                """, (name, self._cursor.get(name, 0))).fetchall()
            if len(rows) < self.period:
                continue
            self._cursor[name] = rows[-1][0]
            values = [forecast.success, forecast.latency_ms, forecast.cost]
            for i, limit in enumerate((0.2, 100.0, 0.05)):
                residual = fmean(r[i+1] - r[i+4] for j, r in enumerate(rows) if j % 3 != 2)
                step = max(-limit, min(limit, residual * 0.5))
                if self._previous.get((name, i), 0) * step < 0:
                    step *= 0.25
                proposed = max(0.0, values[i] + step)
                if i == 0:
                    proposed = min(1.0, proposed)
                validation = [r[i+1] for r in rows[2::3]]
                if sum((y-proposed)**2 for y in validation) < sum(
                        (y-values[i])**2 for y in validation):
                    values[i] = proposed
                    self._previous[name, i] = step
            self.channels[name] = Forecast(*values)
