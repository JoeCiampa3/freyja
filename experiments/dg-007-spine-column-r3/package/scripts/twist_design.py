"""dg-007 part B: the twist joint inside the rigid block. Axis, range, loads, bearings, shaft, housing, thin ring, logistics.

Entry point: python twist_design.py [--provisional]
  -> package/data/twist_design.json, package/data/twist_design_tables.md, package/data/bearing_catalogue.json,
     package/twist-fit/axis-derivation.md, package/figures/twist_axis_top.png, package/figures/twist_axis_side.png
  --provisional writes only the axis and provisional options to twist_design.json (status "provisional").

Deterministic: sorted keys, rounded floats, no timestamps, no absolute paths.

Inputs (read only):
  inputs/meshes/freyja-ribcage-spine.obj, -ribs.obj           facet patches, rib heads and fronts
  ../dg-006-spine-column-r2/package/data/levels.json          level frames (disc centre, normal, ap, ml) T7/8..L5/S1
  data/skeleton/spine_column.json                             body centres and spinous tips T1..L5, model joints in mesh mm
  package/data/rom.json                                       in-vivo twist per level (17 levels), T1-S1 totals, walking
  sim/models/freyja.xml (via sim/scripts/spine_loads.py)      masses and poses of record 0049's static holds and moves
  sim/benchmarks/spine_articulation.json, spine_gait_signed.json   tj_* torques (cross-check, walking bound)
  package/sources/bearings.md                                 the bearing rows (tags there; copied into C["bearings"] below)

FRAME: mesh mm, global x anterior, y up, z right. Level-local [ap, n, ml] about the disc centre (round 2 levels.json convention).

MODEL, every assumption:
 A1 Axis point. The facet contact patches of each level (upper bone's samples within the closest gap + 1.5 mm of the lower bone,
    6 < |ml| < 30 mm, behind the posterior wall: round 2 levels.py's facet selection, widened by 0.5 mm) are projected on the disc
    plane. Two estimates of the centre of the arc they lie on: (i) an algebraic circle fit (Kasa) to all patch points, (ii) the point
    nearest, in least squares, to every patch sample's surface-normal line (a facet that turns about a centre has its normals through
    it). The axis point is (i) [design: it is the estimate that does not depend on noisy mesh normals]; the uncertainty is the larger of
    the distance (i)-(ii) and the circle-fit residual, over the four levels T7/8..T10/11 [design].
 A2 Axis direction: the disc normal of the level (levels.json frame.n). Compared against the line through the body centres of the two
    vertebrae (spine_column.json body_centre_mm) and the neighbouring levels' normals; the angle uncertainty is the largest of those
    differences [design].
 A3 Loads: the model's bodies above the level in each record 0049 case (spine_loads.Articulator poses), the thorax body (17.095 kg)
    split into 400 slices along its own long axis (tj to cj) with a linear mass density matched to its mass and centre-of-mass height
    [design]; each slice at the thorax centre of mass's ap/ml offset; the thorax inertia not carried by the slice line is shared
    pro rata by mass [design]. Bound: the whole thorax above the level. Moves add m a and I alpha + w x I w from MuJoCo's body
    accelerations (mj_rnePostConstraint). Cross-check: the same sum at the thoracolumbar joint must reproduce the file's tj_* torques.
 A4 Bearings: two radial ball bearings at heights h1 (lower, located, takes all axial load) and h2 = h1 + s above the joint plane along
    the axis; the housing is rigid; the twist torque goes through the drive. Radial reactions from force and moment balance about the
    joint point (vectors, per case). P0 = max(Fr, 0.6 Fr + 0.5 Fa) (ISO 76 for radial ball bearings, unsourced recall).
 A5 Shaft: a tube fixed in the lower piece at the joint plane, a cantilever carrying the two bearing reactions; Euler-Bernoulli.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
PKG = HERE.parents[1]
G = PKG.parent
REPO = HERE.parents[4]
sys.path.insert(0, str(HERE.parent))
import r2path  # noqa: E402  (round 2's pinned package, vendored under package/r2)
R2 = r2path.R2_PKG
MESH = G / "inputs" / "meshes"
DATA = PKG / "data"
import spinelib  # noqa: E402

LEVELS = ["T7/8", "T8/9", "T9/10"]
FIT_LEVELS = ["T7/8", "T8/9", "T9/10", "T10/11"]
ALL17 = ["T1/2", "T2/3", "T3/4", "T4/5", "T5/6", "T6/7", "T7/8", "T8/9", "T9/10", "T10/11", "T11/12", "T12/L1",
         "L1/2", "L2/3", "L3/4", "L4/5", "L5/S1"]
VOBJ = {"T1": "first", "T2": "second", "T3": "third", "T4": "fourth", "T5": "fifth", "T6": "sixth", "T7": "seventh", "T8": "eighth",
        "T9": "ninth", "T10": "tenth", "T11": "eleventh", "T12": "twelfth"}
RAD = math.pi / 180.0

# ============================================================================================================== constants (one block)
C = {
    "load_factor": 1.5,               # ticket: 1.5 on bends; applied here to the whole wrench for the bearing, shaft and housing checks [design]
    "s0_required": 1.5,               # bearings.md B10: ball bearings, low certainty (peak loading), continuous motion, some permanent
                                      # deformation acceptable: s0 >= 1.5 (fetch-summary). Chosen before any s0 was computed.
    "s0_strict": 2.0,                 # bearings.md B10: the same row, no permanent deformation acceptable; reported beside, not gated
    "life_cycles": 1.0e7,             # [design] walking cycles (strides) over the robot's life (brief)
    "gap_plane_mm": 3.0,              # [design] running gap between the joint plane and the lower bearing's face
    "clamp_mm": 12.0,                 # [design] shaft length held in the lower piece below the joint plane
    "top_interface_mm": 10.0,         # [design] shaft length above the upper bearing for the drive hub and the stop
    "sleeve_wall_mm": 3.0,            # [design] aluminium sleeve wall around the bearing outer rings
    "ring_housing_wall_mm": 4.0,      # [design] metal housing wall around a thin-section ring
    "spacings_mm": list(range(30, 95, 5)),
    "bores_sheaf_mm": [13.0, 15.0, 16.0],   # ticket 13 mm; round 2: a 12 mm sheaf fails four levels at a 96 mm bend radius, so 15 and 16 also
    "min_wall_mm": 1.5,               # [design] thinnest shaft wall accepted
    "dgbb_misalignment_arcmin": 10.0,  # upper end of a deep-groove ball bearing's permissible misalignment, 2 to 10 arcmin (unsourced recall)
    "dgbb_mu": 0.0015,                # friction coefficient of a deep-groove ball bearing, simplified method (unsourced recall)
    "dgbb_axial_static_frac": 0.5,    # largest static axial load of a deep-groove ball bearing as a fraction of C0 (unsourced recall; round 2 hardware.md)
    "stop_overtravel_deg": 2.0,       # [design] hard stop beyond the design range
    "stop_radius_mm": 25.0,           # [design] radius of the stop lug from the axis
    "facet_running_fit_mm": 0.1,      # round 2 [design] closed facet clearance
    "dome_r_mm": 12.0,                # round 2 lead column: dome sphere radius 12 mm (conventions)
    "key_pin_shear_allow_mpa": 300.0,  # [design] allowable shear of a hardened steel dowel at factored load (about half of a 600+ MPa shear strength, unsourced)
    "materials": {                    # unsourced recall (handbook values); E GPa, yield MPa, fatigue strength MPa
        "6061-T6": {"e_gpa": 68.9, "sy_mpa": 276.0, "fatigue_mpa": 96.5, "density": 2.70, "tag": "unsourced"},
        "7075-T6": {"e_gpa": 71.7, "sy_mpa": 503.0, "fatigue_mpa": 159.0, "density": 2.81, "tag": "unsourced"},
        "steel C45 (normalised)": {"e_gpa": 210.0, "sy_mpa": 340.0, "fatigue_mpa": 275.0, "density": 7.85, "tag": "unsourced"},
    },
    "stress_rule": "factored von Mises <= yield / 1.5 [design, the ticket's peak rule for the print applied to metal]",
    "thorax_slices": 400,             # [design]
    "grid_step_mm": 2.0,              # brief: axis grid in 2 mm steps
    "grid_front_fraction": 5.0 / 6.0,  # [design] grid ends at the middle of the body's front third (posterior rim + 5/6 depth)
    "moving_below": {"T7/8": "T9/10", "T8/9": "T9/10", "T9/10": "T10/11"},   # first moving level below the block for each joint level
    "facet_pad_area_rule": "[design] pi/4 x the two largest facet patch extents (levels.json local.facets.<side>.patch_extent_mm)",
    "facet_running_fit_play_mm": 0.1,  # round 2 [design] closed facet clearance (same as facet_running_fit_mm)
    "mu_pad": 0.3,                    # upper end of UHMW-PE on steel 0.15 to 0.3 (materials.json uhmw_pe mu_dynamic_steel, fetch-summary); PETG
                                      # on PETG unsourced, taken the same [design]
    "mu_pom": 0.35,                   # upper end of POM-H on steel 0.2 to 0.35 (materials.json pom_h, fetch-summary)
    "dome_bore_mm": 13.0,             # lead column centre passage (conventions: 16 x 13 tube)
    "cup_wall_mm": 3.0,               # round 3 detail: POM cup 3 mm (detail_tables.md, '3 mm cup')
    "key_slot_clearance_mm": 0.05,    # [design] milled slot running clearance for the dome key
    "spring_rod_free_mm": 10.0,       # [design] guide-rod overhang carrying the side load of a spring unit used as a torque link
    "steel_rod_allow_mpa": 655.0 / 1.5,  # 4140 Q&T yield 655 MPa (materials.json shaft_steels, unsourced) / 1.5 [design]
    "rod_clearance_mm": 0.05,         # [design] guide-rod running clearance in its bush
    "facet_face_max_mm": 12.0,        # [design] largest square stop face at a facet position: the bone's facet patches are 6 to 17 mm
                                      # (levels.json patch_extent_mm); a face up to 12 x 12 mm is a local change of the printed facet
    "sheaf_d_mm": [10.0, 12.0],       # round 3 detail_tables.md section 5: 10 mm passes round 2's centre route; 12 mm needs a 15 mm bore
    "sheaf_bore_needed_mm": {"10.0": 13.0, "12.0": 15.0},
    "cable_twist_rating_deg_per_m": 180.0,  # typical torsion rating of a robot cable, +/-180 deg per m (unsourced recall); to be read from
                                            # the chosen cable's data sheet
    "preload_n": [50.0, 100.0],       # [design] light axial preload of the pair by a wave spring on the floating outer ring (unsourced practice)
    "stop_overtravel_note": "stop 2 deg beyond the design range [design]",
    "rib_attach_note": ("rib k's head articulates with the bodies of T(k-1) and Tk for k = 2..9, rib 10 mostly with T10, ribs 11 and 12 with "
                        "their own vertebra; ribs 1 to 7 reach the sternum, 8 to 10 the costal margin through cartilage, 11 and 12 float "
                        "(textbook anatomy, unsourced recall)"),
}


def bearing_rows():
    """The catalogue (bearings.md). Every row carries its tag."""
    nsk = "NSK product page nsk.com/engineering/<n>-dgbb-sr.html (bearings.md B1-B7)"
    unk = "recalled typical maker-table value (unsourced); ISO 15 dimensions"
    rows = [
        # designation, d, D, B, Cr kN, C0r kN, mass g, source, tag
        ("6803", 17, 26, 5, 2.21, 1.27, 7, unk, "unsourced"),
        ("6804", 20, 32, 7, 4.00, 2.47, 19, unk, "unsourced"),
        ("6805", 25, 37, 7, 4.95, 3.15, 21, nsk + " 6805", "fetch-summary"),
        ("6806", 30, 42, 7, 5.20, 3.65, 24, nsk + " 6806N (snap-ring groove variant; same ratings row)", "fetch-summary"),
        ("6807", 35, 47, 7, 4.90, 4.05, 29, unk, "unsourced"),
        ("6808", 40, 52, 7, 7.00, 5.55, 31, nsk + " 6808N (snap-ring groove variant; same ratings row)", "fetch-summary"),
        ("6903", 17, 30, 7, 4.65, 2.58, 18, unk, "unsourced"),
        ("6904", 20, 37, 9, 6.40, 3.70, 36, unk, "unsourced"),
        ("6905", 25, 42, 9, 7.75, 4.55, 42, nsk + " 6905", "fetch-summary"),
        ("6906", 30, 47, 9, 7.95, 5.00, 52, nsk + " 6906", "fetch-summary"),
        ("6907", 35, 55, 10, 10.6, 7.25, 80, unk, "unsourced"),
        ("6908", 40, 62, 12, 15.0, 10.0, 112, nsk + " 6908", "fetch-summary"),
        ("6003", 17, 35, 10, 6.00, 3.25, 39, unk, "unsourced"),
        ("6004", 20, 42, 12, 9.40, 5.00, 69, unk, "unsourced"),
        ("6005", 25, 47, 12, 10.1, 5.85, 80, unk, "unsourced"),
        ("6006", 30, 55, 13, 14.6, 8.30, 116, nsk + " 6006", "fetch-summary"),
    ]
    out = []
    for des, d, D, B, cr, c0, mass, src, tag in rows:
        out.append({"designation": des, "kind": "deep_groove_ball", "d": d, "D": D, "B": B, "C_r_kn": cr, "C0_r_kn": c0, "mass_g": mass,
                    "limiting_axial_static_kn": C["dgbb_axial_static_frac"] * c0,
                    "limiting_axial_note": "0.5 x C0 (unsourced recall, round 2 hardware.md section 3)",
                    "price": None, "price_note": "no price read (Misumi and RS hosts blocked; RS page titles only)",
                    "source": src, "tag": tag,
                    "dims_tag": "fetch-summary" if tag == "fetch-summary" else "unsourced"})
    rings = [
        {"designation": "INA CSXA020 / Kaydon KA020XP0", "kind": "thin_section_four_point", "d": 50.8, "D": 63.5, "B": 6.35,
         "C0_kn": 1710 * 4.44822 / 1000, "C_kn": 790 * 4.44822 / 1000, "mass_g": 0.1 * 453.6,
         "rating_basis": "applied.com KA020XP0 page: 'Static load rating (max) 1710 lbf', 'Dynamic 790 lbf'; radial, thrust and moment "
                         "ratings not listed separately (bearings.md B8)", "moment_rating": None,
         "price": None, "source": "applied.com item 102129376 (bearings.md B8)", "tag": "fetch-summary"},
        {"designation": "INA CSXA025 / Kaydon KA025XP0", "kind": "thin_section_four_point", "d": 63.5, "D": 76.2, "B": 6.35,
         "C0_kn": 1710 * 4.44822 / 1000 * (69.85 / 57.15), "C_kn": None, "mass_g": None,
         "rating_basis": "no rating read; static rating scaled from KA020XP0 by pitch diameter (ball count) 69.85 / 57.15 (unsourced rule)",
         "moment_rating": None, "price": None, "source": "dimensions: Kaydon KA series 1/4 in section (unsourced recall)", "tag": "unsourced"},
    ]
    return out, rings


def rnd(x, n=4):
    if isinstance(x, dict):
        return {str(k): rnd(v, n) for k, v in x.items()}
    if isinstance(x, np.ndarray):
        return [rnd(v, n) for v in x.tolist()]
    if isinstance(x, (list, tuple)):
        return [rnd(v, n) for v in x]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (float, np.floating)):
        if not math.isfinite(float(x)):
            return None
        v = round(float(x), n)
        return 0.0 if v == 0 else v
    if isinstance(x, np.integer):
        return int(x)
    return x


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def angle_deg(u, v):
    return math.degrees(math.acos(float(np.clip(np.dot(unit(u), unit(v)), -1, 1))))


def rot(axis, ang):
    k = unit(axis)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


# ====================================================================================================================== geometry

class Geo:
    def __init__(self):
        lj = load(R2 / "data" / "levels.json")
        self.raw = {lv["level"]: lv for lv in lj["levels"]}
        cp = {q["level"]: q for q in lj["column"]["chord_path"]["levels"]}
        self.c, self.N, self.AP, self.ML = {}, {}, {}, {}
        for name, q in cp.items():
            n = unit(q["n"])
            ap = np.array(q["ap"], float); ap = unit(ap - n * (ap @ n))
            self.c[name], self.N[name], self.AP[name], self.ML[name] = np.array(q["disc_centre_mm"], float), n, ap, np.cross(ap, n)
        sk = load(REPO / "data" / "skeleton" / "spine_column.json")
        self.body = {v["level"]: np.array(v["body_centre_mm"], float) for v in sk["levels"] if v.get("body_centre_mm")}
        self.tip = {v["level"]: np.array(v["spinous_tip"]["mm"], float) for v in sk["levels"] if v.get("spinous_tip")}
        self.skin = {v["level"]: v["spinous_tip"]["skin_depth_mm"] for v in sk["levels"] if v.get("spinous_tip")}
        mj = sk["model_joints_xy_mm"]
        self.joints_mesh = {k: np.array([v[0], v[1], 0.0]) for k, v in mj.items()}
        self.vert_meshes = None

    def local(self, name, p):
        d = np.asarray(p, float) - self.c[name]
        return np.array([d @ self.AP[name], d @ self.N[name], d @ self.ML[name]])

    def glob(self, name, loc):
        return self.c[name] + loc[0] * self.AP[name] + loc[1] * self.N[name] + loc[2] * self.ML[name]

    def meshes(self):
        if self.vert_meshes is None:
            import levels as LV  # round 2's mesh reader (read only)
            self.vert_meshes = LV.read_obj(MESH / "freyja-ribcage-spine.obj")
            self.rib_meshes = LV.read_obj(MESH / "freyja-ribcage-ribs.obj")
        return self.vert_meshes

    def level_axis_any(self, name):
        """(point, direction) for any of the 17 levels: levels.json where it has the level, else body-centre midpoint and line [design]."""
        if name in self.c:
            return self.c[name], self.N[name]
        u, l = name.split("/")
        l = l if l.startswith(("T", "L", "S")) else u[0] + l
        bu, bl = self.body[u], self.body[l]
        return (bu + bl) / 2, unit(bu - bl)


def facet_fit(geo, name):
    import levels as LV
    from scipy.spatial import cKDTree
    meshes = geo.meshes()
    u, l = name.split("/")
    l = "T" + l if not l.startswith("T") else l
    r = geo.raw[name]
    c = geo.c[name]
    frame = (geo.N[name], geo.AP[name], geo.ML[name])
    vu, fu = meshes[VOBJ[u] + "_thoracic_vertebra"]
    vl, fl = meshes[VOBJ[l] + "_thoracic_vertebra"]
    pw = r["local"]["posterior_wall_ap_mm"]
    su = LV.near_triangles(vu, fu, c, frame, (-15.0, 80.0), pw + 2.0)
    sl_ = LV.near_triangles(vl, fl, c, frame, (-80.0, 15.0), pw + 2.0)
    pu, nu = LV.sample_surface(vu, fu, su)
    pl, _ = LV.sample_surface(vl, fl, sl_)
    pu, nu = LV.to_local(pu, c, frame), LV.to_local(nu, np.zeros(3), frame)
    pl = LV.to_local(pl, c, frame)
    pts, nrm, sides = [], [], {}
    for side, sign in (("left", -1.0), ("right", 1.0)):
        mu = (pu[:, 0] < pw) & (sign * pu[:, 2] > 6.0) & (sign * pu[:, 2] < 30.0)
        ml = (pl[:, 0] < pw) & (sign * pl[:, 2] > 6.0) & (sign * pl[:, 2] < 30.0)
        d, _ = cKDTree(pl[ml]).query(pu[mu])
        sel = d < d.min() + 1.5
        p, n = pu[mu][sel], nu[mu][sel]
        pts.append(p); nrm.append(n)
        sides[side] = {"n_samples": int(len(p)), "gap_mm": float(d.min()), "centroid_local": p.mean(axis=0),
                       "extent_mm": np.ptp(p, axis=0)}
    P = np.vstack(pts)[:, [0, 2]]
    Nn = np.vstack(nrm)[:, [0, 2]]
    A = np.c_[2 * P, np.ones(len(P))]
    sol = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]
    cen = sol[:2]
    R = math.sqrt(sol[2] + cen @ cen)
    resid = float(np.std(np.linalg.norm(P - cen, axis=1)))
    nn = Nn / np.maximum(np.linalg.norm(Nn, axis=1), 1e-12)[:, None]
    S = np.zeros((2, 2)); v = np.zeros(2)
    for p, n in zip(P, nn):
        Pm = np.eye(2) - np.outer(n, n)
        S += Pm; v += Pm @ p
    cn = np.linalg.solve(S, v)
    # vertebral body centre in the level frame (mean of the two bodies, projected on the disc plane)
    bodies = [geo.local(name, geo.body[k]) for k in (u, l) if k in geo.body]
    bc = np.mean(bodies, axis=0)
    ep = r["endplates"]
    rim = [e["anterior_ap_mm"] for e in (ep["upper"], ep["lower"]) if e]
    wall = [e["posterior_ap_mm"] for e in (ep["upper"], ep["lower"]) if e]
    endplate_mid_ap = (np.mean(rim) + np.mean(wall)) / 2
    return {"circle_centre_ap_ml_mm": cen, "circle_radius_mm": R, "circle_residual_mm": resid,
            "normals_centre_ap_ml_mm": cn, "methods_distance_mm": float(np.linalg.norm(cen - cn)),
            "body_centre_ap_ml_mm": np.array([bc[0], bc[2]]), "endplate_mid_ap_mm": endplate_mid_ap,
            "circle_centre_minus_body_centre_mm": cen - np.array([bc[0], bc[2]]),
            "canal_centre_ap_ml_mm": [r["canal_level"]["centre_local"][0], r["canal_level"]["centre_local"][2]],
            "facets": sides, "points_ap_ml": P}


def body_band(geo, name, arc_ap):
    """The band the literature supports (White and Panjabi Fig. 2-20: inside the vertebral body near its centre): the body's ap extent at
    this level, the mean of the two endplates' posterior and anterior rims (levels.json endplates). The design grid runs from the facet-arc
    centre forward in C['grid_step_mm'] steps to the middle of the body's front third (posterior + 5/6 depth) [design], at ml 0."""
    ep = geo.raw[name]["endplates"]
    post = float(np.mean([e["posterior_ap_mm"] for e in (ep["upper"], ep["lower"]) if e]))
    ant = float(np.mean([e["anterior_ap_mm"] for e in (ep["upper"], ep["lower"]) if e]))
    depth = ant - post
    end = post + C["grid_front_fraction"] * depth
    aps = []
    a = arc_ap
    while a <= end + 1e-9:
        aps.append(round(a, 4))
        a += C["grid_step_mm"]
    return {"posterior_ap_mm": post, "anterior_ap_mm": ant, "depth_mm": depth, "half_depth_mm": depth / 2, "mid_ap_mm": (ant + post) / 2,
            "grid_end_ap_mm": end, "grid_ap_mm": aps,
            "arc_centre_in_band": bool(post < arc_ap < ant),
            "arc_centre_ahead_of_mid_mm": arc_ap - (ant + post) / 2}


