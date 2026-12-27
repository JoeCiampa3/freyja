"""Memo 166, part 3: does a full pitch and roll drive fit once the axes may be apart and the shoulder a little thicker?

Every concept is reduced to its smallest honest solids, all cylinders:
  pitch part   a rope wheel round the pitch axis (fixed in the chest), 48 x 12 mm: 3:1 on a 15 mm drum with 1.5 mm rope (memo 164), with memo 165's 25 x 41 x 8 mm ring nested in it
  roll part    what turns the arm about the roll axis, round the same ring; it goes round with pitch
  feed parts   what brings roll's power along the pitch axis: for ropes, a pair of 15 mm turning wheels between the two big ones and one more past the pitch wheel (memo 164, A4)
and the arm's own hard parts: a 12 mm radius neck from the roll axis through the arm's top end to 45 mm out, then the 22 mm core of memos 152 to 164.
`full` adds 2 mm of clearance round, and 5 mm to each width for the yoke or spindle plate that holds the ring.
The search may put the pitch axis and the roll axis up to 25 mm (two components) from the arm's top end, and slide the pitch wheel and the roll part along their axes. It looks for
the least skin thickness; motion may not be further from a human than today's, and rib dents and lost arm directions are charged.
"""
import json
import sys

import numpy as np
from scipy.optimize import differential_evolution

from motion import AX, HERE, Human, human, robot, rot

sys.path.insert(0, str(HERE.parent / "memo164-shoulder-roll"))
U, A2, N = AX.u1, AX.a2, AX.n
# feed: (start, end, radius, turns with pitch) along the pitch axis from the roll axis toward the pitch wheel and past it; "wheel" stands for the pitch wheel's far face
CONCEPTS = {
    "bearings only, no drive": dict(r=25.5, h=4, rp=25.5, hp=4, apart=None, feed=[]),
    "two rope wheels, ropes left out": dict(r=24, h=6, rp=24, hp=6, apart=None, feed=[]),
    "two rope wheels with roll's ropes": dict(r=24, h=6, rp=24, hp=6, apart=None, feed=[(24, 39, 17, True), ("wheel", 16, 9, False)]),
    "gear in the roll joint, thin shaft along pitch": dict(r=25, h=12, rp=24, hp=8.5, apart=None, feed=[(12, 33, 9, True)]),
    "worm on the pitch axis": dict(r=20, h=5, rp=24, hp=6, apart=26, feed=[(-14, 14, 8, True)]),
    "push rod along the pitch axis": dict(r=26, h=5, rp=24, hp=6, apart=17, feed=[(20, 88, 10, False)]),
    # memo 165's cheaper bearing: two 7904 angular contact ball bearings back to back (20 x 37 x 9 mm each) inside each wheel, which is then 18 mm wide and is itself their housing
    "two rope wheels with roll's ropes, ball bearing pairs": dict(r=24, h=9, rp=24, hp=9, apart=None, feed=[(24, 39, 17, True), ("wheel", 16, 9, False)]),
    # the bearing thread's final pick: two plain 6805 ball bearings (25 x 37 x 7 mm) 20 mm apart in each wheel, 27 mm long; drawn at the wheel's full 48 mm for the whole length
    "two rope wheels with roll's ropes, spaced 6805 pairs": dict(r=24, h=13.5, rp=24, hp=13.5, apart=None, feed=[(24, 39, 17, True), ("wheel", 16, 9, False)])}
NECK, CORE, NECK_TO = 12.0, 22.0, 45.0
FULL_R, FULL_H = 2.0, 2.5


def ring(r, h, step=6.0):
    """Surface points of a cylinder: (radial angle, radius, axial)."""
    th = np.arange(0, 2 * np.pi, step / r); ax = np.linspace(-h, h, max(2, int(np.ceil(2 * h / step)) + 1))
    p = [np.c_[r * np.cos(th), r * np.sin(th), np.full(len(th), x)] for x in ax]
    p += [np.c_[k * np.cos(th[::2]), k * np.sin(th[::2]), np.full(len(th[::2]), s * h)] for s in (-1, 1) for k in (0.5 * r,)]
    return np.vstack(p)


