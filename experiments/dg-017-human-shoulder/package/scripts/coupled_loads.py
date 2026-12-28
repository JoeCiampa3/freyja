"""dg-017, memo 167c: one motor for roll and the hinge together, geared `ratio` hinge degrees per roll degree: its torque and speed at the roll joint over gimbal_loads.py's strokes, first bare, then with a spring that carries the
hinge's own weight load for the empty arm at the mean of all directions held. Torques are added as sizes, an upper bound. Usage: coupled_loads.py <fit name> <ratio>; writes data/coupled_loads.json."""
import json, sys
import numpy as np
import gimbal_loads as gb
import girdle_loads as gl
from fit import Gimbal, PKG, Z, thin
from couple import back
L = json.loads((PKG / f"data/fit/{sys.argv[1]}.json").read_text()); ratio = float(sys.argv[2]); g = Gimbal(np.array(L["pitch_axis"])); D = thin(Z["dirs"], 6.0)
gb.carrier = lambda X, moving: back(g, lambda q1, q2: ratio * q2, X, 40)[0]                     # the hinge follows the roll joint, no dead band
relief = float(np.mean(gb.run(D, 0, g, True, gl.segments(0.0))["hinge"][0])); out = {"spring_relief_at_hinge_Nm": round(relief, 1)}
for lab, pay, sp, sel in (("empty, 222 deg/s", 0, 222.0, gb.SPANS[:2]), ("1 kg, 180 deg/s", 1.0, 180.0, gb.SPANS[:2]), ("short strokes, 1 kg", 1.0, 180.0, gb.SPANS[2:])):
    R = []
    for a, b in gb.pairs(n=60, spans=sel):
        D1, T = gb.stroke(a, b, sp); r = gb.run(D1, T, g, True, gl.segments(pay)); f = max(1.0, max(r[k][1].max() for k in ("pitch", "roll")) / (1.75 * sp)); r = gb.run(D1, T * f, g, True, gl.segments(pay)) if f > 1 else r; m = r["hinge"][1] > 1.0
        q, h, p = r["roll"][0], r["hinge"][0], r["pitch"]; both = q + ratio * h * m; bs = q + ratio * np.maximum(0, abs(h - relief)) * m; R.append([p[0].max(), q.max(), h.max(), both.max(), np.sqrt((both ** 2).mean()), bs.max(), np.sqrt((bs ** 2).mean()), r["roll"][1].max(), p[1].max()])
    out[lab] = dict(zip(("pitch_Nm", "roll_Nm", "hinge_Nm", "roll+hinge_Nm", "roll+hinge_rms_Nm", "with spring_Nm", "with spring_rms_Nm", "roll_deg_s", "pitch_deg_s"), np.array(R).max(0).round(1).tolist()))
h = gb.run(D, 0, g, True, gl.segments(1.0)); out["hold 1 kg"] = {"pitch": round(float(h["pitch"][0].max()), 1), "roll": round(float(h["roll"][0].max()), 1), "hinge": round(float(h["hinge"][0].max()), 1), "roll+hinge": round(float((h["roll"][0] + ratio * h["hinge"][0]).max()), 1), "with spring": round(float((h["roll"][0] + ratio * abs(h["hinge"][0] - relief)).max()), 1)}
(PKG / "data/coupled_loads.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
