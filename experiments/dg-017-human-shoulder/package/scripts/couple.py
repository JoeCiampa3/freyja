"""dg-017, memo 167c: can the hinge do without a motor of its own? Its angle is made to follow the pitch and roll joints through a fixed ratio (ropes round a differential) or a cam on one of them, so two motors move three joints.

Forward: joint angles (q1, q2) give the hinge t, and so the arm's direction and the shoulder's centre. Solved back to every pose of the human grid and all required directions. Three rules:
  linear      t = a q1 + b q2, one way only (no turning past rest)
  roll only   the same with a = 0
  plain gear  t = b q2, no dead band, turning both ways
  cam roll    t = cam(q2), four numbers
  cam pitch   t = cam(q1)
Work balance gives the motors' loads: pitch motor = pitch torque + dt/dq1 x hinge torque, roll motor the same with dt/dq2. Usage: couple.py <fit name> <rule> <seed>; writes data/couple/<args>.json."""
import json, sys
import numpy as np
from scipy.optimize import differential_evolution
import gimbal_loads as gb
import girdle_loads as gl
import fit
from fit import Fit, PKG, SJC, AXIS, POINT, rot, D0, Z, thin
from paths import targets, GRID, POSES, direction
deg, rad = np.degrees, np.radians


def rule(kind, x):
    soft = lambda y: np.logaddexp(0, y / 5) * 5 - np.logaddexp(0, 0) * 5 * (y * 0 + 1)                                       # noqa: E731  degrees, smooth corner
    if kind == "plain gear":
        return lambda q1, q2: np.clip(x[1] * q2, -95, 95)
    if kind in ("linear", "roll only"):
        return lambda q1, q2: -np.clip(soft(x[0] * q1 + x[1] * q2 - x[2]) - soft(np.array(-x[2])), 0, 95)
    q = (lambda q1, q2: q2) if kind == "cam roll" else (lambda q1, q2: q1)                                                  # noqa: E731
    return lambda q1, q2: -np.clip(np.interp(q(q1, q2), [-180, -90, -45, 0, 45, 90, 180], [x[0], x[1], x[2], 0, x[3], x[4], x[5]]), 0, 95)


def back(g, f, D, n=40):
    """Hinge angle t (deg) with t = f(q(B(t)^T D)), by bisection-like damping; also what is left over (no solution)."""
    t = np.zeros(len(D)); best = np.full(len(D), 1e9); tb = t.copy()
    for i in range(n):
        B = np.array([rot(AXIS, rad(v)) for v in t]); q1, q2 = g.q(np.einsum("nji,nj->ni", B, D)); q1, q2 = deg(q1), deg(q2); q1 = (q1 + 180) % 360 - 180; r = f(q1, q2) - t; m = abs(r) < best; best[m], tb[m] = abs(r)[m], t[m]; t = t + r * (0.5 if i < 20 else 0.25)
    return tb, best


def cost(x, kind, F, g, c1, c2, GD, TG, S0, full=False):
    f = rule(kind, x); t, left = back(g, f, GD, 24); B = np.array([rot(AXIS, rad(v)) for v in t]); X = F.top(g, c1, c2, B, np.einsum("nji,nj->ni", B, GD))[0]; X = X - S0
    m = {s: np.linalg.norm(X - TG[s], axis=1) for s in TG}; c = sum(float(F.w @ m[s]) for s in m) / 2 + 3 * float(np.maximum(0, left - 1).mean())
    return (c, m, t, left) if full else c


