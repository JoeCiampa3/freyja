"""dg-017, stage 3: where the motors go, and how deep the ribs must come in for them.

Riding motors (pitch, roll) hang on the carrier, axis within `tilt` degrees of the pitch axis, their drum level with the wheel to 25 mm, centre 45 to 130 mm from the pitch axis. They must keep clear of both
wheels, the hinge's hub, each other and the arm in every required direction, stay under the skin at rest (the chest's or the joint ball's, 5 mm shell), out of the breast and rib cover
zones, and off the spine and the midline. The cost is the rib dent over the carrier's whole turn, plus three times the skin they push out. Allowances are memo 152's (3 mm round, 3 mm each end).
The hinge's own motor sits on the hinge line inside the rib cage, or anywhere on it. Usage: motors.py <fit name> <S|SS|SB|BB> <travel mm> <seed> [tilt allowed, deg: also lets it slide 60 mm along the axis and come to 30 mm from it; its rope then needs turning wheels]; writes data/motors/<args>.json."""
import json, sys
import numpy as np
from scipy.optimize import differential_evolution
import fit
from fit import Fit, samp, PKG, SJC, AXIS, POINT, UC, rot, WHEEL_R, WHEEL_H, NECK, CORE, NECK_TO
SIZE = {"S": (69.0, 25.0, "AKE60-8"), "B": (87.0, 32.0, "AKE80-8")}


def cyl(od, L, step=9.0):
    r, h = od / 2 + 3, L / 2 + 3; P = [fit.ring(r * f, h, step) for f in (1.0, 0.55)]; return np.vstack(P + [[[0, 0, -h], [0, 0, h]]])


def frame(w):
    a = np.cross(w, [0.3, 0.5, 0.81]); a /= np.linalg.norm(a); return np.column_stack([a, np.cross(w, a), w])


def inside(P, c, w, r, h):
    v = P - c; t = v @ w; return float(np.maximum(0, np.minimum(r - np.linalg.norm(v - t[:, None] * w, axis=1), h - np.abs(t))).max())


class Place:
    def __init__(self, name, kinds, travel, tilt=20.0, hub=(40.0, 60.0, 6.0)):
        d = json.loads((PKG / f"data/fit/{name}.json").read_text()); self.L = d; self.F = F = Fit(d["case"][0] == "hinge", deg=16.0); self.g, self.c1, self.c2, self.fixed, self.carried, self.k = F.solids(np.array(d["v"])); self.kinds, self.tilt, self.hub = kinds, tilt, hub
        g = self.g; self.turns = [rot(AXIS, np.radians(t)) for t in (np.linspace(F.t.min(), F.t.max(), 5) if F.moving else [0.0])]; self.shift = [-s * UC for s in np.arange(0, travel + 1e-6, 15.0)]
        P = []                                                                                      # the arm's hard parts over every direction, in the carrier's frame
        for i, q in enumerate(F.Q):
            _, R1, R = F.top(g, self.c1, self.c2, F.B[i:i + 1], F.Q[i:i + 1]); top = SJC + self.c1 + R1[0] @ (self.c2 - self.c1) - R[0] @ self.c2; P.append((top, q))
        self.arm = P; self.pts = [cyl(*SIZE[k][:2]) for k in kinds]

    def pose(self, x):
        """radius from the pitch axis, angle round it, slide along it, two tilts."""
        g = self.g; b = np.cross(g.u, g.a2); mid = sum(self.fixed[0][:2]) / 2; c = SJC + self.c1 + (mid + x[2]) * g.u + x[0] * (np.cos(x[1]) * g.a2 + np.sin(x[1]) * b); w = g.u + np.tan(np.radians(self.tilt)) * (x[3] * g.a2 + x[4] * b); return c, w / np.linalg.norm(w)

    def cost(self, v, full=False):
        M = [self.pose(v[5 * i:5 * i + 5]) for i in range(len(self.kinds))]; clash = dent = out = 0.0; g = self.g
        for i, (c, w) in enumerate(M):
            r, h = SIZE[self.kinds[i]][0] / 2 + 3, SIZE[self.kinds[i]][1] / 2 + 3; P = c + self.pts[i] @ frame(w).T
            for lo, hi, rr in self.fixed + self.carried:
                clash = max(clash, inside(P, SJC + self.c1 + (lo + hi) / 2 * g.u, g.u, rr, (hi - lo) / 2))
            clash = max(clash, inside(P, SJC + self.c2, g.a2, WHEEL_R, WHEEL_R))                      # roll's wheel, turning about the pitch axis: a ball round it, near enough
            clash = max(clash, float(np.maximum(0, WHEEL_R - np.linalg.norm(P - SJC - self.c2, axis=1)).max()))
            if self.F.moving:
                clash = max(clash, inside(P, POINT + self.hub[2] * AXIS, AXIS, self.hub[0] / 2, self.hub[1] / 2))
            for cj, wj in M[:i]:
                clash = max(clash, inside(P, cj, wj, SIZE[self.kinds[0]][0] / 2 + 3, SIZE[self.kinds[0]][1] / 2 + 3))
            for top, q in self.arm:                                                                  # distance from the arm's axis, inside the motor
                t = np.r_[np.arange(0, NECK_TO, 9), np.arange(NECK_TO, 140, 14)]; X = top + t[:, None] * q; a = (X - c) @ w; rd = np.linalg.norm(X - c - a[:, None] * w, axis=1)
                clash = max(clash, float((np.where(t < NECK_TO, NECK, CORE) - np.hypot(np.maximum(0, rd - r), np.maximum(0, np.abs(a) - h))).max()))
            out = max(out, -float(np.maximum(samp("skin", P), fit.BALL - np.linalg.norm(P - SJC, axis=1)).min())); clash = max(clash, 2 - float(samp("spine", P).min()), 5 + float(P[:, 1].max()), -float(samp("zones", P).min()))
            for B in self.turns:
                Q = (P - POINT) @ B.T + POINT
                for s in self.shift:
                    dent = max(dent, 2 - float(samp("wall", Q + s).min()))
        out, dent = max(0, out), max(0, dent)
        return (dent, out, clash, M) if full else dent + 3 * out + 6 * max(0, clash - 0.5)


def main(a):
    free = len(a) > 4; P = Place(a[0], a[1], float(a[2]), tilt=float(a[4]) if free else 20.0); sl, r0 = (60, 30) if free else (25, 45); n = len(a[1]); r = differential_evolution(P.cost, [(r0, 130), (-np.pi, np.pi), (-sl, sl), (-0.7, 0.7), (-0.7, 0.7)] * n, seed=int(a[3]), maxiter=90 if n == 1 else 60, popsize=8, polish=False, tol=1e-4)
    dent, out, clash, M = P.cost(r.x, True); res = {"case": a, "motors": [SIZE[k][2] for k in a[1]], "rib_dent_mm": round(dent, 1), "skin_out_mm": round(out, 1), "overlap_mm": round(max(0, clash), 1), "centres_from_shoulder_mm": [(c - SJC).round(1).tolist() for c, _ in M], "axes": [w.round(3).tolist() for _, w in M], "from_pitch_axis_mm": [round(float(r.x[5 * i]), 0) for i in range(n)], "tilt_deg": [round(float(np.degrees(np.arccos(w @ P.g.u))), 0) for _, w in M]}
    p = PKG / "data/motors"; p.mkdir(exist_ok=True); (p / ("-".join(a) + ".json")).write_text(json.dumps(res, indent=1)); print(res, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
