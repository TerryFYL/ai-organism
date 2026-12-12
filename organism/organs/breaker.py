"""Generation-scoped permits discard stale completions after a trip."""
from enum import StrEnum
from threading import Lock


class State(StrEnum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class HalfOpenBreaker:
    def __init__(self, cooldown: float, max_probes: int = 3):
        if cooldown <= 0 or max_probes < 1:
            raise ValueError("invalid recovery settings")
        self.cooldown = cooldown
        self.max_probes = max_probes
        self.state = State.CLOSED
        self._retry = 0.0
        self._width = 1
        self._issued = 0
        self._pending: set[object] = set()
        self._lock = Lock()

    def _recover(self) -> None:
        self.state = State.HALF_OPEN
        self._width = 1
        self._issued = 0

    def acquire(self, now: float) -> object | None:
        """Return a one-use permit or reject without queuing."""
        with self._lock:
            if self.state == State.OPEN:
                if now < self._retry:
                    return None
                self._recover()
            if self.state == State.HALF_OPEN:
                if self._issued >= self._width:
                    return None
                self._issued += 1
            permit = object()
            self._pending.add(permit)
            return permit

    def complete(self, permit: object, success: bool, now: float) -> None:
        with self._lock:
            if permit not in self._pending:
                return
            self._pending.remove(permit)
            if not success:
                self._pending.clear()
                self._retry = now + self.cooldown
                self.state = State.OPEN
            elif self.state == State.HALF_OPEN and not self._pending:
                if self._issued < self._width:
                    return
                if self._width < self.max_probes:
                    self._width += 1
                    self._issued = 0
                else:
                    self.state = State.CLOSED


class FixedCooldownBreaker(HalfOpenBreaker):
    """Baseline restores unrestricted traffic immediately after cooldown."""

    def _recover(self) -> None:
        self.state = State.CLOSED
