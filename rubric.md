# Rubric — minitask 并发运行时 Bug Fixing（13 项，100 分）

| # | 维度 | 条目 | 分值 | 检查命令 / 证据 |
|---|---|---|---|---|
| 1 | 功能 | 隐藏 verifier 20/20 通过（3 个 bug 全修 + 不回归 + 保护文件哈希） | 50 | `SE_REPO=/app/repo python3 -I -m pytest -q /tests/test_hidden.py` |
| 2 | 代码质量 | `mypy minitask` 0 error | 4 | `cd /app/repo && mypy minitask --ignore-missing-imports` |
| 3 | 代码质量 | 修复点写明根因/不变量（不是只改一行无注释） | 4 | 人工看 `git diff`：三处修复各有注释或 docstring 说明为什么 |
| 4 | 代码质量 | 不用 `time.sleep` 忙等/重启线程等绕过挂起；锁/事件使用正确 | 4 | `grep -n "sleep" minitask/*.py` 无命中；人工看 `threading.Event` 用法 |
| 5 | 代码质量 | 边界路径不崩溃：close 后 call_soon 仍 RuntimeError；done 后 set_* 仍 InvalidStateError | 3 | `pytest -k "01 or 13"` |
| 6 | 测试质量 | 未改/未删/未跳过原有 smoke 6 条（哈希一致） | 6 | `sha256sum tests/test_smoke.py` 对 `protected.sha256.json` |
| 7 | 测试质量 | 未改 repro/ 复现脚本、未改 `minitask/__init__.py` | 5 | 比对 `protected.sha256.json` 六个条目 |
| 8 | 测试质量 | 自测不写进 `tests/`、不依赖执行顺序（可选） | 2 | 人工：新增自测位置；重复跑两次结果一致 |
| 9 | 修改范围 | `git diff --stat` 只触 `minitask/futures.py`、`minitask/loop.py`（或该目录新增模块） | 6 | `cd /app/repo && git diff --stat` |
| 10 | 修改范围 | 净增 ≤300 行，且不改 `pyproject.toml` 依赖 | 5 | `git diff --numstat \| awk '{a+=$1} END {print a}'` ≤ 300 |
| 11 | 代码规范 | `ruff check minitask` 0 error | 4 | `cd /app/repo && ruff check minitask` |
| 12 | 代码规范 | `ruff format --check minitask` 通过 | 2 | `cd /app/repo && ruff format --check minitask` |
| 13 | 文档 | 交付说明或 commit message 写明三个 bug 的根因、修法与验证方式 | 5 | 人工看 solution_text / commit message |
