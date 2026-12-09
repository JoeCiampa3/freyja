"""dg-001-hip-arch, verdict F: do the parts of a hip layout sit inside the sculpted skin, clear of each other, of the reserved spine modules and of the other hip, over the hip's range.

Frame H. Origin the right hip joint centre (HJC), axes the model's at q = 0 (x anterior, y left, z up), mm: the thigh_R segment frame of the envelope at the neutral pose. The pelvis
slab is 0 <= z <= 98.06 in H, the thigh slab -399.6 <= z <= 0, the midline is the plane y = +87.8. A thigh-owned part turns about the origin with the hip; a pelvis-owned part does not;
a carrier-owned part sits on the link between the two-axis joint and the rotation hinge, so it follows flexion and adduction and the thigh turns about its long axis under it.

The skin is the envelope's cached signed-distance fields (`data/envelope/cache/{pelvis,thigh_R,abdomen}.npz`, 2 mm voxels, positive inside), read through `tools/envelope/field.Segment`
and combined by the rule of `tools/envelope/oracle.clearance_union`: a point takes the value of the part whose slab holds it (the larger where two do), and the nearest part's where none
does. Away from the neutral pose the thigh's field and slab turn with the thigh and the pelvis's stay (a rigid union: the crease tissue is not modelled, so `rom_skin` is reported and is
not part of the ticket's verdict F, which adr-0007 D5 sets at the neutral pose).

Parts are cylinders (an actuator's can: its catalog diameter and length) and one sphere (the joint keep-out at the HJC, jointly owned). Distances between parts are sampled: the surface
of each against the analytic signed distance of the other, both ways, the least taken.

Terms of `check` (mm; each is a least value, and the layout's slack is the least of term minus requirement):
    skin       neutral pose, every part in the union skin                         required 5.0   (the ticket's m_F is this term)
    slab       a pelvis part below the pelvis's top plane; a thigh part above the depth limit   required 0
    pair       parts of the same body, and every part against the joint sphere    required 0
    mirror     pelvis parts against the other hip's (the mirror in the midline)   required 0
    reserved   every part against the reserved spine modules, thigh parts over the range   required their clearance_mm (5.0)
    rom_pair   thigh parts against pelvis parts over the sampled hip range        required 0
    rom_skin   every part in the rigid union skin over the sampled hip range      reported; required only where a search says so
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))
from envelope import field, foreign  # noqa: E402

CACHE = REPO / "data" / "envelope" / "cache"
RESERVED = REPO / "data" / "envelope" / "reserved" / "pelvis.yaml"
SKIN_REQUIRED_MM = 5.0            # frozen: the envelope thickness t (docs/agents/frozen.md)
HJC_X_0047_MM = 43.47             # adr-0047 D1: thigh_right_pos_x after the sheet edit (56.94 at the base commit)
SEARCH_SPACING_MM = 12.0          # surface sample spacing inside a search [design: speed]; verification uses VERIFY_SPACING_MM
VERIFY_SPACING_MM = 3.0


# ---- parts ---------------------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Part:
    name: str
    owner: str                    # "pelvis", "thigh", "carrier" (follows flexion and adduction, not rotation) or "joint" (the sphere at the HJC)
    kind: str                     # "cylinder" or "sphere"
    diameter: float
    length: float = 0.0
    centre: tuple = (0.0, 0.0, 0.0)   # H, neutral pose
    axis: tuple = (0.0, 0.0, 1.0)

    def at(self, centre, axis=None) -> "Part":
        a = self.axis if axis is None else axis
        a = np.asarray(a, float)
        return replace(self, centre=tuple(float(x) for x in centre), axis=tuple(float(x) for x in a / np.linalg.norm(a)))


def can(name, owner, diameter, length, centre=(0, 0, 0), axis=(0, 0, 1)) -> Part:
    return Part(name, owner, "cylinder", float(diameter), float(length)).at(centre, axis)


def sphere(name, radius, centre=(0, 0, 0)) -> Part:
    return Part(name, "joint", "sphere", 2.0 * float(radius)).at(centre)


def axis_from_angles(theta, phi) -> np.ndarray:
    """Unit axis from the polar angle theta (from +z) and the azimuth phi (from +x toward +y), radians."""
    return np.array([np.sin(theta) * np.cos(phi), np.sin(theta) * np.sin(phi), np.cos(theta)])


def _basis(a):
    a = np.asarray(a, float)
    u = np.cross(a, [1.0, 0.0, 0.0] if abs(a[0]) < 0.9 else [0.0, 1.0, 0.0])
    u /= np.linalg.norm(u)
    return u, np.cross(a, u)


def surface(p: Part, spacing: float) -> np.ndarray:
    """Points on the part's surface, at most `spacing` apart along the rings and between them."""
    c, r = np.asarray(p.centre, float), p.diameter / 2
    if p.kind == "sphere":
        n = max(int(np.ceil(4 * np.pi * r * r / spacing ** 2)), 12)
        k = np.arange(n) + 0.5
        ph, th = np.arccos(1 - 2 * k / n), np.pi * (1 + 5 ** 0.5) * k
        return c + r * np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]
    a = np.asarray(p.axis, float)
    u, v = _basis(a)
    half = p.length / 2
    nz = max(int(np.ceil(p.length / spacing)), 1) + 1
    nt = max(int(np.ceil(2 * np.pi * r / spacing)), 8)
    t = 2 * np.pi * np.arange(nt) / nt
    ring = np.outer(np.cos(t), u) + np.outer(np.sin(t), v)
    pts = [c + r * ring + z * a for z in np.linspace(-half, half, nz)]
    nr = max(int(np.ceil(r / spacing)), 1)
    for z in (-half, half):
        pts.append((c + z * a)[None, :])
        for k in range(1, nr):
            rk = r * k / nr
            m = max(int(np.ceil(2 * np.pi * rk / spacing)), 6)
            tk = 2 * np.pi * np.arange(m) / m
            pts.append(c + z * a + rk * (np.outer(np.cos(tk), u) + np.outer(np.sin(tk), v)))
    return np.vstack(pts)