def axis_block(geo):
    fits = {n: facet_fit(geo, n) for n in FIT_LEVELS}
    unc_mm = max(max(f["methods_distance_mm"], f["circle_residual_mm"]) for f in fits.values())   # method spread (reported, not an uncertainty)
    out = {}
    for i, n in enumerate(FIT_LEVELS):
        f = fits[n]
        u, l = n.split("/"); l = "T" + l
        line = unit(geo.body[u] - geo.body[l])
        nb = [geo.N[FIT_LEVELS[j]] for j in (i - 1, i + 1) if 0 <= j < len(FIT_LEVELS)]
        prev = geo.N.get(["T6/7", "T7/8", "T8/9", "T9/10"][i]) if i > 0 else None
        out[n] = {"fit": f, "dir": geo.N[n], "angle_to_vertical_deg": angle_deg(geo.N[n], [0, 1, 0]),
                  "angle_to_body_line_deg": angle_deg(geo.N[n], line),
                  "angle_to_neighbours_deg": [angle_deg(geo.N[n], v) for v in nb],
                  "sagittal_tilt_deg": math.degrees(math.atan2(-geo.N[n][0], geo.N[n][1])),
                  "axis_point": geo.glob(n, [f["circle_centre_ap_ml_mm"][0], 0.0, f["circle_centre_ap_ml_mm"][1]])}
        band = body_band(geo, n, float(f["circle_centre_ap_ml_mm"][0]))
        grid = [{"id": "arc", "ap_mm": float(f["circle_centre_ap_ml_mm"][0]), "ml_mm": float(f["circle_centre_ap_ml_mm"][1]),
                 "axis_point_mm": out[n]["axis_point"], "note": "facet-arc centre (nominal, its own ml)"}]
        for a in band["grid_ap_mm"]:
            grid.append({"id": f"ap{a:+.1f}", "ap_mm": a, "ml_mm": 0.0, "axis_point_mm": geo.glob(n, [a, 0.0, 0.0])})
        out[n]["band"] = band
        out[n]["grid"] = grid
    unc_deg = max(max([o["angle_to_body_line_deg"]] + o["angle_to_neighbours_deg"]) for o in out.values())
    return out, unc_mm, unc_deg


# ============================================================================================================================ range

def rom_block():
    rom = load(DATA / "rom.json")
    iv = {k: v["value"] for k, v in rom["in_vivo"]["ar_each_way_deg"].items()}
    a = rom["ar_t1_s1"]
    lo, hi = a["t1_s1_each_way_deg"]
    walk_model = []
    for mode in rom["walking"]["model"]["modes"].values():
        if "lsj_ax" in mode:
            walk_model.append(mode["lsj_ax"]["p95"])
    hum = rom["walking"]["in_vivo"]["thorax_pelvis_round2"]["each_way_deg"]
    return {"in_vivo_per_level_deg": iv, "per_level_sum_t1_s1_deg": a["t1_s1_per_level_sum_deg"], "t1_s1_each_way_deg": [lo, hi],
            "design_range_each_way_deg": hi, "design_range_rule": "[design] the higher of rom.json ar_t1_s1.t1_s1_each_way_deg (lower levels locked, so the joint carries T1-S1)",
            "stop_deg": hi + C["stop_overtravel_deg"],
            "joint_if_column_twists_passively_deg": rom["ar_t1_s1"]["twist_joint_needs_each_way_deg"],
            "walking_gait_model_p95_deg": [min(walk_model), max(walk_model)] if walk_model else None,
            "walking_human_each_way_deg": [min(hum.values()), max(hum.values())],
            "walking_human_tag": rom["walking"]["in_vivo"]["thorax_pelvis_round2"]["tag"]}


def likeness(iv, joint_level, joint_deg, passive=None):
    """Error vector over EVERY one of the 17 joints T1/2..L5/S1 (driven minus in vivo); passive: {level: deg} twisted by the column."""
    tw = {n: 0.0 for n in ALL17}
    tw[joint_level] = joint_deg
    for k, v in (passive or {}).items():
        tw[k] += v
    err = {n: tw[n] - iv[n] for n in ALL17}
    mv = ALL17[ALL17.index("T9/10"):]
    return {"per_level_deg": tw, "error_deg": err, "n_joints": len(err),
            "rms_error_deg": math.sqrt(sum(e * e for e in err.values()) / len(err)),
            "max_abs_error_deg": max(abs(e) for e in err.values()), "sum_abs_error_deg": sum(abs(e) for e in err.values()),
            "rms_error_moving9_deg": math.sqrt(sum(err[n] ** 2 for n in mv) / len(mv)),
            "total_deg": sum(tw.values()), "largest_ratio_to_vivo": joint_deg / iv[joint_level]}


def motion_compare(geo, iv, level, total, axis_pts):
    """Positions of shoulders and spinous tips at full twist: distributed human (each level about its own axis) against one axis."""
    th = map_thorax(geo)
    pts = {"shoulder_right": th["shoulder_right"], "shoulder_left": th["shoulder_left"]}
    for v in ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5"]:
        pts["tip_" + v] = geo.tip[v]

    def above(level, name):
        if name.startswith("shoulder"):
            return True
        v = name[4:]
        seq = ["L5", "L4", "L3", "L2", "L1", "T12", "T11", "T10", "T9", "T8", "T7", "T6", "T5", "T4", "T3", "T2", "T1"]
        upper = level.split("/")[0]
        return seq.index(v) >= seq.index(upper)

    scale = total / sum(iv.values())
    hum = {}
    for name, p in pts.items():
        q = np.array(p, float)
        for lev in ALL17:           # top level first, each about its rest-pose axis: the lower levels then carry the axes above with them
            if above(lev, name):
                c, n = geo.level_axis_any(lev)
                if lev in axis_pts:
                    c = axis_pts[lev]
                q = rot(n, iv[lev] * scale * RAD) @ (q - c) + c
        hum[name] = q
    c, n = axis_pts[level], geo.N[level]
    rob = {name: (rot(n, total * RAD) @ (np.array(p) - c) + c if above(level, name) else np.array(p, float)) for name, p in pts.items()}
    diff = {name: float(np.linalg.norm(hum[name] - rob[name])) for name in pts}
    tips = [k for k in diff if k.startswith("tip_")]
    return {"twist_total_deg": total, "shoulder_diff_mm": {k: diff[k] for k in ("shoulder_right", "shoulder_left")},
            "spinous_diff_mm": {k[4:]: diff[k] for k in tips}, "spinous_diff_max_mm": max(diff[k] for k in tips),
            "spinous_diff_rms_mm": math.sqrt(sum(diff[k] ** 2 for k in tips) / len(tips)),
            "shoulder_travel_human_mm": float(np.linalg.norm(hum["shoulder_right"] - pts["shoulder_right"]))}


# ======================================================================================================================== loads

def map_thorax(geo):
    """Mesh mm <-> thorax body-local m. Thorax origin = cj; local z from tj to cj; local x anterior; local y left (= -mesh z)."""
    tj, cj = geo.joints_mesh["tjc"], geo.joints_mesh["cjc"]
    u = unit(cj - tj)
    a = np.array([u[1], -u[0], 0.0])
    y = np.array([0.0, 0.0, -1.0])
    Rm = np.stack([a, y, u])           # rows: local axes in mesh
    out = {"tj": tj, "cj": cj, "R": Rm, "length_mm": float(np.linalg.norm(cj - tj))}
    # shoulders: model upper-arm body positions (thorax local, m) to mesh
    out["shoulder_right"] = cj + Rm.T @ (np.array([0.0138238187541, -0.192470091884, -0.0776260591577]) * 1000)
    out["shoulder_left"] = cj + Rm.T @ (np.array([0.0138238187541, 0.192470091884, -0.0776260591577]) * 1000)
    return out


def to_thorax_local(tm, p_mesh):
    return tm["R"] @ (np.asarray(p_mesh, float) - tm["cj"]) / 1000.0


def vec_to_thorax_local(tm, v):
    return tm["R"] @ np.asarray(v, float)


