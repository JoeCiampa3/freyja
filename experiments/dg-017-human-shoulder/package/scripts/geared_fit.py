"""dg-017, memo 167c: a hinge layout from fit.py, looked at again with the hinge geared to the roll joint (`ratio` hinge degrees per roll degree) instead of following rhythm.py's rule: skin, ribs, reach and motion.
`refit` moves the parts too. Usage: geared_fit.py <fit name> <ratio> [refit seed]; writes data/fit/<name>-geared[-seed].json."""
import json, sys
import numpy as np
from scipy.optimize import differential_evolution
from couple import back
from fit import Fit, PKG, rot, D0, POSES
from paths import targets, GRID, direction
import paths, fit
FULL = fit.Z["dirs"]; PP = np.array([direction(e, p) for _, e, p in POSES]); GD = np.array([direction(*x) for x in GRID])


def gear(F, g, ratio, full=True):
    f = lambda q1, q2: ratio * q2                                                                                     # noqa: E731
    def turn(D):
        t, left = back(g, f, D, 30); B = np.array([rot(F.axis, np.radians(x)) for x in t]); return t, B, np.einsum("nji,nj->ni", B, D), left
    F.t, F.B, F.Q, l1 = turn(F.D); _, F.gB, F.gQ, l2 = turn(GD); F.left = max(l1.max(), l2.max())
    if full:
        F.tf, F.full, F.Qfull, l3 = turn(FULL); F.left = max(F.left, l3.max())
    return turn


if __name__ == "__main__":
    name, ratio = sys.argv[1], float(sys.argv[2]); d = json.loads((PKG / f"data/fit/{name}.json").read_text()); v = np.array(d["v"]); F = Fit(True, deg=14.0 if len(sys.argv) < 4 else 22.0, disc=(40.0, 52.0, 26.0)); tag = f"{name}-geared"
    if len(sys.argv) > 3:
        def cost(x):
            g = F.solids(x)[0]; gear(F, g, ratio, False); F.Qfull = F.Q; return F.evaluate(x, every=2) + 5 * max(0.0, F.left - 1)
        L = 12.0; B = [(-L, L), (-L, L), (-L, L), (-60, 60), (-45, 45), (0, np.pi), (-np.pi, np.pi)]; near = [(max(lo, a - w), min(hi, a + w)) for (lo, hi), a, w in zip(B, v, (8, 8, 8, 6, 8, .3, .3))]
        v = differential_evolution(cost, near, seed=int(sys.argv[3]), maxiter=14, popsize=5, tol=1e-4, polish=False, x0=v).x; F = Fit(True, deg=14.0, disc=(40.0, 52.0, 26.0)); tag += f"-{sys.argv[3]}"
    g, c1, c2, *_ = F.solids(v); turn = gear(F, g, ratio); r = F.evaluate(v, full=True); t, B, Q, _ = turn(PP); X = F.top(g, c1, c2, B, Q)[0] - F.top(g, c1, c2, np.eye(3)[None], D0[None])[0]
    r["poses_mm"] = {s: dict(zip([n for n, *_ in POSES], np.linalg.norm(X - (targets(s, [(e, p) for _, e, p in POSES]) - fit.SJC), axis=1).round(1).tolist())) for s in F.T}; r["hinge_deg"] = dict(zip([n for n, *_ in POSES], t.round(0).tolist())); r["hinge_range_deg"] = [round(float(F.tf.min())), round(float(F.tf.max()))]; r["not_solved_deg"] = round(float(F.left), 2)
    out = {"case": ["hinge", "geared", ratio] + sys.argv[3:]} | r; (PKG / f"data/fit/{tag}.json").write_text(json.dumps(out, indent=1)); print({k: x for k, x in out.items() if k not in ("v", "bulge_each", "lost")})