class Mech:
    def __init__(self, D, skin, sjc):
        self.D, self.skin, self.sjc = D, skin, sjc
        q = AX.q_of(D); self.q = np.c_[q[0], q[1]]
        self.R1 = [AX.Rp(a) for a in self.q[:, 0]]; self.R = [AX.R(*a) for a in self.q]
        self.h = Human()
        from motion import POSES
        self.poses = [(e, p) for _, e, p in POSES if e >= 60]
        from motion import direction
        self.PD = [direction(*x) for x in self.poses]; self.PH = [human(self.h, *x) for x in self.poses]; self.PS = [human(self.h, *x, "subject") for x in self.poses]

    def solids(self, c, v, full):
        """Pitch axis point, roll axis point, chest-fixed cylinders on the pitch axis [(lo, hi, r)], pitch-carried ones, the roll part (r, h, slide), distance between the axes."""
        c2n, c2u, a, p, k = v
        if c["apart"] is not None:
            a = c["apart"] if a >= 0 else -c["apart"]
        c2 = c2n * N + c2u * U                         # a point on the roll axis (hanging arm), square to that axis
        c1 = c2 - a * N                                # the point of the pitch axis nearest the roll axis: distances along the pitch axis count from here
        fr, fh = (FULL_R, FULL_H) if full else (0, 0); sg = np.sign(p) or 1.0
        rp, hp = c["rp"] + fr, c["hp"] + fh
        fixed, carried = [(p - hp, p + hp, rp)], []
        for lo, hi, r, turns in c["feed"]:
            lo, hi = (abs(p) + hp, abs(p) + hp + hi) if lo == "wheel" else (lo, hi)
            (carried if turns else fixed).append((*sorted((sg * lo, sg * hi)), r))
        return c1, c2, fixed, carried, (c["r"] + fr, c["h"] + fh, k), a

    def clash(self, c1, c2, fixed, carried, Q):
        """Deepest overlap of the roll part with the pitch wheel, and of the feed parts with either (all keep their places as pitch turns)."""
        r2, h2, s = Q; g = ring(r2, h2); g = np.vstack([g, g * [0.6, 0.6, 1], g * [0.3, 0.3, 1]])
        w = c2 - c1 + s * A2 + g[:, 2:] * A2 + g[:, :1] * U + g[:, 1:2] * N; ax = w @ U; rad = np.linalg.norm(w - ax[:, None] * U, axis=1); dep = 0.0
        for lo, hi, r in fixed[:1]:
            dep = max(dep, np.minimum(r - rad, np.minimum(ax - lo, hi - ax)).max())
        for lo, hi, r in carried:
            dep = max(dep, min(hi, fixed[0][1]) - max(lo, fixed[0][0]) if r > 12 else 0.0)
        return float(max(0.0, dep))

    def arm_hits(self, c1, c2, solids):
        """Directions in which the neck, the core, or the link from the roll axis to the arm's top end meets a part on the pitch axis."""
        hit = np.zeros(len(self.D), bool); t = np.r_[np.arange(0, NECK_TO, 4), np.arange(NECK_TO, 121, 6)]; rad_arm = np.where(t < NECK_TO, NECK, CORE); k = np.linspace(0.3, 1, 5)
        for i, (d, R1) in enumerate(zip(self.D, self.R1)):
            ax2 = R1 @ (c2 - c1); top = robot_fast(R1, self.R[i], c1, c2) - c1
            X = np.vstack([top + t[:, None] * d, ax2 + k[:, None] * (top - ax2)]); ra = np.r_[rad_arm, np.full(len(k), NECK)]
            ax = X @ U; rr = np.linalg.norm(X - ax[:, None] * U, axis=1)
            for lo, hi, r in solids:
                hit[i] |= (np.hypot(np.maximum(0, rr - r), np.maximum(0, np.maximum(lo - ax, ax - hi))) < ra).any()
        return hit

    def points(self, c1, c2, fixed, carried, Q):
        a, b = A2, np.cross(U, A2)

        def cyl(lo, hi, r):
            g = ring(r, (hi - lo) / 2); return g[:, :1] * a + g[:, 1:2] * b + (g[:, 2:] + (lo + hi) / 2) * U
        r2, h2, s = Q; g2 = ring(r2, h2)
        F = self.sjc + c1 + np.vstack([cyl(*x) for x in fixed]); L = np.vstack([c2 - c1 + s * A2 + g2[:, 2:] * A2 + g2[:, :1] * U + g2[:, 1:2] * N] + [cyl(*x) for x in carried])
        return F, L

    def bulge(self, c1, c2, F, L, sub):
        return np.array([self.skin.bulge(np.vstack([F, self.sjc + c1 + L @ self.R1[i].T]), self.R[i], robot_fast(self.R1[i], self.R[i], c1, c2)).max() for i in sub])

    def ribs(self, c1, F, L):
        """How far the ribs must come in (2 mm gap), and how far the joint can move in along the collarbone before it meets today's ribs."""
        s = self.skin.s; X = np.vstack([F] + [self.sjc + c1 + L @ self.R1[i].T for i in range(0, len(self.D), 12)]); dent = max(0.0, 2.0 - float(s.wall(X).min())); go = 0
        while go < 60 and s.wall(X - (go + 5) * s.uc).min() > 2.0:
            go += 5
        return dent, go

    def motion(self, c1, c2):
        v = [robot(d, c1, c2) for d in self.PD]
        return float(np.mean([np.linalg.norm(x - y) for x, y in zip(v, self.PH)])), float(np.mean([np.linalg.norm(x - y) for x, y in zip(v, self.PS)]))


