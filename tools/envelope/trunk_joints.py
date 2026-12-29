"""Trunk joint centres placed in the unmoved sculpt from surface landmarks (record 0040, proposed; `fy envelope trunk-joints`).

The sculpt is never moved to meet a joint. The joints are placed inside it:
- CJC and the thorax axis: Dumas et al. 2015 Table 1 (female) gives C7 and the suprasternale (SUP) in the thorax segment frame (origin the CJC, Y along TJC to CJC). Both are
  surface landmarks of the reference women (McConville et al. 1980 / Young et al. 1983 marked them on the skin). C7 is read on the sculpt's back midline at the ANSUR II
  female cervicale height, SUP on its front midline at the ANSUR II suprasternale height; the two-point similarity (rotation, uniform scale, translation) that carries the
  table's pair onto the sculpt's pair places the CJC (the image of the origin) and the thorax axis (the image of Y). The scale is the sculpt's thorax depth over the table's,
  which is how Reed et al. 1999 type regressions use the depth (Dumas 2015 p.114: the TJC at 53% of the C7-to-SUP depth).
- TJC: the CJC less the sheet's thorax length along that axis. The sheet sets every length (ADR 0007 D1).
- LJC: the model's own, in the design stance (Dumas 2007 pelvis, ADR 0038 scale, ADR 0004 tilt), relative to the hip line. The hip line's anterior-posterior position is the
  registration's: in the unmoved sculpt the model's HJC sits 21 mm anterior of the hip-plane section centroid (adr-0048 D1, +-8 mm), and that point is the one the shear puts
  on the knee section's vertical.
- Head and neck axis: the CJC to the sculpt's vertex (Dumas's head frame runs CJC to head vertex).
The abdomen axis is LJC to TJC. The model can take these directions (the sculpt stance: pose offsets on the existing lsj, tj and cj joints) but keeps its lengths, so the
abdomen's measured length against the sheet's is the closure. MSR10 (Table 1, abdomen frame) predicted from the placed TJC and abdomen axis is checked against the sculpt's back
skin, and its height against the ANSUR II tenth-rib height: independent checks on the placement.

Frame: the sagittal plane, x anterior from the hip line, z up from the HJC, mm (the trunk_offsets frame). The trunk is slope 1 above the HJC node and carries the HJC's
constant shear, so a sculpt point maps to it by two constants.
Uncertainty: Monte Carlo over the ANSUR II SDs of the three landmark heights, the registration's HJC height SD and the design tilt's SD (ADR 0004: 3.90 deg over 17 static
trials). Not in it, because nothing publishes them: the reference women's spread about Dumas's mean landmark positions, the hip line's anterior-posterior error, and how far the
MakeHuman posture is a real standing posture.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy import ndimage

from . import features, masses, offsets, register, trial

RESULT_PATH = "data/envelope/trunk_joints.json"
SCHEMA = "trunk-joints/1"
MC_N, MC_SEED = 200, 0                 # ADR 0007 D3
RASTER_MM = 2.0                        # the whole-body raster of trunk.py (memo 32)
SHELL_MM = 5.0                         # ADR 0007 D4: the design shell t
TILT_SD_DEG = 3.90                     # ADR 0004: Dumas-frame static pelvic tilt, SD over the 17 static trials
STATURE_TOL_MM = 3.0                   # ADR 0038 decision 4: the built model's top of head within 3 mm of the stature
MESH = "data/makehuman/freyja-body-v4.obj"

# The gates are fixed here before the first run on the sculpt; each limit's reason is in GATES.
GATES = {
    "G1_joints_inside_the_shell": "the model's LJC, TJC and CJC in the sculpt stance each lie inside the sculpt's horizontal section with at least the design shell t = 5 mm "
                                  "of margin (ADR 0007 D4): a joint outside the inner envelope cannot carry hardware",
    "G2_cjc_height_agrees_with_the_anchor": "the landmark CJC's height within 1 SD of the decided CJC anchor (ANSUR II cervicale less the Dumas C7 offset, memo 34; SD the "
                                            "ANSUR II cervicale SD x sculpt stature): two placements from the same table must agree within the anchor's own uncertainty",
    "G3_abdomen_length_closes": "the abdomen's measured length (model LJC to landmark TJC) within 2 Monte Carlo SDs of the sheet's: otherwise the sculpt's trunk length "
                                "disagrees with the sheet beyond what the inputs explain, and a re-sculpt (nape-to-waist / waist-to-hip targets) is the remedy, not the stance",
    "G4_msr10_on_the_back_skin": "MSR10 predicted from the placed TJC and abdomen axis within 2 Monte Carlo SDs (floor 2 mm, one raster voxel) of the sculpt's back "
                                 "skin: Table 1's abdomen landmark must land on the surface it was measured on",
    "G5_stance_within_joint_ranges": "the sculpt stance's lumbosacral offset within the model's lsj_fe range (the tj and cj joints have none yet): the stance must be reachable",
    "G6_stature_in_the_sculpt_stance": "the model's vertex in the sculpt stance (upright, soles flat) within 3 mm of the stature (ADR 0038 decision 4)",
}


# ---- geometry helpers --------------------------------------------------------------------------------------------------------------------------

def unit_from_tilt(deg: float) -> np.ndarray:
    """The long axis tilted `deg` forward of vertical, (x anterior, z up)."""
    a = math.radians(deg)
    return np.array([math.sin(a), math.cos(a)])


def tilt_deg(v) -> float:
    """Forward tilt of the direction v = (x, z) from vertical, degrees, top forward positive."""
    return math.degrees(math.atan2(float(v[0]), float(v[1])))


def fit_thorax(c7, sup, table_c7, table_sup) -> dict:
    """The similarity (rotation, uniform scale, translation) carrying the table's (C7, SUP), in the thorax frame (X anterior, Y up, origin the CJC), onto the sculpt's
    (x anterior, z up). Returns the CJC (image of the origin), the thorax axis (image of Y, unit), its forward tilt and the scale."""
    a, b = complex(*table_c7), complex(*table_sup)
    p, q = complex(*c7), complex(*sup)
    w = (q - p) / (b - a)
    t = p - w * a
    ax = w * 1j / abs(w)
    axis = np.array([ax.real, ax.imag])
    return {"cjc": np.array([t.real, t.imag]), "axis": axis, "tilt_deg": tilt_deg(axis), "scale": abs(w)}


def midline_segments(V, F) -> np.ndarray:
    """The sculpt's midsagittal section (y = 0) as segments (n, 2, 2) of (x, z): each triangle that crosses the plane contributes one."""
    out = []
    for tri in V[F]:
        pts = [p[[0, 2]] for p in tri if p[1] == 0.0]                                       # vertices on the plane (the base mesh has a row of them)
        for i in range(3):
            a, b = tri[i], tri[(i + 1) % 3]
            ya, yb = a[1], b[1]
            if ya * yb < 0:
                t = ya / (ya - yb)
                pts.append((a + (b - a) * t)[[0, 2]])
        uniq = []
        for p in pts:
            if not any(np.allclose(p, u) for u in uniq):
                uniq.append(p)
        if len(uniq) == 2:
            out.append(uniq)
    return np.array(out, float).reshape(-1, 2, 2)


