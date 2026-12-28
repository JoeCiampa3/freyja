"""Memo 166c: a side fall with the memo 166b drive. Where the drive meets the ribs when the shoulder is driven in, how much chest room that takes, and what changes when
the drive turns about a vertical hinge through the joint centre as it goes in.

The parts that move are the drive (chest-fixed parts, rope rims, roll wheel) and the joint ball (adr-0025 D6: the module rides on the collarbone member). Travel is
along the collarbone. Every depth is to 2 mm clear of the ribs' outer face. The arm hangs; the roll wheel's dent is also given at its worst arm direction.
Second way: random points filling each solid, against the ribs' outline sections as plain polygons and a triangulated wall; shares only the input files with the first.
"""
import json

import numpy as np

from free_parts import HERE, P, c1, pts, s  # noqa: F401  sets the import path
from free_parts import IN, b, d as room
from mech import A2, AX, U

GAP, E_J, ETA, CORE_R = 2.0, 540.0, 0.6, 22.0
c2, uc, W = np.array(b["roll_axis_mm"]), s.uc, np.cross(U, A2)
CORE_Z = (-230.0, -25.0)                            # the arm's hard core hanging, from the joint


def turn(deg):
    """Rotation about the vertical through the joint centre; positive swings the drive's inner end forward and out."""
    a = np.radians(deg); c, k = np.cos(a), np.sin(a); return np.array([[c, k, 0], [-k, c, 0], [0, 0, 1.0]])


def tilt(t, most):
    return min(most, t)                             # one degree a millimetre until it has turned enough: a link 57 mm from the hinge


def cyl(o, ax, lo, hi, r, step=4.0):
    e, f = s.frame(ax); th = np.arange(0, 2 * np.pi, step / r); rim = np.cos(th)[:, None] * e + np.sin(th)[:, None] * f
    return np.vstack([o + k * ax + r * rim for k in np.linspace(lo, hi, max(2, int((hi - lo) / step) + 1))] + [o + k * ax + q * r * rim[::2] for k in (lo, hi) for q in (.35, .7)])


def roll(q=0.0):
    R = AX.Rp(q); return np.vstack([cyl(c1 + R @ (c2 - c1), R @ A2, *x) for x in b["roll_steps"]])


def ball(r, n=900):
    i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** .5) * i
    return r * np.column_stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)])


BODY = np.vstack([P, roll(), *[cyl(c1, U, *x) for x in b["carried"]], ball(s.R_B)])
CORE = cyl(np.zeros(3), np.array([0, 0, 1.0]), *CORE_Z, CORE_R, 5.0)


def dent(Q, t, deg=0.0):
    return max(0.0, GAP - float(s.wall(s.sjc + Q @ turn(deg).T - t * uc).min()))


h = 2.5
G = np.stack(np.meshgrid(*[np.arange(a, z, h) for a, z in ((-70, 130), (-40, 170), (-240, 70))], indexing="ij"), -1).reshape(-1, 3); G = G[s.wall(s.sjc + G) < 0]


def in_cyls(X, o, ax, e, f, cs, grow):
    v = X - o; h_, r_ = v @ ax, np.hypot(v @ e, v @ f); return np.logical_or.reduce([(h_ > lo - grow) & (h_ < hi + grow) & (r_ < r + grow) for lo, hi, r in cs])


def drive(X, grow=GAP):
    e, f = s.frame(A2); return in_cyls(X, c1, U, A2, W, b["fixed"] + b["carried"], grow) | in_cyls(X, c2, A2, e, f, b["roll_steps"], grow) | (np.linalg.norm(X, axis=1) < s.R_B + grow)


def core(X, grow=GAP):
    return (X[:, 2] > CORE_Z[0]) & (X[:, 2] < CORE_Z[1]) & (np.hypot(X[:, 0], X[:, 1]) < CORE_R + grow)


def swept(which, T, most=0.0):
    m = np.zeros(len(G), bool)
    for t in np.arange(0, T + .1, 3):
        m |= which((G + t * uc) @ turn(tilt(t, most)))
    return m


