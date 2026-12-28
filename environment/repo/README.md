# minitask

A tiny concurrency runtime in pure Python (standard library only):

- `Loop()` — ready queue + timers (`call_soon`, `call_later`, `call_soon_threadsafe`),
  `run_forever`, `run_until_complete(fut)`, `stop()`, `close()`, `is_closed()`.
- `Handle` — returned by `call_soon` / `call_later`, `cancel()`, `cancelled()`.
- `Future` — `set_result`, `set_exception`, `cancel`, `done`, `cancelled`,
  `result`, `exception`, `add_done_callback`. Exceptions: `CancelledError`,
  `InvalidStateError`.
- `Loop.run_in_executor(executor, fn, *args)` — runs `fn` in a `ThreadPoolExecutor`-like
  object (anything with `.submit`) and resolves a `Future` on the loop thread.

Run: `python -m pytest -q tests/test_smoke.py`, and `python repro/repro_*.py` for the bug reports.
