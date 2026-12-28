"""Memo 166: the best rope layout checked a second way, and the things the search left out. `check.py <layout.json>`.

A 1.5 mm lattice of points round the shoulder is marked part or cover by each solid's own formula, pose by pose, and distances come from a Euclidean distance transform, so nothing
here is shared with mech.py's surface points and nearest-point trees except the skin and rib fields. Then: where the pitch motor goes, the rib dent for side-fall travel, and what
hanging the arm off the axes does to the holding torque."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt

from mech import AX, CORE, HERE, NECK, NECK_TO, robot_fast
from frame import thin
from joint import place
from load import load

U, A2, N = AX.u1, AX.a2, AX.n
L = json.loads(Path(sys.argv[1]).read_text()); d = load(); s = place(d["room"].s)
c1, c2 = np.array(L["pitch_axis_mm"]), np.array(L["roll_axis_mm"]); fixed, carried, Q = L["fixed"], L["carried"], L["roll_part"]
H = 1.5; g = np.arange(-120, 120.1, H); X = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3); sh = (len(g),) * 3
KEEP = np.linalg.norm(X, axis=1) < 118; X = X[KEEP]; W = s.sjc + X
thor = s.sd_thorax(W) - s.t > 0; ball0 = np.linalg.norm(X, axis=1) < s.R_B


def cyl(P, o, ax, lo, hi, r):
    v = P - o; t = v @ ax; return (t >= lo) & (t <= hi) & (np.einsum("ij,ij->i", v, v) - t * t <= r * r)


def capsule(P, a, b, r):
    v, e = P - a, b - a; t = np.clip(v @ e / (e @ e), 0, 1); return np.linalg.norm(v - t[:, None] * e, axis=1) <= r


FIX = np.zeros(len(X), bool)
for lo, hi, r in fixed:
    FIX |= cyl(X, c1, U, lo, hi, r)
CAR = np.zeros(len(X), bool)
for lo, hi, r in carried:
    CAR |= cyl(X, c1, U, lo, hi, r)


def run(D):
    out = {"directions": len(D), "skin_ball_fixed": [], "skin_ball_with_arm": [], "arm_overlap_ml": [], "roll_in_pitch_ml": [], "hang": None}
    q = AX.q_of(D)
    for i, dd in enumerate(D):
        R1, R = AX.Rp(q[0][i]), AX.R(q[0][i], q[1][i]); top = robot_fast(R1, R, c1, c2); o2 = c1 + R1 @ (c2 - c1); a2 = R1 @ A2
        roll = np.logical_or.reduce([cyl(X, o2, a2, lo, hi, r) for lo, hi, r in L.get("roll_steps") or [(Q[2] - Q[1], Q[2] + Q[1], Q[0])]])
        arm = capsule(X, o2 + 0.3 * (top - o2), top, NECK) | capsule(X, top, top + NECK_TO * dd, NECK) | cyl(X, top, dd, NECK_TO, 130, CORE)
        out["arm_overlap_ml"].append(float(((FIX | CAR) & arm).sum() * H ** 3 / 1000)); out["roll_in_pitch_ml"].append(float((FIX & roll).sum() * H ** 3 / 1000))
        flesh = s.sd_arm((X - top) @ R + s.sjc) - s.t > 0; parts = FIX | CAR | roll
        for key, ball in (("skin_ball_fixed", ball0), ("skin_ball_with_arm", np.linalg.norm(X - top, axis=1) < s.R_B)):
            full = np.ones(sh, bool); full[KEEP.reshape(sh)] = ~(thor | flesh | ball); dist = distance_transform_edt(full, sampling=H)[KEEP.reshape(sh)]
            out[key].append(float(dist[parts].max()))
    return {k: (v if not isinstance(v, list) else {"hanging": round(v[0], 1), "worst": round(max(v), 1), "95th": round(float(np.percentile(v, 95)), 1)}) for k, v in out.items() if v is not None}


def dents():
    F = s.sjc + X[FIX]; f = {t: round(max(0.0, 2.0 - float(s.wall(F - t * s.uc).min())), 1) for t in (0, 30, 45, 60)}
    return f


def pitch_motor(step=6):
    """The 69 x 25 mm motor (3 mm of room round it) parallel to the pitch axis with its drum in the wheel's plane: least rib dent with the motor inside the chest's skin."""
    p = 0.5 * (fixed[0][0] + fixed[0][1]); a, b = A2, np.cross(U, A2); best = []
    from mech import ring
    r = ring(37.5, 15.5, 7.0); D = thin(d["D"], 14.0); q = AX.q_of(D); tt = np.arange(0, 121, 8.0)
    arms = np.vstack([robot_fast(AX.Rp(q[0][i]), AX.R(q[0][i], q[1][i]), c1, c2) + tt[:, None] * dd for i, dd in enumerate(D)])
    # the roll stage's own sweep, a disc round the pitch axis
    rmax = float(np.hypot(Q[0], abs(Q[2]) + Q[1])) + 2
    for side in (-1, 1):
        for D0 in range(36, 160, step):
            for ph in np.radians(np.arange(0, 360, 8)):
                z = p + side * (15.5 + 8); c = c1 + z * U + D0 * (np.cos(ph) * a + np.sin(ph) * b); P = c + r[:, :1] * a + r[:, 1:2] * b + r[:, 2:] * U
                out = max(0.0, float(-(s.sd_thorax(s.sjc + P) - s.t).min()))
                if out > 12:
                    continue
                v = arms - c; t = v @ U; clear = np.hypot(np.maximum(0, np.linalg.norm(v - t[:, None] * U, axis=1) - 37.5), np.maximum(0, abs(t) - 15.5)).min()
                w = P - c1; t = w @ U; roll = ((np.linalg.norm(w - t[:, None] * U, axis=1) < rmax) & (abs(t) < Q[0])).any()
                if clear < NECK or roll:
                    continue
                best.append({"skin_out_mm": round(out, 1), "rib_dent_mm": round(max(0.0, 2 - float(s.wall(s.sjc + P).min())), 1), "rib_dent_45_travel_mm": round(max(0.0, 2 - float(s.wall(s.sjc + P - 45 * s.uc).min())), 1),
                             "from_wheel_mm": D0, "side": side, "centre_from_joint_mm": c.round(0).tolist()})
    return {f"skin_out_up_to_{k}": min((x for x in best if x["skin_out_mm"] <= k), key=lambda x: x["rib_dent_mm"], default=None) for k in (0, 5, 10)}


def torque():
    """Holding torque about each axis with 1 kg in the hand and the elbow straight: today's axes against these, over the required directions."""
    snap = {}
    import xml.etree.ElementTree as ET
    r = ET.parse(HERE.parents[1] / "sim/models/freyja.xml").getroot(); z = 0.0; M, C = 0.0, 0.0
    for b in ("upper_arm_right", "forearm_right", "hand_right"):
        e = next(x for x in r.iter("body") if x.get("name") == b); i = e.find("inertial"); z += -float(e.get("pos").split()[2]) if b != "upper_arm_right" else 0
        m, cz = float(i.get("mass")), -float(i.get("pos").split()[2]); M += m; C += m * (z + cz); snap[b] = m
    M += 1.0; C += 1.0 * (z + cz); C = C / M * 1000                                # the payload sits at the hand's centre of mass
    D = thin(d["D"], 8.0); q = AX.q_of(D); T = {}
    for name, a, b in (("today", np.zeros(3), np.zeros(3)), ("this layout", c1, c2)):
        t = []
        for i, dd in enumerate(D):
            R1, R = AX.Rp(q[0][i]), AX.R(q[0][i], q[1][i]); com = robot_fast(R1, R, a, b) + C * dd; F = np.array([0, 0, -9.81 * M]); o2 = a + R1 @ (b - a)
            t.append((np.cross(com - a, F) @ U / 1000, np.cross(com - o2, F) @ (R1 @ A2) / 1000))
        T[name] = np.abs(np.array(t)).max(0).round(2).tolist()
    return {"arm_plus_1kg_kg": round(M, 2), "com_mm": round(C), "peak_hold_pitch_roll_Nm": T}


if __name__ == "__main__":
    np.random.seed(1); D = np.vstack([[0, 0, -1.0], thin(d["D"][np.random.permutation(len(d["D"]))], 16.0)]); D = D[:: int(sys.argv[2]) if len(sys.argv) > 2 else 1]
    out = {"layout": Path(sys.argv[1]).name, "lattice": run(D), "rib_dent_for_side_fall_travel_mm": dents(), "pitch_motor": pitch_motor(), "torque": torque()}
    print(json.dumps(out, indent=1)); (HERE / "data" / ("check-" + Path(sys.argv[1]).name)).write_text(json.dumps(out, indent=1))
