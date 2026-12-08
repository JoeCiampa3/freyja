"""dg-000-toy: the largest right circular cylinder inside the right upper arm's envelope at shell t (the ticket: t = 5 mm, skin only).

Entry points (run from the repo root, with the repo's tools on the path; needs data/envelope/cache/upper_arm_R.npz):

    python experiments/dg-000-toy/package/run.py a1                 A1: straight axis along z, section distance transforms
    python experiments/dg-000-toy/package/run.py a2                 A2: tilted axis refined with the oracle, from A1's result
    python experiments/dg-000-toy/package/run.py check R L X Y Z RX RY   the oracle on one cylinder at the ticket's t
    python experiments/dg-000-toy/package/run.py all                a1 then a2; writes result.json beside this file

Every number printed is in mm, mm^3 or degrees, in the oracle's segment frame (docs/schemas/envelope-oracle.md)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from envelope import field, oracle  # noqa: E402

T_MM = 5.0                       # the ticket's shell thickness (adr-0007 D4 default)
STATION_MM = 1.0                 # [design] station spacing for A1; the oracle samples the surface at 1 mm too
SEG_PATH = ROOT / "data" / "envelope" / "cache" / "upper_arm_R.npz"


def segment():
    return field.Segment.load(SEG_PATH)


def check(seg, r, L, centre, rx=0.0, ry=0.0, t=T_MM):
    res = oracle.clearance(seg, [{"type": "cylinder", "radius": r, "length": L}], [[*centre, rx, ry, 0.0]], required_mm=t)
    return {"feasible": bool(res["feasible"]), "margin_mm": float(res["margin_mm"]), "slab_overrun_mm": float(res["slab_overrun_mm"])}


def a1(seg, t=T_MM):
    """Straight axis parallel to z. For every station s (STATION_MM apart) the allowed radius at each raster point (x, y) is the
    Euclidean distance to the nearest point outside the section's {sd >= t} mask. For an axis through (x, y), a cylinder of radius r
    fits over the stations where allowed >= r; its length is the longest run. Search every (x, y) of the raster near the centre and
    every r on a 0.5 mm grid."""
    stations = np.arange(0.0, seg.length + 1e-9, STATION_MM)
    ref = seg.section(seg.length / 2)
    keep_x = np.abs(ref.x - np.nanmean(ref.x[ref.mask(t).any(1)])) <= 25
    keep_y = np.abs(ref.y - np.nanmean(ref.y[ref.mask(t).any(0)])) <= 25
    allowed = []
    for s in stations:
        sec = seg.section(s)
        m = sec.mask(t)
        d = ndimage.distance_transform_edt(m, sampling=field.SECTION_MM) - field.SECTION_MM / 2 if m.any() else np.zeros(m.shape)
        allowed.append(np.clip(d, 0, None)[np.ix_(keep_x, keep_y)])
    A = np.stack(allowed)                    # (stations, nx, ny)
    xs, ys = ref.x[keep_x], ref.y[keep_y]
    best = None
    for r in np.arange(10.0, A.max() + 1e-9, 0.5):
        ok = A >= r
        # longest run of True along axis 0, per (x, y)
        run = np.zeros(ok.shape[1:], int)
        longest = np.zeros(ok.shape[1:], int)
        end = np.zeros(ok.shape[1:], int)
        for i in range(ok.shape[0]):
            run = np.where(ok[i], run + 1, 0)
            better = run > longest
            longest = np.where(better, run, longest)
            end = np.where(better, i, end)
        i, j = np.unravel_index(np.argmax(longest), longest.shape)
        n = longest[i, j]
        if n < 2:
            continue
        L = (n - 1) * STATION_MM
        s_mid = stations[end[i, j]] - L / 2
        vol = np.pi * r * r * L
        if best is None or vol > best["volume_mm3"]:
            best = {"radius_mm": float(r), "length_mm": float(L), "centre_mm": [float(xs[i]), float(ys[j]), float(seg.z_top - s_mid)],
                    "rx_deg": 0.0, "ry_deg": 0.0, "volume_mm3": float(vol)}
    return confirm(seg, best, t)


def confirm(seg, cand, t=T_MM):
    """Shorten 1 mm at a time (each end alternately) until the oracle says feasible; record what it took."""
    c = dict(cand)
    trimmed = 0
    while c["length_mm"] > 2:
        chk = check(seg, c["radius_mm"], c["length_mm"], c["centre_mm"], c["rx_deg"], c["ry_deg"], t)
        if chk["feasible"]:
            c.update(chk, volume_mm3=float(np.pi * c["radius_mm"] ** 2 * c["length_mm"]), trimmed_mm=trimmed, t_mm=t)
            return c
        c["length_mm"] -= 1.0
        trimmed += 1
    raise RuntimeError(f"no feasible length for {cand}")


def a2(seg, start, t=T_MM, tilts=(-4.0, 0.0, 4.0)):
    """Tilted axis, scored by the oracle itself. The parameters are the centre (x, y, z), the tilts rx, ry and the radius r; for each,
    the length is the longest whole-millimetre L, symmetric about the centre, that the oracle calls feasible (bisection). A compass
    (pattern) search maximises pi r^2 L from each start: A1's optimum re-centred at mid-segment, at every (rx, ry) in `tilts`. Steps
    start at 4 mm / 2 deg / 1 mm of radius and halve when no neighbour improves, down to 0.5 mm / 0.5 deg / 0.25 mm."""
    calls = 0

    def longest(p):
        nonlocal calls
        x, y, z, rx, ry, r = p
        lo, hi = 0, int(seg.length)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            calls += 1
            if check(seg, r, float(mid), [x, y, z], rx, ry, t)["feasible"]:
                lo = mid
            else:
                hi = mid - 1
        return float(lo)

    def score(p):
        L = longest(p)
        return np.pi * p[5] ** 2 * L, L

    x0, y0, _ = start["centre_mm"]
    z_mid = seg.z_top - seg.length / 2
    steps0 = np.array([4.0, 4.0, 4.0, 2.0, 2.0, 1.0])
    floor = np.array([0.5, 0.5, 0.5, 0.5, 0.5, 0.25])
    best = None
    for rx0 in tilts:
        for ry0 in tilts:
            p = np.array([x0, y0, z_mid, rx0, ry0, start["radius_mm"]])
            v, L = score(p)
            steps = steps0.copy()
            while np.any(steps >= floor):
                moved = False
                for k in range(6):
                    if steps[k] < floor[k]:
                        continue
                    for sgn in (1, -1):
                        q = p.copy()
                        q[k] += sgn * steps[k]
                        vq, Lq = score(q)
                        if vq > v + 1e-6:
                            p, v, L, moved = q, vq, Lq, True
                            break
                if not moved:
                    steps = steps / 2
            if best is None or v > best["volume_mm3"]:
                best = {"radius_mm": float(p[5]), "length_mm": L, "centre_mm": [float(c) for c in p[:3]], "rx_deg": float(p[3]),
                        "ry_deg": float(p[4]), "volume_mm3": float(v), "start_tilt_deg": [rx0, ry0]}
    out = confirm(seg, best, t)
    out["oracle_calls"] = calls
    return out


def vertical(seg, t=T_MM):
    """The best strictly z-parallel axis by the oracle itself: centre x in [-4, 8], y in [0, 10] on a 1 mm grid, z at mid-segment and
    +-10 mm, r from 22 to 27 mm in 0.5 mm steps, L the longest feasible whole millimetre by bisection (about 4 min)."""
    def longest(c, r):
        lo, hi = 0, int(seg.length)
        while lo < hi:
            m = (lo + hi + 1) // 2
            if check(seg, r, float(m), c, 0.0, 0.0, t)["feasible"]:
                lo = m
            else:
                hi = m - 1
        return float(lo)
    zm = seg.z_top - seg.length / 2
    best = None
    for x in np.arange(-4.0, 8.01, 1.0):
        for y in np.arange(0.0, 10.01, 1.0):
            for z in (zm - 10, zm, zm + 10):
                for r in np.arange(22.0, 27.01, 0.5):
                    L = longest([x, y, z], r)
                    v = np.pi * r * r * L
                    if best is None or v > best["volume_mm3"]:
                        best = {"radius_mm": float(r), "length_mm": L, "centre_mm": [float(x), float(y), float(z)], "rx_deg": 0.0,
                                "ry_deg": 0.0, "volume_mm3": float(v)}
    return confirm(seg, best, t)


def main(argv):
    seg = segment()
    cmd = argv[0] if argv else "all"
    if cmd == "vertical":
        print("vertical", json.dumps(vertical(seg)))
        return 0
    if cmd == "check":
        r, L, x, y, z, rx, ry = map(float, argv[1:8])
        print(json.dumps({"t_mm": T_MM, **check(seg, r, L, [x, y, z], rx, ry)}, indent=2))
        return 0
    t0 = time.time()
    res1 = a1(seg)
    res1["seconds"] = round(time.time() - t0, 1)
    print("A1", json.dumps(res1))
    if cmd == "a1":
        return 0
    t1 = time.time()
    res2 = a2(seg, res1)
    res2["seconds"] = round(time.time() - t1, 1)
    print("A2", json.dumps(res2))
    if cmd == "all":
        (HERE / "result.json").write_text(json.dumps({"t_mm": T_MM, "a1": res1, "a2": res2}, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
