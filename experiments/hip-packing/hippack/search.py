"""Seeded searches over a family's parameter vector.

`differential_evolution` with integer genes (`integrality`), `updating="deferred"` so that a process pool changes nothing but speed (the population is evaluated as a batch and
the results come back in order), Latin hypercube initialisation, no polish. Every evaluation is recorded in the parent process (the archive), which is what the ranked near-misses
of Checkpoint B are drawn from. The result is deterministic given the seed: the only time-dependent field, the wall clock, is written to a separate log line by the caller.
A time cap, when given, stops the search between generations and the result says so (that stop is the one non-deterministic thing, and it is recorded).
"""
from __future__ import annotations

import json
import time

import numpy as np
from scipy.optimize import differential_evolution

from . import families, scoring

_CTX = None


def _ctx():
    global _CTX
    if _CTX is None:
        _CTX = scoring.Context.load()
    return _CTX


class FamilyObjective:
    """Picklable objective: the score of a family's candidate (worker processes load their own context)."""

    def __init__(self, family):
        self.family = family

    def __call__(self, x):
        ctx = _ctx()
        return scoring.score(families.build(self.family, x, ctx.kin), ctx)["score"]


def _r(v, nd=6):
    return float(round(float(v), nd))


def run(objective, plist, seed: int, maxiter: int, popsize: int, pool=None, time_cap_s=None, label="", keep=10) -> dict:
    bounds = [(p.lo, p.hi) for p in plist]
    integ = np.array([p.integer for p in plist])
    archive, trace = [], []
    t0 = time.perf_counter()
    stop = {"by": "maxiter"}

    def mapper(f, X):
        X = list(X)
        F = list(pool.map(f, X)) if pool is not None else [f(x) for x in X]
        for x, v in zip(X, F):
            archive.append(([_r(a) for a in x], _r(v)))
        return F

    def cb(intermediate_result):
        trace.append(_r(intermediate_result.fun))
        if time_cap_s is not None and time.perf_counter() - t0 > time_cap_s:
            stop["by"] = "time_cap"
            return True
        return False

    res = differential_evolution(objective, bounds, integrality=integ, rng=np.random.default_rng(seed), maxiter=maxiter, popsize=popsize, polish=False,
                                 init="latinhypercube", updating="deferred", workers=mapper, callback=cb, tol=0.0, atol=0.0)
    order = sorted(range(len(archive)), key=lambda i: (archive[i][1], i))
    seen, top = set(), []
    for i in order:
        k = tuple(archive[i][0])
        if k in seen:
            continue
        seen.add(k)
        top.append({"x": archive[i][0], "score": archive[i][1], "eval_index": i})
        if len(top) == keep:
            break
    return {"label": label, "method": "differential_evolution", "seed": seed, "maxiter": maxiter, "popsize": popsize, "nfev": len(archive), "nit": int(res.nit),
            "stopped_by": stop["by"], "best": {"x": [_r(a) for a in res.x], "score": _r(res.fun)}, "trace": trace, "top": top,
            "params": [p.name for p in plist]}, time.perf_counter() - t0


def dumps(result: dict) -> str:
    return json.dumps(result, sort_keys=True, indent=1) + "\n"
