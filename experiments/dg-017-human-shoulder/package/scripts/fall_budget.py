"""dg-017, memo 167e: how far the ribs must give for each side-fall budget, both drives and the hanging arm, shoulder pushed in along the collarbone. Travel = stroke less 13 mm of cover (fall_swing.py), stroke = 1.25 E / (0.6 F).
A drive's turn is up to 28 degrees either way, the best at each step. Usage: fall_budget.py <hinge fit name>; writes data/in17/fall_budget.json and the section picture's data."""
import json, sys
import numpy as np
from fall_map import HOME, core, fixed_drive
from sidefall import dent, path, solids, PH
COVER = 13.0; CASES = {"today's rule, 540 J, 20 kN": (540, 20), "her own mass, 416 J, 20 kN": (416, 20), "her own mass, 401 J, 40 kN": (401, 40), "today's energy, 540 J, 40 kN": (540, 40), "joints give, 290 J, 20 kN": (290, 20)}
H = solids(sys.argv[1]); P = {"fixed drive": fixed_drive(), "hinge drive": np.vstack([v for k, v in H.items() if k != "tube"])}; ARM = {f"arm {o} deg out": core(o, 0) for o in (0, 8, 15, 20)}; T = np.arange(0, 58, 1.0); k0 = int(np.argmin(abs(PH))); near = abs(PH) <= 28; out = {}
S = {k: np.maximum.accumulate([dent(v, t, 0) for t in T]) for k, v in (P | ARM).items()}; B = {}
for k, v in P.items():
    M = np.array([[dent(v, t, a) if n else 1e6 for a, n in zip(PH, near)] for t in T]); B[k] = np.array([x[0] for x in path(M)])
for n, (e, f), cover in [(n + c, v, x) for n, v in CASES.items() for c, x in (("", COVER), (", no cover", 0.0))]:
    s = 1.25 * e / (0.6 * f); t = max(0.0, s - cover); i = min(int(np.ceil(t)), len(T) - 1); out[n] = {"stroke_mm": round(s, 1), "travel_mm": round(t, 1), "ribs_straight_mm": {k: round(float(v[i]), 1) for k, v in S.items()}, "ribs_turning_mm": {k: round(float(v[i]), 1) for k, v in B.items()}}; print(n, out[n])
out["standing"] = {k: round(float(v[0]), 1) for k, v in S.items()}; print(out["standing"]); (HOME / "data/in17/fall_budget.json").write_text(json.dumps(out, indent=1))
