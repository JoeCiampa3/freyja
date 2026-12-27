"""Memo 164, pitch: (1) how big can the wheel on the pitch axis be, and (2) where can the AKE60-8 sit with its axis PARALLEL to the pitch axis, so
that its drum drives that wheel directly, with no pulley? Writes data/pitch.json.

The motor carries memo 156's 3 mm round it and at each end. The drum is on the motor's face, its groove in the wheel's plane. `fixed`: bolted to the
chest, clear of the fall room; `ride`: on the shoulder block, moving with the joint in a fall."""
import json
import math

import numpy as np

from frame import HERE, Axes, covered
from closures import MEMBER_R
from load import load
import scorecard as sc
import shoulder_packaging as sp
import layout as lay

d = load()
room = d["room"]; s, G = room.s, room.G
ax = Axes(s)
m = np.cross(s.u1, ax.n)
q1s, q2s = ax.q_of(d["D12"])
OD, LEN, DRUM_W = 69.0, 25.0, 12.0


def wheel_table():
    az = np.arange(0, 360, 10.0)
    out = {}
    for at in (-20, -15, -10, -5, 0, 5, 10, 15, 20):
        best = 0.0
        for r in np.arange(14, 61, 1.0):
            P = s.sjc + at * s.u1 + r * (np.cos(np.radians(az))[:, None] * ax.n + np.sin(np.radians(az))[:, None] * m)
            low = min(covered(s, P, ax.R(a, b)).min() for a, b in zip(q1s, q2s))
            if low < 0:
                break
            best = r
        out[at] = best
    return out


def motor(mode, T, rmin):
    """rmin: least centre distance (wheel and motor side by side)."""
    wall = room.swept(room.wall0, T) if mode == "ride" else room.wall0
    hard = room.hard0
    if mode == "fixed":
        ko = sp.KeepOut(s.pivot, s.sjc, s.R_B, MEMBER_R, math.radians(lay.FALL_ROT_DEG), T)
        hard = np.minimum(hard, ko.sdf(G.P).reshape(G.shape).astype(np.float32))
    loc = s.cylinder_points(np.zeros(3), s.u1, OD / 2 + sc.MOUNT_R, LEN + sc.MOUNT_END, step=5.0)
    az = np.radians(np.arange(150, 330, 3.0))
    rows = []
    for at in np.arange(-22, 23, 2.0):                     # the wheel's plane along the pitch axis
        for side in (1, -1):                               # which side of that plane the motor's body is on
            c_at = at + side * (DRUM_W / 2 + LEN / 2)
            for D in np.arange(rmin, 171, 4.0):
                C = s.sjc + c_at * s.u1 + D * (np.cos(az)[:, None] * ax.n + np.sin(az)[:, None] * m)
                X = (C[:, None] + loc[None]).reshape(-1, 3)
                h = G.sample(hard, X).reshape(len(az), -1).min(1)
                w = G.sample(wall, X).reshape(len(az), -1).min(1)
                F = s.sjc + at * s.u1 + D * (np.cos(az)[:, None] * ax.n + np.sin(az)[:, None] * m)     # the drum
                L = F[:, None] + np.linspace(0, 1, 40)[None, :, None] * (s.sjc + at * s.u1 - F)[:, None]
                ln = G.sample(room.line, L.reshape(-1, 3)).reshape(len(az), -1).min(1) - 3.0
                for i in range(len(az)):
                    rows.append((min(h[i], ln[i]), max(0, -w[i]), at, side, D, math.degrees(az[i]), h[i], ln[i]))
    R = np.array(rows)
    ok = R[R[:, 0] >= 0]
    def rec(x):
        return dict(zip(("limits_margin_mm", "dent_mm", "wheel_plane_mm", "side", "centre_distance_mm", "azimuth_deg", "room_margin_mm", "line_margin_mm"), np.round(x, 1).tolist()))
    cost = R[:, 1] + 4 * np.maximum(0, -R[:, 0])
    return {"mode": mode, "travel_mm": T, "fits": len(ok) > 0, "least_dent": rec(ok[np.argmin(ok[:, 1])]) if len(ok) else None, "nearest_miss": rec(R[np.argmin(cost)])}


if __name__ == "__main__":
    out = {"wheel_radius_under_skin_in_every_pose_mm": wheel_table(), "motor": [motor(*c) for c in (("ride", 0.0, 64), ("ride", 45.0, 64), ("ride", 60.0, 64), ("fixed", 60.0, 64))]}
    (HERE / "data/pitch.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=0))
