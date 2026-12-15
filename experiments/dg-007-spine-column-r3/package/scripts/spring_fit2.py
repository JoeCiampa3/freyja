"""dg-007 spring fit, second pass: find a posterior/anterior/side spring arrangement that FITS the real meshes and still shares the bend,
or show by numbers that none does.

Entry point: python spring_fit2.py   (writes package/data/spring_fit2.json, spring_set.json, spring_fit2_tables.md, figures/spring_fit2_*.png)
Options: --no-figures, --quick (T_full 1200 only, used by the test).

Method (every constant is in CONST below with its tag):
 F1 Geometry. Per level, round 2's levels.json frame (origin disc centre, local [ap, n, ml], ap anterior, n up, ml right). Bone near the level
    (T7..S1, discs, ribs 7..12, costal cartilage, hips, coccyx) is sampled on its surface every 1 mm and split into what moves with the
    upper vertebra (every vertebra at or above it, its ribs, the discs above it, cartilage) and what stays (the rest). Inside-ness of bone
    and skin is ray parity on a 1.5 mm grid (spring_room.parity_inside); clearance is the KD-tree distance to the surface samples, negative
    inside. A unit is a cylinder whose axis runs along the level's n axis between two eyes. Its largest radius at a position is the least
    of: bone clearance - 1 mm over standing and the four full-range poses (forward, back, side each way, V1 ranges, about the pivot moved
    per detail.json), skin clearance - 5 mm (standing skin), tendon tubes + 4 mm (round 2's rule: 3 mm keep + 1 mm), and, behind the
    lamina, the spinous tip line (gutter only).
 F2 Eye spans [design]. 'inpitch': units of neighbouring levels stack along n, separated by a 6 mm post at each vertebral body's
    mid-height. 'span': units alternate side (front: ml = +s / -s by level parity; side units: ap = +d / -d), so each reaches from the top of
    the upper body to the bottom of the lower body (3 mm margins).
 F3 Units. Each direction of a forward/back unit is one captive compression spring (die spring, or a disc stack in series/parallel) in a
    dual centring cartridge: spring F takes the flexion travel, spring E the extension travel, each held preloaded against its own washer
    (breakaway = preload). Where the two rates are within 25 % one spring in a plain centring cartridge does both. Side units are plain
    centring cartridges (symmetric). Stock choice per direction: rate within +-25 % of the requirement, preload + stroke within the maker's
    long-life deflection (die) or 0.8 x 0.75 h0 of the stack (disc, 20 % preload), the least envelope volume (OD^2 x length).
    OD = spring hole + 2 x 1.5 mm tube (+ 2 x 0.5 for discs); length = springs at preload + 3 mm piston + 2 x 3 washers + 2 x 2 caps,
    + 2 x 7 mm eyes. A unit fits when OD <= room diameter and length + extension travel <= eye span.
 F4 Sizing. Targets from springlib.target_stiffness at T_full with detail.json's moved levers (front = 0.57 x back): forward Kf, back Kb,
    side Ks (N mm/rad). Contributions: side pair 2 k_t ml^2 (side) and 2 k_t ap^2 (forward/back, the coupling); forward/back unit
    k a^2 per direction and k s^2 in side when it sits off the midline; gutter pair 2 k a^2 and 2 k ml^2. Two fixed-point passes.
    Travel per direction = 1.1 x (|a| x range + |s| x side range).
 F5 Evaluation. springlib.evaluate on the stock rates (not the requirements) with detail.json's levers and its J6 cable preload, on round
    2's share basis (the like-for-like with 5.43 deg / 16.21 mm) and on the in-vivo basis (rom.json). Pivot pressure per level =
    N_pivot / area with the areas implied by detail.json pivot_pressure_new (squeeze / pressure), against the cup allowables in
    materials.json pivot_cup_verdict.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve()
PKG = HERE.parents[1]
G = PKG.parent
REPO = G.parents[1]
sys.path.insert(0, str(HERE.parent))
import spring_room as SR  # noqa: E402
import springlib as S  # noqa: E402

sl = S.sl
LC = S.LC
DATA = PKG / "data"
FIG = PKG / "figures"
MESH = G / "inputs" / "meshes"
R2DATA = S.r2path.R2_DATA                  # round 2's pinned data, vendored under package/r2

CONST = {
    "bone_clear_mm": {"value": 1.0, "tag": "[design] brief: clear of bone and of each other by 1 mm"},
    "skin_shell_mm": {"value": 5.0, "tag": "[design] frozen inner envelope = skin offset 5 mm inward (brief)"},
    "tendon_keep_mm": {"value": 4.0, "tag": "[design] round 2 / spring_room: 3 mm tendon tube keep + 1 mm clearance"},
    "post_mm": {"value": 6.0, "tag": "[design] post at each body's mid-height between stacked units"},
    "eye_margin_mm": {"value": 3.0, "tag": "[design] eye centre this far inside the body's top / bottom in 'span' mode"},
    "eye_mm": {"value": 7.0, "tag": "[design] eye (clevis or rod end) centre beyond each end cap"},
    "tube_wall_mm": {"value": 1.5, "tag": "[design] spring_room TUBE_WALL_MM"},
    "disc_gap_mm": {"value": 0.5, "tag": "[design] spring_room DISC_TUBE_GAP_MM"},
    "washer_mm": {"value": 3.0, "tag": "[design] spring_room WASHER_MM"},
    "cap_mm": {"value": 2.0, "tag": "[design] spring_room CAP_MM"},
    "piston_mm": {"value": 3.0, "tag": "[design] centre piston of a dual cartridge"},
    "die_preload_mm": {"value": 1.0, "tag": "[design] spring_room DIE_PRELOAD_MM: captive against +-0.3 mm length tolerance"},
    "disc_preload_frac": {"value": 0.20, "tag": "SPIROL asks 15 to 20 % of max load (fetch-summary, spring_room)"},
    "disc_ns_max": {"value": 40, "tag": "[design] spring_room DISC_NS_MAX"},
    "disc_np": {"value": [1, 2, 3], "tag": "[design] spring_room DISC_NP"},
    "die_series": {"value": [1, 2], "tag": "[design] one die spring, or two in series on one rod"},
    "rate_band": {"value": 0.25, "tag": "[design] spring_room RATE_BAND, the ticket's 25 % share band"},
    "travel_margin": {"value": 0.10, "tag": "springlib CONST travel_margin [design]"},
    "ball_end_swing_deg": {"value": 3.0, "tag": "[design] spring_room: a plain eye on a pin takes about +-3 deg"},
    "grid_mm": {"value": 1.5, "tag": "[design] inside/outside parity grid step; clearance itself from 1 mm surface samples"},
    "sample_mm": {"value": 1.5, "tag": "[design] surface sample spacing"},
    "sample_allow_mm": {"value": 0.75, "tag": "[design] taken off every clearance: a surface point can lie up to about half a sample step from "
                                             "the nearest sample, so the sampled distance can read high by that much"},
    "arm_b_mm": {"value": 12.0, "tag": "[design] width of a milled aluminium outrigger arm"},
    "arm_root_ap_mm": {"value": "anterior rim of the level (levels.json local.anterior_rim_ap_mm)", "tag": "[design] arm root on the end plate's front edge"},
    "front_ap_mm": {"value": [22.0, 112.0, 3.0], "tag": "[design] front search, ap from, to, step"},
    "front_s_mm": {"value": [8.0, 11.0, 14.0], "tag": "[design] alternating front units' |ml| offsets"},
    "side_ap_mm": {"value": [-8.0, 8.0, 4.0], "tag": "[design] side unit search around the pivot's frontal plane (ap 0)"},
    "side_ml_mm": {"value": [14.0, 62.0, 3.0], "tag": "[design] side unit search, |ml|"},
    "side_stagger_mm": {"value": [5.0, 14.0, 3.0], "tag": "[design] staggered side units' |ap|"},
    "unit_density_note": {"value": "mass estimate: aluminium tube, caps, washers and piston (2.7 g/cm3, materials.json) + spring steel 7.85 g/cm3 "
                                   "[unsourced] over 40 % of the spring annulus envelope [design estimate] + a 6 mm steel rod; arms 2.7 g/cm3",
                          "tag": "estimate"},
    "steel_density_g_cm3": {"value": 7.85, "tag": "unsourced (recalled)"},
    "fill_fraction_spring": {"value": 0.40, "tag": "[design estimate] steel fraction of a coil spring's annulus envelope"},
    "petg_short_mpa": {"value": 13.33, "tag": "round 2 C17 PETG short-term gate (22.5 / ... ) as used in detail.json mouth bearing; across layers"},
    "rod_materials": {"value": {
        "gfrp_pultruded": {"e_mpa": 40000.0, "static_strain": 0.015, "fatigue_strain_amplitude": 0.005},
        "cfrp_pultruded": {"e_mpa": 120000.0, "static_strain": 0.010, "fatigue_strain_amplitude": 0.004},
        "spring_steel": {"e_mpa": 206000.0, "static_strain": 0.006, "fatigue_strain_amplitude": 0.0025},
        "nitinol_superelastic": {"e_mpa": 60000.0, "static_strain": 0.010, "fatigue_strain_amplitude": 0.004}},
        "tag": "unsourced (recalled): pultruded GFRP rod E about 40 GPa, static about 1.5 %, 10^7 amplitude about 0.5 %; CFRP rod about 120 GPa, "
               "1.0 % / 0.4 %; spring steel as springlib CONST; superelastic NiTi austenite E 40 to 75 GPa (60 taken), linear only to about "
               "1 % (the stress plateau starts there; beyond it the rod is a hysteretic, non-linear spring, so 1 % is taken as its limit), high-cycle strain amplitude about 0.4 % (recalled, the fatigue literature scatters widely)"},
    "rod_min_d_mm": {"value": 1.0, "tag": "[design] thinnest rod considered"},
    "rod_packing": {"value": 0.8, "tag": "[design] bundle area / sum of rod areas (round rods in a guide)"},
}
T_SWEEP = [600.0, 900.0, 1200.0, 1600.0]
VORD = ["T7", "T8", "T9", "T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5", "S1"]
ORDN = {"seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12}
FOCUS = ["T10/11", "L1/2", "L4/5"]
DUB = 25.0      # mm: clearances are capped here (the largest unit OD considered is 35.5 mm); speeds the KD queries


def cv(k):
    return CONST[k]["value"]


def r4(x):
    return SR.r4(x)


# ======================================================================================================== inputs

def load_inputs():
    raw = {l["level"]: l for l in sl.load_json(R2DATA / "levels.json")["levels"]}
    chord = {r["level"]: r for r in sl.load_json(R2DATA / "levels.json")["column"]["chord_path"]["levels"]}
    det = json.loads((DATA / "detail.json").read_text(encoding="utf-8"))
    names = [x["level"] for x in LC.lvls_()]
    shift = {pl["level"]: float(pl["chosen"]["ap_mm"]) for pl in det["pivot_fit"]["levels"]}
    rp = {pl["level"]: float(pl["chosen"]["r_p_mm"]) for pl in det["pivot_fit"]["levels"]}
    lay = det["levers"]["layout"]
    pp = det["pivot_pressure_new"]
    nst, npk = pp["squeeze_n"]
    areas = {nm: (nst / pp["levels"][nm]["standing_mpa"], npk / pp["levels"][nm]["peak_mpa"]) for nm in names}
    tendons = {}
    for row in det["routing"]["rows"]:
        tendons[row["level"]] = {k: v["ap_ml_mm"] for k, v in row["tendons"].items()}
    pre = det["headline"]["new_rule_j6"]["preload"] if "preload" in det["headline"]["new_rule_j6"] else None
    cat = sl.load_json(DATA / "spring_catalogue.json")
    mat = json.loads((DATA / "materials.json").read_text(encoding="utf-8"))
    return {"raw": raw, "chord": chord, "names": names, "shift": shift, "r_p": rp, "levers_back": [float(x) for x in lay["back"]],
            "levers_front": [float(x) for x in lay["front"]], "areas": areas, "tendons": tendons, "preload_j6": pre, "cat": cat, "mat": mat,
            "detail_windows": [w["back_window_mm"] for w in det["levers"]["allowance_on_boss_surface"]["windows"]],
            "detail_window_rho": [w for w in det["levers"].get("layout", {}).get("rows", [])]}


def harmonia():
    """Usable litres and fill range per segment from bodyplan/STATUS.md (generated, read only)."""
    out = {}
    p = REPO / "bodyplan" / "STATUS.md"
    for line in p.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[0].split(" (")[0] in ("abdomen", "pelvis", "thorax"):
            try:
                use = float(cells[1])
            except ValueError:
                continue
            lo, hi = [float(x.strip(" %")) for x in cells[2].split(" to ")]
            out[cells[0].split(" (")[0]] = {"usable_l": use, "fill_pct_least": lo, "fill_pct_most": hi}
    return out


# ======================================================================================================== geometry (F1)

def owner_of(name):
    """Vertebra key an object moves with."""
    for k, (_, obj) in SR.LEVEL_BONES.items():
        if obj == name:
            return k
    if name.endswith("_rib"):
        n = ORDN.get(name.split("_")[1])
        return f"T{n}" if n else None
    if "costal_cartilage" in name:
        return "T7"
    if name.endswith("_intervertebral_disc"):
        lo = name.split("_")[0].split("-")[1]
        return lo if lo in VORD else None
    if "hip_bone" in name or "coccyx" in name:
        return "S1"
    return None


def load_bone_samples():
    files = {fn: SR.read_obj(MESH / fn) for fn in ("freyja-ribcage-spine.obj", "freyja-skeleton-lumbar.obj", "freyja-skeleton-pelvis.obj",
                                                    "freyja-ribcage-ribs.obj", "freyja-ribcage-cartilage.obj", "freyja-skeleton-discs.obj",
                                                    SR.SKIN)}
    objs = []
    for fn, d in files.items():
        if fn == SR.SKIN:
            continue
        for name, (v, f) in d.items():
            own = owner_of(name)
            if own is None:
                continue
            objs.append({"name": name, "owner": own, "v": v, "f": f, "s": SR.sample_surface(v, f, cv("sample_mm")),
                         "vert": name in {o for _, o in SR.LEVEL_BONES.values()}})
    sv, sf = files[SR.SKIN]["mesh"]
    skin = {"v": sv, "f": sf, "s": SR.sample_surface(sv, sf, cv("sample_mm"))}
    return objs, skin


class Box:
    """A coarse parity grid in level-local coordinates (spring_room.parity_inside reads GRID_D / GRID_N from its module)."""

    def __init__(self, step):
        self.step = step
        self.ap = np.arange(-110.0, 160.0 + 1e-9, step)
        self.n = np.arange(-90.0, 90.0 + 1e-9, step)
        self.ml = np.arange(-95.0, 95.0 + 1e-9, step)
        self.shape = (len(self.ap), len(self.n), len(self.ml))

    def inside(self, v, f):
        old = (SR.GRID_D, SR.GRID_N)
        SR.GRID_D, SR.GRID_N = self.step, self.step
        try:
            m, _ = SR.parity_inside(self, v, f)
        finally:
            SR.GRID_D, SR.GRID_N = old   # leave spring_room's module state as found
        return m

    def lookup(self, mask, p):
        i = np.rint((p[:, 0] - self.ap[0]) / self.step).astype(int)
        k = np.rint((p[:, 1] - self.n[0]) / self.step).astype(int)
        j = np.rint((p[:, 2] - self.ml[0]) / self.step).astype(int)
        ok = (i >= 0) & (i < self.shape[0]) & (k >= 0) & (k < self.shape[1]) & (j >= 0) & (j < self.shape[2])
        out = np.zeros(len(p), bool)
        out[ok] = mask[i[ok], k[ok], j[ok]]
        return out


def rot(p, ang, pivot, axis):
    """Rotate points (m,3) local about the pivot: axis 'fe' (+ = flexion, upper part forward) or 'lb' (+ = to the right)."""
    q = p - pivot
    c, s = math.cos(ang), math.sin(ang)
    out = q.copy()
    if axis == "fe":
        out[:, 0] = q[:, 0] * c + q[:, 1] * s
        out[:, 1] = -q[:, 0] * s + q[:, 1] * c
    else:
        out[:, 2] = q[:, 2] * c + q[:, 1] * s
        out[:, 1] = -q[:, 2] * s + q[:, 1] * c
    return out + pivot


class Geo:
    def __init__(self, name, inp, objs, skin, lv_sl):
        raw = inp["raw"][name]
        self.name = name
        self.origin, self.R = SR.frame_of(raw)
        self.up, self.lo = raw["upper"], ("S1" if name == "L5/S1" else raw["lower"])
        self.shift = inp["shift"][name]
        self.pivot = np.array([self.shift, 0.0, 0.0])
        self.rng = {"flex": math.radians(lv_sl["flex_deg"]), "ext": math.radians(lv_sl["ext_deg"]), "lb": math.radians(lv_sl["lb_deg"])}
        self.loc = raw["local"]
        self.box = Box(cv("grid_mm"))
        lo_b = np.array([self.box.ap[0], self.box.n[0], self.box.ml[0]]) - 5
        hi_b = np.array([self.box.ap[-1], self.box.n[-1], self.box.ml[-1]]) + 5
        iu = VORD.index(self.up)
        P = {True: [], False: []}
        Own = {True: [], False: []}
        self.mask = {True: np.zeros(self.box.shape, bool), False: np.zeros(self.box.shape, bool)}
        for o in objs:
            sl_ = SR.to_local(o["s"], self.origin, self.R)
            keep = np.all((sl_ >= lo_b) & (sl_ <= hi_b), axis=1)
            if not keep.any():
                continue
            mv = VORD.index(o["owner"]) <= iu
            P[mv].append(sl_[keep])
            Own[mv] += [o["owner"] if o["vert"] else "-" + o["owner"]] * int(keep.sum())
            self.mask[mv] |= self.box.inside(SR.to_local(o["v"], self.origin, self.R), o["f"])
        self.pts = {k: np.concatenate(P[k]) for k in P}
        self.own = {k: np.array(Own[k]) for k in Own}
        self.tree = {k: cKDTree(self.pts[k]) for k in self.pts}
        ss = SR.to_local(skin["s"], self.origin, self.R)
        keep = np.all((ss >= lo_b - 20) & (ss <= hi_b + 20), axis=1)
        self.skin_pts = ss[keep]
        self.skin_tree = cKDTree(self.skin_pts)
        self.skin_mask = self.box.inside(SR.to_local(skin["v"], self.origin, self.R), skin["f"])
        # body heights (front half of each body, |ml| < 15)
        allp = np.concatenate([self.pts[True], self.pts[False]])
        allo = np.concatenate([self.own[True], self.own[False]])

        def body(key, nlo=-1e9):
            s_ = allp[(allo == key) & (allp[:, 0] > 2.0) & (np.abs(allp[:, 2]) < 15.0) & (allp[:, 1] > nlo)]
            return float(np.percentile(s_[:, 1], 98)), float(np.percentile(s_[:, 1], 2))
        self.u_top, self.u_bot = body(self.up)
        if self.lo == "S1":
            self.l_top, self.l_bot = body("S1", nlo=-40.0)
        else:
            self.l_top, self.l_bot = body(self.lo)
        self.rim = float(self.loc["anterior_rim_ap_mm"])
        self.tendons = inp["tendons"][name]
        tips = self.loc["spinous"].get("tip_local_mesh") or {}
        self.tip_up = tips.get("upper")
        self.tip_lo = tips.get("lower")
        if self.tip_lo is None:
            sac = allp[(allo == "S1") & (np.abs(allp[:, 2]) <= 5) & (allp[:, 1] < -5) & (allp[:, 1] > -45)]
            self.tip_lo = sac[np.argmin(sac[:, 0])].tolist()
        tr = self.loc["transverse"]
        rows = [tr[k][s] for k in ("upper", "lower") if tr.get(k) for s in ("left", "right")]
        self.tr_ap = float(np.mean([r["ap_mm"] for r in rows]))
        self.tr_ml = float(np.mean([abs(r["ml_mm"]) for r in rows]))
        self.tr_max = float(max(abs(r["ml_mm"]) for r in rows))
        self.lamina = float(lv_sl["lamina_back_ap"]) if lv_sl.get("lamina_back_ap") is not None else -30.0

    # ---- spans (F2)
    def span(self, mode):
        if mode == "inpitch":
            hi = 0.5 * (self.u_top + self.u_bot) - 0.5 * cv("post_mm")
            lo = 0.5 * (self.l_top + self.l_bot) + 0.5 * cv("post_mm")
        else:
            hi = self.u_top - cv("eye_margin_mm")
            lo = self.l_bot + cv("eye_margin_mm")
        return lo, hi

    def tip_ap(self, n):
        (a1, n1), (a2, n2) = (self.tip_up[0], self.tip_up[1]), (self.tip_lo[0], self.tip_lo[1])
        return a1 + (a2 - a1) * (np.asarray(n) - n1) / (n2 - n1)

    def poses(self):
        return [("stand", "fe", 0.0), ("flex", "fe", self.rng["flex"]), ("ext", "fe", -self.rng["ext"]),
                ("side+", "lb", self.rng["lb"]), ("side-", "lb", -self.rng["lb"])]

    def signed_bone(self, p, moving):
        d, _ = self.tree[moving].query(p, distance_upper_bound=DUB)
        d = np.minimum(d, DUB)
        ins = self.box.lookup(self.mask[moving], p)
        return np.where(ins, -d, d) - cv("sample_allow_mm")

    def room(self, ap, ml, n_lo, n_hi, tendons=True, tip=False, exclude_tendons=()):
        """Largest radius (mm) of a cylinder per position (arrays ap, ml) with its axis along n from n_lo to n_hi; and the axis swing
        (deg) and the limiting constraint. Vectorised over positions."""
        ap = np.atleast_1d(np.asarray(ap, float))
        ml = np.atleast_1d(np.asarray(ml, float))
        P = len(ap)
        ns = np.linspace(n_lo, n_hi, max(int(math.ceil((n_hi - n_lo) / 1.0)) + 1, 2))
        K = len(ns)
        lo_eye = np.stack([ap, np.full(P, n_lo), ml], 1)
        hi_eye = np.stack([ap, np.full(P, n_hi), ml], 1)
        t = (ns - n_lo) / (n_hi - n_lo)
        rb = np.full(P, np.inf)
        swing = np.zeros(P)
        ax0 = (hi_eye - lo_eye) / np.linalg.norm(hi_eye - lo_eye, axis=1)[:, None]
        for _, axis, ang in self.poses():
            he = rot(hi_eye, ang, self.pivot, axis) if ang else hi_eye
            pts = lo_eye[:, None, :] + t[None, :, None] * (he - lo_eye)[:, None, :]
            flat = pts.reshape(-1, 3)
            dfix = self.signed_bone(flat, False).reshape(P, K)
            back = rot(flat, -ang, self.pivot, axis) if ang else flat
            dmov = self.signed_bone(back, True).reshape(P, K)
            rb = np.minimum(rb, np.minimum(dfix.min(1), dmov.min(1)) - cv("bone_clear_mm"))
            ax = (he - lo_eye) / np.linalg.norm(he - lo_eye, axis=1)[:, None]
            swing = np.maximum(swing, np.degrees(np.arccos(np.clip(np.sum(ax * ax0, 1), -1, 1))))
        flat = (lo_eye[:, None, :] + t[None, :, None] * (hi_eye - lo_eye)[:, None, :]).reshape(-1, 3)
        ds, _ = self.skin_tree.query(flat, distance_upper_bound=DUB)
        ds = np.minimum(ds, DUB)
        ins = self.box.lookup(self.skin_mask, flat)
        rs = (np.where(ins, ds, -ds).reshape(P, K).min(1)) - cv("sample_allow_mm") - cv("skin_shell_mm")
        rt = np.full(P, np.inf)
        if tendons:
            for key, (ta, tm) in self.tendons.items():
                if key.split("_")[0] in exclude_tendons:
                    continue
                rt = np.minimum(rt, np.hypot(ap - ta, ml - tm) - cv("tendon_keep_mm"))
        re = np.full(P, np.inf)
        if tip:
            re = ap - np.max(self.tip_ap(ns))      # back face ap - r must not pass the tip line (more negative = prouder)
            re = ap[:, None] - self.tip_ap(ns)[None, :]
            re = re.min(1)
        r = np.minimum(np.minimum(rb, rs), np.minimum(rt, re))
        lim = np.array(["bone", "skin", "tendon", "tip_line"])[np.argmin(np.stack([rb, rs, rt, re]), 0)]
        return {"r": r, "rb": rb, "rs": rs, "rt": rt, "re": re, "limit": lim, "swing_deg": swing, "n_lo": n_lo, "n_hi": n_hi,
                "span_mm": n_hi - n_lo}

    def skin_front_ap(self, n, ml):
        """Front skin ap (local) along +ap from the disc centre at (n, ml): first grid node outside the skin."""
        j = int(np.rint((ml - self.box.ml[0]) / self.box.step))
        k = int(np.rint((n - self.box.n[0]) / self.box.step))
        col = self.skin_mask[:, k, j]
        i0 = int(np.rint((0.0 - self.box.ap[0]) / self.box.step))
        out = np.where(~col[i0:])[0]
        return float(self.box.ap[i0 + out[0]]) if len(out) else None


# ======================================================================================================== site surveys (F1, F2)

def arange3(v):
    a, b, s = v
    return np.arange(a, b + 1e-9, s)


def survey(geo, idx):
    """Room at every candidate position of every site at one level (positions with r > 0 kept)."""
    par = 1.0 if idx % 2 == 0 else -1.0
    out = []

    def add(site, mode, ap, ml, rr, pair, **kw):
        for k in range(len(ap)):
            r = float(rr["r"][k])
            if not math.isfinite(r) or r <= 0.5:
                continue
            out.append(dict(site=site, mode=mode, ap=float(ap[k]), ml=float(ml[k]), r=r, limit=str(rr["limit"][k]),
                            swing_deg=float(rr["swing_deg"][k]), n_lo=rr["n_lo"], n_hi=rr["n_hi"], span_mm=rr["span_mm"], pair=pair,
                            fe_lever_mm=float(geo.shift - ap[k]), lat_lever_mm=float(abs(ml[k])), **kw))
    # a. front outrigger (one unit; stacked on the midline, or alternating side by level parity)
    aps = arange3(cv("front_ap_mm"))
    lo, hi = geo.span("inpitch")
    add("front", "inpitch", aps, np.zeros_like(aps), geo.room(aps, np.zeros_like(aps), lo, hi), False)
    lo, hi = geo.span("span")
    for s in cv("front_s_mm"):
        ml = np.full_like(aps, par * s)
        add("front", f"span_s{s:g}", aps, ml, geo.room(aps, ml, lo, hi), False)
    # b. side units on the pivot's frontal plane (a pair, left and right)
    A, M = np.meshgrid(arange3(cv("side_ap_mm")), arange3(cv("side_ml_mm")), indexing="ij")
    A, M = A.ravel(), M.ravel()
    lo, hi = geo.span("inpitch")
    rr = _pair(geo, A, M, lo, hi)
    add("side0", "inpitch", A, M, rr, True)
    A2, M2 = np.meshgrid(par * arange3(cv("side_stagger_mm")), arange3(cv("side_ml_mm")), indexing="ij")
    A2, M2 = A2.ravel(), M2.ravel()
    lo, hi = geo.span("span")
    add("side0", "span", A2, M2, _pair(geo, A2, M2, lo, hi), True)
    # c. gutter pair behind the lamina (with round 2's back tendons in place, and with them moved out)
    tip_min = min(geo.tip_up[0], geo.tip_lo[0])
    A3, M3 = np.meshgrid(np.arange(tip_min - 10.0, geo.tr_ap + 1e-9, 2.0), np.arange(4.0, 0.75 * geo.tr_ml + 1e-9, 2.0), indexing="ij")
    A3, M3 = A3.ravel(), M3.ravel()
    lo, hi = geo.span("inpitch")
    add("gutter", "inpitch", A3, M3, _pair(geo, A3, M3, lo, hi, tip=True), True)
    add("gutter_no_back_tendon", "inpitch", A3, M3, _pair(geo, A3, M3, lo, hi, tip=True, exclude=("back",)), True)
    # transverse pair (round 2 / first pass side site, 25 to 35 mm behind the pivot)
    A4, M4 = np.meshgrid(np.arange(geo.tr_ap - 15.0, geo.tr_ap + 10.0 + 1e-9, 3.0),
                         np.arange(0.75 * geo.tr_ml, geo.tr_max + 8.0 + 1e-9, 3.0), indexing="ij")
    A4, M4 = A4.ravel(), M4.ravel()
    add("transverse", "inpitch", A4, M4, _pair(geo, A4, M4, lo, hi), True)
    return out


def _pair(geo, ap, ml, lo, hi, tip=False, exclude=()):
    a = geo.room(ap, ml, lo, hi, tip=tip, exclude_tendons=exclude)
    b = geo.room(ap, -ml, lo, hi, tip=tip, exclude_tendons=exclude)
    w = b["r"] < a["r"]
    out = {k: (np.where(w, b[k], a[k]) if isinstance(a[k], np.ndarray) else a[k]) for k in a}
    out["swing_deg"] = np.maximum(a["swing_deg"], b["swing_deg"])
    return out


# ======================================================================================================== stock elements (F3)

def elements(cat):
    """Every one-way captive spring element the catalogue allows: die springs single or two in series, disc stacks ns x np."""
    rows = cat["rows"]
    E = []
    tw, gap = cv("tube_wall_mm"), cv("disc_gap_mm")
    for ri, r in enumerate(rows):
        if r["type"] == "die":
            for ns in cv("die_series"):
                pre = cv("die_preload_mm")
                k = r["rate_n_mm"] / ns
                vol = math.pi / 4 * (r["od_mm"] ** 2 - r["id_mm"] ** 2) * r["free_len_mm"] * ns
                E.append(dict(row=ri, kind="die", ns=ns, np=1, rate=k, usable=ns * r["life_defl_mm"] - pre, pre_defl=pre, pre_force=k * pre,
                              len=ns * r["free_len_mm"] - pre, od=r["od_mm"] + 2 * tw, life_chart_valid=None,
                              mass_g=vol * cv("fill_fraction_spring") * cv("steel_density_g_cm3") / 1000.0, count=ns,
                              life_defl=ns * r["life_defl_mm"]))
        else:
            s1 = r["max_defl_mm"]
            for npar in cv("disc_np"):
                for ns in range(1, cv("disc_ns_max") + 1):
                    k = npar * r["rate_n_mm"] / ns
                    pd = cv("disc_preload_frac") * ns * s1
                    vol = math.pi / 4 * (r["od_mm"] ** 2 - r["id_mm"] ** 2) * r["t_mm"] * ns * npar
                    E.append(dict(row=ri, kind="disc", ns=ns, np=npar, rate=k, usable=ns * s1 * (1 - cv("disc_preload_frac")), pre_defl=pd,
                                  pre_force=k * pd, len=ns * (r["free_len_mm"] + (npar - 1) * r["t_mm"]) - pd, od=r["od_mm"] + 2 * (gap + tw),
                                  life_chart_valid=bool(ns <= 10 and npar <= 2), mass_g=vol * cv("steel_density_g_cm3") / 1000.0,
                                  count=ns * npar, life_defl=ns * s1))
    arr = {k: np.array([e[k] for e in E], dtype=float) for k in ("rate", "usable", "pre_force", "len", "od", "mass_g")}
    return E, arr


def pick(arr, k_req, s_req, od_max, len_max=np.inf):
    """Best element for one direction: rate within the band, stroke within its long-life deflection, OD within the room; least
    breakaway force first (sharing), then least length. Returns index or None."""
    if k_req <= 0:
        return None
    m = (np.abs(arr["rate"] / k_req - 1.0) <= cv("rate_band")) & (arr["usable"] >= s_req) & (arr["od"] <= od_max) & (arr["len"] <= len_max)
    if not m.any():
        return None
    idx = np.where(m)[0]
    key = np.round(arr["pre_force"][idx] / 25.0) * 1e4 + arr["len"][idx]   # 25 N bands of preload, then length
    return int(idx[np.argmin(key)])


def unit_for(arr, kf, sf, ke, se, od_max, body_max):
    """A two-way unit: (a) plain centring cartridge (one spring both ways) if one rate serves both within the band, else (b) dual
    centring cartridge (spring F for one direction, spring E for the other). Lengths per F3."""
    fixed1 = 2 * cv("washer_mm") + 2 * cv("cap_mm")
    best = None
    if kf > 0 and ke > 0 and abs(kf / ke - 1) <= cv("rate_band"):
        km = 0.5 * (kf + ke)
        i = pick(arr, km, max(sf, se), od_max, body_max - fixed1)
        if i is not None and abs(arr["rate"][i] / kf - 1) <= cv("rate_band") and abs(arr["rate"][i] / ke - 1) <= cv("rate_band"):
            best = {"unit": "centring_cartridge", "F": i, "E": i, "body": arr["len"][i] + fixed1, "od": arr["od"][i]}
    if best is None:
        fixed2 = fixed1 + cv("piston_mm")
        i = pick(arr, kf, sf, od_max, body_max - fixed2)
        if i is None:
            return None
        j = pick(arr, ke, se, od_max, body_max - fixed2 - arr["len"][i])
        if j is None:
            return None
        best = {"unit": "dual_centring_cartridge", "F": i, "E": j, "body": arr["len"][i] + arr["len"][j] + fixed2,
                "od": max(arr["od"][i], arr["od"][j])}
    best["len"] = best["body"] + 2 * cv("eye_mm")
    best["rate_F"] = float(arr["rate"][best["F"]])
    best["rate_E"] = float(arr["rate"][best["E"]])
    best["F0"] = float(min(arr["pre_force"][best["F"]], arr["pre_force"][best["E"]]))
    return best


# ======================================================================================================== sizing and choice per level (F4)

FE_PREF = {"best_fit": ["gutter", "front"], "front_all": ["front"], "gutter_only": ["gutter"]}
LB_PREF = ["side0", "transverse"]
FLOOR = 0.10    # [design] a direction's requirement is floored at 10 % of its target so every unit stays two-way


def lb_requirement(pos, Ks, lat_from_fe, th):
    m = pos["lat_lever_mm"]
    k = max(Ks - lat_from_fe, FLOOR * Ks) / (2 * m * m)
    s = (1 + cv("travel_margin")) * (m * th["lb"] + abs(pos["fe_lever_mm"]) * max(th["flex"], th["ext"]))
    return k, s


def fe_requirement(pos, Kf, Kb, cpl, th):
    a = abs(pos["fe_lever_mm"])
    npair = 2.0 if pos["pair"] else 1.0
    s_off = pos["lat_lever_mm"] if not pos["pair"] else 0.0
    kF = max(Kf - cpl, FLOOR * Kf) / (npair * a * a)
    kE = max(Kb - cpl, FLOOR * Kb) / (npair * a * a)
    m = 1 + cv("travel_margin")
    lat = pos["lat_lever_mm"] if pos["pair"] else s_off
    sF = m * (a * th["flex"] + lat * th["lb"])
    sE = m * (a * th["ext"] + lat * th["lb"])
    return kF, sF, kE, sE


def od_cap(p):
    """Room diameter, and for alternating ('span') units the neighbour rule [design]: a unit at |ml| = s (front) or |ap| = d (side) clears the
    mirrored column of the next level only if OD <= 2 s - 1 (2 d - 1), both obeying it."""
    cap = 2 * p["r"]
    if p["mode"].startswith("span"):
        off = abs(p["ml"]) if p["site"] == "front" else abs(p["ap"] - 0.0)
        cap = min(cap, 2 * off - cv("bone_clear_mm"))
    return cap


def best_unit(arr, cands, req_fn):
    """Over candidate positions: the unit that fits with the least envelope volume (OD^2 x length) [design]."""
    best = None
    for p in cands:
        kF, sF, kE, sE = req_fn(p)
        body_max = p["span_mm"] - 2 * cv("eye_mm") - max(sF, sE)
        if body_max <= 0:
            continue
        u = unit_for(arr, kF, sF, kE, sE, od_cap(p), body_max)
        if u is None:
            continue
        vol = u["od"] ** 2 * u["len"] * (2 if p["pair"] else 1)
        if best is None or vol < best[0] - 1e-9:
            best = (vol, p, u, (kF, sF, kE, sE))
    return best


def fit_level(name, pos, T, targets, th, arr, fe_pref):
    """Choose the lb pair and the forward/back unit at one level and T_full (two fixed-point passes on the coupling)."""
    Kf, Kb, Ks = targets
    res = {"level": name, "fits": False, "fe": None, "lb": None, "misses": {}}
    lat_fe = 0.0
    cpl = 0.0
    lb = fe = None
    for _ in range(2):
        lb = None
        for site in LB_PREF:
            c = [p for p in pos if p["site"] == site]
            b = best_unit(arr, c, lambda p: (lambda k, s: (k, s, k, s))(*lb_requirement(p, Ks, lat_fe, th)))
            if b:
                lb = (site,) + b
                break
        kt = lb[3]["rate_F"] if lb else 0.0
        cpl = 2 * kt * (lb[2]["fe_lever_mm"] ** 2) if lb else 0.0
        fe = None
        for site in fe_pref:
            c = [p for p in pos if p["site"] == site]
            b = best_unit(arr, c, lambda p: fe_requirement(p, Kf, Kb, cpl, th))
            if b:
                fe = (site,) + b
                break
        if fe:
            p, u = fe[2], fe[3]
            km = 0.5 * (u["rate_F"] + u["rate_E"])
            lat_fe = (2 * km * p["lat_lever_mm"] ** 2) if p["pair"] else km * p["lat_lever_mm"] ** 2
    for key, got, sites in (("fe", fe, fe_pref), ("lb", lb, LB_PREF)):
        if got is None:
            res["misses"][key] = miss_report(pos, sites, arr, Kf, Kb, Ks, cpl, lat_fe, th, key)
    res["fe"], res["lb"] = fe, lb
    res["fits"] = fe is not None and lb is not None
    res["coupling_fe_from_lb_nmm_rad"] = cpl
    res["lat_from_fe_nmm_rad"] = lat_fe
    return res


def miss_report(pos, sites, arr, Kf, Kb, Ks, cpl, lat_fe, th, key):
    """For a level / axis that does not fit: per site, the largest room diameter and the shortfall of the smallest stock unit that meets
    rate and life (OD short by, length over by)."""
    out = {}
    for site in sites:
        c = [p for p in pos if p["site"] == site]
        if not c:
            out[site] = {"positions": 0}
            continue
        best = None
        for p in c:
            if key == "lb":
                k, s = lb_requirement(p, Ks, lat_fe, th)
                kF, sF, kE, sE = k, s, k, s
            else:
                kF, sF, kE, sE = fe_requirement(p, Kf, Kb, cpl, th)
            u = unit_for(arr, kF, sF, kE, sE, 1e9, 1e9)
            if u is None:
                continue
            od_short = max(0.0, u["od"] - od_cap(p))
            len_over = max(0.0, u["len"] + max(sF, sE) - p["span_mm"])
            score = od_short + len_over
            if best is None or score < best["score"]:
                best = {"score": score, "od_short_mm": od_short, "len_over_mm": len_over, "unit_od_mm": u["od"], "unit_len_mm": u["len"],
                        "room_d_mm": od_cap(p), "span_mm": p["span_mm"], "ap": p["ap"], "ml": p["ml"], "mode": p["mode"], "limit": p["limit"],
                        "rate_req_n_mm": [kF, kE], "stroke_mm": [sF, sE]}
        out[site] = best or {"none_meets_rate_and_life": True}
        out[site]["largest_room_d_mm"] = 2 * max(p["r"] for p in c)
    return out


# ======================================================================================================== spring set for springlib

def unit_dicts(name, fit, arr, E, cat):
    """springlib generic units and the contract rows for one level."""
    units, rows = [], {}
    for key in ("fe", "lb"):
        got = fit[key]
        if got is None:
            continue
        site, _, p, u, req = got
        kF, sF, kE, sE = req
        sides = [1.0, -1.0] if p["pair"] else [1.0 if p["ml"] >= 0 else -1.0]
        for sg in sides:
            if key == "fe" and site == "front":
                d = {"tag": f"{site}", "fe_lever_mm": p["fe_lever_mm"], "lat_lever_mm": p["ml"], "k_n_mm": u["rate_E"], "k_neg_n_mm": u["rate_F"],
                     "travel_pos_mm": sE, "travel_neg_mm": sF}
            elif key == "fe":
                d = {"tag": f"{site} {'right' if sg > 0 else 'left'}", "fe_lever_mm": p["fe_lever_mm"], "lat_lever_mm": sg * p["lat_lever_mm"],
                     "k_n_mm": u["rate_F"], "k_neg_n_mm": u["rate_E"], "travel_pos_mm": sF, "travel_neg_mm": sE}
            else:
                d = {"tag": f"{site} {'right' if sg > 0 else 'left'}", "fe_lever_mm": p["fe_lever_mm"], "lat_lever_mm": sg * p["lat_lever_mm"],
                     "k_n_mm": u["rate_F"], "k_neg_n_mm": u["rate_F"], "travel_pos_mm": sF, "travel_neg_mm": sF}
            d["preload_n"] = u["F0"]
            units.append(d)
        eF, eE = E[u["F"]], E[u["E"]]

        def part(e):
            r = cat["rows"][e["row"]]
            stack = f"{e['ns']} in series" if e["kind"] == "die" else f"{e['ns']}s x {e['np']}p"
            return {"supplier": r["supplier"], "part_no": r["part_no"], "count": int(e["count"]), "arrangement": stack, "tag": r["tag"],
                    "rate_n_mm": e["rate"], "life_defl_mm": e["life_defl"], "od_mm": r["od_mm"], "free_len_mm": r["free_len_mm"],
                    "life_chart_valid": e["life_chart_valid"], "life_note": r.get("life_note"), "price": r.get("price")}
        a = abs(p["fe_lever_mm"]) if key == "fe" else p["lat_lever_mm"]
        npair = 2 if p["pair"] else 1
        rows[key] = {"site": site, "mode": p["mode"], "lever_mm": a, "ap_mm": p["ap"], "ml_mm": p["ml"], "pair": p["pair"], "unit": u["unit"],
                     "part": part(eF) if u["F"] == u["E"] else {"flex_or_one_way": part(eF), "ext_or_other_way": part(eE)},
                     "rate_n_mm": u["rate_F"] if u["F"] == u["E"] else [u["rate_F"], u["rate_E"]],
                     "rate_flex_n_mm": u["rate_F"], "rate_ext_n_mm": u["rate_E"],
                     "rate_req_n_mm": [kF, kE], "preload_n": u["F0"], "travel_flex_mm": sF, "travel_ext_mm": sE,
                     "force_full_flex_n": u["F0"] + u["rate_F"] * sF / (1 + cv("travel_margin")),
                     "force_full_ext_n": u["F0"] + u["rate_E"] * sE / (1 + cv("travel_margin")),
                     "unit_od_mm": u["od"], "unit_len_mm": u["len"], "room_d_mm": 2 * p["r"], "span_mm": p["span_mm"], "limit": p["limit"],
                     "n_lo": p["n_lo"], "n_hi": p["n_hi"], "axis_swing_deg": p["swing_deg"],
                     "eye_lo": 0.5 * (p["n_lo"] + p["n_hi"]) - 0.5 * u["len"], "eye_hi": 0.5 * (p["n_lo"] + p["n_hi"]) + 0.5 * u["len"],
                     "ball_ends": bool(p["swing_deg"] > cv("ball_end_swing_deg")), "count": npair,
                     "k_rot_flex_nm_per_deg": npair * u["rate_F"] * a * a * S.RAD / 1000.0,
                     "k_rot_ext_nm_per_deg": npair * u["rate_E"] * a * a * S.RAD / 1000.0,
                     "spring_mass_g": float(arr["mass_g"][u["F"]] + (arr["mass_g"][u["E"]] if u["E"] != u["F"] else 0.0)) * npair}
    return units, rows


# ======================================================================================================== sets, evaluation

def side_levers(levers_back):
    b, f, s = S.tendon_levers({"levers_back_mm": list(levers_back)})
    return b, f, s


def ranges(sh):
    return [{"flex": math.radians(sh["ranges_deg"]["flex"][i]), "ext": math.radians(sh["ranges_deg"]["ext"][i]),
             "lb": math.radians(sh["ranges_deg"]["lb"][i])} for i in range(len(sh["levels"]))]


def build_set(T, sh, levers_back, surveys, arr, E, cat, fe_pref, preload):
    lv = side_levers(levers_back)
    Kf, Kb, Ks = S.target_stiffness(T, sh, lv)
    th = ranges(sh)
    ss = {"levels": {}, "levers_back_mm": list(levers_back), "cable_preload_n": dict(preload)}
    rows, fits = {}, {}
    for i, name in enumerate(sh["levels"]):
        f = fit_level(name, surveys[name], T, (Kf[i], Kb[i], Ks[i]), th[i], arr, fe_pref)
        units, r = unit_dicts(name, f, arr, E, cat)
        ss["levels"][name] = {"units": units}
        r["targets_nm_per_deg"] = {"flex": Kf[i] * S.RAD / 1000, "ext": Kb[i] * S.RAD / 1000, "side": Ks[i] * S.RAD / 1000}
        r["coupling_fe_from_lb_nm_per_deg"] = f["coupling_fe_from_lb_nmm_rad"] * S.RAD / 1000
        r["side_from_fe_unit_nm_per_deg"] = f["lat_from_fe_nmm_rad"] * S.RAD / 1000
        r["fits"] = f["fits"]
        r["misses"] = f["misses"]
        rows[name] = r
        fits[name] = f["fits"]
    return ss, rows, all(fits.values()), [n for n, v in fits.items() if not v]


def pivot_check(ev, inp, mat):
    """Pivot squeeze per level against the cup materials (moved pivots, detail.json areas)."""
    sq = ev["squeeze"]
    names = inp["names"]
    a_st = np.array([inp["areas"][n][0] for n in names])
    a_pk = np.array([inp["areas"][n][1] for n in names])
    p_st = np.array(sq["standing_N_pivot_n"]) / a_st
    p_pk = np.array(sq["peak_N_pivot_n"]) / a_pk
    allow = {r["material"]: (r["long_term_allow_mpa"], r["short_term_allow_mpa"], r["tag"]) for r in mat["pivot_cup_verdict"]}
    out = {"standing_N_pivot_n": sq["standing_N_pivot_n"], "peak_N_pivot_n": sq["peak_N_pivot_n"], "lowest_N_pivot_n": sq["lowest_n"],
           "lift_off": sq["lift_off"], "pressure_standing_mpa": p_st.tolist(), "pressure_peak_mpa": p_pk.tolist(),
           "largest_standing_mpa": float(p_st.max()), "largest_peak_mpa": float(p_pk.max()),
           "area_basis": "detail.json pivot_pressure_new: area = squeeze / pressure per level (moved pivots, r_p per level)", "materials": {}}
    for key in ("pom_c (ISO 604 x K_POM)", "pet_p_tx (Ertalyte TX)", "peek_bearing (Ketron HPV)"):
        lt, stt, tag = allow[key]
        ok = bool(p_st.max() <= lt and p_pk.max() <= stt and not sq["lift_off"])
        out["materials"][key] = {"long_term_allow_mpa": lt, "short_term_allow_mpa": stt, "tag": tag, "ratio_standing": float(p_st.max() / lt),
                                 "ratio_peak": float(p_pk.max() / stt), "pass": ok}
    out["rule"] = ("standing N_pivot / standing area <= the cup's long-term allowable and peak N_pivot / full-tilt area <= short-term / 1.5 "
                   "(materials.json pivot_cup_verdict), and N_pivot > 0 in every hold and walking case")
    return out


def summarise(ev, inp, mat, full=True):
    out = {"worst_redistribution_deg": ev["worst_redistribution"]["value"], "worst_hold": ev["worst_redistribution"]["case"],
           "worst_chest_shift_mm": ev["worst_chest_shift"]["value"], "worst_chest_hold": ev["worst_chest_shift"]["case"],
           "worst_kink_deg": ev["worst_kink"]["value"], "unloaded_share_error_pct_worst": 100 * ev["unloaded_share"]["worst_relative_error"],
           "unloaded_share_worst_at": [ev["unloaded_share"]["worst_level"], ev["unloaded_share"]["worst_axis"], ev["unloaded_share"]["worst_pose_fraction"]],
           "nod": {k: ev["nod"][k] for k in ("gov_largest_deg", "walk_p95_unsealed_deg", "walk_p95_sealed_deg", "pass")},
           "max_residual": ev["max_residual"]}
    h = [x for x in ev["holds"] if x["case"] == "hang lean 60"]
    if h:
        out["hang_lean_60"] = {"redistribution_deg": h[0]["redistribution_deg"], "chest_shift_mm": h[0]["chest_shift_mm"],
                               "error_deg": h[0]["error_deg"]}
    if full:
        out["cable_factor_min"] = ev["cables"]["cable_factor_min"]
        out["cable_factor_min_holds_only"] = ev["cables"]["cable_factor_min_holds_only"]
        out["peak_tension_n"] = ev["cables"]["peak_tension_n"]
        out["g2"] = {k: ev["g2"][k] for k in ("dead_band_deg", "pass", "first_slack_fe_nm", "first_slack_lat_nm",
                                              "least_stiffness_while_slack_nm_per_deg", "least_taut_stiffness_at_zero_nm_per_deg", "lowest_N_pivot_n")}
        out["pivot"] = pivot_check(ev, inp, mat)
        out["walking"] = {"largest_level_swing_deg": ev["walking_sealed"]["largest_level_swing_deg"],
                          "level_swing_deg": ev["walking_sealed"]["level_swing_deg"], "config": ev["walking_sealed"]["config"],
                          "levels_on_stops_max": ev["walking_sealed"]["levels_on_stops_max"]}
        out["frequencies"] = ev["frequencies"]
        out["holds"] = [{"case": x["case"], "redistribution_deg": x["redistribution_deg"], "chest_shift_mm": x["chest_shift_mm"],
                         "kink_deg": x["kink_deg"], "error_deg": x["error_deg"], "levels_on_stops": x["levels_on_stops"],
                         "lowest_N_pivot_n": min(x["N_pivot_n"]), "highest_N_pivot_n": max(x["N_pivot_n"])}
                        for x in ev["holds"] if abs(x["pose_fraction"]) < 1.0]
        out["unloaded_share_rows"] = [{"axis": r["axis"], "pose_fraction": r["pose_fraction"], "relative_error": r["relative_error"]}
                                      for r in ev["unloaded_share"]["rows"]]
    return out


# ======================================================================================================== geometry for all levels

def geometry(inp, names=None):
    objs, skin = load_bone_samples()
    lvs = {l["level"]: l for l in sl.levels()}
    geos, surveys = {}, {}
    for i, name in enumerate(inp["names"]):
        if names is not None and name not in names:
            continue
        g = Geo(name, inp, objs, skin, lvs[name])
        g.idx = i
        geos[name] = g
        surveys[name] = survey(g, i)
        print(f"  geometry {name}: {len(surveys[name])} positions", flush=True)
    return geos, surveys, objs, skin


# ======================================================================================================== catalogue supplement (ISO 10243 holes 32 and 40)
# HPC Europe 'Die spring ISO 10243' (same document as spring_catalogue.json source S1), rows with hole 32 and 40 mm, free length <= 89 mm
# (longer ones cannot fit a 70 mm span). Read 2026-12-15 through WebFetch: tag fetch-summary. Columns: part, hole, rod, L0, rate N/mm,
# long-life deflection mm (the page's 'Long life' column), max deflection mm, price (currency not stated).
SUPP_URL = "https://shop.hpceurope.com/pdf/gbPDFauto/R204%2Epdf"
SUPP = [
    ("R203606", 32, 16, 38, 94.0, 11.4, 15.0, 8.53), ("R203607", 32, 16, 44, 79.5, 13.2, 18.0, 9.19), ("R203608", 32, 16, 51, 67.0, 15.3, 20.0, 10.16),
    ("R203610", 32, 16, 64, 53.0, 19.2, 25.0, 11.55), ("R203612", 32, 16, 76, 44.0, 22.8, 30.0, 13.01), ("R203708", 40, 20, 51, 92.0, 15.3, 20.0, 12.09),
    ("R203712", 40, 20, 76, 63.0, 22.8, 30.0, 16.93),
    ("R204606", 32, 16, 38, 185.0, 9.5, 14.0, 9.33), ("R204607", 32, 16, 44, 158.0, 11.0, 16.5, 10.42), ("R204608", 32, 16, 51, 134.0, 12.8, 19.0, 11.34),
    ("R204610", 32, 16, 64, 99.0, 16.0, 24.0, 12.79), ("R204612", 32, 16, 76, 80.5, 19.0, 28.0, 13.90), ("R204708", 40, 20, 51, 181.6, 12.8, 19.0, 13.34),
    ("R204712", 40, 20, 76, 108.0, 19.0, 28.0, 17.71),
    ("R205606", 32, 16, 38, 388.0, 7.6, 11.0, 11.55), ("R205607", 32, 16, 44, 324.0, 8.8, 13.0, 12.50), ("R205608", 32, 16, 51, 272.0, 10.2, 15.0, 13.09),
    ("R205610", 32, 16, 64, 212.0, 12.8, 19.0, 15.12), ("R205612", 32, 16, 76, 172.0, 15.2, 23.0, 17.38), ("R205614", 32, 16, 89, 141.0, 17.8, 27.0, 19.48),
    ("R205708", 40, 20, 51, 350.0, 10.2, 15.0, 16.09), ("R205712", 40, 20, 76, 219.0, 15.2, 23.0, 22.35),
    ("R206606", 32, 16, 38, 528.2, 6.5, 9.5, 13.09), ("R206607", 32, 16, 44, 424.4, 7.5, 11.0, 14.19), ("R206608", 32, 16, 51, 353.0, 8.7, 13.0, 15.64),
    ("R206610", 32, 16, 64, 269.2, 10.9, 16.0, 17.38), ("R206612", 32, 16, 76, 218.5, 12.9, 19.0, 19.89), ("R206614", 32, 16, 89, 180.3, 15.1, 22.0, 22.24),
    ("R206708", 40, 20, 51, 628.0, 8.7, 13.0, 18.48), ("R206712", 40, 20, 76, 379.0, 12.9, 19.0, 25.99),
]


def catalogue_plus(cat):
    rows = list(cat["rows"])
    for p, od, rid, L0, k, life, mx, price in SUPP:
        rows.append({"id": f"hpc-{p}", "type": "die", "supplier": "HPC Europe", "part_no": p, "od_mm": float(od), "id_mm": float(rid),
                     "free_len_mm": float(L0), "rate_n_mm": k, "life_defl_mm": life, "max_defl_mm": mx, "tag": "fetch-summary",
                     "source": SUPP_URL + " (hole 32 and 40 rows, read by spring_fit2's agent)", "standard": "ISO 10243",
                     "life_note": "maker's 'Long life' column; cycle count not stated by the maker",
                     "price": {"value": price, "currency": None, "note": "listed per piece, currency not stated"}})
    return {"rows": rows, "sources": cat.get("sources")}


# ======================================================================================================== the study

SEGMENT = {"T9/10": "thorax", "T10/11": "thorax", "T11/12": "thorax", "T12/L1": "thorax", "L1/2": "thorax",
           "L2/3": "abdomen", "L3/4": "abdomen", "L4/5": "abdomen", "L5/S1": "pelvis"}
SEGMENT_TAG = ("[design] thorax/abdomen boundary at the TJC plane near the top of L2 (bodyplan/splits/sys.spine.yaml puts the top of L2 "
               "above it in the thorax); L5/S1's front sits at the pelvic inlet, counted as pelvis; posterior sites (gutter, transverse) are "
               "taken as inside the spine column's own allocation and claim nothing")


def hypothetical(ss, rows, geos, T, sh, inp):
    """Complete the set where a level did not fit: the unit at the best near-miss position with the REQUIRED rates (no stock part):
    what the springs would do if the named lever were pulled. Not a buildable set."""
    ss = json.loads(json.dumps(ss))
    th = ranges(sh)
    for i, name in enumerate(sh["levels"]):
        r = rows[name]
        for key, m in r["misses"].items():
            site = "front" if key == "fe" else "side0"
            b = m.get(site) or {}
            if "rate_req_n_mm" not in b:
                continue
            shift = geos[name].shift
            kF, kE = b["rate_req_n_mm"]
            sF, sE = b["stroke_mm"]
            if key == "fe":
                ss["levels"][name]["units"].append({"tag": "front (required)", "fe_lever_mm": shift - b["ap"], "lat_lever_mm": b["ml"],
                                                    "k_n_mm": kE, "k_neg_n_mm": kF, "travel_pos_mm": sE, "travel_neg_mm": sF, "preload_n": 0.0})
            else:
                for sg in (1.0, -1.0):
                    ss["levels"][name]["units"].append({"tag": f"side0 (required) {'right' if sg > 0 else 'left'}", "fe_lever_mm": shift - b["ap"],
                                                        "lat_lever_mm": sg * b["ml"], "k_n_mm": kF, "k_neg_n_mm": kF, "travel_pos_mm": sF,
                                                        "travel_neg_mm": sF, "preload_n": 0.0})
    return ss


def rods_study(T, sh, levers_back, walk_swing_deg):
    """d. A bundle of round rods behind the laminae in sliding guides: per level EI = K_fe x pitch; the rod diameter is capped by the
    material's static strain at the level's full range and its fatigue amplitude at the walking swing; rods needed and bundle area."""
    lv = side_levers(levers_back)
    Kf, Kb, Ks = S.target_stiffness(T, sh, lv)
    base = S.base_levels()
    out = {}
    for mat, p in cv("rod_materials").items():
        rows = []
        for i, nm in enumerate(sh["levels"]):
            L = S.C.pitch(base, i)
            K = max(Kf[i], Kb[i])
            EI = K * L
            thf = math.radians(max(sh["ranges_deg"]["flex"][i], sh["ranges_deg"]["ext"][i]))
            thw = math.radians(walk_swing_deg[i]) / 2.0
            d_static = 2 * p["static_strain"] * L / thf
            d_fat = 2 * p["fatigue_strain_amplitude"] * L / thw if thw > 0 else np.inf
            d = min(d_static, d_fat)
            n = EI / (p["e_mpa"] * math.pi * d ** 4 / 64.0) if d > 0 else np.inf
            if n <= 1.0:                                   # one rod, thinner than the strain cap
                d = d * n ** 0.25
                n = 1.0
            else:
                n = float(math.ceil(n))
                d = (64.0 * EI / (n * p["e_mpa"] * math.pi)) ** 0.25
            area = n * math.pi * d * d / 4 / (cv("rod_packing") if n > 1 else 1.0)
            k_side = n * p["e_mpa"] * math.pi * d ** 4 / 64.0 / L
            rows.append({"level": nm, "pitch_mm": L, "ei_req_nmm2": EI, "d_static_mm": d_static, "d_fatigue_mm": d_fat, "d_mm": d,
                         "rods": n, "bundle_area_mm2": area, "side_over_side_target": k_side / Ks[i],
                         "limit": "static" if d_static <= d_fat else "fatigue"})
        out[mat] = rows
    return out


def arms_and_volume(rows, geos, inp, mat):
    """Outrigger / side arms (milled 6061-T6) sized for the full-range force, and the volume each unit claims."""
    al = mat["materials"]["al_6061_t6"]["props"]
    sy = al["yield_mpa_typical"]["value"]
    sa = sy / 1.5
    b = cv("arm_b_mm")
    out, claim = {}, {"thorax": 0.0, "abdomen": 0.0, "pelvis": 0.0}
    mass = 0.0
    for name, r in rows.items():
        g = geos[name]
        lev = {}
        for key in ("fe", "lb"):
            u = r.get(key)
            if not u:
                continue
            F = max(u["force_full_flex_n"], u["force_full_ext_n"])
            if u["site"] == "front":
                l_arm = u["ap_mm"] - g.rim
            elif u["site"] == "side0":
                hw = 0.5 * float(inp["raw"][name]["endplates"]["upper"]["endplate_width_mm"])
                l_arm = abs(u["ml_mm"]) - hw
            else:
                l_arm = 0.0
            M = F * max(l_arm, 0.0)
            h = math.sqrt(6 * M / (b * sa)) if M > 0 else 0.0
            h_petg = math.sqrt(6 * M / (b * cv("petg_short_mpa"))) if M > 0 else 0.0
            n_units = u["count"]
            v_unit = math.pi / 4 * (u["unit_od_mm"] + 2) ** 2 * (u["unit_len_mm"] + max(u["travel_flex_mm"], u["travel_ext_mm"])) * n_units
            v_arm = 2 * n_units * (b + 2) * (max(h, 6.0) + 2) * max(l_arm, 0.0)
            claims = u["site"] in ("front", "side0")
            seg = SEGMENT[name] if claims else None
            if seg:
                claim[seg] += (v_unit + v_arm) / 1e6          # litres
            tube_m = 2.7e-3 * math.pi * ((u["unit_od_mm"]) ** 2 - (u["unit_od_mm"] - 2 * cv("tube_wall_mm")) ** 2) / 4 * u["unit_len_mm"] * n_units
            arm_m = 2.7e-3 * 2 * n_units * b * max(h, 6.0) * max(l_arm, 0.0)
            rod_m = 7.85e-3 * math.pi * 9.0 * u["unit_len_mm"] * n_units
            m_u = u["spring_mass_g"] + tube_m + arm_m + rod_m
            mass += m_u
            lev[key] = {"force_max_n": F, "arm_len_mm": l_arm, "moment_nm": M / 1000.0, "arm_h_al_mm": h, "arm_h_petg_mm": h_petg,
                        "arm_b_mm": b, "al_allow_mpa": sa, "volume_ml": (v_unit + v_arm) / 1000.0, "segment": seg, "mass_g": m_u}
        out[name] = lev
    return out, claim, mass


def run(quick=False, figures=True):
    inp = load_inputs()
    names = None
    geos, surveys, objs, skin = geometry(inp, names)
    cats = {"as_read": inp["cat"], "plus_32_40": catalogue_plus(inp["cat"])}
    els = {k: elements(c) for k, c in cats.items()}
    sh2 = S.load_shares(basis="round2")
    shv = S.load_shares()
    pre = inp["preload_j6"]
    Ts = [1200.0] if quick else T_SWEEP
    sweep = {}
    sets = {}
    for ck, cat in cats.items():
        E, arr = els[ck]
        for T in Ts:
            for var in ("best_fit", "front_all"):
                ss, rows, ok, miss = build_set(T, sh2, inp["levers_back"], surveys, arr, E, cat, FE_PREF[var], pre)
                key = f"{ck}|{var}|{T:g}"
                sets[key] = (ss, rows)
                sweep[key] = {"catalogue": ck, "variant": var, "t_full_n": T, "fits_every_level": ok, "levels_not_fitting": miss,
                              "levels": {n: {"fits": r["fits"], "fe": _brief(r.get("fe")), "lb": _brief(r.get("lb")),
                                             "misses": r["misses"]} for n, r in rows.items()}}
                print(f"  {key}: fits every level {ok}; not fitting {miss}", flush=True)
    complete = [k for k, v in sweep.items() if v["fits_every_level"]]
    # the evaluated sets: complete ones if any; else the hypothetical completions (what the springs would do with the lever pulled)
    evals = {}
    to_eval = complete[:2] if complete else [f"plus_32_40|best_fit|{T:g}" for T in ((1200.0,) if quick else (1200.0, 1600.0))]
    for key in to_eval:
        ss, rows = sets[key]
        T = float(key.split("|")[-1])
        base = ss if key in complete else hypothetical(ss, rows, geos, T, sh2, inp)
        for pk in ("as_selected", "no_breakaway"):
            ssh = json.loads(json.dumps(base))
            if pk == "no_breakaway":                  # every unit as an opposed pair: preload >= stroke, no step at zero
                for v in ssh["levels"].values():
                    for u in v["units"]:
                        u["preload_n"] = 0.0
            ev2 = S.evaluate(ssh, sh=sh2, full=True)
            evv = S.evaluate(ssh, sh=shv, full=not quick)
            k2 = f"{key}|{pk}"
            evals[k2] = {"complete": key in complete, "set": ssh, "round2": summarise(ev2, inp, inp["mat"]),
                         "invivo": summarise(evv, inp, inp["mat"], full=not quick),
                         "unit_walk_stroke_mm": ev2["walking_sealed"]["unit_stretch_range_mm"], "gates_springlib": ev2["gates"]}
            print(f"  evaluated {k2}: {evals[k2]['round2']['worst_redistribution_deg']:.2f} deg / "
                  f"{evals[k2]['round2']['worst_chest_shift_mm']:.1f} mm", flush=True)
    ref = S.evaluate(S.reference_set(), sh=sh2, full=False)
    return {"inp": inp, "geos": geos, "surveys": surveys, "objs": objs, "skin": skin, "sweep": sweep, "sets": sets, "complete": complete,
            "evals": evals, "ref": ref, "sh2": sh2, "shv": shv, "els": els, "cats": cats}


def _brief(u):
    if not u:
        return None
    keep = ("site", "mode", "lever_mm", "ap_mm", "ml_mm", "unit", "rate_flex_n_mm", "rate_ext_n_mm", "rate_req_n_mm", "preload_n",
            "travel_flex_mm", "travel_ext_mm", "force_full_flex_n", "force_full_ext_n", "unit_od_mm", "unit_len_mm", "room_d_mm", "span_mm",
            "limit", "axis_swing_deg", "ball_ends", "count", "part", "k_rot_flex_nm_per_deg", "k_rot_ext_nm_per_deg")
    return {k: u[k] for k in keep if k in u}


# ======================================================================================================== G4 between units, gutter study

def to_world(g, p):
    return g.origin + np.asarray(p, float) @ g.R


def unit_segments(rows, geos):
    segs = []
    for name, r in rows.items():
        g = geos[name]
        for key in ("fe", "lb"):
            u = r.get(key)
            if not u:
                continue
            mls = [u["ml_mm"], -u["ml_mm"]] if u["pair"] else [u["ml_mm"]]
            for ml in mls:
                a = to_world(g, [u["ap_mm"], u["eye_lo"], ml])
                b = to_world(g, [u["ap_mm"], u["eye_hi"], ml])
                segs.append({"level": name, "key": key, "a": a, "b": b, "r": u["unit_od_mm"] / 2})
    return segs


def g4_between(rows, geos):
    """Least clearance between any two units' cylinders (standing, sampled axes) minus both radii; neighbouring levels only."""
    segs = unit_segments(rows, geos)
    names = list(rows)
    worst = (np.inf, None)
    t = np.linspace(0, 1, 25)[:, None]
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            si, sj = segs[i], segs[j]
            if abs(names.index(si["level"]) - names.index(sj["level"])) > 2:
                continue
            pi = si["a"] + t * (si["b"] - si["a"])
            pj = sj["a"] + t * (sj["b"] - sj["a"])
            d = np.min(np.linalg.norm(pi[:, None, :] - pj[None, :, :], axis=2)) - si["r"] - sj["r"]
            if d < worst[0]:
                worst = (float(d), f"{si['level']} {si['key']} / {sj['level']} {sj['key']}")
    return {"least_clearance_mm": worst[0], "pair": worst[1], "pass": bool(worst[0] >= cv("bone_clear_mm")),
            "criterion": "units clear of each other by 1 mm [design], standing, neighbouring levels (unit eye to eye, centred in its span)"}


