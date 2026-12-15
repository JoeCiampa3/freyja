"""dg-007 part B: fit the twist joint's shaft, bearings and housing into the fitted skeleton and the body mesh, and draw the views.

Entry point:  python G/package/scripts/twist_fit.py [--design PATH] [--no-figures] [--levels T8/9,...] [--no-sensitivity]
              python G/package/scripts/twist_fit.py --make-provisional   (rewrites package/data/twist_design_provisional.json only)

Design file: --design, else package/data/twist_design.json when it exists (the other agent's derivation, result of record), else
package/data/twist_design_provisional.json (made by this script from the meshes when absent).
Writes package/data/twist_fit.json, package/twist-fit/fit-tables.md and package/twist-fit/*.png.

Frame: mm, global x anterior, y up, z right. Axis coordinates: s along axis_dir from O (O = where the axis crosses the joint plane, the
disc mid-plane through joint_plane_point with round 2's disc normal, as the design contract defines it; s > 0 up into the block), and
the in-plane basis e_ap (the level's ap axis made perpendicular to the axis) and e_ml = e_ap x axis (right). Twist angle positive about
+axis_dir (right hand): the upper piece's front turns to the person's left.

Method and tolerances (all [design], chosen before seeing results):
  - meshes are the regenerated 2.0 mm decimated fits (their own headers say so): surface error about +/-1 mm dominates every number;
  - voxel occupancy 0.5 mm (ray parity on x, y, z, majority) for bone solids, sweep overlaps and cage room;
  - surface samples 0.7 mm for distances (cKDTree), analytic distances to the cylinders;
  - outline rays every 3 deg, 0.25 mm steps, stations every 1 mm along the axis; a radial gap under 2 mm is bridged (disc to bone seams);
  - posterior view raster 0.5 mm; the "envelope" is a membrane spanned over the bony column from behind (per row, the posterior convex
    chain of the bone's back surface over +/- 15 mm of height, so it rests on the spinous tips and the transverse processes); a part
    counts as visible where its back surface stands more than 0.5 mm behind that membrane; rib and skin clearances use each part's
    solid outer envelope (bore filled);
  - contact in the sweep: surface distance under 0.5 mm or any voxel overlap;
  - rib head contact: rib surface within 3 mm of a vertebra; rib joined to cartilage: within 3 mm of the cartilage mesh;
  - facet region at the joint: within 8 mm of round 2's facet mid point;
  - sleeve: from 3 mm below the lowest bearing to 3 mm above the highest; thin-ring housing: ring width + 3 mm each side; hub 3 mm wall.
Gates (G4, from the ticket and the brief): inside the skin offset 5 mm (frozen inner envelope); nothing visible behind the spinous and
transverse envelope; rib clearance >= 1 mm [design]. Departure from the vertebral outline is reported, not gated.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import meshlib as ml  # noqa: E402

PKG = HERE.parents[1]
G = PKG.parent
REPO = G.parents[1]
MESH = G / "inputs" / "meshes"
DATA = PKG / "data"
FIGDIR = PKG / "twist-fit"
R2_LEVELS = REPO / "experiments" / "dg-006-spine-column-r2" / "package" / "data" / "levels.json"
CAGE = REPO / "data" / "skeleton" / "cage_cover.json"
FITOUTS = REPO / "bodyplan" / "fitouts"
SPLITS = REPO / "bodyplan" / "splits"
DESIGN_FINAL = DATA / "twist_design.json"
DESIGN_PROV = DATA / "twist_design_provisional.json"

LEVELS = ["T7/8", "T8/9", "T9/10"]
SEQ = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10", "T11", "T12", "L1", "L2"]
ORD = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh", "twelfth"]
VERTS = SEQ[2:13]                      # T3..L1 carry voxels
RENDER_VERTS = SEQ[3:13]               # T4..L1 drawn
RIB_NUMS = list(range(5, 13))
H = 0.5                                # voxel, mm [design]
SAMPLE = 0.7                           # surface sample spacing, mm [design]
RAY_DEG = 3.0
RAY_DR = 0.25
RAY_RMAX = 80.0
BRIDGE = 2.0
PIX = 0.5
VIS_TOL = 0.5
CONTACT = 0.5
SWEEP_SAMPLE = 1.0                     # surface samples for the sweep's gap, mm [design]; voxel overlap catches contact below it
GAP_CAP = 15.0
ENV_WINDOW = 15.0                      # half-height of the band over which the posterior membrane is spanned, mm [design], ~ half a pitch                         # sweep gaps above 15 mm are reported as 15 (cap; only contact matters)
HEAD_CONTACT = 3.0
FACET_R = 8.0
SLEEVE_MARGIN = 3.0
HUB_WALL = 3.0
RIB_MIN = 1.0
SKIN_OFFSET = 5.0
REPORT_ANGLES = [10.0, 20.0, 30.0]
DEFAULT_UNC_MM, DEFAULT_UNC_DEG = 3.0, 3.0
PROV_RANGE_DEG = 33.0                  # ticket: "about 33 deg each way T1 to S1" (round 2's figure); provisional, the joint takes it all

COL = {"shaft": "#1f5fbf", "bearing": "#e08a00", "sleeve": "#2a9d3a", "housing": "#2a9d3a", "hub": "#8e44ad",
       "upper": (0.78, 0.81, 0.90), "lower": (0.95, 0.89, 0.66), "rib": (0.84, 0.72, 0.68), "visible": "#d62728",
       "hidden": "#4a90d9", "skin": "#555555", "axis": "#000000"}


def r4(x):
    if isinstance(x, dict):
        return {k: r4(v) for k, v in sorted(x.items())}
    if isinstance(x, (list, tuple)):
        return [r4(v) for v in x]
    if isinstance(x, (np.floating, float)):
        x = float(x)
        return None if not math.isfinite(x) else round(x, 4)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    if isinstance(x, np.ndarray):
        return r4(x.tolist())
    return x


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def vname(v):
    if v[0] == "T":
        return f"{ORD[int(v[1:]) - 1]}_thoracic_vertebra"
    return f"{ORD[int(v[1:]) - 1]}_lumbar_vertebra"


# ------------------------------------------------------------------------------------------------------------------------- geometry

class Occ:
    """Voxel occupancy on the global grid (centre of voxel i at (i + 0.5) H)."""

    def __init__(self, i0, occ):
        self.i0, self.occ = np.asarray(i0, int), occ

    @classmethod
    def of_mesh(cls, V, F):
        i0 = np.floor(V.min(axis=0) / H).astype(int) - 3
        i1 = np.ceil(V.max(axis=0) / H).astype(int) + 3
        return cls(i0, ml.voxelize(V, F, i0 * H, tuple(i1 - i0), H))

    @classmethod
    def union(cls, occs):
        i0 = np.min([o.i0 for o in occs], axis=0)
        i1 = np.max([o.i0 + np.array(o.occ.shape) for o in occs], axis=0)
        g = np.zeros(tuple(i1 - i0), bool)
        for o in occs:
            a = o.i0 - i0
            g[a[0]:a[0] + o.occ.shape[0], a[1]:a[1] + o.occ.shape[1], a[2]:a[2] + o.occ.shape[2]] |= o.occ
        return cls(i0, g)

    def has(self, P):
        idx = np.floor(np.asarray(P) / H).astype(int) - self.i0
        ok = np.all((idx >= 0) & (idx < np.array(self.occ.shape)), axis=1)
        out = np.zeros(len(idx), bool)
        j = idx[ok]
        out[ok] = self.occ[j[:, 0], j[:, 1], j[:, 2]]
        return out

    def centres(self):
        ijk = np.argwhere(self.occ)
        return (ijk + self.i0 + 0.5) * H


class Geo:
    def __init__(self):
        spine = ml.read_obj(MESH / "freyja-ribcage-spine.obj")
        spine.update(ml.read_obj(MESH / "freyja-skeleton-lumbar.obj"))
        self.v = {v: spine[vname(v)] for v in SEQ if vname(v) in spine}
        discs = ml.read_obj(MESH / "freyja-skeleton-discs.obj")
        self.d = {}
        for a, b in zip(SEQ[:-1], SEQ[1:]):
            k = f"{a}-{b}_intervertebral_disc"
            if k in discs:
                self.d[f"{a}/{b[1:] if a[0] == b[0] else b}"] = discs[k]
        ribs = ml.read_obj(MESH / "freyja-ribcage-ribs.obj")
        self.ribs = {f"{s[0].upper()}{k}": ribs[f"{s}_{ORD[k - 1]}_rib"] for s in ("left", "right") for k in RIB_NUMS}
        cart = ml.read_obj(MESH / "freyja-ribcage-cartilage.obj")
        self.cart = ml.merge(list(cart.values()))
        self.skin = ml.read_obj(MESH / "freyja-body-v3-workbench.obj")
        self.skin = ml.crop(*ml.merge(list(self.skin.values())), lambda c: (c[:, 1] > 1000) & (c[:, 1] < 1500))
        self.lv = {l["level"]: l for l in json.loads(R2_LEVELS.read_text(encoding="utf-8"))["levels"]}
        self.hashes = {p.name: ml.sha12(p) for p in sorted(MESH.glob("freyja-*.obj"))
                       if p.name.split("-")[-1] not in ("femurs.obj", "pelvis.obj", "girdle.obj", "sternum.obj")}
        self.hashes["levels.json (dg-006)"] = ml.sha12(R2_LEVELS)
        self.occ = {v: Occ.of_mesh(*self.v[v]) for v in VERTS}
        self.docc = {k: Occ.of_mesh(*m) for k, m in self.d.items()
                     if SEQ.index(k.split("/")[0]) >= 2 and SEQ.index(k.split("/")[0]) < 12}
        self.block = Occ.union(list(self.occ.values()) + list(self.docc.values()))
        self.vs = {v: ml.sample_tris(*self.v[v], SAMPLE) for v in VERTS}
        self.vs_sweep = {v: ml.sample_tris(*self.v[v], SWEEP_SAMPLE) for v in VERTS}
        # rib surface near the spine only (|z| < 75 mm): no part reaches further than 40 mm from the axis
        self.rs = {k: ml.sample_tris(*ml.crop(*m, lambda c: np.abs(c[:, 2]) < 75), SAMPLE) for k, m in self.ribs.items()}
        self.ss = ml.sample_tris(*self.skin, 1.5)
        self.cs = ml.sample_tris(*self.cart, 1.0)
        self.tips = {}
        for v in VERTS:
            P = self.vs[v]
            self.tips[v] = P[np.argmin(P[:, 0])]
        # transverse-process tips per vertebra (lateral-most posterior point each side), for the line behind which a part shows
        self.tp = {}
        for v in VERTS:
            P = self.v[v][0]
            post = P[P[:, 0] < np.percentile(P[:, 0], 60)]
            self.tp[v] = (post[np.argmin(post[:, 2])], post[np.argmax(post[:, 2])])

    # level helpers ----------------------------------------------------------------------------------------------------------------
    def frame(self, level):
        f = self.lv[level]["frame"]
        return np.array(self.lv[level]["disc"]["centre_mm"], float), unit(f["ap"]), unit(f["n"]), unit(f["ml"])

    def local(self, level, P):
        c, ap, n, mlx = self.frame(level)
        d = np.asarray(P) - c
        return np.stack([d @ ap, d @ n, d @ mlx], axis=1)

    def body_centre(self, v, level):
        P = self.occ[v].centres()
        wall = self.lv[level]["local"]["posterior_wall_ap_mm"]
        keep = self.local(level, P)[:, 0] > wall + 1.0
        return P[keep].mean(axis=0)

    def piece(self, v, level):
        return "upper" if SEQ.index(v) <= SEQ.index(self.lv[level]["upper"]) else "lower"


# ----------------------------------------------------------------------------------------------------------------- design handling

def make_provisional(geo):
    levels = {}
    for lev in LEVELS:
        L = geo.lv[lev]
        cu, cl = geo.body_centre(L["upper"], lev), geo.body_centre(L["lower"], lev)
        u = unit(cu - cl)
        J, _, n, _ = geo.frame(lev)
        A = cl + u * ((J - cl) @ n) / (u @ n)
        opts = []
        for oid, des, d, D, w, sod, sbore, sl in (("B1-6805x2-s50", "6805", 25, 37, 7, 25, 15, 43),
                                                  ("B1-6905x2-s50", "6905", 25, 42, 9, 25, 15, 48),
                                                  ("B1-6806x2-s50", "6806", 30, 42, 7, 30, 20, 48)):
            opts.append({"id": oid, "kind": "two_bearing_shaft",
                         "bearings": [{"designation": des, "id_mm": d, "od_mm": D, "width_mm": w, "centre_above_joint_mm": h}
                                      for h in (15.0, 65.0)],
                         "shaft_od_mm": sod, "shaft_bore_mm": sbore, "shaft_from_mm": -25.0, "shaft_to_mm": 65.0 + w / 2 + 3.0,
                         "sleeve_od_mm": sl})
        opts.append({"id": "B2-CSXA020", "kind": "thin_ring", "designation": "CSXA020", "id_mm": 50.8, "od_mm": 63.5, "width_mm": 6.35,
                     "centre_above_joint_mm": 0.0, "housing_od_mm": 70.0})
        levels[lev] = {"joint_plane_point_mm": J.tolist(), "axis_point_mm": A.tolist(), "axis_dir": u.tolist(),
                       "axis_uncertainty_mm": DEFAULT_UNC_MM, "axis_uncertainty_deg": DEFAULT_UNC_DEG,
                       "range_each_way_deg": PROV_RANGE_DEG, "axis_from": f"line through the body centres of {L['lower']} and {L['upper']}",
                       "options": opts}
    out = {"schema": "dg-007-twist-design/1", "frame": "mm; global x anterior, y up, z right", "status": "provisional",
           "made_by": "experiments/dg-007-spine-column-r3/package/scripts/twist_fit.py --make-provisional",
           "notes": {"axis": "[design] line through the vertebral body centres (voxel centroid of each body in front of the canal's front wall, "
                             "0.5 mm voxels) of the two vertebrae at the joint; axis_point where that line meets the disc mid-plane",
                     "bearings": "unsourced: ISO 15 dimension series 68 and 69 (6805 25x37x7, 6905 25x42x9, 6806 30x42x7) as recalled; CSXA020 "
                                 "50.8x63.5x6.35 from the ticket; positions 15 and 65 mm above the joint and sleeves = bearing OD + 6 mm [design] "
                                 "from the lead's brief; 6806 shaft bore 20 mm and sleeve 48 mm [design], same walls as the 6805/6905 sets",
                     "range": "33 deg each way: the ticket's round 2 figure for T1 to S1, all of it given to the joint [design, provisional]",
                     "uncertainty": "3 mm and 3 deg [design], the lead's default"},
           "levels": levels, "recommended": {"level": None, "option": None, "note": "provisional file: no recommendation; twist_fit ranks"}}
    return r4(out)


def parts_of(opt):
    """[{name, role, piece, s0, s1, r_in, r_out}] from a design option."""
    P = []
    if opt["kind"] == "two_bearing_shaft":
        bs = opt["bearings"]
        tops = [b["centre_above_joint_mm"] + b["width_mm"] / 2 for b in bs]
        bots = [b["centre_above_joint_mm"] - b["width_mm"] / 2 for b in bs]
        P.append({"name": "shaft", "role": "shaft", "piece": "lower", "s0": opt.get("shaft_from_mm", -25.0),
                  "s1": opt.get("shaft_to_mm", max(tops) + SLEEVE_MARGIN), "r_in": opt["shaft_bore_mm"] / 2, "r_out": opt["shaft_od_mm"] / 2})
        for i, b in enumerate(bs):
            P.append({"name": f"bearing {i + 1} ({b['designation']})", "role": "bearing", "piece": "upper",
                      "s0": bots[i], "s1": tops[i], "r_in": b["id_mm"] / 2, "r_out": b["od_mm"] / 2})
        P.append({"name": "sleeve", "role": "sleeve", "piece": "upper", "s0": opt.get("sleeve_from_mm", min(bots) - SLEEVE_MARGIN),
                  "s1": opt.get("sleeve_to_mm", max(tops) + SLEEVE_MARGIN), "r_in": max(b["od_mm"] for b in bs) / 2,
                  "r_out": opt["sleeve_od_mm"] / 2})
    elif opt["kind"] == "thin_ring":
        c, w = opt["centre_above_joint_mm"], opt["width_mm"]
        hub_in = opt.get("hub_id_mm", opt["id_mm"] - 2 * HUB_WALL) / 2
        P.append({"name": "hub", "role": "hub", "piece": "lower", "s0": c - w / 2 - SLEEVE_MARGIN, "s1": c + w / 2, "r_in": hub_in,
                  "r_out": opt["id_mm"] / 2})
        P.append({"name": f"ring ({opt.get('designation', opt['id'])})", "role": "bearing", "piece": "upper", "s0": c - w / 2,
                  "s1": c + w / 2, "r_in": opt["id_mm"] / 2, "r_out": opt["od_mm"] / 2})
        P.append({"name": "housing", "role": "housing", "piece": "upper", "s0": c - w / 2 - SLEEVE_MARGIN, "s1": c + w / 2 + SLEEVE_MARGIN,
                  "r_in": opt["od_mm"] / 2, "r_out": opt["housing_od_mm"] / 2})
    else:
        raise ValueError(f"unknown option kind {opt['kind']}")
    return P


class Axis:
    def __init__(self, O, u, ap):
        self.O, self.u = np.asarray(O, float), unit(u)
        self.e_ap = unit(ap - (ap @ self.u) * self.u)
        self.e_ml = np.cross(self.e_ap, self.u)

    def sr(self, P):
        return ml.axis_coords(P, self.O, self.u)

    def rot(self, P, deg):
        return ml.rotate(P, self.O, self.u, math.radians(deg))


def axis_of(geo, lev, L):
    J = np.asarray(L["joint_plane_point_mm"], float)
    A = np.asarray(L["axis_point_mm"], float)
    u = unit(L["axis_dir"])
    n = geo.frame(lev)[2]
    O = A + u * ((J - A) @ n) / (u @ n)          # where the axis crosses the joint plane (the disc mid-plane, contract convention)
    return Axis(O, u, geo.frame(lev)[1])


def variants(ax, e_mm, a_deg):
    out = {"nominal": ax}
    out[f"ap+{e_mm:g}mm"] = Axis(ax.O + e_mm * ax.e_ap, ax.u, ax.e_ap)
    out[f"ap-{e_mm:g}mm"] = Axis(ax.O - e_mm * ax.e_ap, ax.u, ax.e_ap)
    for nm, about in (("sagittal", ax.e_ml), ("coronal", ax.e_ap)):
        for sg in (1, -1):
            u2 = ml.rot_matrix(about, math.radians(sg * a_deg)) @ ax.u
            out[f"tilt-{nm}{'+' if sg > 0 else '-'}{a_deg:g}deg"] = Axis(ax.O, u2, ax.e_ap)
    return out


# ----------------------------------------------------------------------------------------------------------------- 1. outline

def outline_profiles(geo, ax, s_lo, s_hi):
    """Per station s (1 mm) and ray (RAY_DEG): first exit from the bony block (gap < BRIDGE bridged), next entry, last bone."""
    ss = np.arange(math.floor(s_lo) + 0.5, math.ceil(s_hi), 1.0)
    th = np.radians(np.arange(0, 360, RAY_DEG))
    rr = np.arange(0, RAY_RMAX, RAY_DR)
    dirs = np.cos(th)[:, None] * ax.e_ap + np.sin(th)[:, None] * ax.e_ml
    nb = int(round(BRIDGE / RAY_DR))
    res = {"s": ss, "theta": th, "r_body": [], "r_next": [], "r_out": [], "valid": [], "any_bone": []}
    for s in ss:
        P = ax.O + s * ax.u + rr[None, :, None] * dirs[:, None, :]
        occ = geo.block.has(P.reshape(-1, 3)).reshape(len(th), len(rr))
        empty = ~occ
        # run of nb empty samples starting at i
        run = np.ones_like(empty)
        for k in range(nb):
            run[:, : len(rr) - k] &= empty[:, k:]
            run[:, len(rr) - k:] &= True
        rb = np.where(run.any(axis=1), rr[np.argmax(run, axis=1)], np.inf)
        after = occ & (rr[None, :] > rb[:, None])
        rn = np.where(after.any(axis=1), rr[np.argmax(after, axis=1)], np.nan)
        ro = np.where(occ.any(axis=1), rr[len(rr) - 1 - np.argmax(occ[:, ::-1], axis=1)] + RAY_DR, 0.0)
        res["r_body"].append(rb)
        res["r_next"].append(rn)
        res["r_out"].append(ro)
        res["valid"].append(occ[:, : int(3 / RAY_DR)].any())
        res["any_bone"].append(occ.any())
    for k in ("r_body", "r_next", "r_out", "valid", "any_bone"):
        res[k] = np.asarray(res[k])
    return res


def sector_of(th):
    d = np.degrees(th) % 360
    return np.where((d < 45) | (d >= 315), "front", np.where(d < 135, "right", np.where(d < 225, "back", "left")))


def departure(prof, part):
    """Body metrics (outside the body per sector, canal, lamina) need the axis inside the bone at that station ('valid'); the departure
    from the whole outline (last bone along each ray) is measured at every station, so an axis outside the bone still scores."""
    span = (prof["s"] > part["s0"]) & (prof["s"] < part["s1"])
    m = span & prof["valid"]
    R = part["r_out"]
    sec = sector_of(prof["theta"])
    out = {"stations": int(span.sum()), "stations_valid": int(m.sum())}
    if span.any():
        ro = prof["r_out"][span]
        dep = R - ro
        out["departure_mm"] = float(max(0.0, np.max(dep)))
        out["departure_sector"] = str(sec[np.unravel_index(np.argmax(dep), dep.shape)[1]]) if np.max(dep) > 0 else None
        rin = np.maximum(ro, part["r_in"])
        out["departure_volume_ml"] = float(np.sum(np.clip(R ** 2 - rin ** 2, 0, None)) * math.radians(RAY_DEG) / 2 * 1.0 / 1000)
    if not m.any():
        return out
    rb, rn = prof["r_body"][m], prof["r_next"][m]
    ex_body = R - rb
    for name in ("front", "right", "back", "left"):
        out[f"outside_body_{name}_mm"] = float(np.max(ex_body[:, sec == name]))
    out["min_wall_mm"] = float(-np.max(ex_body))
    kb = sec == "back"
    intr = np.clip(np.minimum(R, np.nan_to_num(rn[:, kb], nan=np.inf)) - rb[:, kb], 0, None)
    out["canal_intrusion_mm"] = float(np.max(intr))
    lam = rn[:, kb] - R
    out["lamina_clearance_mm"] = float(np.nanmin(lam)) if np.isfinite(lam).any() else None
    return out


# ----------------------------------------------------------------------------------------------------------------- 2. visibility

def part_samples(ax, p, step=0.5):
    """Points on the outer, inner and end faces of an annular cylinder."""
    pts = []
    for r in (p["r_out"], p["r_in"]):
        if r <= 0:
            continue
        nt = max(24, int(2 * math.pi * r / step))
        th = np.linspace(0, 2 * math.pi, nt, endpoint=False)
        s = np.arange(p["s0"], p["s1"] + 1e-9, step)
        S, T = np.meshgrid(s, th, indexing="ij")
        pts.append(ax.O + S.reshape(-1, 1) * ax.u + r * (np.cos(T).reshape(-1, 1) * ax.e_ap + np.sin(T).reshape(-1, 1) * ax.e_ml))
    for s in (p["s0"], p["s1"]):
        for r in np.arange(p["r_in"], p["r_out"] + 1e-9, step):
            nt = max(12, int(2 * math.pi * max(r, step) / step))
            th = np.linspace(0, 2 * math.pi, nt, endpoint=False)
            pts.append(ax.O + s * ax.u + r * (np.cos(th)[:, None] * ax.e_ap + np.sin(th)[:, None] * ax.e_ml))
    return np.vstack(pts)


class BackView:
    """Posterior silhouette of the bony column (vertebrae T3..L1) on a (z, y) raster, with the back surface depth (min x) per pixel."""

    def __init__(self, geo):
        P = np.vstack([geo.vs[v] for v in VERTS])
        self.z0, self.y0 = P[:, 2].min() - 60, P[:, 1].min() - 60
        self.shape = (int((P[:, 2].max() + 60 - self.z0) / PIX) + 1, int((P[:, 1].max() + 60 - self.y0) / PIX) + 1)
        i, j = self.ij(P)
        depth = np.full(self.shape, np.inf)
        np.minimum.at(depth, (i, j), P[:, 0])
        mask = np.isfinite(depth)
        mask = ndimage.binary_closing(mask, iterations=3)
        mask = ndimage.binary_fill_holes(mask)
        depth = np.where(np.isfinite(depth), depth, np.nan)
        # fill the closed-over pixels' depth from neighbours (nearest valid)
        idx = ndimage.distance_transform_edt(np.isnan(depth), return_distances=False, return_indices=True)
        self.depth = np.where(mask, depth[tuple(idx)], np.nan)
        self.mask = mask
        self.dist_out = ndimage.distance_transform_edt(~mask) * PIX

    def ij(self, P):
        return (np.clip(((P[:, 2] - self.z0) / PIX).astype(int), 0, self.shape[0] - 1),
                np.clip(((P[:, 1] - self.y0) / PIX).astype(int), 0, self.shape[1] - 1))

    def envelope(self):
        """The membrane spanned over the bony column from behind: per raster row y, the posterior convex chain (min x side) of the bone's
        back-surface profile taken over y +/- ENV_WINDOW (so each row sees a spinous tip and the transverse processes); beyond the
        lateral-most bone the membrane continues at the depth of its last point. Returns x_env on the raster (nan where no bone row)."""
        if hasattr(self, "_env"):
            return self._env
        d = np.where(np.isfinite(self.depth), self.depth, np.inf)
        w = int(round(2 * ENV_WINDOW / PIX)) + 1
        win = ndimage.minimum_filter1d(d, size=w, axis=1, mode="constant", cval=np.inf)
        zs = self.z0 + (np.arange(self.shape[0]) + 0.5) * PIX
        env = np.full(self.shape, np.nan)
        for j in range(self.shape[1]):
            col = win[:, j]
            k = np.isfinite(col)
            if k.sum() < 3:
                continue
            pts = sorted(zip(zs[k], col[k]))
            hull = []
            for p in pts:                       # lower hull in (z, x): keeps the posterior-most chain
                while len(hull) >= 2 and ((hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1])
                                          - (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0])) <= 0:
                    hull.pop()
                hull.append(p)
            hz, hx = np.array(hull).T
            env[:, j] = np.interp(zs, hz, hx)
        self._env = env
        return env

    def housing(self, P):
        i, j = self.ij(P)
        hd = np.full(self.shape, np.inf)
        np.minimum.at(hd, (i, j), P[:, 0])
        hm = np.isfinite(hd)
        hm = ndimage.binary_fill_holes(ndimage.binary_closing(hm, iterations=2))
        idx = ndimage.distance_transform_edt(~np.isfinite(hd), return_distances=False, return_indices=True)
        hd = np.where(hm, hd[tuple(idx)], np.nan)
        return hm, hd

    def assess(self, P):
        hm, hd = self.housing(P)
        env = self.envelope()
        behind = np.where(hm & np.isfinite(env), env - hd, np.nan)       # > 0: the part stands behind the membrane by that much
        outside = hm & ~self.mask
        visible = np.nan_to_num(behind, nan=-1) > VIS_TOL
        a = PIX * PIX
        return {"outside_silhouette_area_mm2": float(outside.sum() * a),
                "outside_silhouette_max_mm": float(self.dist_out[outside].max()) if outside.any() else 0.0,
                "max_behind_envelope_mm": float(np.nanmax(behind)) if np.isfinite(behind).any() else None,
                "min_depth_under_envelope_mm": float(-np.nanmax(behind)) if np.isfinite(behind).any() else None,
                "visible_area_mm2": float(visible.sum() * a),
                "visible_max_mm": float(max(0.0, np.nanmax(behind))) if np.isfinite(behind).any() else 0.0}, hm, visible


def skin_check(geo, ax, parts):
    S = geo.ss
    s, r = ax.sr(S)
    d = np.min([ml.cyl_sdist(s, r, p["s0"], p["s1"], 0.0, p["r_out"]) for p in parts], axis=0)
    back = (S - ax.O) @ ax.e_ap < 0
    line = np.linalg.norm(np.cross(S - ax.O, np.array([1.0, 0, 0])), axis=1) < 4.0
    inside = bool(((S[line, 0] < ax.O[0]).any()) and ((S[line, 0] > ax.O[0]).any()))
    return {"min_to_skin_mm": float(d.min()), "min_to_back_skin_mm": float(d[back].min()), "axis_point_inside_skin": inside}


# ----------------------------------------------------------------------------------------------------------------- 3. ribs

def rib_topology(geo):
    """Which vertebrae each rib's head touches, where its head and front end are, whether its front joins the cartilage."""
    vt = {v: cKDTree(geo.vs[v]) for v in VERTS}
    ct = cKDTree(geo.cart[0])
    out = {}
    for k, (P, _) in geo.ribs.items():
        touch, near_pts = {}, []
        for v, t in vt.items():
            d, _ = t.query(P, distance_upper_bound=HEAD_CONTACT + 1)
            if np.isfinite(d).any() and d.min() <= HEAD_CONTACT:
                touch[v] = float(d.min())
                near_pts.append(P[d <= HEAD_CONTACT])
        head = np.vstack(near_pts).mean(axis=0) if near_pts else P[np.argmin(np.abs(P[:, 2]))]
        dc, _ = ct.query(P)
        joined = bool(dc.min() <= HEAD_CONTACT)
        front = P[np.argmin(dc)] if joined else P[np.argmax(np.linalg.norm(P - head, axis=1))]
        out[k] = {"head_touches": touch, "head_point_mm": head, "front_point_mm": front, "front_joins_cartilage": joined,
                  "front_gap_to_cartilage_mm": float(dc.min())}
    return out


