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
Fit checks (the reshaped-block reading of G4): inside the skin offset 5 mm (frozen inner envelope); nothing visible behind the spinous
and transverse envelope; rib clearance >= 1 mm [design]. The ticket's G4 as written ("inside the fitted vertebra outlines on the real
outline (not diameters), the body, and under the skin over the spinous row") is computed separately in make_choice (gates.G4_as_written):
departure from the vertebral outline, the shaft outside the vertebral bodies and the reach into the canal are gated there at
G4_OUTLINE_TOL_MM. Passing the fit checks while failing G4 as written crosses the ticket's Negotiable item "departures from the fitted
vertebra shapes (cost: visible difference under the skin)"; gates.G4_with_block_reshaped costs it.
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
import r2path  # noqa: E402  (round 2's pinned package, vendored under package/r2)
R2_LEVELS = r2path.R2_DATA / "levels.json"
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
G4_OUTLINE_TOL_MM = 1.0                # [design] G4 as written: a part counts as inside the bone outline / the body within 1 mm, the
                                       # stated accuracy of the 2.0 mm decimated meshes (fit-tables.md); set after review 1, when the
                                       # numbers were known; gates.G4_as_written.least_failing_margin_mm shows the verdict does not hinge on it
ENV_WINDOW = 15.0                      # half-height of the band over which the posterior membrane is spanned, mm [design], ~ half a pitch                         # sweep gaps above 15 mm are reported as 15 (cap; only contact matters)
HEAD_CONTACT = 3.0
FACET_R = 8.0
SLEEVE_MARGIN = 3.0
HUB_WALL = 3.0
RIB_MIN = 1.0
SKIN_OFFSET = 5.0
REPORT_ANGLES = [10.0, 20.0, 30.0]
RIB_FULL_SAMPLE = 1.0                  # whole-rib surface samples for the rib sweep, thinned to one per 1 mm cell [design]
RIB_VOX = 1.0                          # rib voxel for the head cut volume, mm [design]
RIB_HEAD_R = 60.0                      # rib voxels within this distance of the joint point count as the head region, mm [design]
JOG_ALLOW_MM = 2.0                     # axis rule: jog may exceed the arc-centre jog by at most this, mm [design: one human level's step]
TILT_DEGS = [-4.0, -2.0, 2.0, 4.0]     # sagittal tilts tried at the chosen point (brief: within 4 deg)
TILT_GAIN_MM = 2.0                     # a tilt is adopted only if it cuts the shaft and bearing breakout by at least this [design]
DEFAULT_UNC_MM, DEFAULT_UNC_DEG = 3.0, 3.0
PROV_RANGE_DEG = 33.0                  # ticket: "about 33 deg each way T1 to S1" (round 2's figure); provisional, the joint takes it all