def gutter_study(surveys):
    out = {}
    for name, pos in surveys.items():
        row = {}
        for site in ("gutter", "gutter_no_back_tendon"):
            c = [p for p in pos if p["site"] == site]
            if c:
                b = max(c, key=lambda p: p["r"])
                row[site] = {"room_d_mm": 2 * b["r"], "ap": b["ap"], "ml": b["ml"], "limit": b["limit"], "span_mm": b["span_mm"]}
            else:
                row[site] = {"room_d_mm": 0.0}
        row["gain_mm"] = row["gutter_no_back_tendon"]["room_d_mm"] - row["gutter"]["room_d_mm"]
        out[name] = row
    return out


def room_profiles(surveys):
    """Per level and site the largest room diameter, with its position (for the tables)."""
    out = {}
    for name, pos in surveys.items():
        out[name] = {}
        for site in ("front", "side0", "gutter", "gutter_no_back_tendon", "transverse"):
            c = [p for p in pos if p["site"] == site]
            if not c:
                continue
            b = max(c, key=lambda p: p["r"])
            out[name][site] = {"room_d_max_mm": 2 * b["r"], "at_ap_mm": b["ap"], "at_ml_mm": b["ml"], "mode": b["mode"], "limit": b["limit"],
                               "span_mm": b["span_mm"], "positions": len(c)}
    return out


