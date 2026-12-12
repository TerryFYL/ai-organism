"""Explicit approval for each privileged operation."""
from collections.abc import Callable
from enum import StrEnum

from organism.core.contracts import PolicyResult


class Breakpoint(StrEnum):
    SPEND = "payment/spend"
    AUTH = "auth/oauth"
    DELETE = "destructive deletion"
    SEND = "external publish/send"
    NETWORK = "network/proxy mutation"


class SovereignGate:
    def __init__(self, approve: Callable[[Breakpoint, str], bool] | None = None):
        self.approve = approve

    def evaluate(self, action: Breakpoint, detail: str) -> PolicyResult:
        if isinstance(action, Breakpoint) and detail.strip() and self.approve:
            if self.approve(action, detail) is True:
                return PolicyResult(True, "approved")
        return PolicyResult(False, "explicit approval required")