def rib_crossing(geo, topo, lev, ax, rng):
    rows = {}
    for k, t in topo.items():
        hp = {geo.piece(v, lev) for v in t["head_touches"]}
        fp = {"upper"} if t["front_joins_cartilage"] else set()
        crosses = len(hp | fp) > 1
        if not crosses:
            continue
        angs = REPORT_ANGLES + [rng]
        row = {"head_touches": sorted(t["head_touches"], key=SEQ.index), "head_pieces": sorted(hp), "front_joins_cartilage": t["front_joins_cartilage"],
               "why": ("head spans the joint" if len(hp) > 1 else "head on the lower piece, front on the cage (upper)")}
        for a in angs:
            row[f"head_moves_if_rib_with_upper_mm_at_{a:g}deg"] = float(np.linalg.norm(ax.rot(t["head_point_mm"][None], a)[0] - t["head_point_mm"]))
            row[f"front_moves_if_rib_with_lower_mm_at_{a:g}deg"] = float(np.linalg.norm(ax.rot(t["front_point_mm"][None], a)[0] - t["front_point_mm"]))
        rows[k] = row
    return rows


def rib_clearance(geo, ax, parts, per_part=False):
    out, pp = {}, {p["name"]: {} for p in parts}
    for k, P in geo.rs.items():
        s, r = ax.sr(P)
        ds = [ml.cyl_sdist(s, r, p["s0"], p["s1"], 0.0, p["r_out"]) for p in parts]
        out[k] = float(np.min(ds))
        for p, d in zip(parts, ds):
            pp[p["name"]][k] = float(d.min())
    if per_part:
        return out, {n: {"min_mm": min(v.values()), "worst_rib": min(v, key=v.get)} for n, v in pp.items()}
    return out


