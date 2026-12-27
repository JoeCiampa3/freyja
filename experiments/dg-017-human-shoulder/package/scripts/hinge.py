"""dg-017, stage 3: ONE hinge, not a collarbone. Where must a single fixed hinge sit, and point, so that the shoulder it carries goes where a human's goes?

The search is over the hinge's axis and place. Cost, in mm: the mean miss of the shoulder's centre from the human's (both sources, summed; elevations past 108 deg
count half, as in memo 166), 0.3 mm per degree the carrier is turned away from the recorded man's shoulder blade, and half the rib dent that a flat motor
sitting ON the hinge would need (AKE80-8 with its mounting allowance; memo 152's), with 3 per mm of motor past the skin's 5 mm shell. The hinge angle is free in each pose.
Then the torque and speed of that hinge for the same strokes and holds as girdle_loads.py. Usage: hinge.py [reach_mm] ; writes data/hinge-<reach>.json."""
import json, sys
from multiprocessing import Pool
import numpy as np
from scipy.optimize import differential_evolution
from scipy.spatial.transform import Rotation as Ro
from cone import blade, cap, angles, PKG, ROOT, SJC, rot, h, human, direction
from paths import targets, GRID, POSES
import girdle_loads as gl
from scipy.ndimage import map_coordinates
SRC = ("group", "subject"); TG = {s: targets(s, GRID) for s in SRC}; W = np.array([1.0 if e <= 108 else 0.5 for e, _ in GRID]); W /= W.sum()
QB = Ro.from_matrix(np.array([blade(e, p) for e, p in GRID])).as_quat(); Z = dict(np.load(PKG / "data/room.npz"))
WALL, SKIN, SPINE = Z["wall"].astype(np.float32) / 4 - 2.0, Z["skin"].astype(np.float32) / 4, Z["spine"].astype(np.float32) / 4                # mm outside the ribs with 2 mm gap; mm under the shell; mm from the spine
MOTORS = {"AKE80-8": (87.0, 32.0), "AKE60-8": (69.0, 25.0), "AK10-9": (98.0, 61.7)}


def sample(f, P):
    return map_coordinates(f, ((P - Z["origin"]) / float(Z["h"])).T, order=1, mode="constant", cval=-120.0)


