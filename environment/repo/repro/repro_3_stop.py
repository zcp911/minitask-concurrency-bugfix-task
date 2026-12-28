"""Bug report 3: callbacks already queued in the current batch are skipped after stop().

loop.stop() should let the current batch (the callbacks already in the ready
queue when the batch started) finish; here "c" never runs.

Run:  python repro/repro_3_stop.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from minitask import Loop  # noqa: E402

out = []
loop = Loop()
loop.call_soon(out.append, "a")
loop.call_soon(lambda: (out.append("b"), loop.stop()))
loop.call_soon(out.append, "c")
loop.run_forever()
print("ran:", out, "(expected ['a', 'b', 'c'])")
