"""The room of a segment as distance fields on its envelope grid (body plans brief 2, section 1). Oracle frame, mm.

Two fields per kind of body, both margins that must stay at or above 0:
- `soft`, which the slack tightens: the skin less the shell, the spine column less its clearance, the cage wall less the body's clearance, the
  reserved rooms less the body's clearance;
- `hard`, which it does not: the segment's end planes, the shoulder plane, the segment's own side of the body, and the zones no hardware may enter.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

from envelope import field, occupancy, oracle, registry

WALL_DEG = 0.5            # the wall's rows are interpolated to this angle for the distance to it (about 1.3 mm at a radius of 150 mm)
NEAR_MM = 25.0
FAR = 1e3


class Cage:
    """data/skeleton/cage_wall.json: the ribcage's outer face, per row and angle, in the thorax's oracle frame."""

    def __init__(self, doc: dict):
        rows = sorted(doc["rows"], key=lambda e: e["z_mm"])
        self.z = np.array([e["z_mm"] for e in rows])
        self.c = np.array([e["centre_xy_mm"] for e in rows])
        self.r = np.array([e["r_mm"] for e in rows])
        self.region = np.array([list(e["region"]) for e in rows])
        self.codes = doc["region_codes"]
        self.n = self.r.shape[1]

    @classmethod
    def load(cls, path):
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    def _row(self, z):
        return np.searchsorted((self.z[1:] + self.z[:-1]) / 2, z)          # the nearest row

    def at(self, P) -> tuple:
        """(inside the wall?, the outer band's region letter) of points P."""
        i = self._row(P[:, 2])
        d = P[:, :2] - self.c[i]
        a = (np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 360.0) / 360.0 * self.n
        k = np.floor(a).astype(int) % self.n
        f = a - np.floor(a)
        r = self.r[i, k] * (1 - f) + self.r[i, (k + 1) % self.n] * f
        return np.hypot(d[:, 0], d[:, 1]) <= r, self.region[i, np.round(a).astype(int) % self.n]

    def points(self) -> np.ndarray:
        a = np.arange(0, 360, WALL_DEG)
        k = a / 360 * self.n
        i0, f = np.floor(k).astype(int) % self.n, k - np.floor(k)
        r = self.r[:, i0] * (1 - f) + self.r[:, (i0 + 1) % self.n] * f
        X = self.c[:, :1] + r * np.cos(np.radians(a))
        Y = self.c[:, 1:] + r * np.sin(np.radians(a))
        return np.column_stack([X.ravel(), Y.ravel(), np.repeat(self.z, len(a))])


def _trilinear(grid, o, h, P) -> tuple:
    """(value, gradient) of a cell-centred grid at points P; outside the grid the nearest value less the distance to the grid."""
    g = (P - o) / h - 0.5
    hi = np.array(grid.shape) - 1
    gc = np.clip(g, 0, hi - 1e-6)
    i = np.floor(gc).astype(np.intp)
    f = gc - i
    s1, s2 = grid.shape[1] * grid.shape[2], grid.shape[2]
    base = i[:, 0] * s1 + i[:, 1] * s2 + i[:, 2]
    F = grid.ravel()
    c000, c001, c010, c011 = F[base], F[base + 1], F[base + s2], F[base + s2 + 1]
    c100, c101, c110, c111 = F[base + s1], F[base + s1 + 1], F[base + s1 + s2], F[base + s1 + s2 + 1]
    x, y, z = f[:, 0], f[:, 1], f[:, 2]
    a00, a01, a10, a11 = c000 + (c001 - c000) * z, c010 + (c011 - c010) * z, c100 + (c101 - c100) * z, c110 + (c111 - c110) * z
    b0, b1 = a00 + (a01 - a00) * y, a10 + (a11 - a10) * y
    v = b0 + (b1 - b0) * x
    gx = b1 - b0
    gy = (a01 - a00) * (1 - x) + (a11 - a10) * x
    gz = ((c001 - c000) * (1 - y) + (c011 - c010) * y) * (1 - x) + ((c101 - c100) * (1 - y) + (c111 - c110) * y) * x
    G = np.column_stack([gx, gy, gz]) / h
    off = (g - gc) * h
    d = np.linalg.norm(off, axis=1)
    if d.any():
        m = d > 1e-9
        v = v - d
        G[m] -= off[m] / d[m][:, None]
    return v, G


def _placed(p: dict) -> tuple:
    """(oracle shape, its pose) of a piece with `at` and `axis` in the segment's frame."""
    from . import bodies as bd
    R = bd.rotation_to(p["axis"]) if "axis" in p else np.eye(3)
    return {k: p[k] for k in ("type", "half", "radius", "diameter", "length", "rpy_deg") if k in p}, (*p["at"], *bd.euler_deg(R))


class Space:
    """One segment's fields. `spine` is its reserved registry or None, `cage` a Cage or None, `planes_y` the shoulder plane's half width or None."""

    def __init__(self, seg: field.Segment, shell: float, spine: registry.Registry | None = None, cage: Cage | None = None, rib_depth: float = 0.0,
                 plane_y: float | None = None, no_hardware=("breast", "rib_cover"), regions: dict | None = None, bone_points=None):
        self.seg, self.shell, self.spine, self.cage, self.rib_depth, self.plane_y = seg, float(shell), spine, cage, float(rib_depth), plane_y
        self.o, self.h = np.asarray(seg.o, float), float(seg.h)
        self.no_hardware = no_hardware
        self.regions, self.bone = regions or {}, bone_points
        self._hold = {}
        C = [seg.centres(i) for i in range(3)]
        self.axes = C
        near = seg.sd > -15.0
        self.idx = np.flatnonzero(near.ravel())
        ii, jj, kk = np.unravel_index(self.idx, seg.sd.shape)
        self.P = np.column_stack([C[0][ii], C[1][jj], C[2][kk]])
        self.shape = seg.sd.shape
        self.inner = seg.under(shell)
        self.skin = np.asarray(self.inner.sd, np.float32)                   # the room under the skin: the regional cover where the cache has it, else the flat shell
        self._hard = {}
        self._soft = {}
        self.spine_items = []
        self.spine_sd = None
        if spine is not None:
            v = np.full(len(self.P), FAR)
            for comp in spine.placed():
                for pose in spine.poses(comp):
                    f = occupancy.shape_sdf(comp.primitive, pose)
                    self.spine_items.append((comp.name, comp, pose))
                    v = np.minimum(v, f(self.P) - comp.clearance_mm)
            self.spine_sd = self._grid(v, FAR)
        if cage is not None:
            inside, reg = cage.at(self.P)
            d = self._wall_distance(cKDTree(cage.points()))
            self.wall = np.minimum(np.asarray(seg.sd, np.float32), -15.0)     # positive inside the cage; well outside the skin, at least this far from the wall
            self.wall.ravel()[self.idx] = np.where(inside, d, -d)
            self.inside = np.zeros(self.shape, bool)
            self.inside.ravel()[self.idx] = inside
            self.region_letter = np.full(self.shape, " ")
            self.region_letter.ravel()[self.idx] = reg

    def _wall_distance(self, tree) -> np.ndarray:
        """Distance of every cell of P to the wall: exact within NEAR_MM of it, read from every other cell further off (a distance is smooth
        there, and only the pull on a body far from any fit reads it)."""
        lo = np.stack(np.meshgrid(*[c[::2] for c in self.axes], indexing="ij"), axis=-1)
        D = tree.query(lo.reshape(-1, 3))[0].reshape(lo.shape[:3])
        d = ndimage.map_coordinates(D, (self.P - [c[0] for c in self.axes]).T / (2 * self.h), order=1, mode="nearest")
        near = d < NEAR_MM + 2 * self.h
        d[near] = tree.query(self.P[near])[0]
        return d

    def _grid(self, values, outside):
        g = np.full(self.shape, outside, np.float32)
        g.ravel()[self.idx] = values
        return g

    def hard(self, region: str):
        """The hard field of a region: planes, the segment's own side, and for a region outside the cage the zones that take no hardware."""
        if region in self._hard:
            return self._hard[region]
        seg = self.seg
        if self.base(region) == "hull":
            out = np.full(self.shape, FAR, np.float32)                       # a part that straddles the segment's end answers to no plane
        else:
            zc = self.axes[2]
            out = np.minimum(seg.z_top - zc, zc - (seg.z_top - seg.length))[None, None, :] * np.ones(self.shape)
            if self.plane_y is not None:
                out = np.minimum(out, (self.plane_y - np.abs(self.axes[1]))[None, :, None])
            # the segment's own side of the body (the thigh's midplane, the arms cut away below the armpit). The planes above are exact, so the mask's
            # own end layers are carried on past them and only its sides are left to bind.
            reg = np.array(seg.region)
            k = np.flatnonzero(reg.any(axis=(0, 1)))
            reg[:, :, :k[0] + 1] = reg[:, :, k[0] + 1][:, :, None]
            reg[:, :, k[-1]:] = reg[:, :, k[-1] - 1][:, :, None]
            out = np.minimum(out, self._signed(reg | (seg.sd < 0) & ndimage.binary_dilation(reg, iterations=4)))
            for nx, ny, nz, d in (self.regions.get(region) or {}).get("planes") or []:       # a neighbour's sweep: the part stays on its own side
                X, Y, Z = np.meshgrid(*self.axes, indexing="ij", sparse=True)
                out = np.minimum(out, d - (nx * X + ny * Y + nz * Z))
            if self.cage is not None and self.base(region) != "inside-cage":
                bad = np.isin(self.region_letter, [k_ for k_, v in self.cage.codes.items() if v in self.no_hardware]) & ~self.inside & (seg.sd > 0)
                out = np.minimum(out, self._signed(~bad))
        self._hard[region] = np.asarray(out, np.float32)
        return self._hard[region]

    # ---- the regions a segment's rules add (body plans brief 3): {base, avoid: [pieces], planes: [[nx, ny, nz, d]], hold: [holders], reach_mm}

    def base(self, region: str) -> str:
        """The plain region (any, inside-cage, outside-cage, hull) a named one is made from."""
        return (self.regions.get(region) or {}).get("base", region)

    def wall_mm(self, region: str, clearance: float) -> float:
        """What a part keeps from the ribs: its own clearance, or the region's `wall_mm` (0: its mount is built into the ribs)."""
        return float((self.regions.get(region) or {}).get("wall_mm", clearance))

    def pieces(self, region: str) -> list:
        """[(name, clearance, piece, pose)] of the structure a region's parts go round."""
        return [(p.get("name", "bone"), float(p.get("clearance_mm", 5.0)), *_placed(p)) for p in (self.regions.get(region) or {}).get("avoid") or []]

    def _on_grid(self, f, fill=FAR) -> np.ndarray:
        return self._grid(f(self.P), fill)

    def holders(self, region: str) -> list:
        """[(name, distance function of points)] of what can carry a part in a region: exact, the segment's own frame."""
        out = []
        for h in (self.regions.get(region) or {}).get("hold") or []:
            if h == "ribs":
                tree, inside = self._wall_tree(), self.base(region) == "inside-cage"
                out.append((h, lambda Q, t=tree, i=inside: self._to_wall(Q, t, i)))
            elif h == "pelvis bones":
                out.append((h, lambda Q: self._bone_tree().query(Q)[0]))
            elif h == "lower rim":
                out.append((h, lambda Q: Q[:, 2] - (self.seg.z_top - self.seg.length)))
            elif h == "upper rim":
                out.append((h, lambda Q: self.seg.z_top - Q[:, 2]))
            elif isinstance(h, dict) and "spine" in h:
                f = [occupancy.shape_sdf(c.primitive, pose) for n, c, pose in self.spine_items if n in h["spine"]]
                out.append(("spine", lambda Q, f=f: np.min([g(Q) for g in f], axis=0)))
            else:
                piece, pose = _placed(h)
                out.append((h.get("name", "bone"), occupancy.shape_sdf(piece, pose)))
        return out

    def _wall_tree(self):
        if not hasattr(self, "_wt"):
            self._wt = cKDTree(self.cage.points())
        return self._wt

    def _bone_tree(self):
        if not hasattr(self, "_bt"):
            self._bt = cKDTree(self.bone)
        return self._bt

    def _to_wall(self, Q, tree, inside_cage):
        """The distance to the ribs' near face: their inner one from inside the cage, their outer one from outside."""
        d = tree.query(Q)[0]
        s = np.where(self.cage.at(Q)[0], d, -d)
        return s - self.rib_depth if inside_cage else -s

    def hold(self, region: str):
        """The grid of the distance to the nearest holder, or None where the region names none."""
        if region not in self._hold:
            hs = self.holders(region)
            v = None
            if hs:
                own = [self.wall - self.rib_depth if self.base(region) == "inside-cage" else -self.wall] if any(n == "ribs" for n, _ in hs) else []
                rest = [self._on_grid(f) for n, f in hs if n != "ribs"]
                v = np.ascontiguousarray(np.minimum.reduce(own + rest), np.float32)
            self._hold[region] = v
        return self._hold[region]

    def hold_at(self, region: str, P) -> tuple:
        return _trilinear(self.hold(region), self.o, self.h, P)

    def air(self, region: str):
        """The room a tool needs, as a margin: only the region's own structure (the bone) stops it. None where there is none."""
        key = ("air", region)
        if key not in self._soft:
            ps = self.pieces(region)
            self._soft[key] = np.ascontiguousarray(np.minimum.reduce([self._on_grid(occupancy.shape_sdf(p, pose)) for _, _, p, pose in ps]), np.float32) if ps else None
        return self._soft[key]

    def _signed(self, mask):
        """The signed distance to a mask's boundary, positive inside it (half a cell off on either side, as the distance of cell centres is)."""
        if mask.all():
            return np.full(mask.shape, FAR, np.float32)
        return np.where(mask, ndimage.distance_transform_edt(mask, sampling=self.h) - self.h / 2,
                        self.h / 2 - ndimage.distance_transform_edt(~mask, sampling=self.h)).astype(np.float32)

    def soft(self, region: str, clearance: float):
        key = (region, clearance)
        if key not in self._soft:
            out = self.skin
            if self.spine_sd is not None:
                out = np.minimum(out, self.spine_sd)
            if self.cage is not None and self.base(region) == "inside-cage":
                out = np.minimum(out, self.wall - self.rib_depth - self.wall_mm(region, clearance))
            elif self.cage is not None:
                out = np.minimum(out, -self.wall - self.wall_mm(region, clearance))
            for _, c, piece, pose in self.pieces(region):
                out = np.minimum(out, self._on_grid(occupancy.shape_sdf(piece, pose)) - max(c, clearance))
            self._soft[key] = np.ascontiguousarray(out, np.float32)
        return self._soft[key]

    def margin(self, region: str, clearance: float, P) -> tuple:
        """((soft value, gradient), (hard value, gradient)) at points P."""
        return (_trilinear(self.soft(region, clearance), self.o, self.h, P), _trilinear(self.hard(region), self.o, self.h, P))

    def wall_field(self, P) -> np.ndarray:
        """The signed distance to the ribcage wall read from the grid, positive inside the cage."""
        return _trilinear(self.wall, self.o, self.h, P)[0]

    def litres(self, mask) -> float:
        return float((mask * self.seg.zweight[None, None, :]).sum()) * self.h ** 3 / 1e6
