"""dg-017, stage 3: long thin drives laid on the carrier like muscles, in place of flat motors. How deep must the ribs come in for them?

A drive is a box: a 32 mm motor with its small gearbox beside a screw whose nut pulls the wheel's rope both ways. Section 56 x 32 mm; length = the wheel's travel (24 mm radius times its range) + 46 mm for the nut,
two bearings and the end wheels, and never under 95 mm (motor 64 + gearbox 26 + ends). These sizes are my estimate, not a maker's part. 1.5 mm clearance all round.
The box rides on the carrier in any direction, up to 170 mm from the shoulder, clear of the wheels, the hinge's hub, the other box, the arm in every required direction, the spine, the midline and the no-hardware
zones, and under the skin at rest. A box may stand anywhere, so its ropes need turning wheels; `turn` is the angle from the wheel's plane to the box's axis. Cost: rib dent over the carrier's turn, 3 x skin out.
Usage: muscles.py <fit name> <P|R|PR> <travel mm> <seed> [thickness]; writes data/muscles/<args>.json."""
import json, sys
import numpy as np
from scipy.optimize import differential_evolution
from scipy.spatial.transform import Rotation as Ro
import fit
from motors import Place, inside
from fit import samp, PKG, SJC, AXIS, POINT, WHEEL_R, NECK, CORE, NECK_TO
LEN = {"P": 145.0, "R": 95.0}; WIDE, CLR = 56.0, 1.5


def boxpts(a, step=11.0):
    ax = [np.linspace(-v / 2, v / 2, max(2, int(np.ceil(v / step)) + 1)) for v in a]; X = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3); on = (np.abs(np.abs(X) - np.array(a) / 2) < 1e-6).any(1); return X[on]


class Muscles(Place):
    def __init__(self, name, kinds, travel, thick=32.0, hub=(40.0, 60.0, 6.0)):
        super().__init__(name, "S" * len(kinds), travel, hub=hub); self.box = [np.array([WIDE, thick, LEN[k]]) + 2 * CLR for k in kinds]; self.pts = [boxpts(b) for b in self.box]; self.names = kinds
        q1 = np.array([t - SJC for t, _ in self.arm]); self.A = []
        for top, q in self.arm:
            t = np.r_[np.arange(0, NECK_TO, 9), np.arange(NECK_TO, 140, 14)]; self.A.append((top + t[:, None] * q, np.where(t < NECK_TO, NECK, CORE)))
        self.AX = np.vstack([a for a, _ in self.A]); self.AR = np.concatenate([r for _, r in self.A])

    def pose(self, x):
        return SJC + x[:3], Ro.from_rotvec(x[3:6]).as_matrix()

    @staticmethod
    def sd(P, c, R, a):
        q = np.abs((P - c) @ R) - a / 2; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)     # distance outside a box

    def cost(self, v, full=False):
        M = [self.pose(v[6 * i:6 * i + 6]) for i in range(len(self.box))]; clash = dent = out = 0.0; g = self.g
        for i, (c, R) in enumerate(M):
            P = c + self.pts[i] @ R.T; a = self.box[i]
            for lo, hi, rr in self.fixed + self.carried:
                clash = max(clash, inside(P, SJC + self.c1 + (lo + hi) / 2 * g.u, g.u, rr, (hi - lo) / 2)); m = SJC + self.c1 + np.linspace(lo, hi, 5)[:, None] * g.u; clash = max(clash, float((min(rr, 12.0) - self.sd(m, c, R, a)).max()))
            clash = max(clash, WHEEL_R - float(self.sd((SJC + self.c2)[None], c, R, a)[0]))
            if self.F.moving:
                h = POINT + (self.hub[2] + np.linspace(-0.5, 0.5, 7)[:, None] * self.hub[1]) * AXIS; clash = max(clash, float((self.hub[0] / 2 - self.sd(h, c, R, a)).max()))
            for j in range(i):
                clash = max(clash, float(-self.sd(P, *M[j], self.box[j]).min()), float(-self.sd(M[j][0] + self.pts[j] @ M[j][1].T, c, R, a).min()))
            clash = max(clash, float((self.AR - self.sd(self.AX, c, R, a)).max()), 2 - float(samp("spine", P).min()), 5 + float(P[:, 1].max()), -float(samp("zones", P).min()))
            out = max(out, -float(np.maximum(samp("skin", P), fit.BALL - np.linalg.norm(P - SJC, axis=1)).min()))
            for B in self.turns:
                Q = (P - POINT) @ B.T + POINT
                for s in self.shift:
                    dent = max(dent, 2 - float(samp("wall", Q + s).min()))
        out, dent = max(0, out), max(0, dent); return (dent, out, clash, M) if full else dent + 3 * out + 6 * max(0, clash - 0.5)


def main(a):
    P = Muscles(a[0], a[1], float(a[2]), float(a[4]) if len(a) > 4 else 32.0); n = len(a[1]); r = differential_evolution(P.cost, [(-110, 80), (0, 180), (-150, 80), (-np.pi, np.pi), (-np.pi, np.pi), (-np.pi, np.pi)] * n, seed=int(a[3]), maxiter=130 if n == 1 else 110, popsize=9 if n == 1 else 7, polish=False, tol=1e-4)
    dent, out, clash, M = P.cost(r.x, True); res = {"case": a, "rib_dent_mm": round(dent, 1), "skin_out_mm": round(out, 1), "overlap_mm": round(max(0, clash), 1), "centres_from_shoulder_mm": [(c - SJC).round(1).tolist() for c, _ in M], "box_axes": [R.round(4).tolist() for _, R in M], "boxes_mm": [b.tolist() for b in P.box],
                                                        "turn_deg": [round(float(np.degrees(np.arcsin(abs(R[:, 2] @ P.g.u)))), 0) for _, R in M], "x": r.x.tolist()}
    p = PKG / "data/muscles"; p.mkdir(exist_ok=True); (p / ("-".join(a) + ".json")).write_text(json.dumps(res, indent=1)); print({k: v for k, v in res.items() if k not in ("x", "box_axes", "boxes_mm")}, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
