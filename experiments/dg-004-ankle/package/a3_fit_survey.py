"""dg-004-ankle A3: where an ankle drive can sit inside the shank and foot skin. Writes out/a3_fit_survey.json and prints a summary.

Run: python experiments/dg-004-ankle/package/a3_fit_survey.py     (needs data/envelope/cache/shank_R.npz and foot_R.npz: `fy envelope cache pull`)

Every solid keeps a skin margin >= 5 mm (anklegeom.SHELL_MM). Frames, hinge signs and the moved-foot union rule: anklegeom's docstring.

1. sections: shank sections at stations 0..400 step 10 and 409: the largest circle keeping 5 mm (anklegeom.largest_circle, 1 mm raster), its
   difference from cheb_r_t5_mm of data/envelope/shank_R_sections.csv (0.5 mm raster), the largest equal pair (2 mm apart) and the largest second
   circle beside a first of 60 / 66 / 76 / 82 / 91 mm (the housed RI50 / RI60 / RI75-PH / RI70 / RI80-RI85 diameters).
2. inline_bodies: catalog bodies as cylinders, housed (kits: anklegeom.housing's [est.] allowances; integrated units: catalog dimensions) and, for
   kits, bare. Inline: axis along the shank, tilt up to 10 deg about x and y, free centre x, y; across: axis along y or along x, free centre. Each
   station's optimum is found on a coarse surface sample (3 mm) by a grid then a compass search, and the reported margin is the oracle's own
   (tools/envelope/oracle.clearance, 1 mm sampling) at that pose. A pose that leaves the shank slab (above the knee or below the ankle plane) does
   not fit.
3. knee_keepout: a cylinder of radius 42 mm about the knee axis (the shank frame's y axis) is taken (30 mm crank + 12 mm rod end); a body clears it
   when every point is at least 42 mm from the axis (no further gap). Highest centre station to 1 mm and the fit ranges with / without it.
4. stack: two housed kits one above the other, a bypass rod (10 / 12 / 16 mm) beside the lower one. 2-D method (said so in the json): each body is
   vertical (no tilt) and is represented by the intersection of the 5 mm inner sections at every whole-millimetre station along its length (the
   knee keep-out removed from the sections it reaches), so a circle that fits that intersection fits every section; the rod runs the lower body's
   length, 2 mm from its housing and 5 mm from the skin. Margins are 5 mm plus the in-plane slack (in-plane distance >= the 3-D distance, so the
   slack is an upper bound by up to the skin's slope effect). Centre stations on a 5 mm grid; 5 mm axial gap between the bodies.
5. passage: stations 250..400 step 10 and 409. Rods (8 / 10 / 12 / 14 mm) keep 5 mm to the skin; the structural tube keeps 5 mm to the skin and 2 mm
   to each rod. Two rods sit at y_sym +- w/2 with the same x, y_sym linear in station between the largest-circle centres' y at 250 and 409 (the
   section's posterior direction is -x from there), and w >= rod diameter + 2 mm. `per_station`: the rods free at each station (an upper bound: a
   kinked rod); `line`: straight rods (one rod: both end points free, 2 mm then 1 mm grid; two rods: x at each end free, w constant).
6. heel_anchor: foot frame, a pin sphere of radius 8 or 6 mm keeping 5 mm to the foot skin (margin_foot >= r + 5), scanned in x at 0.5 mm, for
   y -30..30 step 5 and z +20..-60 step 5; also in the neutral union (anklegeom.union_margin at pf = ie = 0). Above z = 0 the foot field measures
   the leg's skin (the field is the whole skin); the summary is given over all z and over z <= 0 (the pin in the foot slab).
7. rod_sweep: capsules of 10 and 12 mm from the section-5 line points at station 250 to the heel anchors of section 6 (z <= 0, foot field, 8 mm pin),
   at pf -37 / -20 / 0 / 15 / 27 and ie -20 / 0 / 20: the least anklegeom.union_margin along each rod (oracle capsule sampling, 1 mm).
"""
from __future__ import annotations

import csv
import json
import os
import time
from multiprocessing import Pool

import numpy as np

import anklegeom as g

OUT = g.HERE / "out"
T = g.SHELL_MM
STATIONS_SEC = [float(s) for s in range(0, 401, 10)] + [409.0]
D1S = (60.0, 66.0, 76.0, 82.0, 91.0)
BODIES = ["ri50-kv100", "ri60-kv120", "ri70-kv95", "ri75-ph-kv70-welded", "ri80-v2-kv75", "ri85-ph-kv85-welded", "ri100-kv105", "ro60-kv115-lite",
          "ro80-kv105-lite", "ro100-kv55-lite", "ri115-ph-kv40-welded", "akh70-16-v1-kv41", "akh70-48-v1-kv41", "ake80-8-kv30", "ake90-8-kv35",
          "ak80-64-kv80", "ak70-10-kv100", "ak60-39-v3-kv80"]
