"""
The ordered process map for the long builds (memo 114): a build whose loop runs independent units (a row per direction and pivot, a
placement per catalog entry) hands them to `ordered_map`, which runs them in worker processes and returns their results in input order.
Each unit runs the same code on the same inputs as the serial loop, and its result comes back through pickle, which carries a float's bits
unchanged, so an output built with any worker count is byte-identical to the serial one.

Workers are spawned, on Linux as on Windows, so the cloud runs the path Joe's PC runs. A spawned worker re-imports the caller's module by
name and builds what it needs in `init` (a cache loaded, a registry read), once per worker: closures and loaded fields do not pickle, and
a worker that reads its own inputs is traced like any other Python child of a test file (tools/testkit/trace.py: the shim starts in every
Python process that inherits PYTHONPATH).

A worker reads only files its caller has read itself: a rebuild test's attestation (tools/testkit/attest.py) keys what the building process
read, not what its workers read, so a file read only in a worker would escape it.

A worker that ends early (killed, or out of memory) ends the map with BrokenProcessPool. The standard library's pool raises it itself when its
own thread sees the worker go; on Joe's PC, out of memory, it did not, and the build waited at no CPU for ten minutes (memo 119 finding 3). So
the map also looks at the workers itself, every POLL_S while it waits (memo 135).

FY_BUILD_WORKERS sets the worker count (1 runs the loop in this process, initialiser included); unset, it is the logical CPUs capped at
MAX_WORKERS (each packaging worker holds about 0.2 GB, and `fy test` runs these builds beside up to 12 test files), and never more than the units.
"""
from __future__ import annotations

import multiprocessing
import os
import time
from concurrent.futures import ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool

ENV = "FY_BUILD_WORKERS"
MAX_WORKERS = 12
POLL_S = 1.0        # how often a waiting map looks at its workers; a finished unit ends the wait at once, so it costs no time
LOST_GRACE_S = 10.0  # how long the pool has to raise its own error, which carries more, before the map raises for it


def workers(n_tasks: int) -> int:
    """How many processes a map over n_tasks units uses: FY_BUILD_WORKERS when it is a positive integer, else the logical CPUs up to
    MAX_WORKERS; never more than the units."""
    asked = os.environ.get(ENV, "")
    n = int(asked) if asked.isdigit() and int(asked) > 0 else max(1, min(int(os.cpu_count() or 1), MAX_WORKERS))
    return max(1, min(n, int(n_tasks)))


def _run_units(fn, units) -> list:
    return [fn(x) for x in units]


class _Watch:
    """Raises BrokenProcessPool when a worker has ended, or the pool's own thread has, and the pool has said nothing for LOST_GRACE_S. No
    worker ends while units are left (the pool sets no max_tasks_per_child), so an ended one is a lost one."""

    def __init__(self, ex):
        self.ex, self.since = ex, None

    def check(self):
        ended = [p.exitcode for p in list((getattr(self.ex, "_processes", None) or {}).values()) if p.exitcode is not None]
        thread = getattr(self.ex, "_executor_manager_thread", None)
        if not ended and (thread is None or thread.is_alive()):
            return
        now = time.monotonic()
        self.since = now if self.since is None else self.since
        if now - self.since >= LOST_GRACE_S:
            what = f"{len(ended)} worker(s) ended early, exit codes {ended}" if ended else "the pool's own thread ended"
            raise BrokenProcessPool(f"{what}; the usual cause is memory: set {ENV} lower")


def _abandon(ex):
    """Stop a pool that no longer answers: end its workers and do not wait for its thread."""
    for p in list((getattr(ex, "_processes", None) or {}).values()):
        p.terminate()
    ex.shutdown(wait=False, cancel_futures=True)


def ordered_map(fn, items, init=None, initargs=(), chunksize: int = 1) -> list:
    """[fn(x) for x in items], in that order, after init(*initargs) has run in each process that calls fn. fn and init must be module-level
    functions (a spawned worker imports them by name) and their arguments and results picklable."""
    items = list(items)
    if not items:
        return []
    n = workers(len(items))
    if n <= 1:
        if init is not None:
            init(*initargs)
        return [fn(x) for x in items]
    ctx = multiprocessing.get_context("spawn")
    ex = ProcessPoolExecutor(max_workers=n, mp_context=ctx, initializer=init, initargs=initargs)
    watch, out = _Watch(ex), []
    try:
        for f in [ex.submit(_run_units, fn, items[i:i + chunksize]) for i in range(0, len(items), chunksize)]:
            while not wait([f], timeout=POLL_S).done:
                watch.check()
            out += f.result()
    except BrokenProcessPool:
        _abandon(ex)
        raise
    except BaseException:
        ex.shutdown(wait=True, cancel_futures=True)  # a unit's own exception: as ex.map did, the units not started are dropped
        raise
    ex.shutdown()
    return out