class LoadModel:
    def __init__(self, geo, axis):
        sys.path.insert(0, str(REPO / "sim" / "scripts"))
        import mujoco
        import spine_loads as sl
        self.mj, self.sl = mujoco, sl
        self.arts = sl._articulators()
        self.geo, self.tm = geo, map_thorax(geo)
        m = self.arts["hang"].model
        b = sl._bid(m, "thorax")
        self.mass_th = float(m.body_mass[b])
        self.com_loc = np.array(m.body_ipos[b])
        L = self.tm["length_mm"] / 1000.0
        sbar = self.com_loc[2] + L          # com height above tj along local z
        # linear density rho(s) = a + b s on [0, L]: mass and first moment matched
        Amat = np.array([[L, L ** 2 / 2], [L ** 2 / 2, L ** 3 / 3]])
        ab = np.linalg.solve(Amat, [self.mass_th, self.mass_th * sbar])
        n = C["thorax_slices"]
        s = (np.arange(n) + 0.5) * L / n
        ms = (ab[0] + ab[1] * s) * L / n
        self.slice_z = s - L                # local z (thorax origin at cj)
        self.slice_m = ms
        self.density_ab = ab
        q = np.zeros(4); mujoco.mju_copy(q, m.body_iquat[b])
        Rq = np.zeros(9); mujoco.mju_quat2Mat(Rq, m.body_iquat[b]); Rq = Rq.reshape(3, 3)
        I_loc = Rq @ np.diag(m.body_inertia[b]) @ Rq.T
        zz = ((self.slice_z - self.com_loc[2]) ** 2 * ms).sum()
        I_line = np.diag([zz, zz, 0.0])
        self.I_rem = I_loc - I_line         # remaining transverse inertia about the com (local frame)
        self.I_loc = I_loc
        self.levels = {}
        for name in LEVELS + ["T12/L1"]:
            P = axis[name]["axis_point"] if name in axis else geo.c[name]
            self.levels[name] = {"P": to_thorax_local(self.tm, P), "n": vec_to_thorax_local(self.tm, geo.N[name]),
                                 "ap": vec_to_thorax_local(self.tm, geo.AP[name]), "ml": vec_to_thorax_local(self.tm, geo.ML[name])}
        self.levels["tj"] = {"P": np.array([0.0, 0.0, -L]), "n": np.array([0.0, 0.0, 1.0]), "ap": np.array([1.0, 0.0, 0.0]),
                             "ml": np.array([0.0, -1.0, 0.0])}
        # the axis grid (same direction, point moved in the disc plane) and the moving levels below the block (whole thorax above them;
        # their points and normals are carried rigidly with the thorax frame [design]: the column below is taken in its rest shape)
        self.grid_keys, self.lower_keys = [], []
        for name in LEVELS:
            for g in axis[name].get("grid", []):
                k = f"{name}@{g['id']}"
                self.levels[k] = {"P": to_thorax_local(self.tm, g["axis_point_mm"]), "n": self.levels[name]["n"],
                                  "ap": self.levels[name]["ap"], "ml": self.levels[name]["ml"]}
                self.grid_keys.append(k)
        for name in ["T9/10", "T10/11", "T11/12", "T12/L1", "L1/2", "L2/3", "L3/4", "L4/5", "L5/S1"]:
            k = "low:" + name
            self.levels[k] = {"P": to_thorax_local(self.tm, geo.c[name]), "n": vec_to_thorax_local(self.tm, geo.N[name]),
                              "ap": vec_to_thorax_local(self.tm, geo.AP[name]), "ml": vec_to_thorax_local(self.tm, geo.ML[name])}
            self.lower_keys.append(k)

    def mass_above(self, zcut):
        return float(self.slice_m[self.slice_z > zcut].sum())

    def state(self, art, q, qd, qdd):
        """Body kinematics for one pose: per carried body (mass, com, f = m (a - g), I alpha + w x I w), and the thorax's frame."""
        mj, sl = self.mj, self.sl
        m = art.model
        d = mj.MjData(m)
        d.qpos[:], d.qvel[:], d.qacc[:] = q, qd, qdd
        mj.mj_inverse(m, d)
        mj.mj_rnePostConstraint(m, d)
        # MuJoCo's recursive Newton-Euler starts from a world acceleration of -gravity, so the body accelerations returned here already
        # carry -g: f = m a is the force the body needs (m (a_true - g)); checked against the tj_* rows (cross_check_tj)
        bt = sl._bid(m, "thorax")

        def vel_acc(bid):
            v6 = np.zeros(6); a6 = np.zeros(6)
            mj.mj_objectVelocity(m, d, mj.mjtObj.mjOBJ_BODY, bid, v6, 0)
            mj.mj_objectAcceleration(m, d, mj.mjtObj.mjOBJ_BODY, bid, a6, 0)
            return v6[:3], v6[3:], a6[:3], a6[3:]

        bodies = []
        for k in range(1, m.nbody):
            if k == bt or not sl._is_desc(m, k, bt):
                continue
            w, v, al, a = vel_acc(k)
            Rk = d.ximat[k].reshape(3, 3)
            Iw = Rk @ np.diag(m.body_inertia[k]) @ Rk.T
            bodies.append((d.xipos[k].copy(), m.body_mass[k] * a, Iw @ al + np.cross(w, Iw @ w)))
        w, v, al, a_com = vel_acc(bt)
        R = d.xmat[bt].reshape(3, 3).copy()
        x0 = d.xpos[bt].copy()
        loc = np.stack([np.full_like(self.slice_z, self.com_loc[0]), np.full_like(self.slice_z, self.com_loc[1]), self.slice_z], axis=1)
        p = x0 + loc @ R.T
        r = p - d.xipos[bt]
        a = a_com + np.cross(al, r) + np.cross(w, np.cross(w, r))
        f = self.slice_m[:, None] * a
        Iw_rem = R @ self.I_rem @ R.T
        rot_rem = Iw_rem @ al + np.cross(w, Iw_rem @ w)
        return {"R": R, "x0": x0, "bodies": bodies, "slice_p": p, "slice_f": f, "rot_rem": rot_rem}

    def wrench(self, st, P_loc, zcut, whole_thorax=False):
        """Wrench (world, N and N m about the level point) the lower piece applies on everything above the cut."""
        R, x0 = st["R"], st["x0"]
        P = x0 + R @ P_loc
        F = np.zeros(3); M = np.zeros(3)
        for c, f, rotm in st["bodies"]:
            F += f
            M += np.cross(c - P, f) + rotm
        sel = np.ones_like(self.slice_z, bool) if whole_thorax else self.slice_z > zcut
        p, f = st["slice_p"][sel], st["slice_f"][sel]
        F += f.sum(axis=0)
        M += np.cross(p - P, f).sum(axis=0) + st["rot_rem"] * (self.slice_m[sel].sum() / self.mass_th)
        return F, M, R

    def level_components(self, F, M, R, lv):
        n, ap, ml = R @ lv["n"], R @ lv["ap"], R @ lv["ml"]
        return {"flexion_nm": float(M @ ml), "side_right_nm": float(-(M @ ap)), "twist_nm": float(M @ n),
                "twist_about_trunk_axis_nm": float(M @ R[:, 2]), "twist_about_vertical_nm": float(M[2]),
                "bend_resultant_nm": float(math.hypot(M @ ml, M @ ap)), "axial_compression_n": float(F @ n),
                "shear_n": float(np.linalg.norm(F - (F @ n) * n)),
                "F_perp": F - (F @ n) * n, "M_perp": M - (M @ n) * n, "n": n}

    def cases(self):
        """Static holds and moves; yields (label, kind, art, q, qd, qdd)."""
        sl = self.sl
        art_d = load(REPO / "sim" / "benchmarks" / "spine_articulation.json")
        for c in art_d["static"]["cases"]:
            a = self.arts[c["arms"]]
            q, qd, qdd = a.frame(c["theta_deg"], c["lat_deg"], c["ax_deg"], c["arms"])
            yield {"kind": "static", "theta_deg": c["theta_deg"], "lat_deg": c["lat_deg"], "ax_deg": c["ax_deg"], "arms": c["arms"],
                   "file_tj": c["torque_nm"]}, a, q, qd, qdd
        tau = np.linspace(0.0, 1.0, sl.MOVE_FRAMES)
        s, ds, dds = sl.minimum_jerk(tau)
        rows = {(r["move"], r["speed"]): r for r in art_d["moves"]["rows"]}
        for speed in sl.SPEEDS:
            a = self.arts[speed["arms"]]
            T = float(speed["duration_s"])
            for name, A, B in sl.MOVES:
                for label, (p0, p1) in ((name, (A, B)), (name + " (return)", (B, A))):
                    p0, p1 = np.array(a.resolve(p0)), np.array(a.resolve(p1))
                    delta = p1 - p0
                    for k in range(0, sl.MOVE_FRAMES, 2):    # every second frame [design]: 101 frames per move
                        pose = p0 + s[k] * delta
                        q, qd, qdd = a.frame(*pose, speed["arms"], *(delta * ds[k] / T), *(delta * dds[k] / T ** 2))
                        yield {"kind": "move", "move": label, "speed": speed["name"], "frame": k,
                               "file_peak_tj": rows[(label, speed["name"])]["peak_torque_nm"]}, a, q, qd, qdd


def compute_loads(lm):
    """Per level: envelopes of every component over all static holds and move frames, the per-case wrenches (for bearing sizing),
    and the cross-check at tj."""
    keys = LEVELS + ["T12/L1"] + lm.grid_keys + lm.lower_keys
    store = {k: [] for k in keys}
    store_whole = {k: [] for k in keys}
    whole_only = set(lm.lower_keys)
    check_static = []
    check_move = {}
    for meta, art, q, qd, qdd in lm.cases():
        # tj cross-check: whole thorax about the tj anchor, on the model's hinge axes (all tj angles are zero: axes = thorax local)
        st = lm.state(art, q, qd, qdd)
        F, M, R = lm.wrench(st, lm.levels["tj"]["P"], -1e9, whole_thorax=True)
        Mloc = R.T @ M
        mine = {"tj_fe": float(Mloc[1]), "tj_lat": float(Mloc[0]), "tj_ax": float(Mloc[2])}
        if meta["kind"] == "static":
            check_static.append({k: (mine[k], meta["file_tj"][k]) for k in mine})
        else:
            key = (meta["move"], meta["speed"])
            cm = check_move.setdefault(key, {"mine": {k: 0.0 for k in mine}, "file": {k: meta["file_peak_tj"][k] for k in mine}})
            for k in mine:
                cm["mine"][k] = max(cm["mine"][k], abs(mine[k]))
        for name in keys:
            lv = lm.levels[name]
            zc = lv["P"][2]
            for whole, sink in ((False, store), (True, store_whole)):
                if name in whole_only and not whole:
                    continue
                F, M, R = lm.wrench(st, lv["P"], zc, whole_thorax=whole)
                comp = lm.level_components(F, M, R, lv)
                sink[name].append((meta, comp))
    err_s = [abs(abs(a) - abs(b)) for row in check_static for a, b in row.values()]
    rel_s = [abs(abs(a) - abs(b)) / max(abs(b), 1.0) for row in check_static for a, b in row.values()]
    err_m = [abs(v["mine"][k] - v["file"][k]) for v in check_move.values() for k in v["mine"]]
    cross = {"static_cases": len(check_static), "static_max_abs_diff_nm": max(err_s), "static_max_rel_diff_over_max_1nm": max(rel_s),
             "move_rows": len(check_move), "move_peak_max_abs_diff_nm": max(err_m),
             "move_peak_rel_diff": max(abs(v["mine"][k] - v["file"][k]) / max(v["file"][k], 1.0) for v in check_move.values() for k in v["mine"]),
             "tolerance": "[design] 0.05 N m on statics (the file rounds to 0.001 N m; the two methods are the same physics); moves 5 % of the peak (every second frame used here)",
             "static_pass": max(err_s) <= 0.05}
    cross["move_pass"] = cross["move_peak_rel_diff"] <= 0.05
    return store, store_whole, cross


def envelope(rows):
    def best(key, fn=abs):
        i = max(range(len(rows)), key=lambda j: fn(rows[j][1][key]))
        meta = {k: v for k, v in rows[i][0].items() if k not in ("file_tj", "file_peak_tj")}
        return {"value": rows[i][1][key], "case": meta}
    return {"flexion_nm": best("flexion_nm", lambda x: x), "extension_nm": best("flexion_nm", lambda x: -x),
            "side_nm": best("side_right_nm"), "bend_resultant_nm": best("bend_resultant_nm"), "twist_nm": best("twist_nm"),
            "axial_compression_n": best("axial_compression_n", lambda x: x), "axial_tension_n": best("axial_compression_n", lambda x: -x),
            "shear_n": best("shear_n"), "twist_about_trunk_axis_nm": best("twist_about_trunk_axis_nm"),
            "twist_about_vertical_nm": best("twist_about_vertical_nm")}


def factored(env):
    f = C["load_factor"]
    return {k: abs(v["value"]) * f for k, v in env.items()}


def walking_bound():
    d = load(REPO / "sim" / "benchmarks" / "spine_gait_signed.json")
    out = {}
    for ax in ("fe", "lat", "ax"):
        vals = []
        for speed, modes in d["table"].items():
            for mode, row in modes.items():
                j = row.get("tj_" + ax)
                if j:
                    vals.append((j["abs_peak_nm"]["p95"], j["swing_up_nm"]["p95"], j["swing_down_nm"]["p95"], speed, mode))
        best = max(vals)
        out["tj_" + ax] = {"abs_peak_p95_nm": best[0], "swing_p95_nm": max(best[1], best[2]), "speed": best[3], "mode": best[4]}
    out["note"] = "max over speeds and trunk modes of the p95 across subject-strides (spine_gait_signed.json table); tj = the model's thoracolumbar joint: an upper bound at the block levels"
    return out


# ===================================================================================================================== bearings

def reactions(comp, h1, h2, f=1.0):
    n = comp["n"]
    Fp, Mp = comp["F_perp"] * f, comp["M_perp"] * f
    Q = np.cross(Mp, n)                  # h1 R1 + h2 R2 = Q (R perpendicular to n)
    R2v = (Q - h1 * Fp) / (h2 - h1)
    R1v = Fp - R2v
    return np.linalg.norm(R1v), np.linalg.norm(R2v), abs(comp["axial_compression_n"]) * f, R1v, R2v


def p0_ball(fr, fa):
    return max(fr, 0.6 * fr + 0.5 * fa)


def size_pair(rows, b, f=None):
    """For one bearing (both positions the same designation): s0 per spacing over every case."""
    f = C["load_factor"] if f is None else f
    out = []
    h1 = (b["B"] / 2 + C["gap_plane_mm"]) / 1000.0
    for s in C["spacings_mm"]:
        h2 = h1 + s / 1000.0
        worst = None
        for meta, comp in rows:
            r1, r2, fa, _, _ = reactions(comp, h1, h2, f)
            p_lo, p_hi = p0_ball(r1, fa), r2
            s0 = b["C0_r_kn"] * 1000 / max(p_lo, p_hi)
            if worst is None or s0 < worst["s0"]:
                worst = {"s0": s0, "r_lower_n": r1, "r_upper_n": r2, "axial_n": fa, "p0_lower_n": p_lo,
                         "axial_ok": fa <= b["limiting_axial_static_kn"] * 1000,
                         "case": {k: v for k, v in meta.items() if k not in ("file_tj", "file_peak_tj")}}
        out.append({"spacing_mm": s, "h1_mm": h1 * 1000, "h2_mm": h2 * 1000, **worst})
    passing = [o for o in out if o["s0"] >= C["s0_required"] and o["axial_ok"]]
    strict = [o for o in out if o["s0"] >= C["s0_strict"] and o["axial_ok"]]
    return {"by_spacing": out, "smallest_passing_spacing_mm": passing[0]["spacing_mm"] if passing else None,
            "smallest_spacing_s0_2_mm": strict[0]["spacing_mm"] if strict else None}


def life_check(b, spacing, walk, mass_above_n, gamma):
    """Oscillating-bearing life: equivalent revolutions = 2 gamma / 180 per cycle (SKF rule of thumb, bearings.md B11, unsourced);
    load from the walking bound, resultant of fe and lat p95 peaks (not simultaneous: conservative), on the upper bearing."""
    h1 = (b["B"] / 2 + C["gap_plane_mm"])
    m = math.hypot(walk["tj_fe"]["abs_peak_p95_nm"], walk["tj_lat"]["abs_peak_p95_nm"]) * 1000
    fr = m / spacing
    revs_m = C["life_cycles"] * 2 * gamma / 180.0 / 1e6
    l10 = (b["C_r_kn"] * 1000 / fr) ** 3
    return {"walking_moment_nm": m / 1000, "fr_upper_n": fr, "equivalent_mrev_needed": revs_m, "l10_mrev": l10,
            "life_ratio": l10 / revs_m, "passes": l10 >= revs_m, "gamma_deg": gamma, "h1_mm": h1}


# ======================================================================================================================== shaft

def shaft_check(rows, b, spacing, bore, mat, f=None, walk=None):
    f = C["load_factor"] if f is None else f
    d = b["d"]
    if (d - bore) / 2 < C["min_wall_mm"]:
        return {"feasible": False, "why": f"wall {(d - bore) / 2:.2f} mm < {C['min_wall_mm']} mm"}
    I = math.pi / 64 * (d ** 4 - bore ** 4)
    J = 2 * I
    A = math.pi / 4 * (d ** 2 - bore ** 2)
    E = mat["e_gpa"] * 1000
    h1 = b["B"] / 2 + C["gap_plane_mm"]
    h2 = h1 + spacing
    worst = {"vm": 0.0}
    for meta, comp in rows:
        r1, r2, fa, R1v, R2v = reactions(comp, h1 / 1000, h2 / 1000, f)
        Mb = np.linalg.norm(R1v * h1 + R2v * h2)          # N mm at the joint plane
        T = abs(comp["twist_nm"]) * f * 1000
        sig = Mb * (d / 2) / I + fa / A
        tau = T * (d / 2) / J
        vm = math.sqrt(sig ** 2 + 3 * tau ** 2)
        if vm > worst["vm"]:
            def defl(x):
                y = np.zeros(3); th = np.zeros(3)
                for P, a in ((R1v, h1), (R2v, h2)):
                    if x <= a:
                        y += P * x * x * (3 * a - x) / (6 * E * I); th += P * x * (2 * a - x) / (2 * E * I)
                    else:
                        y += P * a * a * (3 * x - a) / (6 * E * I); th += P * a * a / (2 * E * I)
                return y, th
            y1, t1 = defl(h1); y2, t2 = defl(h2)
            chord = (y2 - y1) / spacing
            mis = max(np.linalg.norm(t1 - chord), np.linalg.norm(t2 - chord))
            worst = {"vm": vm, "sigma_bend_axial_mpa": sig, "tau_mpa": tau, "moment_at_plane_nm": Mb / 1000, "torque_nm": T / 1000,
                     "deflection_upper_bearing_mm": float(np.linalg.norm(y2)), "misalignment_arcmin": math.degrees(mis) * 60,
                     "case": {k: v for k, v in meta.items() if k not in ("file_tj", "file_peak_tj")}}
    allow = mat["sy_mpa"] / 1.5
    if walk:   # walking bending at the plane (tj p95 fe and lat combined: an upper bound) against the fatigue strength
        mw = math.hypot(walk["tj_fe"]["abs_peak_p95_nm"], walk["tj_lat"]["abs_peak_p95_nm"]) * 1000
        worst["walking_bending_mpa"] = mw * (d / 2) / I
        worst["fatigue_strength_mpa"] = mat["fatigue_mpa"]
        worst["fatigue_passes"] = worst["walking_bending_mpa"] <= mat["fatigue_mpa"]
    return {"feasible": True, "od_mm": d, "bore_mm": bore, "wall_mm": (d - bore) / 2, "vm_mpa": worst.pop("vm"), "allow_mpa": allow,
            "stress_passes": None, **worst, "misalignment_limit_arcmin": C["dgbb_misalignment_arcmin"],
            "mass_g": A * (h2 + b["B"] / 2 + C["clamp_mm"] + C["top_interface_mm"]) * mat["density"] / 1000}