def sdf(p: Part, P) -> np.ndarray:
    """Analytic signed distance of points P (n, 3) to the part, positive outside."""
    q = np.atleast_2d(P) - np.asarray(p.centre, float)
    r = p.diameter / 2
    if p.kind == "sphere":
        return np.linalg.norm(q, axis=1) - r
    a = np.asarray(p.axis, float)
    z = q @ a
    rho = np.linalg.norm(q - np.outer(z, a), axis=1)
    d1, d2 = rho - r, np.abs(z) - p.length / 2
    return np.minimum(np.maximum(d1, d2), 0.0) + np.hypot(np.maximum(d1, 0.0), np.maximum(d2, 0.0))


def z_extent(p: Part) -> tuple:
    """(lowest, highest) z of the part, exact."""
    c, r = p.centre[2], p.diameter / 2
    if p.kind == "sphere":
        return c - r, c + r
    az = abs(p.axis[2])
    e = az * p.length / 2 + r * float(np.sqrt(max(1.0 - az * az, 0.0)))
    return c - e, c + e


def mirrored(p: Part, y_mid: float) -> Part:
    c, a = np.array(p.centre), np.array(p.axis)
    c[1], a[1] = 2 * y_mid - c[1], -a[1]
    return replace(p, name=p.name + "'", centre=tuple(c), axis=tuple(a))


def turned(p: Part, R) -> Part:
    """A thigh-owned part with the thigh turned by R (thigh frame to H) about the HJC."""
    return replace(p, centre=tuple(R @ np.array(p.centre)), axis=tuple(R @ np.array(p.axis)))


# ---- the world -----------------------------------------------------------------------------------------------------------------------------

