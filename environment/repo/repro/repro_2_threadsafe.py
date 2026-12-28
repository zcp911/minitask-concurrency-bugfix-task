"""Bug report 2: run_until_complete() on an executor future hangs.

A worker thread finishes and calls loop.call_soon_threadsafe(...), but a loop
that is waiting for work never wakes up.

Run:  python repro/repro_2_threadsafe.py   (prints HANG after 2 s on the buggy code)
"""
import concurrent.futures
import pathlib
import sys
import threading
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from minitask import Loop  # noqa: E402

answer = {}


def main():
    loop = Loop()
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    fut = loop.run_in_executor(pool, lambda: (time.sleep(0.05), 42)[1])
    answer["value"] = loop.run_until_complete(fut)
    pool.shutdown(wait=False)


t = threading.Thread(target=main, daemon=True)
t.start()
t.join(2.0)
if t.is_alive():
    print("HANG: run_until_complete did not return within 2s (expected 42)")
else:
    print("value:", answer.get("value"))
