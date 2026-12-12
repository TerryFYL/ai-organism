"""Run one offline synthetic task in a temporary ledger."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .adapters.base import MockAdapter
from .core.contracts import DataClassification, Observation
from .core.spine import OrganismSpine
from .organs.calibration import DualTimescaleRegulator, Forecast
from .organs.router import OrganismRouter
from .policies.egress import EgressPolicy


def main() -> None:
    with TemporaryDirectory(dir=".") as directory, OrganismSpine(
            Path(directory) / "demo.db", synthetic_only=True) as spine:
        router = OrganismRouter(spine)
        item = Observation("offline demo", DataClassification.PUBLIC, True)
        gate = EgressPolicy(spine, ["mock"], ["mock"], lambda text: text == "offline demo")
        task = router.align_confirm(router.align_open(item, "mock"))
        regulator = DualTimescaleRegulator(spine, {"mock": Forecast(1, 10, 0)})
        result = router.execute(task, MockAdapter(), regulator.select(synthetic=True), gate.evaluate)
        print(json.dumps({"success": result.success, "audit_events": len(spine.events())}))


if __name__ == "__main__":
    main()
