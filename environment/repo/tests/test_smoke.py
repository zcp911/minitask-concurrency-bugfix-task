"""Public smoke tests (6). The hidden verifier is stricter."""

import concurrent.futures
import time

import pytest

from minitask import CancelledError, Future, InvalidStateError, Loop


def test_call_soon_runs_in_fifo_order():
    out = []
    loop = Loop()
    loop.call_soon(out.append, 1)
    loop.call_soon(out.append, 2)
    loop.call_soon(loop.stop)
    loop.run_forever()
    assert out == [1, 2]


def test_call_later_fires_in_deadline_order():
    out = []
    loop = Loop()
    loop.call_later(0.03, out.append, "late")
    loop.call_later(0.01, out.append, "early")
    loop.call_later(0.06, loop.stop)
    loop.run_forever()
    assert out == ["early", "late"]


def test_future_set_result_calls_callbacks():
    f = Future()
    seen = []
    f.add_done_callback(lambda fut: seen.append(fut.result()))
    f.set_result(5)
    assert seen == [5]


def test_run_until_complete_with_timer():
    loop = Loop()
    fut = Future()
    loop.call_later(0.01, fut.set_result, 7)
    assert loop.run_until_complete(fut) == 7


def test_run_until_complete_on_already_done_future():
    loop = Loop()
    fut = Future()
    fut.set_result(3)
    assert loop.run_until_complete(fut) == 3


def test_cancelled_timer_does_not_run():
    seen = []
    loop = Loop()
    h = loop.call_later(0.01, seen.append, "x")
    h.cancel()
    loop.call_later(0.05, loop.stop)
    loop.run_forever()
    assert seen == []
