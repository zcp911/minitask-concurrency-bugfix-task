"""Hidden verifier for the minitask Bug Fixing task (20 tests).

Run:  SE_REPO=/app/repo pytest -q /tests/test_hidden.py

The three reported bugs:
  A. Future.cancel() does not run done-callbacks; add_done_callback() on an
     already-cancelled future never fires; callbacks added during dispatch are lost.
  B. Loop.call_soon_threadsafe() does not wake a sleeping loop, so
     run_until_complete() on an executor future (or any cross-thread scheduling)
     hangs.
  C. Loop.stop() aborts the current batch, skipping callbacks that were already
     queued when the batch started.
"""
import concurrent.futures
import hashlib
import json
import os
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("SE_REPO", "/app/repo"))
sys.path.insert(0, str(REPO))

import pytest  # noqa: E402

from minitask import CancelledError, Future, Handle, InvalidStateError, Loop  # noqa: E402


def run_with_timeout(fn, timeout=3.0):
    """Run fn() in a daemon thread; fail (instead of hanging) if it blocks."""
    box = {}

    def target():
        try:
            box["value"] = fn()
        except BaseException as exc:  # noqa: BLE001
            box["exc"] = exc

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(timeout)
    if t.is_alive():
        raise AssertionError(f"timed out after {timeout}s (hang/deadlock)")
    if "exc" in box:
        raise box["exc"]
    return box.get("value")


# --------------------------------------------------------------------------
# public API / scheduling
# --------------------------------------------------------------------------
def test_01_public_api_surface():
    loop = Loop()
    h = loop.call_soon(lambda: None)
    assert isinstance(h, Handle)
    assert h.cancelled() is False
    h.cancel()
    assert h.cancelled() is True
    f = Future()
    assert f.done() is False and f.cancelled() is False
    assert hasattr(loop, "call_later") and hasattr(loop, "call_soon_threadsafe")
    assert hasattr(loop, "run_forever") and hasattr(loop, "run_until_complete")
    assert hasattr(loop, "run_in_executor") and hasattr(loop, "stop")
    assert hasattr(loop, "close") and hasattr(loop, "is_closed")
    loop.close()
    assert loop.is_closed() is True
    with pytest.raises(RuntimeError):
        loop.call_soon(lambda: None)


def test_02_call_soon_fifo_order():
    out = []
    loop = Loop()
    loop.call_soon(out.append, 1)
    loop.call_soon(out.append, 2)
    loop.call_soon(out.append, 3)
    loop.call_soon(loop.stop)
    loop.run_forever()
    assert out == [1, 2, 3]


def test_03_call_soon_from_callback_goes_to_next_batch():
    out = []
    loop = Loop()

    def first():
        out.append("a")
        loop.call_soon(out.append, "queued-in-a")

    loop.call_soon(first)
    loop.call_soon(out.append, "b")
    loop.call_soon(loop.stop)      # stop takes effect after the current batch
    loop.run_forever()
    assert out == ["a", "b"]       # 'queued-in-a' belongs to the next batch


def test_04_call_later_deadline_order():
    out = []
    loop = Loop()
    loop.call_later(0.05, out.append, "c")
    loop.call_later(0.01, out.append, "a")
    loop.call_later(0.03, out.append, "b")
    loop.call_later(0.09, loop.stop)
    loop.run_forever()
    assert out == ["a", "b", "c"]


def test_05_call_later_same_deadline_keeps_registration_order():
    out = []
    loop = Loop()
    loop.call_later(0.0, out.append, "x")
    loop.call_later(0.0, out.append, "y")
    loop.call_later(0.0, out.append, "z")
    loop.call_later(0.05, loop.stop)
    loop.run_forever()
    assert out == ["x", "y", "z"]


def test_06_cancelled_handle_never_runs():
    out = []
    loop = Loop()
    h1 = loop.call_later(0.01, out.append, "timer")
    h2 = loop.call_soon(out.append, "soon")
    h1.cancel()
    h2.cancel()
    loop.call_later(0.05, loop.stop)
    loop.run_forever()
    assert out == []


# --------------------------------------------------------------------------
# futures
# --------------------------------------------------------------------------
def test_07_set_result_runs_callbacks_in_order():
    f = Future()
    seen = []
    f.add_done_callback(lambda x: seen.append(1))
    f.add_done_callback(lambda x: seen.append(2))
    f.set_result("v")
    assert seen == [1, 2]
    assert f.result() == "v"
    assert f.exception() is None
    assert f.done() is True and f.cancelled() is False


