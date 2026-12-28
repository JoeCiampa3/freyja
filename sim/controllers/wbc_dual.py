"""
wbc_dual: a small dense quadratic program solved exactly by a dual active-set method, for the whole-body QP of wbc_qp.py.

    min 1/2 x'Hx + g'x   subject to   l <= A x <= u   (l == u: an equality; H positive definite)

Goldfarb and Idnani's method (Mathematical Programming 27, 1983), with the equalities taken out first:

  1. H = L L', y = L'x: the cost is the distance of y to y0 = -L^-1 g, and row a_i of A becomes b_i = L^-1 a_i.
  2. A QR factorisation of the equality rows' b leaves z, the part of y that they do not fix, and the other rows on z, each scaled to
     length one. This keeps the accuracy where a row nearly follows from the equalities.
  3. The answer is known from which rows are active and their multipliers. The method starts from the rows that were active in the last
     answer (after dropping those whose multiplier has the wrong sign) and adds the most violated row, one at a time, until none is
     violated. From one control step to the next mostly nothing changes, and the first guess is the answer.

Each row gives way a little under load (SOFT times its multiplier, in the scaled units). It changes no answer to speak of where the rows
can all be met, and where they cannot (a few control steps of a fast walk) the answer is the compromise that breaks them least instead of
none. The caller judges how far the rows may be broken (WholeBodyQP.solve).
"""
from __future__ import annotations

import math

import numpy as np
from scipy.linalg import lapack
from scipy.linalg.blas import dger, dtrsm

SOFT = 1.0e-10                                                      # give of a scaled row per unit of its multiplier
TOL = 1.0e-8                                                        # a scaled row counts as met
FLAT = 1.0e-14                                                      # a row with less than this of its own follows from the active ones
QUICK_TOL = 1.0e-9                                                  # the same for the first guess, in the row's own units
MAX_ITER = 300


class _Failed(Exception):
    pass


def _spd(K) -> np.ndarray:
    c, info = lapack.dpotrf(K, lower=1, clean=0)
    if info:
        raise _Failed("the active rows depend on each other")
    return c


class _Rows:
    """The inequality rows on z: their Gram matrix G, their values s0 without any multiplier, and their bounds. A set of active rows is
    (w, a): row numbers and sides (+1 at the upper bound, -1 at the lower)."""

    def __init__(self, G, s0, lo, up):
        self.G, self.s0, self.lo, self.up = G, s0, lo, up

    def multipliers(self, w, a) -> tuple:
        """The multipliers (positive: pushing) that hold the active rows on their bounds, and the factor they came from."""
        if not len(w):
            return np.zeros(0), None
        c = _spd(self.G[w[:, None], w])
        return a * lapack.dpotrs(c, self.s0[w] - np.where(a > 0, self.up[w], self.lo[w]), lower=1)[0], c

    def values(self, w, a, lam) -> np.ndarray:
        return self.s0 - self.G[:, w] @ (a * lam) if len(w) else self.s0.copy()

    def broken(self, s, active) -> tuple:
        """The most violated row, by how much and on which side."""
        over, under = s - self.up, self.lo - s
        v = np.maximum(over, under)
        v[active] = -1.0
        p = int(v.argmax()) if len(v) else -1
        return p, float(v[p]) if p >= 0 else 0.0, 1.0 if p >= 0 and over[p] >= under[p] else -1.0

    def tableau(self, w, c) -> np.ndarray:
        """G swept on the active rows: column p says what a unit of row p's multiplier does to the active rows' multipliers and to the
        other rows' values. From then on a row joins or leaves by one rank-one step (_sweep)."""
        if not len(w):
            return self.G.copy(order="F")
        X = lapack.dpotrs(c, self.G[w], lower=1)[0]
        T = np.asfortranarray(self.G - self.G[:, w] @ X)
        T[w] = X
        T[:, w] = X.T
        T[w[:, None], w] = -lapack.dpotrs(c, np.eye(len(w)), lower=1)[0]
        return T