def housing_check(rows, b, spacing, standing):
    f = C["load_factor"]
    h1 = (b["B"] / 2 + C["gap_plane_mm"]) / 1000
    h2 = h1 + spacing / 1000
    peak = max(max(reactions(c, h1, h2, f)[:2]) for _, c in rows)
    stand = max(reactions(standing, h1, h2, 1.0)[:2])
    D_s = b["D"] + 2 * C["sleeve_wall_mm"]
    beff = b["B"] + 2 * C["sleeve_wall_mm"]
    p_al = peak / (b["D"] * b["B"])
    p_print_peak = peak / (D_s * beff)
    p_print_stand = stand / (D_s * beff)
    lt = spinelib.petg_allowable_mpa()
    st = spinelib.petg_short_term_mpa() / 1.5
    return {"sleeve_od_mm": D_s, "sleeve_length_mm": spacing + b["B"] + 2 * C["sleeve_wall_mm"],
            "peak_radial_factored_n": peak, "standing_radial_n": stand,
            "seat_pressure_on_aluminium_mpa": p_al, "print_pressure_peak_mpa": p_print_peak, "print_short_term_allow_mpa": st,
            "print_pressure_standing_mpa": p_print_stand, "print_long_term_allow_mpa": lt,
            "print_passes": p_print_peak <= st and p_print_stand <= lt,
            "rule": "print under the sleeve: radial / (sleeve OD x (B + 2 wall)) [design spread]; peak <= short-term / 1.5, standing <= long-term "
                    "(round 2 targets r2.sourced.petg via spinelib); seat on aluminium: radial / (D x B)",
            "petg_tags": "round 2 targets.json r2.sourced.petg (fetch-summary there)"}


def thin_ring(ring, rows, f=None):
    """Four-point ring at the joint plane. No maker moment rating was read. Rule (unsourced composite): Z x peak ball load =
    5 Fr (Stribeck, radial) + 1.41 Fa (45 deg contact, axial) + 4.37 M / Dpw (four-point slewing-ring practice, moment); the listed static
    rating is taken as a radial rating, C0 = Z Q0 / 5, so P0 = (5 Fr + 1.41 Fa + 4.37 M / Dpw) / 5 and s0 = C0 / P0."""
    f = C["load_factor"] if f is None else f
    dpw = (ring["d"] + ring["D"]) / 2 / 1000
    worst = None
    for meta, comp in rows:
        Mb = np.linalg.norm(comp["M_perp"]) * f
        fr = np.linalg.norm(comp["F_perp"]) * f
        fa = abs(comp["axial_compression_n"]) * f
        q_over = 5 * fr + 1.41 * fa + 4.37 * Mb / dpw       # = Z x peak ball load
        p0 = q_over / 5
        s0 = ring["C0_kn"] * 1000 / p0
        if worst is None or s0 < worst["s0"]:
            worst = {"s0": s0, "moment_nm": Mb, "radial_n": fr, "axial_n": fa, "p0_equiv_radial_n": p0,
                     "case": {k: v for k, v in meta.items() if k not in ("file_tj", "file_peak_tj")}}
    return {**worst, "rule": "P0 = (5 Fr + 1.41 Fa + 4.37 M / Dpw) / 5 against the listed static rating taken as radial (unsourced composite; no maker moment rating read)",
            "passes": worst["s0"] >= C["s0_required"], "dpw_mm": dpw * 1000}


# ==================================================================================================================== logistics

def perp_dist(p, c, n):
    d = np.asarray(p, float) - c
    return float(np.linalg.norm(d - (d @ n) * n))


def rib_points(geo, side, k):
    import levels as LV  # noqa
    geo.meshes()
    names = {8: "eighth", 9: "ninth", 10: "tenth"}
    v, _ = geo.rib_meshes[f"{side}_{names[k]}_rib"]
    # head: the vertex nearest the column line (the body centres' polyline), front: the most anterior vertex
    centres = np.array([geo.body[x] for x in ("T7", "T8", "T9", "T10", "T11")])
    dist = np.min(np.linalg.norm(v[:, None, :] - centres[None, :, :], axis=2), axis=1)
    head = v[int(np.argmin(dist))]
    front = v[int(np.argmax(v[:, 0]))]
    return head, front


def logistics(geo, axis, rng):
    out = {}
    full = rng["design_range_each_way_deg"]
    seq = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10", "T11", "T12"]
    for name in LEVELS:
        c, n = axis[name]["axis_point"], geo.N[name]
        u, l = name.split("/"); l = "T" + l
        r_u = perp_dist(geo.tip[u], c, n)
        r_l = perp_dist(geo.tip[l], c, n)
        jog = {f"{a}": r_u * math.sin(a * RAD) for a in (10, 20, 30)}
        jog["full"] = r_u * math.sin(full * RAD)
        # ribs crossing: rib k head on vertebra(s) below the joint, front on the cage (upper piece) for k <= 10
        ribs = {}
        for k in (8, 9, 10):
            head_verts = [f"T{k - 1}", f"T{k}"] if k <= 9 else ["T10"]
            below = [seq.index(v) > seq.index(u) for v in head_verts]
            state = "above (rides with the block)" if not any(below) else ("straddles the joint (head across the disc)" if not all(below) else "head below, front on the cage: crosses")
            rr = {}
            for side in ("right", "left"):
                head, front = rib_points(geo, side, k)
                rf = perp_dist(front, c, n)
                rh = perp_dist(head, c, n)
                rr[side] = {"head_mm": head, "front_mm": front, "front_radius_mm": rf, "head_radius_mm": rh,
                            "front_move_full_mm": 2 * rf * math.sin(full * RAD / 2), "head_move_full_mm": 2 * rh * math.sin(full * RAD / 2)}
            ribs[f"rib{k}"] = {"state": state, "crosses": any(below), **rr,
                               "human_front_turn_deg_note": "in vivo the cage shears over many levels; Liebsch 2019: rib-sternum angles under 2 deg, anterior intercostal strain over 10 % (liebsch-2019.md)"}
        out[name] = {"spinous_upper": u, "spinous_lower": l, "tip_radius_upper_mm": r_u, "tip_radius_lower_mm": r_l,
                     "tip_skin_depth_upper_mm": geo.skin.get(u), "jog_mm": jog, "jog_human_at_level_full_mm": None,
                     "ribs": ribs}
    return out


MOVING = ["T9/10", "T10/11", "T11/12", "T12/L1", "L1/2", "L2/3", "L3/4", "L4/5", "L5/S1"]


def lower_twist_torques(store_whole, walk):
    """Factored twist about each moving level's own disc normal: max over every hold and move frame of |M . n_k| x 1.5, the wrench of
    everything above level k (whole thorax and its bodies; abdominal mass between tj and the level not counted) about that level's disc
    centre, with the column below carried rigidly in its rest shape in the thorax frame [design]."""
    out = {}
    for name in MOVING:
        rows = store_whole["low:" + name]
        i = max(range(len(rows)), key=lambda j: abs(rows[j][1]["twist_nm"]))
        meta, comp = rows[i]
        out[name] = {"twist_unfactored_nm": abs(comp["twist_nm"]), "twist_factored_nm": abs(comp["twist_nm"]) * C["load_factor"],
                     "governing_case": {k: v for k, v in meta.items() if k not in ("file_tj", "file_peak_tj")},
                     "walking_twist_nm": walk["tj_ax"]["abs_peak_p95_nm"]}
    return out


def anti_twist(geo, torques, first_moving, drive_nm, n_joint):
    """Three ways to keep the column below from twisting, per moving level, with real facet positions (levels.json, round 2):
    (a) facets as torque stops at a running fit, printed, with a UHMW pad, with a metal pad; (b) a key pin between dome and cup; (c) the
    posterior spring units as torque links (springs.json recommended set positions). Play each leaves and the friction torque it adds to
    forward/back and side bend when the twist torque is on."""
    import spinelib as SL
    petg_peak = SL.petg_short_term_mpa() / 1.5
    petg_long = SL.petg_allowable_mpa()
    mats = load(DATA / "materials.json")["materials"]
    uhmw = mats["uhmw_pe"]["props"]["compressive_stress_2pct_mpa"]["value"]
    al_brg = mats["al_6061_t6"]["props"]["bearing_yield_mpa"]["value"] / 1.5
    pom_c = mats["pom_c"]["props"]["compressive_strength_mpa"]["value"] / 1.5
    det = load(DATA / "detail.json")["pivot_fit"]["levels"]
    piv = {d["level"]: d["chosen"]["ap_mm"] for d in det}
    sp = load(DATA / "springs.json")["recommended"]["set"]
    levels = MOVING[MOVING.index(first_moving):]
    rows = {}
    for name in levels:
        proj = drive_nm * abs(float(np.dot(unit(n_joint), geo.N[name])))
        Tnm = max(torques[name]["twist_factored_nm"], proj)
        T = Tnm * 1000
        Tw = torques[name]["walking_twist_nm"] * 1000
        f = geo.raw[name]["local"]["facets"]
        pap = piv.get(name, 0.0)
        fac = {}
        for side in ("left", "right"):
            m = f[side]["mid_local"]
            r = math.hypot(m[0] - pap, m[2])
            r3 = math.sqrt((m[0] - pap) ** 2 + m[1] ** 2 + m[2] ** 2)
            ext = sorted(f[side]["patch_extent_mm"])[-2:]
            fac[side] = {"lever_mm": r, "dist_to_pivot_mm": r3, "area_mm2": math.pi / 4 * ext[0] * ext[1]}
        r_eff = min(v["lever_mm"] for v in fac.values())
        area = min(v["area_mm2"] for v in fac.values())
        Ff = T / (2 * r_eff)
        p = Ff / area
        play = math.degrees(C["facet_running_fit_play_mm"] / r_eff)
        d_b = max(v["dist_to_pivot_mm"] for v in fac.values())
        need = {"printed": Ff / petg_peak, "uhmw": Ff / uhmw, "metal_backing": Ff / petg_peak}
        side = {k: math.sqrt(v) for k, v in need.items()}
        a = {"lever_mm": r_eff, "contact_area_mm2": area, "force_per_facet_n": Ff, "pressure_mpa": p,
             "print_peak_allow_mpa": petg_peak, "uhmw_pad_allow_mpa": uhmw, "metal_pad_allow_mpa": al_brg,
             "area_needed_mm2": need, "square_side_needed_mm": side, "face_max_mm": C["facet_face_max_mm"],
             "printed_passes": side["printed"] <= C["facet_face_max_mm"], "uhmw_passes": side["uhmw"] <= C["facet_face_max_mm"],
             "metal_pad_passes": side["metal_backing"] <= C["facet_face_max_mm"] and Ff / area <= al_brg,
             "natural_patch_passes": {"printed": p <= petg_peak, "uhmw": p <= uhmw},
             "walking_pressure_on_needed_uhmw_face_mpa": Tw / (2 * r_eff) / need["uhmw"], "walking_print_long_term_allow_mpa": petg_long,
             "play_each_way_deg": play,
             "bend_friction_nm_at_factored_twist": 2 * C["mu_pad"] * Ff * d_b / 1000,
             "bend_friction_nm_walking": 2 * C["mu_pad"] * Tw / (2 * r_eff) * d_b / 1000,
             "pivot_ap_mm": pap, "facets": fac}
        # (b) key pin on the dome's lateral equator in a meridional slot of the cup
        Fk = T / C["dome_r_mm"]
        dpin = math.sqrt(4 * Fk / (math.pi * C["key_pin_shear_allow_mpa"]))
        wall = C["dome_r_mm"] - C["dome_bore_mm"] / 2
        b = {"pin_force_n": Fk, "pin_d_needed_mm": dpin, "dome_wall_at_equator_mm": wall, "engagement_needed_mm": 1.5 * dpin,
             "pin_fits_dome_wall": 1.5 * dpin <= wall,
             "pom_slot_pressure_mpa": Fk / (dpin * C["cup_wall_mm"]), "pom_allow_mpa": pom_c,
             "pom_slot_passes": Fk / (dpin * C["cup_wall_mm"]) <= pom_c,
             "play_each_way_deg": math.degrees(C["key_slot_clearance_mm"] / C["dome_r_mm"]),
             "side_bend_friction_nm_at_factored_twist": C["mu_pom"] * Fk * C["dome_r_mm"] / 1000}
        b["passes"] = b["pin_fits_dome_wall"] and b["pom_slot_passes"]
        # (c) spring units as torque links: the two transverse units carry the twist as a couple through their guide rods
        s = sp.get(name, {})
        tr = s.get("transverse", {})
        rt = math.hypot(tr.get("ap_mm", 0.0), tr.get("r_mm", 0.0)) if tr else None
        if rt:
            Fr = T / (2 * rt)
            drod = (32 * Fr * C["spring_rod_free_mm"] / (math.pi * C["steel_rod_allow_mpa"])) ** (1 / 3)
            c = {"lever_mm": rt, "rod_side_force_n": Fr, "rod_d_needed_mm": drod,
                 "play_each_way_deg": math.degrees(C["rod_clearance_mm"] / rt),
                 "bend_friction_nm_at_factored_twist": 2 * C["mu_pad"] * Fr * rt / 1000,
                 "note": "die springs and disc springs have no shear stiffness: the guide rod and its bush carry the twist couple"}
        else:
            c = {"lever_mm": None, "note": "no spring unit at this level in springs.json recommended set"}
        rows[name] = {"twist_factored_nm": torques[name]["twist_factored_nm"], "drive_torque_projected_nm": proj, "design_torque_nm": Tnm,
                      "a_facets": a, "b_dome_key": b, "c_spring_links": c}
    tot = {"a_play_each_way_deg": sum(r["a_facets"]["play_each_way_deg"] for r in rows.values()),
           "b_play_each_way_deg": sum(r["b_dome_key"]["play_each_way_deg"] for r in rows.values()),
           "c_play_each_way_deg": sum(r["c_spring_links"].get("play_each_way_deg", 0.0) for r in rows.values()),
           "a_printed_all_pass": all(r["a_facets"]["printed_passes"] for r in rows.values()),
           "a_uhmw_all_pass": all(r["a_facets"]["uhmw_passes"] for r in rows.values()),
           "a_metal_all_pass": all(r["a_facets"]["metal_pad_passes"] for r in rows.values()),
           "b_all_pass": all(r["b_dome_key"]["passes"] for r in rows.values()),
           "a_worst_uhmw_side_mm": max(r["a_facets"]["square_side_needed_mm"]["uhmw"] for r in rows.values()),
           "a_worst_pressure_mpa": max(r["a_facets"]["pressure_mpa"] for r in rows.values()),
           "a_worst_bend_friction_nm": max(r["a_facets"]["bend_friction_nm_at_factored_twist"] for r in rows.values()),
           "a_worst_walking_bend_friction_nm": max(r["a_facets"]["bend_friction_nm_walking"] for r in rows.values()),
           "b_worst_pom_slot_mpa": max(r["b_dome_key"]["pom_slot_pressure_mpa"] for r in rows.values()),
           "c_worst_rod_d_mm": max((r["c_spring_links"].get("rod_d_needed_mm") or 0.0) for r in rows.values())}
    # recommendation [design, rule fixed first]: the first that passes its strength checks at every level, in the order of least play
    # added: metal-padded facets (also the bend stops' faces), UHMW-padded facets, printed facets; the dome key only if it passes; the
    # spring links never alone (die springs have no shear stiffness, the guide rods add a sliding bush per unit)
    if tot["b_all_pass"] and tot["b_play_each_way_deg"] < tot["a_play_each_way_deg"]:
        pick = "b_dome_key"
    elif tot["a_uhmw_all_pass"]:
        pick = "a_facets_uhmw_pad"
    elif tot["a_metal_all_pass"]:
        pick = "a_facets_metal_pad"
    elif tot["a_printed_all_pass"]:
        pick = "a_facets_printed"
    else:
        pick = None
    return {"levels": rows, "totals": tot, "recommended": pick, "first_moving_level": first_moving,
            "rule": "[design, fixed before the numbers] the dome key if it passes and leaves less play; else facet stop faces with a "
                    "replaceable UHMW pad (part C's stop-pad family, no metal-on-print fretting), then a metal pad, then bare print, the first "
                    "whose needed face (force / allowable) is a square no larger than facet_face_max_mm at every level; spring links not alone "
                    "(die springs have no shear stiffness; a loaded guide rod adds sliding friction to the bend springs, a G2 risk)",
            "allowables": {"petg_peak_mpa": petg_peak, "petg_long_term_mpa": petg_long, "uhmw_2pct_mpa": uhmw, "al_bearing_yield_over_1_5_mpa": al_brg,
                           "pom_c_compressive_over_1_5_mpa": pom_c,
                           "tags": "PETG: round 2 targets via spinelib (fetch-summary there); UHMW, 6061, POM-C: materials.json (fetch-summary)"},
            "round2_reference": "round 2: open junction facets allow up to 6.6 deg under 16.9 N m (ticket)"}


