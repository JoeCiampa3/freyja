"""dg-017, memo 167c: a fall onto her side with a layout from fit.py. The joint is pushed in along the collarbone; everything that carries the arm goes with it and may turn about an upright line through the joint
(memo 166c's idea). Every turn from -60 to 60 degrees is tried at every step, and the path found is the one whose deepest dent is least, changing by at most 1.5 degrees a millimetre.
On the hinge row the hinge's own tube goes with the drive, since the drive hangs on it: `drive` leaves the tube out, `all` counts the tube and its rope wheel wherever they are not already through the ribs standing.
Rib depth is to 2 mm clear. Usage: sidefall.py <fit name> ...; writes data/sidefall/<name>.json."""
import json, sys
import numpy as np
import fit
from fit import Fit, samp, PKG, SJC, POINT, AXIS, UC, BALL, D0, ring, WHEEL_R, WHEEL_H
from motors import frame
TS, PH = np.arange(0, 58.0, 1), np.arange(-60, 61, 1.5)
i = np.arange(700) + .5; p_ = np.arccos(1 - 2 * i / 700); h_ = np.pi * (1 + 5 ** .5) * i; SPH = np.column_stack([np.cos(h_) * np.sin(p_), np.sin(h_) * np.sin(p_), np.cos(p_)])


def upright(a):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def solids(name):
    d = json.loads((PKG / f"data/fit/{name}.json").read_text()); F = Fit(d["case"][0] == "hinge", deg=40.0); g, c1, c2, fx, ca, k = F.solids(np.array(d["v"])); fr = frame(g.u); cy = lambda o, w, lo, hi, r: o + ring(r, (hi - lo) / 2, 5.0) @ frame(w).T + (lo + hi) / 2 * w   # noqa: E731
    P = {"pitch": np.vstack([cy(c1, g.u, *s) for s in fx]), "ropes": np.vstack([cy(c1, g.u, *s) for s in ca]), "roll": cy(c2, g.a2, k - WHEEL_H, k + WHEEL_H, WHEEL_R), "ball": BALL * SPH}
    if F.moving:
        P["tube"] = cy(POINT - SJC, AXIS, 0, 52, 20.0)
    return P


def dent(P, t, a):
    X = SJC + P @ upright(a).T - t * UC; return max(0.0, 2.0 - float(samp("wall", X).min()))


def path(M):
    """Least possible deepest dent on the way to each travel, starting unturned, with the turn that ends each."""
    k0 = int(np.argmin(abs(PH))); c = np.full(len(PH), 1e9); c[k0] = M[0, k0]; out = [(c[k0], 0.0)]; back = []
    for m in M[1:]:
        q = np.array([c[max(0, j - 1): j + 2].min() for j in range(len(PH))]); c = np.maximum(q, m); j = int(np.argmin(c + 1e-4 * abs(PH))); out.append((c[j], PH[j]))
    return out


if __name__ == "__main__":
    for name in sys.argv[1:]:
        P = solids(name); drive = np.vstack([v for k, v in P.items() if k != "tube"]); M = np.array([[dent(drive, t, a) for a in PH] for t in TS]); r = path(M); k0 = int(np.argmin(abs(PH))); at = [0, 29, 45, 57]; core = np.vstack([[22 * np.cos(q), 22 * np.sin(q), z] for q in np.arange(0, 6.28, .3) for z in np.arange(-230, -24, 5.0)])
        out = {"travel_mm": at, "straight_in": [round(float(np.maximum.accumulate(M[:, k0])[t]), 1) for t in at], "best_turn": [[round(float(r[t][0]), 1), float(r[t][1])] for t in at], "straight_by_part": {k: [round(dent(v, t, 0), 1) for t in at] for k, v in P.items()}, "hanging_arm_core": [round(dent(core, t, 0), 1) for t in at],
               "turn_28_forward": [round(max(dent(drive, x, min(28.0, x)) for x in np.arange(0, t + 1, 3.0)), 1) for t in at], "turn_28_back": [round(max(dent(drive, x, -min(28.0, x)) for x in np.arange(0, t + 1, 3.0)), 1) for t in at]}
        if "tube" in P:
            out["tube_with_best_turn"] = [round(dent(P["tube"], t, r[t][1]), 1) for t in at]
        p = PKG / "data/sidefall"; p.mkdir(exist_ok=True); (p / f"{name}.json").write_text(json.dumps(out, indent=1)); print(name, json.dumps(out), flush=True)
