"""dg-017, stage 3: does a full pitch and roll drive fit on a carrier that turns with the arm, and what does it do to the skin, the ribs and the motion?

The parts are memo 166's own: two 48 mm rope wheels, each 27 mm long round a pair of 6805 bearings 20 mm apart, roll's ropes and turning wheels along the pitch axis, 2 mm of
clearance round and 5 mm of yoke on each width; the arm is a 12 mm radius neck out to 45 mm, then a 22 mm core. On the hinge row there is also the hinge itself: a tube round its axis, and the ropes come out of it (see `route`).
Everything but the arm rides on the carrier, which turns by rhythm.py's rule (`hinge`) or not at all (`fixed`). Free: the pitch axis's direction (or today's u1), where the two axes
sit (up to `limit` mm from the arm's top end), and how far the wheels slide along them. Roll stays square to pitch and to the hanging arm.
Skin: a point is covered 5 mm under the chest's skin, in the joint ball, 5 mm under the skin of the arm where the arm now is, or (hinge row) 5 mm under the chest's shoulder skin
within 90 mm of the joint carried along with the carrier, as a human's is. `skin_static` leaves that last one out.
Usage: fit.py <fixed|hinge> <u1|free> <limit mm> <travel mm> <hinge disc: none|dia x length> <seed> [weight of the motion miss, 1.5] [mm her true joint centre sits further in than the sheet's, 0] [how deep along the hinge line the ropes may cross into it, 24 mm] [fit to start from]; writes data/fit/<args>.json."""
import json, sys, time
from pathlib import Path
import numpy as np
from scipy import ndimage
from scipy.optimize import differential_evolution, minimize
from scipy.spatial import cKDTree
import rhythm
from rhythm import PKG, SJC, rot, AXIS, POINT, angle
from paths import targets, GRID, POSES, direction
Z = dict(np.load(PKG / "data/room.npz")); F = {k: Z[k].astype(np.float32) / 4 for k in ("skin", "arm", "wall", "spine", "zones")}; O, HH = Z["origin"], float(Z["h"]); BALL = float(Z["ball"]); UC = Z["uc"]
D0 = np.array([0, 0, -1.0]); U1 = np.array([-0.43808827, -0.571, 0.694]); U1 = np.array(json.loads((rhythm.PKG / "data/u1.json").read_text())) if (PKG / "data/u1.json").exists() else U1 / np.linalg.norm(U1)
WHEEL_R, WHEEL_H, FEED = 26.0, 16.0, [(24, 39, 17, True), ("wheel", 16, 9, False)]; NECK, CORE, NECK_TO = 12.0, 22.0, 45.0
K = np.array([json.loads((PKG / "data/rhythm.json").read_text())[k] for k in ("a", "b", "lag_deg")])


def samp(f, P):
    return ndimage.map_coordinates(F[f], ((np.atleast_2d(P) - O) / HH).T, order=1, mode="nearest")


def thin(D, deg):
    keep, c = [D0], np.cos(np.radians(deg))
    for d in D:
        if (np.array(keep) @ d).max() < c:
            keep.append(d)
    return np.array(keep)


def shell_tree(f):
    m = F[f] >= 0; i = np.argwhere(m & ~ndimage.binary_erosion(m)); P = O + HH * i; P = P[np.linalg.norm(P - SJC, axis=1) < 135]; return cKDTree(P)


TREE = {"skin": shell_tree("skin"), "arm": shell_tree("arm")}
TREE["carried"] = cKDTree(TREE["skin"].data[np.linalg.norm(TREE["skin"].data - SJC, axis=1) < 90])


def ring(r, h, step=6.0):
    th = np.arange(0, 2 * np.pi, step / r); ax = np.linspace(-h, h, max(2, int(np.ceil(2 * h / step)) + 1))
    p = [np.c_[r * np.cos(th), r * np.sin(th), np.full(len(th), x)] for x in ax] + [np.c_[0.5 * r * np.cos(th[::2]), 0.5 * r * np.sin(th[::2]), np.full(len(th[::2]), s * h)] for s in (-1, 1)]; return np.vstack(p)


class Gimbal:
    def __init__(self, u):
        self.u = u / np.linalg.norm(u); a = np.cross(self.u, D0); self.a2 = a / np.linalg.norm(a); n = np.cross(self.a2, self.u); self.n = n if n @ D0 > 0 else -n

    def q(self, D):
        pol = lambda v: np.arctan2(v @ self.n, v @ self.u); s = np.sign(np.cross(self.a2, self.u) @ self.n)                     # noqa: E731
        return np.arctan2(D @ np.cross(self.u, self.n), D @ self.n), s * (np.arccos(np.clip(D @ self.u, -1, 1)) - pol(D0))


