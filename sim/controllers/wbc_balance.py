"""
wbc_balance: the capture-point (DCM) balance law of the whole-body controller (sim/controllers/wbc.py), and the support
polygon it clips to. Pure numpy; no MuJoCo, no files.

The linear inverted pendulum with the centre of mass c at height z above the floor: c'' = w^2 (c - p), w = sqrt(g / z), p the
centre of pressure. The divergent component (capture point) xi = c + c' / w obeys xi' = w (xi - p). Asking for
xi' = -k (xi - xi_ref) gives the centre of pressure to ask for,

    p = xi + (k / w) (xi - xi_ref),

clipped into the support polygon shrunk by a margin; the centre-of-mass acceleration that goes with it is c'' = w^2 (c - p).
xi_ref is the standing reference (the centre of mass at rest over it). M2 and M3 replace xi_ref by the footstep plan's DCM
trajectory and add its feed-forward rate; this law and the clipping stay.
"""
from __future__ import annotations

import math

import numpy as np


def convex_hull(points) -> np.ndarray:
    """Andrew's monotone chain on (n, 2) points -> the hull's vertices counter-clockwise."""
    pts = sorted(map(tuple, np.asarray(points, dtype=float)[:, :2]))
    if len(pts) <= 2:
        return np.array(pts)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return np.array(lower[:-1] + upper[:-1])


def clip_to_polygon(p, hull) -> np.ndarray:
    """p itself when inside the counter-clockwise convex polygon, else the nearest point on its boundary."""
    p = np.asarray(p, dtype=float)
    n = len(hull)
    inside = True
    for i in range(n):
        a, b = hull[i], hull[(i + 1) % n]
        if (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) < 0:
            inside = False
            break
    if inside:
        return p.copy()
    best, best_d = None, math.inf
    for i in range(n):
        a, b = hull[i], hull[(i + 1) % n]
        ab = b - a
        t = min(1.0, max(0.0, float(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-18))))
        q = a + t * ab
        dd = float(np.dot(p - q, p - q))
        if dd < best_d:
            best, best_d = q, dd
    return best


class DCMBalance:
    """params: dcm_gain_per_s (k), cop_margin_m (the shrink of the support polygon the desired centre of pressure is clipped to)."""

    def __init__(self, params, g):
        self.k = float(params["dcm_gain_per_s"])
        self.margin = float(params["dcm_cop_margin_m"])
        self.g = float(g)
        self.last = {}

    def omega(self, com_height_m) -> float:
        return math.sqrt(self.g / max(com_height_m, 0.1))

    def __call__(self, com, com_vel, xi_ref, support_hull, floor_z=0.0) -> np.ndarray:
        """-> the desired horizontal centre-of-mass acceleration (2,). support_hull: counter-clockwise (n, 2) polygon already
        shrunk by the margin."""
        w = self.omega(com[2] - floor_z)
        xi = com[:2] + com_vel[:2] / w
        p = xi + (self.k / w) * (xi - np.asarray(xi_ref[:2]))
        p_clip = clip_to_polygon(p, support_hull)
        self.last = {"xi": xi, "cop_wanted": p, "cop": p_clip, "omega": w}
        return w * w * (com[:2] - p_clip)

