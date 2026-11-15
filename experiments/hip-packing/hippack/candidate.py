"""A candidate: parts (oracle primitives) on the levels of a three-joint hip chain, the pairs joined by design, and the scalar limits its families author.

Frames. Every part is stored in the pelvis model body frame (origin at the lumbosacral joint, x anterior, y left, z up) at the neutral pose (all hip angles 0). A part's
`level` says which link of the physical chain carries it: 0 the pelvis, 3 the thigh, 1 and 2 the links between the first and second, second and third joints. All three
physical axes pass through the hip joint centre (HJC); a level's pose at a sweep sample is a rotation about the HJC (`kinematics.Chain.R[level]`).

A part's shape is an oracle shape dict without `offset` or `rpy_deg` (centred, axis along local z); its placement is (R, t): p_pelvis = R p_local + t.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.spatial.transform import Rotation

from tools.envelope import occupancy

ROLES = ("actuator", "housing", "shaft", "drum", "capstan", "idler", "cable", "member", "spine", "test")


def rot_z_to(u) -> np.ndarray:
    """The rotation taking +z to the unit vector u (the smallest one; a half turn about x when u is -z)."""
    u = np.asarray(u, float)
    u = u / np.linalg.norm(u)
    z = np.array([0.0, 0.0, 1.0])
    v = np.cross(z, u)
    s, c = np.linalg.norm(v), float(z @ u)
    if s < 1e-12:
        return np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K * ((1 - c) / s ** 2)


def segment_part(name, level, a, b, radius, clearance_mm, role, **kw) -> "Part":
    """A capsule from point a to point b (pelvis frame, neutral): members and free cable spans."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.linalg.norm(b - a))
    R = rot_z_to(b - a) if L > 1e-9 else np.eye(3)
    return Part(name=name, level=level, shape={"type": "capsule", "radius": float(radius), "length": max(L, 1e-6)}, R=R, t=(a + b) / 2, clearance_mm=clearance_mm, role=role, **kw)


@dataclass
class Part:
    name: str
    level: int
    shape: dict
    R: np.ndarray
    t: np.ndarray
    clearance_mm: float = 2.0
    role: str = "test"
    wall_mm: float | None = None
    mass_kg: float = 0.0
    note: str = ""
    kind: str = "rigid"            # rigid | flexible (cables: checked as capsules, written to a registry as kind: flexible)

    def __post_init__(self):
        self.R = np.asarray(self.R, float)
        self.t = np.asarray(self.t, float)
        if self.role not in ROLES:
            raise ValueError(f"{self.name}: role {self.role!r}")

    @property
    def radius_bound(self) -> float:
        s = self.shape
        if s["type"] == "box":
            return float(np.linalg.norm(s["half"]))
        r = float(s["radius"]) if "radius" in s else float(s["diameter"]) / 2
        return float(np.hypot(r, s["length"] / 2)) if s["type"] == "cylinder" else r + s["length"] / 2

    def oracle_shape(self, origin=(0.0, 0.0, 0.0)) -> dict:
        """The oracle shape dict with the placement baked in (`rpy_deg` then `offset`), in a frame whose origin sits at `origin` in the pelvis frame."""
        d = {k: v for k, v in self.shape.items()}
        d["name"] = self.name
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")              # at ry = +-90 the split between rx and rz is arbitrary; the rotation is not (as foreign.pose_row)
            d["rpy_deg"] = [float(x) for x in Rotation.from_matrix(self.R).as_euler("xyz", degrees=True)]
        d["offset"] = [float(x) for x in self.t - np.asarray(origin, float)]
        return d

    def sdf_local(self):
        return occupancy.shape_sdf({k: v for k, v in self.shape.items()})


@dataclass
class Limit:
    """A scalar constraint a family authors: violation = max(0, minimum - value) * scale_mm (mm). `term` is the score term it belongs to."""
    term: str
    name: str
    value: float
    minimum: float
    scale_mm: float
    source: str = ""

    @property
    def violation(self) -> float:
        return max(0.0, self.minimum - self.value) * self.scale_mm