def _sweep(T, p, sign):
    """Row p joins the active rows (sign +1) or leaves them (-1)."""
    d, col = T[p, p], T[:, p].copy()
    dger(-1.0 / d, col, col, a=T, overwrite_a=1)                    # in place: T is in Fortran order
    T[:, p] = T[p] = col * (sign / d)
    T[p, p] = -1.0 / d


def _add_rows(rows, w, a, lam, s, c, it) -> tuple:
    """Goldfarb and Idnani's loop from the active rows w and their multipliers lam: the most violated row pulls harder until it is met,
    rows whose multiplier falls to zero on the way leave. -> (w, a, active sets tried)."""
    m = len(s)
    T, side, pull, on = rows.tableau(w, c), np.zeros(m), np.zeros(m), np.zeros(m, dtype=bool)
    side[w], pull[w], on[w] = a, lam, True
    while True:
        p, by, at = rows.broken(s, on)
        if by <= TOL:
            w = np.flatnonzero(on)
            return w, side[w], it
        bound = rows.up[p] if at > 0 else rows.lo[p]
        while True:
            it += 1
            if it > MAX_ITER:
                raise _Failed("maximum iterations reached")
            col = T[:, p] * at
            rate = col * side                                       # how fast each active row's multiplier falls (side 0: not active)
            q = np.where(rate > 1e-11, pull, np.inf) / np.maximum(rate, 1e-11)
            j = int(q.argmin())
            own, lets_go = float(T[p, p]), float(q[j])
            full = at * float(s[p] - bound) / own if own > FLAT else math.inf
            step = min(full, lets_go)
            if step == math.inf:
                raise _Failed("primal infeasible")
            pull -= step * rate
            pull[p] += step
            s -= step * col                                         # an active row's own value is set when it leaves
            if full <= lets_go:
                np.maximum(pull, 0.0, out=pull)
                on[p], side[p] = True, at
                _sweep(T, p, 1.0)
                break
            s[j] = rows.up[j] if side[j] > 0 else rows.lo[j]
            on[j], side[j], pull[j] = False, 0.0, 0.0
            _sweep(T, j, -1.0)


def solve(H, g, A, l, u, start=()) -> dict:                         # noqa: E741
    """start: [(row, side)], a guess at the active inequalities (side +1: at u, -1: at l). -> {"x" (None without an answer),
    "active": [(row, side)], "iter": active sets tried, "status"}."""
    try:
        return _solve(np.asarray(H, float), np.asarray(g, float), np.asarray(A, float), np.asarray(l, float), np.asarray(u, float), start)
    except _Failed as e:
        return {"x": None, "active": [], "iter": 0, "status": str(e)}


