"""The placement search (body plans brief 2, section 4). numpy and scipy only; every random draw comes from the run's seed, so a run repeats.

1. Starts. The bodies go in one by one, the large ones first: each is offered a few dozen random poses in the room its region leaves (the first a
   Sobol position, uniform directions, one of its proposed shapes and regions each) and takes the one in least trouble. All violations are pushed out together: a damped Gauss-Newton step per body on the sampled points that break a rule.
   A start that jams gets one of its worst bodies thrown somewhere else a few times, and keeps a throw only if the whole state is less in trouble.
2. Refinement. The best starts are raised by a sequence of linear programs: the largest slack s such that every nearby sampled margin, taken
   as linear in the bodies' small moves, stays at or above s. A step is kept only if the true slack rose; otherwise the move limit shrinks.

`Problem.slack` is the sampled slack. verify.py gives the number that is reported.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog
from scipy.stats import qmc

from . import bodies as bd
from .space import _trilinear

VERSION = "3"                 # part of every run's key: raised by hand when the search or a rule changes what a run would find
COARSE_MM, FINE_MM = 12.0, 4.0    # sample spacing of the starts and of the refinement
FAR = 1e3
SEE_MM = 30.0                 # margins above this are only bounded from below: a slack is never that large in a segment this full
PLANE_TOL_MM = 0.05           # a plane met to this is met (rounding of a part that rests on it)
KEEP = 60                     # near points one body or pair may bring to a step before they are thinned to what binds
_g = np.random.default_rng(0).normal(size=(60, 6))
PROBES = np.vstack([np.zeros((1, 6)), 6 * np.eye(6), -6 * np.eye(6), 6 * _g / np.abs(_g).max(axis=1, keepdims=True)])    # small moves, mm at a 40 mm rim
MIRROR6 = np.array([1.0, -1.0, 1.0, -1.0, 1.0, -1.0])    # a master's (move, turn) as its mirror image makes it


@dataclass
class Settings:
    starts: int = 32
    refine: int = 6           # states raised by linear programs
    push: int = 60            # push-out iterations of one start
    throws: int = 24          # times a jammed start throws one of its worst bodies elsewhere
    elite: int = 8            # the best starts, which go on for
    more: int = 60            # this many throws
    rethrow: int = 12         # push-out iterations after a throw
    tries: int = 48           # random poses a body is offered when it is put in or thrown; it takes the one in least trouble
    lps: int = 60             # linear programs of one refinement

    def as_dict(self):
        return {"starts": self.starts, "refine": self.refine, "push": self.push, "throws": self.throws, "elite": self.elite, "more": self.more, "rethrow": self.rethrow, "tries": self.tries, "lps": self.lps,
                "coarse_mm": COARSE_MM, "fine_mm": FINE_MM}


@dataclass
class Choice:
    """One way a body may be tried: a shape (as Body.shapes) and a region."""
    shapes: list
    region: str
    names: dict | None = None         # tenant -> the proposed shape's name, for the parts known only by volume
    solo_mm: float | None = None      # its slack with nothing but the static obstacles in the segment
    air: list | None = None           # the tool room in front of its mount, as `shapes`; [] where this choice needs none and another of the body's does
    grip: list | None = None          # the part of it that must be near a holder, as `shapes`; [] is its centre
    reach_mm: float | None = None     # how near; None where nothing need hold it


class Problem:
    """The bodies of one content in one segment. `movers` are Body masters with their choices; an entry of `mirrored` adds the image."""

    def __init__(self, space, movers: list, choices: list, statics: list, core: bool = True):
        self.core = core          # a part's own middle counts among its samples; False is memo 136's measure, the parts' outsides alone
        self.space, self.statics = space, statics
        self.movers, self.choices = movers, choices
        self.airs = [bd.Body(b.name + " (tool room)", b.tenant, [], 0.0, side=b.side, ignores=b.ignores, air=True) if any(c.air is not None for c in ch) else None
                     for b, ch in zip(movers, choices)]
        self._local, self._reach, self._ask = {}, {}, None
        self._spine = {}

    # ---- poses

    def bodies(self, X) -> list:
        """[(body, R, t, master index or -1, mirrored?)] of a state X, a list of (R, t, choice index) per mover."""
        out = []
        for i, (R, t, c) in enumerate(X):
            sides = [(R, t, False)] + ([(bd.MIRROR[:, None] * R * bd.MIRROR, bd.MIRROR * t, True)] if self.movers[i].side else [])
            out += [(self.movers[i], r, p, i, mir) for r, p, mir in sides]
            if self.airs[i] is not None:
                out += [(self.airs[i], r, p, i, mir) for r, p, mir in sides]
        return out + [(b, b.R, b.t, -1, False) for b in self.statics]

    def shapes(self, X, entry) -> list:
        """The shapes of one entry of bodies(X)."""
        b, _, _, i, _ = entry
        if i < 0:
            return b.shapes
        ch = self.choices[i][X[i][2]]
        return (ch.air or []) if b.air else ch.shapes

    def held(self, X, step) -> list:
        """[(mover, mirrored?, world points of its grip)] of every body something must hold."""
        out = []
        for i, (R, t, c) in enumerate(X):
            ch = self.choices[i][c]
            if ch.reach_mm is None:
                continue
            Q = self.local(ch.grip, step) if ch.grip else np.zeros((1, 3))
            out.append((i, False, Q @ R.T + t))
            if self.movers[i].side:
                out.append((i, True, (Q @ R.T + t) * bd.MIRROR))
        return out

    def local(self, shapes, step):
        key = (id(shapes), step, self.core)
        if key not in self._local:
            self._local[key] = (shapes, np.vstack([np.zeros((0, 3))] + [f(s, step) + o for s, o in shapes for f in ((bd.samples, bd.core) if self.core else (bd.samples,))]))      # held, so its id is not reused
        return self._local[key][1]

    # ---- margins

    def _pairs(self, X) -> tuple:
        """(which body answers to which, the gap each pair asks for): fixed for a problem, whatever the poses."""
        if self._ask is None:
            B = self.bodies(X)
            n = len(B)
            ok, c = np.zeros((n, n), bool), np.zeros((n, n))
            for a in range(n):
                for b in range(a + 1, n):
                    ba, bb = B[a][0], B[b][0]
                    air = ba.air or bb.air
                    c[a, b] = c[b, a] = 0.0 if air else max(ba.clearance, bb.clearance)
                    still = B[a][3] < 0 and B[b][3] < 0 or bb.tenant in ba.ignores or ba.tenant in bb.ignores
                    image = B[a][4] and bb.side and B[a][3] != B[b][3]              # the image of a pair already taken
                    own = air and (ba.air and bb.air or ba.room or bb.room or B[a][3] == B[b][3] and B[a][4] == B[b][4])      # air over air, or over its own part
                    ok[a, b] = ok[b, a] = not (still or image or own)
            self._ask = ok, c
        return self._ask

    def contacts(self, X, step, limit) -> tuple:
        """Every sampled margin below `limit`: (values, plane?, Jacobian (n, movers, 6)), then the least soft and hard margin and each mover's
        least. A margin above `limit` may be reported as a floor of itself."""
        B = self.bodies(X)
        ok, ask = self._pairs(X)
        shapes = [self.shapes(X, e) for e in B]
        reach = [self.reach(sh) for sh in shapes]
        master = np.array([e[3] for e in B])
        T = np.array([e[2] for e in B])
        flip = np.array([e[4] for e in B])
        pts = [self.local(sh, step) @ e[1].T + e[2] for sh, e in zip(shapes, B)]
        n_b = len(B)
        pts.append(self.spine_points(step))                         # owner n_b: the column, which a part can straddle with none of its own samples inside
        P = np.vstack(pts)
        own = np.repeat(np.arange(n_b + 1), [len(p) for p in pts])
        ok = np.vstack([ok, master >= 0])
        ask = np.vstack([ask, [0.0 if e[0].air else self.spine_ask for e in B]])
        master, flip, T = np.r_[master, -1], np.r_[flip, False], np.vstack([T, np.zeros(3)])
        low = [np.inf, np.inf]
        worst = np.full(n_b + 1, np.inf)
        got = []                                                    # (values, plane?, owner, other or -1, points, gradients)

        def take(m, G, Pm, o, other, hard):
            if not len(m):
                return
            low[hard] = min(low[hard], float(m.min()))
            np.minimum.at(worst, o, m)
            if other >= 0:
                worst[other] = min(worst[other], float(m.min()))
            k = np.flatnonzero(m < limit)
            if not len(k):
                return
            m, G, Pm, o = m[k], G[k], Pm[k], o[k]
            count = np.bincount(o)
            if count.max() > KEEP:                      # a flat face has hundreds of near points: keep those that some small move would break first
                keep = [np.flatnonzero(count[o] <= KEEP)]
                for w in np.flatnonzero(count > KEEP):
                    j = np.flatnonzero(o == w)
                    J = np.hstack([G[j], _cross(Pm[j] - T[w if master[w] >= 0 else other], G[j]) / 40.0])
                    keep.append(j[np.unique(np.argmin(m[j][:, None] + J @ PROBES.T, axis=0))])
                j = np.concatenate(keep)
                m, G, Pm, o = m[j], G[j], Pm[j], o[j]
            got.append((m, np.full(len(m), bool(hard)), o, np.full(len(m), other), Pm, G))

        groups = {}
        for k, (b, _, _, i, _) in enumerate(B):
            if i >= 0 and not b.air:                                # an image reads its own side's room: the body is not quite symmetric
                groups.setdefault((self.choices[i][X[i][2]].region, b.clearance), []).append(k)
        for (region, c), ks in groups.items():
            j = np.flatnonzero(np.isin(own, ks))
            (ms, gs), (mh, gh) = self.space.margin(region, c, P[j])
            take(ms, gs, P[j], own[j], -1, 0)
            take(mh, gh, P[j], own[j], -1, 1)
        for k, (b, _, _, i, _) in enumerate(B):
            if b.air and shapes[k] and (F := self.space.air(self.choices[i][X[i][2]].region)) is not None:
                j = np.flatnonzero(own == k)
                take(*_trilinear(F, self.space.o, self.space.h, P[j]), P[j], own[j], -1, 0)
        entry = {(e[3], e[4]): k for k, e in reversed(list(enumerate(B))) if e[3] >= 0 and not e[0].air}
        for i, mir, Q in self.held(X, step):                        # what must be held: its nearest grip point is within reach of a holder
            ch = self.choices[i][X[i][2]]
            d, g = self.space.hold_at(ch.region, Q)
            j = int(d.argmin())
            take(ch.reach_mm - d[j:j + 1], -g[j:j + 1], Q[j:j + 1], np.array([entry[i, mir]]), -1, 1)
        for q in range(len(B)):                                     # every other body's samples against the solid q
            if not ok[:, q].any():
                continue
            j = np.flatnonzero(ok[own, q])
            Q = P[j] - T[q]
            d2 = np.einsum("ij,ij->i", Q, Q)
            c = ask[own[j], q]
            near = d2 < (reach[q] + c + max(limit, 0.0)) ** 2
            if not near.all():
                far = ~near
                low[0] = min(low[0], float((np.sqrt(d2[far]) - c[far]).min()) - reach[q])
            j = j[near]
            if len(j):
                d, g = _union(shapes[q], Q[near] @ B[q][1])
                take(d - c[near], g @ B[q][1].T, P[j], own[j], q, 0)
        n = len(self.movers)
        by_mover = np.full(n, np.inf)
        np.minimum.at(by_mover, master[master >= 0], worst[master >= 0])
        if not got:
            return np.zeros(0), np.zeros(0, bool), np.zeros((0, n, 6)), low, by_mover
        v, hard, oa, ob, Pm, G = (np.concatenate([g[k] for g in got]) for k in range(6))
        J = np.zeros((len(v), n, 6))
        for w, sign in ((oa, 1.0), (ob, -1.0)):
            k = np.flatnonzero((w >= 0) & (master[w] >= 0))
            Jk = sign * np.hstack([G[k], _cross(Pm[k] - T[w[k]], G[k])])
            f = flip[w[k]]
            Jk[f] *= MIRROR6
            J[k, master[w[k]]] += Jk
        return v, hard, J, low, by_mover

    @property
    def spine_ask(self) -> float:
        return max((c.clearance_mm for _, c, _ in self.space.spine_items), default=0.0)

    def spine_points(self, step) -> np.ndarray:
        """Samples of the spine column's outside, in the segment frame (its cylinders overlap: buried samples are left out)."""
        if step not in self._spine:
            from envelope import occupancy, oracle
            items = self.space.spine_items
            f = [occupancy.shape_sdf(c.primitive, pose) for _, c, pose in items]
            out = [np.zeros((0, 3))]
            for i, (_, c, pose) in enumerate(items):
                Q = oracle.pose_points(bd.samples(c.primitive, step), pose)
                out.append(Q[np.min([g(Q) for j, g in enumerate(f) if j != i] or [np.ones(len(Q))], axis=0) > -0.5])
            self._spine[step] = np.vstack(out)
        return self._spine[step]

    def reach(self, shapes) -> float:
        k = id(shapes)
        if k not in self._reach:
            self._reach[k] = (shapes, max((float(np.linalg.norm(o)) + bd.reach_mm(s) for s, o in shapes), default=0.0))
        return self._reach[k][1]

    @staticmethod
    def total(low) -> float:
        """The slack of a state: its least soft margin, and a broken plane counts as it is; an unbroken one asks for no slack."""
        return float(low[0] if low[1] >= -PLANE_TOL_MM else min(low))

    def slack(self, X, step=FINE_MM) -> float:
        return self.total(self.contacts(X, step, SEE_MM)[3])

    def move(self, X, D) -> list:
        """The state after small moves D (movers, 6), each pose put back on what its rule allows."""
        out = []
        for i, (R, t, c) in enumerate(X):
            b = self.movers[i]
            b.R, b.t = bd.rotation(D[i, 3:]) @ R if b.free == "six" else R, t + D[i, :3]
            b.allow()
            U, _, Vt = np.linalg.svd(b.R)
            out.append((U @ Vt, b.t.copy(), c))
        return out

    # ---- the starts

    def draw(self, i, rng, u) -> tuple:
        """A random pose of mover i: u in [0, 1)^4 gives the position, the choice comes from rng."""
        b = self.movers[i]
        c = int(rng.integers(len(self.choices[i])))
        q = rng.normal(size=4)
        w, x, y, z = q / np.linalg.norm(q)
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        if b.free == "slide":
            R, t = b.R0, b.point + (b.slide[0] + u[0] * (b.slide[1] - b.slide[0])) * b.line
        else:
            C = self.room(i, c)
            t = C[int(u[0] * len(C))].copy()
        b.R, b.t = R, t
        b.allow()
        return b.R, b.t.copy(), c

    def room(self, i, c) -> np.ndarray:
        """Cell centres where the body's centre could be: its largest inner ball clears the static rules by half (sorted, so a draw repeats)."""
        ch, b = self.choices[i][c], self.movers[i]
        key = (i, c)
        if not hasattr(self, "_room"):
            self._room = {}
        if key not in self._room:
            sp = self.space
            F = np.minimum(sp.soft(ch.region, b.clearance), sp.hard(ch.region)).ravel()[sp.idx]
            ok = np.ones(len(F), bool)
            if b.side:
                ok &= sp.P[:, 1] * b.side > 0
            if b.within is not None:
                ok &= ((sp.P - b.point) ** 2).sum(1) <= b.within ** 2
            if b.z_range is not None:
                ok &= (sp.P[:, 2] >= b.z_range[0]) & (sp.P[:, 2] <= b.z_range[1])
            if ch.reach_mm is not None and ch.grip is not None and not ch.grip:         # held at its centre: only there
                near = sp.hold(ch.region).ravel()[sp.idx] <= ch.reach_mm
                ok = ok & near if (ok & near).any() else near
            top = min(max(bd.ball_mm(s) for s, _ in ch.shapes) * 0.5, float(F[ok].max()) * 0.8 if ok.any() else 0.0)
            C = sp.P[ok & (F >= top)]
            self._room[key] = C if len(C) else (sp.P[ok] if ok.any() else np.asarray(b.point if b.point is not None else np.zeros(3), float)[None])
        return self._room[key]

    def push(self, X, iters, target=1.0, damp=0.7) -> tuple:
        """Push every broken rule out: per body, a damped Gauss-Newton step on the points short of `target`. Returns the best state met."""
        best, best_s = X, -np.inf
        stale = 0
        for _ in range(iters):
            v, h, J, low, worst = self.contacts(X, COARSE_MM, target)
            s = self.total(low)
            if s > best_s + 0.05:
                best, best_s, stale = X, s, 0
            else:
                stale += 1
            if not len(v) or stale > 10:
                break
            r = np.where(h, np.minimum(v - 0.3, 0.0), v - target)
            D = np.zeros((len(X), 6))
            for i in range(len(X)):
                Ji = J[:, i]
                k = np.abs(Ji).sum(1) > 0
                if not k.any():
                    continue
                A, w = Ji[k], -r[k]
                lam = 0.02 * len(A)
                H = A.T @ (A * w[:, None]) / w.max() if w.max() > 0 else A.T @ A
                H[np.arange(6), np.arange(6)] += np.array([lam] * 3 + [lam * 900.0] * 3)
                g = (A * (w * w / w.max())[:, None]).sum(0) if w.max() > 0 else 0 * A[0]
                d = np.linalg.solve(H, g) * damp
                n = float(np.linalg.norm(d[:3]))
                a = float(np.linalg.norm(d[3:]))
                D[i] = d * min(1.0, 15.0 / max(n, 1e-9), 0.35 / max(a, 1e-9))
            X = self.move(X, D)
        return best, best_s

    def insert(self, X, i, rng, tries, u0=None):
        """The best of `tries` random poses of mover i among the bodies already placed (None in X: not yet), by its least coarse margin."""
        others = [(b, R, t, sh) for (b, R, t, m, _), sh in self._placed(X, i)]
        me = self.movers[i]
        poses = [self.draw(i, rng, rng.random(1) if u0 is None or k else u0) for k in range(tries)]
        shapes = [self.choices[i][c].shapes for _, _, c in poses]
        loc = [self.local(sh, COARSE_MM) for sh in shapes]
        P = np.vstack([q @ R.T + t for q, (R, t, _) in zip(loc, poses)])
        own = np.repeat(np.arange(tries), [len(q) for q in loc])
        reg = np.array([self.choices[i][c].region for _, _, c in poses])[own]
        m = np.empty(len(P))
        for r in np.unique(reg):
            k = reg == r
            (ms, _), (mh, _) = self.space.margin(str(r), me.clearance, P[k])
            m[k] = np.minimum(ms, np.where(mh < 0, mh, FAR))
        for b, R, t, sh in others:
            if b.tenant in me.ignores or me.tenant in b.ignores or b.air and me.room:
                continue
            d, _ = _union(sh, (P - t) @ R)
            np.minimum(m, d - (0.0 if b.air else max(b.clearance, me.clearance)), out=m)
        if me.side:                                                 # its own image: the plane between them
            np.minimum(m, P[:, 1] * me.side - me.clearance / 2, out=m)
        best = np.full(tries, np.inf)
        np.minimum.at(best, own, m)
        for k, (R, t, c) in enumerate(poses):
            ch = self.choices[i][c]
            if ch.reach_mm is not None:
                Q = self.local(ch.grip, COARSE_MM) if ch.grip else np.zeros((1, 3))
                best[k] = min(best[k], ch.reach_mm - float(self.space.hold_at(ch.region, Q @ R.T + t)[0].min()))
            if ch.air:
                Q = self.local(ch.air, COARSE_MM) @ R.T + t
                if (F := self.space.air(ch.region)) is not None:
                    best[k] = min(best[k], float(_trilinear(F, self.space.o, self.space.h, Q)[0].min()))
                for b, Rb, tb, sh in others:
                    if not (b.air or b.room or b.tenant in me.ignores or me.tenant in b.ignores):
                        best[k] = min(best[k], float(_union(sh, (Q - tb) @ Rb)[0].min()))
        return poses[int(best.argmax())]

    def _placed(self, X, skip):
        out = []
        for j, x in enumerate(X):
            if x is None or j == skip:
                continue
            (R, t, c), b = x, self.movers[j]
            for e, sh in ((b, self.choices[j][c].shapes), (self.airs[j], self.choices[j][c].air)):
                if not sh:
                    continue
                out.append(((e, R, t, j, False), sh))
                if b.side:
                    out.append(((e, bd.MIRROR[:, None] * R * bd.MIRROR, bd.MIRROR * t, j, True), sh))
        return out + [((b, b.R, b.t, -1, False), b.shapes) for b in self.statics]

    @staticmethod
    def trouble(worst) -> float:
        """How badly a state breaks the rules, over all its bodies: what a throw must lower."""
        return float((np.minimum(worst, 0.0) ** 2).sum())

    def start(self, rng, U, st: Settings) -> tuple:
        X = [None] * len(self.movers)
        size = np.array([max(sum(bd.volume_mm3(s) for s, _ in c.shapes) for c in ch) for ch in self.choices])
        for i in np.argsort(-size * rng.uniform(0.6, 1.0, len(X)), kind="stable"):       # the large parts first, about
            X[i] = self.insert(X, int(i), rng, st.tries, U[i])
        X, s = self.push(X, st.push)
        return self.throw(X, s, rng, st, st.throws)

    def throw(self, X, s, rng, st: Settings, times) -> tuple:
        """Throw one of the worst bodies elsewhere, `times` times or until everything clears."""
        worst = self.contacts(X, COARSE_MM, -np.inf)[4]
        for _ in range(times):
            if s >= 0.9:
                break
            p = np.exp(-(worst - worst.min()) / 5.0)
            i = int(rng.choice(len(X), p=p / p.sum()))
            Y = list(X)
            Y[i] = self.insert(Y, i, rng, st.tries)
            Y, sy = self.push(Y, st.rethrow)
            w = self.contacts(Y, COARSE_MM, -np.inf)[4]
            if self.trouble(w) < self.trouble(worst):
                X, s, worst = Y, sy, w
        return X, s

    # ---- the refinement

    def raise_slack(self, X, lps) -> tuple:
        """Raise the slack by linear programs. Returns (state, sampled slack)."""
        m = len(X)
        rho = np.array([max(20.0, 0.5 * max(bd.reach_mm(s) for s, _ in self.choices[i][X[i][2]].shapes)) for i in range(m)])
        delta = 5.0
        s = self.slack(X)
        for _ in range(lps):
            v, h, J, low, worst = self.contacts(X, FINE_MM, s + 3.0 * delta + 1.0)
            scale = np.concatenate([np.ones((m, 3)), np.repeat(1 / rho[:, None], 3, axis=1)], axis=1)     # variables in mm at the body's rim
            A = -(J * scale[None]).reshape(len(v), 6 * m)
            ask = np.where(h & (s >= -PLANE_TOL_MM), 0.0, 1.0)                                       # a plane asks for min(s, 0)
            rows, b = [np.hstack([A, ask[:, None]])], [v]
            lo, hi = np.full((m, 6), -delta), np.full((m, 6), delta)
            for i, (R, t, c) in enumerate(X):
                extra = self._limits(i, R, t, rho[i])
                for a_, b_ in extra:
                    row = np.zeros(6 * m + 1)
                    row[6 * i:6 * i + 6] = a_
                    rows.append(row[None]), b.append([b_])
                mv = self.movers[i]
                if mv.z_range is not None:
                    lo[i, 2], hi[i, 2] = max(-delta, mv.z_range[0] - t[2]), min(delta, mv.z_range[1] - t[2])
                    lo[i, 2], hi[i, 2] = min(lo[i, 2], 0), max(hi[i, 2], 0)
                if mv.free == "slide":
                    lo[i, 3:], hi[i, 3:] = 0, 0
            cost = np.zeros(6 * m + 1)
            cost[-1] = -1.0
            bounds = [*zip(lo.ravel(), hi.ravel()), (None, s + 50.0)]
            res = linprog(cost, A_ub=np.vstack(rows), b_ub=np.concatenate(b), bounds=bounds, method="highs")
            if res.status != 0:
                delta *= 0.5
            else:
                Y = self.move(X, res.x[:-1].reshape(m, 6) * scale)
                sy = self.slack(Y)
                gain = float(res.x[-1]) - s
                if sy > s + 1e-4:
                    delta = min(delta * (1.5 if sy - s > 0.6 * gain else 1.0), 12.0)
                    X, s = Y, sy
                else:
                    delta *= 0.4
                if gain < 0.01:
                    break
            if delta < 0.02:
                break
        return X, s

    def _limits(self, i, R, t, rho) -> list:
        b = self.movers[i]
        out = []
        if b.free == "slide":
            for e in np.linalg.svd(b.line[None])[2][1:]:                       # stay on the line
                out += [(np.r_[e, 0, 0, 0], 0.0), (np.r_[-e, 0, 0, 0], 0.0)]
            a = float((t - b.point) @ b.line)
            out += [(np.r_[b.line, 0, 0, 0], b.slide[1] - a), (np.r_[-b.line, 0, 0, 0], a - b.slide[0])]
            return out
        if b.within is not None:
            d = t - b.point
            n = float(np.linalg.norm(d))
            if n > 1e-6:
                out.append((np.r_[d / n, 0, 0, 0], max(b.within - n, 0.0)))
        for rule, normal in ((b.cone, False), (b.slab_cone, True)):
            if rule is not None:
                u, top = rule
                z = R[:, 2]
                c = float(z @ u)
                tilt = np.arccos(np.clip(c if b.signed and not normal else abs(c), -1, 1))
                ang = np.pi / 2 - tilt if normal else tilt
                tgt = z - c * u if normal else u * (1.0 if c >= 0 or b.signed else -1.0)
                ax = np.cross(z, tgt)
                n = float(np.linalg.norm(ax))
                if n > 1e-6:
                    out.append((np.r_[0, 0, 0, -ax / n / rho], max(top - ang, 0.0)))
        return out

    # ---- all of it

    def search(self, seed: int, st: Settings) -> list:
        """[(state, sampled slack)] of the refined starts, best first."""
        m = len(self.movers)
        if not m:
            return [([], np.inf)]
        rng = np.random.default_rng([136, seed])
        k = int(np.ceil(np.log2(max(st.starts, 1))))
        U = qmc.Sobol(m, scramble=True, seed=seed).random_base2(k)[:st.starts]
        found = [self.start(rng, u[:, None], st) for u in U]
        order = sorted(range(len(found)), key=lambda j: (-found[j][1], j))
        if st.more and found[order[0]][1] < 0.9:
            for j in order[:st.elite]:
                found[j] = self.throw(*found[j], rng, st, st.more)
            order.sort(key=lambda j: (-found[j][1], j))
        order = order[:st.refine]
        out = [self.raise_slack(found[j][0], st.lps) for j in order]
        out.sort(key=lambda e: -e[1])
        return out


def _cross(a, b):
    ax, ay, az, bx, by, bz = a[:, 0], a[:, 1], a[:, 2], b[:, 0], b[:, 1], b[:, 2]
    return np.stack([ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx], axis=1)


def _union(shapes, Q):
    best = grad = None
    if not shapes:
        return np.full(len(Q), FAR), np.zeros((len(Q), 3))
    for s, o in shapes:
        if best is None:
            best, grad = bd.sdf(s, Q - o)
            continue
        q = Q - o
        near = np.flatnonzero(np.einsum("ij,ij->i", q, q) < np.maximum(best + bd.reach_mm(s), 0.0) ** 2)      # elsewhere it is further than the best so far
        if len(near):
            d, g = bd.sdf(s, q[near])
            k = d < best[near]
            best[near[k]], grad[near[k]] = d[k], g[k]
    return best, grad
