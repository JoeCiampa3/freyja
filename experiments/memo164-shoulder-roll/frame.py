"""Memo 164, shared frame: the shoulder's three axes, the required poses as (q1, q2) pairs, and the flesh that covers a point in each pose.

Pitch turns about u1 (fixed to the shoulder block), roll about a2 (turns with pitch), adr-0025 D2/D3. Signs: q1 = q2 = 0 is the hanging arm.
Skin is the project's rigid-segment rule: a point is covered if it is 5 mm under the chest skin, inside the joint ball, or 5 mm under the
upper arm's skin with the arm in that pose. Real skin stretches between the two, so a bulge found here is an upper bound.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in ("experiments/dg-016-shoulder-rework/package/scripts", "experiments/memo156-shoulder-pitch", "analysis", "tools"):
    sys.path.insert(0, str(ROOT / p))

D0 = np.array([0.0, 0.0, -1.0])


def rot(axis, th):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


class Axes:
    def __init__(self, s):
        self.u1 = s.u1
        a2 = np.cross(s.u1, D0)
        self.a2 = a2 / np.linalg.norm(a2)
        self.n = np.cross(self.a2, self.u1)          # with u1 and a2: a right-handed set carried by pitch; the arm swings in the plane (u1, n)
        if self.n @ D0 < 0:
            self.n = -self.n

    def q_of(self, d):
        """(q1, q2) of a humerus direction: R(u1,q1) R(a2,q2) D0 = d, by the closed form checked in main()."""
        d = np.atleast_2d(d)
        # angle of the arm from +u1, measured in the pitch plane
        def pol(v):
            return np.arctan2(v @ self.n, v @ self.u1)
        th0 = np.arctan2(D0 @ self.n, D0 @ self.u1)
        th = np.arccos(np.clip(d @ self.u1, -1, 1))
        sgn = np.sign(np.cross(self.a2, self.u1) @ self.n)          # turning about a2 moves u1 toward sgn*n
        q2 = sgn * (th - th0)
        x, y = d @ self.n, d @ np.cross(self.u1, self.n)
        return np.arctan2(y, x), q2

    def R(self, q1, q2):
        return rot(self.u1, q1) @ rot(self.a2, q2)

    def Rp(self, q1):
        return rot(self.u1, q1)


def thin(dirs, deg):
    """A subset of directions about `deg` apart (greedy)."""
    keep, c = [], np.cos(np.radians(deg))
    K = np.zeros((0, 3))
    for d in dirs:
        if not len(K) or (K @ d).max() < c:
            K = np.vstack([K, d])
    return K


def covered(s, P, R):
    """mm of cover beyond the 5 mm shell, for points P (model frame) with the arm at R."""
    return np.maximum.reduce([s.sd_thorax(P) - s.t, s.ball(P), s.sd_arm(P, R) - s.t])


class Skin:
    """How far a point stands out past the room under the skin, for any arm pose: distance to the nearest covered point (2 mm lattice clouds of the
    chest and the arm, each 5 mm under its own skin, and the joint ball). Zero when covered."""

    def __init__(self, s):
        from scipy.spatial import cKDTree
        self.s = s
        ax = np.arange(-130.0, 130.1, 2.0)
        P = s.sjc + np.array(np.meshgrid(ax, ax, ax, indexing="ij")).reshape(3, -1).T

        def shell(v):                                            # lattice points covered by less than 4 mm: the outer layer is enough
            return P[(v >= 0) & (v < 4.0)]
        self.T = cKDTree(shell(s.sd_thorax(P) - s.t))
        self.A = cKDTree(shell(s.sd_arm(P) - s.t) - s.sjc)

    def bulge(self, P, R):
        out = np.maximum(0.0, -covered(self.s, P, R))
        i = np.where(out > 0)[0]
        if len(i):
            q = P[i]
            near = np.minimum(self.T.query(q)[0], self.A.query((q - self.s.sjc) @ np.asarray(R))[0])
            out[i] = np.minimum(np.maximum(0, -self.s.ball(q)), near)
        return out
