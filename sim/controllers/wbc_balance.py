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
    pts = sorted(map(tuple, np.asarray(points, dtype=float)[:, :2].tolist()))
    if len(pts) <= 2:
        return np.array(pts)

    def half(points):
        out = []
        for p in points:
            x, y = p
            while len(out) >= 2:
                (ox, oy), (ax, ay) = out[-2], out[-1]
                if (ax - ox) * (y - oy) - (ay - oy) * (x - ox) > 0:
                    break
                out.pop()
            out.append(p)
        return out
    lower, upper = half(pts), half(reversed(pts))
    return np.array(lower[:-1] + upper[:-1])


def clip_to_polygon(p, hull) -> np.ndarray:
    """p itself when inside the counter-clockwise convex polygon, else the nearest point on its boundary."""
    p = np.asarray(p, dtype=float)
    n = len(hull)
    x, y, corners = float(p[0]), float(p[1]), np.asarray(hull).tolist()
    if all((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) >= 0 for a, b in zip(corners, corners[1:] + corners[:1])):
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


def _same_point(a, b) -> bool:
    """np.allclose(a, b) for two points (2,)."""
    return all(abs(x - y) <= 1e-8 + 1e-5 * abs(y) for x, y in zip(a.tolist(), b.tolist()))


def clip_along_ray(origin, p, hull) -> np.ndarray:
    """p itself when inside the counter-clockwise convex polygon; else, for an origin inside it, the point where the segment from
    origin to p leaves it (the correction keeps its direction, only its size is cut); for an origin outside, the nearest point."""
    p = np.asarray(p, dtype=float)
    o = np.asarray(origin, dtype=float)[:2]
    if _same_point(clip_to_polygon(p, hull), p):
        return p.copy()
    if not _same_point(clip_to_polygon(o, hull), o):
        return clip_to_polygon(p, hull)
    d = p - o
    s_max = 1.0
    (ox, oy), (dx, dy), corners = o.tolist(), d.tolist(), np.asarray(hull).tolist()
    for a, b in zip(corners, corners[1:] + corners[:1]):
        ex, ey = b[0] - a[0], b[1] - a[1]
        # inside: cross(e, x - a) >= 0; along the ray x = o + s d
        c0 = ex * (oy - a[1]) - ey * (ox - a[0])
        c1 = ex * dy - ey * dx
        if c1 < 0.0:
            s_max = min(s_max, max(0.0, c0 / -c1))
    return o + s_max * d


def smoothstep5(u) -> tuple:
    """The quintic ramp s(u) = 10 u^3 - 15 u^4 + 6 u^5 on [0, 1] (0 before, 1 after) with its first and second derivatives in
    u: rest to rest, continuous in position, speed and acceleration."""
    u = float(u)
    if u <= 0.0:
        return 0.0, 0.0, 0.0
    if u >= 1.0:
        return 1.0, 0.0, 0.0
    return (u ** 3 * (10.0 - 15.0 * u + 6.0 * u * u), 30.0 * u * u * (1.0 - u) ** 2, 60.0 * u * (1.0 - u) * (1.0 - 2.0 * u))


def leg_length(thigh_m, shank_m, knee_rad) -> float:
    """Hip to ankle with the knee flexed by knee_rad (0: straight, the two segments in line), by the law of cosines."""
    a, b = float(thigh_m), float(shank_m)
    return math.sqrt(a * a + b * b + 2.0 * a * b * math.cos(float(knee_rad)))


def knee_for_length(thigh_m, shank_m, length_m) -> float:
    """The knee flexion (rad, 0 straight) that puts hip and ankle length_m apart: leg_length's inverse; 0 for a length at or
    beyond the straight leg's, pi for one at or below |thigh - shank|."""
    a, b = float(thigh_m), float(shank_m)
    c = (float(length_m) ** 2 - a * a - b * b) / (2.0 * a * b)
    return math.acos(min(1.0, max(-1.0, c)))


def knee_targets(hips_xy, ankles, hip_z, thigh_m, shank_m, k_pref) -> np.ndarray:
    """Per leg, the knee angle that reaches its ankle from its hip put at height hip_z (hips_xy (n, 2), ankles (n, 3), paired row
    by row), never straighter than the privileged angle k_pref (rad): a leg whose ankle is closer than the privileged leg's
    length gets the bend that shortens it to that distance; one that cannot reach is not asked past k_pref."""
    out = []
    for h, a in zip(np.asarray(hips_xy, dtype=float), np.asarray(ankles, dtype=float)):
        d = math.sqrt(float(np.sum((h[:2] - a[:2]) ** 2)) + (float(hip_z) - float(a[2])) ** 2)
        out.append(max(float(k_pref), knee_for_length(thigh_m, shank_m, d)))
    return np.array(out)