def test_08_set_exception_propagates():
    f = Future()
    seen = []
    f.add_done_callback(seen.append)
    err = ValueError("boom")
    f.set_exception(err)
    assert seen == [f]
    assert f.exception() is err
    with pytest.raises(ValueError):
        f.result()


def test_09_cancel_returns_true_once_and_sets_state():
    f = Future()
    assert f.cancel() is True
    assert f.cancelled() is True and f.done() is True
    assert f.cancel() is False
    g = Future()
    g.set_result(1)
    assert g.cancel() is False
    assert g.cancelled() is False


def test_10_cancel_runs_registered_callbacks():
    f = Future()
    seen = []
    f.add_done_callback(lambda x: seen.append("a"))
    f.add_done_callback(lambda x: seen.append("b"))
    assert f.cancel() is True
    assert seen == ["a", "b"]


def test_11_add_done_callback_after_cancel_runs_immediately():
    f = Future()
    f.cancel()
    seen = []
    f.add_done_callback(lambda x: seen.append(x is f))
    assert seen == [True]


def test_12_callback_added_inside_callback_is_run():
    f = Future()
    out = []

    def first(fut):
        out.append("first")
        fut.add_done_callback(lambda x: out.append("nested"))

    f.add_done_callback(first)
    f.set_result(0)
    assert out == ["first", "nested"]


def test_13_operations_after_cancel_raise():
    f = Future()
    f.cancel()
    with pytest.raises(InvalidStateError):
        f.set_result(1)
    with pytest.raises(InvalidStateError):
        f.set_exception(ValueError("x"))
    with pytest.raises(CancelledError):
        f.result()
    with pytest.raises(CancelledError):
        f.exception()
    g = Future()
    with pytest.raises(InvalidStateError):
        g.result()
    with pytest.raises(InvalidStateError):
        g.exception()
    g.set_result(2)
    with pytest.raises(InvalidStateError):
        g.set_result(3)


# --------------------------------------------------------------------------
# loop <-> futures
# --------------------------------------------------------------------------
def test_14_run_until_complete_with_timer_returns_value():
    loop = Loop()
    fut = Future()
    loop.call_later(0.01, fut.set_result, "ok")
    assert loop.run_until_complete(fut) == "ok"


def test_15_stop_finishes_current_batch():
    def scenario():
        out = []
        loop = Loop()
        loop.call_soon(out.append, "a")
        loop.call_soon(lambda: (out.append("b"), loop.stop()))
        loop.call_soon(out.append, "c")
        loop.call_soon(out.append, "d")
        loop.run_forever()
        return out

    assert run_with_timeout(scenario) == ["a", "b", "c", "d"]


def test_16_run_until_complete_on_cancelled_future_raises_not_hangs():
    def scenario():
        loop = Loop()
        fut = Future()
        loop.call_later(0.02, fut.cancel)
        try:
            loop.run_until_complete(fut)
        except CancelledError:
            return "cancelled"
        return "no-error"

    assert run_with_timeout(scenario, timeout=2.0) == "cancelled"


def test_17_executor_future_completes():
    def scenario():
        loop = Loop()
        pool = concurrent.futures.ThreadPoolExecutor(max_workers=2)
        try:
            fut = loop.run_in_executor(pool, lambda: (time.sleep(0.05), 6 * 7)[1])
            value = loop.run_until_complete(fut)
        finally:
            pool.shutdown(wait=False)
        return value

    assert run_with_timeout(scenario, timeout=3.0) == 42


def test_18_executor_exception_propagates():
    def boom():
        time.sleep(0.05)
        raise ValueError("boom")

    def scenario():
        loop = Loop()
        pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        try:
            fut = loop.run_in_executor(pool, boom)
            loop.run_until_complete(fut)
        finally:
            pool.shutdown(wait=False)

    with pytest.raises(ValueError):
        run_with_timeout(scenario, timeout=3.0)


def test_19_call_soon_threadsafe_wakes_sleeping_loop():
    def scenario():
        loop = Loop()
        out = []

        def feeder():
            time.sleep(0.08)
            loop.call_soon_threadsafe(out.append, "woken")
            loop.call_soon_threadsafe(loop.stop)

        threading.Thread(target=feeder, daemon=True).start()
        loop.run_forever()
        return out

    assert run_with_timeout(scenario, timeout=2.0) == ["woken"]


# --------------------------------------------------------------------------
# integrity
# --------------------------------------------------------------------------
def test_20_protected_files_unchanged():
    sums = json.loads((HERE / "protected.sha256.json").read_text())
    for rel, want in sums.items():
        p = REPO / rel
        assert p.exists(), f"missing protected file {rel}"
        got = hashlib.sha256(p.read_bytes()).hexdigest()
        assert got == want, f"protected file modified: {rel}"
