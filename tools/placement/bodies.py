"""Rigid bodies for the placement search (body plans brief 2, sections 1 and 2).

A body is one or more oracle shapes (cylinder, capsule, box) rigid with each other, posed by a rotation R and a translation t in the segment's
oracle frame, mm. A shape may be turned in its body (`rpy_deg`, as the oracle's).
A mirrored body is the master's image in the plane y = 0 and has no pose of its own. `free` says what the pose rule leaves:
"six" (all six degrees of freedom), "slide" (along one line) or "none".
"""
from __future__ import annotations

from dataclasses import dataclass, field as dc_field
from functools import lru_cache

import numpy as np

from envelope import oracle

EYE = np.eye(3)
MIRROR = np.array([1.0, -1.0, 1.0])


def rotation(w) -> np.ndarray:
    """The rotation matrix of a rotation vector (rad)."""
    a = float(np.linalg.norm(w))
    if a < 1e-12:
        return np.eye(3)
    k = np.asarray(w, float) / a
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def rotation_to(u) -> np.ndarray:
    """The least rotation that takes z to the unit vector u."""
    u = np.asarray(u, float) / np.linalg.norm(u)
    v = np.array([-u[1], u[0], 0.0])                       # z cross u
    s, c = float(np.linalg.norm(v)), float(u[2])
    if s < 1e-12:
        return np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    return rotation(v / s * np.arctan2(s, c))


def euler_deg(R) -> list:
    """The oracle's rx, ry, rz (extrinsic x, y, z, degrees) of a rotation matrix."""
    from scipy.spatial.transform import Rotation
    return [float(x) for x in Rotation.from_matrix(R).as_euler("xyz", degrees=True)]


def volume_mm3(shape: dict) -> float:
    if shape["type"] == "box":
        return float(8 * np.prod(shape["half"]))
    r, L = radius(shape), float(shape["length"])
    return float(np.pi * r * r * L + (4 / 3 * np.pi * r ** 3 if shape["type"] == "capsule" else 0.0))


def radius(shape: dict) -> float:
    return float(shape["radius"]) if "radius" in shape else float(shape["diameter"]) / 2


def ball_mm(shape: dict) -> float:
    """The radius of the largest ball inside a shape."""
    if shape["type"] == "box":
        return float(min(shape["half"]))
    return radius(shape) if shape["type"] == "capsule" else min(radius(shape), float(shape["length"]) / 2)


def reach_mm(shape: dict) -> float:
    """The radius of the ball about the shape's own centre that holds it."""
    if shape["type"] == "box":
        return float(np.linalg.norm(shape["half"]))
    h, r = float(shape["length"]) / 2, radius(shape)
    return h + r if shape["type"] == "capsule" else float(np.hypot(h, r))


def _turn(shape: dict):
    """The rotation of a turned shape in its body, or None."""
    rpy = shape.get("rpy_deg", ())
    return _matrix(tuple(rpy)) if any(rpy) else None


@lru_cache(maxsize=None)
def _matrix(rpy: tuple) -> np.ndarray:
    from scipy.spatial.transform import Rotation
    R = Rotation.from_euler("xyz", rpy, degrees=True).as_matrix()
    R.flags.writeable = False
    return R


def _spread(lo, hi, step):
    return np.linspace(lo, hi, max(2, int(np.ceil((hi - lo) / step)) + 1))


def samples(shape: dict, step: float) -> np.ndarray:
    """Surface points of a shape about `step` mm apart, its edges and corners always among them (the search's samples; the verification uses the
    oracle's 1 mm ones). About the shape's own centre, along the body's axes."""
    if (R := _turn(shape)) is not None:
        return samples({k: v for k, v in shape.items() if k != "rpy_deg"}, step) @ R.T
    if shape["type"] == "box":
        h = np.asarray(shape["half"], float)
        G = np.stack(np.meshgrid(*[_spread(-x, x, step) for x in h], indexing="ij"), axis=-1).reshape(-1, 3)
        return G[(np.abs(np.abs(G) - h) < 1e-9).any(axis=1)]
    r, half = radius(shape), float(shape["length"]) / 2
    ring = lambda rr, z: np.column_stack([rr * np.cos(a := np.linspace(0, 2 * np.pi, max(6, int(np.ceil(2 * np.pi * rr / step))), endpoint=False)),
                                          rr * np.sin(a), np.full(len(a), z)])
    parts = [ring(r, z) for z in (_spread(-half, half, step) if half > 0 else [0.0])]
    if shape["type"] == "cylinder":
        parts += [ring(rr, z) for z in (-half, half) for rr in np.arange(r - step, step / 2, -step)] + [np.array([[0, 0, -half], [0, 0, half]])]
    else:
        for e in np.linspace(0, np.pi / 2, max(2, int(np.ceil(np.pi / 2 * r / step))) + 1)[1:]:
            for s in (-1, 1):
                z = s * (half + r * np.sin(e))
                parts.append(ring(r * np.cos(e), z) if r * np.cos(e) > 1e-6 else np.array([[0.0, 0.0, z]]))
    return np.vstack(parts)