def cylinder(w, r, L, step):
    a = np.cross(w, [0.0, 0.0, 1.0]) if abs(w[2]) < 0.999 else np.array([1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(w, a); out = []; ss = np.linspace(-L / 2, L / 2, max(2, int(np.ceil(L / step)) + 1))
    for q in np.unique(np.r_[r, np.arange(0, r, 2 * step)]):
        th = np.linspace(0, 2 * np.pi, max(1, int(np.ceil(2 * np.pi * q / step))), endpoint=False); g = q * (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b); out += [s * w + g for s in (ss if q == r else ss[[0, -1]])]
    return np.vstack(out)


def dec(x):
    ax = np.array([np.sin(x[0]) * np.cos(x[1]), np.sin(x[0]) * np.sin(x[1]), np.cos(x[0])]); a = np.cross(ax, [0.3, 0.5, 0.81]); a /= np.linalg.norm(a); return ax, SJC + x[2] * a + x[3] * np.cross(ax, a)


def follow(ax, c, T):
    """Best angle (rad) of the hinge for each target, the miss, and where the shoulder's centre then is."""
    w = SJC - c; par = (w @ ax) * ax; a = w - par; b = np.cross(ax, a); v = T - c - par; t = np.arctan2(v @ b, v @ a)
    X = c + par + np.cos(t)[:, None] * a + np.sin(t)[:, None] * b; return np.linalg.norm(T - X, axis=1), t, X


def off_blade(ax, t):
    return np.degrees(2 * np.arccos(np.clip(np.abs(QB @ np.r_[ax, 0]  * np.sin(t / 2) + QB[:, 3] * np.cos(t / 2)), 0, 1)))


def disc(ax, c, od, L, step=6.0):
    """Least rib dent (mm) for a motor centred anywhere on the hinge line within 60 mm of c, with how far it then passes the skin's shell."""
    P0 = cylinder(ax, od / 2 + 3, L + 6, step); best = (1e9,)
    for s in np.arange(-60, 61, 4.0):
        P = c + s * ax + P0; d = max(0.0, -float(np.minimum(sample(WALL, P), sample(SPINE, P)).min())); k = max(0.0, -float(sample(SKIN, P).min()))
        if d + 6 * k < best[0]:
            best = (d + 6 * k, d, k, s)
    return best


def cost(x):
    ax, c = dec(x); s = 0.0
    for k in SRC:
        d, t, _ = follow(ax, c, TG[k]); s += W @ d + 0.3 * (W @ off_blade(ax, t))
    _, d, k, _ = disc(ax, c, *MOTORS["AKE80-8"], step=14.0); return s + 0.5 * min(d, 80) + 3 * min(k, 80)


def loads(ax, c):
    """Torque about the hinge, its speed and power, same strokes and holds as girdle_loads.py; the carrier's own mass and what rides on it sit at the shoulder centre."""
    out = {}
    def run(e, p, dt, S, src, moving, ride):
        T = np.array([SJC + human(h, a, b, src) for a, b in zip(e, p)]); t = follow(ax, c, T)[1] if moving else np.zeros(len(e)); t = np.unwrap(t); w = SJC - c; par = (w @ ax) * ax; a = w - par; b = np.cross(ax, a)
        C = (c + par + np.cos(t)[:, None] * a + np.sin(t)[:, None] * b) / 1000; R = np.array([gl.swing(direction(x, y)) for x, y in zip(e, p)])
        g = (lambda X: np.gradient(X, dt, axis=0, edge_order=2)) if dt else np.zeros_like; M = np.cross(C - c / 1000, ride * (g(g(C)) - gl.G))
        if dt:
            Om = np.einsum("tij,tkj->tik", g(R), R); w_ = np.c_[Om[:, 2, 1], Om[:, 0, 2], Om[:, 1, 0]]
        for m, r, I in S:
            X = C + np.einsum("tij,j->ti", R, r); M = M + np.cross(X - c / 1000, m * (g(g(X)) - gl.G))
            if dt:
                M = M + g(np.einsum("tij,jk,tlk,tl->ti", R, I, R, w_))
        q = M @ ax; v = g(t); return q, np.degrees(v), q * v, np.linalg.norm(M - q[:, None] * ax, axis=1)
    for lab, pay, sp in (("empty, 222 deg/s", 0, 222.0), ("1 kg, 180 deg/s", 1.0, 180.0)):
        S = gl.segments(pay)
        for ride in (1.0, 3.0):
            r = [run(*gl.stroke(*a, sp)[:3], S, s, True, ride) for _, *a in gl.STROKES for s in SRC]
            out[f"{lab}, {ride:g} kg riding"] = {k: round(max(float(np.abs(x[i]).max()) for x in r), 1) for i, k in enumerate(("torque_Nm", "speed_deg_s", "power_W", "side_moment_Nm"))} | {"torque_rms_Nm": round(max(float(np.sqrt((x[0] ** 2).mean())) for x in r), 1)}
    E = [(e, p) for e in range(0, 151, 10) for p in range(0, 106, 15)]; ee, pp = (np.array([x[i] for x in E], float) for i in (0, 1))
    for pay in (0, 1.0):
        for moving in (True, False):
            for ride in (1.0, 3.0):
                q = run(ee, pp, 0, gl.segments(pay), "group", moving, ride)[0]; i = int(np.abs(q).argmax()); out[f"hold {pay:g} kg, {'following' if moving else 'neutral'}, {ride:g} kg riding"] = {"torque_Nm": round(float(abs(q[i])), 1), "hanging_Nm": round(float(abs(q[0])), 1), "worst_pose": E[i], "range_Nm": [round(float(q.min()), 1), round(float(q.max()), 1)]}
    return out


def describe(x):
    ax, c = dec(x); names = [n for n, *_ in POSES]; pp = [(e, p) for _, e, p in POSES]; row = {"axis": ax.round(4).tolist(), "point_from_shoulder_centre_mm": (c - SJC).round(1).tolist(), "distance_axis_to_centre_mm": round(float(np.hypot(*x[2:])), 1), "x": x.tolist(), "cost": round(float(cost(x)), 2)}
    for s in SRC:
        d, t, _ = follow(ax, c, TG[s]); row[s] = {"mean_miss_mm": round(float(W @ d), 1), "worst_miss_mm": round(float(d.max()), 1), "angle_deg": [round(float(np.degrees(v)), 0) for v in (t.min(), t.max())], "off_the_blade_deg": round(float(W @ off_blade(ax, t)), 0),
                                                       "poses_mm": dict(zip(names, follow(ax, c, targets(s, pp))[0].round(1).tolist())), "pose_angle_deg": dict(zip(names, np.degrees(follow(ax, c, targets(s, pp))[1]).round(0).tolist()))}
    row["motor_on_the_hinge"] = {k: dict(zip(("rib_dent_mm", "past_skin_shell_mm", "slide_mm"), [round(float(v), 1) for v in disc(ax, c, *v0, step=5.0)[1:]])) for k, v0 in MOTORS.items()}; row["loads"] = loads(ax, c); return row


def solve(a):
    lim, seed = a; r = differential_evolution(cost, [(0, np.pi), (0, np.pi), (-lim, lim), (-lim, lim)], seed=seed, popsize=14, maxiter=70, tol=1e-6, polish=False); return r.fun, r.x


if __name__ == "__main__":
    lim = float(sys.argv[1]) if len(sys.argv) > 1 else 80.0
    with Pool(3) as p:
        R = p.map(solve, [(lim, s) for s in (1, 2, 3)])
    R.sort(key=lambda r: r[0]); out = describe(R[0][1]) | {"reach_mm": lim, "cost_per_seed": [round(float(r[0]), 2) for r in R], "other_seeds": [{"axis": dec(r[1])[0].round(2).tolist(), "point": (dec(r[1])[1] - SJC).round(0).tolist()} for r in R[1:]]}
    (PKG / f"data/hinge-{lim:g}.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
