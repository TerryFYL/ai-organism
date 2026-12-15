<p align="center"><img src="assets/logo.svg" width="800" alt="AI Organism · a pulse inside Vitruvian geometry"></p>

# AI Organism

**How long can an AI agent stay correct?**

https://github.com/user-attachments/assets/c1b51b66-cdfa-4836-ab0d-4011711a9255

**Two AI Agents. One Human Clipboard.** · 2:07 · English captions · [Download 1080p](https://media.githubusercontent.com/media/TerryFYL/ai-organism/3f2e23cb2877324511c24868a53109f40ae9904c/assets/X-B.mp4)

![Author: Peking University Medicine Postdoc](https://img.shields.io/badge/Author-Peking%20University%20Medicine%20Postdoc-871C36?labelColor=AD792C)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-D9B574?labelColor=121B26)](LICENSE)
![Python: 3.11+ | 0 Runtime Deps](https://img.shields.io/badge/Python-3.11%2B%20%7C%200%20Runtime%20Deps-53DACD?labelColor=121B26)
[![Protocol: SHA-256 Locked](https://img.shields.io/badge/Protocol-SHA--256%20Locked-53DACD?labelColor=121B26)](benchmarks/README.md)

> 1. *Independent personal open-source research by a Peking University Medicine Postdoc.*
> 2. *Views and code are strictly personal and do not represent Peking University or Peking University Health Science Center.*
> 3. *This software is NOT a medical device.*

## Why this repo is different

**Our controller lost.** In v0.1, classical EWMA made better forecasts (Brier **0.1072** vs **0.1177**). Fixed cooldown served more tasks correctly (**75.32%** vs **69.25%**).

A cherry-picked agent demo could have hidden both losses. We started with a question from physiology. *Can homeostasis, immune boundaries and regulation on two timescales keep a personal AI agent useful for longer?*

We killed **7 of our own 9 biological metaphors** as empty rebranding. Two mechanisms earned a test. We gave five controllers the same outages, budgets and potential outcomes, then published every seed. The simplest way to challenge our story is to change how long an outage lasts.

![38-second experiment preview with the mesh, two mechanisms and five-controller comparison](assets/demo_preview.gif)

## 30-second quickstart

Use Python 3.11+ and a local filesystem with SQLite WAL support. The parallel three-seed replay took under 3 seconds in local tests with 18 logical CPUs. Timing depends on hardware.

```sh
git clone https://github.com/TerryFYL/ai-organism
cd ai-organism
python3 scripts/quickstart.py --seeds 3
```

On macOS, run `open visualizer/index.html`. On Linux or Windows, run `python3 -m http.server 8000 --bind 127.0.0.1` from the repository root and open [the cockpit](http://127.0.0.1:8000/visualizer/index.html). On Windows, use `py` if `python3` is unavailable.

Drag the 3D figure, pin a node and scrub through an outage. The bundled replay shows **seed 0** for B, D and E. Quickstart reruns all 15 trials, checks every metric against the published sample and leaves the replay untouched. For a serial run use `python3 -m benchmarks.longevity_sim --seeds 3`. [Regenerate telemetry](benchmarks/README.md) · [Mesh credit](visualizer/ATTRIBUTION.md)

## 150,000 synthetic task evaluations

30 paired seeds × 1,000 tasks × 5 controllers. Each controller gets a budget of 20.00 per seed. E uses an exponentially weighted moving average (EWMA) with α = 0.20 and the same probe schedule as D.

| Controller | Correct service ↑ | Healthy windows ↑ | Outage calls ↓ | Brier ↓ | Violations | Spent |
|---|---:|---:|---:|---:|---:|---:|
| A_naive | 65.79% | 45.20% | 170.47 | 0.28123 | 0 | 20.00 |
| B_fixed_cooldown | **75.32%** | **50.13%** | 45.57 | 0.14496 | 0 | 17.11 |
| C_half_open | 67.83% | 37.00% | 26.10 | 0.12523 | 0 | 14.63 |
| D_organism | 69.25% | 36.73% | 23.27 | 0.11770 | 0 | 13.56 |
| E_classical_ewma | 67.84% | 32.33% | **20.17** | **0.10719** | 0 | 13.46 |

- **H1 held.** Half-open probing cut outage calls by **42.7%** against fixed cooldown (C vs B).
- **H2 held against C.** D improved Brier from 0.12523 to 0.11770. E beat D on both Brier and outage calls.
- **H3 split.** D beat E on healthy windows and lost to C and B. With [only three seeds](results/latest_summary.md), D edged out C **34.67% to 34.00%**. That lead disappeared at 30.

Correct service counts all tasks, including abstentions. A healthy window needs 17 of 20 successes and zero violations. Brier measures squared probability error on executed calls only. A controller can improve its score by avoiding hard calls. Read coverage alongside Brier.

These are seed means under one synthetic schedule. The experiment establishes neither statistical significance nor real-world agent lifespan. [Population SD](results/full_summary.md) · [Per-seed JSON](results/full_summary.json) · [Protocol](benchmarks/README.md)

`protocol_sha256` · `d90b5bd54e461f7977900271974f23c37b1727e183e755bc365d6ab75dd79989`

## Architecture

| Component | What it does |
|---|---|
| [Single-writer SQLite spine](organism/core/spine.py) | Owns writes, predictions, outcomes and audit records. |
| [Detachable egress & sovereign policy shell](organism/policies/) | Checks destinations and requires explicit approval for privileged actions when wired in. |
| [Atomic quota ledger](organism/organs/quota.py) | Reserves funds before dispatch, then settles or releases each hold. |
| [Half-open breaker](organism/organs/breaker.py) | Limits recovery traffic while a provider proves it can serve again. |
| [Dual-timescale regulator](organism/organs/calibration.py) | Routes immediately and periodically checks forecast corrections on held-out outcomes. |
| [Multi-CLI V4 alignment & cross-family blind-review router](organism/organs/router.py) | Confirms a task, claims execution and separates producer and reviewer families. |
| [Idempotent hippocampus](organism/organs/hippocampus.py) | Deduplicates by source and digest, then stages verified memories. |
| [0-token doctor](organism/organs/doctor.py) | Checks liveness and readiness locally. Quarantine defaults to preview. |
| [Provider adapter templates](organism/adapters/base.py) | One working mock and six inert transport templates. |

[Layer map and integration sequence](docs/ARCHITECTURE.md) · [Security and privacy](SECURITY_AND_PRIVACY.md)

## Five hard boundaries for biological metaphors

| Analogy | Software boundary |
|---|---|
| Blood-brain barrier | An explicit policy must inspect the actual payload and destination. |
| Metabolism | A reservation can enforce a local cap. A provider can still overcharge. |
| Immune tolerance | A live process can be unready. A failed probe cannot authorize deletion. |
| Memory consolidation | Repetition cannot promote a claim. Promotion requires evidence. |
| Homeostasis | A stable error rate can hide abstentions. Count every offered task. |

## We built a hypothesis you can run. Now try to break it.

[Take the falsification challenge](FALSIFICATION_CHALLENGE.md) · [Issue form](.github/ISSUE_TEMPLATE/falsify_hypothesis.yml) · [PR rules](CONTRIBUTING.md) · [Apache-2.0](LICENSE)