def s0_at(rows, b, s):
    """Worst-case s0 of a pair of bearing b at spacing s (mm) on the case rows (factored)."""
    h1 = (b["B"] / 2 + C["gap_plane_mm"]) / 1000.0
    h2 = h1 + s / 1000.0
    worst = None
    for meta, comp in rows:
        r1, r2, fa, _, _ = reactions(comp, h1, h2, C["load_factor"])
        s0 = b["C0_r_kn"] * 1000 / max(p0_ball(r1, fa), r2)
        if worst is None or s0 < worst[0]:
            worst = (s0, r1, r2)
    return {"s0": worst[0], "r_lower_n": worst[1], "r_upper_n": worst[2]}


def grid_eval(name, ax, store, store_whole, options, cat, iv, total, geo, nominal_env):
    """Loads, bearing s0 and the chest's path for each axis point on the grid (same direction)."""
    out = []
    for g in ax[name]["grid"]:
        k = f"{name}@{g['id']}"
        rows = store[k] + store_whole[k]
        env = envelope(store[k])
        fac = factored(env)
        bs = {}
        for o in options:
            if o["kind"] != "two_bearing_shaft":
                continue
            b = cat[o["bearings"][0]["designation"]]
            s = o["bearings"][1]["centre_above_joint_mm"] - o["bearings"][0]["centre_above_joint_mm"]
            bs[o["id"]] = s0_at(rows, b, s)
        pts = {n: ax[n]["axis_point"] for n in FIT_LEVELS}
        pts[name] = np.asarray(g["axis_point_mm"], float)
        mv = motion_compare(geo, iv, name, total, pts)
        out.append({"id": g["id"], "ap_mm": g["ap_mm"], "ml_mm": g["ml_mm"], "axis_point_mm": g["axis_point_mm"],
                    "bend_resultant_factored_nm": fac["bend_resultant_nm"], "twist_factored_nm": fac["twist_nm"],
                    "bend_change_vs_arc_nm": fac["bend_resultant_nm"] - nominal_env["bend_resultant_nm"],
                    "twist_change_vs_arc_nm": fac["twist_nm"] - nominal_env["twist_nm"],
                    "s0_by_option": bs, "shoulder_off_human_mm": max(mv["shoulder_diff_mm"].values()),
                    "spinous_off_human_max_mm": mv["spinous_diff_max_mm"], "shoulder_travel_human_mm": mv["shoulder_travel_human_mm"]})
    return out


def t9_10_cost():
    """What a joint at T9/10 costs the bend: the level's in-vivo range and V1 share, and per record 0049 hold the degrees the other
    eight levels must take instead (share x the hold's bend) and the factor on their angles."""
    rom = load(DATA / "rom.json")
    iv = rom["in_vivo"]
    sh = rom["shares"]["moving_column"]
    tg = rom["v1_target"]
    fe_col = sum(iv["fe_total_deg"][k]["value"] for k in MOVING)
    lb_col = sum(iv["lb_each_way_deg"][k]["value"] for k in MOVING)
    art = load(REPO / "sim" / "benchmarks" / "spine_articulation.json")["static"]["cases"]
    holds = {}
    for c in art:
        key = (c["theta_deg"], c["lat_deg"])
        if key in holds or (c["theta_deg"] == 0 and c["lat_deg"] == 0):
            continue
        flex = max(c["theta_deg"], 0.0)
        ext = max(-c["theta_deg"], 0.0)
        side = abs(c["lat_deg"])
        moved = flex * sh["flex"]["T9/10"] + ext * sh["ext"]["T9/10"] + side * sh["lb"]["T9/10"]
        holds[f"theta {c['theta_deg']:g} lat {c['lat_deg']:g}"] = {"t9_10_share_deg": moved}
    worst = max(holds.items(), key=lambda kv: kv[1]["t9_10_share_deg"])
    return {"fe_total_lost_deg": iv["fe_total_deg"]["T9/10"]["value"], "lb_each_way_lost_deg": iv["lb_each_way_deg"]["T9/10"]["value"],
            "ar_each_way_in_vivo_deg": iv["ar_each_way_deg"]["T9/10"]["value"],
            "fe_share_of_moving_column": iv["fe_total_deg"]["T9/10"]["value"] / fe_col,
            "lb_share_of_moving_column": iv["lb_each_way_deg"]["T9/10"]["value"] / lb_col,
            "shares_v1": {k: sh[k]["T9/10"] for k in ("flex", "ext", "lb")},
            "v1_target_flex_ext_deg": [tg["flex_deg"]["T9/10"]["value"] if "flex_deg" in tg else None,
                                       tg["ext_deg"]["T9/10"]["value"] if "ext_deg" in tg else None],
            "remaining_levels_angle_factor": {k: 1 / (1 - sh[k]["T9/10"]) for k in ("flex", "ext", "lb")},
            "holds": holds, "worst_hold": worst[0], "worst_hold_deg_moved_to_other_levels": worst[1]["t9_10_share_deg"],
            "n_holds": len(holds),
            "what_changes": "a joint at T9/10 is at the block's lower boundary, not inside it: the lower piece is T10, the bend tendons anchor "
                            "on T10, and the T9/10 pivot no longer bends: the moving column drops from 9 to 8 bending levels"}


def drive_block(twist_f_nm, walk, rng, bore, shaft_len_above_mm):
    """What the drive must connect to. The room around the shaft top and the lower flange comes from twist_fit (drive_room)."""
    out = {"factored_torque_nm": twist_f_nm, "unfactored_torque_nm": twist_f_nm / C["load_factor"], "factor_applied": C["load_factor"],
           "factor_note": ("about the joint axis. The ticket puts its 1.5 factor on bends only; this package also applies it to twist for the "
                           "drive, bearing, shaft and stop sizing [design]. Unfactored is the record 0049 value; factored = x1.5."),
           "walking_torque_p95_nm": walk["tj_ax"]["abs_peak_p95_nm"],
           "walking_note": "record 0050 gait bound at tj (spine_gait_signed.json): an upper bound for the block levels",
           "angle_each_way_deg": rng["design_range_each_way_deg"], "stop_deg": rng["stop_deg"],
           "stop_radius_mm": C["stop_radius_mm"], "stop_force_n": twist_f_nm * 1000 / C["stop_radius_mm"],
           "radius_force_table": [{"radius_mm": r, "tangential_force_n": twist_f_nm * 1000 / r} for r in (15, 20, 25, 30, 40, 50)],
           "reaction_path": "actuator body on the upper piece (block) -> gear, pulley or lever -> shaft top or the lower piece's flange -> shaft "
                            "clamp in the lower piece -> the column below (anti-twist) -> pelvis",
           "stop": "a lug on a collar clamped to the shaft top (lower piece) against two faces milled in the housing sleeve (upper piece), at "
                   f"{C['stop_radius_mm']:g} mm, with UHMW or urethane pads"}
    tw = 2 * rng["stop_deg"]
    out["sheaf"] = {"bore_mm": bore, "passes_10mm": bore >= C["sheaf_bore_needed_mm"]["10.0"], "passes_12mm": bore >= C["sheaf_bore_needed_mm"]["12.0"],
                    "shaft_length_above_clamp_mm": shaft_len_above_mm,
                    "twist_deg_per_mm_each_way": rng["stop_deg"] / shaft_len_above_mm,
                    "twist_deg_per_m_each_way": 1000 * rng["stop_deg"] / shaft_len_above_mm,
                    "rating_deg_per_m_unsourced": C["cable_twist_rating_deg_per_m"],
                    "free_length_needed_mm": 1000 * rng["stop_deg"] / C["cable_twist_rating_deg_per_m"],
                    "total_swing_deg": tw,
                    "rule": "the sheaf is clamped at the shaft foot (lower piece) and where it leaves the shaft top into the block (upper); all "
                            "the twist sits on the length between; to meet a +/-180 deg per m rating (unsourced) the clamps must be that far apart"}
    out["sheaf"]["passes_rating_over_shaft"] = out["sheaf"]["twist_deg_per_m_each_way"] <= C["cable_twist_rating_deg_per_m"]
    return out


TOOL_D_MM = 10.0        # materials.json shop tooling: the 10 mm insert mill is the largest tool on hand (as bom.py rig_reach_tool_mm)
POCKET_REACH_D = 4.0    # adr-0024 D7(c): pocket depth <= 4 x tool diameter


def sleeve_bores(b, spacing):
    """Can the sleeve's two bearing seats be cut in one setup? Seats end to end (spacing + one bearing width + 3 mm shoulder [design], the
    same rule as bom.py) against the largest tool's pocket reach. Same computation as bom.py's 'two seats coaxial' row (join pass)."""
    depth = spacing + b["B"] + 3.0
    reach = POCKET_REACH_D * TOOL_D_MM
    one = depth <= reach
    route = ("milled; both bearing seats in one setup for coaxiality (adr-0024 D2: one-setup position +/-0.05 mm)" if one else
             f"milled from both ends: the seats span {depth:.1f} mm end to end, past the {reach:.0f} mm pocket reach of the 10 mm tool "
             "(adr-0024 D7c), so the far seat is cut after a flip and the two seats' coaxiality waits on adr-0022 T3 (coaxiality across a "
             "flip, D7)")
    return {"seats_end_to_end_mm": depth, "pocket_reach_mm": reach, "one_setup": one, "route": route,
            "waits_on": None if one else "adr-0022 T3 coaxiality across a flip (D7)"}


def buildable(b, spacing, bore, rows, walk):
    """The shaft and bearings as buildable parts (no lathe). Fits: maker-style tables (tags beside)."""
    shop = load(DATA / "materials.json")["shop"]["capability_assumed_now"]
    mill_bore = shop["interpolated_bore_dia_mm"]["value"]
    mill_round = shop["bore_roundness_mm"]["value"]
    # ISO 286 deviations at 37 mm (30-50 mm band) and 25 mm (18-30 mm band), micrometres: recalled (unsourced)
    fits = {"housing_N7_um": [-33, -8], "housing_M7_um": [-25, 0], "housing_K7_um": [-18, 7], "housing_J7_um": [-11, 14],
            "shaft_g6_um": [-20, -7], "shaft_h6_um": [-13, 0], "shaft_k5_um": [2, 11]}
    band_n7 = (fits["housing_N7_um"][1] - fits["housing_N7_um"][0]) / 1000
    st = C["materials"]["steel C45 (normalised)"]
    sc = shaft_check(rows, b, spacing, bore, st, walk=walk)
    sc["stress_passes"] = sc["vm_mpa"] <= sc["allow_mpa"]
    sc["misalignment_passes"] = sc["misalignment_arcmin"] <= C["dgbb_misalignment_arcmin"]
    return {
        "load_regime": "the shaft is fixed to the lower piece and the upper body's moment (lean and side bend) keeps its direction in the lower "
                       "piece's frame, so the inner rings see a stationary load and the outer rings (housing, upper piece) a load that turns "
                       "over them through +/-32.9 deg: rotating outer ring load, oscillating",
        "maker_fits": {"housing": "N7 for a rotating outer ring under ordinary load, M7 under small or variable load; K7 or J7 when the load "
                                  "direction is indeterminate (fetch-summary: ISO-type housing table on help.autodesk.com Inventor 'Radial "
                                  "Bearing Housing Bore Tolerances')",
                       "shaft": "g6 or h6 for a stationary inner ring load (unsourced recall of the maker tables)",
                       "deviations_um": fits, "deviations_tag": "unsourced (ISO 286 values recalled)"},
        "mill": {"interpolated_bore_pm_mm": mill_bore, "roundness_mm": mill_round, "source": "adr-0024 D2 (materials.json shop, primary)",
                 "n7_band_mm": band_n7, "mill_band_mm": 2 * mill_bore, "mill_holds_n7": 2 * mill_bore <= band_n7,
                 "roundness_vs_band": mill_round / band_n7},
        "housing_remedy": {"chosen": "clearance bore 37.00 to 37.06 mm (nominal +0.03, +/-0.03) with an anaerobic bearing retainer, outer rings "
                                     "clamped axially between a milled shoulder and a screwed cover; this is adr-0024 D3's own seat rule "
                                     "('clearance fit plus anaerobic retainer')",
                           "bore_mm": [37.0, 37.06], "bearing_od_tolerance_um_unsourced": [-11, 0],
                           "clearance_range_mm": [37.0 - 37.0, 37.06 - (37.0 - 0.011)],
                           "alternative": "a bought tolerance ring in a milled groove (no compound, removable); needs a groove and about "
                                          "0.2 to 0.5 mm radial gap (unsourced)",
                           "g3_reading": "G3 forbids a bonded or sealed per-level assembly; the twist joint is one joint, not a per-level assembly, so "
                                         "the retainer is outside G3's words but is a bond: for Joe"},
        "shaft": {"route": "bought: a configurable hollow shaft (Misumi-type), induction-hardened steel, ground to g6 or h6, cut to length "
                           "with two retaining-ring grooves and a tapped or flatted top end configured at order; no lathe needed (adr-0021 D3b)",
                  "why_not_milled": "a milled round OD holds about +/-0.03 mm and 0.02 mm roundness (adr-0024 D2) against a g6 band of 0.013 mm",
                  "od_mm": b["d"], "bore_mm": bore, "bore_note": "16 mm [design]; catalogue hollow-shaft bores at 25 mm OD not read (unsourced); 15 mm "
                                                                 "is the least that passes a 12 mm sheaf (detail_tables.md section 5)",
                  "check_steel": sc},
        "axial": {"lower_bearing": "located: inner ring on a shaft retaining ring (DIN 471, 25 mm), outer ring between the sleeve shoulder and "
                                   "the screwed cover; takes all the axial load",
                  "upper_bearing": "inner ring on a second shaft retaining ring; outer ring floating in the sleeve with a wave spring",
                  "preload_n": C["preload_n"], "preload_note": "a light preload through the wave spring removes the pair's radial play so "
                                                              "the block does not nod on the shaft (unsourced practice)"},
        "sealing": "6805-2RS (rubber seals both sides; same boundary dimensions; ratings row not read for the 2RS variant: unsourced)",
        "sleeve_bores": sleeve_bores(b, spacing),
        "custom_parts_routes": {"sleeve (6061)": sleeve_bores(b, spacing)["route"],
                                "lower clamp and flange (6061)": "milled; clamps the shaft foot (split clamp, no press fit)",
                                "upper and lower printed pieces": "printed PETG, waits on rm.v1-printing-qualified (adr-0021 D5b)"},
    }