def hip_rotations(model=None):
    """(names, (n, 3) clinical degrees, (n, 3, 3) R) over `foreign.default_samples`: R takes thigh_R frame vectors to the pelvis frame. Sweeps of each hinge at 5 degrees, then the
    15 degree grid over the model's limits (590 poses at the base commit)."""
    import mujoco
    model = foreign.load_model() if model is None else model
    names, ang = foreign.default_samples(model, "thigh_R")
    data = mujoco.MjData(model)
    adr = [int(model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]) for n in names]
    fac = [foreign.clinical_factor(model, n) for n in names]
    bp = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, foreign.body_name("pelvis"))
    bt = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, foreign.body_name("thigh_R"))
    out = []
    for row in ang:
        data.qpos[:] = model.qpos0
        for a, f, v in zip(adr, fac, row):
            data.qpos[a] = model.qpos0[a] + f * np.radians(v)
        mujoco.mj_kinematics(model, data)
        out.append(data.xmat[bp].reshape(3, 3).T @ data.xmat[bt].reshape(3, 3))
    return names, ang, np.array(out)


class World:
    """The skin fields in H, the reserved spine modules and the sampled hip range."""

    def __init__(self, cache=CACHE, reserved=RESERVED, hjc_x_mm=None):
        self.segs = {n: field.Segment.load(Path(cache) / f"{n}.npz") for n in ("pelvis", "thigh_R", "abdomen")}
        o = {n: np.asarray(s.meta["origin_xyz"], float) for n, s in self.segs.items()}
        self.off = {n: o[n] - o["thigh_R"] for n in o}                 # each segment frame's origin in H
        self.y_mid = float(self.off["pelvis"][1])
        self.z_top = float(self.off["pelvis"][2])                       # the pelvis's top plane in H
        self.thigh_length = float(self.segs["thigh_R"].length)
        self.hjc_x_base = float(self.segs["pelvis"].meta["model_hjc_x_mm"])
        self.hjc_x = self.hjc_x_base if hjc_x_mm is None else float(hjc_x_mm)
        self.reserved = self._reserved(reserved)
        self.angles, self.R, self.R12, self.R3 = None, None, None, None

    def _reserved(self, path):
        """The reserved modules as (Part, clearance) in H. They are given in the pelvis model frame, whose origin is `hjc_x` behind the HJC: under adr-0047 the skin and the HJC stay
        together and the trunk stack, these modules with it, stands 13.47 mm further forward of the HJC (adr-0047, Consequences)."""
        import yaml
        doc = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        out = []
        for c in doc["components"]:
            pr, po = c["primitive"], c["pose"]
            if pr["type"] != "cylinder" or any(abs(po[k]) > 1e-9 for k in ("rx", "ry", "rz")):
                raise ValueError(f"{c['id']}: only an upright cylinder is read here")
            centre = np.array([po["tx"] - self.hjc_x, po["ty"], po["tz"]]) + self.off["pelvis"]
            out.append((Part(c["name"], "pelvis", "cylinder", float(pr["diameter"]), float(pr["length"])).at(centre, (0, 0, 1)), float(c["clearance_mm"])))
        return out

    def with_rotations(self, model=None, every: int = 1, phi_deg: float = 0.0):
        """Sample the hip range. R is the thigh in the pelvis; R12 the carrier (the link between the two main axes' joint and the rotation hinge: it follows the two main axes
        and not the third) in the pelvis; R3 the thigh in the carrier (rotation about the thigh's axis), R = R12 R3. `phi_deg` is the turn of the two main axes about the vertical
        (hiparch/chain.py): at 0 the carrier follows the model's flexion and adduction hinges; at another turn the same thigh orientations are reached with other mechanism angles,
        so the carrier sits at another angle about the thigh's axis at each pose (and the third axis travels further)."""
        from . import chain
        _, ang, R = hip_rotations(model)
        p, _ = chain.solve(np.radians(ang), float(phi_deg))
        b1, b2, b3 = chain.axes(float(phi_deg))
        R12 = chain.rot(b1, p[:, 0]) @ chain.rot(b2, p[:, 1])
        R3 = chain.rot(b3, p[:, 2])
        if np.abs(R12 @ R3 - R).max() > 1e-9:
            raise ValueError("the hinge axes of hiparch/chain.py do not reproduce the model's hip rotations")
        self.angles, self.R, self.R12, self.R3, self.phi_deg = ang[::every], R[::every], R12[::every], R3[::every], float(phi_deg)
        return self

    def skin(self, P, R=None) -> np.ndarray:
        """Signed distance (positive inside) of points P (n, 3) in H to the union skin; the thigh turned by R (thigh frame to H) when given."""
        P = np.atleast_2d(np.asarray(P, float))
        return self.skin_both(P, P if R is None else P @ R)

    def skin_both(self, PH, PT) -> np.ndarray:
        """The union rule for points given twice: PH in H (the pelvis and the abdomen read it) and PT in the thigh's frame (the thigh reads it). Rows may belong to different poses."""
        S, D = [], []
        for n, seg in self.segs.items():
            local = (PT if n == "thigh_R" else PH) - self.off[n]
            z_top, z_bot = seg.z_top, seg.z_top - seg.length
            D.append(np.maximum(np.maximum(local[:, 2] - z_top, z_bot - local[:, 2]), 0.0))
            S.append(seg.signed_distance(local))
        S, D = np.array(S), np.array(D)
        held = D <= 0.0
        return np.where(held.any(axis=0), np.where(held, S, -np.inf).max(axis=0), S[D.argmin(axis=0), np.arange(len(PH))])