def skin_x(segs, z: float, side: str) -> float:
    """The posterior-most ('back') or anterior-most ('front') crossing of the midline section with the horizontal at height z."""
    za, zb = segs[:, 0, 1], segs[:, 1, 1]
    m = (np.minimum(za, zb) <= z) & (np.maximum(za, zb) >= z) & (za != zb)
    if not m.any():
        raise ValueError(f"the midline section has no skin at z = {z:.1f} mm")
    s = segs[m]
    t = (z - s[:, 0, 1]) / (s[:, 1, 1] - s[:, 0, 1])
    x = s[:, 0, 0] + (s[:, 1, 0] - s[:, 0, 0]) * t
    return float(x.min() if side == "back" else x.max())


def section_margin(inside, origin_xy, h, point_xy) -> float:
    """Signed distance (mm, positive inside) from a point to the boundary of a horizontal section given as an inside mask on a grid of pitch h (origin the corner of cell 0, 0)."""
    i = int(np.floor((point_xy[0] - origin_xy[0]) / h))
    j = int(np.floor((point_xy[1] - origin_xy[1]) / h))
    if not (0 <= i < inside.shape[0] and 0 <= j < inside.shape[1]):
        return float("-inf")
    if inside[i, j]:
        return float(ndimage.distance_transform_edt(inside)[i, j] * h)
    return -float(ndimage.distance_transform_edt(~inside)[i, j] * h)