def lower_lock(rng, f_twist_nm):
    """How the column below is kept from twisting: three ways, numbers."""
    T = f_twist_nm * 1000  # N mm, factored
    out = {"factored_twist_nm": f_twist_nm}
    # facets at the 0.1 mm running fit: per-level slop = clearance / facet radius (round 2 twist.json level_geometry facet_r_mm)
    tw = load(R2 / "data" / "twist.json")
    fr = {k: v["facet_r_mm"] for k, v in tw["level_geometry"].items()}
    slop = {k: math.degrees(C["facet_running_fit_mm"] / r) for k, r in fr.items()}
    out["facets_running_fit"] = {"slop_each_way_deg": slop, "column_slop_each_way_deg": sum(slop.values()),
                                 "facet_force_n": {k: T / (2 * r) for k, r in fr.items()},
                                 "note": "a facet pair at radius r carries the twist as a couple T / (2 r) per side on printed faces"}
    # key on the dome: a pin on the dome's equator in a meridional slot of the cup (blocks twist, passes flex and side bend)
    F_pin = T / C["dome_r_mm"]
    out["dome_key"] = {"pin_force_n": F_pin, "pin_d_needed_mm": math.sqrt(4 * F_pin / (math.pi * C["key_pin_shear_allow_mpa"])),
                       "rule": "single shear, allowable " + str(C["key_pin_shear_allow_mpa"]) + " MPa [design]",
                       "note": "pin at the dome radius 12 mm: the cup slot must run the full flex arc; one per level"}
    out["springs"] = {"note": "spinous and transverse springs act on bend axes; their twist stiffness is small (a spring at 30 to 45 mm offset gives T = k r^2 theta about the axis only through its lateral stiffness): not counted as a lock"}
    out["recommendation"] = "dome key (pin in slot) per level, facets at the 0.1 mm running fit as the backstop [design]"
    return out


# ======================================================================================================================== build

def provisional_options(name, ax, b_rows):
    cat = {b["designation"]: b for b in b_rows}
    opts = []
    for des, s in (("6805", 50), ("6905", 50), ("6905", 60)):
        b = cat[des]
        h1 = b["B"] / 2 + C["gap_plane_mm"]
        opts.append({"id": f"B1-{des}x2-s{s}", "kind": "two_bearing_shaft",
                     "bearings": [{"designation": des, "id_mm": b["d"], "od_mm": b["D"], "width_mm": b["B"], "centre_above_joint_mm": h1},
                                  {"designation": des, "id_mm": b["d"], "od_mm": b["D"], "width_mm": b["B"], "centre_above_joint_mm": h1 + s}],
                     "shaft_od_mm": b["d"], "shaft_bore_mm": 15.0, "shaft_from_mm": -C["clamp_mm"],
                     "shaft_to_mm": h1 + s + b["B"] / 2 + C["top_interface_mm"], "sleeve_od_mm": b["D"] + 2 * C["sleeve_wall_mm"],
                     "s0_static": None, "passes": None})
    opts.append({"id": "B2-CSXA020", "kind": "thin_ring", "id_mm": 50.8, "od_mm": 63.5, "width_mm": 6.35, "centre_above_joint_mm": 0.0,
                 "housing_od_mm": 63.5 + 2 * C["ring_housing_wall_mm"], "passes": None})
    return opts


def axis_statement(ax):
    out = {"nominal": "the facet-arc centre: consistent with White and Panjabi Fig. 2-20 (thoracic axial-rotation axis inside the vertebral "
                      "body near its centre; schematic, no dimensions)",
           "supported_band": "anywhere inside the vertebral body in ap (the literature gives no coordinate); half-depth per level below",
           "position_is_a_design_choice": "one joint cannot copy the distributed human twist; its position within the band is chosen in "
                                          "twist_fit.py by a rule stated before the grid results (twist_choice.json axis_rule)",
           "method_spread_note": "the 11.7 to 17.2 mm gap between the facet-arc and facet-normal centres is the spread of two geometric "
                                 "methods on noisy mesh normals, not a measured uncertainty; it is kept only as a number",
           "levels": {}}
    for n in LEVELS:
        b = ax[n]["band"]
        f = ax[n]["fit"]
        out["levels"][n] = {"arc_centre_ap_mm": float(f["circle_centre_ap_ml_mm"][0]), "arc_centre_ml_mm": float(f["circle_centre_ap_ml_mm"][1]),
                            "body_posterior_ap_mm": b["posterior_ap_mm"], "body_anterior_ap_mm": b["anterior_ap_mm"],
                            "body_half_depth_mm": b["half_depth_mm"], "arc_centre_ahead_of_body_mid_mm": b["arc_centre_ahead_of_mid_mm"],
                            "arc_centre_in_band": b["arc_centre_in_band"], "grid_ap_mm": b["grid_ap_mm"]}
    return out


def level_entry(name, geo, ax, unc_mm, unc_deg, rng):
    return {"joint_plane_point_mm": geo.c[name], "axis_point_mm": ax[name]["axis_point"], "axis_dir": geo.N[name],
            "axis_method_spread_mm": unc_mm, "axis_direction_spread_deg": unc_deg,
            "axis_band": ax[name].get("band"), "axis_grid": [{k: g[k] for k in ("id", "ap_mm", "ml_mm", "axis_point_mm")} for g in ax[name].get("grid", [])],
            "range_each_way_deg": rng["design_range_each_way_deg"], "stop_deg": rng["stop_deg"]}


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rnd(obj), indent=1, sort_keys=True) + "\n", encoding="utf-8")


def build(provisional=False):
    geo = Geo()
    ax, unc_mm, unc_deg = axis_block(geo)
    rng = rom_block()
    b_rows, rings = bearing_rows()
    write_json(DATA / "bearing_catalogue.json", {"schema": "dg-007-bearing-catalogue/1", "deep_groove": b_rows, "thin_section": rings,
                                                 "sources": "package/sources/bearings.md"})
    head = {"schema": "dg-007-twist-design/1", "frame": "mm; global x anterior, y up, z right",
            "generated_by": "experiments/dg-007-spine-column-r3/package/scripts/twist_design.py",
            "centre_above_joint_convention": "measured along axis_dir from the joint plane (the disc mid-plane of that level), positive up into the block"}
    if provisional:
        lv = {n: {**level_entry(n, geo, ax, unc_mm, unc_deg, rng), "options": provisional_options(n, ax, b_rows)} for n in LEVELS}
        write_json(DATA / "twist_design.json", {**head, "status": "provisional", "levels": lv,
                                                 "recommended": {"level": None, "option": None, "why": "provisional: sizing not run"}})
        return
    lm = LoadModel(geo, ax)
    store, store_whole, cross = compute_loads(lm)
    walk = walking_bound()
    cat = {b["designation"]: b for b in b_rows}
    mats = C["materials"]
    levels_out = {}
    detail = {}
    standing_key = lambda m: m["kind"] == "static" and m["theta_deg"] == 0 and m["lat_deg"] == 0 and m["ax_deg"] == 0 and m["arms"] == "hang"
    gamma = rng["walking_gait_model_p95_deg"][1]
    for name in LEVELS + ["T12/L1"]:
        rows_slice = store[name]
        env = envelope(rows_slice)
        rows = store[name] + store_whole[name]      # sizing and checks take the worse of the sliced and whole-thorax models [design]
        env_whole = envelope(store_whole[name])
        zc = lm.levels[name]["P"][2]
        loads = {"unfactored": {k: v["value"] for k, v in env.items()}, "governing_case": {k: v["case"] for k, v in env.items()},
                 "factored_x1_5": factored(env), "whole_thorax_unfactored": {k: v["value"] for k, v in env_whole.items()},
                 "whole_thorax_note": "the whole thorax counted above the level: larger axial force and shear, but SMALLER bending moments "
                                      "(the thorax mass below the cut sits behind the level point when the trunk leans), so it is not an upper "
                                      "bound on moments; bearings, shaft and housing are sized on the worse of the two models per case",
                 "mass_above_kg": {"thorax_part": lm.mass_above(zc), "thorax_total": lm.mass_th,
                                   "thorax_fraction_above": lm.mass_above(zc) / lm.mass_th}}
        if name == "T12/L1":
            detail[name] = {"loads": loads}
            continue
        standing = [c for m, c in rows_slice if standing_key(m)][0]
        sizing = {}
        for des, b in cat.items():
            sp = size_pair(rows, b)
            sizing[des] = sp
        # stock pairs that pass, ranked by the smallest spacing then the smallest OD
        passing = sorted([(v["smallest_passing_spacing_mm"], cat[k]["D"], k) for k, v in sizing.items() if v["smallest_passing_spacing_mm"]])
        sourced_pass = [p for p in passing if cat[p[2]]["tag"] != "unsourced"]
        options = []
        chosen = []
        if sourced_pass:
            smallest_od = min(sourced_pass, key=lambda p: (p[1], p[0]))
            chosen.append(smallest_od)
            shortest = min(sourced_pass, key=lambda p: (p[0], p[1]))
            if shortest != smallest_od:
                chosen.append(shortest)
            up = [p for p in sourced_pass if p[1] > smallest_od[1]]
            if up and min(up, key=lambda p: (p[1], p[0])) not in chosen:
                chosen.append(min(up, key=lambda p: (p[1], p[0])))
        opt_detail = {}
        for s, D, des in chosen:
            b = cat[des]
            h1 = b["B"] / 2 + C["gap_plane_mm"]
            row = [r for r in sizing[des]["by_spacing"] if r["spacing_mm"] == s][0]
            shafts = {}
            for bore in C["bores_sheaf_mm"]:
                for mname, mat in mats.items():
                    sc = shaft_check(rows, b, s, bore, mat, walk=walk)
                    if sc["feasible"]:
                        sc["stress_passes"] = sc["vm_mpa"] <= sc["allow_mpa"]
                        sc["misalignment_passes"] = sc["misalignment_arcmin"] <= C["dgbb_misalignment_arcmin"]
                    shafts[f"{mname} bore {bore:g}"] = sc
            bore_pick = max([bb for bb in C["bores_sheaf_mm"] if (b["d"] - bb) / 2 >= C["min_wall_mm"]], default=None)
            hs = housing_check(rows, b, s, standing)
            life = life_check(b, s, walk, None, gamma)
            fr_peak = max(r["r_upper_n"] for r in sizing[des]["by_spacing"] if r["spacing_mm"] == s)
            friction = C["dgbb_mu"] * (row["p0_lower_n"] + row["r_upper_n"]) * b["d"] / 2 / 1000
            oid = f"B1-{des}x2-s{s}"
            shaft_ok = any(v.get("stress_passes") and v.get("misalignment_passes") and v.get("fatigue_passes") for k, v in shafts.items()
                           if v.get("feasible") and bore_pick is not None and k.endswith(f"bore {bore_pick:g}"))
            passes = bool(row["s0"] >= C["s0_required"] and row["axial_ok"] and life["passes"] and hs["print_passes"] and shaft_ok)
            options.append({"id": oid, "kind": "two_bearing_shaft",
                            "bearings": [{"designation": des, "id_mm": b["d"], "od_mm": b["D"], "width_mm": b["B"], "centre_above_joint_mm": h1},
                                         {"designation": des, "id_mm": b["d"], "od_mm": b["D"], "width_mm": b["B"], "centre_above_joint_mm": h1 + s}],
                            "shaft_od_mm": b["d"], "shaft_bore_mm": bore_pick, "shaft_from_mm": -C["clamp_mm"],
                            "shaft_to_mm": h1 + s + b["B"] / 2 + C["top_interface_mm"], "sleeve_od_mm": hs["sleeve_od_mm"],
                            "s0_static": row["s0"], "passes": passes, "bearing_tag": b["tag"]})
            opt_detail[oid] = {"sizing_row": row, "shaft": shafts, "housing": hs, "life": life, "friction_torque_nm": friction,
                               "bore_used_mm": bore_pick}
        # thin rings
        for ring in rings:
            tr = thin_ring(ring, rows)
            rid = "B2-CSXA020" if "020" in ring["designation"] else "B2-CSXA025"
            options.append({"id": rid, "kind": "thin_ring", "id_mm": ring["d"], "od_mm": ring["D"], "width_mm": ring["B"],
                            "centre_above_joint_mm": 0.0, "housing_od_mm": ring["D"] + 2 * C["ring_housing_wall_mm"],
                            "s0_static": tr["s0"], "passes": tr["passes"], "bearing_tag": ring["tag"]})
            opt_detail[rid] = tr
        # likeness and motion
        lk_locked = likeness(rng["in_vivo_per_level_deg"], name, rng["per_level_sum_t1_s1_deg"])
        mv = ALL17[ALL17.index("T9/10"):]
        passive = {k: rng["in_vivo_per_level_deg"][k] for k in mv if k != name}
        lk_passive = likeness(rng["in_vivo_per_level_deg"], name, rng["per_level_sum_t1_s1_deg"] - sum(passive.values()), passive)
        motion = motion_compare(geo, rng["in_vivo_per_level_deg"], name, rng["per_level_sum_t1_s1_deg"],
                                {n: ax[n]["axis_point"] for n in FIT_LEVELS})
        grid = grid_eval(name, ax, store, store_whole, options, cat, rng["in_vivo_per_level_deg"], rng["per_level_sum_t1_s1_deg"], geo,
                         factored(env))
        detail[name] = {"loads": loads, "sizing": sizing, "options": opt_detail, "likeness_locked": lk_locked,
                        "likeness_passive_column": lk_passive, "motion_vs_human": motion, "axis_grid": grid}
        levels_out[name] = {**level_entry(name, geo, ax, unc_mm, unc_deg, rng), "loads": loads["factored_x1_5"],
                            "loads_unfactored": loads["unfactored"], "options": options}
    logi = logistics(geo, ax, rng)
    for name in LEVELS:
        jl = logi[name]
        jl["jog_human_at_level_full_mm"] = jl["tip_radius_upper_mm"] * math.sin(rng["in_vivo_per_level_deg"][name] * RAD)
        levels_out[name]["logistics"] = {"jog_mm": jl["jog_mm"], "spinous_tip_radius_upper_mm": jl["tip_radius_upper_mm"],
                                          "spinous_tip_radius_lower_mm": jl["tip_radius_lower_mm"],
                                          "ribs_crossing": [k for k, v in jl["ribs"].items() if v["crosses"]]}
    # per level: drive, anti-twist below, buildable shaft and bearings (the level and the axis point are chosen in twist_fit.py)
    ticket_twist_f = load(REPO / "sim" / "benchmarks" / "spine_articulation.json")["static"]["summary"]["tj_ax"]["all"]["torque_nm"] * C["load_factor"]
    torques = lower_twist_torques(store_whole, walk)
    per_level = {}
    for n in LEVELS:
        tf_ = detail[n]["loads"]["factored_x1_5"]["twist_nm"]
        two = [o for o in levels_out[n]["options"] if o["kind"] == "two_bearing_shaft"]
        prim = min(two, key=lambda o: (o["bearings"][0]["od_mm"], o["bearings"][1]["centre_above_joint_mm"]))
        b = cat[prim["bearings"][0]["designation"]]
        s = prim["bearings"][1]["centre_above_joint_mm"] - prim["bearings"][0]["centre_above_joint_mm"]
        rows = store[n] + store_whole[n]
        per_level[n] = {"primary_option": prim["id"],
                        "drive": drive_block(tf_, walk, rng, prim["shaft_bore_mm"], prim["shaft_to_mm"] - prim["shaft_from_mm"]),
                        "anti_twist_below": anti_twist(geo, torques, C["moving_below"][n], tf_, geo.N[n]),
                        "buildable": buildable(b, s, prim["shaft_bore_mm"], rows, walk)}
        per_level[n]["drive"]["ticket_tj_ax_factored_nm"] = ticket_twist_f
        per_level[n]["drive"]["ticket_tj_ax_unfactored_nm"] = ticket_twist_f / C["load_factor"]
        levels_out[n]["primary_option"] = prim["id"]
    lock = lower_lock(rng, max(detail[n]["loads"]["factored_x1_5"]["twist_nm"] for n in LEVELS))
    rec = {"level": None, "option": None, "why": "the level, axis point and option of record are chosen in twist_fit.py (package/data/twist_choice.json)"}
    t9_10 = t9_10_cost()
    out = {**head, "status": "final", "levels": levels_out, "recommended": rec,
           "range": rng, "axis": {n: {"axis_point_mm": ax[n]["axis_point"], "dir": ax[n]["dir"],
                                      "angle_to_vertical_deg": ax[n]["angle_to_vertical_deg"], "sagittal_tilt_deg": ax[n]["sagittal_tilt_deg"],
                                      "angle_to_body_line_deg": ax[n]["angle_to_body_line_deg"],
                                      "angle_to_neighbours_deg": ax[n]["angle_to_neighbours_deg"],
                                      "fit": {k: v for k, v in ax[n]["fit"].items() if k != "points_ap_ml"}} for n in FIT_LEVELS},
           "axis_method_spread_mm": unc_mm, "axis_direction_spread_deg": unc_deg,
           "axis_statement": axis_statement(ax),
           "literature_axis": {"white_panjabi_1990": "Fig. 2-20 (p 104-105): thoracic axial-rotation IAR drawn inside the vertebral body near its centre; schematic, no dimensions (white-panjabi-1990.md)",
                               "helical_axis": "White and Panjabi p 105: no study had determined the thoracic helical axis site and orientation",
                               "xia_2010_via_widmer_2019": "lumbar in vivo: centre of rotation for maximal twisting ventral of the vertebral body, near the trunk centre (widmer-2019.md); in vitro studies put it posterior",
                               "crosbie_1997": "gait twist axis 'assumed' about T7, a citation, not a measurement (crosbie-1997.md)",
                               "coordinates": "index.md: no coordinates for any thoracic or thoracolumbar level in the folder"},
           "loads_detail": detail, "cross_check_tj": cross, "walking_bound": walk, "per_level": per_level, "lower_twist_torques": torques,
           "lower_column_lock_first_pass": lock,
           "t9_10_consequence": t9_10, "logistics": logi, "thorax_density_ab": lm.density_ab, "constants": C}
    write_json(DATA / "twist_design.json", out)
    return out, ax, geo