class Fit:
    def __init__(self, moving, deg=14.0, motion_weight=1.5, true=0.0, disc=None, axis=AXIS, point=POINT, k=K, cross=24.0):
        self.cross = cross; self.D = thin(Z["dirs"], deg); e = np.degrees(np.arccos(np.clip(-self.D[:, 2], -1, 1))); p = np.degrees(np.arctan2(self.D[:, 0], -self.D[:, 1])); self.moving, self.disc, self.mw, self.p0 = moving, disc, motion_weight, np.array([0.0, true, 0.0])
        self.axis, self.point = axis, point; self.t = (angle(e, p, k) - angle(0, 0, k)) * moving; self.B = np.array([rot(axis, np.radians(x)) for x in self.t]); self.Q = np.einsum("nji,nj->ni", self.B, self.D)
        self.full = np.array([rot(axis, np.radians(x)) for x in (angle(*self._ep(Z["dirs"]), k) - angle(0, 0, k)) * moving]); self.Qfull = np.einsum("nji,nj->ni", self.full, Z["dirs"])
        g = np.array(GRID, float); self.gB = np.array([rot(axis, np.radians(x)) for x in (angle(g[:, 0], g[:, 1], k) - angle(0, 0, k)) * moving]); self.gQ = np.einsum("nji,nj->ni", self.gB, np.array([direction(*x) for x in GRID]))
        self.T = {s: targets(s, GRID) - SJC for s in ("group", "subject")}; self.w = np.array([1.0 if a <= 108 else 0.5 for a, _ in GRID]); self.w /= self.w.sum(); self.k = k

    @staticmethod
    def _ep(D):
        return np.degrees(np.arccos(np.clip(-D[:, 2], -1, 1))), np.degrees(np.arctan2(D[:, 0], -D[:, 1]))

    def top(self, g, c1, c2, B, Q, p0=np.zeros(3)):
        """Where the arm's top end is (from the shoulder centre), with the carrier at B and the arm pointing along Q in the carrier. p0: another point of the arm, from the same centre with the arm hanging."""
        q1, q2 = g.q(Q); out = np.zeros((len(Q), 3)); R = np.zeros((len(Q), 3, 3)); R1 = np.zeros((len(Q), 3, 3)); r0 = SJC - self.point
        for i in range(len(Q)):
            R1[i] = rot(g.u, q1[i]); R[i] = R1[i] @ rot(g.a2, q2[i]); out[i] = B[i] @ (r0 + c1 + R1[i] @ (c2 - c1) + R[i] @ (p0 - c2)) - r0
        return out, R1, R

    def miss(self, g, c1, c2):
        X = self.top(g, c1, c2, self.gB, self.gQ, self.p0)[0]; X = X - (self.top(g, c1, c2, np.eye(3)[None], D0[None], self.p0)[0]); return {s: np.linalg.norm(X - self.T[s], axis=1) for s in self.T}

    def solids(self, v):
        g = Gimbal(np.array([np.sin(v[5]) * np.cos(v[6]), np.sin(v[5]) * np.sin(v[6]), np.cos(v[5])])) if len(v) > 5 else Gimbal(U1); n2, u2, a, p, k = v[:5]
        c2 = n2 * g.n + u2 * g.u; c1 = c2 - a * g.n; sg = np.sign(p) or 1.0; fixed = [(p - WHEEL_H, p + WHEEL_H, WHEEL_R)]; carried = []
        for lo, hi, r, turns in FEED:
            lo, hi = (abs(p) + WHEEL_H, abs(p) + WHEEL_H + hi) if lo == "wheel" else (lo, hi); (carried if turns else fixed).append((*sorted((sg * lo, sg * hi)), r))
        return g, c1, c2, fixed, carried, k

    def evaluate(self, v, every=1, full=False):
        g, c1, c2, fixed, carried, k = self.solids(v); g2 = ring(WHEEL_R, WHEEL_H); b = np.cross(g.u, g.a2)
        cyl = lambda lo, hi, r: (lambda q: q[:, :1] * g.a2 + q[:, 1:2] * b + (q[:, 2:] + (lo + hi) / 2) * g.u)(ring(r, (hi - lo) / 2))                                   # noqa: E731
        # parts meeting each other
        G3 = np.vstack([g2, g2 * [0.6, 0.6, 1], g2 * [0.3, 0.3, 1]]); w = c2 - c1 + k * g.a2 + G3[:, 2:] * g.a2 + G3[:, :1] * g.u + G3[:, 1:2] * g.n; ax = w @ g.u; rad = np.linalg.norm(w - ax[:, None] * g.u, axis=1); lo, hi, r = fixed[0]
        clash = float(np.maximum(0, np.minimum(r - rad, np.minimum(ax - lo, hi - ax))).max()); clash = max([clash] + [min(h, hi) - max(l, lo) for l, h, r_ in carried if r_ > 12])
        Pf = c1 + np.vstack([cyl(*x) for x in fixed]); Pl = np.vstack([c2 - c1 + k * g.a2 + g2[:, 2:] * g.a2 + g2[:, :1] * g.u + g2[:, 1:2] * g.n] + [cyl(*x) for x in carried])
        if self.disc:
            od, L, s = self.disc; w = Pf + SJC - self.point; clash = max(clash, float(np.maximum(0, np.minimum(od / 2 - np.linalg.norm(w - (w @ self.axis)[:, None] * self.axis, axis=1), L / 2 - np.abs(w @ self.axis - s))).max()))
        s0 = float((SJC + c1 + v[3] * g.u - self.point) @ g.u / (self.axis @ g.u)) if self.moving and abs(self.axis @ g.u) > 0.05 else 999.0    # where the hinge line crosses the pitch wheel's own plane
        if clash > 0 and not full:
            return 500 + 10 * clash
        idx = np.arange(0, len(self.D), every); _, R1, R = self.top(g, c1, c2, self.B[idx], self.Q[idx]); lost = np.zeros(len(idx), bool); bulge = np.zeros(len(idx)); static = np.zeros(len(idx)); dent = np.zeros(len(idx)); zone = 0.0; worst = [None] * len(idx)
        t = np.r_[np.arange(0, NECK_TO, 4), np.arange(NECK_TO, 121, 6)]; ra = np.r_[np.where(t < NECK_TO, NECK, CORE), np.full(5, NECK)]; kk = np.linspace(0.3, 1, 5)
        for j, i in enumerate(idx):
            a2 = R1[j] @ (c2 - c1); top = c1 + a2 - R[j] @ c2 - c1; X = np.vstack([top + t[:, None] * self.Q[i], a2 + kk[:, None] * (top - a2)]); ax = X @ g.u; rr = np.linalg.norm(X - ax[:, None] * g.u, axis=1)
            for lo, hi, r in fixed + carried:
                lost[j] |= bool((np.hypot(np.maximum(0, rr - r), np.maximum(0, np.maximum(lo - ax, ax - hi))) < ra).any())
            P = np.vstack([Pf, c1 + Pl @ R1[j].T]) + SJC; Pw = (P - self.point) @ self.B[i].T + self.point                                                               # the parts on the carrier, then in the chest's frame
            topw = (SJC + c1 + top - self.point) @ self.B[i].T + self.point; Rw = self.B[i] @ R[j]; loc = (Pw - topw) @ Rw + SJC
            cov = np.maximum.reduce([samp("skin", Pw), BALL - np.linalg.norm(Pw - topw, axis=1), samp("arm", loc)]); o = np.maximum(0, -cov); h = np.where(o > 0)[0]
            if len(h):
                o[h] = np.minimum.reduce([np.maximum(0, np.linalg.norm(Pw[h] - topw, axis=1) - BALL), TREE["skin"].query(Pw[h])[0], TREE["arm"].query(loc[h])[0]])
            static[j] = o.max()
            if self.moving and len(h):
                near = np.linalg.norm(P[h] - SJC, axis=1) < 90; c = np.where((samp("skin", P[h]) >= 0) & near, 0.0, TREE["carried"].query(P[h])[0]); o[h] = np.minimum(o[h], c)
            bulge[j] = o.max(); worst[j] = Pw[o.argmax()] if full else None; dent[j] = max(0.0, 2.0 - float(np.minimum(samp("wall", Pw), samp("spine", Pw) + 2).min())); zone = max(zone, -float(samp("zones", Pw).min()))
        m = self.miss(g, c1, c2); marg = float(np.degrees(np.arccos(np.clip(np.abs(self.Qfull @ g.u).max(), 0, 1))))
        if not full:
            route = min(40.0, max(0.0, 2 - s0, s0 - self.cross)) if self.disc else 0.0                    # with ropes through the hinge, that crossing must fall between the skin and the ribs (2 to 24 mm along the line)
            return route + bulge.max() + 400 * lost.mean() + self.mw * sum(float(self.w @ m[s]) for s in m) / 2 + 0.3 * dent.max() + 4.0 * max(0.0, 26 - marg)
        pp = [(a, b_) for _, a, b_ in POSES]; ep = np.array(pp, float); B = np.array([rot(self.axis, np.radians(x)) for x in (angle(ep[:, 0], ep[:, 1], self.k) - angle(0, 0, self.k)) * self.moving]); X = self.top(g, c1, c2, B, np.einsum("nji,nj->ni", B, np.array([direction(*x) for x in pp])), self.p0)[0] - self.p0
        return {"hinge_line_meets_pitch_wheel_plane_at_mm": round(s0, 1), "skin_out_worst_mm": round(float(bulge.max()), 1), "skin_out_hanging_mm": round(float(bulge[0]), 1), "skin_out_median_mm": round(float(np.median(bulge)), 1), "skin_static_worst_mm": round(float(static.max()), 1), "worst_direction": self.D[idx][bulge.argmax()].round(2).tolist(),
                "worst_point_from_centre_mm": (worst[int(bulge.argmax())] - SJC).round(0).tolist(), "directions": len(idx), "directions_lost_pct": round(100 * float(lost.mean()), 1), "lost": self.D[idx][lost].round(2).tolist(), "rib_dent_worst_mm": round(float(dent.max()), 1), "rib_dent_hanging_mm": round(float(dent[0]), 1),
                "into_no_hardware_zone_mm": round(zone, 1), "parts_overlap_mm": round(clash, 1), "pitch_axis": g.u.round(3).tolist(), "roll_axis": g.a2.round(3).tolist(), "pitch_point_mm": c1.round(1).tolist(), "roll_point_mm": c2.round(1).tolist(), "pitch_wheel_slide_mm": round(float(v[3]), 1), "roll_wheel_slide_mm": round(float(v[4]), 1),
                "least_angle_arm_to_pitch_axis_deg": round(marg, 1), "mean_miss_mm": {s: round(float(self.w @ m[s]), 1) for s in m},
                "poses_mm": {s: dict(zip([n for n, *_ in POSES], np.linalg.norm(X - (targets(s, pp) - SJC), axis=1).round(1).tolist())) for s in m}, "v": list(map(float, v)), "bulge_each": bulge.round(1).tolist()}


