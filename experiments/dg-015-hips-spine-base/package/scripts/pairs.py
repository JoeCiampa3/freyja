"""pairs.py (dg-015): the two tangent-screw drives together, with both shafts free to move in the midline plane.

For every shaft place on a 10 mm grid each drive keeps its KEEP best layouts (20 degree steps); layouts of the two drives are then joined,
best first, and a pair's slack is the smallest of the two rooms' margins and the gap between the two sets less 5 mm. A pair whose bound
cannot beat the best found is skipped, so among the kept layouts the answer is exact; layouts outside the KEEP best are not tried.

Run from the repo root: python experiments/dg-015-hips-spine-base/package/scripts/pairs.py
Writes package/data/pairs.json and package/figures/best.png (--picture redraws it only).
"""
from __future__ import annotations

import itertools
import json
import pickle
import sys
import tempfile
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fitlib as f  # noqa: E402
import roomfield as rf  # noqa: E402
import cases as c  # noqa: E402
import refine  # noqa: E402

XS, ZS = list(range(-70, 61, 10)), list(range(-100, -19, 10))
KEEP, FLOOR, CUT = 12, "perineum", -30.0


def make(kind, x, z, q):
    if kind == "fe":
        R, arc, at, m, ang, y0, e = q
        return c.fe_band((x, 0, z), ang, y0, e, m, R=R, at=at, arc=arc)[0]
    R, at, m, ang, end, e = q
    return c.side_band((x, 0, z), ang, end, e, m, R=R, at=at)[0]


def place(job):
    kind, x, z, r = job
    F = rf.cached()["M"]
    if kind == "fe":
        grid = itertools.product((40.0, 50.0), ("shared",), ("radial", "beside"), ("out", "left", "right", "inline"), range(0, 360, 20), (-6, 0, 6), (1, -1))
    else:
        grid = itertools.product((35.0, 45.0), ("radial", "beside"), ("out", "fore", "aft", "inline"), range(0, 360, 20), (1, -1), (1, -1))
    top = []
    for q in grid:
        bound = top[-1][0] if len(top) == KEEP else CUT
        parts = make(kind, x, z, q)
        m = c.room(parts, F, r, FLOOR, bound=bound)[0]
        if m > bound and c.self_gap(parts) >= c.SELF_GAP:
            top = sorted(top + [(round(m, 2), x, z, q)], key=lambda t: -t[0])[:KEEP]
    return kind, top


_A, _B = [], []


def gap(a, b, bound):
    """cases.between with an early exit: once the gap is at or under the bound the pair cannot win, and the value is only that."""
    best = (np.inf, "")
    for p, q in sorted(itertools.product(a, b), key=lambda pq: np.linalg.norm(pq[0].at - pq[1].at) - pq[0].reach() - pq[1].reach()):
        if np.linalg.norm(p.at - q.at) - p.reach() - q.reach() > 30:
            break
        d = min(q.sdf(c.surf(p)).min(), p.sdf(c.surf(q)).min()) - f.CLEAR
        if d < best[0]:
            best = (float(d), f"{p.name} | {q.name}")
        if best[0] <= bound:
            return best
    return best


SET = ("shaft", "wheel", "tendon-disc", "bearing-a", "bearing-b")
_G = {}


def set_gap(job):
    """The gap between the two shaft sets alone (they depend only on the shaft places and the forward-back set's place along its shaft)."""
    fe, side = job
    a = [p for p in make("fe", fe[0], fe[1], (40.0, "shared", "radial", "out", 0, fe[2], 1)) if p.name.split(".")[1] in SET]
    b = [p for p in make("side", side[0], side[1], (45.0, "radial", "out", 0, 1, 1)) if p.name.split(".")[1] in SET]
    return gap(a, b, CUT)[0]


def join(job):
    """The best pair among the forward-back layouts of one slice and every side layout."""
    lo, n, bound = job
    best, tried, PB = (bound, -1, -1, ""), 0, {}
    for i in range(lo, len(_A), n):
        if _A[i][0] <= best[0]:
            break
        a = make("fe", *_A[i][1:])
        for j in range(len(_B)):
            cap = min(_A[i][0], _B[j][0])
            if cap <= best[0]:
                break
            key = (_A[i][1], _A[i][2], _A[i][3][5]), (_B[j][1], _B[j][2])
            if key not in _G:
                _G[key] = set_gap(key)
            if _G[key] <= best[0]:
                continue
            b = PB.setdefault(j, make("side", *_B[j][1:])) if j not in PB else PB[j]
            g = gap(a, b, best[0])
            tried += 1
            if min(cap, g[0]) > best[0]:
                best = (min(cap, g[0]), i, j, g[1] if g[0] < cap else "room")
    return best, tried


def picture(doc):
    b = doc["best"]["joint room 53.3"]
    parts = [p for k in ("fe", "side") for p in make(k, b[k]["shaft"][0], b[k]["shaft"][2], b[k]["layout"])]
    refined = json.loads((f.PKG / "data/refined.json").read_text(encoding="utf-8"))
    refine.draw(refined, f.World(), parts, b["slack_mm"], f.PKG / "figures/best.png")


def main() -> int:
    if "--picture" in sys.argv:
        picture(json.loads((f.PKG / "data/pairs.json").read_text(encoding="utf-8")))
        return 0
    doc = {"schema": "dg-015-pairs/1", "generated_by": "experiments/dg-015-hips-spine-base/package/scripts/pairs.py", "keep": KEEP, "x_mm": XS, "z_mm": ZS, "best": {}}
    for r in (53.3,):
        t0 = time.time()
        tmp = Path(tempfile.gettempdir()) / f"dg15-pairs-layouts-{r:g}.pkl"         # a stopped run can pick up here; delete it after a code change
        if tmp.exists():
            res = pickle.loads(tmp.read_bytes())
        else:
            with Pool(4) as pool:
                res = pool.map(place, [(k, x, z, r) for k in ("fe", "side") for x in XS for z in ZS], chunksize=2)
            tmp.write_bytes(pickle.dumps(res))
        print(r, "layouts", round(time.time() - t0), "s", flush=True)
        A = sorted((t for k, top in res if k == "fe" for t in top), key=lambda t: -t[0])
        B = sorted((t for k, top in res if k == "side" for t in top), key=lambda t: -t[0])
        _A[:], _B[:] = A, B                                             # the workers inherit them (fork)
        n, best = 0, (-np.inf, -1, -1, "")
        for level in (-8.0, -11.0, -14.0, -17.0, -20.0, -25.0, -30.0):   # only pairs that could beat the level; the first level with a hit is exact
            with Pool(4) as pool:
                got = pool.map(join, [(k, 48, level) for k in range(48)], chunksize=1)
            n += sum(k for _, k in got)
            best = max((b for b, _ in got), key=lambda t: t[0])
            print(r, "level", level, "pairs measured", n, "hit" if best[1] >= 0 else "none", round(time.time() - t0), "s", flush=True)
            if best[1] >= 0:
                break
        s, i, j, why = best
        doc["best"][f"joint room {r}"] = {"slack_mm": round(float(s), 1), "binds": why, "pairs_measured": n, "layouts": [len(A), len(B)],
                                          "fe": {"alone_mm": A[i][0], "shaft": [A[i][1], 0, A[i][2]], "layout": list(A[i][3])},
                                          "side": {"alone_mm": B[j][0], "shaft": [B[j][1], 0, B[j][2]], "layout": list(B[j][3])}}
        print(r, round(time.time() - t0), "s", json.dumps(doc["best"][f"joint room {r}"]), flush=True)
    (f.PKG / "data/pairs.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    picture(doc)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