def f1(x, n=1):
    return "-" if x is None else f"{x:.{n}f}"


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def figures(out, ax, geo):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figdir = PKG / "figures"
    figdir.mkdir(parents=True, exist_ok=True)
    # top views
    fig, axs = plt.subplots(1, 4, figsize=(16, 4.6))
    for a, n in zip(axs, FIT_LEVELS):
        f = ax[n]["fit"]
        P = f["points_ap_ml"][::7]
        a.scatter(P[:, 1], P[:, 0], s=2, c="0.5", label="facet contact patches")
        cc, R = f["circle_centre_ap_ml_mm"], f["circle_radius_mm"]
        t = np.linspace(0, 2 * np.pi, 200)
        a.plot(cc[1] + R * np.sin(t), cc[0] + R * np.cos(t), "b-", lw=0.8, label="fitted arc")
        a.plot(cc[1], cc[0], "bo", label="arc centre (axis point)")
        cn = f["normals_centre_ap_ml_mm"]
        a.plot(cn[1], cn[0], "r^", label="normals centre")
        bc = f["body_centre_ap_ml_mm"]
        a.plot(bc[1], bc[0], "gs", label="body centre")
        a.plot(f["canal_centre_ap_ml_mm"][1], f["canal_centre_ap_ml_mm"][0], "kx", label="canal centre")
        if n in out["axis_statement"]["levels"]:
            st_ = out["axis_statement"]["levels"][n]
            a.axhline(st_["body_posterior_ap_mm"], color="g", ls="--", lw=0.6)
            a.axhline(st_["body_anterior_ap_mm"], color="g", ls="--", lw=0.6)
            ga = st_["grid_ap_mm"]
            a.plot([0] * len(ga), ga, "k.", ms=4, label="axis grid (ml 0)")
        a.axhline(0, color="0.85", lw=0.5); a.axvline(0, color="0.85", lw=0.5)
        a.set_title(f"{n}: top view (anterior up)", fontsize=9)
        a.set_xlabel("ml mm (right +)"); a.set_ylabel("ap mm (anterior +)")
        a.set_aspect("equal"); a.set_xlim(-40, 40); a.set_ylim(-45, 35)
    axs[0].legend(fontsize=6, loc="lower left")
    fig.tight_layout()
    fig.savefig(figdir / "twist_axis_top.png", dpi=110)
    plt.close(fig)
    # side view
    meshes = geo.meshes()
    fig, a = plt.subplots(figsize=(6.5, 8))
    for v in ["T5", "T6", "T7", "T8", "T9", "T10", "T11", "T12"]:
        vv, _ = meshes[VOBJ[v] + "_thoracic_vertebra"]
        sel = np.abs(vv[:, 2]) < 4.0
        a.scatter(vv[sel, 0], vv[sel, 1], s=0.3, c="0.6")
        a.text(geo.body[v][0] + 22, geo.body[v][1], v, fontsize=7)
    rec = out["recommended"]
    cols = {"T7/8": "tab:blue", "T8/9": "tab:orange", "T9/10": "tab:green"}
    for n in LEVELS:
        lv = out["levels"][n]
        c, d = np.array(lv["axis_point_mm"]), np.array(lv["axis_dir"])
        pts = np.array([c - 30 * d, c + 110 * d])
        a.plot(pts[:, 0], pts[:, 1], "-", color=cols[n], lw=1, label=f"{n} axis")
        best = [o for o in lv["options"] if o["kind"] == "two_bearing_shaft" and o["passes"]]
        if best:
            o = min(best, key=lambda o: (o["bearings"][0]["od_mm"], o["bearings"][1]["centre_above_joint_mm"]))
            perp = np.array([d[1], -d[0], 0.0])
            for b in o["bearings"]:
                cen = c + b["centre_above_joint_mm"] * d
                hw, hh = b["od_mm"] / 2, b["width_mm"] / 2
                quad = np.array([cen + hw * perp + hh * d, cen - hw * perp + hh * d, cen - hw * perp - hh * d, cen + hw * perp - hh * d, cen + hw * perp + hh * d])
                a.plot(quad[:, 0], quad[:, 1], "-", color=cols[n], lw=1.6 if rec.get("level") == n else 0.7)
    a.set_aspect("equal"); a.set_xlabel("x mm (anterior +)"); a.set_ylabel("y mm (up)")
    a.set_title("Side view, mid-sagittal slab |z| < 4 mm: axes and the smallest passing bearing pair\n(thick: recommended level)", fontsize=8)
    a.legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(figdir / "twist_axis_side.png", dpi=110)
    plt.close(fig)