def hip_height_cap(hips_xy, ankles, reach_m) -> float:
    """The highest the hips can be (world z) with every leg at most reach_m from hip to ankle: per leg ankle z plus
    sqrt(reach^2 - d^2), d the hip-ankle horizontal distance, the lowest over the legs; an ankle out of horizontal reach gives its
    own height. hips_xy (n, 2) and ankles (n, 3), paired row by row."""
    out = math.inf
    for h, a in zip(np.asarray(hips_xy, dtype=float), np.asarray(ankles, dtype=float)):
        d2 = float(np.sum((h[:2] - a[:2]) ** 2))
        out = min(out, float(a[2]) + math.sqrt(max(0.0, float(reach_m) ** 2 - d2)))
    return out


def vault_height(arc_now, since_start_s, start_drop_m, ramp_s) -> float:
    """M3 pass 4: the hips' height (world z) in a walking step's single support. The hips vault over the stance leg: arc_now,
    the height that leg gives over its foot at the privileged knee angle with the hips where they are. A walk begins
    start_drop_m under that arc (the bent-knee walk of pass 3) and the drop fades linearly over the walk's first ramp_s seconds
    (since_start_s: how long she has walked)."""
    T = float(ramp_s)
    left = 1.0 - min(1.0, max(0.0, float(since_start_s) / T)) if T > 0.0 else 0.0
    return float(arc_now) - float(start_drop_m) * left


def angular_momentum_shift(L, mass, com_height_m, omega) -> np.ndarray:
    """What the body's angular momentum about its centre of mass L (3,), world axes, adds to the capture point (2,) (M3 pass 5).
    About the centre of pressure the angular momentum is M z c' (the centre of mass's horizontal velocity c' at the height z)
    plus L, and only gravity's moment changes it, whatever the joints do: E = c + (M z c' + L) / (M z w) = xi + (L_y, -L_x) /
    (M z w) obeys E' = w (xi - p). A spin the floor takes back (a swing leg braking against a trunk that is held upright) comes
    out as a horizontal force and so as capture point; the whole-body xi alone does not see it coming."""
    L = np.asarray(L, dtype=float)
    return np.array([L[1], -L[0]]) / (float(mass) * float(com_height_m) * float(omega))


class HeightOffset:
    """A smooth offset of the centre-of-mass height target toward a goal (m, at most 0): a critically damped second-order
    follower (natural frequency omega_per_s) whose acceleration is bounded by acc_mps2 both ways, so the reference is continuous
    in position and speed whatever the goal does."""

    def __init__(self, omega_per_s, acc_mps2):
        self.w, self.a_max = float(omega_per_s), float(acc_mps2)
        self.z, self.v, self.a = 0.0, 0.0, 0.0

    def update(self, goal, dt) -> tuple:
        a = self.w * self.w * (float(goal) - self.z) - 2.0 * self.w * self.v
        a = min(self.a_max, max(-self.a_max, a))
        self.z += self.v * dt + 0.5 * a * dt * dt
        self.v += a * dt
        self.a = a
        return self.z, self.v, self.a


class DCMBalance:
    """params: dcm_gain_per_s (k), cop_margin_m (the shrink of the support polygon the desired centre of pressure is clipped to)."""

    def __init__(self, params, g):
        self.k = float(params["dcm_gain_per_s"])
        self.margin = float(params["dcm_cop_margin_m"])
        self.ray = bool(params.get("dcm_clip_along_ray", False))
        self.g = float(g)
        self.last = {}

    def omega(self, com_height_m) -> float:
        return math.sqrt(self.g / max(com_height_m, 0.1))

    def __call__(self, com, com_vel, xi_ref, support_hull, floor_z=0.0, xi_ref_vel=None) -> np.ndarray:
        """-> the desired horizontal centre-of-mass acceleration (2,). support_hull: counter-clockwise (n, 2) polygon already
        shrunk by the margin. xi_ref_vel: the reference's own rate (2,), m/s (M2 session 3 pass 11): with it the law asks
        xi' = xi_ref' - k (xi - xi_ref), p = xi + (k / w)(xi - xi_ref) - xi_ref' / w, so a moving reference is tracked without
        the lag xi_ref' / k."""
        w = self.omega(com[2] - floor_z)
        xi = com[:2] + com_vel[:2] / w
        p = xi + (self.k / w) * (xi - np.asarray(xi_ref[:2]))
        if xi_ref_vel is not None:
            p = p - np.asarray(xi_ref_vel, dtype=float)[:2] / w
        p_clip = clip_along_ray(xi, p, support_hull) if self.ray else clip_to_polygon(p, support_hull)
        self.last = {"xi": xi, "cop_wanted": p, "cop": p_clip, "omega": w}
        return w * w * (com[:2] - p_clip)