# ----------------------------------------------------------------------------------------------------------------- 4. sweep

def sweep(geo, lev, ax, rng):
    L = geo.lv[lev]
    iu, il = SEQ.index(L["upper"]), SEQ.index(L["lower"])
    ups, los = SEQ[iu - 1: iu + 1], SEQ[il: il + 2]
    wall = L["local"]["posterior_wall_ap_mm"]
    lam = L["windows"]["lamina_back_ap_mm"]
    fac = [np.array(L["local"]["facets"][s]["mid_local"]) for s in ("left", "right")]

    def label(P, joint_vertebra):
        loc = geo.local(lev, P)
        post = loc[:, 0] < wall - 1.0
        lab = np.full(len(P), "lamina", dtype=object)
        lab[(np.abs(loc[:, 2]) < 10) & (loc[:, 0] < lam)] = "spinous"
        lab[np.abs(loc[:, 2]) >= 22] = "transverse"
        if joint_vertebra:
            fd = np.min([np.linalg.norm(loc - f, axis=1) for f in fac], axis=0)
            lab[fd <= FACET_R] = "facet"
        return post, lab

    UP, ULAB, US, USL = [], [], [], []
    for v in ups:
        C = geo.occ[v].centres()
        post, lab = label(C, v == L["upper"])
        UP.append(C[post]); ULAB.append(lab[post])
        S = geo.vs_sweep[v]
        post, lab = label(S, v == L["upper"])
        US.append(S[post]); USL.append(lab[post])
    UP, ULAB, US, USL = np.vstack(UP), np.concatenate(ULAB), np.vstack(US), np.concatenate(USL)
    # lower occupancy with labels: 0 none, 1 non-facet posterior, 2 facet
    low = Occ.union([geo.occ[v] for v in los])
    lab_grid = np.zeros(low.occ.shape, np.int8)
    LS, LSL = [], []
    for v in los:
        C = geo.occ[v].centres()
        post, lab = label(C, v == L["lower"])
        idx = (np.floor(C[post] / H).astype(int) - low.i0)
        lab_grid[idx[:, 0], idx[:, 1], idx[:, 2]] = np.where(lab[post] == "facet", 2, 1)
        S = geo.vs_sweep[v]
        post, lab = label(S, v == L["lower"])
        LS.append(S[post]); LSL.append(lab[post])
    LS, LSL = np.vstack(LS), np.concatenate(LSL)
    t_all, t_nf = cKDTree(LS), cKDTree(LS[LSL != "facet"])
    box_lo, box_hi = LS.min(axis=0) - GAP_CAP, LS.max(axis=0) + GAP_CAP
    us_nf = USL != "facet"
    up_f = ULAB == "facet"

    def lookup(P):
        idx = np.floor(P / H).astype(int) - low.i0
        ok = np.all((idx >= 0) & (idx < np.array(lab_grid.shape)), axis=1)
        out = np.zeros(len(P), np.int8)
        j = idx[ok]
        out[ok] = lab_grid[j[:, 0], j[:, 1], j[:, 2]]
        return out, idx, ok

    angles = np.arange(-math.ceil(rng), math.ceil(rng) + 1e-9, 1.0)
    angles = angles[np.abs(angles) <= rng + 1e-9]
    rows = []
    cut_up_nf = np.zeros(len(UP), bool)
    cut_up_f = np.zeros(len(UP), bool)
    cut_low = np.zeros(lab_grid.shape, bool)
    for a in angles:
        lab, idx, ok = lookup(ax.rot(UP, a))
        hit = lab > 0
        hit_nf = (lab == 1) & ~up_f
        cut_up_nf |= hit_nf
        cut_up_f |= hit & ~hit_nf
        j = idx[ok & hit_nf]
        cut_low[j[:, 0], j[:, 1], j[:, 2]] = True
        RS = ax.rot(US, a)
        near = np.all((RS > box_lo) & (RS < box_hi), axis=1)
        d_all = t_all.query(RS[near], distance_upper_bound=GAP_CAP)[0].min() if near.any() else np.inf
        d_nf = t_nf.query(RS[near & us_nf], distance_upper_bound=GAP_CAP)[0].min() if (near & us_nf).any() else np.inf
        rows.append({"angle_deg": float(a), "min_gap_all_mm": float(min(d_all, GAP_CAP)), "min_gap_after_facet_removal_mm": float(min(d_nf, GAP_CAP)),
                     "overlap_all_mm3": float(hit.sum() * H ** 3), "overlap_after_facet_removal_mm3": float(hit_nf.sum() * H ** 3)})

    def first_contact(key_gap, key_ov, sign):
        base = [r for r in rows if r["angle_deg"] == 0][0][key_ov]
        for r in sorted([r for r in rows if r["angle_deg"] * sign >= 0], key=lambda r: abs(r["angle_deg"])):
            if r["angle_deg"] == 0:
                continue
            if r[key_gap] < CONTACT or r[key_ov] > base:
                return r["angle_deg"]
        return None

    v3 = H ** 3
    by_region = {reg: float((cut_up_nf & (ULAB == reg)).sum() * v3) for reg in ("spinous", "lamina", "transverse")}
    zero = [r for r in rows if r["angle_deg"] == 0][0]
    return {"upper_vertebrae": ups, "lower_vertebrae": los, "range_each_way_deg": rng,
            "overlap_at_0deg_mm3": zero["overlap_all_mm3"], "gap_at_0deg_mm": zero["min_gap_all_mm"],
            "gap_at_0deg_after_facet_removal_mm": zero["min_gap_after_facet_removal_mm"],
            "first_contact_deg": {"positive": first_contact("min_gap_all_mm", "overlap_all_mm3", 1),
                                  "negative": first_contact("min_gap_all_mm", "overlap_all_mm3", -1)},
            "first_contact_after_facet_removal_deg": {
                "positive": first_contact("min_gap_after_facet_removal_mm", "overlap_after_facet_removal_mm3", 1),
                "negative": first_contact("min_gap_after_facet_removal_mm", "overlap_after_facet_removal_mm3", -1)},
            "facet_interference_upper_mm3": float(cut_up_f.sum() * v3),
            "facet_region_bone_upper_mm3": float(up_f.sum() * v3),
            "cut_from_upper_after_facets_mm3": float(cut_up_nf.sum() * v3), "cut_from_upper_by_region_mm3": by_region,
            "or_cut_from_lower_after_facets_mm3": float(cut_low.sum() * v3),
            "per_angle": rows}


