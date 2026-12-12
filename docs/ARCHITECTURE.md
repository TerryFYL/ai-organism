# Architecture · where a prediction becomes accountable

The central contract is a decision ID. Persist the forecast before execution. Join exactly one outcome to that ID. A later correction can then be tested against what the controller actually predicted.

## L0–L5 responsibilities

These layers describe ownership. The [static import check](../organism/guard.py) enforces package boundaries and checks cycles. It cannot verify runtime wiring.

| Layer | Responsibility | Boundary |
|---|---|---|
| L0 · Host | Local files, SQLite WAL, clocks and process permissions | The operator controls storage and privileged actions. |
| L1 · Spine | [Contracts](../organism/core/contracts.py), [transactions](../organism/core/spine.py) and [events](../organism/core/bus.py) | Core owns database writes. The bounded FIFO is in memory. Publication leaves a durable receipt. |
| L2 · Policy | [Egress and approval](../organism/policies/) | Check payloads and destinations. Spend, authentication, deletion, publishing and network changes require explicit approval. |
| L3 · Regulation | [Quota](../organism/organs/quota.py), [breaker](../organism/organs/breaker.py), [calibration](../organism/organs/calibration.py), [memory](../organism/organs/hippocampus.py) and [health](../organism/organs/doctor.py) | Each component uses core contracts and owns its local state. |
| L4 · Coordination | [V4 alignment and review](../organism/organs/router.py), [provider templates](../organism/adapters/base.py) | The application supplies policy callbacks, trusted family identities and transports. |
| L5 · Workloads | [Synthetic trials](../benchmarks/README.md), [results](../results/full_summary.md) and [cockpit](../visualizer/index.html) | Keep application databases and confidential content physically separate from reusable code and public fixtures. |

Core imports no organ. Organs cannot import peer organs. Policies and adapters depend on core and their own package. Compose them at the application boundary. The [sample configuration](../config/organism.example.yaml) accepts JSON-compatible YAML with whole-line comments. The six provider templates raise an exception until a transport is supplied.

## One routed request

1. Call `align_open` and confirm the token with `align_confirm`. Validate the payload and proposed destination. Use `EgressPolicy.evaluate` with a real redaction validator and apply `SovereignGate` before privileged operations.
2. Select a forecast, obtain a breaker permit and reserve a conservative maximum before paid dispatch. Complete every admitted permit using a consistent monotonic clock. Release unused holds. An over-cap settlement leaves a hold for reconciliation.
3. The router commits a claim before invoking the adapter. It records the outcome. Call `update()` afterwards. Use `feedback()` only for outcomes collected outside the router. Forecasts, alignment tokens and review sessions are session-local.
4. Submit an anonymized artifact. Give a different model family only the blind submission. The caller supplies the verdict and identity. A failed review allows one revision with a fresh prediction.

## The two experiments

**Recovery.** B reopens after 15 ticks. C, D and E admit increasing probe widths of one, two and three. Count calls made into outages and check how many tasks were left unserved.

**Calibration.** D ranks providers by predicted success minus latency and price penalties. After enough outcomes per channel (six by default), it reserves every third observation for validation. Bounded corrections shrink on sign reversal and must improve held-out loss. E smooths each observed completion with α = 0.20. Both face the same five-task feedback delay.

The [evaluator](../benchmarks/longevity_sim.py) drives controller decisions directly. It exercises policy, quota, recovery and forecasting. Router reviews, memory publication, health checks and live providers are outside the measured comparison.

## Independent state transitions

Memory ingestion uses source ID plus content digest. Promotion needs evidence. Stage, verify and activate a snapshot in order. Supply consistent logical ticks for decay. The doctor distinguishes liveness from readiness without a model call. Restart authorization needs repeated liveness failures and approval. Quarantine previews by default. A real move requires the same filesystem.