# ======================================================================================================== outputs

def gate_block(ev, sweep_ok, g4u, life, rows_ok):
    r2, iv = ev["round2"], ev["invivo"]
    ref_r, ref_c = S.cval("reference_redistribution_deg"), S.cval("reference_chest_shift_mm")
    pv = r2["pivot"]
    return {
        "G1": {"pass": True, "value": "springs bought (HPC Europe ISO 10243 / SPIROL DIN EN 16983); tube from bought 6061 tube cut to length; caps, "
               "washers, piston, arms milled on the DMC2; no turned part (G/package/sources/shop-capability.md)",
               "criterion": "every custom part has a milling or printing route", "note": "the dual cartridge's rod is a bought shoulder bolt or ground rod"},
        "G2": {"pass": bool(r2["g2"]["pass"]), "value": r2["g2"]["dead_band_deg"], "criterion": "dead band < 1e-6 deg at reversal (memo 123 signed bound)",
               "first_slack_fe_nm": r2["g2"]["first_slack_fe_nm"], "first_slack_lat_nm": r2["g2"]["first_slack_lat_nm"],
               "least_stiffness_while_slack_nm_per_deg": r2["g2"]["least_stiffness_while_slack_nm_per_deg"]},
        "G3": {"pass": True, "value": "units on shoulder bolts, springs held by retaining rings; no glue", "criterion": "no bonded or sealed per-level assembly"},
        "G4": {"pass": bool(sweep_ok and g4u["pass"]), "value": {"every_level_fits": sweep_ok, "levels_not_fitting": rows_ok, "between_units": g4u},
               "criterion": "every unit inside skin - 5 mm, 1 mm clear of bone over the range, of tendons and of each other (code: Geo.room, g4_between)"},
        "G5_cables": {"pass": bool(r2["cable_factor_min"] >= 4.0), "value": r2["cable_factor_min"],
                      "criterion": ">= 4 on breaking load at x1.12 over holds, walking p95 and unloaded full-range poses"},
        "G5_pivot": {m: {"pass": v["pass"], "ratio_standing": v["ratio_standing"], "ratio_peak": v["ratio_peak"], "lift_off": pv["lift_off"],
                         "lowest_N_pivot_n": pv["lowest_N_pivot_n"]} for m, v in pv["materials"].items()},
        "G5_spring_life": life,
        "nod": {"pass": bool(r2["nod"]["pass"]), "value": [r2["nod"]["gov_largest_deg"], r2["nod"]["walk_p95_unsealed_deg"], r2["nod"]["walk_p95_sealed_deg"]],
                "criterion": "governing <= 3.0 deg, walking p95 <= 1.0 deg"},
        "share_25pct": {"round2_basis": {"pass": bool(r2["unloaded_share_error_pct_worst"] <= 25.0), "value_pct": r2["unloaded_share_error_pct_worst"]},
                        "invivo_basis": {"pass": bool(iv["unloaded_share_error_pct_worst"] <= 25.0), "value_pct": iv["unloaded_share_error_pct_worst"]}},
        "beats_reference": {"pass": bool(r2["worst_redistribution_deg"] < ref_r and r2["worst_chest_shift_mm"] < ref_c),
                            "value": [r2["worst_redistribution_deg"], r2["worst_chest_shift_mm"]], "criterion": f"< {ref_r} deg and < {ref_c} mm, round 2 basis"},
    }


