"""dg-017: a layout from fit.py checked a second way. A 2 mm lattice round the shoulder is marked part or cover by each solid's own formula, pose by pose, and distances come from a Euclidean
distance transform, so nothing here is shared with fit.py's surface points and nearest-point trees but the room's fields and the poses. Also the rib dent when the joint is pushed in along the
collarbone in a side fall, and what the layout can still do with the hinge locked in neutral. Usage: check_fit.py <fit name> ...; writes data/check/<name>.json."""
import json, sys
from multiprocessing import Pool
import numpy as np
from scipy.ndimage import distance_transform_edt
import fit
from fit import Fit, Gimbal, samp, PKG, SJC, POINT, AXIS, UC, BALL, NECK, CORE, NECK_TO, WHEEL_R, WHEEL_H, thin, Z
H = 2.0; g_ = np.arange(-140, 140.1, H); X = np.stack(np.meshgrid(g_, g_, g_, indexing="ij"), -1).reshape(-1, 3); sh = (len(g_),) * 3; KEEP = np.linalg.norm(X, axis=1) < 138; X = X[KEEP]; W = SJC + X


def cyl(P, o, ax, lo, hi, r):
    v = P - o; t = v @ ax; return (t >= lo) & (t <= hi) & (np.einsum("ij,ij->i", v, v) - t * t <= r * r)


def capsule(P, a, b, r):
    v, e = P - a, b - a; t = np.clip(v @ e / (e @ e), 0, 1); return np.linalg.norm(v - t[:, None] * e, axis=1) <= r


STATIC = samp("skin", W) >= 0


def one(a):
    v, moving, i, n = a; F = Fit(moving, deg=20.0); g, c1, c2, fixed, carried, k = F.solids(np.array(v)); B, Q = F.B[i], F.Q[i]; _, R1, R = F.top(g, c1, c2, B[None], Q[None]); R1, R = R1[0], R[0]
    Y = (W - POINT) @ B + POINT - SJC                                                                 # each lattice point as the carrier sees it, from the shoulder centre
    fx = np.any([cyl(Y, c1, g.u, *s) for s in fixed], 0); ca = np.any([cyl(Y, c1, g.u, *s) for s in carried], 0); o2 = c1 + R1 @ (c2 - c1); a2 = R1 @ g.a2; roll = cyl(Y, o2, a2, k - WHEEL_H, k + WHEEL_H, WHEEL_R); top = o2 - R @ c2
    arm = capsule(Y, top, top + NECK_TO * Q, NECK) | cyl(Y, top, Q, NECK_TO, 125, CORE) | capsule(Y, o2 + 0.3 * (top - o2) + 1e-6, top, NECK)
    parts = fx | ca | roll; flesh = samp("arm", (Y - top) @ R + SJC) >= 0; ball = np.linalg.norm(Y - top, axis=1) < BALL; near = (np.linalg.norm(Y, axis=1) < 90) & (samp("skin", Y + SJC) >= 0); out = []
    for cover in (STATIC | flesh | ball, STATIC | flesh | ball | (near if moving else False)):
        full = np.ones(sh, bool); full[KEEP.reshape(sh)] = ~cover; out.append(float(distance_transform_edt(full, sampling=H)[KEEP.reshape(sh)][parts].max()))
    ml = H ** 3 / 1000; return out + [float(((fx | ca) & arm).sum() * ml), float((fx & roll).sum() * ml), float(max(0, 2 - samp("wall", W[parts]).min()))]


def main():
    with Pool(3) as pool:
        for name in sys.argv[1:]:
            d = json.loads((PKG / f"data/fit/{name}.json").read_text()); mv = d["case"][0] == "hinge"; n = len(Fit(mv, deg=20.0).D); R = np.array(pool.map(one, [(d["v"], mv, i, n) for i in range(n)]))
            out = {"directions": n, "skin_out_static_mm": [round(float(x), 1) for x in (R[0, 0], R[:, 0].max())], "skin_out_mm": [round(float(x), 1) for x in (R[0, 1], R[:, 1].max())], "arm_overlap_ml_worst": round(float(R[:, 2].max()), 2), "arm_overlap_directions": int((R[:, 2] > 0.05).sum()), "roll_wheel_in_pitch_wheel_ml_worst": round(float(R[:, 3].max()), 2), "rib_dent_mm": round(float(R[:, 4].max()), 1)}
            F = Fit(mv, deg=20.0); g, c1, c2, fixed, carried, k = F.solids(np.array(d["v"])); b = np.cross(g.u, g.a2); P = []
            for lo, hi, r in fixed + carried:
                q = fit.ring(r, (hi - lo) / 2); P.append(SJC + c1 + q[:, :1] * g.a2 + q[:, 1:2] * b + (q[:, 2:] + (lo + hi) / 2) * g.u)
            q = fit.ring(WHEEL_R, WHEEL_H); P.append(SJC + c2 + (q[:, 2:] + k) * g.a2 + q[:, :1] * g.u + q[:, 1:2] * g.n); P = np.vstack(P); out["rib_dent_for_side_fall_travel_mm"] = {str(t): round(max(0.0, 2 - float(min(samp("wall", P - s * UC).min() for s in np.arange(0, t + 1, 5)))), 1) for t in (0, 30, 45, 60)}
            if mv:
                L = Fit(mv, deg=8.0, k=np.array([0, 0, 0.0])).evaluate(np.array(d["v"]), full=True); m = Fit(mv, deg=5.0); q1, q2 = (np.degrees(x) for x in g.q(m.Q)); s = np.sort(q1 % 360); gaps = np.diff(np.r_[s, s[0] + 360]); i = gaps.argmax(); lo = s[(i + 1) % len(s)]; span = 360 - gaps[i]
                p1, p2 = (np.degrees(x) for x in g.q(m.D)); ok = (((p1 - lo) % 360) <= span + 1) & (p2 >= q2.min() - 1) & (p2 <= q2.max() + 1); out["hinge_locked"] = {"directions_lost_to_parts_pct": L["directions_lost_pct"], "directions_within_the_same_wheel_travel_pct": round(100 * float(ok.mean()), 0), "least_angle_deg": L["least_angle_arm_to_pitch_axis_deg"], "skin_out_worst_mm": L["skin_out_worst_mm"]}
                e = np.degrees(np.arccos(np.clip(-m.D[:, 2], -1, 1))); out["hinge_locked"]["highest_elevation_all_directions_within_travel_deg"] = round(float(e[~ok].min()) if (~ok).any() else 180.0, 0); out["wheel_travel_deg"] = {"pitch": round(float(span)), "roll": round(float(np.ptp(q2))), "hinge": round(float(np.ptp(m.t)))}
            p = PKG / "data/check"; p.mkdir(exist_ok=True); (p / f"{name}.json").write_text(json.dumps(out, indent=1)); print(name, out, flush=True)


if __name__ == "__main__":
    main()
