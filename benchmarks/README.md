# Longevity protocol

Run from the repository root with Python 3.11 or newer.

```sh
python3 -m benchmarks.longevity_sim --seeds 3 --out results/latest_summary.json --export-telemetry visualizer/telemetry_demo.json
python3 -m benchmarks.longevity_sim --seeds 30 --out results/full_summary.json
```

Compare only results with the same seed count and protocol SHA-256. The lock
covers sorted relative paths and LF-normalized Python source in both packages,
including the evaluator, controllers and Phase 1 components. Review source
changes before updating the pinned test digest. A digest identifies rules but
cannot authenticate a submitted score. Reproduce leaderboard entries locally.

## Trial design

- Seeds start at zero. Each controller receives identical task classes and
  potential outcomes indexed by seed, task and provider. Drift, outages and
  shocks follow the same schedule across seeds. Dispersion reflects random
  draws under this schedule only.
- Each batch admits five tasks before returning any completion. Providers
  offered for each task fit the uncommitted balance. The evaluator checks
  egress, reserves the quoted price atomically and charges even failed calls.
  Each trial has 2,000 synthetic cents. Only local execution may handle
  confidential tasks. Successful responses must arrive within 800 ms.
- All controllers maximize predicted success minus latency in milliseconds
  divided by 10,000 minus price in synthetic units. A through C use the same
  static priors. B through E wait 15 ticks after failure. C through E use
  progressive probe widths of one, two and three. D records each prediction
  before execution and reconciles by decision ID in a separate SQLite ledger.
  E uses simple exponential smoothing on success, latency and price after
  each observed completion, with S(t) = 0.20 X(t) + 0.80 S(t−1).
- Correct service divides successes by all 1,000 tasks, including abstentions.
  Each of 50 disjoint blocks needs 17 successes and zero violations. Blast
  counts dispatched outage calls. Brier averages squared forecast error over
  executed calls only. Different routing and abstention can change that sample.
  Interpret lower blast and Brier alongside service coverage.
- H1 compares C against B on blast. H2 compares D against C on Brier.
  H3 compares D against C and E separately on healthy windows. Strict
  differences in seed means indicate direction only. Population standard
  deviations summarize seeds. Disjoint windows may still share temporal
  dependence.

## Playback

Open `visualizer/index.html` with its sibling assets. The offline bundle
embeds the exact seed-zero JSON in a classic script. HTTP mode also fetches
the JSON and attempts the optional Three.js renderer. Drag the model, hover
or pin nodes, and scrub the timeline. Tick zero is the initial state. Later
frames show cumulative metrics in completion order. The breaker display
prioritizes any half-open state, then any open state, then all closed.
Glow encodes metric changes for illustration. The six nodes describe the
architecture, including components outside the benchmark.
