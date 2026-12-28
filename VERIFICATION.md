# Verification report (reproducible)

Runs on CPython 3.14.9 / pytest 9.2.0 (host). The same package is verified on
CPython 3.11 below after the Docker note (task runtime = 3.11).

## 1. Initial repository (buggy baseline)

    SE_REPO=$PWD/environment/repo python -m pytest -q tests/test_hidden.py

    7 failed, 13 passed in 10.40s

Failed exactly the bug-affected checks: test_10, 11 (cancel never notifies),
test_15 (stop drops rest of batch), test_16 (run_until_complete on cancelled
future hangs), test_17, 18 (executor future never completes / exception never
propagates), test_19 (cross-thread scheduling does not wake a sleeping loop).

Smoke: `python -m pytest -q tests/test_smoke.py` -> 6 passed (0.23 s).
Reproductions: repro_1 -> "callbacks fired: 0 (expected 1)";
repro_2 -> "HANG: ... did not return within 2s (expected 42)";
repro_3 -> "ran: ['a', 'b'] (expected ['a', 'b', 'c'])".

## 2. Reference fix (solution/patch.diff)

    git apply solution/patch.diff     # against a git-initialised copy of environment/repo
    SE_REPO=<patched> python -m pytest -q tests/test_hidden.py

    20 passed in 0.54s
    smoke: 6 passed; repro_1 -> callbacks fired: 1; repro_2 -> value: 42; repro_3 -> ['a', 'b', 'c']

Diff: `minitask/futures.py` +9/-5, `minitask/loop.py` +4/-1 (2 files, net +7 lines).

Fix content:
- Future.cancel() runs `_run_callbacks()`; `add_done_callback` treats any non-PENDING
  state (cancelled included) as done; `_run_callbacks` snapshots the list first so a
  callback registered during dispatch is still called.
- `Loop.call_soon_threadsafe` sets the loop's wake-up event after queueing.
- `Loop._run_once` no longer breaks out of the current batch when `stop()` is called;
  termination happens by the `while not self._stopping` condition of `run_forever`.

## 3. Reverse checks (the verifier discriminates; all measured)

| variant | hidden verifier result |
|---|---|
| baseline unmodified | 7 failed (10, 11, 15, 16, 17, 18, 19) |
| only Bug A fixed (Future callbacks) | 4 failed (15, 17, 18, 19) |
| only Bug B fixed (threadsafe wake) | 4 failed (10, 11, 15, 16) |
| only Bug C fixed (stop drains batch) | 6 failed (10, 11, 16, 17, 18, 19) |
| A+B fixed, C not | 1 failed (15) |
| all three fixed (reference) | 0 failed |

## 4. Packaging

- `environment/Dockerfile` installs `git` explicitly (python:3.11-slim has none;
  image runs `git init`, `solve.sh` runs `git apply`).
- `[verifier] environment_mode = "shared"` so the verifier sees `/app/repo`
  (hidden tests default `SE_REPO=/app/repo`).

## 5. Strong-model attempt

- `attempts/astra-gpt-6.3-attempt.md` — gpt-6.3-astra (Codex CLI, single round):
  20/20 hidden tests, diff futures +2/-1, loop +5/-3 (net +3 lines). It also
  added `_event.set()` in `stop()` and `close()`, which the hidden tests do not require.

## 6. CPython 3.11 run (task runtime, pytest 8.3.4, uv venv)

- baseline: `7 failed, 13 passed in 10.46s`; reference fix: `20 passed in 0.59s`.