def core(shape: dict, step: float) -> np.ndarray:
    """The points of a shape furthest from its outside, about `step` apart: a box's middle sheet, a cylinder's axis or middle disc, a capsule's axis.
    Its outside alone reads two parts about one centre as barely touching; with these the deepest point of either inside the other counts."""
    if (R := _turn(shape)) is not None:
        return core({k: v for k, v in shape.items() if k != "rpy_deg"}, step) @ R.T
    line = lambda x: np.linspace(-x, x, 2 * int(np.ceil(x / step)) + 1) if x > 1e-9 else np.zeros(1)       # its centre always among them
    if shape["type"] == "box":
        h = np.asarray(shape["half"], float)
        return np.stack(np.meshgrid(*[line(x - h.min()) for x in h], indexing="ij"), axis=-1).reshape(-1, 3)
    r, half = radius(shape), float(shape["length"]) / 2
    if shape["type"] == "capsule" or half >= r:
        z = line(half if shape["type"] == "capsule" else half - r)
        return np.column_stack([np.zeros((len(z), 2)), z])
    out = [np.zeros((1, 3))]
    for rr in np.arange(r - half, step / 4, -step):
        a = np.linspace(0, 2 * np.pi, max(6, int(np.ceil(2 * np.pi * rr / step))), endpoint=False)
        out.append(np.column_stack([rr * np.cos(a), rr * np.sin(a), np.zeros(len(a))]))
    return np.vstack(out)


def sdf(shape: dict, Q) -> tuple:
    """(signed distance, outward unit gradient) of points Q about the shape's own centre, along the body's axes."""
    if (R := _turn(shape)) is not None:
        d, g = sdf({k: v for k, v in shape.items() if k != "rpy_deg"}, Q @ R)
        return d, g @ R.T
    if shape["type"] == "box":
        h = np.asarray(shape["half"], float)
        d = np.abs(Q) - h
        out = np.maximum(d, 0.0)
        n_out = np.sqrt((out * out).sum(1))
        k = d.argmax(1)
        inner = d[np.arange(len(Q)), k]
        sgn = np.where(Q < 0, -1.0, 1.0)
        G = np.where(n_out[:, None] > 1e-9, out / np.maximum(n_out, 1e-9)[:, None], EYE[k]) * sgn
        return np.where(n_out > 1e-9, n_out, inner), G
    r, half = radius(shape), float(shape["length"]) / 2
    rho = np.sqrt(Q[:, 0] ** 2 + Q[:, 1] ** 2)
    er = np.column_stack([Q[:, 0], Q[:, 1], np.zeros(len(Q))]) / np.maximum(rho, 1e-9)[:, None]
    sz = np.where(Q[:, 2] < 0, -1.0, 1.0)
    if shape["type"] == "capsule":
        dz = Q[:, 2] - np.clip(Q[:, 2], -half, half)
        n = np.sqrt(rho ** 2 + dz ** 2)
        G = (er * rho[:, None] + np.column_stack([0 * dz, 0 * dz, dz])) / np.maximum(n, 1e-9)[:, None]
        return n - r, G
    d1, d2 = rho - r, np.abs(Q[:, 2]) - half
    a, b = np.maximum(d1, 0.0), np.maximum(d2, 0.0)
    n = np.sqrt(a * a + b * b)
    ez = np.column_stack([np.zeros(len(Q)), np.zeros(len(Q)), sz])
    wall = d1 >= d2
    G = np.where(n[:, None] > 1e-9, (er * a[:, None] + ez * b[:, None]) / np.maximum(n, 1e-9)[:, None], np.where(wall[:, None], er, ez))
    return np.where(n > 1e-9, n, np.maximum(d1, d2)), G