def robot_fast(R1, R, c1, c2):
    return c1 + R1 @ (c2 - c1) - R @ c2


class Skin2:
    """memo 164's skin rule with an arm whose top end has moved: distance from a point to the nearest covered point."""

    def __init__(self, s):
        from frame import Skin, covered  # noqa: F401
        self.k = Skin(s); self.s = s

    def bulge(self, X, R, shift):
        s = self.s; loc = (X - s.sjc - shift) @ np.asarray(R) + s.sjc
        cov = np.maximum.reduce([s.sd_thorax(X) - s.t, s.ball(X), s.sd_arm(loc) - s.t]); out = np.maximum(0.0, -cov); i = np.where(out > 0)[0]
        if len(i):
            q = X[i]; near = np.minimum(self.k.T.query(q)[0], self.k.A.query(loc[i] - s.sjc)[0]); out[i] = np.minimum(np.maximum(0, -s.ball(q)), near)
        return out


def run(name, full, seed=0, limit=25.0, travel=0.0, maxiter=40, deg=14.0):
    from frame import thin
    from load import load
    d = load(); s = d["room"].s; D = np.vstack([[0, 0, -1.0], thin(d["D"], deg)]); m = Mech(D, Skin2(s), s.sjc); c = CONCEPTS[name]
    today = m.motion(np.zeros(3), np.zeros(3)); sub = np.r_[0, np.linspace(1, len(D) - 1, 11).astype(int)]

    def cost(v, everything=False):
        c1, c2, fixed, carried, Q, a = m.solids(c, v, full); cl = m.clash(c1, c2, fixed, carried, Q)
        if cl > 0 and not everything:
            return 500 + 10 * cl
        lost = m.arm_hits(c1, c2, fixed + carried); mo = m.motion(c1, c2); F, L = m.points(c1, c2, fixed, carried, Q); dent = max(0.0, 2.0 - float(s.wall(F[::2] - travel * s.uc).min()))
        b = m.bulge(c1, c2, F, L, range(len(D)) if everything else sub)
        if everything:
            return cl, lost, mo, b, c1, c2, fixed, carried, Q, a, m.ribs(c1, F, L)
        return b.max() + 100 * lost.mean() + 3 * (max(0, mo[0] - today[0]) + max(0, mo[1] - today[1])) + 0.3 * dent
    r = differential_evolution(cost, [(-max(limit, 0.01), max(limit, 0.01))] * 2 + [(-max(limit, 0.01), max(limit, 0.01)), (-60, 60), (-45, 45)], seed=seed, maxiter=maxiter, popsize=8, tol=1e-3)
    cl, lost, mo, b, c1, c2, fixed, carried, Q, a, (dent, go) = cost(r.x, True)
    f = lambda L: [[round(float(x), 1) for x in k] for k in L]                       # noqa: E731
    return {"concept": name, "with_yoke_and_clearance": bool(full), "seed": seed, "skin_out_worst_mm": round(float(b.max()), 1), "skin_out_hanging_mm": round(float(b[0]), 1), "directions": len(D),
            "directions_lost_pct": round(100 * float(lost.mean()), 1), "arm_can_hang": bool(not lost[0]), "rib_dent_mm": round(dent, 1), "side_fall_travel_mm": go, "from_human_mm": [round(x, 1) for x in mo],
            "today_from_human_mm": [round(x, 1) for x in today], "parts_overlap_mm": round(cl, 1), "axes_apart_mm": round(float(a), 1), "pitch_axis_mm": c1.round(1).tolist(), "roll_axis_mm": c2.round(1).tolist(),
            "fixed": f(fixed), "carried": f(carried), "roll_part": f([Q])[0], "x": r.x.tolist(), "score": round(float(r.fun), 1)}


if __name__ == "__main__":
    name, full, seed = list(CONCEPTS)[int(sys.argv[1])], int(sys.argv[2]), int(sys.argv[3])
    limit, travel = (float(sys.argv[4]), float(sys.argv[5])) if len(sys.argv) > 4 else (25.0, 0.0)    # how far the axes may move, and the side-fall travel the ribs must leave
    out = run(name, full, seed, limit, travel); out |= {"axes_may_move_mm": limit, "ribs_scored_at_travel_mm": travel}
    (HERE / ("data/mech-" + "-".join(sys.argv[1:]) + ".json")).write_text(json.dumps(out, indent=1))
    print({k: v for k, v in out.items() if k not in ("x", "today_from_human_mm")})