def chain(ljc, tjc_landmark, u_thorax, u_head, lengths: dict) -> dict:
    """The model's trunk with the sheet's lengths along the sculpt's directions: abdomen LJC towards the landmark TJC, then the thorax and head axes. The closure is the sheet's
    abdomen length less the measured LJC-to-landmark-TJC distance (positive: the sheet's abdomen is longer than the sculpt's)."""
    ljc = np.asarray(ljc, float)
    d = np.asarray(tjc_landmark, float) - ljc
    measured = float(np.hypot(*d))
    u_ab = d / measured
    tjc = ljc + lengths["abdomen"] * u_ab
    cjc = tjc + lengths["thorax"] * np.asarray(u_thorax, float)
    top = cjc + lengths["head_neck"] * np.asarray(u_head, float)
    return {"ljc": ljc, "tjc": tjc, "cjc": cjc, "top": top, "u_abdomen": u_ab, "abdomen_measured_mm": measured, "closure_mm": lengths["abdomen"] - measured}


def tjc_from_back(segs, fr, ljc, z_rr10, msr, rr, start, iters=100, tol=1e-9) -> np.ndarray:
    """The second TJC estimate (record 0040 open item 1), in the trunk frame. Dumas 2015 Table 1 puts RR10 (the 10th rib, the landmark ANSUR II's tenth-rib height measures)
    and MSR10 (the spine at the 10th rib, on the back skin) in the abdomen frame (origin TJC, Y towards the TJC from the LJC). RR10's height fixes the TJC's height; MSR10 on the
    sculpt's back midline fixes its x. The abdomen axis depends on the TJC, so the two are solved by fixed-point iteration from `start`. `msr` and `rr` are the table's (X, Y),
    already scaled; `z_rr10` is in the trunk frame."""
    ljc = np.asarray(ljc, float)
    t = np.asarray(start, float)
    for _ in range(iters):
        d = t - ljc
        u = d / np.hypot(*d)
        X = np.array([u[1], -u[0]])
        tz = z_rr10 - (rr[0] * X[1] + rr[1] * u[1])
        mz = tz + msr[0] * X[1] + msr[1] * u[1]
        tx = skin_x(segs, mz - fr["dz"], "back") + fr["dx"] - (msr[0] * X[0] + msr[1] * u[0])
        new = np.array([tx, tz])
        if np.hypot(*(new - t)) < tol:
            return new
        t = new
    raise ValueError("the back-landmark TJC did not converge")


def combine_weight(var1: float, var2: float, cov: float) -> tuple[float, float]:
    """The least-variance weight w on the first of two correlated estimates of one quantity (w x1 + (1 - w) x2), and the combined variance."""
    den = var1 + var2 - 2.0 * cov
    w = (var2 - cov) / den
    return float(w), float(w * w * var1 + (1 - w) ** 2 * var2 + 2 * w * (1 - w) * cov)


# ---- the model side ---------------------------------------------------------------------------------------------------------------------------

def model_lengths(model) -> dict:
    import mujoco
    pos = lambda n: model.body_pos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, n)] * 1000.0  # noqa: E731
    site = model.site_pos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, "site_vertex")] * 1000.0
    return {"abdomen": float(pos("abdomen")[2]), "thorax": float(pos("thorax")[2]), "head_neck": float(site[2])}


def stance_pose(angles: dict) -> dict:
    """leanpose pose parameters for segment tilts (degrees forward of vertical, world, upright stance): the pelvis tilt as in ADR 0004 (hips flexed by it, thighs plumb),
    then each trunk joint takes the difference between its two segments."""
    t = angles["pelvis_tilt_deg"]
    return {"pelvic_tilt_deg": t, "lsj_fe_deg": angles["abdomen_deg"] - t, "tj_fe_deg": angles["thorax_deg"] - angles["abdomen_deg"],
            "cj_fe_deg": angles["head_neck_deg"] - angles["thorax_deg"]}


