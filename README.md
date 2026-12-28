# B6 Bug Fixing · 并发运行时 — Harbor task package

Harbor-format bug-fixing task on `minitask`, a tiny event-loop/Future/thread-pool
bridge runtime: three concurrency bugs (cancel never notifies, cross-thread
scheduling does not wake the loop, `stop()` drops the rest of the current batch).

```
task.toml            Harbor metadata (backend / concurrency-runtime)
instruction.md       task statement: contract + bug reports + constraints
environment/         Dockerfile + initial repo (buggy minitask + repro/ + smoke tests)
solution/            solve.sh + patch.diff (reference fix)
tests/               hidden verifier: test.sh, test_hidden.py (20 tests), protected.sha256.json, reward.toml
rubric.md            13 graded items with commands
blocking_criteria.md hard-fail rules
attempts/            strong-model attempts (prompt, raw output, score)
SOURCES.md           provenance and license
VERIFICATION.md      reproducible run logs and reverse checks
verify_local.py      optional local runner (no docker)
```

Local check without Docker:

    SE_REPO=environment/repo python -m pytest -q tests/test_hidden.py   # 13 passed, 7 failed
    # apply solution/patch.diff to a git copy: 20 passed