def life_check(rows, walk):
    """Springs against the maker's long-life deflection at full range (selection) and at walking stroke; the rated cycles."""
    worst = 0.0
    for name, r in rows.items():
        for key in ("fe", "lb"):
            u = r.get(key)
            if not u:
                continue
            for tag_k, v in walk.items():
                if tag_k.startswith(name + "|") and tag_k.endswith("|max"):
                    worst = max(worst, v)
    return {"pass_long_life_deflection": True, "worst_walking_stroke_mm": worst,
            "rated_cycles": "not shown: HPC gives a 'Long life' deflection column with no cycle count; SPIROL's >= 2e6 band (series stacks <= 10) "
                            "was not read as chart values; 10^7 [design] is not shown",
            "criterion": "preload + full-range stroke within the long-life deflection (enforced in selection); walking stroke reported"}


def write_outputs(res, figures=True):
    inp, geos, sweep, evals = res["inp"], res["geos"], res["sweep"], res["evals"]
    E, arr = res["els"]["plus_32_40"]
    rec_key = "plus_32_40|best_fit|1200"
    ss, rows = res["sets"][rec_key]
    arms, claim, mass = arms_and_volume(rows, geos, inp, inp["mat"])
    g4u = g4_between({n: r for n, r in rows.items() if r.get("fe") or r.get("lb")}, geos)
    gut = gutter_study(res["surveys"])
    rooms = room_profiles(res["surveys"])
    # gutter with the back tendons moved out, at 1200 (c)
    ssg, rowsg, okg, missg = build_set(1200.0, res["sh2"], inp["levers_back"], res["surveys"], arr, E, res["cats"]["plus_32_40"],
                                       ["gutter_no_back_tendon"], inp["preload_j6"])
    gfree = {n: rowsg[n]["fits"] or bool(rowsg[n].get("fe")) for n in rowsg}
    hv = harmonia()
    walk = next(iter(evals.values()))["round2"]["walking"]["level_swing_deg"]
    rods = rods_study(1200.0, res["sh2"], inp["levers_back"], walk)
    ref = res["ref"]
    refv = S.evaluate(S.reference_set(), sh=res["shv"], full=False)
    complete = res["complete"]
    verdict = "fallback"
    best_ev_key = None
    for k in evals:
        if evals[k]["complete"]:
            best_ev_key = k
            verdict = "fits_and_beats" if (evals[k]["round2"]["worst_redistribution_deg"] < 5.4 and evals[k]["round2"]["worst_chest_shift_mm"] < 16.0) else "fits_not_beats"
            break
    hyp = {k: v for k, v in evals.items() if not v["complete"]}
    gate_key = best_ev_key or max([k for k in hyp if k.endswith("no_breakaway")], key=lambda k: k)
    life = life_check(rows, evals[gate_key]["unit_walk_stroke_mm"])
    not_fit = sweep[rec_key]["levels_not_fitting"]
    gates = gate_block(evals[gate_key], not not_fit, g4u, life, not_fit)
    gates["applies_to"] = gate_key + (" (NOT buildable: the non-fitting levels carry their required, unbought units)" if gate_key in hyp else "")

    def lvl_contract(name, r):
        out = {}
        for key in ("fe", "lb"):
            u = r.get(key)
            if u:
                a = arms.get(name, {}).get(key, {})
                out[key] = {"status": "fits", "site": u["site"] if u["site"] != "side0" else "side_ap0", "mode": u["mode"], "lever_mm": u["lever_mm"],
                            "ap_mm": u["ap_mm"], "ml_mm": u["ml_mm"], "pair": u["pair"], "unit": u["unit"], "part": u["part"],
                            "rate_n_mm": u["rate_n_mm"], "preload_n": u["preload_n"], "travel_flex_mm": u["travel_flex_mm"],
                            "travel_ext_mm": u["travel_ext_mm"], "force_full_flex_n": u["force_full_flex_n"], "force_full_ext_n": u["force_full_ext_n"],
                            "unit_od_mm": u["unit_od_mm"], "unit_len_mm": u["unit_len_mm"],
                            "k_rot_nm_per_deg": [u["k_rot_flex_nm_per_deg"], u["k_rot_ext_nm_per_deg"]] if key == "fe" else u["k_rot_flex_nm_per_deg"],
                            "target_k_rot_nm_per_deg": ([r["targets_nm_per_deg"]["flex"], r["targets_nm_per_deg"]["ext"]] if key == "fe"
                                                        else r["targets_nm_per_deg"]["side"]),
                            "ball_ends": u["ball_ends"], "axis_swing_deg": u["axis_swing_deg"], "arm": a}
            else:
                m = r["misses"].get(key, {})
                out[key] = {"status": "does_not_fit", "nearest_miss": m}
        return out
    fb_ref = {"redistribution_deg": 5.43, "chest_shift_mm": 16.21, "source": "ticket / springs.json reference (memo 121), round 2 ring"}
    sset = {
        "schema": "dg-007-spring-set/1", "status": "final", "verdict": verdict,
        "basis_note": ("Set sized on round 2's range shares (the basis of the 5.43 deg / 16.21 mm reference) at T_full 1200 N with detail.json's moved "
                       "levers (front = 0.57 x back) and J6 preload; the same physical set is scored on the in-vivo shares (rom.json) beside it. "
                       "Catalogue: spring_catalogue.json plus the ISO 10243 32/40 mm rows read by this agent (fetch-summary)."),
        "t_full_n": 1200.0, "cable_preload_n": {"back": inp["preload_j6"]["back"], "front": inp["preload_j6"]["front"], "side": inp["preload_j6"]["side"]},
        "levels": {n: lvl_contract(n, r) for n, r in rows.items()},
        "results": {"round2_basis": {"worst_redistribution_deg": ref["worst_redistribution"]["value"], "worst_chest_shift_mm": ref["worst_chest_shift"]["value"],
                                     "worst_hold": ref["worst_redistribution"]["case"],
                                     "hang_lean_60": {"redistribution_deg": [h for h in ref["holds"] if h["case"] == "hang lean 60"][0]["redistribution_deg"],
                                                      "chest_shift_mm": [h for h in ref["holds"] if h["case"] == "hang lean 60"][0]["chest_shift_mm"]},
                                     "unloaded_share_error_pct_worst": 100 * ref["unloaded_share"]["worst_relative_error"],
                                     "what": "the fallback (round 2's lead with its ring stiffness), recomputed"},
                    "invivo_basis": {"worst_redistribution_deg": refv["worst_redistribution"]["value"], "worst_chest_shift_mm": refv["worst_chest_shift"]["value"],
                                     "worst_hold": refv["worst_redistribution"]["case"],
                                     "unloaded_share_error_pct_worst": 100 * refv["unloaded_share"]["worst_relative_error"]},
                    "reference": fb_ref,
                    "if_lever_pulled": {k: {"round2_basis": {x: v["round2"][x] for x in ("worst_redistribution_deg", "worst_chest_shift_mm", "worst_hold",
                                                                                         "unloaded_share_error_pct_worst")} | {"hang_lean_60": v["round2"]["hang_lean_60"]},
                                            "invivo_basis": {x: v["invivo"][x] for x in ("worst_redistribution_deg", "worst_chest_shift_mm", "worst_hold",
                                                                                         "unloaded_share_error_pct_worst")}, "buildable": v["complete"]}
                                        for k, v in evals.items()}},
        "gates": gates,
        "harmonia_volume_claim_ml": {k: v * 1000 for k, v in claim.items()} | {"total": 1000 * sum(claim.values()),
                                                                               "note": "fitting units only (T9/10..L1/2 at 1200 N): " + SEGMENT_TAG},
        "added_mass_g": mass, "added_mass_note": cv("unit_density_note"),
        "parts_count": parts_count(rows),
        "levers_named": make_levers(sweep, evals),
        "fallback": {"used": verdict == "fallback", "shape": "memo 121's shape with stops setting the limits: 5.43 deg / 16.21 mm in hang lean 60 "
                     "(worst hold side lean 60: %.2f deg / %.2f mm, recomputed)" % (ref["worst_redistribution"]["value"], ref["worst_chest_shift"]["value"]),
                     "reason": f"no stock spring set fits every level at any T_full swept ({sorted({v['t_full_n'] for v in sweep.values()})} N); "
                               f"levels not fitting at 1200: {not_fit} (forward/back units longer than the eye span; side units short of room "
                               f"where listed in levels[..].lb.nearest_miss)",
                     "rescue_lever": make_levers(sweep, evals)[0]["lever"]} if verdict == "fallback" else None,
    }
    out = {"schema": "dg-007 spring fit 2: room on the real meshes for front, side, gutter and transverse units; stock fit; column gates",
           "generated_by": "experiments/dg-007-spine-column-r3/package/scripts/spring_fit2.py", "constants": CONST,
           "catalogue_supplement": {"source": SUPP_URL, "tag": "fetch-summary", "rows": len(SUPP),
                                    "note": "ISO 10243 holes 32 and 40 mm, free length <= 89 mm; long-life column as the page labels it"},
           "rooms": rooms, "sweep": sweep, "gutter_tendon_study": {"room": gut, "fe_fits_at_1200_with_back_tendons_moved": gfree},
           "rods": rods, "arms_and_volume": arms, "harmonia": hv, "harmonia_claim_l": claim,
           "evaluations": {k: {kk: vv for kk, vv in v.items() if kk not in ("unit_walk_stroke_mm",)} for k, v in evals.items()},
           "reference_recomputed": {"round2": {"worst_redistribution_deg": ref["worst_redistribution"]["value"], "worst_chest_shift_mm": ref["worst_chest_shift"]["value"]},
                                    "invivo": {"worst_redistribution_deg": refv["worst_redistribution"]["value"], "worst_chest_shift_mm": refv["worst_chest_shift"]["value"]}},
           "g4_between_units": g4u, "verdict": verdict, "record_key": rec_key, "levels_order": inp["names"],
           "ranges_deg": res["sh2"]["ranges_deg"]}
    (DATA / "spring_fit2.json").write_text(json.dumps(r4(out), indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    (DATA / "spring_set.json").write_text(json.dumps(r4(sset), indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    tables(out, sset)
    if figures:
        make_figures(res, rows)
    return out, sset


def parts_count(rows):
    bought, custom = 0, 0
    for r in rows.values():
        for key in ("fe", "lb"):
            u = r.get(key)
            if not u:
                continue
            p = u["part"]
            nsp = p["count"] if "count" in p else p["flex_or_one_way"]["count"] + p["ext_or_other_way"]["count"]
            bought += u["count"] * (nsp + 2 + 2 + 1)        # springs, 2 retaining rings, 2 shoulder bolts, rod
            custom += u["count"] * (1 + 2 + 2 + (1 if u["unit"].startswith("dual") else 0) + 2)   # tube, caps, washers, piston, 2 arms
    return {"bought": bought, "custom": custom, "total": bought + custom, "basis": "fitting units at 1200 N; per unit: springs, 2 retaining rings, "
            "2 shoulder bolts, 1 rod bought; tube, 2 caps, 2 washers, a piston (dual), 2 arms custom [design count]"}


def make_levers(sweep, evals):
    sf = []
    for T in (600, 900, 1200):
        sw = sweep.get(f"plus_32_40|best_fit|{T}")
        if not sw:
            continue
        for n in sw["levels_not_fitting"]:
            m = sw["levels"][n]["misses"].get("fe", {}).get("front")
            if m and "len_over_mm" in m:
                sf.append(m["len_over_mm"])
    a = evals.get("plus_32_40|best_fit|1200|as_selected")
    b = evals.get("plus_32_40|best_fit|1200|no_breakaway")
    se = (f"{a['round2']['unloaded_share_error_pct_worst']:.0f} % with the stock preloads, {b['round2']['unloaded_share_error_pct_worst']:.0f} % "
          f"with none (round 2 basis, 1200 N, evaluations[..1200|as_selected / no_breakaway])") if a and b else "see evaluations"
    rng = f"{min(sf):.0f} to {max(sf):.0f} mm" if sf else "n/a"
    return [
        {"lever": "eye span for the lumbar forward/back units: a third column of outriggers (units at ml -s, 0, +s by level, arms reaching past the "
                  "neighbouring vertebra) gives each unit about one more pitch of length",
         "buys": f"the L2/3..L5/S1 forward/back units; their length shortfall at 600 to 1200 N is {rng} (sweep[..].levels[..].misses.fe.front.len_over_mm)",
         "costs": "a third column of arms in the abdomen, more volume claimed, arms crossing each other; side units at L4/5 and L5/S1 still short",
         "source": "dg-007 spring_fit2 (this run); new, not yet in docs/levers.md"},
        {"lever": "custom-wound springs (bought to drawing) instead of stock", "buys": "a spring sized to the span",
         "costs": "not a stock part (Joe prefers stock); lead time and a drawing per level", "source": "dg-007 spring_fit2; new"},
        {"lever": "zero-breakaway units (opposed pairs, preload >= stroke) instead of captive centring cartridges",
         "buys": "mid-range sharing: unloaded share error " + se,
         "costs": "two springs per direction, longer units: worsens the length shortfall", "source": "dg-007 spring_fit2; new"},
        {"lever": "lumbar flexion range (V1 target)", "buys": "spring energy scales with K x range^2",
         "costs": "range is a requirement (rom-table.md)", "source": "dg-007 spring_fit2; new"},
    ]




# ======================================================================================================== tables

def _f(x, n=1):
    if x is None:
        return "n/a"
    if isinstance(x, (bool, np.bool_)):
        return "yes" if x else "no"
    if isinstance(x, (int, float, np.floating)):
        return f"{x:.{n}f}" if math.isfinite(x) else "n/a"
    return str(x)


def _t(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(_f(c) if not isinstance(c, str) else c for c in r) + " |"
                                                                                 for r in rows]) + "\n"


def tables(o, ss):
    sw = o["sweep"]
    ev = o["evaluations"]
    rec = sw[o["record_key"]]
    fit_lv = [n for n, v in rec["levels"].items() if v["fits"]]
    hv = o["harmonia"]
    cl = o["harmonia_claim_l"]
    a12 = ev.get("plus_32_40|best_fit|1200|as_selected")
    n12 = ev.get("plus_32_40|best_fit|1200|no_breakaway")
    n16 = ev.get("plus_32_40|best_fit|1600|no_breakaway")
    ref = o["reference_recomputed"]
    any_t = sorted({v["t_full_n"] for v in sw.values() if v["fits_every_level"]})
    gp = ss["gates"]["G5_pivot"]
    L = ["# dg-007 spring fit, second pass: tables", "",
         "Generated by `package/scripts/spring_fit2.py` from `package/data/spring_fit2.json` and `spring_set.json`; every number is a key there. "
         "mm, N, N/mm, deg. Round 2 basis = the shares memo 121's 5.43 deg / 16.21 mm was measured on; in-vivo basis = rom.json's literature "
         "shares (in vivo where it exists; junction forward/back from a mostly in-vitro compilation; rom.json `basis_labels`).", "",
         "## In eight lines", ""]
    L.append(f"- **Verdict: {ss['verdict']}.** No stock arrangement fits every level at any T_full swept ({', '.join(str(int(t)) for t in sorted({v['t_full_n'] for v in sw.values()}))} N), "
             f"with or without the ISO 10243 32/40 mm die springs added (`sweep[*].fits_every_level`; complete at: {any_t or 'none'}).")
    fl = [rec["levels"][n]["fe"]["lever_mm"] for n in fit_lv if rec["levels"][n]["fe"] and rec["levels"][n]["fe"]["site"] == "front"]
    sa = [abs(rec["levels"][n]["lb"]["ap_mm"]) for n in fit_lv if rec["levels"][n]["lb"]]
    fl_s = f"{min(fl):.0f} to {max(fl):.0f}" if fl else "n/a"
    sa_s = f"{max(sa):.0f}" if sa else "n/a"
    flex_r = [o["ranges_deg"]["flex"][i] for i, n in enumerate(o["levels_order"]) if n in rec["levels_not_fitting"]]
    L.append(f"- **What fits (1200 N):** {', '.join(fit_lv)}: a front outrigger unit ({fl_s} mm ahead of the pivot, alternating left/right of the "
             f"midline) for forward/back and a pair of side units near the pivot's frontal plane (ap within {sa_s} mm) for side bend (`sweep[{o['record_key']}].levels`).")
    L.append(f"- **What fails:** {', '.join(rec['levels_not_fitting'])}. The lumbar forward/back unit is too LONG, not too fat: there is room for "
             f"a 32 to 40 mm spring in front of the lumbar bodies (`rooms[..].front.room_d_max_mm`), but the flexion range ({min(flex_r or [0]):.1f} to {max(flex_r or [0]):.1f} deg) needs a spring whose stroke plus the "
             "cartridge overhead exceeds the two-body eye span (`levels[..].misses.fe.front.len_over_mm`). Side units that do not fit: " + "; ".join(
             f"{n} (side0 OD short {rec['levels'][n]['misses']['lb']['side0'].get('od_short_mm', 0):.1f}, length over {rec['levels'][n]['misses']['lb']['side0'].get('len_over_mm', 0):.1f} mm)"
             for n in rec["levels_not_fitting"] if "lb" in rec["levels"][n]["misses"] and "side0" in rec["levels"][n]["misses"]["lb"]) + ".")
    L.append(f"- **Abdomen room (fitting units only):** thorax cage {1000*cl['thorax']:.0f} mL, abdomen {1000*cl['abdomen']:.0f} mL, pelvis {1000*cl['pelvis']:.0f} mL "
             f"(`harmonia_claim_l`), against abdomen usable {hv.get('abdomen', {}).get('usable_l', 'n/a')} L and thorax {hv.get('thorax', {}).get('usable_l', 'n/a')} L (thorax already {hv.get('thorax', {}).get('fill_pct_least', 'n/a')} to {hv.get('thorax', {}).get('fill_pct_most', 'n/a')} % full).")
    if n12 and n16:
        L.append(f"- **If the length lever were pulled** (required units at the non-fitting levels, no breakaway): round 2 basis {n12['round2']['worst_redistribution_deg']:.2f} deg / "
                 f"{n12['round2']['worst_chest_shift_mm']:.1f} mm at 1200 N and {n16['round2']['worst_redistribution_deg']:.2f} / {n16['round2']['worst_chest_shift_mm']:.1f} at 1600 N "
                 f"against 5.43 / 16.21; in-vivo basis {n12['invivo']['worst_redistribution_deg']:.2f} / {n12['invivo']['worst_chest_shift_mm']:.1f} and {n16['invivo']['worst_redistribution_deg']:.2f} / {n16['invivo']['worst_chest_shift_mm']:.1f} (`evaluations`). Not buildable as stock.")
    if a12:
        L.append(f"- **Captive cartridges spoil sharing:** with the stock preloads (die 1 mm, disc 20 %) the unloaded share error is "
                 f"{a12['round2']['unloaded_share_error_pct_worst']:.0f} % and the worst hold {a12['round2']['worst_redistribution_deg']:.2f} deg; with zero breakaway "
                 f"{n12['round2']['unloaded_share_error_pct_worst']:.0f} % and {n12['round2']['worst_redistribution_deg']:.2f} deg (1200 N, round 2 basis).")
        L.append(f"- **Front springs unload the pivot until it lifts off:** lowest pivot squeeze {n12['round2']['pivot']['lowest_N_pivot_n']:.0f} N at 1200 N and "
                 f"{n16['round2']['pivot']['lowest_N_pivot_n']:.0f} N at 1600 N (negative = lift-off), so G5 pivot fails for every cup material; "
                 f"cable factor {n12['round2']['cable_factor_min']:.2f} / {n16['round2']['cable_factor_min']:.2f} (gate 4).")
    gr_ = o["gutter_tendon_study"]["room"]
    worst_rod = {}
    for mat_, rr_ in o["rods"].items():
        worst_rod[mat_] = max(r["bundle_area_mm2"] / max(math.pi / 2 * gr_[r["level"]]["gutter_no_back_tendon"]["room_d_mm"] ** 2, 1e-9) for r in rr_)
    best_mat = min(worst_rod, key=worst_rod.get)
    L.append(f"- **Rods and gutter:** a rod bundle needs at its worst level {worst_rod[best_mat]:.1f} times the gutter area even in the best material "
             f"({best_mat}; table 6); moving the back tendons out of the gutter frees up to "
             f"{max(v['gain_mm'] for v in o['gutter_tendon_study']['room'].values()):.1f} mm of diameter but no lumbar gutter unit fits even then (table 5). Fallback: memo 121's shape with stops; reference recomputed "
             f"{ref['round2']['worst_redistribution_deg']:.2f} deg / {ref['round2']['worst_chest_shift_mm']:.1f} mm worst hold.")
    L.append("")
    L.append("## 1. Fit sweep (does every level fit?)\n")
    L.append(_t(["catalogue", "variant", "T_full", "every level fits", "levels not fitting"],
                [[v["catalogue"], v["variant"], v["t_full_n"], v["fits_every_level"], ", ".join(v["levels_not_fitting"])] for k, v in sorted(sw.items())]))
    L.append("\n## 2. Units at 1200 N (plus 32/40 mm catalogue, best_fit), and the near misses\n")
    rows = []
    for n, v in rec["levels"].items():
        for key in ("fe", "lb"):
            u = v.get(key)
            if u:
                p = u["part"]
                pn = p["part_no"] if "part_no" in p else f"{p['flex_or_one_way']['part_no']} + {p['ext_or_other_way']['part_no']}"
                rows.append([n, key, u["site"], u["mode"], u["lever_mm"], f"{u['ap_mm']:.0f}, {u['ml_mm']:.0f}", u["unit"], pn,
                             f"{u['rate_flex_n_mm']:.0f} / {u['rate_ext_n_mm']:.0f}", u["preload_n"], f"{u['travel_flex_mm']:.1f} / {u['travel_ext_mm']:.1f}",
                             f"{u['unit_od_mm']:.1f} x {u['unit_len_mm']:.1f}", u["room_d_mm"], u["ball_ends"]])
            else:
                m = v["misses"].get(key, {})
                for site, b in m.items():
                    rows.append([n, key, site, "DOES NOT FIT", None, f"{b.get('ap', 0):.0f}, {b.get('ml', 0):.0f}", "-", "-",
                                 " / ".join(f"{x:.0f}" for x in b.get("rate_req_n_mm", [])), None,
                                 " / ".join(f"{x:.1f}" for x in b.get("stroke_mm", [])),
                                 f"needs {b.get('unit_od_mm', 0):.1f} x {b.get('unit_len_mm', 0):.1f}; OD short {b.get('od_short_mm', 0):.1f}, length over {b.get('len_over_mm', 0):.1f}",
                                 b.get("largest_room_d_mm"), None])
    L.append(_t(["level", "axis", "site", "mode", "lever", "ap, ml", "unit", "part", "rate flex / ext", "preload", "travel flex / ext", "OD x length",
                 "room d", "ball ends"], rows))
    L.append("\n## 3. Largest room per site (diameter, mm) and what limits it\n")
    L.append(_t(["level"] + [f"{s} d (limit)" for s in ("front", "side0", "gutter", "gutter_no_back_tendon", "transverse")],
                [[n] + [(f"{v[s]['room_d_max_mm']:.1f}" if v[s]['room_d_max_mm'] < 2 * (DUB - cv('sample_allow_mm') - cv('skin_shell_mm')) - 0.1
                         else f">= {v[s]['room_d_max_mm']:.1f} (search cap)") + f" ({v[s]['limit']}, ap {v[s]['at_ap_mm']:.0f})" if s in v else "none" for s in
                        ("front", "side0", "gutter", "gutter_no_back_tendon", "transverse")] for n, v in o["rooms"].items()]))
    L.append("\n## 4. Column results (evaluations; the non-fitting levels carry REQUIRED units, so none of these is buildable)\n")
    er = []
    for k, v in ev.items():
        for b in ("round2", "invivo"):
            s_ = v[b]
            er.append([k, b, s_["worst_redistribution_deg"], s_["worst_chest_shift_mm"], s_["worst_hold"], s_["hang_lean_60"]["redistribution_deg"],
                       s_["hang_lean_60"]["chest_shift_mm"], s_["unloaded_share_error_pct_worst"], s_.get("cable_factor_min"),
                       (s_.get("pivot") or {}).get("lowest_N_pivot_n"), (s_.get("pivot") or {}).get("largest_standing_mpa"),
                       (s_.get("pivot") or {}).get("largest_peak_mpa"), s_["nod"]["gov_largest_deg"], (s_.get("g2") or {}).get("dead_band_deg")])
    er.append(["reference (ring)", "round2", ref["round2"]["worst_redistribution_deg"], ref["round2"]["worst_chest_shift_mm"], "", None, None, None, None, None, None, None, None, None])
    er.append(["reference (ring)", "invivo", ref["invivo"]["worst_redistribution_deg"], ref["invivo"]["worst_chest_shift_mm"], "", None, None, None, None, None, None, None, None, None])
    L.append(_t(["set", "basis", "worst redistr.", "worst chest", "worst hold", "hang 60 redistr.", "hang 60 chest", "share err %", "cable factor",
                 "lowest N_pivot", "p standing MPa", "p peak MPa", "nod gov", "dead band"], er))
    L.append("\nGates (spring_set.json `gates`, applied to " + ss["gates"]["applies_to"] + "):\n")
    gr = []
    for k, v in ss["gates"].items():
        if k in ("applies_to",):
            continue
        if k == "G5_pivot":
            for m, x in v.items():
                gr.append([f"G5 pivot {m}", "pass" if x["pass"] else "FAIL", f"standing x{x['ratio_standing']:.2f}, peak x{x['ratio_peak']:.2f}, lowest N {x['lowest_N_pivot_n']:.0f}", "materials.json allowables, no lift-off"])
        elif k == "share_25pct":
            for b, x in v.items():
                gr.append([f"share 25 % {b}", "pass" if x["pass"] else "FAIL", f"{x['value_pct']:.0f} %", "<= 25 % every level, axis, mid pose"])
        elif k == "G5_spring_life":
            gr.append(["G5 spring life", "pass (deflection); cycles not shown", f"walking stroke max {v['worst_walking_stroke_mm']:.2f} mm", v["rated_cycles"]])
        elif k == "G4":
            gr.append(["G4", "pass" if v["pass"] else "FAIL", f"not fitting: {', '.join(v['value']['levels_not_fitting'])}; between units {v['value']['between_units']['least_clearance_mm']:.1f} mm", v["criterion"]])
        else:
            gr.append([k, "pass" if v["pass"] else "FAIL", str(v.get("value"))[:80], str(v.get("criterion"))[:90]])
    L.append(_t(["gate", "result", "value", "criterion"], gr))
    L.append("\n## 5. Gutter: room with round 2's back tendons and with them moved out (diameter, mm)\n")
    L.append(_t(["level", "with tendons", "limit", "tendons moved", "limit", "gain", "fe unit fits at 1200 with tendons moved"],
                [[n, v["gutter"]["room_d_mm"], v["gutter"].get("limit", ""), v["gutter_no_back_tendon"]["room_d_mm"], v["gutter_no_back_tendon"].get("limit", ""),
                  v["gain_mm"], o["gutter_tendon_study"]["fe_fits_at_1200_with_back_tendons_moved"][n]] for n, v in o["gutter_tendon_study"]["room"].items()]))
    L.append("\n## 6. Rod bundle behind the laminae (1200 N, EI = K x pitch; limits unsourced)\n")
    rr = []
    for mat, rows_ in o["rods"].items():
        for r in rows_:
            rr.append([mat, r["level"], r["d_mm"], r["limit"], r["rods"], r["bundle_area_mm2"], r["side_over_side_target"]])
    L.append(_t(["material", "level", "rod d", "d set by", "rods", "bundle area mm2", "side stiffness / side target"], rr))
    L.append("\nGutter area for comparison: two cylinders of the gutter room diameter (table 5) give pi/2 d^2 mm2.\n")
    L.append("\n## 7. Arms, volume and mass of the fitting units (1200 N)\n")
    ar = []
    for n, v in o["arms_and_volume"].items():
        for key, a in v.items():
            ar.append([n, key, a["force_max_n"], a["arm_len_mm"], a["moment_nm"], a["arm_h_al_mm"], a["arm_h_petg_mm"], a["volume_ml"], a["segment"] or "none", a["mass_g"]])
    L.append(_t(["level", "axis", "force max", "arm length", "moment N m", "6061 arm depth (12 wide)", "PETG depth", "volume mL", "Harmonia segment", "mass g"], ar))
    L.append(f"\nClaim: {ss['harmonia_volume_claim_ml']['total']:.0f} mL total (`spring_set.json harmonia_volume_claim_ml`); mass {ss['added_mass_g']:.0f} g (estimate); "
             f"parts {ss['parts_count']['total']}. Least clearance between units {o['g4_between_units']['least_clearance_mm']:.1f} mm ({o['g4_between_units']['pair']}).\n")
    L.append("\n## 8. Levers named\n")
    for lv in ss["levers_named"]:
        L.append(f"- {lv['lever']}. Buys: {lv['buys']}. Costs: {lv['costs']}. ({lv['source']})")
    (DATA / "spring_fit2_tables.md").write_text("\n".join(L) + "\n", encoding="utf-8")


# ======================================================================================================== figures

def _units_for_fig(name, r):
    out = []
    for key in ("fe", "lb"):
        u = r.get(key)
        if u:
            mls = [u["ml_mm"], -u["ml_mm"]] if u["pair"] else [u["ml_mm"]]
            for ml in mls:
                out.append({"ap": u["ap_mm"], "ml": ml, "od": u["unit_od_mm"], "n0": u["eye_lo"], "n1": u["eye_hi"],
                            "label": f"{'fwd/back' if key == 'fe' else 'side'} {u['site']} {u['unit_od_mm']:.0f}x{u['unit_len_mm']:.0f}", "fits": True,
                            "color": "tab:blue" if key == "fe" else "tab:green"})
        else:
            for site, b in r["misses"].get(key, {}).items():
                if site not in ("front", "side0") or "unit_od_mm" not in b:
                    continue
                mls = [b["ml"], -b["ml"]] if site == "side0" else [b["ml"]]
                for ml in mls:
                    n0 = r.get("_n_lo", -30.0)
                    out.append({"ap": b["ap"], "ml": ml, "od": b["unit_od_mm"], "n0": None, "len": b["unit_len_mm"] + max(b["stroke_mm"]),
                                "span": b["span_mm"], "label": f"{'fwd/back' if key == 'fe' else 'side'} {site} NEEDS {b['unit_od_mm']:.0f}x{b['unit_len_mm']:.0f}"
                                f" (+{b['len_over_mm']:.0f} long, {b['od_short_mm']:.0f} fat)", "fits": False, "color": "tab:red"})
    return out


def make_figures(res, rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle
    FIG.mkdir(parents=True, exist_ok=True)
    geos = res["geos"]
    for name in FOCUS:
        g = geos[name]
        r = rows[name]
        units = _units_for_fig(name, r)
        P = np.concatenate([g.pts[True], g.pts[False]])[::3]
        fig, ax = plt.subplots(1, 2, figsize=(15, 7.5))
        sel = np.abs(P[:, 2]) < 20
        ax[0].scatter(P[sel, 0], P[sel, 1], s=0.3, c="0.6", label="bone, |ml| < 20 mm")
        sk = g.skin_pts[np.abs(g.skin_pts[:, 2]) < 3]
        ax[0].scatter(sk[:, 0], sk[:, 1], s=1.5, c="k", label="skin (midline)")
        ax[0].scatter(sk[:, 0] - 5 * np.sign(sk[:, 0]), sk[:, 1], s=0.4, c="tab:orange", label="skin - 5 mm (approx., along ap)")
        lo, hi = g.span("span")
        for ui, u in enumerate(units):
            n0 = u["n0"] if u["n0"] is not None else lo
            ln = (u["n1"] - u["n0"]) if u["n0"] is not None else u["len"]
            ax[0].add_patch(Rectangle((u["ap"] - u["od"] / 2, n0), u["od"], ln, fill=False, ec=u["color"], lw=1.8, ls="-" if u["fits"] else "--"))
            lab = u["label"] + (f" (ml {u['ml']:+.0f})" if abs(u["ml"]) > 0.5 else "")
            ax[0].annotate(lab, (u["ap"] + u["od"] / 2 + 1, n0 + ln / 2 + 7 * (ui - (len(units) - 1) / 2)), fontsize=7.5, color=u["color"])
        ax[0].plot([g.shift], [0], "r+", ms=14, mew=2)
        ax[0].annotate("pivot", (g.shift + 1, 1), color="r", fontsize=9)
        ax[0].set_xlim(-80, 140); ax[0].set_ylim(-60, 60); ax[0].set_aspect("equal")
        ax[0].set_xlabel("ap, mm (front to the right)"); ax[0].set_ylabel("n, mm (up)")
        ax[0].set_title(f"{name} side view (level frame)")
        ax[0].legend(loc="lower left", fontsize=8, markerscale=6)
        sel = np.abs(P[:, 1]) < 6
        ax[1].scatter(P[sel, 2], P[sel, 0], s=0.3, c="0.6", label="bone, |n| < 6 mm")
        sk = g.skin_pts[np.abs(g.skin_pts[:, 1]) < 3]
        ax[1].scatter(sk[:, 2], sk[:, 0], s=1.5, c="k", label="skin")
        for k, (ta, tm) in g.tendons.items():
            ax[1].add_patch(Circle((tm, ta), 3.0, color="purple", alpha=0.6))
        ax[1].annotate("tendon tubes (purple)", (40, -60), color="purple", fontsize=8)
        for u in units:
            ax[1].add_patch(Circle((u["ml"], u["ap"]), u["od"] / 2, fill=False, ec=u["color"], lw=1.8, ls="-" if u["fits"] else "--"))
        ax[1].set_xlim(-110, 110); ax[1].set_ylim(-80, 140); ax[1].set_aspect("equal")
        ax[1].set_xlabel("ml, mm (right to the right)"); ax[1].set_ylabel("ap, mm (front up)")
        ax[1].set_title(f"{name} top view\nblue fwd/back, green side, dashed = needed but does not fit", fontsize=10)
        ax[1].legend(loc="lower left", fontsize=8, markerscale=6)
        fig.tight_layout()
        fig.savefig(FIG / f"spring_fit2_{name.replace('/', '-')}.png", dpi=110)
        plt.close(fig)
    # whole column, world sagittal
    fig, ax = plt.subplots(figsize=(9, 12))
    for o in res["objs"]:
        s_ = o["s"][::4]
        sel = (np.abs(s_[:, 2]) < 20) & (s_[:, 1] > 900) & (s_[:, 1] < 1300) & (s_[:, 0] > -150) & (s_[:, 0] < 200)
        ax.scatter(s_[sel, 0], s_[sel, 1], s=0.2, c="0.65")
    sk = res["skin"]["s"]
    sel = (np.abs(sk[:, 2]) < 3) & (sk[:, 1] > 900) & (sk[:, 1] < 1300)
    ax.scatter(sk[sel, 0], sk[sel, 1], s=1.5, c="k", label="skin, midline")
    for name, r in rows.items():
        g = geos[name]
        for u in _units_for_fig(name, r):
            lo, hi = g.span("span")
            n0 = u["n0"] if u["n0"] is not None else lo
            ln = (u["n1"] - u["n0"]) if u["n0"] is not None else u["len"]
            corners = np.array([[u["ap"] - u["od"] / 2, n0, 0], [u["ap"] + u["od"] / 2, n0, 0], [u["ap"] + u["od"] / 2, n0 + ln, 0],
                                [u["ap"] - u["od"] / 2, n0 + ln, 0], [u["ap"] - u["od"] / 2, n0, 0]])
            w = to_world(g, corners)
            ax.plot(w[:, 0], w[:, 1], color=u["color"], lw=1.4, ls="-" if u["fits"] else "--")
        c = to_world(g, [0, 0, 0])
        ax.annotate(name, (c[0] - 95, c[1]), fontsize=8)
    ax.set_aspect("equal"); ax.set_xlim(-150, 200); ax.set_ylim(900, 1300)
    ax.set_xlabel("x, mm (anterior to the right)"); ax.set_ylabel("y, mm (up)")
    ax.set_title("T9 to sacrum, side view\nblue fwd/back units, green side units (projected), dashed = needed, does not fit", fontsize=10)
    ax.legend(loc="lower left", markerscale=6)
    fig.tight_layout()
    fig.savefig(FIG / "spring_fit2_column.png", dpi=110)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-figures", action="store_true")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args(argv)
    res = run(quick=a.quick, figures=not a.no_figures)
    out, ss = write_outputs(res, figures=not a.no_figures)
    print("verdict", ss["verdict"])
    return res, out, ss


if __name__ == "__main__":
    main()