def stance_qpos(model, pose: dict, lean: bool = False) -> np.ndarray:
    lp = offsets._leanpose()
    offs = lp.pose_offsets(model, pose)
    if lean:
        return np.array(lp.solve_lean(model, 0.0, offsets.FEET, offs).qpos, float)
    return np.array(lp.solve_lean(model, None, offsets.FEET, offs, ankle_rad=0.0).qpos, float)


def head_top(model, qpos) -> np.ndarray:
    """The vertex site relative to the right HJC, (x, z) mm, and its height above the floor as a third value."""
    import mujoco
    d = mujoco.MjData(model)
    d.qpos[:] = qpos
    mujoco.mj_forward(model, d)
    v = d.site_xpos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, "site_vertex")] * 1000.0
    h = d.xpos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "thigh_right")] * 1000.0
    return np.array([v[0] - h[0], v[2] - h[2], v[2]])


# ---- the run ------------------------------------------------------------------------------------------------------------------------------------

def _frame(inp, reg):
    """Constants that carry a sculpt point (mesh frame: x anterior, z above the sole) into the trunk frame (x from the hip line, z from the HJC), above the HJC node."""
    return {"dx": float(reg.shear.dx[2]) - float(reg.target_xy[0]), "dz": -float(reg.mesh_nodes["hjc"])}


def _msr10(segs, fr, ljc, tjc, msr):
    """MSR10 predicted from a TJC with the abdomen axis from the LJC, and its x less the sculpt's back skin at its height."""
    d = np.asarray(tjc, float) - ljc
    u = d / np.hypot(*d)
    X = np.array([u[1], -u[0]])                                                            # the abdomen frame's X: Y turned 90 degrees forward
    p = tjc + msr[0] * X + msr[1] * u
    return p, float(p[0] - (skin_x(segs, p[1] - fr["dz"], "back") + fr["dx"]))


def _place(segs, fr, z_c7, z_sup, z_rr10, ljc, vertex, lengths, table, s_ab) -> dict:
    """One placement's two TJC estimates; heights in the mesh frame, results in the trunk frame. Estimate 1 hangs from the neck fit; estimate 2 sits on the back landmarks."""
    c7 = np.array([skin_x(segs, z_c7, "back") + fr["dx"], z_c7 + fr["dz"]])
    sup = np.array([skin_x(segs, z_sup, "front") + fr["dx"], z_sup + fr["dz"]])
    th = table["segments"]["thorax"]["landmarks"]
    fit = fit_thorax(c7, sup, np.array(th["C7"][:2], float), np.array(th["SUP"][:2], float))
    tjc1 = fit["cjc"] - lengths["thorax"] * fit["axis"]
    u_hd = (vertex - fit["cjc"]) / np.hypot(*(vertex - fit["cjc"]))
    ab = table["segments"]["abdomen"]["landmarks"]
    msr = np.array(ab["MSR10"][:2], float) * s_ab
    rr = np.array(ab["RR10"][:2], float) * s_ab
    tjc2 = tjc_from_back(segs, fr, ljc, z_rr10 + fr["dz"], msr, rr, start=tjc1)
    msr10, resid = _msr10(segs, fr, ljc, tjc1, msr)
    return {"c7": c7, "sup": sup, "fit": fit, "ljc": ljc, "tjc_neck": tjc1, "tjc_back": tjc2, "u_head": u_hd, "msr10": msr10, "msr10_skin_residual_mm": resid}


def _finish(pl, tjc, lengths) -> dict:
    """The chain and segment tilts with the combined TJC. The thorax's tilt is the placed joints' own line, TJC to CJC; it was the C7-SUP fit's axis, which kept 3.8 deg when
    record 0040 moved the TJC and left the joints leaning 1.05 (memo 154)."""
    ch = chain(pl["ljc"], tjc, pl["fit"]["axis"], pl["u_head"], lengths)
    return {**pl, "tjc_landmark": np.asarray(tjc, float), "chain": ch,
            "angles": {"abdomen_deg": tilt_deg(ch["u_abdomen"]), "thorax_deg": tilt_deg(pl["fit"]["cjc"] - np.asarray(tjc, float)), "head_neck_deg": tilt_deg(pl["u_head"])}}