if __name__ == "__main__":
    name, kind, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]); d = json.loads((PKG / f"data/fit/{name}.json").read_text()); F = Fit(True, deg=20.0); g, c1, c2, *_ = F.solids(np.array(d["v"]))
    GD = np.array([direction(*p) for p in GRID]); S0 = F.top(g, c1, c2, np.eye(3)[None], D0[None])[0]; TG = F.T; A = (kind, F, g, c1, c2, GD, TG, S0)
    B = {"linear": [(-1.5, 1.5), (-1.5, 1.5), (0, 60)], "roll only": [(0, 1e-9), (-1.5, 1.5), (0, 60)], "plain gear": [(0, 1e-9), (-1.5, 1.5), (-1e-9, 1e-9)]}.get(kind, [(0, 95)] * 6); r = differential_evolution(cost, B, args=A, seed=seed, maxiter=40, popsize=8, tol=1e-6, polish=False); c, m, t, left = cost(r.x, *A, full=True); f = rule(kind, r.x)
    AD = Z["dirs"]; ta, la = back(g, f, AD, 60); pp = np.array([direction(e, p) for _, e, p in POSES]); tp, lp = back(g, f, pp, 60); BB = np.array([rot(AXIS, rad(v)) for v in tp]); X = F.top(g, c1, c2, BB, np.einsum("nji,nj->ni", BB, pp))[0] - S0
    Q = np.array([rot(AXIS, rad(v)).T @ q for v, q in zip(ta, AD)]); marg = deg(np.arccos(np.clip(np.abs(Q @ g.u), 0, 1)))
    # holding 1 kg in every required direction: torques on the three joints, then on the two motors
    S = gl.segments(1.0); q1, q2 = (deg(v) for v in g.q(Q)); q1 = (q1 + 180) % 360 - 180; e = 0.5; j1, j2 = (f(q1 + e, q2) - f(q1 - e, q2)) / (2 * e), (f(q1, q2 + e) - f(q1, q2 - e)) / (2 * e); T = []
    for v, a, b in zip(ta, *g.q(Q)):
        C0 = rot(AXIS, rad(v)); R1 = rot(g.u, a); R = C0 @ R1 @ rot(g.a2, b); Cc = (POINT + C0 @ (SJC - POINT)) / 1000; M, H = np.zeros(3), np.zeros(3)
        for ma, cc, _ in S:
            Xc = Cc + R @ cc; w = -ma * gl.G; M += np.cross(Xc - Cc, w); H += np.cross(Xc - POINT / 1000, w)
        H += np.cross(Cc - POINT / 1000, -3.0 * gl.G); T.append([M @ (C0 @ g.u), M @ (C0 @ R1 @ g.a2), H @ AXIS])
    T = np.array(T); M1, M2 = T[:, 0] + j1 * T[:, 2], T[:, 1] + j2 * T[:, 2]; ok = la < 1
    out = {"case": sys.argv[1:], "x": r.x.round(3).tolist(), "mean_miss_mm": {s: round(float(F.w @ m[s]), 1) for s in m}, "poses_mm": {s: dict(zip([n for n, *_ in POSES], np.linalg.norm(X - (targets(s, [(e_, p) for _, e_, p in POSES]) - SJC), axis=1).round(1).tolist())) for s in TG},
           "directions_not_reached_pct": round(100 * float((~ok).mean()), 1), "least_angle_to_pitch_axis_deg": round(float(marg[ok].min()), 1), "hold_1kg_Nm": {"pitch": round(float(abs(T[ok, 0]).max()), 1), "roll": round(float(abs(T[ok, 1]).max()), 1), "hinge": round(float(abs(T[ok, 2]).max()), 1), "pitch motor, coupled": round(float(abs(M1[ok]).max()), 1), "roll motor, coupled": round(float(abs(M2[ok]).max()), 1)},
           "ratio_most": [round(float(abs(j1[ok]).max()), 2), round(float(abs(j2[ok]).max()), 2)], "hinge_deg": dict(zip([n for n, *_ in POSES], tp.round(0).tolist()))}
    p = PKG / "data/couple"; p.mkdir(exist_ok=True); (p / ("-".join(sys.argv[1:]).replace(" ", "_") + ".json")).write_text(json.dumps(out, indent=1)); print(json.dumps(out))