def write_all(out, ax, geo):
    figures(out, ax, geo)
    det = out["loads_detail"]
    rng = out["range"]
    L = []
    L.append("# Twist joint inside the block: design numbers (dg-007 part B)\n")
    L.append("Generated by `package/scripts/twist_design.py` from `package/data/twist_design.json`. Every number below is a key of that file. "
             "Tags: maker rows `fetch-summary` (NSK product pages read through a summarising fetch tool) or `unsourced` (recalled); see "
             "`package/sources/bearings.md`.\n")
    L.append("## Axis\n")
    rows = []
    for n in FIT_LEVELS:
        a = out["axis"][n]; f = a["fit"]
        rows.append([n, f1(f["circle_centre_ap_ml_mm"][0]), f1(f["circle_centre_ap_ml_mm"][1]), f1(f["circle_radius_mm"]), f1(f["circle_residual_mm"], 2),
                     f"{f1(f['normals_centre_ap_ml_mm'][0])}, {f1(f['normals_centre_ap_ml_mm'][1])}", f1(f["methods_distance_mm"]),
                     f"{f1(f['body_centre_ap_ml_mm'][0])}, {f1(f['body_centre_ap_ml_mm'][1])}", f1(a["angle_to_vertical_deg"]),
                     f1(a["angle_to_body_line_deg"]), ", ".join(f1(x) for x in a["angle_to_neighbours_deg"])])
    L.append(table(["Level", "Arc centre ap, mm", "ml, mm", "Arc radius, mm", "Fit residual, mm", "Normals centre ap, ml", "Centres apart, mm",
                    "Body centre ap, ml", "Axis to vertical, deg", "Axis to body-centre line, deg", "Axis to neighbours, deg"], rows))
    L.append(f"\nThe two centres differ by up to {f1(out['axis_method_spread_mm'])} mm (`axis_method_spread_mm`): a spread of two methods on noisy mesh "
             "normals, not an uncertainty. The literature puts the axis inside the vertebral body (`axis_statement`); the position inside it is "
             "a design choice made on a grid in twist_fit.py. Coordinates are level-local, mm from the disc centre.\n")
    L.append("## Range\n")
    L.append(f"- T1-S1 in vivo each way: {f1(rng['t1_s1_each_way_deg'][0])} to {f1(rng['t1_s1_each_way_deg'][1])} deg (`range.t1_s1_each_way_deg`); "
             f"per-level sum {f1(rng['per_level_sum_t1_s1_deg'])} deg.")
    L.append(f"- Joint design range {f1(rng['design_range_each_way_deg'])} deg each way, hard stop at {f1(rng['stop_deg'])} deg "
             f"(`range.design_range_each_way_deg`, `range.stop_deg`), with the column below locked. If the column below twisted its in-vivo share "
             f"passively the joint would need {f1(rng['joint_if_column_twists_passively_deg'][0])} to {f1(rng['joint_if_column_twists_passively_deg'][1])} deg.")
    L.append(f"- Walking: gait model p95 {f1(rng['walking_gait_model_p95_deg'][0], 2)} to {f1(rng['walking_gait_model_p95_deg'][1], 2)} deg, humans "
             f"{f1(rng['walking_human_each_way_deg'][0], 2)} to {f1(rng['walking_human_each_way_deg'][1], 2)} deg ({rng['walking_human_tag']}); the range covers both.\n")
    rows = []
    for n in LEVELS:
        lk, lp = det[n]["likeness_locked"], det[n]["likeness_passive_column"]
        rows.append([n, f1(lk["rms_error_deg"], 2), f1(lk["max_abs_error_deg"]), f1(lk["sum_abs_error_deg"]), f1(lk["rms_error_moving9_deg"], 2),
                     f1(lk["total_deg"]), f1(lp["rms_error_deg"], 2), f1(lp["max_abs_error_deg"])])
    L.append("Likeness against in vivo, all 17 joints T1/2..L5/S1 counted (`loads_detail.<level>.likeness_locked`, `likeness_passive_column`):\n")
    L.append(table(["Joint level", "RMS error, deg (17 joints)", "Max error, deg", "Sum of abs errors, deg", "RMS over the 9 moving levels, deg",
                    "Total twist, deg", "RMS if the column twists passively, deg", "Max, passive"], rows))
    rows = []
    for n in LEVELS:
        m = det[n]["motion_vs_human"]
        rows.append([n, f1(m["twist_total_deg"]), f1(m["shoulder_travel_human_mm"]), f1(m["shoulder_diff_mm"]["shoulder_right"]),
                     f1(m["shoulder_diff_mm"]["shoulder_left"]), f1(m["spinous_diff_max_mm"]), f1(m["spinous_diff_rms_mm"])])
    L.append("\nOne fixed axis against the distributed human twist at the same total (`motion_vs_human`):\n")
    L.append(table(["Joint level", "Total, deg", "Human shoulder travel, mm", "Right shoulder off, mm", "Left shoulder off, mm",
                    "Worst spinous tip off, mm", "RMS spinous tip off, mm"], rows))
    L.append("\n## Loads at the joint point\n")
    L.append(f"Cross-check: the method reproduces the file's tj_* torques within {f1(out['cross_check_tj']['static_max_abs_diff_nm'], 4)} N m on "
             f"{out['cross_check_tj']['static_cases']} static holds and {f1(100 * out['cross_check_tj']['move_peak_rel_diff'], 2)} % on the "
             f"{out['cross_check_tj']['move_rows']} move peaks (`cross_check_tj`).\n")
    rows = []
    for n in LEVELS + ["T12/L1"]:
        u, fa, w = det[n]["loads"]["unfactored"], det[n]["loads"]["factored_x1_5"], det[n]["loads"]["whole_thorax_unfactored"]
        ma = det[n]["loads"]["mass_above_kg"]
        rows.append([n, f1(ma["thorax_part"], 2), f1(u["flexion_nm"]), f1(-u["extension_nm"]), f1(abs(u["side_nm"])), f1(u["bend_resultant_nm"]),
                     f1(abs(u["twist_nm"])), f1(abs(u["twist_about_trunk_axis_nm"])), f1(u["axial_compression_n"]), f1(u["shear_n"]),
                     f1(fa["bend_resultant_nm"]), f1(fa["twist_nm"]), f1(w["bend_resultant_nm"])])
    L.append(table(["Level", "Thorax mass above, kg", "Flexion, N m", "Extension, N m", "Side, N m", "Bend resultant, N m", "Twist about the joint axis, N m",
                    "Twist about the trunk axis, N m", "Axial compression, N", "Shear, N", "Bend resultant x1.5, N m", "Twist x1.5, N m",
                    "Bend, whole thorax above, N m"], rows))
    wb = out["walking_bound"]
    L.append(f"\nWalking bound (tj, p95): flexion {f1(wb['tj_fe']['abs_peak_p95_nm'])}, side {f1(wb['tj_lat']['abs_peak_p95_nm'])}, twist "
             f"{f1(wb['tj_ax']['abs_peak_p95_nm'])} N m (`walking_bound`).\n")
    L.append("## Bearings: smallest spacing that passes s0 >= " + f1(C["s0_required"]) + " (and s0 >= " + f1(C["s0_strict"]) + ")\n")
    cat = load(DATA / "bearing_catalogue.json")["deep_groove"]
    rows = []
    for b in cat:
        r = [b["designation"], f"{b['d']}x{b['D']}x{b['B']}", f1(b["C0_r_kn"], 2), b["tag"]]
        for n in LEVELS:
            sz = det[n]["sizing"][b["designation"]]
            r.append(f"{sz['smallest_passing_spacing_mm'] or 'none'} / {sz['smallest_spacing_s0_2_mm'] or 'none'}")
        rows.append(r)
    L.append(table(["Bearing", "d x D x B, mm", "C0, kN", "Tag"] + [f"{n}: spacing mm (s0 1.5 / 2.0)" for n in LEVELS], rows))
    L.append("\n## Options per level (the fit agent's list)\n")
    for n in LEVELS:
        L.append(f"### {n}\n")
        rows = []
        for o in out["levels"][n]["options"]:
            od = det[n]["options"][o["id"]]
            if o["kind"] == "two_bearing_shaft":
                life, hs = od["life"], od["housing"]
                al = [v for k, v in od["shaft"].items() if k.startswith("6061-T6") and v.get("feasible") and k.endswith(f"bore {od['bore_used_mm']:g}")]
                sh = al[0] if al else {}
                rows.append([o["id"], f"{o['bearings'][0]['centre_above_joint_mm']:.1f} / {o['bearings'][1]['centre_above_joint_mm']:.1f}",
                             f"{o['shaft_od_mm']} x {o['shaft_bore_mm']}", f1(o["sleeve_od_mm"]), f1(o["s0_static"], 2),
                             f1(od["sizing_row"]["r_lower_n"]) + " / " + f1(od["sizing_row"]["r_upper_n"]), f1(life["life_ratio"]),
                             f1(sh.get("vm_mpa")) + " / " + f1(sh.get("allow_mpa")), f1(sh.get("walking_bending_mpa")) + " / " + f1(sh.get("fatigue_strength_mpa")),
                             f1(sh.get("misalignment_arcmin"), 2),
                             f1(hs["print_pressure_peak_mpa"], 2) + " / " + f1(hs["print_short_term_allow_mpa"], 2),
                             f1(od["friction_torque_nm"], 3), "yes" if o["passes"] else "no", o["bearing_tag"]])
            else:
                rows.append([o["id"], "0 (ring at the plane)", "-", f1(o["housing_od_mm"]), f1(o["s0_static"], 2), "-", "-", "-", "-", "-", "-", "-",
                             "yes" if o["passes"] else "no", o["bearing_tag"]])
        L.append(table(["Option", "Bearing centres above plane, mm", "Shaft OD x bore, mm", "Sleeve / housing OD, mm", "s0 (worst case)",
                        "Radial lower / upper, N (x1.5)", "Life / need", "Shaft 6061-T6 von Mises / allow, MPa", "Walking bending / fatigue strength, MPa", "Misalignment, arcmin (limit 10)",
                        "Print under sleeve peak / allow, MPa", "Friction, N m", "Passes", "Bearing tag"], rows))
        L.append("")
    L.append("## Axis grid: loads, bearing s0 and the chest's path per axis point (`loads_detail.<level>.axis_grid`)\n")
    rows = []
    for n in LEVELS:
        for g in det[n]["axis_grid"]:
            s0s = ", ".join(f"{k} {f1(v['s0'], 2)}" for k, v in g["s0_by_option"].items())
            rows.append([n, g["id"], f1(g["ap_mm"]), f1(g["bend_resultant_factored_nm"]), f1(g["bend_change_vs_arc_nm"]), f1(g["twist_factored_nm"]),
                         s0s, f1(g["shoulder_off_human_mm"]), f1(g["spinous_off_human_max_mm"])])
    L.append(table(["Level", "Point", "ap from disc centre, mm", "Bend x1.5, N m", "Change vs arc centre, N m", "Twist about axis x1.5, N m",
                    "s0 per option", "Shoulder off the human path, mm", "Worst spinous tip off, mm"], rows))
    L.append("\n## Per level: drive, anti-twist below, buildable parts (`per_level.<level>`)\n")
    for n in LEVELS:
        pl = out["per_level"][n]
        dr, at, bd = pl["drive"], pl["anti_twist_below"], pl["buildable"]
        L.append(f"### {n} ({pl['primary_option']})\n")
        L.append(f"- Drive: {f1(dr['unfactored_torque_nm'])} N m unfactored about the joint axis, {f1(dr['factored_torque_nm'])} N m with the "
                 f"package's x{dr['factor_applied']:g} (the ticket puts 1.5 on bends only; applied to twist here [design]); the ticket's 17 N m is "
                 f"record 0049 tj_ax about the trunk axis at T12/L1 ({f1(dr['ticket_tj_ax_unfactored_nm'])} N m unfactored, "
                 f"{f1(dr['ticket_tj_ax_factored_nm'])} x1.5); walking {f1(dr['walking_torque_p95_nm'])} N m; "
                 f"+/-{f1(dr['angle_each_way_deg'])} deg, stop at {f1(dr['stop_deg'])} deg, {f1(dr['stop_force_n'])} N at {f1(dr['stop_radius_mm'])} mm.")
        sh = dr["sheaf"]
        L.append(f"- Sheaf through the {f1(sh['bore_mm'])} mm bore: 10 mm {'passes' if sh['passes_10mm'] else 'FAILS'}, 12 mm "
                 f"{'passes' if sh['passes_12mm'] else 'FAILS'}; +/-{f1(dr['stop_deg'])} deg over the {f1(sh['shaft_length_above_clamp_mm'])} mm shaft is "
                 f"{f1(sh['twist_deg_per_m_each_way'], 0)} deg per m each way against a {f1(sh['rating_deg_per_m_unsourced'], 0)} deg per m rating "
                 f"(unsourced): clamps {f1(sh['free_length_needed_mm'], 0)} mm apart are needed.")
        t = at["totals"]
        L.append(f"- Anti-twist below (first moving level {at['first_moving_level']}): recommended `{at['recommended']}`. Facets: worst pressure on the bone's own patch "
                 f"{f1(t['a_worst_pressure_mpa'])} MPa (printed allow {f1(at['allowables']['petg_peak_mpa'])}, UHMW {f1(at['allowables']['uhmw_2pct_mpa'])}); a UHMW face "
                 f"needs up to {f1(t['a_worst_uhmw_side_mm'])} mm square; play "
                 f"{f1(t['a_play_each_way_deg'], 2)} deg each way over the column, bend friction up to {f1(t['a_worst_bend_friction_nm'], 2)} N m at "
                 f"factored twist ({f1(t['a_worst_walking_bend_friction_nm'], 3)} N m walking). Dome key: POM slot {f1(t['b_worst_pom_slot_mpa'])} MPa "
                 f"(allow {f1(at['allowables']['pom_c_compressive_over_1_5_mpa'])}), passes {t['b_all_pass']}. Spring links: guide rods "
                 f"{f1(t['c_worst_rod_d_mm'], 1)} mm needed, play {f1(t['c_play_each_way_deg'], 2)} deg.\n")
        rows = []
        for k, r in at["levels"].items():
            a_, b_, c_ = r["a_facets"], r["b_dome_key"], r["c_spring_links"]
            rows.append([k, f1(r["design_torque_nm"]), f1(a_["lever_mm"]), f1(a_["force_per_facet_n"], 0), f1(a_["pressure_mpa"]),
                         f1(a_["square_side_needed_mm"]["printed"]), f1(a_["square_side_needed_mm"]["uhmw"]),
                         f1(a_["play_each_way_deg"], 2), f1(a_["bend_friction_nm_at_factored_twist"], 2),
                         f1(b_["pin_force_n"], 0), f1(b_["pin_d_needed_mm"], 2), f1(b_["pom_slot_pressure_mpa"], 0), "pass" if b_["passes"] else "FAIL",
                         f1(c_.get("rod_side_force_n"), 0), f1(c_.get("rod_d_needed_mm"), 1)])
        L.append(table(["Level", "Torque x1.5, N m", "Facet lever, mm", "Facet force, N", "Pressure on bone patch, MPa", "Printed face needed, mm square", "UHMW face needed, mm square",
                        "Facet play, deg", "Bend friction, N m", "Key pin force, N", "Pin d, mm", "POM slot, MPa", "Key", "Spring rod side force, N",
                        "Rod d needed, mm"], rows))
        L.append(f"\n- Shaft: {bd['shaft']['route']}. Steel check: von Mises {f1(bd['shaft']['check_steel']['vm_mpa'])} / {f1(bd['shaft']['check_steel']['allow_mpa'])} MPa, "
                 f"misalignment {f1(bd['shaft']['check_steel']['misalignment_arcmin'], 2)} arcmin.")
        L.append(f"- Fits: housing {bd['maker_fits']['housing']}; shaft {bd['maker_fits']['shaft']}. The mill holds +/-{bd['mill']['interpolated_bore_pm_mm']} mm "
                 f"(band {f1(bd['mill']['mill_band_mm'], 3)} mm) against an N7 band of {f1(bd['mill']['n7_band_mm'], 3)} mm: holds N7 {bd['mill']['mill_holds_n7']}. "
                 f"Remedy: {bd['housing_remedy']['chosen']}. {bd['housing_remedy']['g3_reading']}.\n")
    t9 = out["t9_10_consequence"]
    L.append(f"T9/10: {t9['what_changes']}. Bend lost: {f1(t9['fe_total_lost_deg'])} deg flexion plus extension "
             f"({f1(100 * t9['fe_share_of_moving_column'])} % of the moving column) and {f1(t9['lb_each_way_lost_deg'])} deg side bend each way "
             f"({f1(100 * t9['lb_share_of_moving_column'])} %); worst of {t9['n_holds']} record 0049 holds: {t9['worst_hold']} moves "
             f"{f1(t9['worst_hold_deg_moved_to_other_levels'], 2)} deg onto the other levels (`t9_10_consequence`).\n")
    L.append("## Visible jog, ribs\n")
    rows = []
    for n in LEVELS:
        lg = out["logistics"][n]
        rows.append([n, f1(lg["tip_radius_upper_mm"]), f1(lg["jog_mm"]["10"]), f1(lg["jog_mm"]["20"]), f1(lg["jog_mm"]["30"]), f1(lg["jog_mm"]["full"]),
                     f1(lg["jog_human_at_level_full_mm"], 2), f1(lg["tip_skin_depth_upper_mm"])])
    L.append(table(["Joint level", "Upper spinous tip to axis, mm", "Jog at 10 deg, mm", "20 deg", "30 deg", "Full range", "In vivo at that level, mm",
                    "Tip skin depth, mm"], rows))
    tcp = DATA / "twist_choice.json"
    if tcp.exists():
        tc = load(tcp)["recommended"]
        L.append(f"\nThese jogs are measured about this file's axis point (`levels.<level>.axis_point_mm`, the facet-arc centre on the disc). The "
                 f"jog of record is twist_choice.json's, about the axis point twist_fit.py chose ({tc['level']}, point `{tc['axis_point_id']}`): "
                 f"{f1(tc['jog_mm_at_full'], 2)} mm at full range (`twist_choice.json recommended.jog_mm_at_full`); cite that one. The two "
                 f"differ because the points differ (twist_fit's point is on the midline, 3 mm ahead of the disc centre) and because twist_fit "
                 f"measures the tip's sideways move against the tip below, while this table uses tip radius x sin(angle).\n")
    rows = []
    for n in LEVELS:
        for k, rb in out["logistics"][n]["ribs"].items():
            rows.append([n, k, rb["state"], f1(rb["right"]["front_radius_mm"]), f1(rb["right"]["front_move_full_mm"]), f1(rb["left"]["front_move_full_mm"]),
                         f1(rb["right"]["head_move_full_mm"])])
    L.append("\n" + table(["Joint level", "Rib", "State", "Front end to axis, mm (right)", "Front move at full range, mm (right)", "(left)",
                           "Head move at full range, mm (right)"], rows))
    L.append("\nThe level, axis point and option of record are chosen in `package/data/twist_choice.json` (twist_fit.py).\n")
    (DATA / "twist_design_tables.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    axis_md(out)


def axis_md(out):
    ax = out["axis"]
    lit = out["literature_axis"]
    A = []
    A.append("# Where the twist axis runs (dg-007 part B)\n")
    A.append("Generated by `package/scripts/twist_design.py` (keys in `package/data/twist_design.json`). Figures: "
             "`package/figures/twist_axis_top.png` (top view of each level with the facet arc and its centre) and "
             "`package/figures/twist_axis_side.png` (side view with the axis lines and the smallest passing bearing pair).\n")
    A.append("## Answer\n")
    for n in LEVELS:
        lv = out["levels"][n]
        f = ax[n]["fit"]
        A.append(f"- **{n}**: point {', '.join(f1(x) for x in lv['axis_point_mm'])} mm (global), which is "
                 f"ap {f1(f['circle_centre_ap_ml_mm'][0])} mm (forward +) and ml {f1(f['circle_centre_ap_ml_mm'][1])} mm (right +) from the disc centre, "
                 f"{f1(f['circle_centre_minus_body_centre_mm'][0])} mm ap and {f1(f['circle_centre_minus_body_centre_mm'][1])} mm ml from the body centre; "
                 f"direction {', '.join(f1(x, 3) for x in lv['axis_dir'])}, {f1(ax[n]['angle_to_vertical_deg'])} deg from vertical "
                 f"(top tilted back {f1(ax[n]['sagittal_tilt_deg'])} deg).")
    A.append("- How sure: the literature gives no coordinate, only 'inside the vertebral body near its centre' (White and Panjabi Fig. 2-20). "
             "So the supported band is the vertebral body itself; its half-depth in ap per level is in the table below. The facet-arc centre is the "
             "nominal because it lies in that band. Where in the band the robot's one joint goes is a design choice (one joint cannot copy 17 "
             "small human axes), made on a 2 mm grid in `twist_fit.py` by a rule stated before the results; the chosen point is in "
             "`package/data/twist_choice.json` (`recommended.axis_point_mm`, `axis_rule`).\n")
    rows = []
    for n in LEVELS:
        st = out["axis_statement"]["levels"][n]
        rows.append([n, f1(st["arc_centre_ap_mm"]), f1(st["body_posterior_ap_mm"]), f1(st["body_anterior_ap_mm"]), f1(st["body_half_depth_mm"]),
                     f1(st["arc_centre_ahead_of_body_mid_mm"]), ", ".join(f1(x) for x in st["grid_ap_mm"])])
    A.append(table(["Level", "Arc centre ap, mm", "Body back wall ap, mm", "Body front rim ap, mm", "Body half-depth, mm", "Arc centre ahead of the body middle, mm",
                    "Grid ap, mm (ml 0)"], rows))
    A.append("\nKeys: `axis_statement.levels.<level>`. The grid runs from the arc centre to the middle of the body's front third [design].\n")
    A.append("## What the literature gives\n")
    for k in ("coordinates", "white_panjabi_1990", "helical_axis", "xia_2010_via_widmer_2019", "crosbie_1997"):
        A.append(f"- {lit[k]}")
    A.append("\nSo the literature places the thoracic twist axis inside the vertebral body near its centre, without numbers. Nothing in the folder "
             "gives a coordinate. The geometry below supplies the numbers.\n")
    A.append("## What the bones give\n")
    A.append("Thoracic facets lie on an arc; a pair of facets that slides on that arc lets the vertebra turn about the arc's centre. For each level "
             "the facet contact patches (the upper bone's surface within 1.5 mm of the closest approach to the lower bone, each side) were "
             "projected on the disc plane and two centres computed: a circle fitted through the patch points, and the point closest to every "
             "patch sample's surface-normal line.\n")
    rows = []
    for n in FIT_LEVELS:
        f = ax[n]["fit"]
        rows.append([n, f"{f1(f['circle_centre_ap_ml_mm'][0])}, {f1(f['circle_centre_ap_ml_mm'][1])}", f1(f["circle_radius_mm"]), f1(f["circle_residual_mm"], 2),
                     f"{f1(f['normals_centre_ap_ml_mm'][0])}, {f1(f['normals_centre_ap_ml_mm'][1])}", f1(f["methods_distance_mm"]),
                     f"{f1(f['body_centre_ap_ml_mm'][0])}, {f1(f['body_centre_ap_ml_mm'][1])}",
                     f"{f1(f['canal_centre_ap_ml_mm'][0])}, {f1(f['canal_centre_ap_ml_mm'][1])}",
                     f"{f['facets']['left']['n_samples']} / {f['facets']['right']['n_samples']}"])
    A.append(table(["Level", "Arc centre ap, ml (mm)", "Arc radius, mm", "Residual, mm", "Normals centre ap, ml", "Apart, mm", "Body centre ap, ml",
                    "Canal centre ap, ml", "Patch samples L / R"], rows))
    dd = [math.hypot(*ax[n]["fit"]["circle_centre_ap_ml_mm"]) for n in FIT_LEVELS]
    db = [-ax[n]["fit"]["circle_centre_minus_body_centre_mm"][0] for n in FIT_LEVELS]
    A.append(f"\nThe arc centres sit {f1(min(dd))} to {f1(max(dd))} mm from the disc centre and {f1(min(db))} to {f1(max(db))} mm behind the "
             "body centre: inside the vertebral body, where White and Panjabi draw the axis. The normals centre sits further back, between the "
             "body's back wall and the canal; mesh normals on small curved patches are noisy, so the arc centre is used. The gap between the "
             "two is a spread of methods, not an uncertainty of the human axis.\n")
    A.append("## Direction\n")
    rows = [[n, f1(ax[n]["angle_to_vertical_deg"]), f1(ax[n]["sagittal_tilt_deg"]), f1(ax[n]["angle_to_body_line_deg"]),
             ", ".join(f1(x) for x in ax[n]["angle_to_neighbours_deg"])] for n in FIT_LEVELS]
    A.append(table(["Level", "Disc normal to vertical, deg", "Sagittal tilt, deg (+ top back)", "To the line through the two body centres, deg",
                    "To the neighbouring levels' normals, deg"], rows))
    A.append("\nThe axis is the disc normal. Its top leans back because the thoracic spine is kyphotic here, so the axis is not parallel to the "
             "trunk's long axis. Consequence (loads table in `twist_design_tables.md`): a side-bend moment has a component about a leaning axis, so the "
             "twist torque about the joint axis is larger than about the trunk axis.\n")
    A.append("## A single axis against the human's many\n")
    rows = []
    for n in LEVELS:
        m = out["loads_detail"][n]["motion_vs_human"]
        rows.append([n, f1(m["twist_total_deg"]), f1(m["shoulder_travel_human_mm"]), f1(max(m["shoulder_diff_mm"].values())), f1(m["spinous_diff_max_mm"])])
    A.append(table(["Joint level", "Total twist, deg", "Human shoulder travel, mm", "Shoulder off the human path, mm", "Worst spinous tip off, mm"], rows))
    A.append("\nThe human twist is spread over 17 levels, each about its own axis (taken here through each disc centre along its normal; "
             "T1/2..T6/7 from the body-centre line). The single joint reaches the same total about one axis.\n")
    A.append("## Moving the point inside the body (`loads_detail.<level>.axis_grid`)\n")
    rows = []
    for n in LEVELS:
        for g in out["loads_detail"][n]["axis_grid"]:
            rows.append([n, g["id"], f1(g["ap_mm"]), f1(g["bend_change_vs_arc_nm"]), f1(g["twist_change_vs_arc_nm"]), f1(g["shoulder_off_human_mm"]),
                         f1(g["spinous_off_human_max_mm"])])
    A.append(table(["Level", "Point", "ap, mm", "Bend x1.5 change vs arc centre, N m", "Twist x1.5 change, N m", "Shoulder off the human path, mm",
                    "Worst spinous tip off, mm"], rows))
    A.append("\nThe bearing loads change little across the body; the fit, the spinous sweep and the jog decide (twist_fit.py).\n")
    (PKG / "twist-fit").mkdir(parents=True, exist_ok=True)
    (PKG / "twist-fit" / "axis-derivation.md").write_text("\n".join(A) + "\n", encoding="utf-8")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--provisional", action="store_true")
    a = ap.parse_args()
    if a.provisional:
        build(provisional=True)
        print("provisional twist_design.json written")
    else:
        out, ax, geo = build()
        write_all(out, ax, geo)
        print("twist_design.json, tables, figures written")