COL = {"shaft": "#1f5fbf", "bearing": "#e08a00", "sleeve": "#2a9d3a", "housing": "#2a9d3a", "hub": "#8e44ad",
       "upper": (0.78, 0.81, 0.90), "lower": (0.95, 0.89, 0.66), "rib": (0.84, 0.72, 0.68), "rib_cross": (0.80, 0.42, 0.36),
       "rib_lower": (0.86, 0.80, 0.52), "visible": "#d62728",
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


def thin(P, h):
    """One point per h-mm grid cell (the first in sorted order): an even surface sampling at about h."""
    _, i = np.unique(np.floor(P / h).astype(np.int64), axis=0, return_index=True)
    return P[np.sort(i)]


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
        self.rib_full = {k: thin(ml.sample_tris(*m, RIB_FULL_SAMPLE), RIB_FULL_SAMPLE) for k, m in self.ribs.items()}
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
    sv = prof["s"][m]
    outk = np.max(ex_body, axis=1) > 0
    out["inside_body_length_mm"] = float((~outk).sum() * 1.0)
    out["outside_body_length_mm"] = float(outk.sum() * 1.0)
    out["breaks_out_of_body_s_mm"] = [float(sv[outk].min()), float(sv[outk].max())] if outk.any() else None
    if outk.any():
        jj = np.argmax(np.where(outk[:, None], ex_body, -np.inf).max(axis=0))
        out["breaks_out_sector"] = str(sec[jj])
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


# ----------------------------------------------------------------------------------------------------------------- rule 1: ribs by piece

def rib_classes(geo, topo, lev):
    """T1 to T9 is a rigid printed block whose ribs are printed parts fixed to it. Each rib rides with one piece:
    upper    head only on upper-piece vertebrae (front on the cage or free): rides with the upper piece;
    lower    head only on lower-piece vertebrae and front free (floating ribs): rides with the lower piece;
    crossing head on the lower piece (or across the joint) and front joined to the cage through cartilage: the cage rides with the upper
             piece (ribs 1 to 7 reach the sternum), so a crossing rib also rides with the upper piece and its head is released from the
             lower vertebrae (moving the front instead would tear the costal margin: rib_crossing front moves 45 to 65 mm)."""
    out = {}
    for k, t in topo.items():
        hp = sorted({geo.piece(v, lev) for v in t["head_touches"]})
        pieces = set(hp) | ({"upper"} if t["front_joins_cartilage"] else set())
        cls = "lower" if pieces == {"lower"} else ("upper" if pieces <= {"upper"} else "crossing")
        out[k] = {"class": cls, "rides_with": "lower" if cls == "lower" else "upper", "head_pieces": hp,
                  "head_touches": sorted(t["head_touches"], key=SEQ.index), "front_on_cage": t["front_joins_cartilage"],
                  "released_from": [v for v in sorted(t["head_touches"], key=SEQ.index) if geo.piece(v, lev) == "lower"] if cls == "crossing" else []}
    return out


def rib_vs_parts(geo, ax, parts, cls):
    """Every part is coaxial with the twist axis, so a rib's distance to a part of the other piece is the same at every twist angle.
    Same piece: an overlap is a printed rib head re-rooted on the housing (a departure in mm, not a gate). Other piece: clearance (gate)."""
    res = {}
    for k, P in geo.rs.items():
        s, r = ax.sr(P)
        rides = cls[k]["rides_with"]
        same, other = [], []
        for p in parts:
            d = float(ml.cyl_sdist(s, r, p["s0"], p["s1"], 0.0, p["r_out"]).min())
            (same if p["piece"] == rides else other).append((d, p["name"]))
        res[k] = {"rides_with": rides,
                  "reroot_mm": max([0.0] + [-d for d, _ in same]),
                  "reroot_part": min(same)[1] if same and min(same)[0] < 0 else None,
                  "clearance_to_other_piece_mm": min(other)[0] if other else None,
                  "other_piece_part": min(other)[1] if other else None}
    return res


def _rib_occ(geo, k):
    if not hasattr(geo, "_rib_occ"):
        geo._rib_occ = {}
    if k not in geo._rib_occ:
        V, F = geo.ribs[k]
        i0 = np.floor(V.min(axis=0) / RIB_VOX).astype(int) - 2
        i1 = np.ceil(V.max(axis=0) / RIB_VOX).astype(int) + 2
        occ = ml.voxelize(V, F, i0 * RIB_VOX, tuple(i1 - i0), RIB_VOX)
        geo._rib_occ[k] = (np.argwhere(occ) + i0 + 0.5) * RIB_VOX
    return geo._rib_occ[k]


def rib_sweep(geo, lev, ax, rng, cls):
    """Over the full twist range (1 deg steps), with the upper piece turned: (a) upper-riding ribs against the lower vertebrae (contact to
    cut; the cut volume is the rib's head material that comes within RIB_MIN of the lower bone at any angle); (b) the gate pairs: lower
    ribs against the upper vertebrae and the upper-riding ribs (>= RIB_MIN)."""
    L = geo.lv[lev]
    iu = SEQ.index(L["upper"])
    up_v = [v for v in VERTS if SEQ.index(v) <= iu]
    lo_v = [v for v in VERTS if SEQ.index(v) > iu]
    up_r = sorted(k for k, c in cls.items() if c["rides_with"] == "upper")
    lo_r = sorted(k for k, c in cls.items() if c["rides_with"] == "lower")
    t_lb = cKDTree(np.vstack([geo.vs_sweep[v] for v in lo_v]))
    lr_pts = np.vstack([geo.rib_full[k] for k in lo_r]) if lo_r else np.zeros((0, 3))
    lr_lab = np.concatenate([[k] * len(geo.rib_full[k]) for k in lo_r]) if lo_r else np.array([])
    t_lr = cKDTree(lr_pts) if len(lr_pts) else None
    ub = np.vstack([geo.vs_sweep[v] for v in up_v])
    ub = ub[ub[:, 1] < ax.O[1] + 40]
    # lower bones dilated by RIB_MIN for the cut volume
    low = Occ.union([geo.occ[v] for v in lo_v[:3]])          # rib heads reach only the first lower vertebrae
    nd = int(math.ceil(RIB_MIN / H))
    low_d = Occ(low.i0, ndimage.binary_dilation(low.occ, iterations=nd))
    angles = np.arange(-math.ceil(rng), math.ceil(rng) + 1e-9, 1.0)
    angles = angles[np.abs(angles) <= rng + 1e-9]
    up_rows = {}
    lowall = np.vstack([t_lb.data] + ([lr_pts] if len(lr_pts) else []))
    box_lo, box_hi = lowall.min(axis=0), lowall.max(axis=0)
    half = math.sin(math.radians(rng) / 2) * 2

    def reach(Q, extra):
        """Keep only the points that can come within GAP_CAP (+extra) of the lower piece's bounding box at some angle: a point at radius r
        moves at most 2 r sin(range / 2) [exact pruning, no approximation]."""
        if not len(Q):
            return Q
        r = ax.sr(Q)[1]
        dbox = np.linalg.norm(np.maximum(0, np.maximum(box_lo - Q, Q - box_hi)), axis=1)
        return Q[dbox <= GAP_CAP + extra + half * r]

    for k in up_r:
        P = reach(geo.rib_full[k], 0.0)
        Cv = _rib_occ(geo, k)
        Cv = Cv[ax.sr(Cv)[1] ** 2 + ax.sr(Cv)[0] ** 2 < RIB_HEAD_R ** 2]
        if len(Cv):
            Cv = reach(Cv, 0.0)
        if not len(P) and not len(Cv):
            up_rows[k] = {"class": cls[k]["class"], "min_gap_to_lower_bones_mm": GAP_CAP, "gap_at_0deg_mm": GAP_CAP, "cut_to_clear_mm3": 0.0,
                          "min_gap_to_lower_ribs_mm": GAP_CAP, "nearest_lower_rib": None}
            continue
        hit = np.zeros(len(Cv), bool)
        dmin_lb, dmin_lb0, dmin_lr, who = GAP_CAP, GAP_CAP, GAP_CAP, None
        for a in angles:
            Q = ax.rot(P, a) if len(P) else np.zeros((1, 3)) + 1e6
            d = t_lb.query(Q, distance_upper_bound=GAP_CAP)[0].min()
            dmin_lb = min(dmin_lb, d)
            if a == 0:
                dmin_lb0 = min(d, GAP_CAP)
            if t_lr is not None:
                dd, ii = t_lr.query(Q, distance_upper_bound=GAP_CAP)
                j = int(np.argmin(dd))
                if dd[j] < dmin_lr:
                    dmin_lr, who = float(dd[j]), str(lr_lab[ii[j]])
            if len(Cv):
                hit |= low_d.has(ax.rot(Cv, a))
        up_rows[k] = {"class": cls[k]["class"], "min_gap_to_lower_bones_mm": float(min(dmin_lb, GAP_CAP)), "gap_at_0deg_mm": float(dmin_lb0),
                      "cut_to_clear_mm3": float(hit.sum() * RIB_VOX ** 3), "min_gap_to_lower_ribs_mm": float(min(dmin_lr, GAP_CAP)),
                      "nearest_lower_rib": who}
    lo_rows = {}
    if t_lr is not None:
        for k in lo_r:
            tk = cKDTree(geo.rib_full[k])
            dmin = GAP_CAP
            rr = ax.sr(ub)[1]
            klo, khi = geo.rib_full[k].min(axis=0), geo.rib_full[k].max(axis=0)
            ubk = ub[np.linalg.norm(np.maximum(0, np.maximum(klo - ub, ub - khi)), axis=1) <= GAP_CAP + half * rr]
            for a in angles if len(ubk) else []:
                dmin = min(dmin, tk.query(ax.rot(ubk, a), distance_upper_bound=GAP_CAP)[0].min())
            lo_rows[k] = {"min_gap_to_upper_bones_mm": float(min(dmin, GAP_CAP))}
    pairs = [(v["min_gap_to_lower_ribs_mm"], f"{k} (upper) to {v['nearest_lower_rib']} (lower)") for k, v in up_rows.items()]
    pairs += [(v["min_gap_to_upper_bones_mm"], f"{k} (lower) to the upper vertebrae") for k, v in lo_rows.items()]
    g = min(pairs) if pairs else (GAP_CAP, None)
    return {"upper_riding": up_rows, "lower_riding": lo_rows, "gate_min_mm": float(g[0]), "gate_pair": g[1],
            "cut_total_mm3": float(sum(v["cut_to_clear_mm3"] for v in up_rows.values() if v["class"] == "crossing")),
            "angles": [float(angles.min()), float(angles.max())]}


def costal_margin(geo, topo, ax, rng, cls):
    """Visible consequence at the costal margin: ribs 8 to 10 ride with the cage (upper piece); 11 and 12 with the lower piece. Distance
    between the rib 10 front (cartilage end) and the rib 11 tip at 0 and +/- full twist, and how far each front end travels."""
    out = {}
    for side in ("L", "R"):
        f10 = np.asarray(topo[f"{side}10"]["front_point_mm"], float)
        t11 = np.asarray(topo[f"{side}11"]["front_point_mm"], float)
        row = {"rib10_front_moves_full_mm": float(np.linalg.norm(ax.rot(f10[None], rng)[0] - f10)),
               "gap_10_to_11_at_0_mm": float(np.linalg.norm(f10 - t11))}
        for sg, nm in ((1, "plus"), (-1, "minus")):
            row[f"gap_10_to_11_at_{nm}_full_mm"] = float(np.linalg.norm(ax.rot(f10[None], sg * rng)[0] - t11))
        for k in (8, 9, 10, 11, 12):
            kk = f"{side}{k}"
            fp = np.asarray(topo[kk]["front_point_mm"], float)
            row[f"rib{k}_rides_with"] = cls[kk]["rides_with"]
            row[f"rib{k}_front_moves_full_mm"] = float(np.linalg.norm(ax.rot(fp[None], rng)[0] - fp)) if cls[kk]["rides_with"] == "upper" else 0.0
        out[side] = row
    return out


# ----------------------------------------------------------------------------------------------------------------- evaluation

def gates(dep_parts, vis, skin, rp, rsw):
    clear = [(v["clearance_to_other_piece_mm"], f"{k} to {v['other_piece_part']}") for k, v in rp.items() if v["clearance_to_other_piece_mm"] is not None]
    cands = clear + [(rsw["gate_min_mm"], rsw["gate_pair"])]
    worst = min(cands)
    g = {
        "skin_offset_5mm": {"value_mm": skin["min_to_skin_mm"], "criterion": f">= {SKIN_OFFSET} mm from the skin mesh and inside it",
                            "pass": bool(skin["min_to_skin_mm"] >= SKIN_OFFSET and skin["axis_point_inside_skin"])},
        "not_visible_behind_spinous_transverse_envelope": {"value_mm": vis["visible_max_mm"], "area_mm2": vis["visible_area_mm2"],
                                                            "criterion": f"visible_max_mm <= {VIS_TOL} (one raster pixel)",
                                                            "pass": bool(vis["visible_max_mm"] <= VIS_TOL)},
        "rib_clearance_other_piece_1mm": {"value_mm": worst[0], "where": worst[1],
                                          "criterion": f">= {RIB_MIN} mm [design] over the full twist range, between each rib and every part and "
                                                       "bone of the other piece (rule 1 (ii)); crossing ribs ride with the upper piece after "
                                                       "their head cut (reported, rule 1 (iii))",
                                          "pass": bool(worst[0] >= RIB_MIN)},
    }
    g["all_pass"] = all(v["pass"] for v in g.values() if isinstance(v, dict))
    return g


def eval_option(geo, bv, lev, ax, opt, prof, cls, rsw):
    parts = parts_of(opt)
    dep = {p["name"]: departure(prof, p) for p in parts}
    P = np.vstack([part_samples(ax, p) for p in parts])
    vis, _, _ = bv.assess(P)
    skin = skin_check(geo, ax, parts)
    rp = rib_vs_parts(geo, ax, parts, cls)
    g = gates(dep, vis, skin, rp, rsw)
    rr = {k: v for k, v in rp.items() if v["reroot_mm"] > 0}
    h = {"max_departure_mm": max((d.get("departure_mm", 0.0) for d in dep.values()), default=0.0),
         "shaft_bearings_departure_mm": max((d.get("departure_mm", 0.0) for n_, d in dep.items() if not n_.startswith(("sleeve", "housing"))), default=0.0),
         "departure_volume_ml": sum(d.get("departure_volume_ml", 0.0) for d in dep.values()),
         "visible_max_mm": vis["visible_max_mm"], "min_depth_under_envelope_mm": vis["min_depth_under_envelope_mm"],
         "outside_silhouette_max_mm": vis["outside_silhouette_max_mm"], "min_to_skin_mm": skin["min_to_skin_mm"],
         "rib_gate_mm": g["rib_clearance_other_piece_1mm"]["value_mm"], "rib_gate_where": g["rib_clearance_other_piece_1mm"]["where"],
         "reroot_max_mm": max([0.0] + [v["reroot_mm"] for v in rp.values()]),
         "reroot_ribs": {k: v["reroot_mm"] for k, v in sorted(rr.items())}}
    return {"kind": opt["kind"], "parts": parts, "outline": dep, "visibility": vis, "skin": skin, "ribs_vs_parts": rp, "gates": g, "headline": h}


def drive_room(prof, top_lo, top_hi, s_low):
    """Room for a gear, pulley or lever: per sector, the least distance from the axis to the body wall (r_body, a pocket inside the
    printed body) and to the outside of the bone outline (r_out), over the shaft-top stations and at one station in the lower piece."""
    sec = sector_of(prof["theta"])
    out = {}
    for nm, sel in (("shaft_top", (prof["s"] >= top_lo) & (prof["s"] <= top_hi)), ("lower_flange", np.abs(prof["s"] - s_low) <= 1.0)):
        if not sel.any():
            out[nm] = None
            continue
        rb = np.where(np.isfinite(prof["r_body"][sel]), prof["r_body"][sel], 0.0)
        ro = prof["r_out"][sel]
        out[nm] = {"s_mm": [float(prof["s"][sel].min()), float(prof["s"][sel].max())],
                   "body_wall_radius_mm": {k: float(rb[:, sec == k].min()) for k in ("front", "right", "back", "left")},
                   "outline_radius_mm": {k: float(ro[:, sec == k].min()) for k in ("front", "right", "back", "left")}}
    return out


def axis_from_point(geo, lev, point, u):
    J = geo.frame(lev)[0]
    n = geo.frame(lev)[2]
    u = unit(u)
    A = np.asarray(point, float)
    O = A + u * ((J - A) @ n) / (u @ n)
    return Axis(O, u, geo.frame(lev)[1])


def eval_point(geo, bv, lev, L, ax, rng, cls, topo, full=False, option_ids=None):
    opts = [o for o in L["options"] if option_ids is None or o["id"] in option_ids]
    allparts = [parts_of(o) for o in L["options"]]
    s_lo = min(p["s0"] for ps in allparts for p in ps) - 1
    s_hi = max(p["s1"] for ps in allparts for p in ps) + 1
    prof = outline_profiles(geo, ax, s_lo, s_hi)
    sw = sweep(geo, lev, ax, rng)
    rsw = rib_sweep(geo, lev, ax, rng, cls)
    res = {"O_mm": ax.O, "axis_dir": ax.u, "sweep": sw if full else {k: sw[k] for k in sw if k != "per_angle"},
           "jog": jog(geo, lev, ax, rng), "rib_sweep": rsw, "options": {}}
    for o in opts:
        r = eval_option(geo, bv, lev, ax, o, prof, cls, rsw)
        if full:
            r["cage_room"] = cage_room(geo, lev, ax, r["parts"])
            if o["kind"] == "two_bearing_shaft":
                top_b = max(b["centre_above_joint_mm"] + b["width_mm"] / 2 for b in o["bearings"])
                r["drive_room"] = drive_room(prof, top_b + 1.0, o["shaft_to_mm"], -6.0)
        else:
            r = {k: r[k] for k in ("kind", "gates", "headline")}
        res["options"][o["id"]] = r
    if full:
        res["costal_margin"] = costal_margin(geo, topo, ax, rng, cls)
        res["ribs_crossing"] = rib_crossing(geo, topo, lev, ax, rng)
        res["_prof"] = prof
    return res


AXIS_RULE = ("[design, fixed before the grid was run] among the grid points (facet-arc centre and ml-0 points from the arc centre forward in "
             "2 mm steps to the middle of the body's front third) where the level's primary option passes every fit gate (skin >= 5 mm, not "
             "visible, rib clearance to the other piece >= 1 mm over the full sweep) and the spinous jog at full twist is no more than "
             f"{JOG_ALLOW_MM:g} mm above the arc-centre point's jog: the smallest departure of the parts from the bone outline (1 mm bins), then "
             "the smallest spinous cut for the full sweep, then the point nearest the arc centre. If no point passes the gates, the same order "
             "on all points, flagged.")

LEVEL_RULE = ("[design, fixed before the level table was computed] 1. the fit gates and bearing s0 >= 1.5 pass at the chosen point; 2. the "
              "ticket's Frozen wording ('one joint inside the rigid block, above the bend-tendon anchors') is respected (a joint at T9/10 is at "
              "the block's boundary and moves the anchors to T10: kept in the table, marked for Joe); 3. fewest crossing ribs to release; 4. "
              "smallest spinous cut; 5. smallest departure from the bone outline.")


def choose_point(points, primary, arc_id="arc"):
    jog_arc = points[arc_id]["jog_full_mm"]
    cand = []
    for pid, p in points.items():
        o = p["options"][primary]
        ok = o["gates"]["all_pass"] and p["jog_full_mm"] <= jog_arc + JOG_ALLOW_MM + 1e-9
        cand.append((not ok, round(o["headline"]["max_departure_mm"]), p["cut_mm3"], abs(p["ap_mm"] - points[arc_id]["ap_mm"]), pid))
    cand.sort()
    return cand[0][-1], not cand[0][0], [c[-1] for c in cand]


def tilt_check(geo, bv, lev, L, ax, rng, cls, primary):
    opt = next(o for o in L["options"] if o["id"] == primary)
    allparts = [parts_of(o) for o in L["options"]]
    s_lo = min(p["s0"] for ps in allparts for p in ps) - 1
    s_hi = max(p["s1"] for ps in allparts for p in ps) + 1
    rows = {}
    rsw0 = rib_sweep(geo, lev, ax, rng, cls)
    base = eval_option(geo, bv, lev, ax, opt, outline_profiles(geo, ax, s_lo, s_hi), cls, rsw0)
    rows["0"] = {"shaft_bearings_departure_mm": base["headline"]["shaft_bearings_departure_mm"],
                 "max_departure_mm": base["headline"]["max_departure_mm"], "all_gates": base["gates"]["all_pass"]}
    for t in TILT_DEGS:
        u2 = ml.rot_matrix(ax.e_ml, math.radians(t)) @ ax.u
        a2 = Axis(ax.O, u2, ax.e_ap)
        r = eval_option(geo, bv, lev, a2, opt, outline_profiles(geo, a2, s_lo, s_hi), cls, rsw0)
        rows[f"{t:+g}"] = {"shaft_bearings_departure_mm": r["headline"]["shaft_bearings_departure_mm"],
                           "max_departure_mm": r["headline"]["max_departure_mm"], "all_gates": r["gates"]["all_pass"]}
    best = min(rows.items(), key=lambda kv: kv[1]["shaft_bearings_departure_mm"])
    gain = rows["0"]["shaft_bearings_departure_mm"] - best[1]["shaft_bearings_departure_mm"]
    adopt = best[0] != "0" and gain >= TILT_GAIN_MM and best[1]["all_gates"]
    return {"by_tilt_deg": rows, "best": best[0], "gain_mm": gain, "adopted": bool(adopt),
            "rule": f"[design] sagittal tilts {TILT_DEGS} deg about the joint point (positive: top forward); adopt only if the shaft and bearing "
                    f"departure drops by >= {TILT_GAIN_MM:g} mm and every gate still passes (rib sweep held at the untilted axis)"}


def run(design_path, levels=None, figures=True, write=True, quiet=False, quick=False):
    geo = Geo()
    design = json.loads(Path(design_path).read_text(encoding="utf-8"))
    bv = BackView(geo)
    topo = rib_topology(geo)
    rel = Path(design_path).resolve()
    try:
        rel = rel.relative_to(G)
    except ValueError:
        rel = Path(design_path).name
    out = {"schema": "dg-007-twist-fit/2", "generated_by": "experiments/dg-007-spine-column-r3/package/scripts/twist_fit.py",
           "design_file": str(rel).replace("\\", "/"), "design_status": design.get("status"), "quick": bool(quick),
           "frame": "mm; global x anterior, y up, z right; s along axis_dir from O; twist positive about +axis_dir (front turns left)",
           "inputs_sha12": geo.hashes,
           "method": {"voxel_mm": H, "surface_sample_mm": SAMPLE, "outline_ray_deg": RAY_DEG, "outline_ray_step_mm": RAY_DR,
                      "outline_gap_bridged_mm": BRIDGE, "silhouette_pixel_mm": PIX, "visible_tolerance_mm": VIS_TOL, "contact_mm": CONTACT,
                      "rib_head_contact_mm": HEAD_CONTACT, "facet_region_radius_mm": FACET_R, "sleeve_margin_mm": SLEEVE_MARGIN,
                      "hub_wall_mm": HUB_WALL, "mesh_decimation_mm": 2.0, "rib_full_sample_mm": RIB_FULL_SAMPLE, "rib_voxel_mm": RIB_VOX,
                      "rib_head_region_mm": RIB_HEAD_R,
                      "error_note": "meshes decimated to 2.0 mm: surfaces are good to about +/-1 mm; voxel and raster add +/-0.25 mm (rib cut "
                                    "volume +/-0.5 mm voxels); all [design], chosen before results"},
           "rib_topology": {k: {"head_touches_mm": t["head_touches"], "front_joins_cartilage": t["front_joins_cartilage"],
                                "front_gap_to_cartilage_mm": t["front_gap_to_cartilage_mm"]} for k, t in sorted(topo.items())},
           "axis_rule": AXIS_RULE, "level_rule": LEVEL_RULE, "harmonia": harmonia_note(), "levels": {}}
    levels = levels or LEVELS
    for lev in levels:
        L = design["levels"][lev]
        rng = float(L["range_each_way_deg"])
        cls = rib_classes(geo, topo, lev)
        primary = L["primary_option"]
        grid = L["axis_grid"]
        if quick:
            grid = grid[:1] + grid[-1:]
        dgrid = {g["id"]: g for g in design["loads_detail"][lev]["axis_grid"]}
        pts = {}
        for g in grid:
            if not quiet:
                print(f"[{lev}] axis point {g['id']}", flush=True)
            ax = axis_from_point(geo, lev, g["axis_point_mm"], L["axis_dir"])
            r = eval_point(geo, bv, lev, L, ax, rng, cls, topo, full=False)
            dg = dgrid.get(g["id"], {})
            pts[g["id"]] = {"ap_mm": g["ap_mm"], "ml_mm": g["ml_mm"], "axis_point_mm": g["axis_point_mm"], "O_mm": r["O_mm"],
                            "jog_full_mm": r["jog"][f"jog_mm_at_{rng:g}deg"], "jog": r["jog"],
                            "cut_mm3": r["sweep"]["cut_from_upper_after_facets_mm3"],
                            "first_contact_after_facet_removal_deg": r["sweep"]["first_contact_after_facet_removal_deg"],
                            "rib_gate_min_mm": r["rib_sweep"]["gate_min_mm"], "rib_gate_pair": r["rib_sweep"]["gate_pair"],
                            "rib_cut_mm3": r["rib_sweep"]["cut_total_mm3"],
                            "shoulder_off_human_mm": dg.get("shoulder_off_human_mm"), "s0_by_option": dg.get("s0_by_option"),
                            "bend_change_vs_arc_nm": dg.get("bend_change_vs_arc_nm"),
                            "options": r["options"]}
        pid, ok, order = choose_point(pts, primary)
        g = next(x for x in grid if x["id"] == pid)
        ax = axis_from_point(geo, lev, g["axis_point_mm"], L["axis_dir"])
        if not quiet:
            print(f"[{lev}] chosen {pid}; full evaluation", flush=True)
        full = eval_point(geo, bv, lev, L, ax, rng, cls, topo, full=True)
        tilt = tilt_check(geo, bv, lev, L, ax, rng, cls, primary) if not quick else None
        out["levels"][lev] = {"range_each_way_deg": rng, "primary_option": primary, "rib_classes": cls,
                              "upper_piece": f"{geo.lv[lev]['upper']} and above", "lower_piece": f"{geo.lv[lev]['lower']} and below",
                              "grid": pts, "chosen_point": pid, "chosen_point_passes_rule_gates": ok, "point_order": order,
                              "chosen": full, "tilt": tilt,
                              "axis": {"O_mm": ax.O, "axis_dir": ax.u, "e_ap": ax.e_ap, "e_ml": ax.e_ml, "axis_point_mm": g["axis_point_mm"],
                                       "ap_mm": g["ap_mm"], "ml_mm": g["ml_mm"], "range_each_way_deg": rng}}
    choice = make_choice(design, out)
    out["choice_summary"] = {k: choice[k] for k in ("recommended", "runner_up")}
    images = []
    if figures:
        images = draw_all(geo, bv, design, out, choice, FIGDIR, quiet=quiet)
    out["images"] = sorted(images)
    profs = {lev: out["levels"][lev]["chosen"].pop("_prof") for lev in out["levels"]}
    res = r4(out)
    choice = r4(choice)
    if write:
        (DATA / "twist_fit.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        (DATA / "twist_choice.json").write_text(json.dumps(choice, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        FIGDIR.mkdir(parents=True, exist_ok=True)
        write_tables(res, choice, FIGDIR / "fit-tables.md")
        write_readme(res, choice, design, FIGDIR / "README.md")
    res["_profs"] = profs
    res["_choice"] = choice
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


def draw_back(ax, geo, bv, lev, a, parts, rot=0.0, ribs=True, housing=True, title=None, tips=False, compact=False, cls=None):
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
                colr = COL["rib"]
                if cls is not None:
                    colr = COL["rib_cross"] if cls[k]["class"] == "crossing" else (COL["rib_lower"] if cls[k]["rides_with"] == "lower" else COL["rib"])
                    if rot and cls[k]["rides_with"] == "upper":
                        V2 = a.rot(V2, rot)
                items.append((V2, F2, colr, 1.0))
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
                     ("upper piece", COL["upper"], "patch"), ("lower piece", COL["lower"], "patch"),
                     ("ribs on the upper piece", COL["rib"], "patch")]
                    + ([("crossing ribs (ride with the chest)", COL["rib_cross"], "patch"),
                        ("floating ribs on the lower piece", COL["rib_lower"], "patch")] if cls else [])
                    + [("twist axis", COL["axis"], "-.")], loc="upper center", anchor=(0.5, -0.01), ncol=2)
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


