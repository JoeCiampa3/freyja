"""Rigid-plus-scale registration of one bone onto another (memo 112c): how a second-source bone, the NIH female pelvis, is turned into
BodyParts3D's frame before it is fitted. Its file comes in an arbitrary orientation, so no axis is assumed: both clouds are put on their
principal axes, each of the 24 proper axis-aligned turns between those frames starts a trimmed similarity ICP (matched both ways), and the start with the
smallest residual wins. Once it sits in BodyParts3D's frame, BodyParts3D's landmarks (the hip socket centres, the L5/S1 disc) carry over
to it as starting points, refined on its own surface.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass

import numpy as np
from scipy.spatial import cKDTree

TRIM = 0.9               # each ICP step fits the closest 90 % of pairs: the two bones are different people and need not overlap everywhere


def similarity(A, B):
    """Least-squares (R, s, t) with B ~ s A R^T + t (Umeyama 1991)."""
    ma, mb = A.mean(0), B.mean(0)
    a, b = A - ma, B - mb
    U, S, Vt = np.linalg.svd(b.T @ a / len(A))
    D = np.eye(3)
    D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt
    s = float(np.trace(np.diag(S) @ D) / (a ** 2).sum(1).mean())
    return R, s, mb - s * ma @ R.T


@dataclass
class Fit:
    R: np.ndarray
    scale: float
    t: np.ndarray
    rms: float
    start_rms: tuple = ()        # every start's residual on the sample, smallest first: how clear the winner was

    def apply(self, v):
        return self.scale * np.asarray(v, float) @ self.R.T + self.t


def axis_turns():
    """The 24 proper rotations that map coordinate axes onto coordinate axes."""
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            M = np.zeros((3, 3))
            M[range(3), perm] = signs
            if np.linalg.det(M) > 0:
                out.append(M)
    return out


def _pca(P):
    c = P.mean(0)
    w, E = np.linalg.eigh(np.cov((P - c).T))
    E = E[:, ::-1]
    if np.linalg.det(E) < 0:
        E[:, 2] *= -1
    return c, E, np.sqrt(w[::-1])


def icp(moving, tree, fixed, R, s, t, iters=60, trim=TRIM, tol=1e-7):
    """Trimmed similarity ICP matched both ways: each moving point to its nearest fixed point and each fixed point to its nearest moving
    point. One-way matching lets the scale collapse (the moving surface shrinks onto one patch of the fixed: 0.17 on the NIH pelvis); the
    backward pairs pull it out to cover the whole fixed surface."""
    def pairs(R, s, t):
        X = s * moving @ R.T + t
        d, j = tree.query(X)
        e, i = cKDTree(X).query(fixed)
        kf, kb = d <= np.quantile(d, trim), e <= np.quantile(e, trim)
        rms = float(np.sqrt((np.r_[d[kf], e[kb]] ** 2).mean()))
        return np.r_[moving[kf], moving[i[kb]]], np.r_[fixed[j[kf]], fixed[kb]], rms

    prev = np.inf
    for _ in range(iters):
        A, B, rms = pairs(R, s, t)
        R, s, t = similarity(A, B)
        if abs(prev - rms) < tol * max(rms, 1e-9):
            break
        prev = rms
    return R, s, t, pairs(R, s, t)[2]


def align(moving, fixed, n=4000, seed=0):
    """The similarity taking `moving` onto `fixed`, from the best of the 24 axis-aligned starts (module docstring)."""
    rng = np.random.default_rng(seed)
    m = moving[rng.choice(len(moving), min(n, len(moving)), replace=False)]
    f = fixed[rng.choice(len(fixed), min(n, len(fixed)), replace=False)]
    cm, Em, sm = _pca(m)
    cf, Ef, sf = _pca(f)
    s0 = float(np.sqrt((sf ** 2).sum() / (sm ** 2).sum()))
    tree = cKDTree(f)
    best, starts = None, []
    for P in axis_turns():
        R0 = Ef @ P @ Em.T
        R, s, t, rms = icp(m, tree, f, R0, s0, cf - s0 * cm @ R0.T)
        starts.append(rms)
        if best is None or rms < best.rms:
            best = Fit(R, s, t, rms)
    R, s, t, rms = icp(moving, cKDTree(fixed), fixed, best.R, best.scale, best.t)       # polish on every point
    return Fit(R, s, t, rms, tuple(sorted(starts)))


def transfer(point, src, dst, window):
    """Carry a landmark from one bone's surface to another's already registered near it: the `src` points within `window` mm of the point
    are matched (similarity ICP from no change) onto the `dst` points within window + 10 mm, and the point moves with them. A local match,
    so a shape difference elsewhere on the bone does not pull it."""
    point = np.asarray(point, float)
    A = src[np.linalg.norm(src - point, axis=1) < window]
    B = dst[np.linalg.norm(dst - point, axis=1) < window + 10.0]
    R, s, t, _ = icp(A, cKDTree(B), B, np.eye(3), 1.0, np.zeros(3))
    return s * point @ R.T + t
