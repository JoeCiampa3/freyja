"""Memo 166b: the room the chest-fixed drive parts sweep out of the upper arm, seen from the arm, over every direction the arm needs. Slices along the arm from its top end."""
import json

import numpy as np

from free_parts import P, S, c1, c2, d, s
from mech import AX, HERE, robot_fast

D = np.vstack([[0, 0, -1.0], d["D"]]); q = AX.q_of(D); Z = np.arange(0, 131, 10.0); A = np.arange(-180, 180, 15.0); near = np.full((len(Z), len(A)), 99.0); hang = near.copy(); who = np.zeros((len(Z), len(A)), int); deep = np.zeros(len(D))
for i, dd in enumerate(D):
    R1, R = AX.Rp(q[0][i]), AX.R(q[0][i], q[1][i]); X = (P - robot_fast(R1, R, c1, c2)) @ R; z = -X[:, 2]; r = np.hypot(X[:, 0], X[:, 1]); a = np.degrees(np.arctan2(X[:, 0], X[:, 1]))     # 0 = inward (her left), 90 = forward
    k = np.round(z / 10).astype(int); j = np.floor((a + 180) / 15).astype(int) % len(A); ok = (k >= 0) & (k < len(Z)) & (r < 60); f = np.full(near.shape, 99.0); np.minimum.at(f, (k[ok], j[ok]), r[ok]); b = f < near; near[b] = f[b]; who[b] = i
    if i == 0:
        hang = f.copy()
skin = np.zeros(near.shape)
for a_, ang in enumerate(A + 7.5):
    u = np.array([np.sin(np.radians(ang)), np.cos(np.radians(ang)), 0]); t = np.arange(0, 80, 0.5)
    for k, z in enumerate(Z):
        v = s.sd_arm(s.sjc + t[:, None] * u + np.array([0, 0, -z])); o = np.flatnonzero(v < 0); skin[k, a_] = t[o[0]] if len(o) else np.nan
print("rows: mm down the arm | skin radius min..max | nearest swept part from the arm's axis (all directions), its angle, and arm direction | hanging only")
for k, z in enumerate(Z):
    a = near[k].argmin(); print(int(z), np.nanmin(skin[k]).round(), np.nanmax(skin[k]).round(), "|", near[k].min().round(1), "at", A[a] + 7.5, D[who[k, a]].round(2), "| hang", hang[k].min().round(1), "| share of the ring's angles inside the skin", np.mean(near[k] < np.nan_to_num(skin[k])).round(2))
(HERE / "data/arm-room.json").write_text(json.dumps({"down_the_arm_mm": Z.tolist(), "angle_deg_from_inward_to_forward": (A + 7.5).tolist(), "skin_radius_mm": np.nan_to_num(skin).tolist(), "swept_to_radius_mm": near.round(1).tolist(), "hanging_radius_mm": hang.round(1).tolist()}) + "\n")