def jog(geo, lev, ax, rng):
    L = geo.lv[lev]
    tu, tl = geo.tips[L["upper"]], geo.tips[L["lower"]]
    out = {"upper_tip_mm": tu, "lower_tip_mm": tl, "lateral_offset_at_0deg_mm": float(tu[2] - tl[2])}
    for a in REPORT_ANGLES + [rng]:
        t = ax.rot(tu[None], a)[0]
        out[f"jog_mm_at_{a:g}deg"] = float(abs((t[2] - tl[2]) - (tu[2] - tl[2])))
    return out


# ----------------------------------------------------------------------------------------------------------------- 6. cage room

def cage_room(geo, lev, ax, parts):
    wall = geo.lv[lev]["local"]["posterior_wall_ap_mm"]
    tot, front, behind = 0.0, 0.0, 0.0
    for p in parts:
        if p["role"] == "shaft":
            continue
        R = p["r_out"]
        c = ax.O + 0.5 * (p["s0"] + p["s1"]) * ax.u
        half = np.array([R + abs(p["s1"] - p["s0"])] * 3)
        lo = np.floor((c - half) / H).astype(int)
        hi = np.ceil((c + half) / H).astype(int)
        g = np.stack(np.meshgrid(*[np.arange(a, b) for a, b in zip(lo, hi)], indexing="ij"), -1).reshape(-1, 3)
        P = (g + 0.5) * H
        s, r = ax.sr(P)
        inp = (s >= p["s0"]) & (s <= p["s1"]) & (r >= p["r_in"]) & (r <= R)
        P = P[inp]
        out = ~geo.block.has(P)
        ap = geo.local(lev, P)[:, 0]
        tot += out.sum() * H ** 3
        front += (out & (ap > wall)).sum() * H ** 3
        behind += (out & (ap <= wall)).sum() * H ** 3
    cav = json.loads(CAGE.read_text(encoding="utf-8"))["cover"]["7"]["volumes"]["t0"]["cavity_l"]
    return {"outside_bone_ml": tot / 1000, "outside_bone_in_front_of_canal_ml": front / 1000, "outside_bone_behind_canal_front_ml": behind / 1000,
            "inside_cage_zone_l": cav, "share_of_inside_cage_zone_pct": 100 * front / 1e6 / cav}


def harmonia_note():
    txt = " ".join(p.read_text(encoding="utf-8") for p in sorted(FITOUTS.glob("*.yaml")) + sorted(SPLITS.glob("*.yaml")))
    has_pos = any(k in txt for k in ("position_mm", "origin_mm", "centre_mm", "center_mm", "location_mm"))
    return {"fitouts_list_positions": has_pos,
            "note": ("bodyplan fit-outs and splits list positions" if has_pos else
                     "bodyplan/fitouts and bodyplan/splits list volumes and stand-in envelopes (e.g. spine actuator cylinder 90 x 81.5 mm, "
                     "zone inside-cage) but no positions: nearest-point distances to Harmonia's tenants cannot be computed")}


# ----------------------------------------------------------------------------------------------------------------- evaluation

def gates(dep_parts, vis, skin, ribs):
    g = {
        "skin_offset_5mm": {"value_mm": skin["min_to_skin_mm"], "criterion": f">= {SKIN_OFFSET} mm from the skin mesh and inside it",
                            "pass": bool(skin["min_to_skin_mm"] >= SKIN_OFFSET and skin["axis_point_inside_skin"])},
        "not_visible_behind_spinous_transverse_envelope": {"value_mm": vis["visible_max_mm"], "area_mm2": vis["visible_area_mm2"],
                                                            "criterion": f"visible_max_mm <= {VIS_TOL} (one raster pixel)",
                                                            "pass": bool(vis["visible_max_mm"] <= VIS_TOL)},
        "rib_clearance_1mm": {"value_mm": min(ribs.values()), "criterion": f">= {RIB_MIN} mm [design], every part to every rib 5..12",
                              "pass": bool(min(ribs.values()) >= RIB_MIN)},
    }
    g["all_pass"] = all(v["pass"] for v in g.values() if isinstance(v, dict))
    g["departure_from_outline_mm_reported_not_gated"] = max((d.get("departure_mm", 0.0) for d in dep_parts.values()), default=0.0)
    return g


def eval_option(geo, bv, lev, ax, opt, prof):
    parts = parts_of(opt)
    dep = {p["name"]: departure(prof, p) for p in parts}
    P = np.vstack([part_samples(ax, p) for p in parts])
    vis, _, _ = bv.assess(P)
    skin = skin_check(geo, ax, parts)
    ribs = rib_clearance(geo, ax, parts)
    return parts, dep, vis, skin, ribs


def headline(dep, vis, skin, ribs, sw=None):
    h = {"max_departure_mm": max((d.get("departure_mm", 0.0) for d in dep.values()), default=0.0),
         "max_outside_body_mm": max((max(d.get(f"outside_body_{k}_mm", -99) for k in ("front", "right", "back", "left")) for d in dep.values()),
                                    default=None),
         "departure_volume_ml": sum(d.get("departure_volume_ml", 0.0) for d in dep.values()),
         "visible_max_mm": vis["visible_max_mm"], "outside_silhouette_max_mm": vis["outside_silhouette_max_mm"],
         "min_to_skin_mm": skin["min_to_skin_mm"], "min_rib_clearance_mm": min(ribs.values()),
         "worst_rib": min(ribs, key=ribs.get)}
    if sw is not None:
        h["first_contact_after_facet_removal_deg"] = sw["first_contact_after_facet_removal_deg"]
        h["cut_from_upper_after_facets_mm3"] = sw["cut_from_upper_after_facets_mm3"]
    return h