def _ljc(snap_hjc_ahead, ljc_above, tilt):
    a = math.radians(tilt)
    x, z = -snap_hjc_ahead, ljc_above
    return np.array([x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)])


def _stats(v) -> dict:
    v = np.asarray(v, float)
    return {"mean": float(v.mean()), "sd": float(v.std(ddof=1)), "p2_5": float(np.percentile(v, 2.5)), "p97_5": float(np.percentile(v, 97.5))}


def evaluate_gate(name: str, row: dict) -> bool:
    m, lim = row["measured"], row["limit"]
    if name == "G1_joints_inside_the_shell":
        return min(m.values()) >= lim
    if name == "G5_stance_within_joint_ranges":
        return lim[0] <= m <= lim[1]
    return abs(m) <= lim


def _r(o, nd=3):
    if isinstance(o, dict):
        return {k: _r(v, nd) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_r(v, nd) for v in o]
    if isinstance(o, np.ndarray):
        return [_r(float(v), nd) for v in o]
    if isinstance(o, (float, np.floating)):
        return round(float(o), nd)
    return o


def run(root: Path, mesh_path=None, n=MC_N, seed=MC_SEED, model_path=None) -> dict:
    root = Path(root)
    mesh_path = Path(mesh_path) if mesh_path else root / MESH
    inp = trial.load_inputs(root, mesh_path)
    sh = inp.sheet
    feats = trial.find_features(inp)
    reg = trial.make_registration(inp, feats, "chords")
    table = masses.load_dumas_table1(root)
    snap = register.sheet.read_snapshot(root / "params/snapshot.csv")
    tilt = float(snap["stand_pelvis_tilt_deg"])
    model = offsets.load_model(model_path)
    L = model_lengths(model)
    fr = _frame(inp, reg)
    segs = midline_segments(inp.V, inp.F)
    S = inp.stature_mesh
    lm = inp.ansur["landmarks"]
    z = {k: lm[k]["ratio"]["mean"] * S for k in ("cervicale", "suprasternale", "tenth_rib")}
    sd = {k: lm[k]["ratio"]["sd"] * S for k in z}
    top_i = int(np.argmax(inp.V[:, 2]))
    vertex = np.array([inp.V[top_i, 0] + fr["dx"], inp.V[top_i, 2] + fr["dz"]])
    base = offsets.sim_stack(model, offsets.stance_qpos(model, tilt))
    zero = offsets.sim_stack(model, offsets.zero_qpos(model))
    hjc_ahead, ljc_above = -zero["ljc"]["x"], zero["ljc"]["z"]
    ljc = _ljc(hjc_ahead, ljc_above, tilt)
    if not np.allclose(ljc, [base["ljc"]["x"], base["ljc"]["z"]], atol=1e-6):
        raise register.StopAndAsk("the design stance's LJC is not the pelvis rotated about the HJC by the tilt")
    s_ab = L["abdomen"] / float(table["reference_length_mm"]["abdomen"])
    nom = _place(segs, fr, z["cervicale"], z["suprasternale"], z["tenth_rib"], ljc, vertex, L, table, s_ab)

    # Monte Carlo
    rng = np.random.default_rng(seed)
    dz_c7, dz_sup, dz_h = (rng.standard_normal(n) * s for s in (sd["cervicale"], sd["suprasternale"], reg.sigmas["hjc"]))
    tilts = tilt + TILT_SD_DEG * rng.standard_normal(n)
    dz_rr = rng.standard_normal(n) * sd["tenth_rib"]                     # drawn last, so the draws above are those of the one-estimate run
    raw = []
    for a, b, c, t, e in zip(dz_c7, dz_sup, dz_h, tilts, dz_rr):
        lj = _ljc(hjc_ahead, ljc_above, t) + np.array([0.0, c])          # an HJC node higher in the mesh by c lowers every landmark relative to it by c: the same as the LJC rising by c
        raw.append(_place(segs, fr, z["cervicale"] + a, z["suprasternale"] + b, z["tenth_rib"] + e, lj, vertex, L, table, s_ab))

    # the two TJC estimates combined coordinate by coordinate with the least-variance weights of their Monte Carlo covariance (record 0040 open item 1)
    e1 = np.array([d["tjc_neck"] for d in raw])
    e2 = np.array([d["tjc_back"] for d in raw])
    comb = {}
    for i, ax in enumerate(("x", "z")):
        c = np.cov(e1[:, i], e2[:, i], ddof=1)
        w, var = combine_weight(c[0, 0], c[1, 1], c[0, 1])
        comb[ax] = {"weight_on_neck_estimate": w, "sd_neck_mm": float(math.sqrt(c[0, 0])), "sd_back_mm": float(math.sqrt(c[1, 1])),
                    "correlation": float(c[0, 1] / math.sqrt(c[0, 0] * c[1, 1])), "sd_combined_mm": float(math.sqrt(var))}
    wv = np.array([comb["x"]["weight_on_neck_estimate"], comb["z"]["weight_on_neck_estimate"]])
    mix = lambda d: wv * d["tjc_neck"] + (1.0 - wv) * d["tjc_back"]  # noqa: E731
    nom = _finish(nom, mix(nom), L)
    draws = [_finish(d, mix(d), L) for d in raw]
    mc = {"n": n, "seed": seed,
          "tjc_neck_x_mm": _stats(e1[:, 0]), "tjc_neck_z_mm": _stats(e1[:, 1]), "tjc_back_x_mm": _stats(e2[:, 0]), "tjc_back_z_mm": _stats(e2[:, 1]),
          "cjc_x_mm": _stats([d["fit"]["cjc"][0] for d in draws]), "cjc_z_mm": _stats([d["fit"]["cjc"][1] for d in draws]),
          "tjc_x_mm": _stats([d["tjc_landmark"][0] for d in draws]), "tjc_z_mm": _stats([d["tjc_landmark"][1] for d in draws]),
          "abdomen_deg": _stats([d["angles"]["abdomen_deg"] for d in draws]), "thorax_deg": _stats([d["angles"]["thorax_deg"] for d in draws]),
          "head_neck_deg": _stats([d["angles"]["head_neck_deg"] for d in draws]), "abdomen_measured_mm": _stats([d["chain"]["abdomen_measured_mm"] for d in draws]),
          "msr10_skin_residual_mm": _stats([d["msr10_skin_residual_mm"] for d in draws]), "msr10_z_mm": _stats([d["msr10"][1] for d in draws]),
          "thorax_scale": _stats([d["fit"]["scale"] for d in draws])}

    # the sculpt stance in the model
    angles = {"pelvis_tilt_deg": tilt, **nom["angles"]}
    pose = stance_pose(angles)
    lp = offsets._leanpose()
    import mujoco
    lsj_range = [float(v) for v in np.degrees(model.jnt_range[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "lsj_fe")])]
    lsj_q = float(np.degrees(lp.pose_offsets(model, pose)["lsj_fe"]))
    reachable = lsj_range[0] <= lsj_q <= lsj_range[1]
    q = stance_qpos(model, pose) if reachable else None
    stack = offsets.sim_stack(model, q) if reachable else None
    top = head_top(model, q) if reachable else None

    # skin margins in the sculpt's horizontal sections
    raster = features.BodyRaster(inp.V, inp.F, S + 10.0, h=RASTER_MM)
    o = raster.o

    def margin(p):
        layer = raster.layer(p[1] - fr["dz"])
        return section_margin(layer, (o[0], o[1]), raster.h, (p[0] - fr["dx"], 0.0))
    model_pts = {k: np.array([stack[k]["x"], stack[k]["z"]]) for k in ("ljc", "tjc", "cjc")} if reachable else {}
    margins = {k: margin(p) for k, p in model_pts.items()}
    design_pts = {k: np.array([base[k]["x"], base[k]["z"]]) for k in ("ljc", "tjc", "cjc")}
    design_margins = {k: margin(p) for k, p in design_pts.items()}
    zero_pts = {k: np.array([zero[k]["x"], zero[k]["z"]]) for k in ("ljc", "tjc", "cjc")}
    zero_margins = {k: margin(p) for k, p in zero_pts.items()}

    anchor_cjc_z = z["cervicale"] - (table["segments"]["thorax"]["landmarks"]["C7"][1] * sh.thorax_length_mm / float(table["reference_length_mm"]["thorax"])) + fr["dz"]
    sd_ab = mc["abdomen_measured_mm"]["sd"]
    gates = {
        "G1_joints_inside_the_shell": {"measured": {k: v for k, v in margins.items()} if reachable else {"unreachable": float("-inf")}, "limit": SHELL_MM},
        "G2_cjc_height_agrees_with_the_anchor": {"measured": float(nom["fit"]["cjc"][1] - anchor_cjc_z), "limit": float(sd["cervicale"])},
        "G3_abdomen_length_closes": {"measured": float(nom["chain"]["closure_mm"]), "limit": float(2.0 * sd_ab)},
        "G4_msr10_on_the_back_skin": {"measured": float(nom["msr10_skin_residual_mm"]), "limit": float(max(2.0 * mc["msr10_skin_residual_mm"]["sd"], RASTER_MM))},
        "G5_stance_within_joint_ranges": {"measured": lsj_q, "limit": lsj_range},
        "G6_stature_in_the_sculpt_stance": {"measured": float(top[2] - sh.stature_mm) if reachable else float("inf"), "limit": STATURE_TOL_MM},
    }
    for k, g in gates.items():
        g["why"] = GATES[k]
        g["pass"] = bool(evaluate_gate(k, _r(g)))
    h = hashlib.sha256()
    h.update(np.round(inp.V, 4).tobytes())
    h.update(json.dumps(table, sort_keys=True).encode())
    h.update(json.dumps({k: snap[k] for k in sorted(snap)}, sort_keys=True, default=str).encode())
    h.update(json.dumps({"n": n, "seed": seed, "L": L, "hip_ap_mm": reg.hip_ap_offset_mm}, sort_keys=True).encode())     # adr-0048 D1: the hip line's AP place sets the frame's dx
    res = {
        "schema": SCHEMA,
        "generated_by": "fy envelope trunk-joints; do not edit, rerun",
        "inputs": f"mesh, snapshot, model, ANSUR II ratios, Dumas 2015 Table 1 (inputs sha256:{h.hexdigest()[:12]})",
        "mesh_file": inp.mesh_label,
        "frame": "sagittal plane; x anterior from the hip line (the model's HJC x, the registration's knee-section vertical), z up from the HJC; mm; the trunk_offsets frame",
        "sources": {
            "thorax_landmarks": "Dumas, Robert, Cheze, Verriest 2015, Int. Biomech. 2:113-118, Table 1 female: C7 (-61, 28), SUP (49, -35) in the thorax frame, origin CJC; MSR10 (-53, -1) in the abdomen frame, origin TJC; means only, no SD printed",
            "landmark_heights": "ANSUR II female cervicale, suprasternale and tenth-rib height ratios (data/ansur2/ratios.json) x sculpt stature",
            "lengths": "the sheet through the model (abdomen, thorax, head and neck)",
            "ljc": "the model in the design stance (ADR 0004 tilt, snapshot stand_pelvis_tilt_deg)",
        },
        "inputs_used": {"stature_mesh_mm": S, "landmark_heights_mesh_mm": z, "landmark_height_sd_mm": sd, "hjc_height_sd_mm": float(reg.sigmas["hjc"]), "pelvis_tilt_deg": tilt,
                        "pelvis_tilt_sd_deg": TILT_SD_DEG, "lengths_mm": L, "frame_constants_mm": fr, "mesh_sole_z_mm": float(inp.z_sole_mm), "mesh_y_mid_mm": float(inp.y_mid), "vertex_index": top_i, "vertex": vertex, "abdomen_table_scale": s_ab,
                        "cjc_anchor_z_mm": anchor_cjc_z},
        "landmarks": {"c7": nom["c7"], "sup": nom["sup"], "msr10_predicted": nom["msr10"], "vertex": vertex},
        "tjc_estimates": {"neck": nom["tjc_neck"], "back": nom["tjc_back"], "back_minus_neck_mm": nom["tjc_back"] - nom["tjc_neck"], "combination": comb,
                          "method": "neck: the CJC less the sheet's thorax length along the C7-SUP fit's axis; back: RR10's height at the ANSUR II tenth-rib height and MSR10 on "
                                    "the sculpt's back midline (Dumas 2015 Table 1, abdomen frame, scaled like MSR10); combined per coordinate with the least-variance "
                                    "weights of the two estimates' Monte Carlo covariance"},
        "placed": {"cjc": nom["fit"]["cjc"], "tjc": nom["tjc_landmark"], "ljc": ljc, "thorax_scale": nom["fit"]["scale"],
                   "thorax_depth_mm": float(np.hypot(*(nom["sup"] - nom["c7"]))), "abdomen_measured_mm": nom["chain"]["abdomen_measured_mm"],
                   "head_neck_measured_mm": float(np.hypot(*(vertex - nom["fit"]["cjc"]))), "msr10_skin_residual_mm": nom["msr10_skin_residual_mm"],
                   "msr10_z_minus_ansur_tenth_rib_mm": float(nom["msr10"][1] - (z["tenth_rib"] + fr["dz"])), "ansur_tenth_rib_sd_mm": sd["tenth_rib"]},
        "angles_deg": angles,
        "sculpt_stance": {"pose": pose, "lsj_fe_qpos_deg": lsj_q, "reachable": reachable,
                          "model_stack": {k: v for k, v in model_pts.items()}, "model_vertex": top, "skin_margin_mm": margins},
        "design_stance": {"stack": design_pts, "skin_margin_mm": design_margins},
        "zero_pose": {"stack": zero_pts, "skin_margin_mm": zero_margins},
        "monte_carlo": mc,
        "gates": gates,
        "not_in_the_error_bar": ["the reference women's spread about Dumas 2015's mean landmark positions (not published)",
                                 "the hip line's anterior-posterior position (adr-0048 D1: the model's HJC 21 mm anterior of the hip-plane section centroid, +-8 mm; the band is not sampled)",
                                 "how far the MakeHuman sculpt's posture is a real standing posture"],
    }
    return _r(res)


