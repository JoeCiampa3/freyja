"""dg-017, stage 3: three AKE80-8 motors (pitch, roll, hinge) inside the rib cage beside the hinge's inner end, their ropes going out through the hinge's hollow shaft.

Each motor (87 x 32 mm, memo 152's 3 mm allowances) lies in any direction, wholly inside the ribs (8 mm bone and 2 mm gap in from the outer face), off the spine's room, off the midline by 5 mm, clear of each other, of the
hinge's inner end (its 60 mm rope wheel, and the 42 mm shaft back to the ribs) and near enough that its centre is under 170 mm from that end. Reports the least violation: 0 means they fit
in an EMPTY cage; what else must live there is Harmonia's question. Usage: cage_motors.py <motors: B or S letters> <seed>; writes data/cage/<args>.json."""
import json, sys
import numpy as np
from scipy.optimize import differential_evolution
from motors import SIZE, cyl, frame, inside
from scipy import ndimage
from fit import PKG, SJC, AXIS, POINT, ring
Z = dict(np.load(PKG / "data/cage.npz")); F = {k: Z[k].astype(np.float32) / 4 for k in ("wall", "spine")}; O, HH = Z["origin"], float(Z["h"]); TOP = O + HH * (np.array(F["wall"].shape) - 1)
import os
WHEEL = (31.5, 8.0, float(os.environ.get('DG017_WHEEL_AT', 80.0)))                                        # the hinge's 60 mm rope wheel with its clearance: radius, half width, where on the hinge line (the least depth at which it clears the ribs)


def samp(f, P):
    return ndimage.map_coordinates(F[f], ((P - O) / HH).T, order=1, mode="nearest")


def cost(v, kinds, pts, full=False):
    M = []; bad = 0.0; end = POINT + WHEEL[2] * AXIS; W = end + ring(*WHEEL[:2], 9.0) @ frame(AXIS).T; bad += max(0.0, 10 + float(samp("wall", W).max())) + max(0, 2 - float(samp("spine", W).min()))
    for i, k in enumerate(kinds):
        x = v[5 * i:5 * i + 5]; c = end + x[:3]; w = np.array([np.sin(x[3]) * np.cos(x[4]), np.sin(x[3]) * np.sin(x[4]), np.cos(x[3])]); P = c + pts[i] @ frame(w).T; r, h = SIZE[k][0] / 2 + 3, SIZE[k][1] / 2 + 3
        bad += max(0.0, 10 + float(samp("wall", P).max())) + max(0, 2 - float(samp("spine", P).min())) + max(0, 5 + float(P[:, 1].max())) + max(0, np.linalg.norm(x[:3]) - 170) + inside(W, c, w, r, h) + inside(P, end, AXIS, *WHEEL[:2]) + inside(P, POINT + 55 * AXIS, AXIS, 21.0, 30.0)
        bad += float(np.maximum(0, np.maximum(O - P, P - TOP)).max())                                  # past the edge of the rib field nothing is known, so nothing may go there
        for cj, wj, rj, hj, Pj in M:
            bad += inside(P, cj, wj, rj, hj) + inside(Pj, c, w, r, h)
        M.append((c, w, r, h, P))
    return (bad, M) if full else bad


if __name__ == "__main__":
    kinds, seed = sys.argv[1], int(sys.argv[2]); pts = [cyl(*SIZE[k][:2], step=14.0) for k in kinds]; r = differential_evolution(cost, [(-110, 130), (-90, 60), (-170, 60), (0, np.pi / 2), (-np.pi, np.pi)] * len(kinds), args=(kinds, pts), seed=seed, maxiter=700, popsize=6, polish=False, tol=1e-9, callback=lambda x, convergence: cost(x, kinds, pts) < 0.05)
    bad, M = cost(r.x, kinds, pts, True); out = {"motors": [SIZE[k][2] for k in kinds], "violation_mm": round(float(bad), 1), "centres_from_shoulder_mm": [(m[0] - SJC).round(0).tolist() for m in M], "axes": [m[1].round(3).tolist() for m in M], "litres_with_allowance": round(sum(np.pi * m[2] ** 2 * 2 * m[3] for m in M) / 1e6, 2), "wheel_alone_violation_mm": round(float(cost([], "", [])), 1)}
    p = PKG / "data/cage"; p.mkdir(exist_ok=True); (p / f"{kinds}-{seed}.json").write_text(json.dumps(out, indent=1)); print(out)