def run(design_path, levels=None, sensitivity=True, figures=True, write=True, quiet=False):
    geo = Geo()
    design = json.loads(Path(design_path).read_text(encoding="utf-8"))
    bv = BackView(geo)
    topo = rib_topology(geo)
    rel = Path(design_path).resolve()
    try:
        rel = rel.relative_to(G)
    except ValueError:
        rel = Path(design_path).name
    out = {"schema": "dg-007-twist-fit/1", "generated_by": "experiments/dg-007-spine-column-r3/package/scripts/twist_fit.py",
           "design_file": str(rel).replace("\\", "/"), "design_status": design.get("status"),
           "frame": "mm; global x anterior, y up, z right; s along axis_dir from O; twist positive about +axis_dir (front turns left)",
           "inputs_sha12": geo.hashes,
           "method": {"voxel_mm": H, "surface_sample_mm": SAMPLE, "outline_ray_deg": RAY_DEG, "outline_ray_step_mm": RAY_DR,
                      "outline_gap_bridged_mm": BRIDGE, "silhouette_pixel_mm": PIX, "visible_tolerance_mm": VIS_TOL, "contact_mm": CONTACT,
                      "rib_head_contact_mm": HEAD_CONTACT, "facet_region_radius_mm": FACET_R, "sleeve_margin_mm": SLEEVE_MARGIN,
                      "hub_wall_mm": HUB_WALL, "mesh_decimation_mm": 2.0,
                      "error_note": "meshes decimated to 2.0 mm: surfaces are good to about +/-1 mm; voxel and raster add +/-0.25 mm; "
                                    "all [design], chosen before results"},
           "rib_topology": {k: {"head_touches_mm": t["head_touches"], "front_joins_cartilage": t["front_joins_cartilage"],
                                "front_gap_to_cartilage_mm": t["front_gap_to_cartilage_mm"]} for k, t in sorted(topo.items())},
           "harmonia": harmonia_note(), "levels": {}}
    levels = levels or LEVELS
    ranking = []
    for lev in levels:
        L = design["levels"][lev]
        ax = axis_of(geo, lev, L)
        rng = float(L["range_each_way_deg"])
        e_mm = float(L.get("axis_uncertainty_mm") or DEFAULT_UNC_MM)
        a_deg = float(L.get("axis_uncertainty_deg") or DEFAULT_UNC_DEG)
        allparts = [parts_of(o) for o in L["options"]]
        s_lo = min(p["s0"] for ps in allparts for p in ps) - 1
        s_hi = max(p["s1"] for ps in allparts for p in ps) + 1
        body_c = {v: geo.body_centre(v, lev) for v in (geo.lv[lev]["upper"], geo.lv[lev]["lower"])}
        lo_ = {"axis": {"O_mm": ax.O, "axis_dir": ax.u, "e_ap": ax.e_ap, "e_ml": ax.e_ml, "range_each_way_deg": rng,
                        "uncertainty_mm": e_mm, "uncertainty_deg": a_deg,
                        "body_centres_mm": body_c,
                        "axis_miss_of_body_centres_mm": {v: float(ax.sr(c[None])[1][0]) for v, c in body_c.items()}},
               "upper_piece": f"{geo.lv[lev]['upper']} and above", "lower_piece": f"{geo.lv[lev]['lower']} and below",
               "ribs_crossing": rib_crossing(geo, topo, lev, ax, rng), "options": {}, "sensitivity": {}}
        vars_ = variants(ax, e_mm, a_deg) if sensitivity else {"nominal": ax}
        for vn, vax in vars_.items():
            if not quiet:
                print(f"[{lev}] axis {vn}", flush=True)
            prof = outline_profiles(geo, vax, s_lo, s_hi)
            sw = sweep(geo, lev, vax, rng)
            if vn == "nominal":
                lo_["sweep"] = sw
                lo_["jog"] = jog(geo, lev, vax, rng)
                lo_["_prof"] = prof
            for opt in L["options"]:
                parts, dep, vis, skin, ribs = eval_option(geo, bv, lev, vax, opt, prof)
                if vn == "nominal":
                    g = gates(dep, vis, skin, ribs)
                    lo_["options"][opt["id"]] = {"kind": opt["kind"], "parts": parts, "outline": dep, "visibility": vis, "skin": skin,
                                                 "rib_clearance_per_part": rib_clearance(geo, vax, parts, per_part=True)[1],
                                                 "rib_clearance_mm": ribs, "cage_room": cage_room(geo, lev, vax, parts), "gates": g,
                                                 "headline": headline(dep, vis, skin, ribs, sw)}
                else:
                    g = gates(dep, vis, skin, ribs)
                    lo_["sensitivity"].setdefault(opt["id"], {})[vn] = dict(headline(dep, vis, skin, ribs, sw), all_gates_pass=g["all_pass"])
        for oid, o in lo_["options"].items():
            sens = lo_["sensitivity"].get(oid, {})
            if sens:
                keys = ["max_departure_mm", "visible_max_mm", "min_rib_clearance_mm", "min_to_skin_mm", "cut_from_upper_after_facets_mm3"]
                o["sensitivity_range"] = {k: [min(v[k] for v in sens.values()), max(v[k] for v in sens.values())] for k in keys}
                o["sensitivity_range"]["variants_passing_all_gates"] = sum(v["all_gates_pass"] for v in sens.values())
                o["sensitivity_range"]["variants_passing_names"] = sorted(k for k, v in sens.items() if v["all_gates_pass"])
                o["sensitivity_range"]["variants"] = len(sens)
            gs = o["gates"]
            ranking.append({"level": lev, "option": oid, "kind": o["kind"],
                            "gates_passed": sum(1 for v in gs.values() if isinstance(v, dict) and v["pass"]),
                            "max_departure_mm": o["headline"]["max_departure_mm"],
                            "min_rib_clearance_mm": o["headline"]["min_rib_clearance_mm"],
                            "visible_max_mm": o["headline"]["visible_max_mm"],
                            "cut_from_upper_after_facets_mm3": lo_["sweep"]["cut_from_upper_after_facets_mm3"]})
        out["levels"][lev] = lo_
    # ranking [design, fixed before results]: most gates passed, then smallest departure, then largest rib clearance, then smallest cut
    ranking.sort(key=lambda r: (-r["gates_passed"], round(r["max_departure_mm"], 1), -r["min_rib_clearance_mm"], r["cut_from_upper_after_facets_mm3"]))
    for i, r in enumerate(ranking):
        r["rank"] = i + 1
    out["ranking"] = ranking
    out["ranking_rule"] = ("[design] most gates passed, then smallest max departure from the outline (0.1 mm bins), then largest rib "
                           "clearance, then smallest cut for the full sweep")
    images = []
    if figures:
        images = draw_all(geo, bv, design, out, FIGDIR, quiet=quiet)
    out["images"] = sorted(images)
    profs = {lev: out["levels"][lev].pop("_prof") for lev in out["levels"]}
    res = r4(out)
    if write:
        (DATA / "twist_fit.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        FIGDIR.mkdir(parents=True, exist_ok=True)
        write_tables(res, FIGDIR / "fit-tables.md")
    res["_profs"] = profs
    return res


# ----------------------------------------------------------------------------------------------------------------- views

def _mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 14, "axes.titlesize": 17, "axes.labelsize": 14, "legend.fontsize": 13, "figure.facecolor": "white",
                         "savefig.facecolor": "white", "axes.facecolor": "white"})
    return plt


def _rgb(c):
    from matplotlib.colors import to_rgb
    return np.array(to_rgb(c) if isinstance(c, str) else c, float)


def _cam(f, up=(0, 1, 0)):
    f = unit(f)
    right = unit(np.cross(f, up))
    return f, right, np.cross(right, f)


def render(ax, items, f, up=(0, 1, 0), lw=0.25):
    """Orthographic painter's render. items: (V, F, colour, alpha). Returns proj(P) -> (n, 2)."""
    from matplotlib.collections import PolyCollection
    f, right, upv = _cam(f, up)
    L = unit(-f + 0.7 * upv - 0.4 * right)
    polys, depth, cols = [], [], []
    for V, F, c, alpha in items:
        if len(F) == 0:
            continue
        T = V[F]
        n, _ = ml.face_normals(V, F)
        sh = 0.42 + 0.58 * np.abs(n @ L)
        rgb = np.clip(_rgb(c)[None, :] * sh[:, None], 0, 1)
        polys.append(np.stack([T @ right, T @ upv], axis=-1))
        depth.append(T.mean(axis=1) @ f)
        cols.append(np.hstack([rgb, np.full((len(F), 1), alpha)]))
    polys, depth, cols = np.vstack(polys), np.concatenate(depth), np.vstack(cols)
    o = np.argsort(-depth, kind="stable")
    ax.add_collection(PolyCollection(polys[o], facecolors=cols[o], edgecolors=cols[o], linewidths=lw))
    ax.set_aspect("equal")
    return lambda P: np.stack([np.asarray(P) @ right, np.asarray(P) @ upv], axis=-1)


def _lighten(c, k=0.5):
    return 1 - (1 - _rgb(c)) * k


def _scalebar(ax, x, y, length=20, txt=None):
    ax.plot([x, x + length], [y, y], color="k", lw=4, solid_capstyle="butt")
    ax.text(x + length / 2, y + 3, txt or f"{length:g} mm", ha="center", va="bottom", fontsize=13)


def _legend(ax, entries, loc="upper right", anchor=None, ncol=1):
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    h = []
    for lab, c, kind in entries:
        h.append(Line2D([0], [0], color=c, lw=2.5, ls=kind) if kind in ("-", "--", "-.", ":") else Patch(facecolor=c, edgecolor="k", label=lab))
        h[-1].set_label(lab)
    if anchor is not None:
        ax.legend(handles=h, loc=loc, bbox_to_anchor=anchor, ncol=ncol, framealpha=0.92)
    else:
        ax.legend(handles=h, loc=loc, framealpha=0.92, ncol=ncol)


def part_items(ax_, parts, upper_rot=0.0):
    out = []
    for p in parts:
        V, F = ml.cylinder_mesh(ax_.O, ax_.u, ax_.e_ap, p["s0"], p["s1"], p["r_out"], p["r_in"])
        if upper_rot and p["piece"] == "upper":
            V = ax_.rot(V, upper_rot)
        out.append((V, F, COL[p["role"]], 1.0))
    return out


def _vcentres(geo, lev):
    if not hasattr(geo, "_vc"):
        geo._vc = {}
    if lev not in geo._vc:
        geo._vc[lev] = {v: geo.body_centre(v, lev) for v in RENDER_VERTS}
    return geo._vc[lev]


def draw_side(ax, geo, lev, a, parts, title=True, compact=False):
    from matplotlib.collections import LineCollection
    from matplotlib.patches import Polygon
    nrm = a.e_ml
    items = []
    for v in RENDER_VERTS:
        V, F = geo.v[v]
        V2, F2 = ml.crop(V, F, lambda c: (c - a.O) @ nrm < 0)
        items.append((V2, F2, _lighten(COL[geo.piece(v, lev)], 0.55), 1.0))
    proj = render(ax, items, -nrm, lw=0.2)
    for v in RENDER_VERTS:
        sg = ml.slice_mesh(*geo.v[v], a.O, nrm)
        if len(sg):
            ax.add_collection(LineCollection(proj(sg.reshape(-1, 3)).reshape(-1, 2, 2), colors="k", linewidths=1.6))
    for k, m in geo.d.items():
        sg = ml.slice_mesh(*m, a.O, nrm)
        if len(sg):
            ax.add_collection(LineCollection(proj(sg.reshape(-1, 3)).reshape(-1, 2, 2), colors="#7f8fa6", linewidths=1.0))
    sk = ml.slice_mesh(*geo.skin, a.O, nrm)
    ys = a.O[1]
    sk = sk[(np.abs(sk[:, :, 1].mean(axis=1) - ys) < 150)]
    ax.add_collection(LineCollection(proj(sk.reshape(-1, 3)).reshape(-1, 2, 2), colors=COL["skin"], linewidths=2.2))
    order = {"sleeve": 0, "housing": 0, "bearing": 1, "hub": 2, "shaft": 3}
    for p in sorted(parts, key=lambda p: order[p["role"]]):
        for sg in (1, -1):
            q = [a.O + p["s0"] * a.u + sg * p["r_in"] * a.e_ap, a.O + p["s1"] * a.u + sg * p["r_in"] * a.e_ap,
                 a.O + p["s1"] * a.u + sg * p["r_out"] * a.e_ap, a.O + p["s0"] * a.u + sg * p["r_out"] * a.e_ap]
            ax.add_patch(Polygon(proj(np.array(q)), closed=True, facecolor=COL[p["role"]], edgecolor="k", lw=0.8, alpha=0.95, zorder=5))
    axl = proj(np.array([a.O - 90 * a.u, a.O + 120 * a.u]))
    ax.plot(axl[:, 0], axl[:, 1], color=COL["axis"], ls="-.", lw=1.6, zorder=6)
    dn = geo.frame(lev)[2]
    dap = unit(a.e_ap - (a.e_ap @ dn) * dn)
    jp = proj(np.array([a.O - 30 * dap, a.O + 30 * dap]))
    ax.plot(jp[:, 0], jp[:, 1], color="#c0392b", ls=":", lw=2.2, zorder=6)
    vc = _vcentres(geo, lev)
    for v, c in vc.items():
        q = proj(c[None] + 24 * a.e_ap[None])[0]
        if abs(c[1] - ys) < 105:
            ax.text(q[0], q[1], v, fontsize=14 if not compact else 12, va="center", ha="left", color="#222", zorder=7, clip_on=True,
                    bbox=dict(fc="white", ec="none", alpha=0.7, pad=1))
    sx = proj(sk.reshape(-1, 3))
    band = np.abs(sk.reshape(-1, 3)[:, 1] - ys) < 110
    x0, x1 = sx[band, 0].min() - 8, sx[band, 0].max() + 8
    y0, y1 = proj(a.O[None])[0, 1] - 105, proj(a.O[None])[0, 1] + 125
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.text(x1 - 4, y0 + 6, "FRONT (chest) →", ha="right", va="bottom", fontsize=14, weight="bold")
    ax.text(x0 + 4, y0 + 6, "← BACK", ha="left", va="bottom", fontsize=14, weight="bold")
    _scalebar(ax, x0 + 6, y1 - 14)
    ax.set_xticks([])
    ax.set_yticks([])
    if title:
        ax.set_title(f"Twist joint at {lev}: side view, cut through the middle of the spine")
    ents = [(p_["name"], COL[p_["role"]], "patch") for p_ in parts if p_["role"] != "bearing"]
    ents += [("bearings" if sum(p_["role"] == "bearing" for p_ in parts) > 1 else "bearing ring", COL["bearing"], "patch"),
             (f"upper piece ({lev.split('/')[0]} and up)", _lighten(COL["upper"], 0.55), "patch"),
             ("lower piece", _lighten(COL["lower"], 0.55), "patch"), ("bone cut line", "k", "-"), ("skin", COL["skin"], "-"),
             ("twist axis", COL["axis"], "-."), ("joint plane", "#c0392b", ":")]
    if not compact:
        _legend(ax, ents, loc="upper right")
    return proj


