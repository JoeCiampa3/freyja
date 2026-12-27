"""Memo 164, double joint: where can the 87 mm roll motor ride on the small segment that pitch turns? For each trial place the motor turns with pitch
through every required pose; the score is how far it stands out past the skin (less the 5 mm shell), into the ribs or spine, or into the arm's hard
core, whichever is worst. Fixed places are searched twice: axis parallel to roll (one wheel straight to another) and any axis. usage: rider.py [seed]"""
import json
import sys

import numpy as np
from scipy.optimize import minimize

from frame import HERE, Axes, Skin
from load import load
import layout as lay

MOTORS = {"AKE80-8": (87.0, 32.0), "AKE60-8": (69.0, 25.0), "RO60 lite kit": (69.0, 24.0)}
MOUNT_R, MOUNT_END, R_COL = 3.0, 6.0, 22.0
d = load(); room = d["room"]; s, G = room.s, room.G
ax = Axes(s)
skin = Skin(s)
Q12 = np.column_stack(ax.q_of(d["D12"])); Q20 = np.column_stack(ax.q_of(d["D20"]))
SR = np.vstack([s.cylinder_points(np.zeros(3), np.array([0, 0, 1.0]), 1.0, 2.0, step=0.35)])      # unit cylinder, scaled below
B0 = np.column_stack([s.u1, ax.a2, ax.n])                                                      # pitch-frame coordinates (along pitch, along roll, toward arm)


def cyl(c, w, r, L):
    w = w / np.linalg.norm(w)
    a = np.cross(w, [0.31, 0.52, 0.8]); a /= np.linalg.norm(a)
    return c + np.column_stack([SR[:, 0] * r, SR[:, 1] * r, SR[:, 2] * L / 2]) @ np.vstack([a, np.cross(w, a), w])


def parts(c, w, r, L, Q):
    """Per pose: skin bulge, depth into ribs/spine, depth into the arm's core (all mm, positive is bad). c, w in pitch-frame coordinates."""
    X0 = cyl(c, w, r, L)
    out = np.empty((len(Q), 3))
    th0 = np.arctan2(np.array([0, 0, -1.0]) @ ax.n, np.array([0, 0, -1.0]) @ s.u1)
    for i, (q1, q2) in enumerate(Q):
        P = s.sjc + (X0 @ B0.T) @ ax.Rp(q1).T
        out[i, 0] = skin.bulge(P, ax.R(q1, q2)).max()
        v = np.minimum(G.sample(room.wall0, P), G.sample(room.F.spine, P))
        out[i, 1] = -np.where(v < -500, 500.0, v).min()                        # beyond the lattice there is neither rib nor spine
        a = B0.T @ (ax.R(0, q2) @ np.array([0, 0, -1.0]))                     # the arm's direction in the pitch frame
        t = X0 @ a; rho = np.linalg.norm(X0 - t[:, None] * a, axis=1)
        g = np.where(t >= s.R_B, rho - R_COL, np.hypot(np.maximum(s.R_B - t, 0), np.maximum(rho - R_COL, 0)))
        out[i, 2] = -g.min()
    return out


PM = next(m for m in json.loads((HERE / "data/pitch.json").read_text())["motor"] if m["mode"] == "ride" and m["travel_mm"] == 60.0)["least_dent"]
_az = np.radians(PM["azimuth_deg"])
PMC = s.sjc + (PM["wheel_plane_mm"] + PM["side"] * 18.5) * s.u1 + PM["centre_distance_mm"] * (np.cos(_az) * ax.n + np.sin(_az) * np.cross(s.u1, ax.n))


