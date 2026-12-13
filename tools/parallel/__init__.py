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

FY_BUILD_WORKERS sets the worker count (1 runs the loop in this process, initialiser included); unset, it is the logical CPUs capped at
MAX_WORKERS (each packaging worker holds about 0.2 GB, and `fy test` runs these builds beside up to 12 test files), and never more than the units.
"""
from __future__ import annotations

import multiprocessing
import os
from concurrent.futures import ProcessPoolExecutor

ENV = "FY_BUILD_WORKERS"
MAX_WORKERS = 12


def workers(n_tasks: int) -> int:
    """How many processes a map over n_tasks units uses: FY_BUILD_WORKERS when it is a positive integer, else the logical CPUs up to
    MAX_WORKERS; never more than the units."""
    asked = os.environ.get(ENV, "")
    n = int(asked) if asked.isdigit() and int(asked) > 0 else max(1, min(int(os.cpu_count() or 1), MAX_WORKERS))
    return max(1, min(n, int(n_tasks)))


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
    with ProcessPoolExecutor(max_workers=n, mp_context=ctx, initializer=init, initargs=initargs) as ex:
        return list(ex.map(fn, items, chunksize=chunksize))