STATIONS_BODY = [float(s) for s in range(40, 301, 10)]
TILT_MAX = 10.0
KNEE_R = 42.0
STACK = ["ri50-kv100", "ri60-kv120", "ri70-kv95", "ri75-ph-kv70-welded", "ri80-v2-kv75", "ri85-ph-kv85-welded"]
STACK_RODS = (10.0, 12.0, 16.0)
GAP = 2.0
AXIAL_GAP = 5.0
PASS_ST = [float(s) for s in range(250, 401, 10)] + [409.0]
PASS_RODS = (8.0, 10.0, 12.0, 14.0)
FORCED_W = (20.0, 30.0, 40.0)
HEEL_Y = [float(y) for y in range(-30, 31, 5)]
HEEL_Z = [float(z) for z in range(20, -61, -5)]
PINS = (8.0, 6.0)
SWEEP_PF = (-37.0, -20.0, 0.0, 15.0, 27.0)
SWEEP_IE = (-20.0, 0.0, 20.0)
SWEEP_RODS = (10.0, 12.0)


def r2(x):
    """Round floats to 0.01 mm through nested containers (None and bools kept)."""
    if isinstance(x, dict):
        return {k: r2(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [r2(v) for v in x]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x) + 0.0, 2) + 0.0
    return x


def span(stations, ok):
    s = [st for st, k in zip(stations, ok) if k]
    if not s:
        return None
    contiguous = len(s) == round((max(s) - min(s)) / 10.0) + 1
    return {"from_mm": min(s), "to_mm": max(s), "contiguous": contiguous}


# ---------------------------------------------------------------- 1. sections

