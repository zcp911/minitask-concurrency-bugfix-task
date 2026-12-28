"""Futures used by minitask."""


class CancelledError(Exception):
    """Raised by result()/exception() on a cancelled future."""


class InvalidStateError(Exception):
    """Raised when an operation is not allowed in the future's current state."""


_PENDING = "PENDING"
_CANCELLED = "CANCELLED"
_FINISHED = "FINISHED"


class Future:
    """A result placeholder with done-callbacks.

    States: PENDING -> FINISHED (set_result / set_exception)
             PENDING -> CANCELLED (cancel)
    """

    def __init__(self):
        self._state = _PENDING
        self._result = None
        self._exception = None
        self._callbacks = []

    # ------------------------------------------------------------------ state
    def done(self):
        return self._state != _PENDING

    def cancelled(self):
        return self._state == _CANCELLED

    # ------------------------------------------------------------------ setters
    def cancel(self):
        """Cancel a pending future. Returns True if it was cancelled now."""
        if self._state != _PENDING:
            return False
        self._state = _CANCELLED
        return True

    def set_result(self, value):
        if self._state != _PENDING:
            raise InvalidStateError("future is already done")
        self._result = value
        self._state = _FINISHED
        self._run_callbacks()

    def set_exception(self, exc):
        if self._state != _PENDING:
            raise InvalidStateError("future is already done")
        self._exception = exc
        self._state = _FINISHED
        self._run_callbacks()

    # ------------------------------------------------------------------ getters
    def result(self):
        if self._state == _CANCELLED:
            raise CancelledError()
        if self._state == _PENDING:
            raise InvalidStateError("future is not done")
        if self._exception is not None:
            raise self._exception
        return self._result

    def exception(self):
        if self._state == _CANCELLED:
            raise CancelledError()
        if self._state == _PENDING:
            raise InvalidStateError("future is not done")
        return self._exception

    # ------------------------------------------------------------------ callbacks
    def add_done_callback(self, fn):
        """Call fn(self) once the future is done (immediately if already done)."""
        if self._state == _FINISHED:
            fn(self)
            return
        self._callbacks.append(fn)

    def _run_callbacks(self):
        for cb in self._callbacks:
            cb(self)
        self._callbacks.clear()
