# Break the AI Organism hypothesis

**Can you get E's forecast error without giving up B's coverage?** Another useful result would be a short outage where cautious probing costs more healthy windows than it saves.

## Reproduce first

Run `python3 -m benchmarks.longevity_sim --seeds 30 --out results/reproduction.json` from the root. Compare the entire output with [the reference](results/full_summary.json). Use seeds 0–29 and report every seed, including failures. The [three-seed check](results/latest_summary.json) is a smoke test. It reverses the D vs C healthy-window ordering.

`protocol_sha256` = `d90b5bd54e461f7977900271974f23c37b1727e183e755bc365d6ab75dd79989`

The digest covers relative paths and LF-normalized Python source in `benchmarks/*.py` and `organism/**/*.py`. It cannot authenticate a score. Supply runnable code and an exact command for independent replay.

## Leaderboard · v0.1.0

30-seed means. Each row represents 30,000 tasks. Bold marks the best value in each performance column.

| Entry | Correct ↑ | Healthy ↑ | Blast ↓ | Brier ↓ | Violations | Spend |
|---|---:|---:|---:|---:|---:|---:|
| A_naive | 65.79% | 45.20% | 170.47 | 0.28123 | 0 | 20.00 |
| B_fixed_cooldown | **75.32%** | **50.13%** | 45.57 | 0.14496 | 0 | 17.11 |
| C_half_open | 67.83% | 37.00% | 26.10 | 0.12523 | 0 | 14.63 |
| D_organism | 69.25% | 36.73% | 23.27 | 0.11770 | 0 | 13.56 |
| E_classical_ewma | 67.84% | 32.33% | **20.17** | **0.10719** | 0 | 13.46 |

## Choose a track

1. **Counterexample.** State the direction you expect before running. Change one scenario variable, such as outage duration. Publish the minimal diff, new digest, exact schedule and paired A–E rerun. Keep this in a separate versioned table. One reversal challenges generalization while the original run stays on record.
2. **Beat E.** Put the candidate and runner outside both hashed packages. Pass the candidate directly to [evaluate](benchmarks/longevity_sim.py) using the same fresh environment and synthetic ledger setup as `trial`. Implement `decide` and `feedback` like [the reference controllers](benchmarks/controllers.py). Use only current observations and released feedback. No seed access, future outcomes, monkey patches, scoring changes or test-seed tuning. Disclose training data and tuning runs. Rerun stock E unchanged. Compare unrounded means from JSON. A Brier win requires lower Brier with at least E's correct service. For a joint win also match or reduce E's blast and match or improve its healthy windows. Report all trade-offs, including spend.
3. **Challenge a direction.** H1 fails if C blast ≥ B blast. H2 fails if D Brier ≥ C Brier. Test H3 separately against C and E. A tie fails the strict improvement claim. D already trails C at 30 seeds. Explain which assumption your example exposes.

Every valid run respects five-task batches, the 20.00 cap, local-only confidential work and zero violations. Keep the [metric denominators](benchmarks/README.md) fixed. A mismatch on unchanged inputs is a reproduction issue. Report it even if it disqualifies a score.

## Submit

Choose **Break the AI Organism Hypothesis** under New issue. Include the [form fields](.github/ISSUE_TEMPLATE/falsify_hypothesis.yml), synthetic per-seed JSON, means and population SD, source revision and reproduction command. Avoid personal paths and private logs. Entries stay provisional until another person reproduces them. [Contribution rules](CONTRIBUTING.md)
