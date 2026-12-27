"""dg-017: the hinge against everything that rides round it, and the straight runs of rope from it. Lattice of 1.5 mm in the carrier's frame (there the hinge's tube never moves). Writes data/check_hinge.json."""
import json, sys
import numpy as np
import fit
from fit import Fit, PKG, SJC, AXIS, POINT, WHEEL_R, WHEEL_H, NECK, CORE, NECK_TO
from check_fit import cyl, capsule
H = 1.5; a = np.arange(-125, 80.1, H); X = np.stack(np.meshgrid(a, np.arange(-70, 170, H), np.arange(-90, 90, H), indexing="ij"), -1).reshape(-1, 3); o = POINT - SJC; TUBE = cyl(X, o, AXIS, 0.0, 88.0, 20.0); X = X[TUBE]; ml = H ** 3 / 1000; out = {}
for name in sys.argv[1:]:
    F = Fit(True, deg=8.0); g, c1, c2, fx, ca, k = F.solids(np.array(json.loads((PKG / f"data/fit/{name}.json").read_text())["v"])); _, R1, R = F.top(g, c1, c2, F.B, F.Q); w = {"pitch wheel": 0.0, "roll's turning wheels": 0.0, "roll wheel": 0.0, "arm": 0.0}; w["pitch wheel"] = cyl(X, c1, g.u, *fx[0]).sum() * ml; w["roll's turning wheels"] = sum(cyl(X, c1, g.u, *s).sum() for s in fx[1:] + ca) * ml
    lines = []; mid = (fx[0][0] + fx[0][1]) / 2; C = c1 + mid * g.u; s0 = float((C - o) @ g.u / (AXIS @ g.u)); E = o + s0 * AXIS; d = np.linalg.norm(C - E); end = c1 + (fx[1][0] + fx[1][1]) / 2 * g.u
    for i in range(len(F.Q)):
        o2 = c1 + R1[i] @ (c2 - c1); top = o2 - R[i] @ c2; w["roll wheel"] = max(w["roll wheel"], cyl(X, o2, R1[i] @ g.a2, k - WHEEL_H, k + WHEEL_H, WHEEL_R).sum() * ml); w["arm"] = max(w["arm"], (capsule(X, top, top + NECK_TO * F.Q[i], NECK) | cyl(X, top, F.Q[i], NECK_TO, 125, CORE)).sum() * ml)
    out[name] = {"overlap_with_the_hinge_tube_ml": {q: round(float(v), 2) for q, v in w.items()}, "pitch_rope_leaves_the_hinge_line_at_mm": round(s0, 1), "straight_run_to_the_pitch_wheel_mm": round(float(d), 1), "gap_between_tube_and_wheel_rims_mm": round(float(d - 20 - WHEEL_R), 1), "hinge_line_to_roll_rope_entry_mm": round(float(np.linalg.norm(np.cross(end - o, AXIS))), 1), "angle_hinge_to_pitch_axis_deg": round(float(np.degrees(np.arccos(abs(AXIS @ g.u)))), 0)}
(PKG / "data/check_hinge.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