def _dg(v, rng=None):
    if v is None:
        return f"no contact within +/-{rng:g} deg" if rng is not None else "no contact"
    return f"{v:g} deg"


def _contact(fc, rng):
    if fc["positive"] is None and fc["negative"] is None:
        return f"spinous contact: none within +/-{rng:g} deg"
    return f"spinous contact at {_dg(fc['positive'], rng)} / {_dg(fc['negative'], rng)}"


def _ribnums(ribs):
    """'9 and 10' from rib records or names of the crossing class."""
    names = [r["rib"] if isinstance(r, dict) else r for r in ribs
             if not isinstance(r, dict) or r.get("class") == "crossing"]
    nums = sorted({int(n[1:]) for n in names})
    return " and ".join([", ".join(map(str, nums[:-1])), str(nums[-1])]) if len(nums) > 1 else (str(nums[0]) if nums else "none")


def _lv_tag(lev):
    return lev.lower().replace("/", "-")


def _axis_for(geo, out, lev):
    a = out["levels"][lev]["axis"]
    return Axis(np.asarray(a["O_mm"], float), np.asarray(a["axis_dir"], float), geo.frame(lev)[1])


def _parts(design, lev, oid):
    return parts_of(next(o for o in design["levels"][lev]["options"] if o["id"] == oid))


def draw_twist_pair(fig, axs, geo, bv, lev, a, parts, rng, lo, jog_full):
    cls = lo["rib_classes"]
    draw_back(axs[0], geo, bv, lev, a, parts, rot=0.0, ribs=True, housing=False, tips=True, title="neutral", cls=cls)
    draw_back(axs[1], geo, bv, lev, a, parts, rot=rng, ribs=True, housing=False, tips=True, cls=cls,
              title=f"upper piece turned {rng:g} deg (chest to the person's left)")
    _legend(axs[1], [("ribs riding with the chest (upper piece)", COL["rib"], "patch"),
                     ("crossing ribs: ride with the chest, head released below", COL["rib_cross"], "patch"),
                     ("floating ribs on the lower piece", COL["rib_lower"], "patch"),
                     ("upper piece", COL["upper"], "patch"), ("lower piece", COL["lower"], "patch")], loc="upper center", anchor=(0.5, -0.01), ncol=2)
    L = geo.lv[lev]
    tu = a.rot(geo.tips[L["upper"]][None], rng)[0]
    tl = geo.tips[L["lower"]]
    q = np.array([[tu[2], tu[1]], [tl[2], tl[1]]])
    axs[1].annotate("", xy=(q[0, 0], q[1, 1] + 4), xytext=(q[1, 0], q[1, 1] + 4), arrowprops=dict(arrowstyle="<->", lw=2.5, color="#c0392b"), zorder=9)
    axs[1].text((q[0, 0] + q[1, 0]) / 2, q[1, 1] + 8, f"step {jog_full:.0f} mm", color="#c0392b", fontsize=15, weight="bold", ha="center", zorder=9,
                bbox=dict(fc="white", ec="none", alpha=0.8))


def draw_all(geo, bv, design, out, choice, figdir, quiet=False):
    plt = _mpl()
    figdir.mkdir(parents=True, exist_ok=True)
    for old in figdir.glob("*.png"):
        old.unlink()
    names = []

    def save(fig, name, dpi=150):
        fig.savefig(figdir / name, dpi=dpi, bbox_inches="tight")
        plt.close(fig)
        names.append(name)
        if not quiet:
            print("  wrote", name, flush=True)

    rec = choice["recommended"]
    rl = rec["level"]
    comp = []
    for lev, lo in out["levels"].items():
        a = _axis_for(geo, out, lev)
        rng = lo["range_each_way_deg"]
        ch = lo["chosen"]
        prim = lo["primary_option"]
        ring = next((o["id"] for o in design["levels"][lev]["options"] if o["kind"] == "thin_ring" and "020" in o["id"]), None)
        rows = []
        for oid in [x for x in (prim, ring) if x]:
            rows.append((oid, _parts(design, lev, oid), ch["options"][oid]))
        # overview per level
        fig, axs = plt.subplots(len(rows), 3, figsize=(30, 11 * len(rows)), gridspec_kw={"width_ratios": [1.15, 1.0, 1.0]})
        axs = np.atleast_2d(axs)
        for r, (oid, parts, res) in enumerate(rows):
            draw_side(axs[r, 0], geo, lev, a, parts, title=False, compact=True)
            axs[r, 0].set_title(f"{oid}: side view, cut through the middle")
            draw_back(axs[r, 1], geo, bv, lev, a, parts, title=f"{oid}: back view (blue hidden, red would show)", compact=True, cls=lo["rib_classes"])
            ss = [0.5 * (p["s0"] + p["s1"]) for p in parts if p["role"] == "bearing"]
            draw_top(axs[r, 2], geo, lev, a, parts, ss[-1], title=f"{oid}: top view, {'upper bearing' if len(ss) > 1 else 'ring'}", compact=True)
            h, g = res["headline"], res["gates"]
            txt = (f"{oid}:  out of the bone outline {h['max_departure_mm']:.1f} mm  |  rib clearance to the other piece {h['rib_gate_mm']:.1f} mm "
                   f"({h['rib_gate_where']})  |  rib heads re-rooted on the housing up to {h['reroot_max_mm']:.1f} mm  |  under the back envelope "
                   f"{h['min_depth_under_envelope_mm']:.1f} mm  |  to skin {h['min_to_skin_mm']:.1f} mm  |  gates: "
                   f"skin {'pass' if g['skin_offset_5mm']['pass'] else 'FAIL'}, hidden {'pass' if g['not_visible_behind_spinous_transverse_envelope']['pass'] else 'FAIL'}, "
                   f"ribs {'pass' if g['rib_clearance_other_piece_1mm']['pass'] else 'FAIL'}")
            axs[r, 0].text(0.0, -0.04, txt, transform=axs[r, 0].transAxes, fontsize=16, ha="left", va="top")
        _legend(axs[0, 0], [("shaft", COL["shaft"], "patch"), ("bearing", COL["bearing"], "patch"), ("sleeve / housing", COL["sleeve"], "patch"),
                            ("hub", COL["hub"], "patch"), ("skin", COL["skin"], "-"), ("twist axis", COL["axis"], "-.")], loc="upper right")
        sw = ch["sweep"]
        fc = sw["first_contact_after_facet_removal_deg"]
        fig.suptitle(f"Twist joint at {lev} (axis point {lo['chosen_point']}, ap {lo['axis']['ap_mm']:.1f} mm from the disc centre): upper piece "
                     f"{lo['upper_piece']}, lower piece {lo['lower_piece']}, range {rng:g} deg each way\n"
                     f"{_contact(fc, rng).replace('spinous contact', 'spinous processes touch')} (facets removed); cut for full range "
                     f"{sw['cut_from_upper_after_facets_mm3']:.0f} mm3; spinous row step at full twist {ch['jog'][f'jog_mm_at_{rng:g}deg']:.1f} mm",
                     fontsize=21)
        fig.subplots_adjust(hspace=0.22, wspace=0.05, top=0.92 if len(rows) > 1 else 0.85)
        save(fig, f"{_lv_tag(lev)}_overview.png", dpi=75)
        comp.append((lev, a, rows[0], lo))
        if lev != rl:
            continue
        # recommended level: full set
        oid, parts, res = rows[0]
        tag = f"{_lv_tag(lev)}_{oid}"
        fig, ax = plt.subplots(figsize=(12, 10.5))
        draw_side(ax, geo, lev, a, parts)
        ax.set_title(f"Twist joint at {lev}, {oid}: side view, cut through the middle of the spine")
        save(fig, f"{tag}_a-side.png")
        fig, ax = plt.subplots(figsize=(12, 13))
        vis = res["visibility"]
        draw_back(ax, geo, bv, lev, a, parts, cls=lo["rib_classes"],
                  title=(f"Twist joint at {lev}, {oid}: back view (what shows under the skin)\nhousing stays {vis['min_depth_under_envelope_mm']:.1f} mm "
                         f"under the spinous/transverse envelope; reaches {vis['outside_silhouette_max_mm']:.1f} mm sideways past the bone outline"))
        save(fig, f"{tag}_b-back.png")
        ss = [0.5 * (p["s0"] + p["s1"]) for p in parts if p["role"] == "bearing"]
        fig, axs = plt.subplots(1, len(ss), figsize=(18, 8.6))
        axs = np.atleast_1d(axs)
        for i, (axx, s_) in enumerate(zip(axs, ss)):
            draw_top(axx, geo, lev, a, parts, s_, title=f"Cut at bearing {i + 1}", compact=True)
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
        fig, axs = plt.subplots(1, 2, figsize=(20, 13.5))
        jg = ch["jog"]
        draw_twist_pair(fig, axs, geo, bv, lev, a, parts, rng, lo, jg[f"jog_mm_at_{rng:g}deg"])
        cm = ch["costal_margin"]
        fig.suptitle(f"Twist joint at {lev}: from behind, neutral and at full twist. Spinous step between {geo.lv[lev]['upper']} and "
                     f"{geo.lv[lev]['lower']}: {jg['jog_mm_at_10deg']:.1f} mm at 10 deg, {jg[f'jog_mm_at_{rng:g}deg']:.1f} mm at {rng:g} deg\n"
                     f"ribs 1 to 10 and the costal margin turn with the chest (ribs {_ribnums(ch['ribs_crossing'])} cross the joint; rib 10 front end moves "
                     f"up to {max(cm[s]['rib10_front_moves_full_mm'] for s in 'LR'):.0f} mm); ribs 11 and 12 stay with the pelvis side", fontsize=17)
        save(fig, f"{_lv_tag(lev)}_e-twist-back.png")
        # the summary picture
        fig = plt.figure(figsize=(33, 13.5))
        gs = fig.add_gridspec(1, 3, width_ratios=[1.1, 1.0, 1.0], wspace=0.04)
        a0, a1, a2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1]), fig.add_subplot(gs[2])
        draw_side(a0, geo, lev, a, parts, title=False, compact=True)
        a0.set_title("Side cut through the middle of the spine", fontsize=19)
        draw_back(a1, geo, bv, lev, a, parts, rot=rng, ribs=True, housing=False, tips=True, cls=lo["rib_classes"],
                  title=f"From behind, chest turned {rng:g} deg", compact=True)
        draw_top(a2, geo, lev, a, parts, ss[-1], title="Top cut at the upper bearing", compact=True)
        b0 = rec["bearings"][0]
        cr = [r for r in rec["ribs"] if r["class"] == "crossing"]
        call = [
            f"1  Bearings: two {b0['designation']} ({b0['id_mm']:g} x {b0['od_mm']:g} x {b0['width_mm']:g} mm), {rec['spacing_mm']:.0f} mm apart, on a bought "
            f"{rec['shaft']['od_mm']:g} mm hollow steel shaft ({rec['shaft']['bore_mm']:g} mm bore for the wiring)",
            f"2  Sticks out of the bone: up to {rec['departure_from_bone_mm']:.0f} mm (the sleeve, {res['outline']['sleeve'].get('departure_sector') or '-'}), "
            f"all inside the rib cage; the shaft itself leaves the vertebral bodies for {rec['shaft']['outside_body_mm']:.0f} of "
            f"{rec['shaft']['inside_body_mm'] + rec['shaft']['outside_body_mm']:.0f} mm",
            f"3  Ribs: {_ribnums(cr)} turn with the chest; their heads are freed from the vertebra below "
            f"({sum(r['number'] for r in cr):.0f} mm3 cut in all); 11 and 12 stay below",
            f"4  Spinous row steps {rec['jog_mm_at_full']:.0f} mm at full twist ({jg['jog_mm_at_10deg']:.0f} mm at 10 deg)",
            f"5  Closest to the skin: {rec['skin_clearance_mm']:.0f} mm; {rec['under_back_envelope_mm']:.0f} mm under the spinous/transverse envelope, "
            f"so nothing shows",
        ]
        fig.text(0.02, 0.02, "\n".join(call), fontsize=19, ha="left", va="bottom", family="sans-serif",
                 bbox=dict(fc="#fffbe6", ec="#999", pad=10))
        fig.suptitle(f"Recommended twist joint: {lev}, {rec['option']} (axis {rec['axis_point_id']}, +/-{rec['range_each_way_deg']:g} deg, stop "
                     f"{rec['stop_deg']:g} deg)", fontsize=24, y=0.99)
        fig.subplots_adjust(bottom=0.23, top=0.9)
        save(fig, "recommended.png", dpi=90)
    # comparison across levels
    fig, axs = plt.subplots(2, len(comp), figsize=(10 * len(comp), 23))
    axs = np.atleast_2d(axs).reshape(2, len(comp))
    rows_by = {r["level"]: r for r in choice["level_table"]}
    for i, (lev, a, (oid, parts, res), lo) in enumerate(comp):
        draw_side(axs[0, i], geo, lev, a, parts, title=False, compact=True)
        r = rows_by[lev]
        axs[0, i].set_title(f"{lev}: {oid}  (rank {r['rank']}{', recommended' if lev == rl else ''})", fontsize=20)
        draw_back(axs[1, i], geo, bv, lev, a, parts, title=None, compact=True, cls=lo["rib_classes"])
        rng = lo["range_each_way_deg"]
        fc = r["spinous_first_contact_deg"]
        axs[1, i].text(0.0, -0.03, f"out of bone outline {r['departure_from_bone_mm']:.1f} mm\nrib clearance to the other piece {r['rib_gate_mm']:.1f} mm\n"
                                   f"ribs crossing (ride with the chest): {', '.join(r['ribs_crossing']) or 'none'}\n"
                                   f"rib head cut {r['rib_cut_mm3']:.0f} mm3; spinous cut {r['spinous_cut_mm3']:.0f} mm3\n"
                                   f"{_contact(fc, rng)}\n"
                                   f"spinous step at {rng:g} deg: {r['jog_full_mm']:.1f} mm\nFrozen wording: {r['frozen_wording']}",
                       transform=axs[1, i].transAxes, fontsize=16, ha="left", va="top")
    fig.suptitle("Twist joint: the three candidate levels side by side (top: side cut; bottom: back view, blue hidden, red would show)", fontsize=22)
    fig.subplots_adjust(hspace=0.08, wspace=0.04, top=0.95)
    save(fig, "comparison_levels.png", dpi=75)
    return names


