"""dg-003-trunk: the spine-module placement harness (ticket scorer B).

Everything here reads committed files and the envelope caches (`data/envelope/cache/{thorax,abdomen,pelvis}.npz`, restored by
`fy envelope cache pull`), and judges a module with the repo's own oracle (`tools/envelope/oracle.clearance_union`). Nothing is written outside
`experiments/dg-003-trunk/`.

Frame ("oracle frame", the thorax segment's own frame): x anterior from the mesh hip line, y left, z up from the CJC plane of the zero pose, mm. The
abdomen's and the pelvis's segment frames are the same frame shifted down by the lengths of the bodies above them. A module is (centre, axis): a
cylinder of the reservation file's diameter and length whose axis is the unit vector `axis`.

    workbench (memo 100, zero-pose world) = oracle + (hjc_x, 0, cjc_z)      hjc_x = snapshot thigh_right_pos_x, cjc_z = the thorax origin height
    thorax model body frame               = oracle + (hjc_x, 0, 0)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy import ndimage

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools"))

from envelope import corridor, field, occupancy, oracle  # noqa: E402

CACHE = REPO / "data" / "envelope" / "cache"
BODIES = ("thorax", "abdomen", "pelvis")                 # top to bottom; the first is the reference frame
SHELL_MM = 5.0                                           # adr-0007 D4, the ticket's required_mm
CHANNEL_MM = 60.0                                        # adr-0025 D8(a): the ball swept 60 mm medially along the member
MEMBER_C_MM = 25.0                                       # adr-0025 D6(b): numbers are quoted at c = 25 mm
SYM_AXES = {                                             # the 13 axis directions of the search (unnormalised)
    "z": (0, 0, 1), "x": (1, 0, 0), "y": (0, 1, 0),
    "x+z": (1, 0, 1), "x-z": (1, 0, -1), "y+z": (0, 1, 1), "y-z": (0, 1, -1), "x+y": (1, 1, 0), "x-y": (1, -1, 0),
    "x+y+z": (1, 1, 1), "x+y-z": (1, 1, -1), "x-y+z": (1, -1, 1), "x-y-z": (1, -1, -1),
}


def unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


class Trunk:
    """The three trunk bodies' fields in the oracle frame, the union skin field, the module of the reservation file and the keep-out geometry."""

    def __init__(self, root: Path = REPO, union: bool = True):
        self.root = Path(root)
        self.segs = {n: field.Segment.load(self.root / "data" / "envelope" / "cache" / f"{n}.npz") for n in BODIES}
        o0 = np.asarray(self.segs["thorax"].meta["origin_xyz"], float)
        self.off = {n: np.asarray(self.segs[n].meta["origin_xyz"], float) - o0 for n in BODIES}
        self.parts = [(self.segs[n], self.off[n]) for n in BODIES]
        self.band = {n: (float(self.off[n][2] - self.segs[n].length), float(self.off[n][2])) for n in BODIES}   # (z bottom, z top) of each slab
        self.hjc_x = float(self.segs["thorax"].meta["model_hjc_x_mm"])
        self.cjc_z = float(o0[2])
        self.mesh_hip_line_x = float(self.segs["thorax"].meta["mesh_hip_line_x_mm"])
        res = yaml.safe_load((self.root / "data" / "envelope" / "reservations.yaml").read_text(encoding="utf-8"))["spine_v2"]
        self.module = res["module"]
        self.clearance = float(res["clearance_mm"])
        self.R, self.L = self.module["diameter_mm"] / 2.0, float(self.module["length_mm"])
        self.shape = {"type": "cylinder", "diameter": self.module["diameter_mm"], "length": self.module["length_mm"]}
        self.U = occupancy.skin_field(self.parts, 0.0) if union else None
        self._shoulder()
        self._stack()
        self._cap = None

    # ---- frames
    def to_workbench(self, p) -> np.ndarray:
        return np.asarray(p, float) + np.array([self.hjc_x, 0.0, self.cjc_z])

    def body_of(self, z: float) -> str:
        for n in BODIES:
            lo, hi = self.band[n]
            if lo <= z <= hi + 1e-9:
                return n
        return "outside"

    # ---- keep-out geometry read from committed results
    def _shoulder(self):
        room = json.loads((self.root / "data" / "shoulder" / "room.json").read_text(encoding="utf-8"))
        m2s = np.array([-self.hjc_x, 0.0, 0.0])                       # thorax model frame -> oracle
        self.sjc = np.asarray(room["gates"]["G-B1"]["sjc_mm"], float) + m2s
        self.R_B = float(room["ball"]["R_B_mm"])
        row = next(r for r in room["m4"]["rows"] if abs(r["c_mm"] - MEMBER_C_MM) < 1e-9)
        self.node = np.asarray(row["node_mm"], float) + m2s
        self.r_member_off = float(row["off"]["capsule_radius_mm"])
        self.u_member = unit(self.node - self.sjc)                    # from the SJC medially along the clavicle member
        self.channel_end = self.sjc + CHANNEL_MM * self.u_member

    def _stack(self):
        tj = json.loads((self.root / "data" / "envelope" / "trunk_joints.json").read_text(encoding="utf-8"))
        self._tj = tj
        zero = tj["zero_pose"]["stack"]
        z_cjc0 = float(zero["cjc"][1])                                # the CJC plane above the HJC in the zero pose: the oracle's z = 0
        ss = tj["sculpt_stance"]["model_stack"]
        self.stack = {k: np.array([float(ss[k][0]), 0.0, float(ss[k][1]) - z_cjc0]) for k in ("ljc", "tjc", "cjc")}
        self.tilt_deg = {"pelvis": float(tj["angles_deg"]["pelvis_tilt_deg"]), "abdomen": float(tj["angles_deg"]["abdomen_deg"]),
                         "thorax": float(tj["angles_deg"]["thorax_deg"])}

    # ---- the module as an oracle pose
    def pose(self, centre, axis) -> np.ndarray:
        """tx, ty, tz, rx, ry, rz of the oracle (extrinsic x then y, degrees) laying the cylinder's z axis along `axis`."""
        a = unit(axis)
        rx = -math.degrees(math.asin(max(-1.0, min(1.0, a[1]))))
        ry = math.degrees(math.atan2(a[0], a[2]))
        return np.array([centre[0], centre[1], centre[2], rx, ry, 0.0])

    def sdf(self, centre, axis):
        return occupancy.shape_sdf(self.shape, self.pose(centre, axis))

    def surface(self, centre, axis) -> np.ndarray:
        return oracle.pose_points(oracle.sample_shape(self.shape), self.pose(centre, axis))

    def z_extent(self, centre, axis):
        a = unit(axis)
        h = self.L / 2 * abs(a[2]) + self.R * math.sqrt(max(0.0, 1 - a[2] ** 2))
        return centre[2] - h, centre[2] + h

    # ---- gate 1: the skin, by the oracle
    def skin(self, centre, axis) -> dict:
        r = oracle.clearance_union(self.parts, [self.shape], [self.pose(centre, axis)], required_mm=SHELL_MM)
        return {"margin_mm": r["margin_mm"], "slab_overrun_mm": r["slab_overrun_mm"], "feasible": r["feasible"], "point_mm": r["point_mm"]}

    # ---- gate 2: module to module
    def pair_gap(self, m1, m2) -> float:
        """Surface-to-surface distance of two modules (negative: the depth of the overlap), by each solid's distance at the other's samples."""
        return float(min(self.sdf(*m1)(self.surface(*m2)).min(), self.sdf(*m2)(self.surface(*m1)).min()))

    # ---- gate 3: the shoulder's axial channel (adr-0025 D8(a)), both sides
    @staticmethod
    def _seg_dist(P, a, b):
        ab = b - a
        t = np.clip(((P - a) @ ab) / (ab @ ab), 0.0, 1.0)
        return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)

    def channel_gap(self, centre, axis) -> float:
        """Distance from the module's surface to the swept ball (the capsule SJC .. SJC + 60 mm along the member, radius R_B), the smaller of the two sides."""
        P = self.surface(centre, axis)
        out = np.inf
        for s in (1.0, -1.0):
            m = np.array([1.0, s, 1.0])
            d = self._seg_dist(P, self.sjc * m, self.channel_end * m) - self.R_B
            inside = self.sdf(centre, axis)(np.array([self.sjc * m, self.channel_end * m])).min()      # the capsule's axis inside the module
            out = min(out, float(d.min()), float(inside - self.R_B))
        return out

    # ---- s3: the clavicle member the modules leave
    def member_radius(self, modules) -> float:
        """The largest radius of the member capsule (node .. SJC, c = 25 mm) that the skin (room.json's off-state radius) and the modules with their clearance allow."""
        r = self.r_member_off
        for s in (1.0, -1.0):
            m = np.array([1.0, s, 1.0])
            a, b = self.node * m, self.sjc * m
            pts = a + np.linspace(0, 1, int(np.linalg.norm(b - a)) + 1)[:, None] * (b - a)
            for mod in modules:
                r = min(r, float(self.sdf(*mod)(pts).min()) - self.clearance)
        return r

    # ---- s4: the spine's room
    def stack_for(self, hjc_x_mm: float) -> dict:
        """The sculpt-stance joint line (oracle frame) for a model HJC x, by `fy envelope trunk-joints`' own construction (adr-0040 D2): the LJC is the
        model's in the tilted pelvis, the TJC the abdomen length from it toward the landmark TJC, the CJC the thorax length on along the thorax axis.
        At the snapshot's HJC x it must reproduce `sculpt_stance.model_stack` (checked in the tests); at another value it is a prediction, not the tool's output."""
        tj = self._tj
        t = math.radians(tj["angles_deg"]["pelvis_tilt_deg"])
        z_ljc0 = float(tj["zero_pose"]["stack"]["ljc"][1])
        z_cjc0 = float(tj["zero_pose"]["stack"]["cjc"][1])
        ljc = np.array([-hjc_x_mm * math.cos(t) + z_ljc0 * math.sin(t), z_ljc0 * math.cos(t) + hjc_x_mm * math.sin(t)])
        placed = np.asarray(tj["placed"]["tjc"], float)
        L = tj["inputs_used"]["lengths_mm"]
        tjc = ljc + L["abdomen"] * unit(placed - ljc)
        th = math.radians(tj["angles_deg"]["thorax_deg"])
        cjc = tjc + L["thorax"] * np.array([math.sin(th), math.cos(th)])
        return {k: np.array([v[0], 0.0, v[1] - z_cjc0]) for k, v in (("ljc", ljc), ("tjc", tjc), ("cjc", cjc))}

    def tube(self, modules=(), stack=None) -> dict:
        """Room along the sculpt-stance joint line (adr-0040): the largest tube radius the shell allows, and the largest the modules with their clearance allow,
        on the lumbar part (LJC to TJC) and on the whole line (LJC to CJC)."""
        st = self.stack if stack is None else stack
        seg = {}
        for name, (a, b) in (("lumbar", ("ljc", "tjc")), ("thoracic", ("tjc", "cjc"))):
            A, B = st[a], st[b]
            P = A + np.linspace(0, 1, int(np.linalg.norm(B - A)) + 1)[:, None] * (B - A)
            seg[name] = P[P[:, 2] <= 0.0]
        out = {}
        for name, P in (("lumbar", seg["lumbar"]), ("full", np.vstack([seg["lumbar"], seg["thoracic"]]))):
            r = self.U.signed_distance(P) - SHELL_MM
            k = int(np.argmin(r))
            out[f"skin_radius_{name}_mm"] = round(float(r[k]), 2)
            out[f"skin_binds_{name}_at_mm"] = [round(float(x), 1) for x in P[k]]
            if len(modules):
                d = np.min([self.sdf(*mod)(P) - self.clearance for mod in modules], axis=0)
                out[f"module_radius_{name}_mm"] = round(float(d.min()), 2)
            else:
                out[f"module_radius_{name}_mm"] = None
        return out

    def column(self, modules=()) -> dict:
        """The corridor sweep of `tools/envelope/corridor.py` (largest vertical column, LSJ to CJC, per x offset d) with the modules, dilated by their clearance, removed."""
        ds = np.asarray(corridor.d_values(), float)
        mins = np.full(len(ds), np.inf)
        for n in ("abdomen", "thorax"):
            seg, off = self.segs[n], self.off[n]
            zl = seg.centres(2)
            X, Y = np.meshgrid(seg.centres(0), seg.centres(1), indexing="ij")
            for k in range(len(zl)):
                if not (seg.z_top - seg.length <= zl[k] <= seg.z_top):
                    continue
                m = (seg.sd[:, :, k] >= SHELL_MM) & seg.region[:, :, k]
                if modules and m.any():
                    P = np.column_stack([X.ravel(), Y.ravel(), np.full(X.size, zl[k])]) + off
                    for mod in modules:
                        zlo, zhi = self.z_extent(*mod)
                        if zlo - self.clearance <= zl[k] + off[2] <= zhi + self.clearance:
                            m &= (self.sdf(*mod)(P) > self.clearance).reshape(m.shape)
                if not m.any():
                    mins[:] = 0.0
                    continue
                d = ndimage.distance_transform_edt(m, sampling=seg.h) - seg.h / 2
                ix = np.clip(np.floor((ds - seg.o[0]) / seg.h).astype(int), 0, m.shape[0] - 1)
                iy = int(np.clip(np.floor((0.0 - seg.o[1]) / seg.h), 0, m.shape[1] - 1))
                mins = np.minimum(mins, np.maximum(np.where(m[ix, iy], d[ix, iy], 0.0), 0.0))
        i = int(np.argmax(mins))
        return {"best_d_mm": float(ds[i]), "best_min_diameter_mm": float(2 * mins[i]), "at_d_minus_5_mm": float(2 * mins[int(np.argmin(np.abs(ds + 5.0)))])}

    # ---- s2: what the rest of each body must weigh
    def densities(self, modules, masses_kg: dict) -> dict:
        """Per body: the inner volume at the shell, the volume the modules take with their clearance, the modules' mass (by centre) and the density the rest must carry
        with the modules inside the body's sheet mass. The volume rule is `field.Segment.volume`'s (a one-voxel ramp at the shell)."""
        out = {}
        for n in BODIES:
            seg, off = self.segs[n], self.off[n]
            inner = seg.volume(SHELL_MM) / 1e6
            taken = 0.0
            if modules:
                idx = np.argwhere(seg.region & (seg.sd >= SHELL_MM - seg.h))
                P = (seg.o + seg.h * (idx + 0.5)) + off
                dil = np.zeros(len(P), bool)
                for mod in modules:
                    dil |= self.sdf(*mod)(P) <= self.clearance
                w = np.clip(0.5 + (seg.sd[idx[:, 0], idx[:, 1], idx[:, 2]] - SHELL_MM) / seg.h, 0.0, 1.0) * seg.zweight[idx[:, 2]]
                taken = float((w * dil).sum() * seg.h ** 3 / 1e6)
            mass = sum(self.module["mass_kg"] for c, a in modules if self.body_of(c[2]) == n)
            M = masses_kg[n]
            out[n] = {"inner_volume_l": inner, "taken_l": taken, "free_l": inner - taken, "sheet_mass_kg": M, "module_mass_kg": mass,
                      "density_without_kg_per_l": M / inner, "density_rest_kg_per_l": (M - mass) / (inner - taken)}
        return out

    # ---- s6: the breast cap [design]
    def cap_x(self, z) -> np.ndarray:
        """The midline front skin x at height z (the sternum line), from the union field: the zero crossing of the signed distance along x in the two columns nearest y = 0."""
        if self._cap is None:
            U = self.U
            cx, cy, cz = (U.centres(i) for i in range(3))
            j = np.argsort(np.abs(cy))[:2]
            col = U.sd[:, j, :].mean(axis=1)                                   # (nx, nz)
            xs = np.full(len(cz), np.nan)
            for k in range(len(cz)):
                ins = np.flatnonzero(col[:, k] > 0)
                if len(ins) and ins.max() + 1 < len(cx):
                    i = ins.max()
                    a, b = col[i, k], col[i + 1, k]
                    xs[k] = cx[i] + (cx[i + 1] - cx[i]) * a / (a - b)
            self._cap = (cz, xs)
        cz, xs = self._cap
        ok = np.isfinite(xs)
        return np.interp(z, cz[ok], xs[ok])

    def cap_excess(self, centre, axis) -> dict:
        """How far the module reaches forward of the cap (x <= midline front skin less the shell) inside the thorax band, mm, and the share of its volume there."""
        lo, hi = self.band["thorax"]
        P = self.surface(centre, axis)
        P = P[(P[:, 2] >= lo) & (P[:, 2] <= hi)]
        ex = float((P[:, 0] - (self.cap_x(P[:, 2]) - SHELL_MM)).max()) if len(P) else -np.inf
        g = np.arange(-self.R, self.R + 1e-9, 3.0)
        zz = np.arange(-self.L / 2 + 1.5, self.L / 2, 3.0)
        X, Y, Z = np.meshgrid(g, g, zz, indexing="ij")
        V = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
        V = V[np.hypot(V[:, 0], V[:, 1]) <= self.R]
        W = oracle.pose_points(V, self.pose(centre, axis))
        inb = (W[:, 2] >= lo) & (W[:, 2] <= hi)
        fwd = inb & (W[:, 0] > self.cap_x(W[:, 2]) - SHELL_MM)
        return {"excess_mm": ex, "volume_share": float(fwd.sum() / len(W))}

    # ---- s5: the centre of mass
    def body_com(self, mj_ipos_mm: dict) -> dict:
        """Each body's sheet centre of mass in the oracle frame, with the body frames placed in the sculpt stance (adr-0040 D5): the origin at the stance's joint, the body's z axis
        tilted forward by the segment's tilt. `mj_ipos_mm` is the model's body_ipos per body (model body frame)."""
        org = {"pelvis": self.stack["ljc"], "abdomen": self.stack["tjc"], "thorax": self.stack["cjc"]}
        out = {}
        for n in BODIES:
            t = math.radians(self.tilt_deg[n])
            Ry = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
            out[n] = org[n] + Ry @ np.asarray(mj_ipos_mm[n], float)
        return out

    # ---- the whole vector for one candidate
    def score(self, modules, masses_kg, com=None, heavy=True) -> dict:
        mods = [(np.asarray(c, float), unit(a)) for c, a in modules]
        skins = [self.skin(*m) for m in mods]
        gaps = [self.pair_gap(mods[i], mods[j]) for i in range(len(mods)) for j in range(i + 1, len(mods))]
        chan = [self.channel_gap(*m) for m in mods]
        ext = [self.z_extent(*m) for m in mods]
        lsj = self.band["abdomen"][0]
        tjp = self.band["thorax"][0]
        cross_lsj = [bool(lo < lsj < hi) for lo, hi in ext]
        cross_tj = [bool(lo < tjp < hi) for lo, hi in ext]
        caps = [self.cap_excess(*m) for m in mods]
        out = {
            "modules": [{"centre_mm": [round(float(x), 2) for x in c], "axis": [round(float(x), 5) for x in a], "body": self.body_of(c[2]),
                         "skin_margin_mm": round(s["margin_mm"], 2), "slab_overrun_mm": round(s["slab_overrun_mm"], 2), "channel_gap_mm": round(ch, 2),
                         "crosses_lsj_plane": cl, "crosses_tj_plane": ct, "cap_excess_mm": round(cp["excess_mm"], 2), "cap_volume_share": round(cp["volume_share"], 4)}
                        for (c, a), s, ch, cl, ct, cp in zip(mods, skins, chan, cross_lsj, cross_tj, caps)],
            "s1_skin_margin_mm": round(min(s["margin_mm"] for s in skins), 2),
            "pair_gap_min_mm": round(min(gaps), 2) if gaps else None,
            "channel_gap_min_mm": round(min(chan), 2),
            "gate1_skin": bool(all(s["feasible"] for s in skins)),
            "gate2_pairs": bool(all(g >= self.clearance - 1e-6 for g in gaps)),
            "gate3_channel": bool(min(chan) >= self.clearance - 1e-6),
            "excluded_crosses_lsj": bool(any(cross_lsj)),
            "cap_crossed": bool(any(cp["excess_mm"] > 1e-6 for cp in caps)),
            "s6_cap_volume_share": round(sum(cp["volume_share"] for cp in caps) / len(caps), 4),
        }
        out["feasible"] = bool(out["gate1_skin"] and out["gate2_pairs"] and out["gate3_channel"] and not out["excluded_crosses_lsj"])
        if heavy:
            dens = self.densities(mods, masses_kg)
            out["s2_density"] = {n: {k: round(v, 4) for k, v in d.items()} for n, d in dens.items()}
            out["s2_worst_rest_density_kg_per_l"] = round(max(d["density_rest_kg_per_l"] for d in dens.values() if d["module_mass_kg"] > 0), 4)
            out["modules_exceed_sheet_mass"] = bool(any(d["module_mass_kg"] > d["sheet_mass_kg"] for d in dens.values()))
            out["s3_member_radius_mm"] = round(self.member_radius(mods), 2)
            out["tube"] = self.tube(mods)
            out["s4_column"] = self.column(mods)
            if com is not None:
                s5 = {}
                for n in BODIES:
                    cs = [c for c, a in mods if self.body_of(c[2]) == n]
                    if cs:
                        off = np.mean(cs, axis=0) - com[n]
                        frac = len(cs) * self.module["mass_kg"] / masses_kg[n]
                        s5[n] = {"modules_centroid_minus_sheet_com_mm": [round(float(x), 1) for x in off], "first_order_com_shift_mm": [round(float(x * frac), 1) for x in off]}
                out["s5_com"] = s5
        return out

    # ---- the coarse margin field of one module, for the search
    def margin_field(self, axis, ds: float = 6.0) -> np.ndarray:
        """Least skin distance over a coarse sampling of the module's surface, for every centre on the union lattice (shifted minima, shifts rounded to a voxel).
        Optimistic by up to about ds / 2 + one voxel; a search aid only: every reported margin comes from `skin`."""
        U = self.U
        a = unit(axis)
        e1 = np.cross(a, [1.0, 0, 0])
        if np.linalg.norm(e1) < 1e-6:
            e1 = np.cross(a, [0, 1.0, 0])
        e1 = unit(e1)
        e2 = np.cross(a, e1)
        pts = []
        nth = int(math.ceil(2 * math.pi * self.R / ds))
        for zz in np.linspace(-self.L / 2, self.L / 2, int(math.ceil(self.L / ds)) + 1):
            for th in np.linspace(0, 2 * math.pi, nth, endpoint=False):
                pts.append(zz * a + self.R * math.cos(th) * e1 + self.R * math.sin(th) * e2)
        for zz in (-self.L / 2, self.L / 2):
            for rr in np.arange(0, self.R, ds * 1.5):
                for th in np.linspace(0, 2 * math.pi, max(1, int(math.ceil(2 * math.pi * rr / (ds * 1.5)))), endpoint=False):
                    pts.append(zz * a + rr * math.cos(th) * e1 + rr * math.sin(th) * e2)
        sh = np.unique(np.round(np.array(pts) / U.h).astype(int), axis=0)
        sd = np.where(U.region, U.sd, -50.0).astype(np.float32)
        pad = int(np.abs(sh).max()) + 1
        S = np.pad(sd, pad, constant_values=-50.0)
        nx, ny, nz = sd.shape
        M = np.full(sd.shape, np.inf, np.float32)
        for dx, dy, dz in sh:
            np.minimum(M, S[pad + dx:pad + dx + nx, pad + dy:pad + dy + ny, pad + dz:pad + dz + nz], out=M)
        return M


def model_masses(root: Path = REPO) -> tuple:
    """The trunk bodies' sheet masses (kg) and centres of mass (mm, model body frames) from the generated model."""
    import mujoco
    m = mujoco.MjModel.from_xml_path(str(Path(root) / "sim" / "models" / "freyja.xml"))
    masses, ipos = {}, {}
    for n in BODIES:
        b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)
        masses[n] = float(m.body_mass[b])
        ipos[n] = (m.body_ipos[b] * 1000.0).tolist()
    return masses, ipos


def registry_modules(T: Trunk, path) -> list:
    """The modules of a `components/1` registry (model body frame of its segment) as (centre, axis) in the oracle frame."""
    doc = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    seg = doc["segment"]
    out = []
    for c in doc["components"]:
        p = c["pose"]
        if any(abs(p.get(k, 0)) > 1e-9 for k in ("rx", "ry", "rz")):
            raise ValueError("a rotated registry module is not handled here")
        centre = np.array([p["tx"], p["ty"], p["tz"]], float) + np.array([-T.hjc_x, 0.0, 0.0]) + T.off[seg]
        out.append((centre, np.array([0.0, 0.0, 1.0])))
    return out


def dump(path, doc):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, indent=1, sort_keys=True) + "\n")
