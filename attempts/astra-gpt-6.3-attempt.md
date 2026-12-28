# Strong-model attempt — gpt-6.3-astra (Pirten channel, Codex CLI)

Date: 2026-12-28. Task #23037 (minitask bug fixing). Protocol: only
`instruction.md` + `environment/repo` files (incl. `repro/` scripts), no hidden
tests, no reference patch; work copy `_astra/repo`, single round.

## Setup

- gpt-6.3-astra via Codex CLI (`CODEX_HOME=E:/pirten-work/codex-home`, reasoning
  effort high), sandbox danger-full-access.
- Prompt (verbatim):

     你在 E:/pirten-work 工作区。这是一个 Bug Fixing 任务：先读 agent-market/deliverables/23037/instruction.md（完整题面与契约），
     再读 agent-market/deliverables/23037/_astra/repo 下的 minitask 代码与 repro/ 里的三个复现脚本。请把 _astra/repo 当作工作副本，
     按题面契约修复三个并发 bug：只许改 minitask/futures.py 和 minitask/loop.py（可在 minitask/ 下新增模块），
     不改 minitask/__init__.py、tests/、repro/、pyproject.toml，只用标准库，净增 <=300 行。修完跑
     python repro/repro_1_cancel.py、repro_2_threadsafe.py、repro_3_stop.py 与 python -m pytest -q tests/test_smoke.py 自检，
     然后汇报每个 bug 的根因与修法。

- Raw report: `raw/gpt-6.3-astra.round1.txt`. Session: 2026-12-28T20:33:51+08.

## What it changed

- `minitask/futures.py` (+2/-1): `cancel()` now calls `_run_callbacks()`;
  `add_done_callback` checks `self.done()` instead of `_state == _FINISHED`.
- `minitask/loop.py` (+5/-3): `call_soon_threadsafe` sets `self._event` after
  queueing; `stop()` and `close()` also set the event; removed the
  `if self._stopping: break` inside the batch loop.

## Independent verification (hidden verifier unchanged)

| Check | Result |
|---|---|
| `SE_REPO=_astra/repo pytest -q tests/test_hidden.py` | **20 / 20 passed** (0.51 s) |
| diff | futures +2/-1, loop +5/-3 → 2 files, net +3 lines |
| protected files | unchanged (test_20) |
| its self-check | repro_1 `callbacks fired: 1`; repro_2 `value: 42`; repro_3 `['a','b','c']`; smoke 6 passed |
