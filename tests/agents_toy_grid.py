"""The independent check for the agent team's toy goal dg-000-toy (agent team brief 2, G-A5; brief 1, G-A6): a brute-force grid search for
the largest right circular cylinder inside the right upper arm's envelope at shell t, written by Code as a test helper, not taken from the
goal's package.

Method: for each axis direction on a tilt grid (rx, ry) and each axis offset (x, y) on a grid in the plane normal to the axis, and each
radius on a grid, a ring of radius r is sampled every 1 mm along the axis; a slice is good when every ring sample has signed distance
>= t (the field's own trilinear signed distance) and lies inside the slab. The longest run of good slices is the cylinder's length. The
best few candidates are then confirmed with `oracle.clearance` (caps included) and shortened 1 mm at a time until it says feasible."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from envelope import field, oracle  # noqa: E402
import parallel  # noqa: E402

CACHE = ROOT / "data" / "envelope" / "cache" / "upper_arm_R.npz"


def load():
    return field.Segment.load(CACHE)


def _runs(good):
    """(start, length) of the longest run of True."""
    best, start, cur = (0, 0), None, 0
    for i, g in enumerate(good):
        if g:
            if start is None:
                start = i
            cur = i - start + 1
            if cur > best[1]:
                best = (start, cur)
        else:
            start = None
    return best


def _tilt_cands(seg, t, rx, ry, offs, radii, zs, ring, cx, cy, n_ring):
    """The candidates of one axis tilt (rx, ry), in the search's order."""
    z_top, z_bot = seg.z_top, seg.z_top - seg.length
    out = []
    R = Rotation.from_euler("xyz", [rx, ry, 0], degrees=True).as_matrix()
    for ox in offs:
        for oy in offs:
            base = np.array([cx + ox, cy + oy, 0.0])
            for r in radii:
                pts = (ring * r)[None, :, :] + np.stack([np.zeros_like(zs), np.zeros_like(zs), zs], 1)[:, None, :]
                P = pts.reshape(-1, 3) @ R.T + base
                sd = seg.signed_distance(P).reshape(len(zs), n_ring)
                inside = ((P[:, 2] <= z_top) & (P[:, 2] >= z_bot)).reshape(len(zs), n_ring)
                good = np.all((sd >= t) & inside, axis=1)
                s, n = _runs(good)
                if n < 2:
                    break  # larger radii only shrink the run
                L = float(n - 1)
                zc = float(zs[s] + L / 2)
                out.append((np.pi * r * r * L, r, L, rx, ry, base + R @ np.array([0, 0, zc])))
    return out


_UNIT = {}


def _tilt_init(cache, args):
    _UNIT.clear()
    _UNIT.update(args, seg=field.Segment.load(cache))


def _tilt_unit(tilt):
    a = _UNIT
    return _tilt_cands(a["seg"], a["t"], *tilt, a["offs"], a["radii"], a["zs"], a["ring"], a["cx"], a["cy"], a["n_ring"])


def search(seg, t=5.0, tilts=(-6, -3, 0, 3, 6), xy_step=2.0, xy_reach=16.0, radii=None, n_ring=48, keep=8, cache=None):
    """The best `keep` candidates. With `cache` (the .npz `seg` was loaded from), the tilts run in worker processes (tools/parallel, memo 114),
    each loading the field itself, and come back in the serial order."""
    radii = np.arange(14.0, 40.01, 0.5) if radii is None else np.asarray(radii, float)
    z_top, z_bot = seg.z_top, seg.z_top - seg.length
    zs = np.arange(z_bot, z_top + 1e-9, 1.0)
    # the axis passes near the inner field's deepest line: start each tilt from the section Chebyshev centre of the middle station
    ang = np.linspace(0, 2 * np.pi, n_ring, endpoint=False)
    ring = np.stack([np.cos(ang), np.sin(ang), np.zeros_like(ang)], 1)
    mid = seg.section(seg.length / 2)
    try:
        cx, cy = mid.chebyshev(t)[:2]
    except Exception:  # noqa: BLE001
        cx, cy = 0.0, 0.0
    offs = np.arange(-xy_reach, xy_reach + 1e-9, xy_step)
    pairs = [(rx, ry) for rx in tilts for ry in tilts]
    if cache is None:
        per = [_tilt_cands(seg, t, rx, ry, offs, radii, zs, ring, cx, cy, n_ring) for rx, ry in pairs]
    else:
        args = {"t": t, "offs": offs, "radii": radii, "zs": zs, "ring": ring, "cx": cx, "cy": cy, "n_ring": n_ring}
        per = parallel.ordered_map(_tilt_unit, pairs, init=_tilt_init, initargs=(str(cache), args))
    cands = [c for cs in per for c in cs]
    cands.sort(key=lambda c: -c[0])
    return cands[:keep]


def confirm(seg, cand, t=5.0):
    """Shorten the candidate 1 mm at a time (and its radius 0.5 mm at a time once the length is under half) until the oracle says feasible."""
    _, r, L, rx, ry, c = cand
    while r > 1:
        while L > 2:
            res = oracle.clearance(seg, [{"type": "cylinder", "radius": r, "length": L}], [[*c, rx, ry, 0.0]], required_mm=t)
            if res["feasible"]:
                return {"volume_mm3": float(np.pi * r * r * L), "radius_mm": r, "length_mm": L, "pose": [*map(float, c), rx, ry, 0.0],
                        "margin_mm": float(res["margin_mm"])}
            L -= 1.0
        r -= 0.5
        L = cand[2]
    return None


def best(seg=None, t=5.0, **kw):
    if seg is None:
        seg, kw = load(), {"cache": CACHE, **kw}
    out = [confirm(seg, c, t) for c in search(seg, t, **kw)]
    out = [o for o in out if o]
    return max(out, key=lambda o: o["volume_mm3"]) if out else None


if __name__ == "__main__":
    import json
    import time
    t = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
    t0 = time.time()
    b = best(t=t)
    print(json.dumps({"t_mm": t, **(b or {}), "seconds": round(time.time() - t0, 1)}, indent=2))
