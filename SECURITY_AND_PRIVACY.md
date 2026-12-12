# Security and privacy

Use synthetic data only. This research prototype has no clinical validation. Never submit patient data, account identifiers, credentials, home paths, raw logs or real prompts.

## Trust boundaries

- SQLite, its WAL, staged snapshots and telemetry are unencrypted. Keep one database per data mode, outside public checkouts, with local access controls. A caller-supplied synthetic flag cannot prove provenance.
- The mock runs locally. Provider templates have no transport. Treat configuration and command overrides as trusted operator inputs. Validate actual content, destination, channel locality and reviewer family independently. A blind envelope cannot remove identifying details inside an artifact.
- Wire egress validation before dispatch and require explicit approval for each privileged operation. Reconcile outstanding holds before retries. A committed execution claim alone cannot prove a remote service completed work.
- Local file playback uses the bundled mesh and data. HTTP playback can contact a third-party CDN for Three.js. Remote README badges also generate requests when displayed. Use local cockpit files for offline work.

## Before sharing

Run `python3 scripts/sanitize_audit.py` from the checkout. It checks working files including ignored and untracked text. Findings identify a category and location without quoting the matched value. Unreadable input and symlinks fail the check. Review media, metadata, archives, staged differences and commit history separately. Pattern checks can miss disguised identifiers and unfamiliar token formats.

## Reporting

If a secret escapes, revoke or rotate it immediately and limit further distribution. Use GitHub private vulnerability reporting if available, or request a private channel from the maintainer without disclosing the issue publicly. Supply a synthetic reproducer, affected version, impact and mitigation. Never attach the original sensitive material.