def sections() -> dict:
    rows = {}
    with open(g.ROOT / "data" / "envelope" / "shank_R_sections.csv", newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(line for line in fh if not line.startswith("#")):
            rows[round(float(r["s_mm"]))] = float(r["cheb_r_t5_mm"])
    out, diffs = {}, []
    for s in STATIONS_SEC:
        lc = g.largest_circle(s)
        csv_r = rows.get(round(s))
        diff = None if csv_r is None else lc["diameter_mm"] / 2.0 - csv_r
        if diff is not None:
            diffs.append(abs(diff))
        ep = g.equal_pair(s, GAP)
        sc = {f"{d:.0f}": g.second_circle(s, d, GAP) for d in D1S}
        out[f"{s:.0f}"] = {"largest_circle": lc, "csv_cheb_r_t5_mm": csv_r, "radius_minus_csv_mm": diff,
                           "equal_pair": ep, "second_circle": sc}
    return {"by_station": out, "max_abs_radius_diff_vs_csv_mm": max(diffs),
            "note": "radius difference = this module's 1 mm raster (E less half a cell) against the csv's 0.5 mm raster (Section.chebyshev); both use the "
                    "3-D field's in-plane mask sd >= 5 and the segment region. The csv's station 409 row is s = 409.1 (the slab end)."}


# ---------------------------------------------------------------- 2./3. bodies

def _objective(pts, mode, station, keep):
    def f(P):
        poses = np.zeros((len(P), 6))
        poses[:, 0], poses[:, 1], poses[:, 2] = P[:, 0], P[:, 1], -station
        if mode == "inline":
            poses[:, 3], poses[:, 4] = P[:, 2], P[:, 3]
        elif mode == "across_y":
            poses[:, 3] = 90.0
        else:
            poses[:, 4] = 90.0
        m, over = g.shank_margins(pts, poses)
        v = np.where(over > 1e-9, -1000.0 - over, m)
        if keep:
            kc = g.knee_clearance(pts, poses, KNEE_R)
            v = np.where(kc < 0.0, np.minimum(v, -1000.0 + kc), v)
        return v
    return f


def place(od, length, station, mode, keep=False, start=None) -> dict:
    pts = g.cylinder_points(od, length)
    f = _objective(pts, mode, station, keep)
    cx, cy = g.largest_circle(station)["centre_mm"] if start is None else start[:2]
    xs = np.arange(-15.0, 15.1, 3.0)
    grid = np.array([[cx + a, cy + b] for a in xs for b in xs])
    if mode == "inline":
        grid = np.hstack([grid, np.zeros((len(grid), 2))])
    if start is not None:
        grid = np.vstack([grid, np.asarray(start, float)[None, :grid.shape[1]]])
    v = f(grid)
    x0 = grid[int(np.argmax(v))]
    if mode == "inline":
        x, _ = g.pattern_search(f, x0, [2.0, 2.0, 2.5, 2.5], [-120, -90, -TILT_MAX, -TILT_MAX], [150, 70, TILT_MAX, TILT_MAX])
        pose = [x[0], x[1], -station, x[2], x[3], 0.0]
    else:
        x, _ = g.pattern_search(f, x0, [2.0, 2.0], [-120, -90], [150, 70])
        pose = [x[0], x[1], -station, 90.0 if mode == "across_y" else 0.0, 90.0 if mode == "across_x" else 0.0, 0.0]
    o = g.oracle_margin(od, length, pose)
    kc = float(g.knee_clearance(g.cylinder_points(od, length, 1.0), np.array([pose]), KNEE_R)[0])
    fits = o["slab_overrun_mm"] <= 1e-9
    return {"margin_mm": o["margin_mm"] if fits else None, "raw_margin_mm": o["margin_mm"], "slab_overrun_mm": o["slab_overrun_mm"],
            "centre_mm": [pose[0], pose[1]], "tilt_deg": [pose[3], pose[4]] if mode == "inline" else None, "knee_clearance_mm": kc,
            "binding_station_mm": o["station_mm"]}


def ok(r, req):
    return r["margin_mm"] is not None and r["margin_mm"] >= req


def body_task(args):
    eid, variant = args
    m = g.motor("cubemars-" + eid)
    od, length = g.housing(m) if variant == "housed" else (m["od_mm"], m["length_mm"])
    res = {"od_mm": od, "length_mm": length, "category": m["category"], "mass_kg": m["mass_kg"]}
    for mode in ("inline", "across_y", "across_x"):
        per = {}
        for s in STATIONS_BODY:
            per[s] = place(od, length, s, mode)
        rr = {"by_station": {f"{s:.0f}": per[s] for s in STATIONS_BODY},
              "stations_5mm": span(STATIONS_BODY, [ok(per[s], 5.0) for s in STATIONS_BODY]),
              "stations_3mm": span(STATIONS_BODY, [ok(per[s], 3.0) for s in STATIONS_BODY])}
        good = [s for s in STATIONS_BODY if per[s]["margin_mm"] is not None]
        if good:
            b = max(good, key=lambda s: per[s]["margin_mm"])
            rr["best"] = {"station_mm": b, **per[b]}
        else:
            rr["best"] = None
        res[mode] = rr
    if variant == "housed":
        per = {}
        free = res["inline"]["by_station"]
        for s in STATIONS_BODY:
            r = free[f"{s:.0f}"]
            if r["knee_clearance_mm"] >= 0.0:
                per[s] = r
            else:
                st = r["centre_mm"] + (r["tilt_deg"] or [0.0, 0.0])
                per[s] = place(od, length, s, "inline", keep=True, start=st)
        okk = {s: ok(per[s], 5.0) and per[s]["knee_clearance_mm"] >= 0.0 for s in STATIONS_BODY}
        first = next((s for s in STATIONS_BODY if okk[s]), None)
        highest = None
        if first is not None:
            highest = {"station_mm": first, **per[first]}
            lo = first - 9.0 if first > STATIONS_BODY[0] else max(length / 2.0, first - 30.0)
            for s in np.arange(first - 1.0, lo - 1e-9, -1.0):
                r = place(od, length, float(s), "inline", keep=True, start=per[first]["centre_mm"] + (per[first]["tilt_deg"] or [0.0, 0.0]))
                if ok(r, 5.0) and r["knee_clearance_mm"] >= 0.0:
                    highest = {"station_mm": float(s), **r}
                elif first > STATIONS_BODY[0]:
                    continue
                else:
                    break
        res["knee_keepout"] = {"by_station": {f"{s:.0f}": per[s] for s in STATIONS_BODY}, "highest_station": highest,
                               "stations_5mm_with": span(STATIONS_BODY, [okk[s] for s in STATIONS_BODY]),
                               "stations_3mm_with": span(STATIONS_BODY, [ok(per[s], 3.0) and per[s]["knee_clearance_mm"] >= 0.0 for s in STATIONS_BODY]),
                               "stations_5mm_without": res["inline"]["stations_5mm"], "stations_3mm_without": res["inline"]["stations_3mm"]}
    return eid, variant, res


# ---------------------------------------------------------------- 4. stack

class Slices:
    """sd and region of the shank section at whole-millimetre stations, computed once."""

    def __init__(self):
        self.cache = {}
        self.base = g.plane(0.0)

    def get(self, s: int):
        if s not in self.cache:
            p = g.Plane(float(s))
            self.cache[s] = (p.sd >= T) & p.region
        return self.cache[s]

    def window(self, top: float, bottom: float, keep: bool = True) -> np.ndarray:
        X = self.base.X
        m = np.ones(X.shape, bool)
        for s in range(int(round(top)), int(round(bottom)) + 1):
            k = self.get(max(0, min(409, s)))
            if keep and s < KNEE_R:
                k = k & (np.abs(X) >= np.sqrt(KNEE_R ** 2 - s ** 2))
            m &= k
        return g.signed_edt(m)


def stack(sl: Slices) -> dict:
    X, Y = sl.base.X, sl.base.Y
    bodies = {}
    for eid in STACK:
        od, length = g.housing(g.motor("cubemars-" + eid))
        r = od / 2.0
        cs = np.arange(np.ceil(length / 2.0 / 5.0) * 5.0, 409.0 - length / 2.0 + 1e-9, 5.0)
        up, low = {}, {}
        for c in cs:
            E = sl.window(c - length / 2.0, c + length / 2.0)
            i = int(np.argmax(E))
            up[float(c)] = (float(E.flat[i] - r), [float(X.flat[i]), float(Y.flat[i])])
            F, h, arg = g.second_room(E, X, Y, r, GAP, fit_min=min(r, float(E.max()) - 1.0))     # a body that does not fit is still ranked (negative slack)
            low[float(c)] = (E.ravel()[F] - r, h, F, arg) if len(F) else None
        bodies[eid] = {"od": od, "len": length, "up": up, "low": low}
    out = {"method": "2-D: intersection of the 5 mm inner sections at every whole-mm station along each body (vertical bodies, no tilt), centre stations "
                     "on a 5 mm grid; margin = 5 mm + in-plane slack. Not a 3-D oracle search.", "pairs": {}}
    for ue in STACK:
        for le in STACK:
            U, L = bodies[ue], bodies[le]
            for rod in STACK_RODS:
                rho = rod / 2.0
                lowbest = {}
                for c, v in L["low"].items():
                    if v is None:
                        continue
                    sl_body, h, F, arg = v
                    w = np.minimum(sl_body, h - rho)
                    k = int(np.argmax(w))
                    lowbest[c] = (float(w[k]), float(sl_body[k]), float(h[k] - rho), [float(X.flat[F[k]]), float(Y.flat[F[k]])],
                                  [float(X.flat[arg[k]]), float(Y.flat[arg[k]])])
                best = None
                for cu, (su, cen_u) in U["up"].items():
                    for cl, lb in lowbest.items():
                        if cu + U["len"] / 2.0 + AXIAL_GAP > cl - L["len"] / 2.0 + 1e-9:
                            continue
                        worst = min(su, lb[0])
                        if best is None or worst > best["worst_margin_mm"] - T + 1e-9:
                            best = {"worst_margin_mm": T + worst, "upper": {"station_mm": cu, "centre_mm": cen_u, "margin_mm": T + su},
                                    "lower": {"station_mm": cl, "centre_mm": lb[3], "margin_mm": T + lb[1]},
                                    "rod": {"centre_mm": lb[4], "margin_mm": T + lb[2]}}
                key = f"{ue} over {le}, rod {rod:.0f}"
                out["pairs"][key] = {"feasible": best is not None and best["worst_margin_mm"] >= T, "best": best}
    return out


# ---------------------------------------------------------------- 5. passage

def passage() -> dict:
    planes = [g.plane(s) for s in PASS_ST]
    X, Y, xg, yg = planes[0].X, planes[0].Y, planes[0].x, planes[0].y
    nx, ny = X.shape
    S0, S1 = PASS_ST[0], PASS_ST[-1]
    lc0, lc1 = g.largest_circle(S0)["centre_mm"], g.largest_circle(S1)["centre_mm"]
    frac = np.array([(s - S0) / (S1 - S0) for s in PASS_ST])
    ysym = lc0[1] + frac * (lc1[1] - lc0[1])
    res = {"stations_mm": PASS_ST, "y_sym_mm": [float(v) for v in ysym], "no_rod": {}, "one_rod": {}, "two_rods": {}}
    tube0 = [float(2.0 * P.E.max()) for P in planes]
    k0 = int(np.argmin(tube0))
    res["no_rod"] = {"tube_mm": tube0, "binding_station_mm": PASS_ST[k0], "binding_tube_mm": tube0[k0]}

    def idx(x, y):
        return np.clip(np.rint((x - xg[0]) / g.GRID_MM).astype(int), 0, nx - 1), np.clip(np.rint((y - yg[0]) / g.GRID_MM).astype(int), 0, ny - 1)

    for rod in PASS_RODS:
        rho = rod / 2.0
        hmaps, per = [], []
        for P in planes:
            F, h, arg = g.second_room(P.E, X, Y, rho, GAP)
            hm = np.full(X.size, -np.inf)
            hm[F] = h
            hmaps.append(hm.reshape(X.shape))
            per.append(float(2.0 * max(h.max(), 0.0)) if len(F) else None)
        perv = [v if v is not None else -1.0 for v in per]
        kb = int(np.argmin(perv))
        # straight rod: coarse 2 mm grid of both end points, then 1 mm refinement
        c0 = np.flatnonzero(np.isfinite(hmaps[0]).ravel())
        c1 = np.flatnonzero(np.isfinite(hmaps[-1]).ravel())
        c0 = c0[((c0 // ny) % 2 == 0) & ((c0 % ny) % 2 == 0)]
        c1 = c1[((c1 // ny) % 2 == 0) & ((c1 % ny) % 2 == 0)]
        x0, y0, x1, y1 = X.ravel()[c0], Y.ravel()[c0], X.ravel()[c1], Y.ravel()[c1]

        def line_eval(ax, ay, bx, by):
            v = np.full(ax.shape, np.inf)
            for f, hm in zip(frac, hmaps):
                i, j = idx(ax + f * (bx - ax), ay + f * (by - ay))
                v = np.minimum(v, hm[i, j])
            return v

        best = (-np.inf, None)
        cand = []
        for a in range(len(c0)):
            v = line_eval(np.full(len(c1), x0[a]), np.full(len(c1), y0[a]), x1, y1)
            j = int(np.argmax(v))
            cand.append((float(v[j]), a, j))
        cand.sort(key=lambda t: -t[0])
        top = cand[:20]
        refined = []
        d = np.arange(-2.0, 2.1, 1.0)
        D = np.array(np.meshgrid(d, d, d, d, indexing="ij")).reshape(4, -1)
        for _, a, j in top:
            ax, ay, bx, by = x0[a] + D[0], y0[a] + D[1], x1[j] + D[2], y1[j] + D[3]
            v = line_eval(ax, ay, bx, by)
            for k in range(len(v)):
                refined.append((float(v[k]), float(ax[k]), float(ay[k]), float(bx[k]), float(by[k])))
        vbest = max(r[0] for r in refined)
        near = [r for r in refined if r[0] >= vbest - 0.5]
        chosen = min(near, key=lambda r: (r[1], -r[0], r[2], r[3], r[4]))       # the most posterior point at station 250 among lines within 0.5 mm of the best
        _, ax, ay, bx, by = chosen
        tubes = []
        for f, hm in zip(frac, hmaps):
            i, j = idx(np.array([ax + f * (bx - ax)]), np.array([ay + f * (by - ay)]))
            tubes.append(float(2.0 * hm[i[0], j[0]]))
        kl = int(np.argmin(tubes))
        res["one_rod"][f"{rod:.0f}"] = {
            "per_station": {"tube_mm": per, "binding_station_mm": PASS_ST[kb], "binding_tube_mm": per[kb]},
            "line": {"tube_mm": tubes, "binding_station_mm": PASS_ST[kl], "binding_tube_mm": tubes[kl], "best_binding_tube_mm": 2.0 * vbest,
                     "point_250_mm": [ax, ay, -S0], "point_409_mm": [bx, by, -S1],
                     "choice": "the most posterior station-250 point among straight lines whose binding tube is within 0.5 mm (diameter 1 mm) of the best"}}
        # two rods: x per station on the 1 mm grid, spacing w on a 1 mm grid
        ws = np.arange(rod + 2.0, 80.0 + 1e-9, 1.0)
        T2 = np.full((len(PASS_ST), nx, len(ws)), -np.inf)
        for si, P in enumerate(planes):
            Pi = np.flatnonzero(P.E.ravel() > 0.0)
            px, py, pe = X.ravel()[Pi], Y.ravel()[Pi], P.E.ravel()[Pi]
            for wi, w in enumerate(ws):
                ya, yb = ysym[si] + w / 2.0, ysym[si] - w / 2.0
                _, ja = idx(np.zeros(1), np.array([ya]))
                _, jb = idx(np.zeros(1), np.array([yb]))
                okx = np.flatnonzero((P.E[:, ja[0]] >= rho) & (P.E[:, jb[0]] >= rho))
                if len(okx) == 0:
                    continue
                xr = xg[okx]
                da = np.hypot(xr[:, None] - px[None, :], ya - py[None, :])
                db = np.hypot(xr[:, None] - px[None, :], yb - py[None, :])
                v = np.minimum(pe[None, :], np.minimum(da, db) - rho - GAP).max(axis=1)
                T2[si, okx, wi] = v
        per_w = T2.max(axis=1).min(axis=0)          # rods free per station: binding over stations of the best x, per w
        wb = int(np.argmax(per_w))
        per2 = T2[:, :, wb].max(axis=1)

        def two_line(wi):
            best = (-np.inf, None, None)
            for i0 in range(nx):
                xs1 = np.arange(nx)
                v = np.full(nx, np.inf)
                for si, f in enumerate(frac):
                    ii = np.clip(np.rint(i0 + f * (xs1 - i0)).astype(int), 0, nx - 1)
                    v = np.minimum(v, T2[si, ii, wi])
                j = int(np.argmax(v))
                if not np.isfinite(v[j]):
                    continue
                if v[j] > best[0] + 1e-9 or (abs(v[j] - best[0]) <= 1e-9 and best[1] is not None and xg[i0] < xg[best[1]]):
                    best = (float(v[j]), i0, j)
            return best

        lines = {}
        wbl, lbest = None, (-np.inf, None, None)
        for wi in range(len(ws)):
            b = two_line(wi)
            if b[0] > lbest[0] + 1e-9:
                wbl, lbest = wi, b

        def line_record(wi, b):
            if b[1] is None or not np.isfinite(b[0]):
                return {"feasible": False}
            tubes = []
            for si, f in enumerate(frac):
                ii = int(np.clip(np.rint(b[1] + f * (b[2] - b[1])), 0, nx - 1))
                tubes.append(float(2.0 * T2[si, ii, wi]))
            k = int(np.argmin(tubes))
            return {"feasible": True, "spacing_mm": float(ws[wi]), "tube_mm": tubes, "binding_station_mm": PASS_ST[k], "binding_tube_mm": tubes[k],
                    "x_250_mm": float(xg[b[1]]), "x_409_mm": float(xg[b[2]]),
                    "points_250_mm": [[float(xg[b[1]]), float(ysym[0] + ws[wi] / 2.0), -S0], [float(xg[b[1]]), float(ysym[0] - ws[wi] / 2.0), -S0]]}

        forced = {}
        for wf in FORCED_W:
            wi = int(np.argmin(np.abs(ws - wf)))
            if abs(ws[wi] - wf) > 1e-9:
                forced[f"{wf:.0f}"] = {"feasible": False, "why": "spacing below rod diameter + 2 mm"}
                continue
            ps = T2[:, :, wi].max(axis=1)
            k = int(np.argmin(ps))
            forced[f"{wf:.0f}"] = {"per_station_binding_tube_mm": float(2.0 * ps[k]) if np.isfinite(ps[k]) else None,
                                   "per_station_binding_station_mm": PASS_ST[k], "line": line_record(wi, two_line(wi))}
        res["two_rods"][f"{rod:.0f}"] = {
            "per_station": {"spacing_mm": float(ws[wb]), "tube_mm": [float(2 * v) if np.isfinite(v) else None for v in per2],
                            "binding_station_mm": PASS_ST[int(np.argmin(per2))], "binding_tube_mm": float(2 * per_w[wb]) if np.isfinite(per_w[wb]) else None},
            "line": line_record(wbl, lbest) if wbl is not None else {"feasible": False},
            "forced_spacing": forced}
    return res


# ---------------------------------------------------------------- 6. heel anchor

def heel_anchor() -> dict:
    xs = np.arange(-76.0, 184.0, 0.5)
    out = {}
    for pin in PINS:
        need = pin + T
        for field in ("foot", "union"):
            table = {}
            for y in HEEL_Y:
                row = {}
                for z in HEEL_Z:
                    p = np.column_stack([xs, np.full_like(xs, y), np.full_like(xs, z)])
                    m = g.margin_foot(p) if field == "foot" else g.union_margin(g.foot_to_shank(p))
                    okx = xs[m >= need]
                    row[f"{z:.0f}"] = None if len(okx) == 0 else {"x_post_mm": float(okx.min()), "x_ant_mm": float(okx.max())}
                table[f"{y:.0f}"] = row

            def lever(ys, zmax):
                best = None
                for z in HEEL_Z:
                    if z > zmax:
                        continue
                    vals = [table[f"{y:.0f}"][f"{z:.0f}"] for y in ys]
                    if any(v is None for v in vals):
                        continue
                    lv = min(-v["x_post_mm"] for v in vals)
                    if lv > 0 and (best is None or lv > best["lever_mm"]):
                        best = {"lever_mm": lv, "z_mm": z}
                return best

            summ = {}
            for zmax, tag in ((99.0, "all_z"), (0.0, "z_le_0")):
                summ[tag] = {"y0": lever([0.0], zmax), **{f"pair_pm{k:.0f}": lever([k, -k], zmax) for k in (15.0, 20.0, 25.0)}}
            out[f"pin_r{pin:.0f}_{field}"] = {"required_margin_mm": need, "table": table, "summary": summ}
    return out


# ---------------------------------------------------------------- 7. rod sweep

def capsule_along(a, b, dia):
    from envelope import oracle
    v = np.asarray(b, float) - np.asarray(a, float)
    L = float(np.linalg.norm(v))
    u = v / L
    pts = oracle.sample_shape({"type": "capsule", "diameter": dia, "length": L})
    z = np.array([0.0, 0.0, 1.0])
    k = np.cross(z, u)
    s, c = np.linalg.norm(k), float(z @ u)
    if s < 1e-12:
        R = np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    else:
        k = k / s
        K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        R = np.eye(3) + s * K + (1 - c) * K @ K
    return pts @ R.T + (np.asarray(a, float) + np.asarray(b, float)) / 2.0, L


def sweep_one(upper, anchor_foot, dia) -> dict:
    poses = {}
    worst = None
    for pf in SWEEP_PF:
        for ie in SWEEP_IE:
            A = g.foot_to_shank(anchor_foot, pf, ie)[0]
            pts, L = capsule_along(upper, A, dia)
            m = g.union_margin(pts, pf, ie)
            j = int(np.argmin(m))
            u = (A - np.asarray(upper, float)) / L
            tpos = float((pts[j] - np.asarray(upper, float)) @ u / L)
            pf_pt = g.shank_to_foot(pts[j:j + 1], pf, ie)[0]
            shank, foot = g.segments()
            in_s, in_f = -shank.length <= pts[j, 2] <= 0.0, -foot.length <= pf_pt[2] <= 0.0
            body = "both" if in_s and in_f else "shank" if in_s else "foot" if in_f else "neither"
            rec = {"margin_mm": float(m[j]), "along_rod_fraction": tpos, "binding_station_mm": float(-pts[j, 2]), "binding_point_mm": pts[j].tolist(),
                   "binding_body_slab": body, "rod_length_mm": L}
            poses[f"pf{pf:+.0f}_ie{ie:+.0f}"] = rec
            if worst is None or rec["margin_mm"] < worst["margin_mm"]:
                worst = {"pose": f"pf{pf:+.0f}_ie{ie:+.0f}", **rec}
    return {"by_pose": poses, "worst": worst, "passes_5mm": worst["margin_mm"] >= T}


def rod_sweep(pas: dict, heel: dict) -> dict:
    out = {"rule": "anklegeom.union_margin (union of the rigid shank and foot bodies, the stated ASSUMPTION)", "single": {}, "pair": {}}
    s0 = heel["pin_r8_foot"]["summary"]["z_le_0"]["y0"]
    xa = heel["pin_r8_foot"]["table"]["0"][f"{s0['z_mm']:.0f}"]["x_post_mm"]
    anchor0 = [xa, 0.0, s0["z_mm"]]
    out["single_anchor_foot_mm"] = anchor0
    pr = None
    for pin, tag in ((8.0, "pin_r8_foot"), (6.0, "pin_r6_foot")):
        p = heel[tag]["summary"]["z_le_0"]["pair_pm20"]
        if p is not None:
            pr = (pin, p)
            break
    if pr is None:
        p = heel["pin_r6_foot"]["summary"]["z_le_0"]["pair_pm15"]
        pr = (6.0, p) if p is not None else None
        out["pair_anchor_note"] = "no pin keeps 5 mm at y = +-20 (8 or 6 mm); the pair uses y = +-15, 6 mm pin" if p is not None else "no pair anchor found"
        ypair = 15.0
    else:
        ypair = 20.0
    for rod in SWEEP_RODS:
        line = pas["one_rod"][f"{rod:.0f}"]["line"]
        out["single"][f"{rod:.0f}"] = {"upper_mm": line["point_250_mm"], **sweep_one(line["point_250_mm"], anchor0, rod)}
        if pr is not None:
            tw = pas["two_rods"][f"{rod:.0f}"]["line"]
            if not tw.get("feasible"):
                out["pair"][f"{rod:.0f}"] = {"feasible": False, "why": "no two-rod line at station 250"}
                continue
            xa = -pr[1]["lever_mm"]
            anchors = [[xa, ypair, pr[1]["z_mm"]], [xa, -ypair, pr[1]["z_mm"]]]
            ups = sorted(tw["points_250_mm"], key=lambda p: -p[1])
            recs = [sweep_one(u, a, rod) for u, a in zip(ups, anchors)]
            w = min(recs, key=lambda r: r["worst"]["margin_mm"])
            out["pair"][f"{rod:.0f}"] = {"pin_radius_mm": pr[0], "anchors_foot_mm": anchors, "uppers_mm": ups,
                                         "rods": {"+y": recs[0], "-y": recs[1]}, "worst": w["worst"], "passes_5mm": w["passes_5mm"]}
    return out


# ---------------------------------------------------------------- main

def main() -> None:
    t0 = time.time()
    res = {"schema": "dg-004-ankle-a3/1", "shell_mm": T, "ajc_shank_frame_mm": g.ajc().tolist(), "knee_keepout_radius_mm": KNEE_R}
    tasks = [(e, "housed") for e in BODIES] + [(e, "bare") for e in BODIES if g.motor("cubemars-" + e)["gearless"]]
    with Pool(int(os.environ.get("A3_WORKERS", "4"))) as pool:
        async_bodies = pool.map_async(body_task, tasks, chunksize=1)
        res["sections"] = sections()
        sl = Slices()
        res["stack"] = stack(sl)
        res["passage"] = passage()
        res["heel_anchor"] = heel_anchor()
        res["rod_sweep"] = rod_sweep(res["passage"], res["heel_anchor"])
        body_out = async_bodies.get()
    ib = {}
    for eid, variant, r in body_out:
        ib.setdefault(eid, {})[variant] = {k: v for k, v in r.items() if k != "knee_keepout"}
        if "knee_keepout" in r:
            res.setdefault("knee_keepout", {})[eid] = r["knee_keepout"]
    res["inline_bodies"] = ib
    res = r2(res)
    OUT.mkdir(exist_ok=True)
    (OUT / "a3_fit_survey.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    summary(res)
    print(f"run time {time.time() - t0:.0f} s")


def fmt_span(sp):
    return "none" if sp is None else f"{sp['from_mm']:.0f}..{sp['to_mm']:.0f}" + ("" if sp["contiguous"] else "*")


def summary(res: dict) -> None:
    sec = res["sections"]
    print(f"1 sections (5 mm inner): largest circle dia / equal pair dia / d2 beside d1 = {', '.join(f'{d:.0f}' for d in D1S)}; "
          f"max |r - csv cheb_r_t5| = {sec['max_abs_radius_diff_vs_csv_mm']:.2f} mm")
    for s in ("0", "50", "100", "150", "200", "250", "300", "350", "400", "409"):
        v = sec["by_station"][s]
        d2 = " ".join("-" if v["second_circle"][k] is None else f"{v['second_circle'][k]['d2_mm']:.0f}" for k in v["second_circle"])
        print(f"   s {s:>3}: circle {v['largest_circle']['diameter_mm']:5.1f} at ({v['largest_circle']['centre_mm'][0]:+.0f},{v['largest_circle']['centre_mm'][1]:+.0f})"
              f"  pair {v['equal_pair']['d_mm'] if v['equal_pair'] else 0:5.1f}  d2: {d2}")
    print("2/3 bodies, inline housed: 5 mm span | 3 mm span | best margin@station (tilt) | with knee keep-out: 5 mm span, highest station; bare 5 mm span; across-y / across-x best")
    for eid in BODIES:
        h = res["inline_bodies"][eid]["housed"]
        b = res["inline_bodies"][eid].get("bare")
        kk = res["knee_keepout"][eid]
        best = h["inline"]["best"]
        bs = "none" if best is None else f"{best['margin_mm']:5.1f}@{best['station_mm']:.0f} ({best['tilt_deg'][0]:+.0f},{best['tilt_deg'][1]:+.0f})"
        hi = kk["highest_station"]
        ac = " / ".join("-" if h[m]["best"] is None else f"{h[m]['best']['margin_mm']:.1f}@{h[m]['best']['station_mm']:.0f}" for m in ("across_y", "across_x"))
        print(f"   {eid:21} {h['od_mm']:5.1f}x{h['length_mm']:4.1f} {fmt_span(h['inline']['stations_5mm']):>8} | {fmt_span(h['inline']['stations_3mm']):>8} | {bs:20} | "
              f"{fmt_span(kk['stations_5mm_with']):>8} {('-' if hi is None else format(hi['station_mm'], '.0f')):>4} | "
              f"bare {('=' if b is None else fmt_span(b['inline']['stations_5mm'])):>8} | {ac}")
    print("4 stack (2-D, housed, rod 10/12/16): worst margin of the best placement (feasible if >= 5)")
    for ue in STACK:
        cells = []
        for le in STACK:
            vals = []
            for rod in STACK_RODS:
                p = res["stack"]["pairs"][f"{ue} over {le}, rod {rod:.0f}"]
                vals.append("-" if p["best"] is None else f"{p['best']['worst_margin_mm']:.1f}")
            cells.append("/".join(vals))
        print(f"   {ue[:8]:8} over " + "  ".join(f"{le[:5]}:{c}" for le, c in zip(STACK, cells)))
    pa = res["passage"]
    print(f"5 passage 250..409: no rod, binding tube {pa['no_rod']['binding_tube_mm']:.1f} at {pa['no_rod']['binding_station_mm']:.0f}")
    for rod in PASS_RODS:
        o, t2 = pa["one_rod"][f"{rod:.0f}"], pa["two_rods"][f"{rod:.0f}"]
        ln = t2["line"]
        fs = " ".join(f"w{k}:" + ("-" if not v.get("line", {}).get("feasible") else f"{v['line']['binding_tube_mm']:.0f}") for k, v in t2["forced_spacing"].items())
        print(f"   rod {rod:.0f}: one rod tube {o['per_station']['binding_tube_mm']:.1f}@{o['per_station']['binding_station_mm']:.0f} free, "
              f"{o['line']['binding_tube_mm']:.1f}@{o['line']['binding_station_mm']:.0f} line; two rods free "
              f"{t2['per_station']['binding_tube_mm'] or 0:.1f}@{t2['per_station']['binding_station_mm']:.0f} (w {t2['per_station']['spacing_mm']:.0f}), line "
              + ("-" if not ln.get("feasible") else f"{ln['binding_tube_mm']:.1f}@{ln['binding_station_mm']:.0f} (w {ln['spacing_mm']:.0f})") + f"; forced line {fs}")
    print("6 heel anchor: lever behind the ankle axis (mm) at y=0 / pair +-15 / +-20 / +-25 (z of it), all z | z <= 0")
    for k, v in res["heel_anchor"].items():
        parts = []
        for tag in ("all_z", "z_le_0"):
            s = v["summary"][tag]
            parts.append(" ".join("-" if s[n] is None else f"{s[n]['lever_mm']:.1f}({s[n]['z_mm']:.0f})" for n in ("y0", "pair_pm15", "pair_pm20", "pair_pm25")))
        print(f"   {k:14} {parts[0]}  |  {parts[1]}")
    rs = res["rod_sweep"]
    print(f"7 rod sweep (union rule), single anchor {rs['single_anchor_foot_mm']}: " + (rs.get("pair_anchor_note") or ""))
    for rod in SWEEP_RODS:
        s = rs["single"][f"{rod:.0f}"]["worst"]
        line = f"   rod {rod:.0f}: single worst {s['margin_mm']:.1f} at {s['pose']} (t={s['along_rod_fraction']:.2f}, station {s['binding_station_mm']:.0f}, {s['binding_body_slab']})"
        p = rs["pair"].get(f"{rod:.0f}")
        if p and "worst" in p:
            w = p["worst"]
            line += f"; pair worst {w['margin_mm']:.1f} at {w['pose']} (t={w['along_rod_fraction']:.2f}, station {w['binding_station_mm']:.0f}, {w['binding_body_slab']})"
        print(line)
        neutral = rs["single"][f"{rod:.0f}"]["by_pose"]["pf+0_ie+0"]["margin_mm"]
        print(f"      single at neutral {neutral:.1f}; by pf (ie 0): " + ", ".join(
            f"{pf:+.0f}:{rs['single'][f'{rod:.0f}']['by_pose'][f'pf{pf:+.0f}_ie+0']['margin_mm']:.1f}" for pf in SWEEP_PF))


if __name__ == "__main__":
    main()
