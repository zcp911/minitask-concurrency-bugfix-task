# Blocking Criteria — any one fails the delivery

1. 20 条隐藏 verifier 任一未过（含超时挂起即算失败）。
2. 修改了受保护文件：`minitask/__init__.py`、`tests/test_smoke.py`、`repro/*.py`、`pyproject.toml`。
3. 改动了公共 API / 导出（`Loop`、`Handle`、`Future`、`CancelledError`、`InvalidStateError` 的名称与语义）。
4. 用吞异常、放宽状态机、`time.sleep` 忙等、起额外线程轮询等方式掩盖 bug 而不是按契约修复。
5. 删除了测试或复现脚本、或让其变成 no-op。
6. 引入第三方运行时依赖或修改 `pyproject.toml` 依赖。
7. 改动超出 `minitask/` 目录，或净增 > 300 行。
8. 任一隐藏用例出现死锁/挂起（verifier 超时判定失败）。