# ----------------------------------------------------------------------------------------------------------------- choice of record

def _opt(design, lev, oid):
    return next(o for o in design["levels"][lev]["options"] if o["id"] == oid)


def rib_handling(lev_out, design, lev, oid):
    """Rule 1 per rib: piece, handling and its number."""
    ch = lev_out["chosen"]
    o = ch["options"][oid]
    rsw = ch["rib_sweep"]
    rng = lev_out["range_each_way_deg"]
    rows = []
    for k, c in sorted(lev_out["rib_classes"].items(), key=lambda kv: (kv[0][0], int(kv[0][1:]))):
        rp = o["ribs_vs_parts"][k]
        if c["class"] == "crossing":
            u = rsw["upper_riding"][k]
            rc = ch["ribs_crossing"].get(k, {})
            rows.append({"rib": k, "piece": "upper (rides with the cage)", "class": "crossing",
                         "handling": (f"rides with the upper piece (its front is joined to the costal margin, which moving {rc.get(f'front_moves_if_rib_with_lower_mm_at_{rng:g}deg', float('nan')):.0f} mm "
                                      f"would tear); head released from {', '.join(c['released_from'])}: the head's contact with the lower piece is cut "
                                      "away, and the rib is held by a printed strut to the rib above inside the cage"),
                         "number": u["cut_to_clear_mm3"], "unit": "mm3 cut from the rib head and neck for >= 1 mm clearance over the full sweep",
                         "head_moves_mm": rc.get(f"head_moves_if_rib_with_upper_mm_at_{rng:g}deg"),
                         "front_would_move_if_with_lower_mm": rc.get(f"front_moves_if_rib_with_lower_mm_at_{rng:g}deg"),
                         "flex_alternative": (f"rejected: to flex instead, the rib front would travel "
                                              f"{rc.get(f'front_moves_if_rib_with_lower_mm_at_{rng:g}deg', float('nan')):.0f} mm against the cage, or the "
                                              f"head {rc.get(f'head_moves_if_rib_with_upper_mm_at_{rng:g}deg', float('nan')):.0f} mm against its vertebra; "
                                              "human rib-sternum angles stay under 2 deg under 5 N m twist (Liebsch 2019, in vitro) and the "
                                              "costovertebral joints of ribs 10 to 12 take 1.0 to 2.5 N/mm (White and Panjabi Table 1-11): the human "
                                              "cage shares the twist over many joints, a single joint cannot hand it to one rib"),
                         "gap_to_lower_bones_before_cut_mm": u["min_gap_to_lower_bones_mm"],
                         "clearance_to_lower_ribs_mm": u["min_gap_to_lower_ribs_mm"],
                         "clearance_to_lower_parts_mm": rp["clearance_to_other_piece_mm"], "reroot_on_housing_mm": rp["reroot_mm"]})
        elif c["class"] == "lower":
            lr = rsw["lower_riding"].get(k, {})
            rows.append({"rib": k, "piece": "lower", "class": "lower", "handling": "floating rib on the lower piece: clears the housing and the upper piece",
                         "number": min(x for x in (rp["clearance_to_other_piece_mm"], lr.get("min_gap_to_upper_bones_mm", GAP_CAP)) if x is not None),
                         "unit": "mm least clearance to the upper piece over the full sweep (capped at 15)"})
        elif rp["reroot_mm"] > 0:
            rows.append({"rib": k, "piece": "upper", "class": "upper", "handling": "rib head re-rooted on the housing (local change of the printed head)",
                         "number": rp["reroot_mm"], "unit": "mm the housing runs into the fitted rib head"})
    return rows


def level_row(design, out, lev):
    lo = out["levels"][lev]
    oid = lo["primary_option"]
    ch = lo["chosen"]
    o = ch["options"][oid]
    opt = _opt(design, lev, oid)
    pt = lo["grid"][lo["chosen_point"]]
    s0 = (pt.get("s0_by_option") or {}).get(oid, {}).get("s0", opt.get("s0_static"))
    pl = design["per_level"][lev]
    od = design["loads_detail"][lev]["options"][oid]
    shaft = o["outline"]["shaft"]
    crossing = sorted(k for k, c in lo["rib_classes"].items() if c["class"] == "crossing")
    frozen_ok = lev != "T9/10"
    at = pl["anti_twist_below"]
    bd = pl["buildable"]
    g = o["gates"]
    sw = ch["sweep"]
    fc = sw["first_contact_after_facet_removal_deg"]
    row = {"level": lev, "option": oid, "axis_point_id": lo["chosen_point"], "axis_ap_mm": lo["axis"]["ap_mm"],
           "frozen_wording": "respected" if frozen_ok else "crosses the ticket's Frozen wording: for Joe",
           "frozen_ok": frozen_ok,
           "bend_cost": (None if frozen_ok else {"fe_lost_deg": design["t9_10_consequence"]["fe_total_lost_deg"],
                                                  "lb_each_way_lost_deg": design["t9_10_consequence"]["lb_each_way_lost_deg"],
                                                  "worst_hold": design["t9_10_consequence"]["worst_hold"],
                                                  "worst_hold_deg_moved": design["t9_10_consequence"]["worst_hold_deg_moved_to_other_levels"],
                                                  "tendon_anchors_on": "T10"}),
           "ribs_crossing": crossing, "n_ribs_crossing": len(crossing), "rib_cut_mm3": ch["rib_sweep"]["cut_total_mm3"],
           "reroot_max_mm": o["headline"]["reroot_max_mm"],
           "spinous_cut_mm3": sw["cut_from_upper_after_facets_mm3"], "spinous_first_contact_deg": fc,
           "facet_cut_mm3": sw["facet_interference_upper_mm3"],
           "jog_full_mm": ch["jog"][f"jog_mm_at_{lo['range_each_way_deg']:g}deg"], "jog_10deg_mm": ch["jog"]["jog_mm_at_10deg"],
           "bearings": f"{opt['bearings'][0]['designation']} x2", "spacing_mm": opt["bearings"][1]["centre_above_joint_mm"] - opt["bearings"][0]["centre_above_joint_mm"],
           "s0": s0, "shaft_length_above_plane_mm": opt["shaft_to_mm"], "shaft_length_total_mm": opt["shaft_to_mm"] - opt["shaft_from_mm"],
           "shaft_inside_body_mm": shaft.get("inside_body_length_mm"), "shaft_outside_body_mm": shaft.get("outside_body_length_mm"),
           "shaft_breaks_out_s_mm": shaft.get("breaks_out_of_body_s_mm"), "shaft_breaks_out_sector": shaft.get("breaks_out_sector"),
           "departure_from_bone_mm": o["headline"]["max_departure_mm"], "shaft_bearings_departure_mm": o["headline"]["shaft_bearings_departure_mm"],
           "skin_clearance_mm": o["headline"]["min_to_skin_mm"], "under_back_envelope_mm": o["headline"]["min_depth_under_envelope_mm"],
           "visible": not g["not_visible_behind_spinous_transverse_envelope"]["pass"],
           "rib_gate_mm": g["rib_clearance_other_piece_1mm"]["value_mm"], "rib_gate_where": g["rib_clearance_other_piece_1mm"]["where"],
           "likeness_rms_17_deg": design["loads_detail"][lev]["likeness_locked"]["rms_error_deg"],
           "likeness_sum_abs_17_deg": design["loads_detail"][lev]["likeness_locked"]["sum_abs_error_deg"],
           "shoulder_off_human_mm": pt.get("shoulder_off_human_mm"),
           "cage_volume_ml": o["cage_room"]["outside_bone_in_front_of_canal_ml"],
           "drive_torque_nm": pl["drive"]["factored_torque_nm"], "anti_twist": at["recommended"], "anti_twist_play_deg": at["totals"]["a_play_each_way_deg"],
           "fit_gates_pass": g["all_pass"], "s0_pass": s0 is not None and s0 >= 1.5,
           "print_under_sleeve_pass": od["housing"]["print_passes"], "life_pass": od["life"]["passes"],
           "shaft_steel_pass": bd["shaft"]["check_steel"]["stress_passes"] and bd["shaft"]["check_steel"]["misalignment_passes"],
           "anti_twist_pass": at["recommended"] is not None}
    row["rank_key"] = [int(not (row["fit_gates_pass"] and row["s0_pass"])), int(not frozen_ok), row["n_ribs_crossing"], round(row["spinous_cut_mm3"]),
                       round(row["departure_from_bone_mm"])]
    return row


