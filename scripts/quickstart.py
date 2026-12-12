"""Replay the published three-seed sample in parallel and verify every metric."""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from statistics import mean, pstdev

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from benchmarks.longevity_sim import NAMES, PLAYBACK, hypotheses, markdown, protocol_sha256, trial


def replay(pair):
    seed, name = pair
    values, _ = trial(seed, name, seed == 0 and name in PLAYBACK)
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=3, choices=[3])
    args = parser.parse_args()
    reference = json.loads((ROOT / "results/latest_summary.json").read_text())
    if reference["protocol_sha256"] != protocol_sha256() or reference["seeds"] != args.seeds:
        raise SystemExit("Reference protocol or seed count changed")
    pairs = list(product(range(args.seeds), NAMES))
    samples = {name: [] for name in NAMES}
    with ProcessPoolExecutor(max_workers=len(pairs)) as pool:
        for (seed, name), values in zip(pairs, pool.map(replay, pairs)):
            if values != reference["per_seed"][name][seed] or values["policy_violations"]:
                raise SystemExit(f"Mismatch for {name} at seed {seed}: {values}")
            samples[name].append(values)
    rows = {}
    for name, trials in samples.items():
        rows[name] = {}
        for metric in trials[0]:
            values = [trial_metrics[metric] for trial_metrics in trials]
            rows[name][metric] = dict(mean=mean(values), std=pstdev(values))
    if rows != reference["controllers"] or hypotheses(rows) != reference["hypotheses"]:
        raise SystemExit("Published aggregate mismatch")
    print("All 15 trials and aggregates matched the published sample.")
    print(markdown(reference))


if __name__ == "__main__":
    main()
