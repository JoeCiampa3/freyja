"""dg-017, memo 167b: where her shoulder joint belongs across her body, by independent routes, and what moving it in changes. Changes nothing in the model.
Rooms are read from room.npz (chest frame, x forward, y left, z up, right shoulder at negative y). Writes data/joint_place.json."""
import json
import numpy as np
from fit import samp
from paths import PKG, SJC
H, TIP, S = 1700.0, 185.8, abs(float(SJC[1]))
AI, AI_SD, GH, HO = 0.67, 0.10, 50.56, 24.17                  # women: acromion index (59); socket to outer edge of the arm bone, head centre to that edge, mm (351)
half = 365 / 2 * H / 1626; half_sd = 19 / 2 * H / 1626         # women: bone-to-bone shoulder width 365 (US Army 2012), SD 19 (US 19 to 65), stature 1626
xray = AI * GH - (GH - HO); xray_sd = AI_SD * GH               # how far the shoulder tip stands outside the head's centre
MAN_GH, MAN_TIP = 156.3, 171.1                                 # the recorded man, arm at its lowest, mean of 18 recordings (acromion_marker.py)
rows = {"xray, from her own tip": TIP - xray, "xray, from an average woman's tip": half - xray, "recorded man's ratio, from her own tip": TIP * MAN_GH / MAN_TIP, "recorded man's ratio, from an average woman's tip": half * MAN_GH / MAN_TIP,
        "fitted male skeleton (memo 108)": 165.3, "her mesh's own rig, arms 43 deg out": 158.9}
four = np.array(list(rows.values())[:4]); best = float(four.mean())
out = {"today_mm": round(S, 1), "tip_outside_centre_xray_mm": [round(xray, 1), round(xray_sd, 1)], "average_womans_half_width_mm": [round(half, 1), round(half_sd, 1)], "routes_mm": {k: round(v, 1) for k, v in rows.items()}, "best_mm": round(best, 1), "low_high_of_all_mm": [round(min(rows.values()), 1), round(max(rows.values()), 1)],
       "source_table": {"women_acromion_and_joint_lateral_mm": [181, 181], "men": [209, 209], "note": "Dumas, as printed in a comparison paper: the joint is put straight below the shoulder tip"}, "room": {}}
for d in (0, 10, 17, 25):
    c = SJC + [0, d, 0]; out["room"][d] = {"from_midline_mm": round(S - d, 1), "to_nearest_chest_skin_mm": round(-float(samp("skin", c)[0]), 1) if samp("skin", c)[0] < 0 else round(float(samp("skin", c)[0]), 1), "to_ribs_mm": round(abs(float(samp("wall", c)[0])), 1), "wall_raw": round(float(samp("wall", c)[0]), 1)}
(PKG / "data/joint_place.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
