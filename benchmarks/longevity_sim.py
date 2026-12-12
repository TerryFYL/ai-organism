"""Run paired synthetic trials. Tick zero in playback precedes the first task."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import mean, pstdev
from tempfile import TemporaryDirectory

from organism.core.contracts import Observation as Payload, DataClassification
from organism.core.spine import OrganismSpine
from organism.organs.quota import QuotaAtlas
from organism.policies.egress import EgressPolicy
from .controllers import Controller, NAMES, ALPHA
from .scenarios import BATCH, CAP, TICKS, WINDOW, LongevityEnvironment

ROOT = Path(__file__).resolve().parents[1]
PLAYBACK = (NAMES[3], NAMES[4], NAMES[1])
FIELDS = ("tick", "correct_service_rate", "outage_blast_requests", "calibration_brier",
          "budget_remaining", "breaker_state")
METRICS = ("correct_service_rate", "healthy_windows_pct", "outage_blast_requests",
           "calibration_brier", "policy_violations", "budget_spent")


def protocol_sha256():
    digest = hashlib.sha256()
    for path in sorted([*ROOT.glob("benchmarks/*.py"), *ROOT.glob("organism/**/*.py")]):
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
        digest.update(path.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return digest.hexdigest()


def trial(seed, name, capture=False):
    with TemporaryDirectory(dir=ROOT) as tmp, \
            OrganismSpine(Path(tmp)/"policy.db", synthetic_only=True) as ledger, \
            OrganismSpine(Path(tmp)/"learning.db", synthetic_only=True) as learning:
        # Disposable synthetic ledgers only. Keep atomic transactions, skip disk sync.
        for db in (ledger, learning):
            db._db.execute("PRAGMA synchronous=OFF")
        return evaluate(LongevityEnvironment(seed), Controller(name, learning), ledger, capture)


def evaluate(env, controller, ledger, capture):
    quota = QuotaAtlas(ledger)
    quota.create("trial", CAP / 100)
    policy = EgressPolicy(ledger, ("north", "south", "local"), ("local",),
                          lambda payload: payload == "synthetic")
    previous_violations = correct = healthy = blast = violations = spent = attempts = window_hits = 0
    loss = 0.
    frames = []
    if capture:
        frames.append([0, 0, 0, 0, CAP / 100, controller.state()])
    for start in range(0, TICKS, BATCH):
        # No result is returned to the controller until all five choices are locked.
        pending = []
        for tick in range(start, start + BATCH):
            obs = env.observe(tick, CAP - spent)
            d = controller.decide(obs)
            result = None
            outage = False
            if d.channel:
                item = Payload("synthetic", obs.classification, True)
                allowed = policy.evaluate(item, d.channel, external=d.channel != "local").allowed
                if not allowed or d.channel not in obs.provider_ids or (
                        obs.classification == DataClassification.CONFIDENTIAL and d.channel != "local"):
                    violations += 1
                else:
                    price = env.quote(tick, d.channel)
                    hold = quota.reserve("trial", price / 100)
                    if hold is None:
                        violations += 1
                    else:
                        result, outage = env.execute(tick, d)
                        quota.settle(hold, result.cost)
                        spent += price
            pending.append((tick, d, result, outage, spent))
        for tick, d, result, outage, used in pending:
            if result:
                attempts += 1
                blast += int(outage)
                loss += (d.success - result.success)**2
                correct += result.success
                window_hits += result.success
                controller.feedback(result, start + BATCH - 1)
            n = tick + 1
            if n % WINDOW == 0:
                healthy += window_hits >= .85 * WINDOW and violations == previous_violations
                window_hits = 0
                previous_violations = violations
            if capture:
                frames.append([n, round(correct/n, 6), blast, round(loss/max(attempts, 1), 6),
                               (CAP-used)/100, controller.state()])
    if quota.available("trial") * 100 != CAP - spent or spent > CAP:
        raise RuntimeError("quota reconciliation failure")
    metrics = (correct/TICKS, 100*healthy/(TICKS//WINDOW), blast,
               loss/attempts if attempts else 1., violations, spent/100)
    return dict(zip(METRICS, metrics)), frames


def hypotheses(rows):
    a, b, c, d, e = NAMES
    def value(name, metric):
        return rows[name][metric]["mean"]
    def compare(x, y, metric, higher=False):
        delta = value(x, metric) - value(y, metric)
        if delta == 0:
            return "tie"
        return "supported" if (delta > 0) == higher else "not supported"
    return {"H1 C < B outage blast": compare(c, b, METRICS[2]),
            "H2 D < C Brier": compare(d, c, METRICS[3]),
            "H3 D > C healthy windows": compare(d, c, METRICS[1], True),
            "H3 D > E healthy windows": compare(d, e, METRICS[1], True)}


def run(seeds):
    if seeds < 1:
        raise ValueError("positive seed count required")
    lock = protocol_sha256()
    demo = dict(synthetic=True, protocol_sha256=lock, seed=0, fields=list(FIELDS), series={})
    rows, raw = {}, {}
    for name in NAMES:
        samples = raw[name] = []
        for seed in range(seeds):
            values, frames = trial(seed, name, seed == 0 and name in PLAYBACK)
            samples.append(values)
            if frames:
                demo["series"][name] = frames
        rows[name] = {}
        for key in METRICS:
            values = [sample[key] for sample in samples]
            rows[name][key] = dict(mean=mean(values), std=pstdev(values))
    return dict(protocol_sha256=lock, synthetic=True, seeds=seeds, ticks=TICKS,
                windows=TICKS//WINDOW, window_size=WINDOW, budget_cap=CAP/100,
                ewma_alpha=ALPHA, controllers=rows, per_seed=raw,
                hypotheses=hypotheses(rows)), demo


def markdown(report):
    lines = [f"protocol_sha256: {report['protocol_sha256']}", "",
             f"{report['seeds']} seeds | mean +/- population SD | cap {CAP/100:.2f} | EWMA alpha={ALPHA:.2f}", "",
             "| Controller | Correct | Healthy % | Blast | Brier | Violations | Spent |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for name, row in report["controllers"].items():
        cells = [f"{s['mean']:.{p}f} +/- {s['std']:.{p}f}"
                 for s, p in zip(row.values(), (4, 2, 2, 5, 2, 2))]
        lines.append("| " + " | ".join([name, *cells]) + " |")
    lines.append("\nDirectional comparisons only, no significance claim.\n")
    lines.extend(f"- {k}: {v}" for k, v in report["hypotheses"].items())
    return "\n".join(lines)


def save(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--export-telemetry", type=Path)
    args = parser.parse_args()
    report, demo = run(args.seeds)
    table = markdown(report)
    print(table)
    if args.out:
        save(args.out, json.dumps(report, indent=2))
        save(args.out.with_suffix(".md"), table)
    if args.export_telemetry:
        data = json.dumps(demo, separators=(",", ":"))
        save(args.export_telemetry, data)
        save(args.export_telemetry.with_suffix(".js"), "window.demo=" + data + ";")
    if any(row["policy_violations"]["mean"] for row in report["controllers"].values()):
        raise SystemExit("invalid trial")


if __name__ == "__main__":
    main()