class _Problem:
    """The problem in the metric of its cost, the equalities taken out (steps 1 and 2 of the module docstring)."""

    def __init__(self, H, g, A, l, u):                              # noqa: E741
        self.L, info = lapack.dpotrf(H.T, lower=1, clean=0)
        if info:
            raise _Failed("the cost is not convex")
        self.A, self.l, self.u = A, l, u
        self.y0 = -lapack.dtrtrs(self.L, g, lower=1)[0]
        eq = l == u
        self.free, ie = np.flatnonzero(~eq), np.flatnonzero(eq)
        self.ne = len(ie)
        if self.ne:
            self.qr, self.tq, _, _ = lapack.dgeqrf(dtrsm(1.0, self.L, A[ie].T, lower=1))
            d = np.abs(self.qr.diagonal())
            if self.ne > len(g) or d.min() < 1e-9 * d.max():
                raise _Failed("the equalities depend on each other")
            self.e = lapack.dtrtrs(self.qr[:self.ne], l[ie], trans=1)[0]
        self.z0 = self._turn(self.y0[:, None], "T")[self.ne:, 0]

    def _turn(self, M, trans) -> np.ndarray:
        if not self.ne or not M.shape[1]:
            return M
        return lapack.dormqr("L", trans, self.qr, self.tq, np.asfortranarray(M), 64 * max(M.shape[1], 1))[0]

    def rows(self, i) -> tuple:
        """Rows i on z, scaled to length one: (C (n, len(kept)), lower and upper bounds, the rows kept). Left out: a row that follows from
        the equalities, which leaves nothing to choose."""
        M = self._turn(dtrsm(1.0, self.L, self.A[i].T, lower=1), "T")
        C = M[self.ne:]
        d = np.sqrt(np.einsum("ij,ij->j", C, C))
        lo, up = self.l[i], self.u[i]
        if self.ne:
            off = self.e @ M[:self.ne]
            lo, up = lo - off, up - off
        own = d > 1e-10
        if not own.all():
            C, d, lo, up, i = C[:, own], d[own], lo[own], up[own], i[own]
        return C / d, lo / d, up / d, i

    def x(self, C, w, a, lam) -> np.ndarray:
        z = self.z0 - C[:, w] @ (a * lam) if len(lam) else self.z0
        y = self._turn(np.concatenate((self.e, z))[:, None], "N")[:, 0] if self.ne else z
        return lapack.dtrtrs(self.L, y, lower=1, trans=1)[0]


def _held(rows, w, a) -> tuple:
    """The active rows (w, a) less those that hold where they should let go, with their multipliers and factor; the sets tried."""
    n = 0
    while True:
        n += 1
        try:
            lam, c = rows.multipliers(w, a)
        except _Failed:                                             # they depend on each other now: start from none
            w, a = w[:0], a[:0]
            continue
        if not len(lam) or lam.min() >= 0.0:
            return w, a, lam, c, n
        w, a = w[lam >= 0.0], a[lam >= 0.0]


def _solve(H, g, A, l, u, start) -> dict:                           # noqa: E741
    q = _Problem(H, g, A, l, u)
    out = lambda C, i, w, a, lam, n: {"x": q.x(C, w, a, lam), "active": list(zip(i[w].tolist(), a.tolist())),   # noqa: E731
                                      "iter": n, "status": "solved"}
    # the guess by itself first, with only its rows worked out: from one control step to the next it is mostly the answer
    side = {r: s for r, s in start if l[r] != u[r] and np.isfinite(u[r] if s > 0 else l[r])}
    i = np.array(sorted(side), dtype=int)
    C, lo, up, i = q.rows(i)
    w, a, lam, _, it = _held(_Rows(_gram(C), C.T @ q.z0, lo, up), np.arange(len(i)), np.array([side[r] for r in i.tolist()], dtype=float))
    ans = out(C, i, w, a, lam, it)
    v = A @ ans["x"]
    v = np.maximum(v - u, l - v)
    v[i[w]] = 0.0                                                   # these give way a little (SOFT)
    v[l == u] = 0.0
    if v.max(initial=0.0) <= QUICK_TOL:
        return ans
    # not the answer: every row
    side = dict(ans["active"])
    C, lo, up, i = q.rows(q.free)
    rows = _Rows(_gram(C), C.T @ q.z0, lo, up)
    w = np.flatnonzero(np.isin(i, list(side)))
    a = np.array([side[r] for r in i[w].tolist()], dtype=float)
    while it < MAX_ITER:
        w, a, lam, c, n = _held(rows, w, a)
        it += n
        s = rows.values(w, a, lam)
        if rows.broken(s, w)[1] <= TOL:
            return out(C, i, w, a, lam, it)
        w, a, it = _add_rows(rows, w, a, lam, s, c, it)             # and once more round, exactly
    raise _Failed("maximum iterations reached")


def _gram(C) -> np.ndarray:
    G = C.T @ C
    G[np.diag_indices(len(G))] += SOFT
    return G