@dataclass
class Candidate:
    parts: list
    axes: np.ndarray                                   # (3, 3): rows are the physical joint axes at neutral, pelvis frame, in chain order
    joins: set = field(default_factory=set)           # frozenset({name, name}): pairs joined by design (bolted, coaxial on a bearing): exempt from interference
    limits: list = field(default_factory=list)        # Limit
    coupling: np.ndarray | None = None                # E (3, 3): physical joint rates p' = E^-1 C theta'; None when every drive is decoupled
    actuators: list = field(default_factory=list)     # per drive: {name, catalog, peak_nm, ratio, joint (0-based physical), coupled_to}
    family: str = ""
    params: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)

    def part(self, name):
        return next(p for p in self.parts if p.name == name)

    def joined(self, a, b) -> bool:
        return frozenset((a, b)) in self.joins

    def join(self, a, b):
        self.joins.add(frozenset((a, b)))


# ---- surface samples at a chosen spacing (the oracle's own sampler is fixed at 1 mm) -----------------------------------------------------------------------------

def _ring(r, z, s):
    n = max(8, int(np.ceil(2 * np.pi * r / s)))
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.column_stack([r * np.cos(a), r * np.sin(a), np.full(n, z)])


def _disc(r, z, s):
    pts = [np.array([[0.0, 0.0, z]])]
    for rr in np.arange(s, r + 1e-9, s):
        pts.append(_ring(rr, z, s))
    pts.append(_ring(r, z, s))
    return np.vstack(pts)


def sample_local(shape: dict, s: float) -> np.ndarray:
    """Surface points of a centred shape at spacing s: the oracle's construction (`oracle.sample_shape`) with s in place of its 1 mm. Every surface point lies within
    `cover(s)` of a sample."""
    kind = shape["type"]
    if kind in ("cylinder", "capsule"):
        r = float(shape["radius"]) if "radius" in shape else float(shape["diameter"]) / 2
        half = float(shape["length"]) / 2
        zs = np.linspace(-half, half, max(2, int(np.ceil(2 * half / s)) + 1))
        parts = [np.vstack([_ring(r, z, s) for z in zs])]
        if kind == "cylinder":
            parts += [_disc(r, -half, s), _disc(r, half, s)]
        else:
            for sign in (-1, 1):
                for ang in np.linspace(0, np.pi / 2, max(2, int(np.ceil(np.pi / 2 * r / s)) + 1))[1:]:
                    rr, dz = r * np.cos(ang), r * np.sin(ang)
                    parts.append(_ring(rr, sign * (half + dz), s) if rr > 1e-9 else np.array([[0.0, 0.0, sign * (half + dz)]]))
        return np.vstack(parts)
    hx, hy, hz = (float(x) for x in shape["half"])
    gx, gy, gz = (np.linspace(-h, h, max(2, int(np.ceil(2 * h / s)) + 1)) for h in (hx, hy, hz))
    faces = []
    for sg in (-1, 1):
        X, Y = np.meshgrid(gx, gy, indexing="ij"); faces.append(np.column_stack([X.ravel(), Y.ravel(), np.full(X.size, sg * hz)]))
        X, Z = np.meshgrid(gx, gz, indexing="ij"); faces.append(np.column_stack([X.ravel(), np.full(X.size, sg * hy), Z.ravel()]))
        Y, Z = np.meshgrid(gy, gz, indexing="ij"); faces.append(np.column_stack([np.full(Y.size, sg * hx), Y.ravel(), Z.ravel()]))
    return np.vstack(faces)


def cover(s: float) -> float:
    """The largest distance from a surface point to its nearest sample at spacing s: half a cell diagonal (arc and axial spacing both at most s)."""
    return s / np.sqrt(2.0) + 1e-6