def second(T, most, n=60000):
    """Deepest point and volume, by random points in the solids against polygon sections and a triangulated wall."""
    from matplotlib.path import Path as Poly
    rng = np.random.default_rng(1); C = s.cage; k = np.radians(np.arange(C.n) * 360 / C.n); z = C.z - s.off_T[2] - s.sjc[2]
    ring = np.stack([C.c[:, :1] + C.r * np.cos(k) - s.off_T[0] - s.sjc[0], C.c[:, 1:] + C.r * np.sin(k) - s.off_T[1] - s.sjc[1], np.repeat(z[:, None], C.n, 1)], -1)
    lo, hi = np.array([-70, -40, -150.0]), np.array([130, 170, 70.0]); X = lo + (hi - lo) * rng.random((n * 8, 3)); polys = [Poly(q[:, :2]) for q in ring]; row = np.abs(X[:, 2:] - z).argmin(1); ins = np.zeros(len(X), bool)
    for i in np.unique(row):
        j = row == i; ins[j] = polys[i].contains_points(X[j, :2])
    X = X[ins & (X[:, 2] <= z.max())]; hit = np.zeros(len(X), bool); deep = 0.0; near = ring[(np.abs(ring[..., 2]) < 130) & (ring[..., 1] < 175)]
    fine = np.concatenate([ring + a * (np.roll(ring, -1, 1) - ring) for a in np.linspace(0, 1, 6)[:-1]], 1); fine = fine[(np.abs(fine[..., 2]) < 140) & (fine[..., 1] < 140)]
    for t in np.arange(0, T + .1, 5):
        m = drive((X + t * uc) @ turn(tilt(t, most)), GAP); hit |= m
        if t in (0, 15, 30, 45, 55) and m.any():
            Y = X[m]; deep = max(deep, float(max(np.sqrt(((y - fine) ** 2).sum(1).min()) for y in Y[:: max(1, len(Y) // 1500)])))
    return round(deep, 1), round(float(hit.sum() / len(ins) * np.prod(hi - lo) / 1000), 1)


if __name__ == "__main__":
    q = room["q"][0]; Q = np.linspace(q.min(), q.max(), 25); ts = np.arange(0, 61.0, 1); ml = h ** 3 / 1000
    out = {"stroke_mm_for_540_J_by_kN": {k: round(1.25 * E_J / (ETA * k), 1) for k in (10, 20, 30, 40)}, "travel_mm": ts.tolist(), "dent_mm": {}, "by_part_straight_mm": {}, "sweep": []}
    for most in (0, 15, 20, 25, 28, 30):
        out["dent_mm"][most] = np.maximum.accumulate([dent(BODY, t, tilt(t, most)) for t in ts]).round(1).tolist()
        print(most, {t: out["dent_mm"][most][t] for t in (0, 29, 45, 57)}, flush=True)
    out["today_ball_only_mm"] = [round(dent(ball(s.R_B), t), 1) for t in ts]; out["arm_core_hanging_mm"] = [round(dent(CORE, t), 1) for t in ts]
    for t in (0, 29, 45, 57):
        out["by_part_straight_mm"][t] = {"pitch wheel and bearings": round(dent(P, t), 1), "roll wheel, arm hanging": round(dent(roll(), t), 1), "roll wheel, worst arm direction": round(max(dent(roll(x), t) for x in Q), 1),
                                         "roll wheel, worst arm direction, turned 28": round(max(dent(roll(x), t, tilt(t, 28)) for x in Q), 1), "arm core": round(dent(CORE, t), 1), "today": round(dent(ball(s.R_B), t), 1)}
        a, e, c = swept(drive, t), swept(drive, t, 28), swept(core, t)
        out["sweep"].append({"travel": t, "straight_ml": round(a.sum() * ml, 1), "turning_ml": round(e.sum() * ml, 1), "arm_ml": round(c.sum() * ml, 1), "straight_and_arm_ml": round((a | c).sum() * ml, 1), "turning_and_arm_ml": round((e | c).sum() * ml, 1)})
        print(t, out["by_part_straight_mm"][t], out["sweep"][-1], flush=True)
    out["second_way"] = {f"{T} mm, turning {m}": second(T, m) for T, m in ((0, 0), (45, 0), (45, 28))}; print(out["second_way"])
    (HERE / f"data/sidefall{f'-in{IN:g}' if IN else ''}.json").write_text(json.dumps(out, indent=1) + "\n")
