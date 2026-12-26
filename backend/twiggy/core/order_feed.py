from asyncio import AbstractEventLoop, Event, get_running_loop
from collections.abc import Iterator
from contextlib import contextmanager
from threading import Lock
from uuid import UUID


class OrderFeed:
    """Wakes a user's open connections when one of their orders changes.

    Waiting here instead of polling lets a serverless database go to sleep.
    """

    def __init__(self) -> None:
        self._listeners: dict[Event, tuple[UUID, AbstractEventLoop]] = {}
        self._lock = Lock()

    @property
    def listener_count(self) -> int:
        return len(self._listeners)

    @contextmanager
    def listen(self, user_id: UUID) -> Iterator[Event]:
        changed = Event()
        with self._lock:
            self._listeners[changed] = (user_id, get_running_loop())
        try:
            yield changed
        finally:
            with self._lock:
                del self._listeners[changed]

    def notify(self, user_id: UUID) -> None:
        """Safe to call from any thread."""
        with self._lock:
            for changed, (listener_id, loop) in self._listeners.items():
                if listener_id == user_id:
                    loop.call_soon_threadsafe(changed.set)
