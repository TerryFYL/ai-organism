"""Bounded FIFO with explicit dispatch and durable publication receipts."""
from collections import defaultdict, deque
from collections.abc import Callable
from queue import Full
from threading import Lock

from .contracts import Observation
from .spine import OrganismSpine


class EventBus:
    def __init__(self, spine: OrganismSpine, capacity: int = 256):
        if capacity < 1:
            raise ValueError("invalid capacity")
        self.spine = spine
        self.capacity = capacity
        self._queue: deque[tuple[str, Observation]] = deque()
        self._listeners: dict[str, list[Callable[[Observation], None]]] = defaultdict(list)
        self._lock = Lock()

    def subscribe(self, topic: str, listener: Callable[[Observation], None]) -> None:
        with self._lock:
            self._listeners[topic].append(listener)

    def publish(self, topic: str, event: Observation) -> None:
        with self._lock:
            if len(self._queue) >= self.capacity:
                raise Full
            self.spine.log(topic, event)
            self._queue.append((topic, event))

    def dispatch(self) -> bool:
        """Consume one message. Subscriber exceptions propagate to the caller."""
        with self._lock:
            if not self._queue:
                return False
            topic, event = self._queue.popleft()
            listeners = tuple(self._listeners[topic])
        for listener in listeners:
            listener(event)
        return True