def main(a):
    moving, ax, limit, travel, disc, seed = a[0] == "hinge", a[1], float(a[2]), float(a[3]), a[4], int(a[5]); disc = None if disc == "none" else tuple(float(x) for x in disc.split("x"))
    mw = float(a[6]) if len(a) > 6 else 1.5; f = Fit(moving, disc=disc, motion_weight=mw, true=float(a[7]) if len(a) > 7 else 0.0, cross=float(a[8]) if len(a) > 8 else 24.0); L = limit; x0 = np.array(json.loads((PKG / f"data/fit/{a[9]}.json").read_text())["v"]) if len(a) > 9 else None; B = [(-L, L), (-L, L), (-L, L), (-60, 60), (-45, 45)] + ([(0, np.pi), (-np.pi, np.pi)] if ax == "free" else []); t = time.time()
    r = differential_evolution(lambda v: f.evaluate(v, every=5), B, seed=seed, maxiter=40, popsize=8 if ax == "u1" else 7, tol=1e-4, polish=False, x0=None if x0 is None else np.clip(x0, *np.array(B, float).T))
    r = minimize(f.evaluate, r.x, method="Nelder-Mead", options={"maxiter": 260, "initial_simplex": r.x + np.vstack([np.zeros(len(B)), np.diag([1.5, 1.5, 1.5, 1.5, 1.5, 0.05, 0.05][:len(B)])]) * (1 if L > 1 else np.array([0, 0, 0, 1, 1, 1, 1][:len(B)]))})     # the wide search tests every fifth direction; this tests all of them
    out = {"case": a, "score": round(float(r.fun), 2), "seconds": round(time.time() - t)} | f.evaluate(r.x, full=True); p = PKG / "data/fit"; p.mkdir(exist_ok=True); (p / ("-".join(a[:9]) + ".json")).write_text(json.dumps(out, indent=1))
    print({k: v for k, v in out.items() if k not in ("v", "bulge_each", "lost", "seconds", "poses_mm")}, "\n   ", {s: list(v.values()) for s, v in out["poses_mm"].items()}, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
