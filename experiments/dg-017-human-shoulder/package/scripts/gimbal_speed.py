"""dg-017, memo 167e: how fast must the shoulder's motors turn, as a multiple of the arm's own speed, when the pitch axis is chosen anew with the hinge behind the ribs counted in?

Chain: hinge, pitch (fixed in what the hinge carries), roll square to it, twist along the upper arm. Two sets of strokes, all 90 degree minimum jerk:
  design   the project's own 47 forward/back and side raises (analysis/shoulder_demand.py), no turning of the arm about itself but what the raise brings
  any      150 strokes of 60 to 120 degrees between directions the arm must reach, shortest way, each starting in the untwisted pose (swing-twist zero) and so ending slightly twisted
Hinge: `none`, `rule` (rhythm.py's own angle for each arm direction, a motor of its own) and `geared` (a fixed ratio of the roll angle, 0.527, no motor). Gains are the peak joint speed over the arm's peak speed.
Search: the pitch axis over a half sphere, 7 degrees apart, then refined; for the least twist, the least worst of pitch and twist, and with the axis kept at least 26 degrees from every required direction.
Usage: gimbal_speed.py [kind ...]; adds to data/in17/gimbal_speed.json."""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
import fit
from fit import AXIS, K, Z, angle
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "analysis"))
import shoulder_demand as sd
HOME = Path(__file__).resolve().parents[1]; CTX = sd.Context.load(); N = 401; RATIO = 0.527; LIM = np.radians(95)
s = np.linspace(0, 1, N); P = 10 * s ** 3 - 15 * s ** 4 + 6 * s ** 5; PK = 1.875


def swing_twist(d):
    """Arm turned the shortest way from hanging to d."""
    v = np.cross([0, 0, -1.0], d); n = np.linalg.norm(v); return np.eye(3) if n < 1e-9 else sd.rodrigues(v / n, np.array([np.arctan2(n, -d[2])]))[0]


def sets():
    st, amp = sd.stroke_starts(CTX); A = [(f"{f} from {b:g}", sd.rodrigues(sd.FAMILIES[f], np.radians(b + amp * P)), np.radians(amp)) for f in sd.FAMILIES for b in st[f]]; r = np.random.default_rng(1); B = []; D = Z["dirs"]
    while len(B) < 150:
        a, b = D[r.integers(len(D), size=2)]; g = np.arccos(np.clip(a @ b, -1, 1))
        if np.radians(60) < g < np.radians(120):
            w = np.cross(a, b); B.append(("any", sd.rodrigues(w / np.linalg.norm(w), g * P) @ swing_twist(a), g))
    return {"design": A, "any": B}


SETS = sets()


def hinge_rule(R):
    e, p = fit.Fit._ep(-R[:, :, 2]); return np.radians(angle(e, p, K) - angle(0, 0, K))


def solve(G, R, kind):
    """Joint angles along a stroke: hinge, pitch, roll, twist."""
    if kind == "none":
        t = np.zeros(len(R))
    elif kind == "rule":
        t = hinge_rule(R)
    else:
        f = lambda t: np.clip(RATIO * G.ik(np.swapaxes(sd.rodrigues(AXIS, t), 1, 2) @ R)[:, 1], -LIM, LIM) - t                  # noqa: E731
        t0 = np.zeros(len(R)); f0 = f(t0); t = 0.5 * f0; f1 = f(t)
        for _ in range(12):                                       # secant, held to 0.5 rad a step
            k = np.where(np.abs(f1 - f0) > 1e-12, (t - t0) / np.where(np.abs(f1 - f0) > 1e-12, f1 - f0, 1), -0.5); t0, f0 = t, f1; t = t - np.clip(k * f1, -0.5, 0.5); f1 = f(t)
            if np.abs(f1).max() < 1e-9:
                break
        t = np.where(np.abs(f1) < 1e-6, t, np.nan)
    q = G.ik(np.swapaxes(sd.rodrigues(AXIS, t), 1, 2) @ R); return np.column_stack([t, np.unwrap(q[:, 0]), q[:, 1], np.unwrap(q[:, 2])])