def draw_back(ax, geo, bv, lev, a, parts, rot=0.0, ribs=True, housing=True, title=None, tips=False, compact=False):
    items = []
    for v in RENDER_VERTS:
        V, F = geo.v[v]
        V2, F2 = ml.crop(V, F, lambda c: c[:, 0] < a.O[0] + 15)
        if rot and geo.piece(v, lev) == "upper":
            V2 = a.rot(V2, rot)
        items.append((V2, F2, COL[geo.piece(v, lev)], 1.0))
    if ribs:
        for k, (V, F) in geo.ribs.items():
            V2, F2 = ml.crop(V, F, lambda c: (np.abs(c[:, 2] - a.O[2]) < 105) & (c[:, 0] < a.O[0] + 10) & (np.abs(c[:, 1] - a.O[1]) < 140))
            if len(F2):
                items.append((V2, F2, COL["rib"], 1.0))
    proj = render(ax, items, (1, 0, 0), lw=0.2)
    if housing:
        P = np.vstack([part_samples(a, p) for p in parts])
        _, hm, vis = bv.assess(P)
        img = np.zeros(hm.shape + (4,))
        img[hm] = list(_rgb(COL["hidden"])) + [0.45]
        img[vis] = list(_rgb(COL["visible"])) + [0.95]
        ext = [bv.z0, bv.z0 + bv.shape[0] * PIX, bv.y0, bv.y0 + bv.shape[1] * PIX]
        ax.imshow(np.transpose(img, (1, 0, 2)), origin="lower", extent=ext, zorder=5, interpolation="nearest")
        zs = bv.z0 + (np.arange(bv.shape[0]) + 0.5) * PIX
        yy = bv.y0 + (np.arange(bv.shape[1]) + 0.5) * PIX
        ax.contour(zs, yy, hm.T.astype(float), levels=[0.5], colors=[COL["hidden"]], linewidths=2.0, zorder=6)
    if tips:
        T = []
        for v in RENDER_VERTS:
            t = geo.tips[v]
            if rot and geo.piece(v, lev) == "upper":
                t = a.rot(t[None], rot)[0]
            T.append(t)
        T = np.array(T)
        q = proj(T)
        ax.plot(q[:, 0], q[:, 1], "-o", color="k", ms=7, lw=1.5, zorder=8)
        for v, qq in zip(RENDER_VERTS, q):
            ax.text(qq[0] + 3, qq[1], v, fontsize=12, va="center", zorder=8, clip_on=True, bbox=dict(fc="white", ec="none", alpha=0.7, pad=1))
    c = proj(a.O[None])[0]
    axl = proj(np.array([a.O - 90 * a.u, a.O + 120 * a.u]))
    ax.plot(axl[:, 0], axl[:, 1], color=COL["axis"], ls="-.", lw=1.4, zorder=7)
    ax.set_xlim(c[0] - 88, c[0] + 88)
    ax.set_ylim(c[1] - 105, c[1] + 120)
    ax.text(c[0] - 84, c[1] - 100, "person's LEFT", ha="left", va="bottom", fontsize=13, weight="bold")
    ax.text(c[0] + 84, c[1] - 100, "person's RIGHT", ha="right", va="bottom", fontsize=13, weight="bold")
    _scalebar(ax, c[0] - 82, c[1] + 104)
    ax.set_xticks([])
    ax.set_yticks([])
    if title:
        ax.set_title(title)
    if housing and not compact:
        _legend(ax, [("housing, hidden under the bony envelope", COL["hidden"], "patch"),
                     ("housing standing behind the envelope (would show)", COL["visible"], "patch"),
                     ("upper piece", COL["upper"], "patch"), ("lower piece", COL["lower"], "patch"), ("ribs", COL["rib"], "patch"),
                     ("twist axis", COL["axis"], "-.")], loc="upper center", anchor=(0.5, -0.01), ncol=2)
    return proj


def draw_top(ax, geo, lev, a, parts, s, title=True, compact=False):
    from matplotlib.collections import LineCollection
    from matplotlib.patches import Wedge
    C = a.O + s * a.u
    to2 = lambda P: np.stack([(np.asarray(P) - C) @ a.e_ml, (np.asarray(P) - C) @ a.e_ap], axis=-1)
    near = {}
    for v in VERTS:
        sg = ml.slice_mesh(*geo.v[v], C, a.u)
        if len(sg):
            q = to2(sg.reshape(-1, 3)).reshape(-1, 2, 2)
            ax.add_collection(LineCollection(q, colors="k", linewidths=2.0, zorder=3))
            near[v] = int((np.linalg.norm(q.reshape(-1, 2), axis=1) < 25).sum())
    for k, m in geo.d.items():
        sg = ml.slice_mesh(*m, C, a.u)
        if len(sg):
            ax.add_collection(LineCollection(to2(sg.reshape(-1, 3)).reshape(-1, 2, 2), colors="#7f8fa6", linewidths=1.2, zorder=3))
    for k, (V, F) in geo.ribs.items():
        sg = ml.slice_mesh(V, F, C, a.u)
        if len(sg):
            q = to2(sg.reshape(-1, 3)).reshape(-1, 2, 2)
            ax.add_collection(LineCollection(q, colors="#a0522d", linewidths=2.2, zorder=3))
            m_ = q.reshape(-1, 2)
            m_ = m_[np.linalg.norm(m_, axis=1) < 60]
            if len(m_) > 3:
                ctr = m_.mean(axis=0)
                ax.text(ctr[0] + (6 if ctr[0] > 0 else -6), ctr[1] + 7, f"rib {k[1:]} {'R' if k[0] == 'R' else 'L'}", color="#a0522d",
                        fontsize=12 if compact else 13, ha="left" if ctr[0] > 0 else "right", zorder=9,
                        bbox=dict(fc="white", ec="none", alpha=0.75, pad=1))
    sk = ml.slice_mesh(*geo.skin, C, a.u)
    if len(sk):
        ax.add_collection(LineCollection(to2(sk.reshape(-1, 3)).reshape(-1, 2, 2), colors=COL["skin"], linewidths=2.2, zorder=3))
    for p in sorted(parts, key=lambda p: -p["r_out"]):
        if p["s0"] <= s <= p["s1"]:
            ax.add_patch(Wedge((0, 0), p["r_out"], 0, 360, width=p["r_out"] - p["r_in"], facecolor=COL[p["role"]], edgecolor="k",
                               lw=0.8, alpha=0.55, zorder=4))
    ax.plot([0], [0], "+", color="k", ms=14, mew=2, zorder=6)
    L = geo.lv[lev]["local"]["canal"]
    cl = (L.get("upper") or L.get("lower"))["centre_local"]
    c0, ap_, n_, ml_ = geo.frame(lev)
    cg = c0 + cl[0] * ap_ + cl[2] * ml_
    q = to2(cg[None])[0]
    ax.text(q[0], q[1] - 2, "canal", ha="center", va="top", fontsize=12, color="#444", zorder=9)
    ax.set_aspect("equal")
    ax.set_xlim(-72, 72)
    ax.set_ylim(-92, 58)
    ax.text(0, 55, "FRONT", ha="center", va="top", fontsize=14, weight="bold")
    ax.text(0, -90, "BACK", ha="center", va="bottom", fontsize=14, weight="bold")
    ax.text(-70, -2, "L", fontsize=16, weight="bold", va="center")
    ax.text(70, -2, "R", fontsize=16, weight="bold", va="center", ha="right")
    _scalebar(ax, -68, 44)
    ax.set_xticks([])
    ax.set_yticks([])
    vin = max(near, key=near.get) if near else "?"
    if title:
        ax.set_title(f"{title} ({s:.0f} mm up, in {vin})" if compact else f"{title} ({s:.0f} mm above the joint, through {vin})" if isinstance(title, str) else
                     f"Twist joint at {lev}: top view, cut {s:.0f} mm above the joint (through {vin})")
    return vin


def draw_three_quarter(ax, geo, lev, a, parts, title=True):
    f = unit(np.array([0.45, -0.42, -0.79]))
    items = []
    for v in RENDER_VERTS:
        V, F = geo.v[v]
        V2, F2 = ml.crop(V, F, lambda c: (c - a.O) @ a.e_ml < 0)
        items.append((V2, F2, COL[geo.piece(v, lev)], 1.0))
    for k, (V, F) in geo.ribs.items():
        if k[0] != "L":
            continue
        V2, F2 = ml.crop(V, F, lambda c: (np.abs(c[:, 2] - a.O[2]) < 95) & (np.abs(c[:, 1] - a.O[1]) < 130))
        if len(F2):
            items.append((V2, F2, COL["rib"], 1.0))
    items += part_items(a, parts)
    proj = render(ax, items, f, lw=0.2)
    S = geo.ss[np.abs(geo.ss[:, 1] - a.O[1]) < 130]
    q = proj(S)
    lo = q.min(axis=0)
    ij = ((q - lo) / 1.0).astype(int)
    m = np.zeros(ij.max(axis=0) + 1, bool)
    m[ij[:, 0], ij[:, 1]] = True
    m = ndimage.binary_fill_holes(ndimage.binary_closing(m, iterations=3))
    xs, ys = lo[0] + np.arange(m.shape[0]), lo[1] + np.arange(m.shape[1])
    ax.contour(xs, ys, m.T.astype(float), levels=[0.5], colors=["#9a9a9a"], linewidths=1.5)
    c = proj(a.O[None])[0]
    ax.set_xlim(c[0] - 190, c[0] + 190)
    ax.set_ylim(c[1] - 150, c[1] + 160)
    ax.set_xticks([])
    ax.set_yticks([])
    if title:
        ax.set_title(f"Twist joint at {lev}: view from behind, right and above, right half of the spine cut away (skin outline grey)")
    _legend(ax, [(p["name"], COL[p["role"]], "patch") for p in parts] +
            [("upper piece", COL["upper"], "patch"), ("lower piece", COL["lower"], "patch"), ("left ribs", COL["rib"], "patch")],
            loc="lower right")


def _dg(v):
    return "none" if v is None else f"{v:g}"


def _lv_tag(lev):
    return lev.lower().replace("/", "-")


def _choose_options(design, out, lev):
    L = design["levels"][lev]
    ids = [o["id"] for o in L["options"]]
    rec = design.get("recommended") or {}
    two = None
    if rec.get("level") == lev and rec.get("option") in ids:
        two = rec["option"]
    if two is None:
        r2 = [r for r in out["ranking"] if r["level"] == lev and r["kind"] == "two_bearing_shaft"]
        two = r2[0]["option"] if r2 else None
    ring = next((o["id"] for o in L["options"] if o["kind"] == "thin_ring"), None)
    return [x for x in (two, ring) if x]


