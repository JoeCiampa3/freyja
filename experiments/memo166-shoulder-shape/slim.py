"""Memo 166b: the same drive (two 48 mm rope wheels, 3:1, two 6805 bearings 20 mm apart in each, roll's ropes down the pitch axis) made slimmer without giving anything up.
The wheel is 48 mm only where its rope runs (12 mm); the rest is a 43 mm housing (3 mm of wall round the 37 mm bearings). The rim may sit anywhere along the stack, and the axes may move further.
`slim.py <seed> <limit mm> <weight of the armpit fold> [stepped 1/0] [weight of the rib dent, 0.3]`; JOINT_IN_MM=17 puts the joint further in (memo 166d)"""
import json
import sys

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.optimize import differential_evolution

from fold import FILE
from joint import IN, place
from mech import A2, FULL_H, FULL_R, HERE, N, U, Mech, Skin2
from frame import thin
from load import load

RIM_R, RIM_W, HOUSE_R, STACK = 24.0, 12.0, 21.5, 27.0
z = np.load(FILE); FOLD = RegularGridInterpolator((z["x"], z["y"], z["z"]), z["out"], bounds_error=False, fill_value=-20.0)


class Slim(Mech):
    def layout(self, v, stepped=True):
        c2n, c2u, a, p, k, kp, kr = v; c2 = c2n * N + c2u * U; c1 = c2 - a * N; R, r, h, w = RIM_R + FULL_R, (HOUSE_R if stepped else RIM_R) + FULL_R, STACK / 2 + FULL_H, RIM_W / 2; sg = np.sign(p) or 1.0
        fixed = [(p - h, p + h, r), (p + kp - w, p + kp + w, R)]; end = abs(p) + h; fixed.append((*sorted((sg * end, sg * (end + 16))), 9.0)); carried = [(*sorted((sg * 24, sg * 39)), 17.0)]
        return c1, c2, fixed, carried, [(k - h, k + h, r), (k + kr - w, k + kr + w, R)]

    def check(self, c1, c2, fixed, carried, steps):
        cl = 0.0
        for lo, hi, r in steps:
            cl = max(cl, *(self.clash(c1, c2, [f], carried, (r, (hi - lo) / 2, (lo + hi) / 2)) for f in fixed[:2]))
        cl = max(cl, *(min(max(abs(np.array(f[:2]))), 39) - min(abs(np.array(f[:2]))) for f in fixed[:2]))
        P = [self.points(c1, c2, fixed, carried, (r, (hi - lo) / 2, (lo + hi) / 2)) for lo, hi, r in steps]
        return max(0.0, float(cl)), P[0][0], np.vstack([q[1] for q in P])


def run(seed, limit, weight, stepped, ribs=0.3):
    d = load(); s = place(d["room"].s); D = np.vstack([[0, 0, -1.0], thin(d["D"], 14.0)]); m = Slim(D, Skin2(s), s.sjc); today = m.motion(np.zeros(3), np.zeros(3)); sub = np.r_[0, np.linspace(1, len(D) - 1, 11).astype(int)]

    def cost(v, everything=False):
        c1, c2, fixed, carried, steps = L = m.layout(v, stepped); cl, F, G = m.check(*L)
        if cl > 0 and not everything:
            return 500 + 10 * cl
        lost = m.arm_hits(c1, c2, fixed + carried); mo = m.motion(c1, c2); dent = max(0.0, 2.0 - float(s.wall(F[::2]).min())); b = m.bulge(c1, c2, F, G, range(len(D)) if everything else sub)
        fold = float(FOLD(np.vstack([F - s.sjc, c1 + G])).max()) + 5
        if everything:
            return cl, lost, mo, b, L, m.ribs(c1, F, G), fold
        return b.max() + weight * max(0, fold) + 100 * lost.mean() + 3 * (max(0, mo[0] - today[0]) + max(0, mo[1] - today[1])) + ribs * dent
    q = 13.5 - 6.0 if stepped else 0.01; r = differential_evolution(cost, [(-limit, limit)] * 3 + [(-65, 65), (-45, 45), (-q, q), (-q, q)], seed=seed, maxiter=32, popsize=6, tol=1e-3)
    cl, lost, mo, b, (c1, c2, fixed, carried, steps), (dent, go), fold = cost(r.x, True); f = lambda K: [[round(float(x), 1) for x in k] for k in K]                       # noqa: E731
    return {"joint_in_mm": IN, "rib_weight": ribs, "stepped": stepped, "seed": seed, "axes_may_move_mm": limit, "fold_weight": weight, "skin_out_worst_mm": round(float(b.max()), 1), "skin_out_hanging_mm": round(float(b[0]), 1), "skin_out_median_mm": round(float(np.median(b)), 1),
            "armpit_fold_mm": round(fold, 1), "directions_lost_pct": round(100 * float(lost.mean()), 1), "rib_dent_mm": round(dent, 1), "side_fall_travel_mm": go, "from_human_mm": [round(x, 1) for x in mo], "parts_overlap_mm": round(cl, 1),
            "pitch_axis_mm": c1.round(1).tolist(), "roll_axis_mm": c2.round(1).tolist(), "fixed": f(fixed), "carried": f(carried), "roll_steps": f(steps), "roll_part": [round(steps[0][2], 1), round((steps[0][1] - steps[0][0]) / 2, 1), round((steps[0][1] + steps[0][0]) / 2, 1)], "x": r.x.tolist(), "score": round(float(r.fun), 1)}


if __name__ == "__main__":
    a = sys.argv[1:]; out = run(int(a[0]), float(a[1]), float(a[2]), bool(int(a[3])) if len(a) > 3 else True, float(a[4]) if len(a) > 4 else 0.3); (HERE / ("data/slim-" + (f"in{IN:g}-" if IN else "") + "-".join(a) + ".json")).write_text(json.dumps(out, indent=1)); print({k: v for k, v in out.items() if k != "x"})