def gains(u, kind, which="design", each=False, step=1):
    G = sd.Gimbal(u); out = []
    for n, R, amp in SETS[which]:
        q = solve(G, R[::step], kind); out.append(np.abs(np.gradient(q, s[::step], axis=0, edge_order=2)).max(0) / (amp * PK))
    out = np.nan_to_num(np.array(out), nan=9.0); return out if each else out.max(0)


def margin(u, kind):
    D = Z["dirs"]; R = np.array([swing_twist(d) for d in D]); q = solve(sd.Gimbal(u), R, kind); B = sd.rodrigues(AXIS, q[:, 0]); Q = np.einsum("nji,nj->ni", B, D); return float(np.degrees(np.arccos(np.clip(np.abs(Q @ (np.array(u) / np.linalg.norm(u))), 0, 1))).min()) if not np.isnan(q).any() else 0.0


def vec(x):
    return np.array([np.sin(x[0]) * np.cos(x[1]), np.sin(x[0]) * np.sin(x[1]), np.cos(x[0])])


GOALS = {"least twist": lambda g: g[3] + 0.02 * g[1], "least worst of pitch and twist": lambda g: max(g[1], g[3]) + 0.02 * g[3]}


def cell(a):
    kind, x = a; d = gains(vec(x), kind, step=8); return kind, x, d


def refine(a):
    kind, goal, which, x0 = a

    def c(x):
        g = gains(vec(x), kind, "design", step=8); g = np.maximum(g, gains(vec(x), kind, "any", step=8)) if which == "both" else g
        return GOALS[goal](g) + 0.1 * max(0, 26 - margin(vec(x), kind))
    r = min((minimize(c, x, method="Nelder-Mead", options={"maxiter": 70, "initial_simplex": [x, np.add(x, [.06, 0]), np.add(x, [0, .08])]}) for x in x0), key=lambda r: r.fun); return a[:3], vec(r.x)


def report(u, kind):
    a, b = gains(u, kind), gains(u, kind, "any", True); return {"pitch_axis": np.round(u / np.linalg.norm(u), 3).tolist(), "least_angle_to_any_direction_deg": round(margin(u, kind), 1),
            "design": dict(zip(("hinge", "pitch", "roll", "twist"), a.round(3).tolist())), "any_worst": dict(zip(("hinge", "pitch", "roll", "twist"), b.max(0).round(3).tolist())), "any_95th": dict(zip(("hinge", "pitch", "roll", "twist"), np.percentile(b, 95, 0).round(3).tolist()))}


if __name__ == "__main__":
    U1 = CTX.gimbal.u1; L = json.loads((HOME / "data/in17/fit/hinge-in17-geared.json").read_text()); C = np.array(L["pitch_axis"]); F = HOME / "data/in17/gimbal_speed.json"; out = json.loads(F.read_text()) if F.exists() else {}; KINDS = sys.argv[1:] or ["none", "rule", "geared"]
    for n, u, k in (("today", U1, "none"), ("memo 167c's axes, hinge by rule", C, "rule"), ("memo 167c's axes, hinge geared to roll", C, "geared"), ("today's axes, hinge by rule", U1, "rule")):
        out[n] = report(u, k); print(n, json.dumps(out[n]), flush=True)
    X = [(t, p) for t in np.radians(np.arange(4, 91, 7)) for p in np.radians(np.arange(0, 360, 7 / max(np.sin(t), .12)))]
    with Pool(4) as pool:
        S = pool.map(cell, [(k, x) for k in KINDS for x in X], chunksize=8); jobs = []
        for k in KINDS:
            for g in GOALS:
                x0 = [x for kk, x, d in sorted((r for r in S if r[0] == k), key=lambda r: GOALS[g](r[2]) + 0.1 * max(0, 26 - margin(vec(r[1]), k)))[:3]]; jobs += [(k, g, w, x0) for w in ("design", "both")[:1 if k == "geared" else 2]]
        for (k, g, w), u in pool.imap(refine, jobs):
            n = f"{k}, {g}, chosen on {w}"; out[n] = report(u, k); print(n, json.dumps(out[n]), flush=True); F.write_text(json.dumps(out, indent=1))