def write(res: dict, root: Path) -> Path:
    p = Path(root) / RESULT_PATH
    p.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return p


def format_report(res: dict) -> str:
    p, a, g, mc = res["placed"], res["angles_deg"], res["gates"], res["monte_carlo"]
    lines = [f"trunk joints in the sculpt ({res['mesh_file']}; x from the hip line, z from the HJC, mm)",
             f"  CJC ({p['cjc'][0]:+.1f}, {p['cjc'][1]:.1f}) SD ({mc['cjc_x_mm']['sd']:.1f}, {mc['cjc_z_mm']['sd']:.1f}); TJC ({p['tjc'][0]:+.1f}, {p['tjc'][1]:.1f}); LJC ({p['ljc'][0]:+.1f}, {p['ljc'][1]:.1f})",
             f"  tilts: pelvis {a['pelvis_tilt_deg']:.1f}, abdomen {a['abdomen_deg']:+.1f} (SD {mc['abdomen_deg']['sd']:.1f}), thorax {a['thorax_deg']:+.1f} (SD {mc['thorax_deg']['sd']:.1f}), "
             f"head and neck {a['head_neck_deg']:+.1f} (SD {mc['head_neck_deg']['sd']:.1f}) deg",
             f"  abdomen measured {p['abdomen_measured_mm']:.1f} mm against the sheet's {res['inputs_used']['lengths_mm']['abdomen']:.1f}; thorax depth scale {p['thorax_scale']:.3f}"]
    for k, row in g.items():
        lines.append(f"  {'PASS' if row['pass'] else 'FAIL'} {k}: {row['measured']} against {row['limit']}")
    return "\n".join(lines)
