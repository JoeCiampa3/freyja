"""dg-017, stage 2: how wide a cone must the arm swing through, seen from the part that carries the arm, if that part turns the way a shoulder blade does?

A ball in a shallow socket, or any joint that is a hinge crossed with a hinge, can only swing so far from its middle before its own rim is in the way. The cone's
half angle is that need. The directions are the project's own required set (analysis/shoulder_axis_search.py). The carrier's turn at each direction is
  fixed      none (today)
  strut      a collarbone with two hinges at the breastbone and everything rigid on it, turning as far as the human shoulder centre's path asks (paths.py)
  blade      the recorded man's shoulder blade, turn and all (recordings.json, raising forward and sideways, empty hand; held past the last angle recorded)
  free N     the carrier may turn up to N degrees about any axis: a lower bound, the best any mechanism of that reach could do.
Writes data/cone.json."""
import json, sys
import numpy as np
from scipy.optimize import minimize
from paths import PKG, ROOT, P25, SJC, h, human, direction, rot
sys.path[:0] = [str(ROOT / p) for p in ("experiments/memo164-shoulder-roll", "experiments/dg-016-shoulder-rework/package/scripts", "analysis", "tools")]
REC = json.loads((PKG / "data/recordings.json").read_text())["rec"]


def angles(D):
    """ISB elevation and plane (0 out to the side, 90 forward, 180 across, -90 back) of each direction."""
    return np.degrees(np.arccos(np.clip(-D[:, 2], -1, 1))), np.degrees(np.arctan2(D[:, 0], -D[:, 1]))


def ortho(M):
    U, _, V = np.linalg.svd(M); return U @ V


def blade_curves(load="0"):
    """Shoulder blade turn from hanging, as rotation vectors against arm elevation, for the two planes."""
    from scipy.spatial.transform import Rotation as Ro
    out = {}; el = np.arange(0, 151, 5.0)
    for k in ("ABD", "FLX"):
        V = []
        for i in (1, 2, 3):
            r = REC[f"{k}{load}{i}"]; H = np.array(r["hum"]).reshape(-1, 3, 3); S = np.array(r["scap"]).reshape(-1, 3, 3); e = np.degrees(np.arccos(np.clip(H[:, 2, 2], -1, 1)))
            j = np.argmin(e); v = np.array([Ro.from_matrix(ortho(s) @ ortho(S[j]).T).as_rotvec() for s in S]); up = slice(j, None) if e.argmax() > j else slice(0, j + 1)
            top = e.argmax(); a, b = sorted((j, top)); o = np.argsort(e[a:b + 1]); V.append(np.array([np.interp(el, e[a:b + 1][o], v[a:b + 1][o, c]) for c in range(3)]).T)
        out[k] = np.mean(V, 0); out[k + "_top"] = float(max(np.degrees(np.arccos(np.clip(np.array(REC[f"{k}{load}{i}"]["hum"])[:, 8], -1, 1))).max() for i in (1, 2, 3)))
    out["el"] = el; return out


CUR = blade_curves()


def blade(e, p):
    w = np.clip(p, 0, 90) / 90 if p >= -20 else 0.0
    f = 1.0 if p >= -20 else 0.0                                                   # behind the body: no data, the blade is left at rest
    v = np.array([(1 - w) * np.interp(e, CUR["el"], CUR["ABD"][:, c]) + w * np.interp(e, CUR["el"], CUR["FLX"][:, c]) for c in range(3)]) * f; a = np.linalg.norm(v)
    return rot(v, a) if a > 1e-9 else np.eye(3)


def strut_turn(e, p):
    if p < 0:
        return np.eye(3)
    a = SJC - P25; b = SJC + human(h, min(e, 150), min(p, 105), "group") - P25; a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); c = np.cross(a, b); s = np.linalg.norm(c); return rot(c, np.arctan2(s, a @ b)) if s > 1e-9 else np.eye(3)


def cap(D):
    """The narrowest cone that holds every direction: axis and half angle (deg)."""
    best = (1e9, None)
    for x0 in np.vstack([D.mean(0), np.eye(3), -np.eye(3)]):
        r = minimize(lambda x: -(D @ (x / np.linalg.norm(x))).min(), x0 + 1e-3, method="Nelder-Mead", options={"xatol": 1e-5, "fatol": 1e-7, "maxiter": 4000}); a = np.degrees(np.arccos(np.clip(-r.fun, -1, 1)))
        if a < best[0]:
            best = (a, r.x / np.linalg.norm(r.x))
    return best


def main():
    from p1_numbers import required_dirs
    from frame import thin
    D = thin(required_dirs(), 4.0); e, p = angles(D); print(len(D), "directions; elevation", e.min().round(), e.max().round())
    T = {"fixed": [np.eye(3)] * len(D), "strut": [strut_turn(a, b) for a, b in zip(e, p)], "blade": [blade(a, b) for a, b in zip(e, p)]}
    out = {"directions": len(D), "blade_turn_at_150_deg": {k: round(float(np.degrees(np.linalg.norm(CUR[k][-1]))), 1) for k in ("ABD", "FLX")}, "recorded_top_deg": {k: round(CUR[k + "_top"], 0) for k in ("ABD", "FLX")}, "cones": {}}
    for q, sel in (("all required", np.ones(len(D), bool)), ("up to 120 deg", e <= 120), ("up to 108 deg, in front of the frontal plane", (e <= 108) & (p > -25)), ("daily, up to 108 deg", e <= 108)):
        row = {}
        for k, R in T.items():
            Q = np.array([r.T @ d for r, d in zip(R, D)])[sel]; a, x = cap(Q); row[k] = {"half_angle_deg": round(a, 1), "axis": x.round(3).tolist()}
        a = row["fixed"]["half_angle_deg"]; row |= {f"free {n}": {"half_angle_deg": round(a - n, 1)} for n in (20, 30, 40, 50, 60)}
        row["n"] = int(sel.sum()); out["cones"][q] = row; print(q, {k: (v["half_angle_deg"] if isinstance(v, dict) else v) for k, v in row.items()})
    (PKG / "data/cone.json").write_text(json.dumps(out, indent=1)); print(out["blade_turn_at_150_deg"], out["recorded_top_deg"])


if __name__ == "__main__":
    main()
