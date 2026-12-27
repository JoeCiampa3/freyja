"""dg-016: the right shoulder's room as one set of fields, in the thorax model frame (x anterior, y left, z up, mm, origin at the model's CJC).

Everything is read from tracked, generated repo data and the envelope cache (`fy envelope cache pull`):
- the skin: data/envelope/cache/thorax.npz and upper_arm_R.npz (signed distance, positive inside), the arm hanging at the envelope's SJC;
- the SJC, the model-to-field offset and the sternal pivots: data/shoulder/room.json (by address, never typed);
- the ribcage wall Joe chose (7 mm under the skin): data/skeleton/cage_wall.json through tools/placement/space.Cage;
- the reserved spine column: data/envelope/reserved/thorax.yaml.

The one object, `Shoulder`, answers `margin(P, bound)`: how far each point is inside the room, in mm (negative: not room). Room means
- at least t (5 mm, the shell) under the skin of the bound's body,
- at least `rib_gap` outside the ribcage wall,
- at least the spine column's own clearance from it.
Bounds follow analysis/shoulder_room.py: "T" thorax alone (a part fixed to the chest), "S" thorax or the joint ball (a part at the joint that must
clear every arm pose), "N" thorax or the hanging arm (a part that rides on the arm, checked at neutral only).
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools"))

from envelope import field, occupancy, registry  # noqa: E402
from placement.space import Cage  # noqa: E402

ROOM = "data/shoulder/room.json"
CAGE = "data/skeleton/cage_wall.json"
RESERVED = "data/envelope/reserved/thorax.yaml"
U1 = ("data/shoulder/axis_search.json", ("basins", 1, "u1"))
SHELL_T = 5.0           # frozen: decisions/0007 D4
CACHE_DIR = str(Path(tempfile.gettempdir()) / "dg016")   # a scratch copy of the sampled fields (rebuilt when absent; never tracked)
RIB_GAP = 2.0           # [design] clearance of any part to the ribcage wall's outer face; stated, not tuned


def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


class Shoulder:
    def __init__(self, root: Path = ROOT, c_mm: float = 25.0, rib_gap: float = RIB_GAP):
        root = Path(root)
        room = json.loads((root / ROOM).read_text())
        self.t = float(room["shell_t_mm"])
        assert self.t == SHELL_T
        self.sjc = np.array(room["gates"]["G-B1"]["sjc_mm"], float)
        self.off_T = np.array(room["gates"]["G-B1"]["chain"]["thorax_model_to_segment_mm"], float)
        self.R_B = float(room["ball"]["R_B_mm"])
        self.pivot = next(np.array(r["node_mm"], float) for r in room["m4"]["rows"] if r["c_mm"] == c_mm)
        d = json.loads((root / U1[0]).read_text())
        for k in U1[1]:
            d = d[k]
        self.u1 = _unit(d)
        self.uc = _unit(self.sjc - self.pivot)             # along the clavicle member, sternum to shoulder
        self.L_clav = float(np.linalg.norm(self.sjc - self.pivot))
        self.T = field.Segment.load(root / "data/envelope/cache/thorax.npz")
        self.A = field.Segment.load(root / "data/envelope/cache/upper_arm_R.npz")
        self.cage = Cage.load(root / CAGE)
        self._tree = cKDTree(self.cage.points())
        self.rib_gap = float(rib_gap)
        reg = registry.load(root / RESERVED)
        self.spine = []
        for comp in reg.placed():
            for pose in reg.poses(comp):
                self.spine.append((occupancy.shape_sdf(comp.primitive, pose), float(comp.clearance_mm)))
        self.plane_y = float(self.sjc[1])                  # the shoulder plane (the thorax's side cut)

    # --- single fields, model frame in ---
    def sd_thorax(self, P):
        L = np.atleast_2d(P) + self.off_T
        held = self.T.in_region(L) & (L[:, 2] <= self.T.z_top) & (L[:, 2] >= self.T.z_top - self.T.length)
        return np.where(held, self.T.signed_distance(L), -np.inf)

    def sd_arm(self, P, R=None):
        """The upper arm's skin distance; R is the humerus rotation about the SJC (3x3, model frame), None for the hanging arm."""
        L = np.atleast_2d(P) - self.sjc
        if R is not None:
            L = L @ np.asarray(R)                           # the point seen in the arm's frame: R^T (p - sjc)
        held = self.A.in_region(L) & (L[:, 2] <= self.A.z_top) & (L[:, 2] >= self.A.z_top - self.A.length)
        return np.where(held, self.A.signed_distance(L), -np.inf)

    def wall(self, P):
        """Signed distance to the ribcage wall's outer face, positive OUTSIDE the cage."""
        L = np.atleast_2d(P) + self.off_T
        inside, _ = self.cage.at(L)
        d = self._tree.query(L)[0]
        zlo, zhi = self.cage.z.min(), self.cage.z.max()
        out_z = (L[:, 2] > zhi) | (L[:, 2] < zlo)           # above the first rib there is no wall row: distance to the wall's top ring
        return np.where(inside & ~out_z, -d, d)

    def spine_sd(self, P):
        L = np.atleast_2d(P) + self.off_T
        v = np.full(len(L), 1e3)
        for f, clr in self.spine:
            v = np.minimum(v, f(L) - clr)
        return v

    def ball(self, P):
        return self.R_B - np.linalg.norm(np.atleast_2d(P) - self.sjc, axis=1)

    # --- the room ---
    def margin(self, P, bound: str = "T", R=None, skin_only: bool = False):
        P = np.atleast_2d(np.asarray(P, float))
        e = self.sd_thorax(P) - self.t
        if bound == "S":
            e = np.maximum(e, self.ball(P))
        elif bound == "N":
            e = np.maximum(e, self.sd_arm(P, R) - self.t)
            e = np.maximum(e, self.ball(P))
        elif bound != "T":
            raise ValueError(bound)
        if skin_only:
            return e
        e = np.minimum(e, self.wall(P) - self.rib_gap)
        return np.minimum(e, self.spine_sd(P))

    def frame(self, w):
        """Two unit vectors perpendicular to w."""
        w = _unit(w)
        a = np.cross(w, [0.0, 0.0, 1.0])
        if np.linalg.norm(a) < 1e-6:
            a = np.cross(w, [1.0, 0.0, 0.0])
        a = _unit(a)
        return a, np.cross(w, a)

    def cylinder_points(self, centre, axis, radius, length, step=3.0):
        """Sample points on and in a cylinder (centre at mid length)."""
        w = _unit(axis)
        a, b = self.frame(w)
        ss = np.linspace(-length / 2, length / 2, max(2, int(np.ceil(length / step)) + 1))
        pts = []
        for r in np.unique(np.concatenate([[radius], np.arange(0, radius, step * 2)])):
            n = max(1, int(np.ceil(2 * np.pi * r / step)))
            th = np.linspace(0, 2 * np.pi, n, endpoint=False)
            ring = r * (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b)
            for s in (ss if r == radius else (ss[0], ss[-1])):
                pts.append(centre + s * w + ring)
        return np.vstack(pts)

    def cylinder_margin(self, centre, axis, radius, length, bound="T", clearance=0.0, R=None):
        return float(self.margin(self.cylinder_points(np.asarray(centre, float), axis, radius, length), bound, R).min() - clearance)