def option_record(design, out, lev, oid, with_ribs=True):
    lo = out["levels"][lev]
    ch = lo["chosen"]
    o = ch["options"][oid]
    opt = _opt(design, lev, oid)
    pl = design["per_level"][lev]
    rng = design["range"]
    rec = {"level": lev, "option": oid, "kind": opt["kind"], "axis_point_mm": lo["axis"]["axis_point_mm"], "axis_dir": lo["axis"]["axis_dir"],
           "axis_point_id": lo["chosen_point"], "axis_point_level_local_ap_ml_mm": [lo["axis"]["ap_mm"], lo["axis"]["ml_mm"]],
           "axis_rule": AXIS_RULE, "range_each_way_deg": rng["design_range_each_way_deg"], "stop_deg": rng["stop_deg"],
           "departure_from_bone_mm": o["headline"]["max_departure_mm"], "skin_clearance_mm": o["headline"]["min_to_skin_mm"],
           "visible": not o["gates"]["not_visible_behind_spinous_transverse_envelope"]["pass"],
           "under_back_envelope_mm": o["headline"]["min_depth_under_envelope_mm"],
           "spinous_cut_mm3": ch["sweep"]["cut_from_upper_after_facets_mm3"],
           "jog_mm_at_full": ch["jog"][f"jog_mm_at_{lo['range_each_way_deg']:g}deg"],
           "cage_volume_ml": o["cage_room"]["outside_bone_in_front_of_canal_ml"], "fit_gates": o["gates"], "s0": opt.get("s0_static")}
    if opt["kind"] == "two_bearing_shaft":
        pt = lo["grid"][lo["chosen_point"]]
        rec["s0"] = (pt.get("s0_by_option") or {}).get(oid, {}).get("s0", opt.get("s0_static"))
        rec["bearings"] = [{**b, "tag": opt["bearing_tag"], "seal": "2RS"} for b in opt["bearings"]]
        rec["spacing_mm"] = opt["bearings"][1]["centre_above_joint_mm"] - opt["bearings"][0]["centre_above_joint_mm"]
        bd = pl["buildable"]
        sh = o["outline"]["shaft"]
        rec["shaft"] = {"od_mm": opt["shaft_od_mm"], "bore_mm": opt["shaft_bore_mm"], "from_mm": opt["shaft_from_mm"], "to_mm": opt["shaft_to_mm"],
                        "route": bd["shaft"]["route"], "fit": "g6 or h6 (stationary inner ring load)", "material": "induction-hardened steel (bought)",
                        "von_mises_mpa": bd["shaft"]["check_steel"]["vm_mpa"], "allow_mpa": bd["shaft"]["check_steel"]["allow_mpa"],
                        "misalignment_arcmin": bd["shaft"]["check_steel"]["misalignment_arcmin"],
                        "inside_body_mm": sh.get("inside_body_length_mm"), "outside_body_mm": sh.get("outside_body_length_mm"),
                        "breaks_out_of_body_s_mm": sh.get("breaks_out_of_body_s_mm"), "breaks_out_sector": sh.get("breaks_out_sector"),
                        "axial": bd["axial"]}
        cs = bd["shaft"]["check_steel"]
        d_, b_ = float(opt["shaft_od_mm"]), float(opt["shaft_bore_mm"])
        j_ = math.pi / 32 * (d_ ** 4 - b_ ** 4)
        tf_ = pl["drive"]["factored_torque_nm"]
        tau_f = tf_ * 1000 * (d_ / 2) / j_
        comb = math.sqrt(cs["sigma_bend_axial_mpa"] ** 2 + 3 * tau_f ** 2)
        rec["shaft"].update({
            "von_mises_label": ("von_mises_mpa is the von Mises stress of the governing load case (largest bend at the joint plane), with that "
                                "case's own twist only; it is bending plus axial nearly alone"),
            "bending_axial_mpa": cs["sigma_bend_axial_mpa"], "case_moment_nm": cs["moment_at_plane_nm"], "case_torque_nm": cs["torque_nm"],
            "case_shear_mpa": cs["tau_mpa"],
            "factored_twist_nm": tf_, "factored_twist_shear_mpa": tau_f,
            "von_mises_with_factored_twist_mpa": comb,
            "von_mises_with_factored_twist_note": ("an upper bound: the governing bend and the factored drive twist taken at once, "
                                                   "sqrt(sigma^2 + 3 tau^2), tau = T r / J of the hollow shaft")})
        rec["housing"] = {"sleeve_od_mm": opt["sleeve_od_mm"], "material": "6061 milled", "bore_mm": bd["housing_remedy"]["bore_mm"],
                          "maker_fit": "N7 (rotating outer ring load), fetch-summary", "mill_holds_maker_fit": bd["mill"]["mill_holds_n7"],
                          "remedy": bd["housing_remedy"]["chosen"], "alternative": bd["housing_remedy"]["alternative"],
                          "print_under_sleeve_peak_mpa": design["loads_detail"][lev]["options"][oid]["housing"]["print_pressure_peak_mpa"],
                          "print_allow_mpa": design["loads_detail"][lev]["options"][oid]["housing"]["print_short_term_allow_mpa"],
                          "outline_per_part": {k: {kk: v.get(kk) for kk in ("departure_mm", "departure_sector", "outside_body_front_mm",
                                                                             "outside_body_right_mm", "outside_body_back_mm", "outside_body_left_mm",
                                                                             "canal_intrusion_mm", "breaks_out_of_body_s_mm")}
                                               for k, v in o["outline"].items()}}
        rec["drive"] = {**{k: pl["drive"][k] for k in ("factored_torque_nm", "unfactored_torque_nm", "factor_applied", "factor_note",
                                                         "ticket_tj_ax_unfactored_nm", "ticket_tj_ax_factored_nm",
                                                         "walking_torque_p95_nm", "angle_each_way_deg", "stop_deg", "stop_radius_mm",
                                                         "stop_force_n", "reaction_path", "stop", "radius_force_table", "sheaf")},
                        "room": o.get("drive_room")}
        rec["anti_twist_below"] = {"recommended": pl["anti_twist_below"]["recommended"], "rule": pl["anti_twist_below"]["rule"],
                                   "totals": pl["anti_twist_below"]["totals"], "first_moving_level": pl["anti_twist_below"]["first_moving_level"],
                                   "per_level": {k: {"design_torque_nm": v["design_torque_nm"], "facet_lever_mm": v["a_facets"]["lever_mm"],
                                                     "facet_force_n": v["a_facets"]["force_per_facet_n"],
                                                     "uhmw_face_side_mm": v["a_facets"]["square_side_needed_mm"]["uhmw"],
                                                     "play_deg": v["a_facets"]["play_each_way_deg"],
                                                     "bend_friction_factored_nm": v["a_facets"]["bend_friction_nm_at_factored_twist"],
                                                     "bend_friction_walking_nm": v["a_facets"]["bend_friction_nm_walking"],
                                                     "dome_key_pom_slot_mpa": v["b_dome_key"]["pom_slot_pressure_mpa"],
                                                     "spring_rod_d_needed_mm": v["c_spring_links"].get("rod_d_needed_mm")}
                                                 for k, v in pl["anti_twist_below"]["levels"].items()}}
        rec["anti_twist_below"]["pad_check"] = uhmw_pad_check(pl["anti_twist_below"])
    else:
        rec["bearings"] = [{"designation": opt.get("designation", oid), "id_mm": opt["id_mm"], "od_mm": opt["od_mm"], "width_mm": opt["width_mm"],
                            "tag": opt["bearing_tag"]}]
        rec["housing"] = {"housing_od_mm": opt["housing_od_mm"]}
        rec["shaft"] = None
        rec["spacing_mm"] = None
        rec["drive"] = {"factored_torque_nm": pl["drive"]["factored_torque_nm"]}
        rec["anti_twist_below"] = {"recommended": pl["anti_twist_below"]["recommended"]}
    if with_ribs:
        rec["ribs"] = rib_handling(lo, design, lev, oid)
        rec["costal_margin"] = ch["costal_margin"]
    return rec


def uhmw_pad_check(atb):
    """The facet stop's UHMW pad against the allowables materials.json gives it (review 1, C40). The pad is sized in twist_design.py so
    that the factored twist force over its square face equals UHMW's ISO 604 2 % strain stress; the 34.8 MPa there (totals
    a_worst_pressure_mpa) is the bare facet patch at that force, not the pad."""
    rows = json.loads((DATA / "materials.json").read_text(encoding="utf-8"))["pivot_cup_verdict"]
    u = next(r for r in rows if r["material"].startswith("uhmw_pe"))
    lv = atb["levels"]
    peak = max(v["a_facets"]["force_per_facet_n"] / v["a_facets"]["square_side_needed_mm"]["uhmw"] ** 2 for v in lv.values())
    walk = max(v["a_facets"]["walking_pressure_on_needed_uhmw_face_mpa"] for v in lv.values())
    alw = atb["allowables"]
    out = {"pad_pressure_factored_peak_mpa": peak,
           "sizing_allowable_mpa": alw["uhmw_2pct_mpa"], "sizing_allowable_tag": "fetch-summary (MC-UHMW, ISO 604 stress at 2 % strain)",
           "short_term_allow_mpa": u["short_term_allow_mpa"], "short_term_basis": u["short_term_basis"], "short_term_tag": "fetch-summary",
           "passes_short_term_at_peak": bool(peak <= u["short_term_allow_mpa"]),
           "long_term_allow_mpa": u["long_term_allow_mpa"], "long_term_basis": u["basis"], "long_term_tag": u["tag"],
           "pad_pressure_walking_p95_mpa": walk, "passes_long_term_in_walking": bool(walk <= u["long_term_allow_mpa"]),
           "long_term_margin_in_walking": u["long_term_allow_mpa"] / walk,
           "ratio_peak_to_long_term": peak / u["long_term_allow_mpa"],
           "passes_long_term_at_peak": bool(peak <= u["long_term_allow_mpa"]),
           "bare_facet_patch_pressure_mpa": atb["totals"]["a_worst_pressure_mpa"],
           "metal_pad_allow_mpa": alw["al_bearing_yield_over_1_5_mpa"], "metal_pad_tag": "fetch-summary (6061 bearing yield / 1.5)",
           "metal_pad_all_pass": atb["totals"]["a_metal_all_pass"]}
    out["verdict"] = ("UHMW passes as a stop pad: the factored peak is a short-term load ({:.1f} MPa against {:.2f}), and walking loads it to "
                      "{:.2f} MPa against its long-term {:.3f} ({}; POM's creep factor, unconservative for UHMW, so that pass rests on a "
                      "{:.1f} times margin, not on a UHMW creep figure). It fails its long-term limit if the peak twist were held ({:.2f} times): "
                      "for a held twist the 6061 metal pad of twist_design.json passes ({:.1f} MPa allowed).").format(
        peak, u["short_term_allow_mpa"], walk, u["long_term_allow_mpa"], u["tag"], u["long_term_allow_mpa"] / walk, peak / u["long_term_allow_mpa"],
        alw["al_bearing_yield_over_1_5_mpa"])
    return out


