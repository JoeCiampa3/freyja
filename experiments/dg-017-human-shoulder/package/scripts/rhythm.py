"""dg-017, stage 3: the rule that turns the blade hinge with the arm, simple enough to run on a robot, and what it costs against the best angle in every pose.

angle = -(a + b w) x f(elevation), w = plane / 90 (0 out to the side, 1 forward), f = max(0, elevation - lag) up to 150 degrees, fading to nothing as the arm goes behind the body.
Straight up the plane of the arm means nothing, so between 90 and 170 degrees of elevation w goes over to 0.5 and the fade to 1: the rule is then one value at the top and has no jump there (Athena, round 1).
a, b and the lag are fitted to both human sources over the grid of paths.py. Writes data/rhythm.json."""
import json
import numpy as np
from scipy.optimize import minimize
from cone import PKG, SJC, rot
from paths import targets, GRID, POSES
H = json.loads((PKG / "data/hinge-110.json").read_text()); AXIS = np.array(H["axis"]); POINT = SJC + np.array(H["point_from_shoulder_centre_mm"])
SRC = ("group", "subject"); W = np.array([1.0 if e <= 108 else 0.5 for e, _ in GRID]); W /= W.sum()


def angle(e, p, k):
    e, p = np.asarray(e, float), np.asarray(p, float); w = np.clip(p, 0, 90) / 90; fade = np.clip(1 + np.minimum(p, 0) / 60, 0, 1); s = np.clip((e - 90) / 80, 0, 1); s = s * s * (3 - 2 * s); w, fade = w + s * (0.5 - w), fade + s * (1 - fade); x = np.minimum(e, 150) - k[2]
    return -(k[0] + k[1] * w) * fade * np.logaddexp(0, x / 5) * 5                                   # degrees; the soft corner keeps the hinge's speed smooth


def centre(t, axis=AXIS, point=POINT, start=SJC):
    """Where the shoulder's centre is with the hinge at t degrees."""
    return np.array([point + rot(axis, np.radians(x)) @ (start - point) for x in np.atleast_1d(t)])


def fit(axis=AXIS, point=POINT, start=SJC, shift=0.0):
    e, p = np.array(GRID, float).T; T = {s: targets(s, GRID) for s in SRC}
    f = lambda k: sum(float(W @ np.linalg.norm(centre(angle(e, p, k), axis, point, start) - centre(angle(0, 0, k), axis, point, start) + start - T[s] - (start - SJC), axis=1)) for s in SRC)       # noqa: E731
    r = minimize(f, [0.4, -0.1, 20.0], method="Nelder-Mead", options={"maxiter": 600}); return r.x, r.fun / 2


if __name__ == "__main__":
    k, mean = fit(); ep = np.array([(e, p) for _, e, p in POSES], float); out = {"a": round(k[0], 4), "b": round(k[1], 4), "lag_deg": round(k[2], 2), "mean_miss_mm": round(mean, 1), "poses": {}}
    t0 = centre(angle(0, 0, k))[0] - SJC; t = angle(ep[:, 0], ep[:, 1], k); X = centre(t)
    for s in SRC:
        out["poses"][s] = dict(zip([n for n, *_ in POSES], np.linalg.norm(X - t0 - targets(s, [tuple(x) for x in ep]), axis=1).round(1).tolist()))
    out["hinge_deg"] = dict(zip([n for n, *_ in POSES], t.round(0).tolist())); e = np.arange(0, 151.0); out["hinge_deg_per_arm_deg_max"] = round(float(max(np.abs(np.diff(angle(e, np.full_like(e, p), k))).max() for p in (0, 45, 90))), 2); out["at_rest_offset_mm"] = round(float(np.linalg.norm(t0)), 1)
    (PKG / "data/rhythm.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
