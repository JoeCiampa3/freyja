"""The spine as placeholder volumes per zone (memo 115, Joe's choice of 2026-12-12): one vertical cylinder per vertebra, T1 to L5, from the fitted
skeleton (memos 108, 112c, 113b), grown by a route allowance. It replaces the pinned spine modules of data/envelope/reservations.yaml and the
corridor column as the spine volume the shoulder and fall analyses read.

Zones (Joe, spine design, 2026-12-12): the neck (C1 to C7, not placed here: the cervicothoracic split holds the neck units), the cage block T1 to
T9 (rigid with the ribcage by default), the junction T10 to L1 (flex, side bend, twist) and the lumbar L2 to L5. No route is assumed: discrete
joints, a continuum and printed vertebrae with rubber discs all occupy the vertebrae's own footprint (bodies, arches, processes: the stops,
shells and tendon levers sit there), so a level's keep-out is the smallest circle around the fitted vertebra seen from above, grown by
ALLOWANCE_MM on every side. Its height runs from halfway to the level above to halfway to the level below (each end takes half a spacing).

A cylinder is a coarse shape for a vertebra (a vertebra is about as deep as it is wide, with corners the circle covers); it is what every
reader of the reservations already handles (vertical cylinders). Frame: the CAD workbench (ISB, mm: x anterior, y up, z right).
"""
from __future__ import annotations

import numpy as np

LEVELS = [f"T{i}" for i in range(1, 13)] + [f"L{i}" for i in range(1, 6)]
ZONES = {"cage_block": LEVELS[0:9], "junction": LEVELS[9:13], "lumbar": LEVELS[13:17]}
ZONES_NOT_PLACED = {"neck": "C1 to C7: the head and neck segment; the cervicothoracic split carries the neck units"}
ALLOWANCE_SENSITIVITY_MM = (0.0, 5.0, 10.0)   # reported beside it (spine_column.json), not used to place anything
ALLOWANCE_MM = 10.0          # Joe chose 2026-12-12 (memo 115 plan, option A): room around the bone for shells, stops and tendons, any route; docs/levers.md


def zone_of(level: str) -> str:
    for z, lv in ZONES.items():
        if level in lv:
            return z
    raise KeyError(level)


def _circle_two(a, b):
    c = (a + b) / 2.0
    return c, float(np.linalg.norm(a - c))


def _circle_three(a, b, c):
    ax, ay = a
    bx, by = b
    cx, cy = c
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:                     # collinear: the two farthest apart set it
        pairs = [(a, b), (a, c), (b, c)]
        p, q = max(pairs, key=lambda t: np.linalg.norm(t[0] - t[1]))
        return _circle_two(p, q)
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    o = np.array([ux, uy])
    return o, float(np.linalg.norm(a - o))


def enclosing_circle(P) -> tuple:
    """The smallest circle around 2-D points (Welzl's incremental form on the convex hull, in a fixed order): (centre, radius)."""
    P = np.asarray(P, float)
    if len(P) > 3:
        from scipy.spatial import ConvexHull
        P = P[ConvexHull(P).vertices]
    eps = 1e-9
    c, r = P[0].copy(), 0.0
    for i in range(1, len(P)):
        if np.linalg.norm(P[i] - c) <= r + eps:
            continue
        c, r = P[i].copy(), 0.0
        for j in range(i):
            if np.linalg.norm(P[j] - c) <= r + eps:
                continue
            c, r = _circle_two(P[i], P[j])
            for k in range(j):
                if np.linalg.norm(P[k] - c) > r + eps:
                    c, r = _circle_three(P[i], P[j], P[k])
    return c, r


def slabs(body_y) -> list:
    """(top, bottom) of each level, top level first: halfway to the neighbouring body centres; the ends take half the adjacent spacing."""
    y = [float(v) for v in body_y]
    mids = [(a + b) / 2.0 for a, b in zip(y, y[1:])]
    top = [y[0] + (y[0] - y[1]) / 2.0] + mids
    bottom = mids + [y[-1] - (y[-2] - y[-1]) / 2.0]
    return list(zip(top, bottom))


def level_cylinder(v, slab, allowance_mm: float = ALLOWANCE_MM) -> dict:
    """One level's keep-out: the smallest circle around the vertebra's vertices seen from above (x, z), grown by the allowance, over the slab."""
    c, r = enclosing_circle(np.asarray(v, float)[:, [0, 2]])
    top, bottom = slab
    return {"centre_xz_mm": [float(c[0]), float(c[1])], "bone_radius_mm": float(r), "diameter_mm": float(2.0 * (r + allowance_mm)),
            "y_mm": [float(bottom), float(top)]}
