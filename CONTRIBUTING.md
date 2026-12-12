# Contributing

Start with a small, reproducible observation. For a result that contradicts a claim, use the [challenge](FALSIFICATION_CHALLENGE.md) and [issue form](.github/ISSUE_TEMPLATE/falsify_hypothesis.yml). Keep security reports private as described in [Security and privacy](SECURITY_AND_PRIVACY.md).

Use Python 3.11+, a local SQLite WAL filesystem and synthetic fixtures. No runtime packages or credentials are required. From the checkout root run the mock, then the gates.

```sh
python3 -m organism
python3 scripts/dag_check.py
python3 -m unittest discover -s tests -v
python3 scripts/sanitize_audit.py
```

Keep one behavior change per PR. Add a regression test that fails before the fix. Follow the [dependency boundaries](docs/ARCHITECTURE.md) and fill out the [PR checklist](.github/PULL_REQUEST_TEMPLATE.md).

The pinned digest includes runtime source, even edits unrelated to scoring. Any change to those inputs requires a versioned protocol proposal. Explain the difference, preserve the prior reference, supply both digests, update the pin transparently and rerun all five controllers on both seed counts. Keep results separated by version. Never change the hash function or bypass a failing assertion to retain an old leaderboard position.

Media generation is optional. On macOS, `python3 launch/render.py` rebuilds the silent MP4 from the bundled mesh and results using Pillow, NumPy, system fonts and FFmpeg with libx264. These tools are separate from the runtime. Regenerate the GIF and stills after video edits and check the [anatomy attribution](visualizer/ATTRIBUTION.md).