# ---- the check -----------------------------------------------------------------------------------------------------------------------------

def gap(a: Part, b: Part, spacing: float, pa=None, pb=None) -> float:
    """Least sampled distance between two parts (negative: the sampled penetration)."""
    pa = surface(a, spacing) if pa is None else pa
    pb = surface(b, spacing) if pb is None else pb
    return float(min(sdf(b, pa).min(), sdf(a, pb).min()))


def check(parts, world: World, spacing=VERIFY_SPACING_MM, use_reserved=True, thigh_depth_mm=None, rom=True, joint_reserved=True) -> dict:
    """The terms of the module docstring for a list of parts. `thigh_depth_mm`: the deepest station a thigh part may reach (default the thigh's length). `rom` False skips the range
    terms (a search over pelvis parts only does not need them). `joint_reserved` False leaves the joint sphere out of the reserved term: as reserved today the modules
    overlap any joint sphere (results/fit_probe.json), a constant no placement of cans can change, and a pack run with the modules asks what the cans alone can do."""
    pts = {p.name: surface(p, spacing) for p in parts}
    pel = [p for p in parts if p.owner == "pelvis"]
    thi = [p for p in parts if p.owner == "thigh"]
    car = [p for p in parts if p.owner == "carrier"]
    jnt = [p for p in parts if p.owner == "joint"]
    t = {"skin": np.inf, "slab": np.inf, "pair": np.inf, "mirror": np.inf, "reserved": np.inf, "rom_pair": np.inf, "rom_skin": np.inf}
    where = {}

    def take(term, value, label):
        if value < t[term]:
            t[term] = float(value)
            where[term] = label

    for p in parts:
        take("skin", world.skin(pts[p.name]).min(), p.name)
    depth = world.thigh_length if thigh_depth_mm is None else float(thigh_depth_mm)
    for p in pel:
        take("slab", world.z_top - z_extent(p)[1], p.name)
    for p in thi + car:
        take("slab", z_extent(p)[0] + depth, p.name)
    for group in (pel, thi, car):
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                take("pair", gap(a, b, spacing, pts[a.name], pts[b.name]), f"{a.name}|{b.name}")
    for j in jnt:
        for p in pel + thi + car:
            take("pair", gap(j, p, spacing, pts[j.name], pts[p.name]), f"{j.name}|{p.name}")
    for i, a in enumerate(pel):
        for b in pel[i:]:
            m = mirrored(b, world.y_mid)
            take("mirror", gap(a, m, spacing, pts[a.name], surface(m, spacing)), f"{a.name}|{m.name}")
    if use_reserved:
        for r, clear in world.reserved:
            pr = surface(r, spacing)
            for p in pel + (jnt if joint_reserved else []):
                take("reserved", gap(p, r, spacing, pts[p.name], pr) - clear, f"{p.name}|{r.name}")
    if rom and world.R is not None:
        n = len(world.R)
        eye = np.broadcast_to(np.eye(3), (n, 3, 3))
        # per moving owner: its rotation in the pelvis (to H) and the thigh's rotation relative to it
        frames = {"thigh": (world.R, eye), "carrier": (world.R12, world.R3)}
        fixed = pel + ([r for r, _ in world.reserved] if use_reserved else [])
        clear = [0.0] * len(pel) + ([c for _, c in world.reserved] if use_reserved else [])

        def over_range(a, pa, b, pb, Rab):
            """Least sampled distance per pose between part a and part b, where a point x of a's frame is Rab[k] x in b's frame."""
            d = sdf(b, np.einsum("pij,nj->pni", Rab, pa).reshape(-1, 3)).reshape(n, -1).min(axis=1)
            return np.minimum(d, sdf(a, np.einsum("pji,nj->pni", Rab, pb).reshape(-1, 3)).reshape(n, -1).min(axis=1))

        for p in thi + car:
            RH, RT = frames[p.owner]
            XH = np.einsum("pij,nj->pni", RH, pts[p.name]).reshape(-1, 3)                 # in H
            XT = np.einsum("pji,nj->pni", RT, pts[p.name]).reshape(-1, 3)                 # in the thigh's frame
            sk = world.skin_both(XH, XT).reshape(n, -1).min(axis=1)
            take("rom_skin", sk.min(), f"{p.name}@{int(sk.argmin())}")
            for f, c in zip(fixed, clear):
                d = over_range(p, pts[p.name], f, surface(f, spacing), RH)
                take("reserved" if c > 0 else "rom_pair", d.min() - c, f"{p.name}|{f.name}@{int(d.argmin())}")
        for c_ in car:                                                                   # a carrier part against a thigh part: the thigh turns about its axis under it
            for th in thi:
                d = over_range(th, pts[th.name], c_, pts[c_.name], world.R3)
                take("rom_pair", d.min(), f"{c_.name}|{th.name}@{int(d.argmin())}")
        for p in pel + jnt:
            below = pts[p.name][pts[p.name][:, 2] < 0.0]                    # a point at or above the hip plane is held by the pelvis's slab at every pose: only points below it can lose margin
            if len(below):
                back = np.einsum("pji,nj->pni", world.R, below).reshape(-1, 3)    # the same points in the turned thigh's frame
                take("rom_skin", world.skin_both(np.tile(below, (n, 1)), back).min(), p.name)
    req = {"skin": SKIN_REQUIRED_MM, "slab": 0.0, "pair": 0.0, "mirror": 0.0, "reserved": 0.0, "rom_pair": 0.0}
    slack = min((t[k] - req[k], k) for k in req if np.isfinite(t[k]))
    return {"terms": {k: (None if not np.isfinite(v) else v) for k, v in t.items()}, "where": where, "slack_mm": slack[0], "binding": slack[1], "m_F": t["skin"]}


def slack(parts, world, spacing=SEARCH_SPACING_MM, rom_skin_required=None, **kw) -> float:
    """The scalar a search maximises: the least of term minus requirement; with `rom_skin_required`, the range skin term joins it."""
    c = check(parts, world, spacing=spacing, **kw)
    s = c["slack_mm"]
    if rom_skin_required is not None and c["terms"]["rom_skin"] is not None:
        s = min(s, c["terms"]["rom_skin"] - rom_skin_required)
    return s
