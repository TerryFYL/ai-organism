## Claim and evidence

What changed? Which observation would reverse your conclusion? Include the command, revision, seed range and results for benchmark changes.

- [ ] `python3 scripts/dag_check.py` exits 0.
- [ ] `python3 -m unittest discover -s tests -v` exits 0.
- [ ] `python3 scripts/sanitize_audit.py` exits 0 with zero findings.
- [ ] `protocol_sha256` is unchanged or this is an explicit versioned protocol PR with old and new digests, rationale and fresh A–E results.
- [ ] All fixtures and attachments are synthetic. I inspected media and metadata.
- [ ] I reported regressions, exclusions and tuning decisions.
