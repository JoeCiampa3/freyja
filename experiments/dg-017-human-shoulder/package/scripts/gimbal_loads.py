"""dg-017, stage 3: what the pitch and roll motors must turn and hold, on today's fixed joint and on the turning carrier, in one harness.

Strokes of 40 to 80, 80 to 100 and 100 to 175 degrees between any two of the 799 required directions, 200 of each (great circles, minimum jerk, the arm's own peak rate 222 deg/s empty, 180 with 1 kg), straight elbow; plus every required direction held
with 1 kg. Torque is the arm's moment about each gimbal axis at the shoulder, gravity and inertia, with the carrier moving by rhythm.py's rule; speed is the gimbal axis's own rate.
Also what the hinge itself then needs. `limit` holds no gimbal axis above 1.75 times the arm's rate, as Joe chose 2026-12-26 (the stroke is stretched). Writes data/gimbal_loads.json."""
import json, sys
import numpy as np
import girdle_loads as gl
import fit
from fit import Gimbal, D0, PKG, SJC, AXIS, POINT, rot, angle, K, U1, thin, Z
N = 121


SPANS = ((80, 100), (100, 175), (40, 80))


def pairs(n=200, seed=0, spans=SPANS):
    D = Z["dirs"]; r = np.random.default_rng(seed); out = []
    for lo, hi in spans:
        m = len(out) + n
        while len(out) < m:
            i, j = r.integers(0, len(D), 2)
            if lo < np.degrees(np.arccos(np.clip(D[i] @ D[j], -1, 1))) < hi:
                out.append((D[i], D[j]))
    return out


def stroke(a, b, peak):
    s = np.linspace(0, 1, N); x = 10 * s ** 3 - 15 * s ** 4 + 6 * s ** 5; A = np.arccos(np.clip(a @ b, -1, 1)); D = (np.sin((1 - x) * A)[:, None] * a + np.sin(x * A)[:, None] * b) / np.sin(A); return D, np.degrees(A) * 1.875 / peak


def carrier(D, moving):
    if not moving:
        return np.zeros(len(D))
    e, p = fit.Fit._ep(D); return angle(e, p, K) - angle(0, 0, K)


def run(D, T, g, moving, S, ride=3.0):
    dt = T / (len(D) - 1) if T else 0; d = (lambda X: np.gradient(X, dt, axis=0, edge_order=2)) if dt else np.zeros_like; th = carrier(D, moving); B = np.array([rot(AXIS, np.radians(x)) for x in th]); Q = np.einsum("nji,nj->ni", B, D); q1, q2 = g.q(Q)
    if dt:
        q1, q2 = np.unwrap(q1), np.unwrap(q2)
    R1 = np.array([rot(g.u, x) for x in q1]); R = np.array([b @ r @ rot(g.a2, y) for b, r, y in zip(B, R1, q2)]); C = (POINT + np.einsum("nij,j->ni", B, SJC - POINT)) / 1000
    M = np.zeros((len(D), 3)); H = np.zeros((len(D), 3)); h = POINT / 1000; up = np.einsum("nij,j->ni", B, g.u); ar = np.einsum("nij,njk,k->ni", B, R1, g.a2)
    if dt:
        W = np.einsum("nij,nkj->nik", d(R), R); w = np.c_[W[:, 2, 1], W[:, 0, 2], W[:, 1, 0]]
    for m, c, I in S:
        X = C + np.einsum("nij,j->ni", R, c); f = m * (d(d(X)) - gl.G); M += np.cross(X - C, f); H += np.cross(X - h, f)
        if dt:
            L = d(np.einsum("nij,jk,nlk,nl->ni", R, I, R, w)); M += L; H += L
    H += np.cross(C - h, ride * (d(d(C)) - gl.G)); deg = np.degrees
    return {"pitch": (np.abs((M * up).sum(1)), np.abs(deg(d(q1)))), "roll": (np.abs((M * ar).sum(1)), np.abs(deg(d(q2)))), "hinge": (np.abs(H @ AXIS), np.abs(deg(d(np.radians(th))))), "hinge_side_moment": (np.linalg.norm(H - (H @ AXIS)[:, None] * AXIS, axis=1), np.zeros(len(D)))}


def table(g, moving):
    out = {}
    for lab, pay, sp, P in (("empty, 222 deg/s", 0, 222.0, pairs(spans=SPANS[:2])), ("1 kg, 180 deg/s", 1.0, 180.0, pairs(spans=SPANS[:2])), ("short strokes, empty", 0, 222.0, pairs(spans=SPANS[2:])), ("short strokes, 1 kg", 1.0, 180.0, pairs(spans=SPANS[2:]))):
        S = gl.segments(pay); rows = {k: [] for k in ("pitch", "roll", "hinge", "hinge_side_moment")}
        for a, b in P:
            D, T = stroke(a, b, sp); r = run(D, T, g, moving, S); f = max(1.0, max(r[k][1].max() for k in ("pitch", "roll")) / (1.75 * sp)); r = run(D, T * f, g, moving, S) if f > 1 else r
            for k in rows:
                t, v = r[k]; rows[k].append((t.max(), v.max(), float(np.sqrt((t ** 2).mean())), (t * np.radians(v)).max(), f))
        out[lab] = {k: dict(zip(("torque_Nm", "speed_deg_s", "torque_rms_Nm", "power_W"), [round(float(x), 1) for x in np.array(v).max(0)[:4]])) for k, v in rows.items()}; out[lab]["strokes_slowed_pct"] = round(100 * float(np.mean([x[4] > 1 for x in rows["pitch"]])))
    D = thin(Z["dirs"], 6.0); r = run(D, 0, g, moving, gl.segments(1.0)); out["hold 1 kg, every direction"] = {k: round(float(v[0].max()), 1) for k, v in r.items()}
    if moving:
        r = run(D, 0, g, False, gl.segments(1.0)); out["hold 1 kg, hinge locked in neutral"] = {k: round(float(v[0].max()), 1) for k, v in r.items()}
    return out


if __name__ == "__main__":
    out = {"today (u1, fixed)": table(Gimbal(U1), False)}
    for f in sys.argv[1:]:
        L = json.loads((PKG / f"data/fit/{f}.json").read_text()); out[f] = table(Gimbal(np.array(L["pitch_axis"])), L["case"][0] == "hinge")
    (PKG / "data/gimbal_loads.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k); [print("  ", a, b) for a, b in v.items()]
