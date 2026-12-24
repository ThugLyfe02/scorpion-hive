"""Per-database, process-local FIFO admission. SQLite remains the writer authority."""
from collections import deque
from contextlib import contextmanager
from pathlib import Path
import sqlite3
import threading
import time
from weakref import WeakValueDictionary


class Admission:
    def __init__(self, maximum=3, backlog=128):
        if not 1 <= maximum <= 4 or not 1 <= backlog <= 1024:
            raise ValueError('admission bounds')
        self.limit = self.maximum = maximum
        self.backlog = backlog
        self.condition = threading.RLock()
        self.queue = deque()
        self.active = self.rejected = self.healthy = self.adjustments = 0

    def _wake(self):
        if self.queue and self.active < self.limit:
            self.queue[0].notify()

    def observe(self, wait, busy=False):
        with self.condition:
            previous = self.limit
            if busy or wait >= .008:
                self.limit = max(1, self.limit // 2)
                self.healthy = 0
            elif wait <= .001:
                self.healthy += 1
                if self.healthy >= 32:
                    self.limit = min(self.maximum, self.limit + 1)
                    self.healthy = 0
            else:
                self.healthy = 0
            if previous != self.limit:
                self.adjustments += 1
                self._wake()

    @contextmanager
    def slot(self, timeout=5):
        deadline = time.monotonic() + timeout
        ticket = threading.Condition(self.condition)
        with self.condition:
            if len(self.queue) >= self.backlog:
                self.rejected += 1
                raise sqlite3.OperationalError('writer queue full')
            self.queue.append(ticket)
            try:
                while self.queue[0] is not ticket or self.active >= self.limit:
                    left = deadline - time.monotonic()
                    if left <= 0:
                        self.rejected += 1
                        raise sqlite3.OperationalError('writer admission timeout')
                    ticket.wait(left)
            finally:
                self.queue.remove(ticket)
                if self.queue:
                    self.queue[0].notify()
            self.active += 1
        try:
            yield max(0., deadline - time.monotonic())
        finally:
            with self.condition:
                self.active -= 1
                self._wake()

    def metrics(self):
        with self.condition:
            return dict(limit=self.limit, active=self.active, queued=len(self.queue),
                        rejected=self.rejected, adjustments=self.adjustments)


_registry = WeakValueDictionary()
_lock = threading.Lock()


def for_path(path):
    key = str(Path(path).resolve())
    with _lock:
        gate = _registry.get(key)
        if gate is None:
            gate = Admission(maximum=1)
            _registry[key] = gate
        return gate
