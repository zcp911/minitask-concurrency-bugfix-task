"""Bug report 1: cancelling a pending Future never runs its done-callbacks.

Run:  python repro/repro_1_cancel.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from minitask import Future  # noqa: E402

f = Future()
seen = []
f.add_done_callback(lambda fut: seen.append("callback"))
print("cancel() returned:", f.cancel())
print("cancelled():", f.cancelled())
print("callbacks fired:", len(seen), "(expected 1)")
