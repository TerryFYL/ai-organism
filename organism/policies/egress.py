"""Fail-closed destination policy with payload-free audit records."""
import json
from collections.abc import Callable, Iterable

from organism.core.contracts import DataClassification as Level, Observation, PolicyResult
from organism.core.spine import OrganismSpine


class EgressPolicy:
    def __init__(self, spine: OrganismSpine, allowlist: Iterable[str],
                 trusted_local: Iterable[str] = (),
                 redaction_check: Callable[[str], bool] | None = None):
        self.spine = spine
        self.allowed = frozenset(allowlist)
        self.local = frozenset(trusted_local)
        self.check = redaction_check

    def evaluate(self, item: Observation, destination: str, *,
                 read_only: bool = False, external: bool = True) -> PolicyResult:
        """Read access does not change disclosure risk."""
        level = item.classification
        self.spine.guard(item.synthetic)
        if not isinstance(level, Level):
            reason = "unclassified"
        elif not destination or destination not in self.allowed:
            reason = "unknown destination"
        elif level in (Level.CONFIDENTIAL, Level.RESTRICTED) and (
                external is not False or destination not in self.local):
            reason = "sensitive disclosure"
        else:
            try:
                clean = self.check is not None and self.check(item.payload) is True
            except Exception:
                clean = False
            reason = "approved" if clean else "redaction required"
        record = json.dumps(dict(destination=destination, read_only=read_only,
                                 external=external, reason=reason,
                                 level=level.value if isinstance(level, Level) else None))
        self.spine.log("egress", Observation(record, Level.INTERNAL, item.synthetic))
        return PolicyResult(reason == "approved", reason)
