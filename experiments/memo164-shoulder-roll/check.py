"""Memo 164: the main numbers a second way, plus the finer pitch-motor fit. Writes data/check.json. usage: check.py pitch | rider"""
import json
import sys

import numpy as np
from scipy import ndimage
from scipy.optimize import minimize

sys_argv, sys.argv = sys.argv, ["x", "AKE80-8", "par", "0"]
import rider as r  # noqa: E402
from frame import HERE, rot  # noqa: E402
import layout as lay  # noqa: E402
import scorecard as sc  # noqa: E402

s, G, room, ax = r.s, r.G, r.room, r.ax
m = np.cross(s.u1, ax.n)
WHEEL_R, DRUM_R, ROPE, W = 23.0, 7.5, 1.5, 12.0


def pitch():
    """The 69 mm motor beside the joint, its axis within 3 deg of the pitch axis (the lean a rope will take without leaving its groove), found with a
    local polish; then the dent measured again straight from the rib model, not from the lattice."""
    out = {}
    loc = {st: s.cylinder_points(np.zeros(3), s.u1, 34.5 + sc.MOUNT_R, 25 + sc.MOUNT_END, step=st) for st in (5.0, 2.5)}
    for T in (0.0, 45.0, 60.0):
        wall = room.swept(room.wall0, T)

        def place(x):
            az = np.radians(x[2])
            w = rot(ax.n, np.radians(x[3])) @ rot(m, np.radians(x[4]))
            F = s.sjc + x[0] * s.u1 + x[1] * (np.cos(az) * ax.n + np.sin(az) * m)            # the drum's middle
            return F, w, F + x[5] * (W / 2 + 12.5) * (w @ s.u1)

        def cost(x, st=5.0, full=False):
            F, w, C = place(x)
            P = loc[st] @ w.T + C
            h = G.sample(room.hard0, P).min(); d = max(0.0, -G.sample(wall, P).min())
            wheel = np.hypot(abs(x[0]) + W / 2, WHEEL_R + 1.0) - s.R_B                        # the pitch wheel must stay in the ball
            lean = max(abs(x[3]), abs(x[4])) - 3.0
            return (d, h, wheel) if full else d + 6 * max(0, -h) + 6 * max(0, wheel) + 3 * max(0, lean) + 6 * max(0, WHEEL_R + DRUM_R + ROPE - x[1])
        best = None
        for side in (1, -1):
            for a0 in (0.0, -8.0, 8.0):
                for az0 in (215.0, 235.0, 255.0):
                    x0 = np.array([a0, 70.0, az0, 0.0, 0.0])
                    f = lambda y: cost(np.append(y, side))
                    sim = np.vstack([x0] + [x0 + q * e for q, e in zip((4, 5, 10, 2, 2), np.eye(5))])
                    y = minimize(f, x0, method="Nelder-Mead", options={"initial_simplex": sim, "maxiter": 300, "xatol": .05, "fatol": .02}).x
                    if best is None or f(y) < best[0]:
                        best = (f(y), np.append(y, side))
        x = best[1]
        d, h, wh = cost(x, 2.5, True)
        F, w, C = place(x)
        P = loc[2.5] @ w.T + C
        direct = max(0.0, max(float(-(s.wall((P @ R.T + t)) - s.rib_gap).min()) for R, t in room.moves(T)))
        out[f"{T:g}"] = {"dent_mm": round(d, 1), "dent_straight_from_the_rib_model_mm": round(direct, 1), "limits_margin_mm": round(h, 1), "wheel_out_of_ball_mm": round(float(wh), 1), "wheel_plane_mm": round(x[0], 1),
                         "centre_distance_mm": round(x[1], 1), "azimuth_deg": round(x[2], 1), "tilt_deg": np.round(x[3:5], 1).tolist(), "side": int(x[5]), "centre": C.tolist(), "axis": (w @ s.u1).tolist(), "drum": F.tolist()}
        print(T, out[f"{T:g}"], flush=True)
    return out


def rider():
    """Bulge again by a different road: fill a 2 mm lattice with everything under the skin for one pose, take the distance to it, read it at the motor."""
    ax_ = np.arange(-130.0, 131.0, 2.0)
    P = s.sjc + np.array(np.meshgrid(ax_, ax_, ax_, indexing="ij")).reshape(3, -1).T
    best = json.loads((HERE / "data/rider-AKE80-8-real-0.json").read_text())["x"]
    loose = json.loads((HERE / "data/rider-AKE80-8-par-0.json").read_text())["x"]
    D0 = np.array([0, 0, -1.0]); w = np.array([0, 1.0, 0]); out = {}
    for name, x in (("geared 3:1, clear of everything", best), ("on the roll axis, clear of the arm, front", [0, 41.0, 0]), ("on the roll axis, clear of the arm, back", [0, -41.0, 0]), ("best place, cutting 11 mm into the arm's core", loose)):
        p = r.parts(np.array(x), w, 46.5, 38.0, r.Q12); hit = r.chest_side(np.array(x), w, 46.5, 38.0, r.Q12)
        k = int(p[:, 0].argmax()); row = {"x": x, "bulge_worst_mm": round(p[:, 0].max(), 1), "bulge_least_mm": round(p[:, 0].min(), 1), "ribs_worst_mm": round(p[:, 1].max(), 1), "arm_core_worst_mm": round(p[:, 2].max(), 1),
                                          "collarbone_or_pitch_motor_worst_mm": round(hit.max(), 1), "share_of_poses_hitting_them": round(float((hit > 0).mean()), 2)}
        rest = r.parts(np.array(x), w, 46.5, 38.0, np.zeros((1, 2)))[0]
        row["bulge_arm_hanging_mm"], row["ribs_arm_hanging_mm"] = round(rest[0], 1), round(rest[1], 1)
        for tag, (a, b) in (("worst", r.Q12[k]), ("hanging", (0.0, 0.0))):
            cov = (np.maximum.reduce([s.sd_thorax(P) - s.t, s.ball(P), s.sd_arm(P, ax.R(a, b)) - s.t]) >= 0).reshape([len(ax_)] * 3)
            E = ndimage.distance_transform_edt(~cov) * 2.0
            X = s.sjc + (r.cyl(np.array(x), w, 46.5, 38.0) @ r.B0.T) @ ax.Rp(a).T
            row[f"bulge_{tag}_second_way_mm"] = round(float(ndimage.map_coordinates(E, ((X - P[0]) / 2.0).T, order=1).max()), 1)
        X = s.sjc + r.cyl(np.array(x), w, 46.5, 38.0) @ r.B0.T
        trav = [T for T in np.arange(0, 61, 1.0) if G.sample(room.wall0, X - T * s.uc)[G.sample(room.wall0, X - T * s.uc) > -500].min() < 0]
        row["side_fall_travel_arm_hanging_mm"] = float(trav[0]) if trav else 60.0
        out[name] = row
        print(name, row, flush=True)
    return out


if __name__ == "__main__":
    which = sys_argv[1]
    (HERE / f"data/check-{which}.json").write_text(json.dumps({"pitch": pitch, "rider": rider}[which](), indent=1, default=float) + "\n")