def draw_all(geo, bv, design, out, figdir, quiet=False):
    plt = _mpl()
    figdir.mkdir(parents=True, exist_ok=True)
    for old in figdir.glob("*.png"):
        old.unlink()
    names = []

    def save(fig, name):
        fig.savefig(figdir / name, dpi=150, bbox_inches="tight")
        plt.close(fig)
        names.append(name)
        if not quiet:
            print("  wrote", name, flush=True)

    comp = []
    for lev in out["levels"]:
        L = design["levels"][lev]
        lo = out["levels"][lev]
        a = axis_of(geo, lev, L)
        rng = float(L["range_each_way_deg"])
        chosen = _choose_options(design, out, lev)
        rows = []
        for oid in chosen:
            opt = next(o for o in L["options"] if o["id"] == oid)
            parts = parts_of(opt)
            res = lo["options"][oid]
            tag = f"{_lv_tag(lev)}_{oid}"
            fig, ax = plt.subplots(figsize=(12, 10.5))
            draw_side(ax, geo, lev, a, parts)
            ax.set_title(f"Twist joint at {lev}, {oid}: side view, cut through the middle of the spine")
            save(fig, f"{tag}_a-side.png")
            fig, ax = plt.subplots(figsize=(12, 13))
            vis = res["visibility"]
            draw_back(ax, geo, bv, lev, a, parts, title=(f"Twist joint at {lev}, {oid}: back view (what shows under the skin)\n"
                                                         f"housing stays {vis['min_depth_under_envelope_mm']:.1f} mm under the spinous/transverse "
                                                         f"envelope; sticks out {vis['outside_silhouette_max_mm']:.1f} mm sideways past the bone outline"))
            save(fig, f"{tag}_b-back.png")
            ss = [0.5 * (p["s0"] + p["s1"]) for p in parts if p["role"] == "bearing"]
            fig, axs = plt.subplots(1, len(ss), figsize=(18, 8.6) if len(ss) > 1 else (12, 10.5))
            axs = np.atleast_1d(axs)
            for i, (axx, s_) in enumerate(zip(axs, ss)):
                draw_top(axx, geo, lev, a, parts, s_, title=f"Cut at bearing {i + 1}" if len(ss) > 1 else "Cut at the ring", compact=len(ss) > 1)
            _legend(axs[-1], [(p["name"], COL[p["role"]], "patch") for p in parts] + [("vertebra and disc cut", "k", "-"),
                                                                                      ("rib cut", "#a0522d", "-"), ("skin", COL["skin"], "-")],
                    loc="lower right")
            fig.suptitle(f"Twist joint at {lev}, {oid}: top views, cut across the spine at each bearing", fontsize=18, y=0.99)
            fig.subplots_adjust(top=0.88, wspace=0.05)
            save(fig, f"{tag}_c-top.png")
            fig, ax = plt.subplots(figsize=(12, 10))
            draw_three_quarter(ax, geo, lev, a, parts)
            ax.set_title(f"Twist joint at {lev}, {oid}: view from behind, right and above\n(right half of the spine cut away; ribs: left side; grey line: skin outline)")
            save(fig, f"{tag}_d-3q.png")
            rows.append((oid, parts, res, ss))
        # e: neutral and full twist (bones only; option-independent apart from the outline, drawn for the first chosen option)
        parts0 = rows[0][1]
        fig, axs = plt.subplots(1, 2, figsize=(20, 12.5))
        jg = lo["jog"]
        draw_back(axs[0], geo, bv, lev, a, parts0, rot=0.0, ribs=False, housing=False, tips=True, title="neutral")
        draw_back(axs[1], geo, bv, lev, a, parts0, rot=rng, ribs=False, housing=False, tips=True,
                  title=f"upper piece turned {rng:g} deg (chest to the person's left)")
        fig.suptitle(f"Twist joint at {lev}: the row of spinous tips from behind, neutral and at full twist\n"
                     f"step between {geo.lv[lev]['upper']} and {geo.lv[lev]['lower']} tips: {jg['jog_mm_at_10deg']:.1f} mm at 10 deg, "
                     f"{jg['jog_mm_at_30deg']:.1f} mm at 30 deg, {jg[f'jog_mm_at_{rng:g}deg']:.1f} mm at {rng:g} deg", fontsize=18)
        save(fig, f"{_lv_tag(lev)}_e-twist-back.png")
        # f: overview
        fig, axs = plt.subplots(len(rows), 3, figsize=(30, 11 * len(rows)), gridspec_kw={"width_ratios": [1.15, 1.0, 1.0]})
        axs = np.atleast_2d(axs)
        for r, (oid, parts, res, ss) in enumerate(rows):
            draw_side(axs[r, 0], geo, lev, a, parts, title=False, compact=True)
            axs[r, 0].set_title(f"{oid}: side view, cut through the middle")
            draw_back(axs[r, 1], geo, bv, lev, a, parts, title=f"{oid}: back view (blue hidden, red shows)", compact=True)
            dep = res["outline"]
            worst = max(ss, key=lambda s_: max((d.get("departure_mm", 0) for n_, d in dep.items()
                                                 if any(p["name"] == n_ and p["s0"] <= s_ <= p["s1"] and p["role"] == "bearing" for p in parts)), default=0))
            draw_top(axs[r, 2], geo, lev, a, parts, worst, title=f"{oid}: top view, worst bearing", compact=True)
            h = res["headline"]
            g = res["gates"]
            txt = (f"{oid}:  sticks out of the bone outline {h['max_departure_mm']:.1f} mm  |  rib clearance {h['min_rib_clearance_mm']:.1f} mm "
                   f"({h['worst_rib']})  |  under the back envelope {res['visibility']['min_depth_under_envelope_mm']:.1f} mm  |  "
                   f"to skin {h['min_to_skin_mm']:.1f} mm  |  gates: skin {'pass' if g['skin_offset_5mm']['pass'] else 'FAIL'}, "
                   f"not visible {'pass' if g['not_visible_behind_spinous_transverse_envelope']['pass'] else 'FAIL'}, "
                   f"ribs {'pass' if g['rib_clearance_1mm']['pass'] else 'FAIL'}")
            axs[r, 0].text(0.0, -0.04, txt, transform=axs[r, 0].transAxes, fontsize=17, ha="left", va="top")
        _legend(axs[0, 0], [("shaft", COL["shaft"], "patch"), ("bearing", COL["bearing"], "patch"), ("sleeve / housing", COL["sleeve"], "patch"),
                            ("hub", COL["hub"], "patch"), ("skin", COL["skin"], "-"), ("twist axis", COL["axis"], "-.")], loc="upper right")
        sw = lo["sweep"]
        fc = sw["first_contact_after_facet_removal_deg"]
        fig.suptitle(f"Twist joint at {lev}: overview (upper piece {lo['upper_piece']}, lower piece {lo['lower_piece']}; range {rng:g} deg each way)\n"
                     f"spinous processes touch at {_dg(fc['positive'])} / {_dg(fc['negative'])} deg (facets removed); cut for full range "
                     f"{sw['cut_from_upper_after_facets_mm3']:.0f} mm3; spinous row step at full twist {lo['jog'][f'jog_mm_at_{rng:g}deg']:.1f} mm",
                     fontsize=21)
        fig.subplots_adjust(hspace=0.22, wspace=0.05, top=0.92 if len(rows) > 1 else 0.85)
        fig.savefig(figdir / f"{_lv_tag(lev)}_overview.png", dpi=75, bbox_inches="tight")
        plt.close(fig)
        names.append(f"{_lv_tag(lev)}_overview.png")
        comp.append((lev, a, rows[0]))
    # comparison sheet
    fig, axs = plt.subplots(2, len(comp), figsize=(10 * len(comp), 22))
    axs = np.atleast_2d(axs).reshape(2, len(comp))
    for i, (lev, a, (oid, parts, res, ss)) in enumerate(comp):
        draw_side(axs[0, i], geo, lev, a, parts, title=False, compact=True)
        axs[0, i].set_title(f"{lev}: {oid}", fontsize=20)
        draw_back(axs[1, i], geo, bv, lev, a, parts, title=None, compact=True)
        h = res["headline"]
        lo = out["levels"][lev]
        rng = lo["axis"]["range_each_way_deg"]
        fc = lo["sweep"]["first_contact_after_facet_removal_deg"]
        axs[1, i].text(0.0, -0.03, f"out of bone outline {h['max_departure_mm']:.1f} mm\nrib clearance {h['min_rib_clearance_mm']:.1f} mm ({h['worst_rib']})\n"
                                   f"under back envelope {res['visibility']['min_depth_under_envelope_mm']:.1f} mm\n"
                                   f"spinous contact at {_dg(fc['positive'])} / {_dg(fc['negative'])} deg\nspinous step at {rng:g} deg: "
                                   f"{lo['jog'][f'jog_mm_at_{rng:g}deg']:.1f} mm\nribs crossing: {', '.join(sorted(lo['ribs_crossing']))}",
                       transform=axs[1, i].transAxes, fontsize=17, ha="left", va="top")
    fig.suptitle("Twist joint: the three candidate levels side by side (top: side cut; bottom: back view, blue hidden, red would show)", fontsize=22)
    fig.subplots_adjust(hspace=0.08, wspace=0.04, top=0.95)
    fig.savefig(figdir / "comparison_levels.png", dpi=75, bbox_inches="tight")
    plt.close(fig)
    names.append("comparison_levels.png")
    return names


# ----------------------------------------------------------------------------------------------------------------- tables

def _f(x, nd=1):
    if x is None:
        return "n/a"
    if isinstance(x, bool):
        return "pass" if x else "FAIL"
    return f"{x:.{nd}f}"