def chest_side(c, w, r, L, Q):
    """Per pose: how far the riding motor runs into the collarbone member or the pitch motor (mm, positive is bad)."""
    X0, out = cyl(c, w, r, L), []
    a, b = s.sjc - s.R_B * s.uc, s.pivot
    for q1, _ in Q:
        P = s.sjc + (X0 @ B0.T) @ ax.Rp(q1).T
        t = np.clip((P - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        bone = np.linalg.norm(P - a - t[:, None] * (b - a), axis=1) - 13.36
        out.append(-min(bone.min(), lay.cyl_sd(P, PMC, s.u1, 34.5, 25.0).min()))
    return np.array(out)


def cost(x, r, L, Q, free):
    w = np.array([0, 1.0, 0]) if not free else np.array([np.sin(x[3]) * np.cos(x[4]), np.cos(x[3]), np.sin(x[3]) * np.sin(x[4])])
    c = np.asarray(x[:3])
    p = parts(c, w, r, L, Q)
    # the joint's own core: an 18 mm ball about the centre must stay free of the motor
    X = c - 0.0
    t = X @ w; rad = np.linalg.norm(X - t * w)
    core = np.hypot(max(0, rad - r), max(0, abs(t) - L / 2))
    if REAL:                                            # everything a working drive needs: room for the wheels, the arm, the ribs and the chest-side parts
        D_ = np.hypot(c[0], c[2])
        hit = chest_side(c, w, r, L, Q)
        p = np.column_stack([p, hit])
        return max(0.0, p[:, 0].max()) + 5 * (max(0, p[:, 1].max()) + max(0, p[:, 2].max()) + max(0.0, hit.max()) + max(0.0, WHEELS - D_)), p
    return max(p[:, 0].max(), 1.5 * max(0, p[:, 1].max()), 3 * max(0, p[:, 2].max()), 3 * max(0.0, 18.0 - core)), p


REAL, WHEELS = False, 23.0 + 7.5 + 1.5      # the least distance between the roll axis and the motor's: wheel, drum and rope


def run(name, free, seed=0, n=400):
    od, ln = MOTORS[name]; r, L = od / 2 + MOUNT_R, ln + MOUNT_END
    rng = np.random.default_rng(seed)
    X = np.column_stack([rng.uniform(-90, 90, n), rng.uniform(-90, 90, n), rng.uniform(-90, 60, n), np.arccos(rng.uniform(-1, 1, n)), rng.uniform(0, 2 * np.pi, n)])
    J = np.array([cost(x, r, L, Q20, free)[0] for x in X])
    best = None
    for i in np.argsort(J)[:3]:
        x = X[i][:5 if free else 3]
        for size in (10.0, 3.0):
            sim = np.vstack([x] + [x + (size if k < 3 else size / 40) * np.eye(len(x))[k] for k in range(len(x))])
            x = minimize(lambda y: cost(y, r, L, Q20, free)[0], x, method="Nelder-Mead", options={"initial_simplex": sim, "maxiter": 110, "xatol": .1, "fatol": .05}).x
        j, p = cost(x, r, L, Q12, free)
        if best is None or j < best[0]:
            best = (j, x, p)
    j, x, p = best
    k = int(np.argmin(np.linalg.norm(Q12, axis=1)))
    return {"motor": name, "axis": "any" if free else "parallel to roll", "x": np.round(x, 2).tolist(), "score_mm": round(j, 1), "bulge_worst_mm": round(p[:, 0].max(), 1), "bulge_median_mm": round(float(np.median(p[:, 0])), 1),
            "share_of_poses_bulging": round(float((p[:, 0] > 0).mean()), 2), "ribs_worst_mm": round(p[:, 1].max(), 1), "arm_core_worst_mm": round(p[:, 2].max(), 1),
            "bulge_near_rest_mm": round(p[k, 0], 1), "ribs_near_rest_mm": round(p[k, 1], 1), "chest_side_worst_mm": round(p[:, 3].max(), 1) if p.shape[1] > 3 else None, "worst_q_deg": np.degrees(Q12[p[:, 0].argmax()]).round().tolist(), "from_pitch_axis_mm": round(float(np.hypot(x[1], x[2])), 1)}


if __name__ == "__main__":
    name, free, seed = sys.argv[1], sys.argv[2] == "any", int(sys.argv[3])
    REAL = sys.argv[2] == "real"
    row = run(name, free, seed)
    if REAL:
        row["axis"] += ", with its wheels and clear of everything"
    (HERE / f"data/rider-{name.replace(' ', '_')}-{sys.argv[2]}-{seed}.json").write_text(json.dumps(row, indent=1) + "\n")
    print(json.dumps(row))
