"""The checks Joe's review of version 1 asked for (2026-12-22): stop straps over the whole range, bolt edge distances, printed wall thickness.

    python review_checks.py OUT_DIR PLAN      # after occ.py OUT_DIR PLAN; exits 1 if any check fails

Rules: the straps may not cut the pure forward range, nor the side range by more than 0.3 deg up to 11 deg forward (record 0056's stop tolerance); bolt holes in
our own aluminium parts sit at 1.5 d or more, centre to edge; under 1 % of a printed vertebra's surface is thinner than 2 mm.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import Point, Polygon

HERE = Path(__file__).resolve().parent
EDGE_D, WALL, WALL_SHARE, STOP_TOL = 1.5, 2.0, 1.0, 0.3


def rot(fwd, side):
    a, b = -math.radians(fwd), math.radians(side)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])


def straps_of(plan):
    if "straps" in plan:
        return plan["straps"]
    st = json.loads((HERE.parents[1] / "data/spine_bench/l45_layout.json").read_text())["stops"]          # version 1 used the layout's
    get = lambda o: {"upper": o["upper_anchor"]["value"], "lower": o["lower_anchor"]["value"], "taut": o["length_taut"]["value"]}   # noqa: E731
    return {"forward strap": get(st["flexion_strap"]), "side strap left": get(st["side_straps"]["left"]), "side strap right": get(st["side_straps"]["right"])}


def strap_range(straps, ranges):
    ln = lambda k, f, s: np.linalg.norm(rot(f, s) @ np.array(k["upper"]) - np.array(k["lower"])) - k["taut"]          # noqa: E731
    free = lambda f, s: all(ln(k, f, s) <= 1e-3 for k in straps.values())                                              # noqa: E731
    fwd = next((f for f in np.arange(0, 20, 0.01) if not free(f, 0)), 20.0)
    side = {f: [next((s for s in np.arange(0, 8, 0.01) if not free(f, k * s)), 8.0) for k in (-1, 1)] for f in (-ranges["back"], 0, 3, 6, 9, 11, 12.5)}
    corner = min(next((f for f in np.arange(0, 20, 0.01) if not free(f, k * (ranges["side"] - 0.01))), 20.0) for k in (-1, 1))
    ok = fwd >= ranges["forward"] - 0.02 and all(min(v) >= ranges["side"] - STOP_TOL for f, v in side.items() if f <= 11)
    print("straps", "ok " if ok else "BAD", f"pure forward stops at {fwd:.2f}; forward at full side bend {corner:.2f}; side limits left/right",
          {round(f, 1): [round(x, 2) for x in v] for f, v in side.items()})
    return ok


def load(out, name):
    m = trimesh.load(out / (name.replace(" ", "_") + ".stl"))
    m.merge_vertices()
    return m


def frame_of(p0, p1):
    n = np.array(p1, float) - p0
    n /= np.linalg.norm(n)
    x = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0])
    x /= np.linalg.norm(x)
    return n, np.array([x, np.cross(n, x)])


def bolt_edges(out, plan):
    """Every screw against every aluminium part it passes: slice the part across the screw's axis at three depths, take the least distance to the outer edge."""
    size = {"M3": 3, "M4": 4, "M5": 5, "M6": 6}
    alu = {p["name"]: load(out, p["name"]) for p in plan["parts"] if p["material"] == "6061-T6"}
    ok, rows = True, {}
    for p in plan["parts"]:
        d = size.get(p["name"].split()[0])
        if d is None or p["group"] != "screws":
            continue
        shank = max((o[1] for o in p["ops"] if o[0] in ("new", "join")), key=lambda c: math.dist(c["p0"], c["p1"]))
        a, b = np.array(shank["p0"]), np.array(shank["p1"])
        n, B = frame_of(a, b)
        for nm, m in alu.items():
            h = (m.vertices - a) @ n
            lo, hi = max(h.min(), 0), min(h.max(), np.linalg.norm(b - a))
            if hi - lo < 1:
                continue
            for f in (0.15, 0.5, 0.85):
                s = m.section(plane_origin=a + n * (lo + f * (hi - lo)), plane_normal=n)
                if s is None:
                    continue
                loops = [Polygon((np.asarray(q) - a) @ B.T).buffer(0) for q in s.discrete if len(q) > 3]
                body = [q for q in loops if not any(r is not q and r.contains(q) for r in loops)]
                for q in body:
                    e = q.exterior.distance(Point(0, 0))
                    own = any(r is not q and r.contains(Point(0, 0)) for r in loops)
                    near = q.contains(Point(0, 0)) or e < 0.95 * d
                    if near and (own or e < 0.95 * d):
                        k = (nm, " ".join(p["name"].split()[:2]))
                        rows[k] = min(rows.get(k, 99), e / d)
    for (nm, s), r in sorted(rows.items(), key=lambda kv: kv[1]):
        bad = r < EDGE_D - 0.005
        ok &= not bad
        print("bolt", "BAD" if bad else "ok ", nm, "|", s, f"{r:.2f} d")
    return ok


def walls(out):
    ok = True
    for n in ("L4 vertebra", "L5 vertebra"):
        m = load(out, n)
        np.random.seed(0)
        p, f = trimesh.sample.sample_surface(m, 20000)
        nn = m.face_normals[f]
        loc, ri, _ = m.ray.intersects_location(p - nn * 1e-3, -nn, multiple_hits=False)
        t = np.full(len(p), np.inf)
        t[ri] = np.linalg.norm(loc - p[ri], axis=1)
        share = {k: round(100 * float((t < k).mean()), 2) for k in (1, WALL, 3)}
        good = share[WALL] < WALL_SHARE
        ok &= good
        thin = p[t < WALL]
        cells = {}
        for q in np.round(thin / 6) * 6:
            cells[tuple(int(v) for v in q)] = cells.get(tuple(int(v) for v in q), 0) + 1
        print("walls", "ok " if good else "BAD", n, "% of surface thinner than (mm):", share, "where:", sorted(cells.items(), key=lambda kv: -kv[1])[:6])
    return ok


if __name__ == "__main__":
    out, plan = Path(sys.argv[1]), json.loads((HERE / sys.argv[2]).read_text())
    res = [strap_range(straps_of(plan), plan["ranges_deg"]), bolt_edges(out, plan), walls(out)]
    print("straps, bolts, walls:", res)
    sys.exit(0 if all(res) else 1)