class Grid:
    """The fields sampled once on a 2 mm lattice round the right shoulder, for fast repeated queries (trilinear). Values outside the box are -1e3."""

    BOX_LO = np.array([-125.0, -70.0, -190.0])      # relative to the SJC: x back, y outward (to her right is -y, so this is +70 medial ... see below)
    BOX_HI = np.array([115.0, 215.0, 105.0])
    H = 2.0

    def __init__(self, s: Shoulder):
        from scipy import ndimage
        self._nd = ndimage
        self.s = s
        self.o = s.sjc + self.BOX_LO                 # y runs from 70 mm lateral of the SJC (y = sjc_y - 70) to 215 mm medial of it
        n = np.floor((self.BOX_HI - self.BOX_LO) / self.H).astype(int) + 1
        self.axes = [self.o[i] + self.H * np.arange(n[i]) for i in range(3)]
        X, Y, Z = np.meshgrid(*self.axes, indexing="ij")
        P = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
        self.shape = X.shape
        self.P = P
        cache = Path(CACHE_DIR) / "dg016_grid.npz"
        if cache.exists():
            z = np.load(cache)
            if tuple(z["shape"]) == self.shape and np.allclose(z["o"], self.o):
                self.f = {k: z[k] for k in ("thorax", "arm", "wall", "spine", "ball")}
                return
        f = {"thorax": s.sd_thorax(P) - s.t, "arm": s.sd_arm(P) - s.t, "wall": s.wall(P), "spine": s.spine_sd(P), "ball": s.ball(P)}
        self.f = {k: np.where(np.isfinite(v), v, -1e3).reshape(self.shape).astype(np.float32) for k, v in f.items()}
        cache.parent.mkdir(parents=True, exist_ok=True)
        np.savez(cache, shape=np.array(self.shape), o=self.o, **self.f)

    def field(self, bound="T", rib_gap=None, cage=True):
        g = self.s.rib_gap if rib_gap is None else rib_gap
        e = self.f["thorax"]
        if bound in ("S", "N"):
            e = np.maximum(e, self.f["ball"])
        if bound == "N":
            e = np.maximum(e, self.f["arm"])
        if cage:
            e = np.minimum(e, self.f["wall"] - g)
        return np.minimum(e, self.f["spine"])

    def sample(self, F, P):
        idx = ((np.atleast_2d(P) - self.o) / self.H).T
        return self._nd.map_coordinates(F, idx, order=1, mode="constant", cval=-1e3)


if __name__ == "__main__":
    s = Shoulder()
    print("SJC", s.sjc.round(2), "pivot", s.pivot.round(2), "u1", s.u1.round(4), "uc", s.uc.round(4), "L_clav", round(s.L_clav, 1))
    print("angle clavicle to u1 (deg)", round(float(np.degrees(np.arccos(abs(s.uc @ s.u1)))), 2))
    print("margin at SJC  T/S/N", [round(float(s.margin(s.sjc, b)[0]), 2) for b in "TSN"])