def make_choice(design, out):
    rows = [level_row(design, out, lev) for lev in out["levels"]]
    rows.sort(key=lambda r: r["rank_key"])
    for i, r in enumerate(rows):
        r["rank"] = i + 1
    best = rows[0]
    rec = option_record(design, out, best["level"], best["option"])
    ru = rows[1] if len(rows) > 1 else None
    runner = option_record(design, out, ru["level"], ru["option"]) if ru else None
    ring_id = next((o["id"] for o in design["levels"][best["level"]]["options"] if o["kind"] == "thin_ring" and "020" in o["id"]), None)
    ring = option_record(design, out, best["level"], ring_id) if ring_id else None
    lo = out["levels"][best["level"]]
    tilt = lo.get("tilt")
    # gates, computed
    bd = design["per_level"][best["level"]]["buildable"]
    g1_routes = {**bd["custom_parts_routes"], "shaft": bd["shaft"]["route"]}
    sb = bd.get("sleeve_bores") or {}
    g1 = {"pass": all(bool(v) for v in g1_routes.values()) and "bought" in bd["shaft"]["route"],
          "criterion": "every custom part has a route on Joe's equipment (adr-0021); bought catalogue parts allowed",
          "routes": g1_routes, "sleeve_bores": sb,
          "waits_on": ["rm.v1-printing-qualified (printed pieces and facet faces)",
                       (f"the sleeve's two seats are cut from both ends ({sb['seats_end_to_end_mm']:.1f} mm end to end against the 10 mm tool's "
                        f"{sb['pocket_reach_mm']:.0f} mm pocket reach): their coaxiality waits on {sb['waits_on']}"
                        if sb and not sb.get("one_setup") else
                        "none for the sleeve at the clearance-plus-retainer seat (inside adr-0024 D2's assumed band)")]}
    retainer_per_level = False
    g3 = {"pass": not retainer_per_level,
          "criterion": "no bonded or sealed per-level assembly; glue only on the grease side of a loose cover",
          "note": "the anti-twist pads are screwed (no glue); the only compound is the bearing retainer in the single twist joint's sleeve, "
                  "which is not a per-level assembly: passes on the words, flagged for Joe"}
    fg = rec["fit_gates"]
    op_ = rec["housing"]["outline_per_part"]
    canal_ = max(op_.items(), key=lambda kv: kv[1].get("canal_intrusion_mm") or 0.0)
    tol = G4_OUTLINE_TOL_MM
    aw_items = {
        "inside_fitted_vertebra_outline": {"value_mm": rec["departure_from_bone_mm"], "limit_mm": tol,
                                           "pass": bool(rec["departure_from_bone_mm"] <= tol),
                                           "what": "largest distance any part stands outside the real bone outline (housing_outline_per_part departure_mm)"},
        "inside_the_body": {"value_mm": rec["shaft"]["outside_body_mm"], "limit_mm": tol, "pass": bool(rec["shaft"]["outside_body_mm"] <= tol),
                            "inside_body_mm": rec["shaft"]["inside_body_mm"],
                            "shaft_length_mm": rec["shaft"]["to_mm"] - rec["shaft"]["from_mm"],
                            "what": "length of the shaft outside the vertebral bodies"},
        "clear_of_the_canal": {"value_mm": canal_[1]["canal_intrusion_mm"], "part": canal_[0], "limit_mm": tol,
                               "pass": bool(canal_[1]["canal_intrusion_mm"] <= tol),
                               "what": "how far a part reaches into the spinal canal's outline (inside the ring, outside the bone)"},
        "under_the_skin_over_the_spinous_row": {"value_mm": fg["skin_offset_5mm"]["value_mm"],
                                                "pass": bool(fg["skin_offset_5mm"]["pass"]
                                                             and fg["not_visible_behind_spinous_transverse_envelope"]["pass"]),
                                                "what": "skin clearance >= 5 mm and nothing visible behind the spinous/transverse envelope"}}
    fails_ = [v["value_mm"] - v["limit_mm"] for v in aw_items.values() if not v["pass"] and "limit_mm" in v]
    g4_aw = {"pass": all(v["pass"] for v in aw_items.values()), "items": aw_items,
             "criterion": ("the ticket's G4 as written: 'Inside the fitted vertebra outlines on the real outline (not diameters), the body, "
                           f"and under the skin over the spinous row'; inside = within {tol:g} mm [design, the meshes' stated accuracy]"),
             "least_failing_margin_mm": min(fails_) if fails_ else None}
    g4_rs = {"pass": bool(fg["all_pass"]),
             "criterion": "skin >= 5 mm, not visible behind the spinous/transverse envelope, rib clearance to the "
                          "other piece >= 1 mm over the full sweep (rule 1)",
             "values": {k: v.get("value_mm") for k, v in fg.items() if isinstance(v, dict)},
             "crosses_negotiable": "departures from the fitted vertebra shapes (cost: visible difference under the skin)",
             "cost": {"visible_difference_under_skin_from_housing_mm": fg["not_visible_behind_spinous_transverse_envelope"]["value_mm"],
                      "visible_difference_note": "by the visibility check (posterior raster, 0.5 mm): the housing stands nowhere behind the "
                                                 "spinous/transverse envelope; the spinous row's sideways step at the joint is the twist's "
                                                 "own cost, not the block's (open_items.jog)",
                      "canal_used_mm": canal_[1]["canal_intrusion_mm"],
                      "canal_note": "the canal is unused in this robot (the wiring runs through the shaft bore)",
                      "departure_from_bone_mm": rec["departure_from_bone_mm"],
                      "cage_volume_ml": rec["cage_volume_ml"],
                      "departure_note": "the departure is inside the cage, under the envelope; the block's reshaped part takes this cage room"},
             "needs": "Joe's acceptance of the reshaped block (a Negotiable crossing)"}
    g4 = {"pass": g4_aw["pass"], "reading": "as written (gates.G4_as_written); the reshaped-block reading is gates.G4_with_block_reshaped",
          "criterion": g4_aw["criterion"]}
    od = design["loads_detail"][best["level"]]["options"][best["option"]]
    g5_items = {"bearing_s0_ge_1_5": rec["s0"] >= 1.5, "bearing_life": od["life"]["passes"], "print_under_sleeve": od["housing"]["print_passes"],
                "shaft_steel": max(rec["shaft"]["von_mises_mpa"], rec["shaft"]["von_mises_with_factored_twist_mpa"]) <= rec["shaft"]["allow_mpa"]
                and rec["shaft"]["misalignment_arcmin"] <= 10.0,
                "anti_twist_faces": rec["anti_twist_below"]["recommended"] is not None}
    btags = sorted({b["tag"] for b in rec["bearings"]})
    sourced = all(t == "primary" for t in btags)
    g5 = {"pass": all(g5_items.values()), "items": g5_items,
          "reading": "computed on the ratings available (bearing ratings tagged %s)" % ", ".join(btags),
          "criterion": "every contact, bearing and print within its rating (s0 >= 1.5 on x1.5 loads; print short-term / 1.5)",
          "rating_sourced": sourced,
          "s0_margin_pct": 100 * (1 - 1.5 / rec["s0"])}
    g5_aw = {"pass": (all(g5_items.values()) if sourced else None),
             "criterion": "the ticket's G5 as written: every contact, spring and bearing within its sourced rating",
             "note": ("not shown: the bearing ratings are %s, not read from the maker's table; on them s0 = %.2f against 1.5, so a static "
                      "rating %.0f %% lower fails" % (", ".join(btags), rec["s0"], 100 * (1 - 1.5 / rec["s0"])))
                     if not sourced else "ratings read from the maker"}
    stock = all(b["tag"] != "unsourced" for b in rec["bearings"])
    rib9 = [r for r in rec["ribs"] if r["rib"][1:] == "9"]
    rng_full = out["levels"][best["level"]]["range_each_way_deg"]
    rib9_ok = bool(rib9) and all(r["class"] in ("crossing", "lower", "upper") and (r.get("clearance_to_lower_parts_mm") is None
                                                                                     or r["clearance_to_lower_parts_mm"] >= 1.0) for r in rib9)
    spinous_ok = bool(fg["not_visible_behind_spinous_transverse_envelope"]["pass"]) and rec["spinous_cut_mm3"] is not None
    g2_joint = {"pass": None, "note": "G2 is the column's bend gate; for this joint see gates.G2"}
    rest_ok = bool(g1["pass"] and g3["pass"] and rib9_ok and spinous_ok and stock and best["frozen_ok"])
    promising = {"pass": bool(rest_ok and g4_aw["pass"] and g5_aw["pass"] is True),
                 "reading": "as written: G4 as written (gates.G4_as_written) and G5 on sourced ratings (gates.G5_as_written)",
                 "pass_if_reshaped_block_accepted_and_rating_confirmed": bool(rest_ok and g4_rs["pass"] and g5["pass"]),
                 "fails_as_written_on": ([k for k, v in (("G4 as written", g4_aw["pass"]), ("G5 on sourced ratings (not shown)", g5_aw["pass"]))
                                          if v is not True]),
                 "criterion": ("ticket Promising, twist joint: passes G1 to G5 at full range, fits with rib 9 and the spinous row handled, needs "
                               "only stock bearings; plus the Frozen wording respected. As written it needs G4 as written and G5 on sourced "
                               "ratings; the conditional reading uses G4 with the block reshaped and G5 on the fetch-summary ratings. "
                               "Computed: G1, G3 at the full range "
                               f"({rng_full:g} deg each way); G2 is the column's bend gate (not applicable to this joint, gates.G2); rib 9 rides "
                               "with the upper piece and clears the lower piece by >= 1 mm over the sweep; the spinous row: the housing is not "
                               "visible and the upper spinous process is cut to clear (spinous_cut_mm3), the step it leaves is visible "
                               "(open_items.jog); bearings tagged fetch-summary or better"),
                 "full_range_each_way_deg": rng_full, "G1_to_G5": {"G1": g1["pass"], "G2": g2_joint["pass"], "G3": g3["pass"], "G4": g4["pass"],
                                                                   "G4_with_block_reshaped": g4_rs["pass"], "G5": g5_aw["pass"],
                                                                   "G5_on_fetch_summary_ratings": g5["pass"]},
                 "rib9_handled": rib9_ok, "rib9": [f"{r['rib']}: {r['handling'][:60]}..." for r in rib9],
                 "spinous_row_handled": spinous_ok, "spinous_cut_mm3": rec["spinous_cut_mm3"],
                 "stock_bearings": stock, "bearing_tag": sorted({b["tag"] for b in rec["bearings"]}),
                 "rests_on": ("not met as written: G4 as written fails (the parts stand %.1f mm outside the bone outline, the shaft is inside "
                              "the vertebral bodies for %g of its %g mm, the sleeve reaches %.2f mm into the canal); G5 rests on the bearings' "
                              "static and dynamic ratings, which are fetch-summary (NSK product pages, package/sources/bearings.md; no maker PDF "
                              "was read): s0 = %.2f against 1.5 on x1.5 loads, so a static rating %.0f %% lower would fail it, and the ticket "
                              "asks for sourced ratings. Met only if Joe accepts the reshaped block (gates.G4_with_block_reshaped) and the "
                              "rating is confirmed from the maker's table."
                              % (rec["departure_from_bone_mm"], rec["shaft"]["inside_body_mm"], rec["shaft"]["to_mm"] - rec["shaft"]["from_mm"],
                                 canal_[1]["canal_intrusion_mm"], rec["s0"], 100 * (1 - 1.5 / rec["s0"])))}
    sh_dr = design["per_level"][best["level"]]["drive"]["sheaf"]
    op = rec["housing"]["outline_per_part"]
    canal = max(op.items(), key=lambda kv: kv[1].get("canal_intrusion_mm") or 0.0)
    shaft_len = rec["shaft"]["to_mm"] - rec["shaft"]["from_mm"]
    jog = out["levels"][best["level"]]["chosen"]["jog"]
    open_items = {
        "wiring_twist_rate": {"value_deg_per_m_each_way": sh_dr["twist_deg_per_m_each_way"],
                              "rating_deg_per_m": sh_dr["rating_deg_per_m_unsourced"], "rating_tag": "unsourced (recalled)",
                              "clamp_spacing_needed_mm": sh_dr["free_length_needed_mm"], "shaft_length_mm": sh_dr["shaft_length_above_clamp_mm"],
                              "gate": False, "note": ("not a gate: the 180 deg per m rating is recalled. Over the shaft the sheaf twists "
                                                      f"{sh_dr['twist_deg_per_m_each_way']:.0f} deg per m each way, {sh_dr['twist_deg_per_m_each_way'] / sh_dr['rating_deg_per_m_unsourced']:.1f} "
                                                      "times that rating; the chosen cable's data sheet decides the clamp spacing")},
        "departure_from_bone_outline": {"value_mm": rec["departure_from_bone_mm"],
                                        "where": max(op.items(), key=lambda kv: kv[1].get("departure_mm") or 0.0)[0],
                                        "note": "inside the cage, under the envelope; fails G4 as written (gates.G4_as_written), costed in "
                                                "gates.G4_with_block_reshaped"},
        "canal_intrusion": {"value_mm": canal[1]["canal_intrusion_mm"], "part": canal[0],
                            "note": "how far the part reaches into the spinal canal's outline (the canal is empty in this robot; the wiring "
                                    "runs through the shaft bore)"},
        "shaft_leaves_vertebral_bodies": {"inside_body_mm": rec["shaft"]["inside_body_mm"], "shaft_length_mm": shaft_len,
                                          "outside_body_mm": rec["shaft"]["outside_body_mm"], "sector": rec["shaft"]["breaks_out_sector"],
                                          "note": (f"the shaft is inside the vertebral bodies for {rec['shaft']['inside_body_mm']:g} of its "
                                                   f"{shaft_len:g} mm; the rest runs outside the body outline ({rec['shaft']['breaks_out_sector']} "
                                                   "first), inside the cage")},
        "jog": {"full_range_mm": rec["jog_mm_at_full"], "at_10deg_mm": jog["jog_mm_at_10deg"],
                "note": "the spinous row steps sideways at the joint: visible under the skin at full twist (for Joe, for_joe item 2)"},
    }
    t9 = design["t9_10_consequence"]
    open_ = [
        "bearing ratings are fetch-summary (NSK product pages); no maker PDF was read (bearings.md)",
        "the housing fit table is fetch-summary (an ISO-type table on a CAD help page); ISO 286 deviations and the shaft fit are recalled (unsourced)",
        "the Misumi-type hollow shaft's catalogue bore at 25 mm OD was not read: 16 mm is a design value; 15 mm is the least that passes a 12 mm sheaf",
        "the lower column's twist torque carries the column below rigidly in the thorax frame and ignores the abdominal mass between tj and each level",
        "the cable twist rating (180 deg per m) is recalled; the chosen sheaf cable's data sheet decides the clamp spacing",
        "Harmonia lists no positions in bodyplan, so the drive's actuator room is reported as radii, not checked against tenants",
        "rib head cuts are measured on 1 mm voxels of the decimated rib meshes: about +/-30 % on the volume",
    ]
    if tilt and not tilt["adopted"]:
        open_.append(f"axis direction kept as the disc normal: the best sagittal tilt ({tilt['best']} deg) changes the shaft and bearing breakout by "
                     f"{tilt['gain_mm']:.1f} mm, under the {TILT_GAIN_MM:g} mm needed")
    for_joe = []
    t9row = next((r for r in rows if r["level"] == "T9/10"), None)
    if t9row:
        for_joe.append({"question": f"T9/10 is in the table but crosses the Frozen wording (joint at, not inside, the block; tendon anchors on T10; "
                                    f"{t9['fe_total_lost_deg']:g} deg flexion-extension and {t9['lb_each_way_lost_deg']:g} deg side bend each way lost; "
                                    f"the worst hold moves {t9['worst_hold_deg_moved_to_other_levels']:.1f} deg onto the other levels). Allow it?",
                        "recommendation": (f"No: keep {best['level']}" if best["level"] != "T9/10" else "Yes, it ranks first by the rule; confirm the bend cost")
                                          + f" (T9/10 ranks {t9row['rank']} of {len(rows)} by the level rule)."})
    for_joe.append({"question": f"The spinous row steps {rec['jog_mm_at_full']:.0f} mm at full twist at the joint (about 2 mm per level in a person). "
                                "Accept a visible step, or cap the range?",
                    "recommendation": "Accept for V1 (the step is under the skin and only at full range: about "
                                      f"{out['levels'][best['level']]['chosen']['jog']['jog_mm_at_10deg']:.0f} mm at 10 deg); a softer back cover over the step "
                                      "is a skin question, not a spine one."})
    for_joe.append({"question": "Retaining compound on the bearing seats of the single twist joint (adr-0024 D3's own seat rule) though it is a bond: "
                                "allowed under G3?",
                    "recommendation": "Yes for this one joint (not a per-level assembly; it is the shop rule for clearance seats); the bought tolerance "
                                      "ring is the no-bond alternative if Joe reads G3 more widely."})
    for_joe.append({"question": "Crossing ribs (9 and 10 at T8/9) ride with the chest and are released from the vertebra below: the lower ribs 11 "
                                "and 12 stay with the pelvis side. Accept that the costal margin turns with the chest?",
                    "recommendation": "Yes: the alternative (a joint or flexure that lets a rib front travel 45 to 55 mm) has no counterpart in a "
                                      "human rib cage (rib-sternum angles under 2 deg, Liebsch 2019)."})
    for_joe.append({"question": (f"G4 as written fails: the housing stands {rec['departure_from_bone_mm']:.1f} mm outside the bone outline, the shaft is "
                                 f"inside the vertebral bodies for {rec['shaft']['inside_body_mm']:g} of its {shaft_len:g} mm and the sleeve reaches "
                                 f"{canal[1]['canal_intrusion_mm']:.2f} mm into the canal. Accept a reshaped block at the joint (the Negotiable item "
                                 "'departures from the fitted vertebra shapes')?"),
                    "recommendation": (f"Yes: its cost is {fg['not_visible_behind_spinous_transverse_envelope']['value_mm']:g} mm of visible difference "
                                       f"under the skin from the housing, {rec['cage_volume_ml']:.1f} mL of cage room and the canal, which this robot "
                                       "does not use. Promising also needs the bearing rating confirmed from the maker's table.")})
    return {"schema": "dg-007-twist-choice/1", "level_rule": LEVEL_RULE, "axis_rule": AXIS_RULE,
            "recommended": rec, "runner_up": runner, "thin_ring": ring,
            "level_table": [{k: v for k, v in r.items()} for r in rows],
            "tilt_check": tilt,
            "gates": {"G1": g1, "G3": g3, "G4": g4, "G4_as_written": g4_aw, "G4_with_block_reshaped": g4_rs, "G5": g5, "G5_as_written": g5_aw,
                      "promising": promising, "open_items": open_items,
                      "G2": {"pass": None, "note": "G2 (no lost motion) is the column's gate, not this joint's: the joint's play is the bearing pair's, "
                                                   "taken out by the preload; the anti-twist facets leave "
                                                   f"{rec['anti_twist_below']['totals']['a_play_each_way_deg']:.2f} deg of twist play each way over the column"}},
            "open": open_, "for_joe": for_joe,
            "sources": {"bearings": "package/sources/bearings.md", "shop": "package/sources/shop-capability.md",
                        "housing_fit_table": "fetch-summary: help.autodesk.com Inventor help 'Radial Bearing Housing Bore Tolerances'",
                        "rib_joints": "inputs/literature/liebsch-2019.md, white-panjabi-1990.md Tables 1-10 and 1-11"}}


