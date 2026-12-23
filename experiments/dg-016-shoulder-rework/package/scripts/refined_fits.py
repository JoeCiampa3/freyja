"""dg-016 after round 3 (review 3's main finding): the fits outside the ribs again with the motor's axis free, not one of 14 trial axes.

For each case: the lattice search of scorecard.best_cylinder over 40 axes spread on a hemisphere, then a local search over the centre and the
axis together from the five best. "with mounts" keeps the package's allowance (3 mm on the radius, 3 mm on each end, [design]); "bare" is the
catalog cylinder alone. Two places: "in_the_pocket" (clear of the joint ball at rest only) and "beside_the_fall" (clear of the whole fall
reservation of adr-0025 D8(b)). A local search from a finite set of starts gives a lower bound on the best margin.

Not refereed: written after the last referee round. Review 3's own refinement is the cross-check.

Writes package/data/refined_fits.json.
"""
from __future__ import annotations

import copy
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import layout as lay  # noqa: E402
import scorecard as sc  # noqa: E402
from closures import BIG, MEMBER_R, SMALL  # noqa: E402
from geom import Grid, Shoulder  # noqa: E402
from scorecard import ROOT, Fields, r3, sp  # noqa: E402

OUT = HERE.parent / "data" / "refined_fits.json"
N_AXES, N_POLISH = 40, 5
CASES = [("in_the_pocket", BIG, r, True, False) for r in (0.0, 5.0, 10.0, 15.0, 30.0)] + [("in_the_pocket", BIG, 0.0, False, False), ("in_the_pocket", SMALL, 0.0, True, False)]
CASES += [("beside_the_fall", SMALL, r, True, False) for r in (0.0, 5.0, 10.0, 15.0, 30.0)] + [("beside_the_fall", SMALL, 0.0, False, False)]
CASES += [("beside_the_fall", BIG, r, True, False) for r in (0.0, 15.0, 30.0, 40.0)]
CASES += [("beside_the_fall", SMALL, r, True, True) for r in (0.0, 15.0, 20.0, 30.0)]
W = {}


def hemisphere(n):
    i = np.arange(n) + 0.5
    z = 1 - i / n
    a = np.pi * (1 + 5 ** 0.5) * i
    r = np.sqrt(1 - z * z)
    return np.column_stack([r * np.cos(a), r * np.sin(a), z])


def start():
    s = Shoulder()
    G = Grid(s)
    ctx = sp.Context(ROOT)
    for moved in (False, True):
        s1 = s
        if moved:
            s1 = copy.copy(s)
            s1.sjc = s.sjc + np.array(lay.SCULPT_SHIFT)
            s1.L_clav = float(np.linalg.norm(s1.sjc - s.pivot))
            s1.uc = (s1.sjc - s.pivot) / s1.L_clav
        ko = sp.KeepOut(s1.pivot, s1.sjc, s1.R_B, MEMBER_R, math.radians(lay.FALL_ROT_DEG), sc.STROKE_MEMBER_MM)
        W[moved] = (s1, Fields(s1, G), ko.sdf(G.P).reshape(G.shape).astype(np.float32))
    W["G"] = G
    W["units"] = {k: sc.entry_of(ctx, k) for k in (BIG, SMALL)}


def run(case):
    place, eid, rel, mounts, moved = case
    s, F, res = W[moved]
    G, e = W["G"], W["units"][eid]
    field = F.chest_fixed_outside_ribs(relief=rel)
    if place == "beside_the_fall":
        field = np.minimum(field, res)
    R, L = e["od_mm"] / 2 + (sc.MOUNT_R if mounts else 0.0), e["length_mm"] + (sc.MOUNT_END if mounts else 0.0)
    found = []
    for w in hemisphere(N_AXES):
        m, c = sc.best_cylinder(s, G, field, w, 2 * (R - sc.MOUNT_R), L - sc.MOUNT_END, reach=170.0)
        if c is not None:
            found.append((m, tuple(c), tuple(w)))
    found.sort(reverse=True)
    best = None
    for m, c, w in found[:N_POLISH]:
        c, w = np.array(c), np.array(w)
        e1, e2 = s.frame(w)

        def axis(x, w=w, e1=e1, e2=e2):
            v = w + x[3] / 57.3 * e1 + x[4] / 57.3 * e2
            return v / np.linalg.norm(v)

        def cost(x, c=c):
            return -float(G.sample(field, s.cylinder_points(c + x[:3], axis(x), R, L, step=2.0)).min())
        x = np.zeros(5)
        for size in (6.0, 3.0, 1.0):
            sim = np.vstack([x] + [x + size * np.eye(5)[i] for i in range(5)])
            x = minimize(cost, x, method="Nelder-Mead", options={"initial_simplex": sim, "maxiter": 400, "xatol": 0.05, "fatol": 0.02}).x
        got = (-cost(x), c + x[:3], axis(x))
        if best is None or got[0] > best[0]:
            best = got
    m, c, w = best
    t, h = lay.ball_travel(s, G, rel, {"motor": (c, w, e["od_mm"] / 2, e["length_mm"])})
    row = {"place": place, "unit": eid, "ribs_moved_in_mm": rel, "with_mounts": mounts, "joint_at_the_mesh_shoulder": moved, "margin_mm": r3(m, 1), "centre_mm": np.round(c, 1).tolist(),
           "axis_vector": np.round(w, 4).tolist(), "from_sjc_mm": r3(np.linalg.norm(c - s.sjc), 1), "fall_travel_mm": t, "travel_stops_on": h,
           "cap_kN_for_540J": None if not t else r3(1.25 * 540.0 / (0.6 * lay.FORCE_PER_MEMBER * t / 1000.0) / 1000.0, 0)}
    if place == "beside_the_fall":
        ln = lay.span(s, G, F, c, s.sjc, {})
        row["line_of_sight_to_the_joint"] = {k: ln[k] for k in ("length_mm", "least_clear_mm", "clear", "share_inside_ribs")}
    return row


def main():
    start()
    with Pool(4) as p:                                                    # fork: the workers share the fields
        rows = p.map(run, CASES, chunksize=1)
    OUT.write_text(json.dumps({"n_axes": N_AXES, "n_polish": N_POLISH, "refereed": False, "rows": rows}, indent=1, sort_keys=True, default=float) + "\n")
    for r in rows:
        print(r["place"], r["unit"], r["ribs_moved_in_mm"], "mounts" if r["with_mounts"] else "bare", "mesh joint" if r["joint_at_the_mesh_shoulder"] else "", r["margin_mm"],
              r["centre_mm"], "travel", r["fall_travel_mm"], r["travel_stops_on"], r.get("line_of_sight_to_the_joint", ""))


if __name__ == "__main__":
    main()