def write_tables(res, path):
    L = res["levels"]
    lines = [f"# Twist joint fit: tables (generated by package/scripts/twist_fit.py; do not edit)", "",
             f"Design file: `{res['design_file']}` (status: {res['design_status']}). Every number below is read from "
             f"`package/data/twist_fit.json`; the key is named under each table. Meshes are the 2.0 mm decimated fits: about +/-1 mm on "
             f"every distance (`method.error_note`).", ""]
    rank = res["ranking"]
    best = rank[0]
    lines += ["## Plain summary", ""]
    s = []
    allpass = [r for r in rank if r["gates_passed"] == 3]
    deg = lambda v: "no contact within the range" if v is None else f"{v:g} deg"
    s.append(f"1. Best by the ranking rule: {best['option']} at {best['level']} ({best['gates_passed']} of 3 gates). "
             + ("No option passes all three gates at any level: every one fails the rib gate." if not allpass
                else f"{len(allpass)} option(s) pass all three gates."))
    worst_vis = max(o["headline"]["visible_max_mm"] for l in L.values() for o in l["options"].values())
    min_depth = min(o["visibility"]["min_depth_under_envelope_mm"] for l in L.values() for o in l["options"].values())
    min_skin = min(o["headline"]["min_to_skin_mm"] for l in L.values() for o in l["options"].values())
    nv = [(lev, k) for lev, l in L.items() for k, o in l["options"].items() if not o["gates"]["not_visible_behind_spinous_transverse_envelope"]["pass"]]
    ntot = sum(len(l["options"]) for l in L.values())
    s.append(f"2. Joe's visibility test: {ntot - len(nv)} of {ntot} options stay under the spinous/transverse envelope"
             + (f"; fails: {', '.join(f'{k} at {lev}' for lev, k in nv)} (stands {worst_vis:.1f} mm behind it)" if nv else "")
             + f". Closest to the skin: {min_skin:.1f} mm.")
    t = []
    for lev, l in L.items():
        two = [(k, o) for k, o in l["options"].items() if o["kind"] == "two_bearing_shaft"]
        if two:
            k, o = min(two, key=lambda t_: t_[1]["headline"]["max_departure_mm"])
            t.append(f"{lev} {k} {o['headline']['max_departure_mm']:.1f} mm")
    s.append("3. What sticks out: the smallest two-bearing set per level stands out of the vertebra outline by " + "; ".join(t)
             + " (mostly sideways past the vertebral body and back into the canal; table 2).")
    t = []
    for lev, l in L.items():
        k, o = min(l["options"].items(), key=lambda t_: -t_[1]["headline"]["min_rib_clearance_mm"])
        t.append(f"{lev} best {o['headline']['min_rib_clearance_mm']:.1f} mm ({k}, worst rib {o['headline']['worst_rib']})")
    s.append("4. Ribs: every housing runs into rib heads or necks: " + "; ".join(t) + ".")
    t = []
    for lev, l in L.items():
        sw = l["sweep"]
        fc = sw["first_contact_after_facet_removal_deg"]
        t.append(f"{lev} touch at {deg(fc['positive'])} / {deg(fc['negative'])}, cut {sw['cut_from_upper_after_facets_mm3']:.0f} mm3")
    s.append("5. Spinous processes over the full sweep, with the joint facets removed: " + "; ".join(t) + ".")
    s.append("6. Facet overlap to remove over the sweep (upper piece): " + "; ".join(
        f"{lev} {l['sweep']['facet_interference_upper_mm3']:.0f} mm3" for lev, l in L.items()) + ".")
    for lev, l in L.items():
        if lev != "T8/9" or not l["ribs_crossing"]:
            continue
        rng = l["axis"]["range_each_way_deg"]
        k9 = sorted(k for k in l["ribs_crossing"] if k[1:] == "9")
        if k9:
            r = l["ribs_crossing"][k9[0]]
            s.append(f"7. Rib 9 at a T8/9 joint: its head touches {', '.join(r['head_touches'])}; at {rng:g} deg the head would move "
                     f"{r[f'head_moves_if_rib_with_upper_mm_at_{rng:g}deg']:.1f} mm if the rib went with the upper piece, its front end "
                     f"{r[f'front_moves_if_rib_with_lower_mm_at_{rng:g}deg']:.1f} mm if it went with the lower (so it must flex or be jointed).")
    s.append("8. Ribs crossing the joint: " + "; ".join(f"{lev} {', '.join(sorted(l['ribs_crossing'])) or 'none'}" for lev, l in L.items()) + ".")
    jogs = []
    for lev, l in L.items():
        rng = l["axis"]["range_each_way_deg"]
        jogs.append(f"{lev} {l['jog'][f'jog_mm_at_{rng:g}deg']:.1f} mm at {rng:g} deg ({l['jog']['jog_mm_at_10deg']:.1f} mm at 10 deg)")
    s.append("9. The visible jog of the spinous row: " + "; ".join(jogs) + ".")
    s.append(f"10. Cage room: the housings take {min(o['cage_room']['outside_bone_in_front_of_canal_ml'] for l in L.values() for o in l['options'].values()):.1f} "
             f"to {max(o['cage_room']['outside_bone_in_front_of_canal_ml'] for l in L.values() for o in l['options'].values()):.1f} mL outside the bone in "
             f"front of the canal, against {next(iter(next(iter(L.values()))['options'].values()))['cage_room']['inside_cage_zone_l']:.2f} L in the inside-cage zone.")
    lines += s + [""]
    lines += ["## Fit per level and option (nominal axis)", "",
              "| level | option | gate: skin >= 5 mm | gate: not visible | gate: ribs >= 1 mm | out of bone outline mm (side) | under back envelope mm | "
              "to skin mm | worst rib clearance mm | cage room used mL | rank |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    rk = {(r["level"], r["option"]): r["rank"] for r in rank}
    for lev, l in L.items():
        for k, o in l["options"].items():
            g, h = o["gates"], o["headline"]
            sec = max(o["outline"].values(), key=lambda d: d.get("departure_mm", 0)).get("departure_sector")
            lines.append(f"| {lev} | {k} | {_f(g['skin_offset_5mm']['pass'])} | {_f(g['not_visible_behind_spinous_transverse_envelope']['pass'])} | "
                         f"{_f(g['rib_clearance_1mm']['pass'])} | {_f(h['max_departure_mm'])} ({sec}) | "
                         f"{_f(o['visibility']['min_depth_under_envelope_mm'])} | {_f(h['min_to_skin_mm'])} | {_f(h['min_rib_clearance_mm'])} "
                         f"({h['worst_rib']}) | {_f(o['cage_room']['outside_bone_in_front_of_canal_ml'])} | {rk[(lev, k)]} |")
    lines += ["", "Keys: `levels.<level>.options.<id>.gates`, `.headline`, `.visibility.min_depth_under_envelope_mm`, "
              "`.cage_room.outside_bone_in_front_of_canal_ml`, `ranking`.", ""]
    lines += ["## Each part against the vertebral body it sits in (mm; positive = stands outside, negative = bone wall left)", "",
              "| level | option | part | front | right | back | left | into canal | to lamina | out of whole outline | volume out mL | rib clearance (rib) |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for lev, l in L.items():
        for k, o in l["options"].items():
            for pn, d in o["outline"].items():
                lines.append(f"| {lev} | {k} | {pn} | {_f(d.get('outside_body_front_mm'))} | {_f(d.get('outside_body_right_mm'))} | "
                             f"{_f(d.get('outside_body_back_mm'))} | {_f(d.get('outside_body_left_mm'))} | {_f(d.get('canal_intrusion_mm'))} | "
                             f"{_f(d.get('lamina_clearance_mm'))} | {_f(d.get('departure_mm'))} | {_f(d.get('departure_volume_ml'))} | "
                             f"{_f(o['rib_clearance_per_part'][pn]['min_mm'])} ({o['rib_clearance_per_part'][pn]['worst_rib']}) |")
    lines += ["", "Keys: `levels.<level>.options.<id>.outline.<part>.*`, `.rib_clearance_per_part.<part>`. 'to lamina' negative = the part "
              "cuts into the lamina; rib clearance negative = the part's solid envelope runs that deep into the rib.", ""]
    lines += ["## Spinous processes and facets over the twist sweep", "",
              "| level | upper / lower bones | gap at 0 deg (facets removed) mm | first contact +/- deg (all) | first contact +/- deg (facets removed) | "
              "facet overlap to remove mm3 | cut from upper for full range mm3 (spinous / lamina / transverse) |", "|---|---|---|---|---|---|---|"]
    for lev, l in L.items():
        sw = l["sweep"]
        a, b = sw["first_contact_deg"], sw["first_contact_after_facet_removal_deg"]
        c = sw["cut_from_upper_by_region_mm3"]
        lines.append(f"| {lev} | {'+'.join(sw['upper_vertebrae'])} / {'+'.join(sw['lower_vertebrae'])} | {_f(sw['gap_at_0deg_after_facet_removal_mm'])} | "
                     f"{a['positive'] if a['positive'] is not None else 'none'} / {a['negative'] if a['negative'] is not None else 'none'} | "
                     f"{b['positive'] if b['positive'] is not None else 'none'} / {b['negative'] if b['negative'] is not None else 'none'} | {_f(sw['facet_interference_upper_mm3'], 0)} | "
                     f"{_f(sw['cut_from_upper_after_facets_mm3'], 0)} ({_f(c['spinous'], 0)} / {_f(c['lamina'], 0)} / {_f(c['transverse'], 0)}) |")
    lines += ["", "Keys: `levels.<level>.sweep.*`; per-degree gaps in `levels.<level>.sweep.per_angle`.", ""]
    lines += ["## Spinous row step (jog) and crossing ribs", "", "| level | jog at 10 / 20 / 30 deg mm | jog at full range mm | ribs crossing |",
              "|---|---|---|---|"]
    for lev, l in L.items():
        jg, rng = l["jog"], l["axis"]["range_each_way_deg"]
        lines.append(f"| {lev} | {_f(jg['jog_mm_at_10deg'])} / {_f(jg['jog_mm_at_20deg'])} / {_f(jg['jog_mm_at_30deg'])} | "
                     f"{_f(jg[f'jog_mm_at_{rng:g}deg'])} ({rng:g} deg) | {', '.join(sorted(l['ribs_crossing'])) or 'none'} |")
    lines += ["", "| level | rib | head touches | why it crosses | head moves if with upper, 10 / 20 / 30 / full deg, mm | front moves if with lower, mm |",
              "|---|---|---|---|---|---|"]
    for lev, l in L.items():
        rng = l["axis"]["range_each_way_deg"]
        for k, r in sorted(l["ribs_crossing"].items()):
            hs = " / ".join(_f(r[f"head_moves_if_rib_with_upper_mm_at_{a:g}deg"]) for a in REPORT_ANGLES + [rng])
            fs = " / ".join(_f(r[f"front_moves_if_rib_with_lower_mm_at_{a:g}deg"]) for a in REPORT_ANGLES + [rng])
            lines.append(f"| {lev} | {k} | {', '.join(r['head_touches'])} | {r['why']} | {hs} | {fs} |")
    lines += ["", "Keys: `levels.<level>.jog.*`, `levels.<level>.ribs_crossing.<rib>.*` (rib names: L/R and number).", ""]
    lines += ["## Sensitivity: axis moved and tilted (min to max over the variants)", "",
              "| level | option | variants | all gates pass in | out of outline mm | rib clearance mm | visible mm | to skin mm | cut mm3 |",
              "|---|---|---|---|---|---|---|---|---|"]
    for lev, l in L.items():
        for k, o in l["options"].items():
            sr = o.get("sensitivity_range")
            if not sr:
                continue
            fm = lambda key, nd=1: f"{_f(sr[key][0], nd)} to {_f(sr[key][1], nd)}"
            lines.append(f"| {lev} | {k} | {sr['variants']} | {sr['variants_passing_all_gates']} {', '.join(sr['variants_passing_names'])} | {fm('max_departure_mm')} | "
                         f"{fm('min_rib_clearance_mm')} | {fm('visible_max_mm')} | {fm('min_to_skin_mm')} | {fm('cut_from_upper_after_facets_mm3', 0)} |")
    lines += ["", f"Keys: `levels.<level>.options.<id>.sensitivity_range`, per variant `levels.<level>.sensitivity.<id>.<variant>` "
              f"(ap shift +/- axis_uncertainty_mm, sagittal and coronal tilt +/- axis_uncertainty_deg).", ""]
    lines += ["## Harmonia's cage zone", "", f"{res['harmonia']['note']} (`harmonia.note`). Inside-cage zone: "
              f"{_f(next(iter(next(iter(L.values()))['options'].values()))['cage_room']['inside_cage_zone_l'], 3)} L "
              f"(`levels.*.options.*.cage_room.inside_cage_zone_l`, from data/skeleton/cage_cover.json cover 7, t0).", ""]
    lines += ["## Images", ""] + [f"- `twist-fit/{n}`" for n in res.get("images", [])] + [""]
    path.write_text("\n".join(lines), encoding="utf-8")


def default_design():
    return DESIGN_FINAL if DESIGN_FINAL.exists() else DESIGN_PROV


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--design")
    ap.add_argument("--make-provisional", action="store_true")
    ap.add_argument("--no-figures", action="store_true")
    ap.add_argument("--no-sensitivity", action="store_true")
    ap.add_argument("--levels")
    a = ap.parse_args(argv)
    if not MESH.exists():
        sys.exit(f"meshes absent: {MESH}")
    if a.make_provisional or not DESIGN_PROV.exists():
        DESIGN_PROV.write_text(json.dumps(make_provisional(Geo()), indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print("wrote", DESIGN_PROV.relative_to(G))
        if a.make_provisional:
            return
    design = Path(a.design) if a.design else default_design()
    res = run(design, levels=a.levels.split(",") if a.levels else None, sensitivity=not a.no_sensitivity, figures=not a.no_figures)
    print("design:", res["design_file"])
    for r in res["ranking"]:
        print(r)


if __name__ == "__main__":
    main()