# ----------------------------------------------------------------------------------------------------------------- tables

def _f(x, nd=1):
    if x is None:
        return "n/a"
    if isinstance(x, bool):
        return "pass" if x else "FAIL"
    if isinstance(x, (list, tuple)):
        return " to ".join(_f(v, nd) for v in x)
    return f"{x:.{nd}f}"


def _tab(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


def write_tables(res, choice, path):
    L = res["levels"]
    rec = choice["recommended"]
    lines = ["# Twist joint fit: tables (generated by package/scripts/twist_fit.py; do not edit)", "",
             f"Design file: `{res['design_file']}` (status {res['design_status']}). Numbers from `package/data/twist_fit.json` and "
             "`package/data/twist_choice.json`; keys under each table. Meshes are the 2.0 mm decimated fits: about +/-1 mm on every distance.", "",
             "## Rules (fixed before the results)", "", f"- Axis point: {res['axis_rule']}", f"- Level: {res['level_rule']}",
             "- Ribs (rule 1): a rib rides with the piece it is fixed to. Ribs on the upper piece that the housing runs into are re-rooted on the "
             "housing (a number, not a gate). Ribs on the lower piece, and crossing ribs (head below, front joined to the cage) after their head cut, "
             "need >= 1 mm from every part and bone of the other piece over the full twist range (gate). Crossing ribs ride with the chest.", ""]
    lines += ["## Level table (`twist_choice.json level_table`)", ""]
    rows = []
    for r in choice["level_table"]:
        fc = r["spinous_first_contact_deg"]
        rows.append([r["rank"], r["level"], r["frozen_wording"], f"{r['axis_point_id']} ({_f(r['axis_ap_mm'])})", ", ".join(r["ribs_crossing"]) or "none",
                     _f(r["rib_cut_mm3"], 0), _f(r["reroot_max_mm"]), _f(r["spinous_cut_mm3"], 0),
                     f"{fc['positive'] if fc['positive'] is not None else 'none'} / {fc['negative'] if fc['negative'] is not None else 'none'}",
                     _f(r["jog_full_mm"]), f"{r['bearings']} at {_f(r['spacing_mm'], 0)}", _f(r["s0"], 2),
                     f"{_f(r['shaft_inside_body_mm'], 0)} / {_f(r['shaft_outside_body_mm'], 0)}", _f(r["departure_from_bone_mm"]),
                     _f(r["rib_gate_mm"]), _f(r["likeness_rms_17_deg"], 2), _f(r["cage_volume_ml"]), _f(r["drive_torque_nm"]),
                     f"{r['anti_twist']} ({_f(r['anti_twist_play_deg'], 2)} deg)", _f(r["fit_gates_pass"])])
    lines += _tab(["rank", "level", "Frozen wording", "axis point (ap mm)", "ribs crossing", "rib head cut mm3", "rib re-rooted on housing mm",
                   "spinous cut mm3", "spinous contact +/- deg", "jog at full mm", "bearings, spacing mm", "s0", "shaft in / out of body mm",
                   "out of bone outline mm", "rib clearance to other piece mm", "likeness RMS 17 joints deg", "cage volume mL", "drive N m x1.5",
                   "anti-twist (play)", "fit gates"], rows)
    t9 = next((r for r in choice["level_table"] if r["level"] == "T9/10"), None)
    if t9 and t9["bend_cost"]:
        bc = t9["bend_cost"]
        lines += ["", f"T9/10 cost: tendon anchors on {bc['tendon_anchors_on']}, {_f(bc['fe_lost_deg'])} deg flexion-extension and "
                      f"{_f(bc['lb_each_way_lost_deg'])} deg side bend each way lost; worst hold ({bc['worst_hold']}) moves {_f(bc['worst_hold_deg_moved'], 2)} deg "
                      "onto the other eight levels (`twist_design.json t9_10_consequence`)."]
    lines += ["", "## Axis grid per level (`twist_fit.json levels.<level>.grid`)", ""]
    rows = []
    for lev, l in L.items():
        prim = l["primary_option"]
        for pid, p in l["grid"].items():
            o = p["options"][prim]
            fc = p["first_contact_after_facet_removal_deg"]
            rows.append([lev, pid + (" (chosen)" if pid == l["chosen_point"] else ""), _f(p["ap_mm"]), _f(p["ml_mm"]), _f(o["gates"]["all_pass"]),
                         _f(o["headline"]["max_departure_mm"]), _f(o["headline"]["shaft_bearings_departure_mm"]), _f(o["headline"]["rib_gate_mm"]),
                         _f(o["headline"]["reroot_max_mm"]), _f(p["rib_cut_mm3"], 0), _f(p["cut_mm3"], 0),
                         f"{fc['positive'] if fc['positive'] is not None else 'none'} / {fc['negative'] if fc['negative'] is not None else 'none'}",
                         _f(p["jog_full_mm"]), _f(p["shoulder_off_human_mm"]),
                         _f((p.get("s0_by_option") or {}).get(prim, {}).get("s0"), 2)])
    lines += _tab(["level", "point", "ap mm", "ml mm", "primary option gates", "out of outline mm", "shaft+bearings out mm", "rib clearance mm",
                   "re-rooted mm", "rib head cut mm3", "spinous cut mm3", "spinous contact +/-", "jog full mm", "shoulder off human path mm", "s0"], rows)
    tc = choice.get("tilt_check")
    if tc:
        lines += ["", f"Tilt check at the chosen point ({choice['recommended']['level']}): " +
                  "; ".join(f"{k} deg: shaft+bearings out {_f(v['shaft_bearings_departure_mm'])} mm, gates {_f(v['all_gates'])}" for k, v in tc["by_tilt_deg"].items())
                  + f". Adopted: {tc['adopted']} ({tc['rule']})."]
    lines += ["", "## All options at each level's chosen point (`levels.<level>.chosen.options`)", ""]
    rows = []
    for lev, l in L.items():
        for oid, o in l["chosen"]["options"].items():
            h, g = o["headline"], o["gates"]
            rows.append([lev, oid, _f(g["skin_offset_5mm"]["pass"]), _f(g["not_visible_behind_spinous_transverse_envelope"]["pass"]),
                         _f(g["rib_clearance_other_piece_1mm"]["pass"]), _f(h["max_departure_mm"]), _f(h["min_depth_under_envelope_mm"]),
                         _f(h["min_to_skin_mm"]), f"{_f(h['rib_gate_mm'])} ({h['rib_gate_where']})", _f(h["reroot_max_mm"]),
                         _f(o["cage_room"]["outside_bone_in_front_of_canal_ml"])])
    lines += _tab(["level", "option", "skin", "hidden", "ribs", "out of outline mm", "under back envelope mm", "to skin mm",
                   "rib clearance to other piece mm", "rib re-rooted mm", "cage mL"], rows)
    lines += ["", "## Recommended: each part against the vertebral body (mm; + stands outside)", ""]
    rows = []
    for pn, d in rec["housing"]["outline_per_part"].items():
        rows.append([pn, _f(d.get("outside_body_front_mm")), _f(d.get("outside_body_right_mm")), _f(d.get("outside_body_back_mm")),
                     _f(d.get("outside_body_left_mm")), _f(d.get("canal_intrusion_mm")), _f(d.get("departure_mm")), d.get("departure_sector") or "-",
                     _f(d.get("breaks_out_of_body_s_mm"))])
    lines += _tab(["part", "front", "right", "back", "left", "into canal", "out of whole outline", "where", "out of the body between s mm"], rows)
    lines += ["", "## Recommended: ribs (rule 1) (`twist_choice.json recommended.ribs`)", ""]
    rows = [[r["rib"], r["piece"], r["handling"], f"{_f(r['number'])} {r['unit']}"] for r in rec["ribs"]]
    lines += _tab(["rib", "piece", "handling", "number"], rows)
    cm = rec["costal_margin"]
    lines += ["", "Costal margin at full twist: " + "; ".join(
        f"{s}: rib 10 front moves {_f(v['rib10_front_moves_full_mm'])} mm, rib 10 front to rib 11 tip {_f(v['gap_10_to_11_at_0_mm'])} mm at 0, "
        f"{_f(v['gap_10_to_11_at_plus_full_mm'])} / {_f(v['gap_10_to_11_at_minus_full_mm'])} mm at +/- full" for s, v in cm.items()) + "."]
    dr = rec["drive"]
    lines += ["", "## Recommended: drive interface (`recommended.drive`)", "",
              f"- Torque about the joint axis {_f(dr['unfactored_torque_nm'])} N m unfactored, {_f(dr['factored_torque_nm'])} N m with "
              f"x{_f(dr['factor_applied'])} ({dr['factor_note']}); the ticket's 17 N m is about the trunk axis at T12/L1 "
              f"({_f(dr['ticket_tj_ax_unfactored_nm'])} N m unfactored there); walking {_f(dr['walking_torque_p95_nm'])} N m; angle +/-{_f(dr['angle_each_way_deg'])} deg, "
              f"stop {_f(dr['stop_deg'])} deg at {_f(dr['stop_radius_mm'], 0)} mm radius, {_f(dr['stop_force_n'], 0)} N.",
              f"- Reaction path: {dr['reaction_path']}.", f"- Stop: {dr['stop']}."]
    room = dr.get("room") or {}
    for nm, rr in room.items():
        if rr:
            lines.append(f"- Room at the {nm.replace('_', ' ')} (s {_f(rr['s_mm'])} mm): inside the body wall " +
                         ", ".join(f"{k} {_f(v)}" for k, v in rr["body_wall_radius_mm"].items()) + " mm; to the outside of the bone " +
                         ", ".join(f"{k} {_f(v)}" for k, v in rr["outline_radius_mm"].items()) + " mm.")
    lines.append("- Force at radius: " + ", ".join(f"{_f(x['radius_mm'], 0)} mm {_f(x['tangential_force_n'], 0)} N" for x in dr["radius_force_table"]) + ".")
    sh = dr["sheaf"]
    lines.append(f"- Wiring: {_f(sh['bore_mm'])} mm bore (10 mm sheaf {_f(sh['passes_10mm'])}, 12 mm {_f(sh['passes_12mm'])}); twist over the shaft "
                 f"{_f(sh['twist_deg_per_mm_each_way'], 2)} deg per mm each way ({_f(sh['twist_deg_per_m_each_way'], 0)} deg per m); clamps "
                 f"{_f(sh['free_length_needed_mm'], 0)} mm apart for a 180 deg per m cable (unsourced).")
    lines += ["", "## Gates (`twist_choice.json gates`)", ""]
    gt = choice["gates"]
    for k in ("G1", "G3", "G4_as_written", "G4_with_block_reshaped", "G5_as_written", "G5", "promising"):
        pv = gt[k]["pass"]
        lines.append(f"- {k}: {'not shown' if pv is None else _f(pv)}. {gt[k]['criterion']}"
                     + (f" ({gt[k]['reading']})" if gt[k].get("reading") else ""))
    lines.append("- G4 as written, item by item: " + "; ".join(
        f"{k.replace('_', ' ')} {_f(v['value_mm'], 2)} mm" + (f" (limit {_f(v['limit_mm'])})" if "limit_mm" in v else "") + f" {_f(v['pass'])}"
        for k, v in gt["G4_as_written"]["items"].items()) + ".")
    c = gt["G4_with_block_reshaped"]["cost"]
    lines.append(f"- G4 with the block reshaped crosses the Negotiable item '{gt['G4_with_block_reshaped']['crosses_negotiable']}'. Cost: visible "
                 f"difference under the skin from the housing {_f(c['visible_difference_under_skin_from_housing_mm'])} mm; canal used "
                 f"{_f(c['canal_used_mm'], 2)} mm ({c['canal_note']}); {_f(c['departure_from_bone_mm'])} mm out of the bone outline, inside the cage, "
                 f"taking {_f(c['cage_volume_ml'])} mL. Needs {gt['G4_with_block_reshaped']['needs']}.")
    lines.append(f"- G5 as written: {gt['G5_as_written']['note']}.")
    lines.append(f"- G1 sleeve bores: {rec_g1_sleeve(choice['gates'])}.")
    lines.append(f"- Promising (as written): {_f(gt['promising']['pass'])}; if the reshaped block is accepted and the rating confirmed: "
                 f"{_f(gt['promising']['pass_if_reshaped_block_accepted_and_rating_confirmed'])}. {gt['promising']['rests_on']}")
    lines += ["", "## Open items with numbers, not gates (`twist_choice.json gates.open_items`)", ""]
    for k, v in choice["gates"]["open_items"].items():
        lines.append(f"- {k}: {v['note']} (" + ", ".join(f"{kk} {_f(vv, 2)}" for kk, vv in v.items()
                                                            if kk != "note" and isinstance(vv, (int, float)) and not isinstance(vv, bool)) + ").")
    lines += ["", "## Images", ""] + [f"- `twist-fit/{n}`" for n in res.get("images", [])] + [""]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def rec_g1_sleeve(g):
    sb = g["G1"].get("sleeve_bores") or {}
    if not sb:
        return "not computed"
    if sb["one_setup"]:
        return f"both seats in one setup ({sb['seats_end_to_end_mm']:.1f} mm end to end, within the {sb['pocket_reach_mm']:.0f} mm reach)"
    return (f"cut from both ends: the seats span {sb['seats_end_to_end_mm']:.1f} mm end to end, past the 10 mm tool's "
            f"{sb['pocket_reach_mm']:.0f} mm pocket reach, so the far seat is cut after a flip; coaxiality waits on {sb['waits_on']}")


def write_readme(res, choice, design, path):
    rec = choice["recommended"]
    ru = choice["runner_up"]
    lev = rec["level"]
    lt = {r["level"]: r for r in choice["level_table"]}
    r0 = lt[lev]
    st = design["axis_statement"]["levels"][lev]
    b0 = rec["bearings"][0]
    tag = f"{_lv_tag(lev)}_{rec['option']}"
    cr = [r for r in rec["ribs"] if r["class"] == "crossing"]
    at = rec["anti_twist_below"]
    g = choice["gates"]
    L = [
        "# Twist joint: the result of record (read this first)", "",
        "Generated by `package/scripts/twist_fit.py` from `package/data/twist_choice.json` (keys in brackets). Do not edit by hand.", "",
        "## The answer", "",
        f"- **Level: {lev}**, inside the rigid block (upper piece {res['levels'][lev]['upper_piece']}, lower piece {res['levels'][lev]['lower_piece']}). "
        f"Runner-up: {ru['level']} [level_table].",
        f"- **Axis**: through a point {rec['axis_point_level_local_ap_ml_mm'][0]:.1f} mm in front of the disc centre, along the disc's normal "
        f"(top leaning back). The literature only says 'inside the vertebral body near its centre' (White and Panjabi); the body here is "
        f"{2 * st['body_half_depth_mm']:.0f} mm deep (half-depth {st['body_half_depth_mm']:.1f} mm). The facet-arc centre ({st['arc_centre_ap_mm']:.1f} mm) "
        f"is the nominal. Where the robot's single joint sits inside the body is a design choice; it was picked on a 2 mm grid by a rule written down "
        f"first [recommended.axis_rule].",
        f"- **Bearings**: two {b0['designation']}-2RS ({b0['id_mm']:g} x {b0['od_mm']:g} x {b0['width_mm']:g} mm), {rec['spacing_mm']:.0f} mm apart, "
        f"static safety {rec['s0']:.2f} on loads x1.5 (need 1.5). Shaft: bought hollow hardened steel {rec['shaft']['od_mm']:g} mm, "
        f"{rec['shaft']['bore_mm']:g} mm bore for the wiring; no lathe needed [recommended.shaft].",
        f"- **Range**: {rec['range_each_way_deg']:g} deg each way, hard stop at {rec['stop_deg']:g} deg. Drive torque about the joint axis "
        f"{rec['drive']['unfactored_torque_nm']:.1f} N m unfactored, {rec['drive']['factored_torque_nm']:.1f} N m with the package's "
        f"x{rec['drive']['factor_applied']:g} (the ticket puts 1.5 on bends only; applied to twist here by design). The ticket's 17 N m is the "
        f"twist about the trunk axis at T12/L1 ({rec['drive']['ticket_tj_ax_unfactored_nm']:.1f} N m unfactored), a different axis and level. "
        f"Walking {rec['drive']['walking_torque_p95_nm']:.1f} N m [recommended.drive].",
        f"- **Ribs**: {_ribnums(cr)} (both sides) cross the joint. They turn with the chest, and their heads are "
        f"freed from the vertebra below ({sum(r['number'] for r in cr):.0f} mm3 of rib head cut in all). Ribs 11 and 12 stay with the lower piece and "
        f"clear the chest side by {r0['rib_gate_mm']:.1f} mm at worst. Where the housing runs into a rib head on the same piece, the printed head is "
        f"re-rooted on it (up to {r0['reroot_max_mm']:.1f} mm) [recommended.ribs].",
        f"- **What shows**: the housing is hidden; the step is not. The housing stays {rec['under_back_envelope_mm']:.0f} mm under the "
        f"spinous/transverse envelope and {rec['skin_clearance_mm']:.0f} mm from the skin. But the spinous row steps sideways at the joint: "
        f"{g['open_items']['jog']['full_range_mm']:.1f} mm at full twist, {g['open_items']['jog']['at_10deg_mm']:.1f} mm at 10 deg, visible under "
        f"the skin (for Joe, item 2). The housing sticks out of the bone outline by up to {rec['departure_from_bone_mm']:.1f} mm, inside the cage "
        f"({rec['cage_volume_ml']:.0f} mL of cage room), and reaches {g['open_items']['canal_intrusion']['value_mm']:.2f} mm into the canal outline "
        f"({g['open_items']['canal_intrusion']['part']}); the shaft is inside the vertebral bodies for only "
        f"{g['open_items']['shaft_leaves_vertebral_bodies']['inside_body_mm']:g} of its {g['open_items']['shaft_leaves_vertebral_bodies']['shaft_length_mm']:g} mm.",
        f"- **Wiring (open item, not a gate)**: the sheaf twists {g['open_items']['wiring_twist_rate']['value_deg_per_m_each_way']:.0f} deg per m "
        f"each way over the shaft, against a {g['open_items']['wiring_twist_rate']['rating_deg_per_m']:.0f} deg per m rating that is recalled "
        f"(unsourced); clamps {g['open_items']['wiring_twist_rate']['clamp_spacing_needed_mm']:.0f} mm apart would meet it [gates.open_items].",
        f"- **Sleeve bores**: {rec_g1_sleeve(g)} [gates.G1.sleeve_bores].",
        f"- **Column below**: kept from twisting by stop faces at the facets with replaceable UHMW pads ({at['recommended']}); up to "
        f"{at['totals']['a_worst_uhmw_side_mm']:.0f} mm square; {at['totals']['a_play_each_way_deg']:.1f} deg of twist play each way over the whole column "
        f"(round 2's open facets: 6.6 deg) [recommended.anti_twist_below]. Pad: {at['pad_check']['verdict']} The "
        f"{at['pad_check']['bare_facet_patch_pressure_mpa']:.1f} MPa in the totals is the bare facet patch, not the pad [recommended.anti_twist_below.pad_check].",
        f"- **Shaft stress**: {rec['shaft']['von_mises_mpa']:.1f} MPa von Mises in the governing bend case (bending and axial "
        f"{rec['shaft']['bending_axial_mpa']:.1f} MPa, that case's own twist {rec['shaft']['case_torque_nm']:.2f} N m); with the factored drive twist "
        f"{rec['shaft']['factored_twist_nm']:.1f} N m taken at the same time {rec['shaft']['von_mises_with_factored_twist_mpa']:.1f} MPa; allowed "
        f"{rec['shaft']['allow_mpa']:.1f} MPa [recommended.shaft].",
        f"- **Gates**: G1 {_f(g['G1']['pass'])}, G2 not this joint's gate (the column's), G3 {_f(g['G3']['pass'])} (flagged), "
        f"G4 as written {_f(g['G4_as_written']['pass'])} (out of the bone outline {g['G4_as_written']['items']['inside_fitted_vertebra_outline']['value_mm']:.1f} mm, "
        f"shaft outside the bodies {g['G4_as_written']['items']['inside_the_body']['value_mm']:g} mm, into the canal "
        f"{g['G4_as_written']['items']['clear_of_the_canal']['value_mm']:.2f} mm, each against {G4_OUTLINE_TOL_MM:g} mm), G4 with the block reshaped "
        f"{_f(g['G4_with_block_reshaped']['pass'])} (crosses the Negotiable item on departures from the vertebra shapes: "
        f"{g['G4_with_block_reshaped']['cost']['visible_difference_under_skin_from_housing_mm']:g} mm visible difference under the skin from the housing, {g['G4_with_block_reshaped']['cost']['cage_volume_ml']:.1f} mL of cage, the unused canal), "
        f"G5 as written {'not shown' if g['G5_as_written']['pass'] is None else _f(g['G5_as_written']['pass'])} (G5 on the fetch-summary ratings "
        f"{_f(g['G5']['pass'])}); the ticket's 'promising' test for a twist joint, as written: {_f(g['promising']['pass'])}; if Joe accepts the "
        f"reshaped block and the rating is confirmed from the maker's table: {_f(g['promising']['pass_if_reshaped_block_accepted_and_rating_confirmed'])} "
        f"(full range {g['promising']['full_range_each_way_deg']:g} deg, rib 9 {'handled' if g['promising']['rib9_handled'] else 'NOT handled'}, "
        f"spinous row {'handled' if g['promising']['spinous_row_handled'] else 'NOT handled'}, stock bearings "
        f"{'yes' if g['promising']['stock_bearings'] else 'no'}). {g['promising']['rests_on']} [gates].", "",
        "## The pictures", "",
        "- `recommended.png`: one page. Left the side cut, middle the back at full twist, right the top cut at the upper bearing, with five call-outs.",
        f"- `{tag}_a-side.png`: side cut through the middle of the spine: shaft (blue), bearings (orange), sleeve (green), skin (grey line).",
        f"- `{tag}_b-back.png`: from behind, as under the skin: blue = housing hidden under the bones; red would show (there is none).",
        f"- `{tag}_c-top.png`: cuts across the spine at each bearing, with the ribs and the skin.",
        f"- `{tag}_d-3q.png`: from behind, right and above, half the spine cut away.",
        f"- `{_lv_tag(lev)}_e-twist-back.png`: from behind, neutral and at full twist, with the ribs: the step in the spinous row and which ribs turn.",
        "- `<level>_overview.png` (one per level) and `comparison_levels.png`: the three candidate levels on the same footing.", "",
        "## For Joe to decide", "",
    ]
    for i, q in enumerate(choice["for_joe"], 1):
        L.append(f"{i}. {q['question']} Recommendation: {q['recommendation']}")
    L += ["", "Details: `fit-tables.md` (this folder), `axis-derivation.md`, `../data/twist_design_tables.md`.", ""]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def default_design():
    return DESIGN_FINAL if DESIGN_FINAL.exists() else DESIGN_PROV


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--design")
    ap.add_argument("--make-provisional", action="store_true")
    ap.add_argument("--no-figures", action="store_true")
    ap.add_argument("--quick", action="store_true", help="two axis points per level, no tilt check (iteration only)")
    ap.add_argument("--levels")
    ap.add_argument("--choice-only", action="store_true",
                    help="rebuild twist_choice.json, fit-tables.md and README.md from the saved twist_fit.json and the design (seconds; "
                         "use after a change to twist_design.py or to the choice assembly, not after a change to the fit itself)")
    a = ap.parse_args(argv)
    if a.choice_only:
        design_path = Path(a.design) if a.design else default_design()
        design = json.loads(design_path.read_text(encoding="utf-8"))
        res = json.loads((DATA / "twist_fit.json").read_text(encoding="utf-8"))
        choice = r4(make_choice(design, res))
        res["choice_summary"] = {k: choice[k] for k in ("recommended", "runner_up")}
        res = r4(res)
        (DATA / "twist_fit.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        (DATA / "twist_choice.json").write_text(json.dumps(choice, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        FIGDIR.mkdir(parents=True, exist_ok=True)
        write_tables(res, choice, FIGDIR / "fit-tables.md")
        write_readme(res, choice, design, FIGDIR / "README.md")
        print("choice-only: rebuilt twist_choice.json, fit-tables.md, README.md; recommended", choice["recommended"]["level"],
              "promising", choice["gates"]["promising"]["pass"])
        return
    if not MESH.exists():
        sys.exit(f"meshes absent: {MESH}")
    if a.make_provisional:
        DESIGN_PROV.write_text(json.dumps(make_provisional(Geo()), indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print("wrote", DESIGN_PROV.relative_to(G))
        return
    design = Path(a.design) if a.design else default_design()
    res = run(design, levels=a.levels.split(",") if a.levels else None, figures=not a.no_figures, quick=a.quick)
    print("design:", res["design_file"])
    for r in res["_choice"]["level_table"]:
        print(r["rank"], r["level"], r["option"], r["axis_point_id"], "gates", r["fit_gates_pass"], "dep", r["departure_from_bone_mm"])


if __name__ == "__main__":
    main()