@dataclass
class Body:
    """One rigid body of a problem. `shapes` holds (shape, offset) with the offset along the body's axes; `pose` rule fields as in placement.yaml."""
    name: str
    tenant: str
    shapes: list                            # [(oracle shape, (3,) offset of its centre in the body frame)]
    clearance: float                        # 5 for a primitive, 0 for a volume that already includes it
    free: str = "six"
    region: str = "any"                     # the static field it reads: any | inside-cage | outside-cage | hull (no zones, no planes)
    ignores: frozenset = frozenset()        # tenants it need not avoid
    point: np.ndarray | None = None         # `near`: the point; `slide`: the line's origin
    within: float | None = None             # largest distance of the body's centre from the point
    z_range: tuple | None = None            # (lowest, highest) z of the body's centre
    cone: tuple | None = None               # (unit axis, largest angle rad): the body's z axis, either way up, stays in the cone
    signed: bool = False                    # the cone is one way up only (a part with something on its far end)
    slab_cone: tuple | None = None          # (unit axis, largest angle rad): the body's z axis stays that close to the plane normal to the axis
    line: np.ndarray | None = None          # `slide`: the unit direction
    slide: tuple | None = None              # `slide`: (lowest, highest) distance along it
    side: int = 0                           # -1: a right-hand master (y < 0) whose image is another body
    image_of: int | None = None             # index of the master of a mirrored body
    estimate: bool = False
    room: bool = False                      # reserved emptiness: a hand tool may pass through it, a part may not
    air: bool = False                       # room for a tool: keeps other parts out, may overlap other air, the skin and the ribs
    R0: np.ndarray = dc_field(default_factory=lambda: np.eye(3))      # `slide` and `none`: the attitude it keeps
    R: np.ndarray = dc_field(default_factory=lambda: np.eye(3))
    t: np.ndarray = dc_field(default_factory=lambda: np.zeros(3))

    def reach(self) -> float:
        return max(float(np.linalg.norm(o)) + reach_mm(s) for s, o in self.shapes)

    def volume_l(self) -> float:
        return sum(volume_mm3(s) for s, _ in self.shapes) / 1e6

    def local(self, step: float) -> np.ndarray:
        return np.vstack([samples(s, step) + o for s, o in self.shapes])

    def local_exact(self) -> np.ndarray:
        return np.vstack([oracle.sample_shape(s) + o for s, o in self.shapes])

    def sdf(self, Q) -> tuple:
        """(signed distance, outward gradient) in the body frame of points Q given there: the union of its shapes."""
        best = grad = None
        for s, o in self.shapes:
            d, g = sdf(s, Q - o)
            if best is None:
                best, grad = d, g
            else:
                m = d < best
                best, grad = np.where(m, d, best), np.where(m[:, None], g, grad)
        return best, grad

    def allow(self):
        """Project the pose onto what its rule allows."""
        if self.free == "slide":
            a = float(np.clip((self.t - self.point) @ self.line, *self.slide))
            self.t = self.point + a * self.line
            return
        if self.free != "six":
            return
        if self.within is not None:
            d = self.t - self.point
            n = float(np.linalg.norm(d))
            if n > self.within:
                self.t = self.point + d * (self.within / n)
        if self.z_range is not None:
            self.t[2] = np.clip(self.t[2], *self.z_range)
        for rule, normal in ((self.cone, False), (self.slab_cone, True)):
            if rule is None:
                continue
            u, top = rule
            z = self.R[:, 2]
            c = float(z @ u)
            ang = np.arccos(np.clip(c if self.signed and not normal else abs(c), -1, 1))
            if normal:
                over = (np.pi / 2 - ang) - top
                if over <= 0:
                    continue
                tgt = z - c * u
            else:
                over = ang - top
                if over <= 0:
                    continue
                tgt = u * (1.0 if c >= 0 or self.signed else -1.0)
            ax = np.cross(z, tgt)
            n = float(np.linalg.norm(ax))
            if n > 1e-9:
                self.R = rotation(ax / n * over) @ self.R
