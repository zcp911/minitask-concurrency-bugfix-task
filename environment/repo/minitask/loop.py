"""The minitask event loop: ready queue, timers, futures and a thread-pool bridge."""

import heapq
import threading
import time
from collections import deque

from .futures import Future


class Handle:
    """A scheduled callback returned by call_soon / call_later."""

    __slots__ = ("_loop", "_fn", "_args", "_cancelled")

    def __init__(self, loop, fn, args):
        self._loop = loop
        self._fn = fn
        self._args = args
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def cancelled(self):
        return self._cancelled

    def _run(self):
        self._fn(*self._args)


class Loop:
    """Single-threaded event loop.

    Callbacks registered with call_soon run in FIFO order, one batch at a time:
    a callback that calls call_soon queues its callback for the *next* batch.
    Timers fire in deadline order (ties keep registration order).
    """

    def __init__(self):
        self._ready = deque()
        self._timers = []          # heap of (when, seq, Handle)
        self._seq = 0
        self._stopping = False
        self._closed = False
        self._event = threading.Event()

    # ------------------------------------------------------------------ scheduling
    def call_soon(self, fn, *args):
        if self._closed:
            raise RuntimeError("loop is closed")
        handle = Handle(self, fn, args)
        self._ready.append(handle)
        return handle

    def call_later(self, delay, fn, *args):
        if self._closed:
            raise RuntimeError("loop is closed")
        handle = Handle(self, fn, args)
        when = time.monotonic() + max(0.0, float(delay))
        heapq.heappush(self._timers, (when, self._seq, handle))
        self._seq += 1
        return handle

    def call_soon_threadsafe(self, fn, *args):
        """Schedule fn from another thread."""
        return self.call_soon(fn, *args)

    # ------------------------------------------------------------------ control
    def stop(self):
        self._stopping = True

    def is_closed(self):
        return self._closed

    def close(self):
        self._closed = True
        self._ready.clear()
        self._timers.clear()

    # ------------------------------------------------------------------ run
    def _run_once(self):
        now = time.monotonic()
        while self._timers and self._timers[0][0] <= now:
            _, _, handle = heapq.heappop(self._timers)
            self._ready.append(handle)
            now = time.monotonic()

        if self._ready:
            batch = len(self._ready)
            for _ in range(batch):
                handle = self._ready.popleft()
                if not handle.cancelled():
                    handle._run()
                if self._stopping:
                    break
        else:
            timeout = None
            if self._timers:
                timeout = max(0.0, self._timers[0][0] - time.monotonic())
            self._event.wait(timeout)
            self._event.clear()

    def run_forever(self):
        self._stopping = False
        while not self._stopping and not self._closed:
            self._run_once()

    def run_until_complete(self, fut):
        if not fut.done():
            fut.add_done_callback(lambda f: self.stop())
            self.run_forever()
        return fut.result()

    # ------------------------------------------------------------------ threads
    def run_in_executor(self, executor, fn, *args):
        """Run fn(*args) in `executor` and return a Future resolved on this loop."""
        fut = Future()

        def _work():
            try:
                value = fn(*args)
            except BaseException as exc:  # noqa: BLE001 - propagate to the future
                self.call_soon_threadsafe(fut.set_exception, exc)
            else:
                self.call_soon_threadsafe(fut.set_result, value)

        executor.submit(_work)
        return fut
