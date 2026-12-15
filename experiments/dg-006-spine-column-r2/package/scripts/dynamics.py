"""dg-006 ticket D3 (damping, shock, wobble) and D12 (noise, qualitative): first-order linear vibration estimates of the held column.

Entry point: python dynamics.py [--out DIR]  ->  DIR/dynamics.json and DIR/dynamics_tables.md (default package/data; deterministic:
sorted keys, rounded floats, no timestamps).

Inputs, read at run time (never written): package/data/column.json (the column solver's design point per variant, written by column.py),
package/data/reversal.json (walking moments), package/data/levels.json and targets.json through spinelib, sim/models/freyja.xml (MuJoCo).

MODEL (every assumption listed; first-order, linear, one axis at a time)
 1. Inertia. The bodies above the lumbosacral joint (MuJoCo subtree of `abdomen`) at qpos0 (every joint at zero: upright, arms hanging; the
    model has no keyframe). Mass, centre of mass relative to the lsj_fe anchor, inertia tensor about that anchor (parallel axis).
 2. Held column, frozen shares (column.py's lumped model, P1). With the drive shafts held, a block rotation th spreads over the levels by
    their range shares s_i (forward range for pitch, side range for roll). Each tendon group g of stiffness k_g has a share-weighted lever
    lev_g (pitch: back +b, front -f, sides 0; roll: left +s, right -s, pairs 0). The joints squash by g th with
        g = sum_g k_g lev_g / (ka + sum_g k_g),   ka = 1 / sum_i c_i (joints in series),
    each group stretches by e_g th = (lev_g - g) th, and the held rotational stiffness is
        K = sum_g k_g e_g lev_g + sum_i s_i^2 (kj_i + N c_i)                                     [N mm / rad]
    (kj_i = the joint's tilt stiffness; N c_i = the geometric term of column.py: squeeze times path curvature, c = R - gap/4). Strain energy
    per th^2/2: tendons k_g e_g^2, joint squash ka g^2 (split over the series parts by compliance), tilt s_i^2 kj_i, geometric s_i^2 N c_i;
    they sum to K (identity checked in the output). Used unless column.json carries held_stiffness_nm_per_deg (then its value is used and
    the split is scaled to it; recorded as `source`). Cross-check: governing share-weighted moment / column.json's frozen-share nod at the
    design preload (grid point), reported beside it.
 3. Held axial stiffness: joints in series (ka) in parallel with every taut tendon group (a squash of the column slackens every tendon,
    whose far end is held by the drive): K_ax = ka + sum_g k_g. "Joints alone" = ka (a column whose squeeze came from a soft spring).
    Used unless column.json carries held_axial_stiffness_n_per_mm.
 4. Loss factors (hysteretic). Material eta per part (constants); geometric terms carry none [design: conservative, no material strain].
    eta_mix = sum eta_m U_m / sum U_m over material energies (the ticket's strain-energy mix). The damping ratio uses the energy over the
    NET stiffness: zeta = sum eta_m U_m / (2 K_net), K_net = K - m g h (pitch, roll) or K (axial); it equals eta_mix / 2 when the geometric
    and gravity terms vanish (reported both).
 5. Shock (i): 1-DOF base excitation, mass above on K_ax with hysteretic loss eta: |T(f)| = sqrt((1 + eta^2) / ((1 - r^2)^2 + eta^2)),
    r = f / f_n, over 1 to 50 Hz; band average = mean of |T| on a 0.1 Hz grid over the sourced impact band. Pulse: half-sine pelvis
    acceleration of duration tau, equivalent viscous c = 2 zeta sqrt(K m) with zeta = eta / 2 (hysteretic damping is not causal in time;
    the equivalence holds at resonance), block absolute acceleration a = (c z' + K z) / m from the relative coordinate; ratio = peak |a| /
    peak pelvis acceleration. Rotational transient: the same with I about the joint, K_net in the denominator (pelvis pitch or roll about
    the lumbosacral joint, gravity acting on the absolute angle): theta_block / phi_pelvis = (K + i eta K) / (K_net + i eta K - I w^2).
 6. Wobble (ii): inverted pendulum on the held column, f_n = sqrt(K_net / I) / 2 pi. Dynamic magnification at each harmonic (viscous form,
    zeta from 4.): DMF = 1 / sqrt((1 - r^2)^2 + (2 zeta r)^2). Response amplitude = M_walk / K_net x DMF at the step frequency (pitch) or
    the stride frequency (roll), M_walk = reversal.json's p95 walking moment of the governing trunk mode taken as the amplitude [design: an
    upper bound; the file has unsigned per-stride peaks, no spectra]. M_walk is the share-weighted level profile (the generalised moment
    of the frozen-share model); the LSJ value is also given. If M_walk exceeds the moment at which a tendon goes slack (frozen-share,
    linear), the linear estimate is invalid and the row says so; the one-sided stiffness beyond slack is reported.
 7. B pivot friction: Coulomb moment M_f,i per level (column.json friction rows, standing; else mu N r_ball). Energy per cycle at block
    amplitude th0: 4 sum s_i M_f,i th0; equivalent loss factor eta_c = 4 sum s_i M_f,i / (pi K_net th0); zeta_c = eta_c / 2, at 1 deg.
 8. Yaw: only if column.json carries a torsion stiffness (key containing `torsion` or `twist_stiffness`); otherwise skipped and said so.
 9. Not in this estimate: the drives' own impedance (shafts "held" means rigid here; a gearbox or controller compliance in series lowers
    every frequency), the tube-mouth friction (round 1 C2/C22), the soft tissue and skin, the pelvis's own motion coupling (translation
    with rotation), rate dependence of the urethane, nonlinearity of the disc and Hertz laws beyond their tangent at the operating squeeze.
10. Noise (D12): a qualitative table drafted from the mechanics; every row is tagged `qualitative`.
11. Full-solve block (third pass, `full_solve`): the held stiffnesses that column.py's full solver reports at each design point
    (design_points.<name>.detail: held_stiffness_nm_per_deg fe_couple (the smaller of forward and back), side_couple, fe_walking_profile,
    held_axial_stiffness_n_per_mm) and, from leadcheck.json, the same quantities with T9/10..L2/3 sealed (walking configuration) and for
    the carried columns. The frozen-share blocks above stay as the second row. Loss: the frozen-share model's dissipated-energy ratio
    eta_on_K of the same family (energy split assumed unchanged; [design]); zeta = eta_on_K K / (2 K_net). f_n pitch from fe_couple, roll
    from side_couple, axial from the held axial stiffness with the mass above. Walking response: the sealed configuration's walking-profile
    stiffness (block rotation per N m of the walking p95 profile at the LSJ), amplitude = M_lsj / (K_wp - m g h) x DMF(step frequency,
    f_n and zeta of the sealed couple stiffness); the unsealed figure beside it. Selection: the K row uses the cable count that passes
    (design point K_3x4) and the solver's 2/2/1 design point beside it; the frozen-share K model also takes K_3x4's group stiffness.
12. Yaw (full-solve block): per level k_i = disc torsion (column.json torsion_nm_per_rad, D_keyed only) + sum over tendons T r_i^2 / h_i
    (a tendon of tension T at radius r over a level of height h resists twist by T r^2 / h; r = the group lever, side tendons at their
    lever, standing preload), levels in series. B's ring and pivot and K's crown add no number here (B ring torsion not computed; the
    pivot and crown hold twist only by friction): those rows are lower bounds and say so.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import signal

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
DATA = PKG / "data"
REPO = PKG.parents[2]
sys.path.insert(0, str(HERE))
import spinelib as sl  # noqa: E402  (read-only use: levels(), targets())

# ================================================================================================================ constants
C = {
    "g": {"value": 9.81, "src": "standard gravity [design]"},
    "model_xml": {"value": "sim/models/freyja.xml", "src": "sim model (record 0049: mass above the LSJ 29.3 kg)"},
    "mass_check_kg": {"value": 29.3, "src": "decisions/0049-spine-load-basis.md Context (29.3 kg above the LSJ)"},
    "rebound_low": {"value": 0.30, "src": "materials.md U1 (Gallagher rebound, 80A 30 %)"},
    "rebound_high": {"value": 0.50, "src": "materials.md U1 (Gallagher rebound, 85A up to 50 %)"},
    "rebound_to_eta": {"value": "eta = -ln(R) / pi", "src": "materials.md topic 3 note: R ~ exp(-pi tan delta), recalled, unsourced (derived)"},
    "eta_steel_cable": {"value": 0.01, "src": "[design] (ticket dispatch: steel cables about 0.01)"},
    "eta_steel_solid": {"value": 0.01, "src": "[design] hardened steel parts and Hertz contact, same as cable (unsourced)"},
    "eta_petg": {"value": 0.03, "src": "[design] printed PETG, unsourced (dispatch)"},
    "eta_geometric": {"value": 0.0, "src": "[design] squeeze x path-curvature terms store no material strain energy"},
    "impact_band_hz": {"value": [9.0, 25.0], "src": "anatomy-dynamics.md topic 4 (S18 12-25 Hz; S19 9-20 Hz): 9 to 25 Hz"},
    "sweep_hz": {"value": [1.0, 50.0], "src": "[design] dispatch"},
    "band_grid_hz": {"value": 0.1, "src": "[design]"},
    "pulse_ms": {"value": [20.0, 50.0], "src": "[design] dispatch"},
    "pulse_dt_s": {"value": 5e-5, "src": "[design] integration step"},
    "pulse_window_s": {"value": 0.5, "src": "[design] simulated time after the pulse starts"},
    "human_l3_over_shank": {"value": [0.21, 0.30], "src": "anatomy-dynamics.md topic 4 (S18, derived: 0.21 barefoot, 0.30 shod)"},
    "human_trunk_stiffness_nm_per_rad": {"value": 590.0, "src": "anatomy-dynamics.md topic 4 (S25, derived)"},
    "human_trunk_damping_nms_per_rad": {"value": [33.4, 47.8], "src": "anatomy-dynamics.md topic 4 (S25 extension, axial rotation)"},
    "human_disc_loss_angle_deg_1hz": {"value": [3.4, 7.7], "src": "anatomy-dynamics.md topic 5 (S28 Table 2)"},
    "stride_hz": {"value": 1.0, "src": "anatomy-dynamics.md topic 4 (derived from S26: 119 steps/min at 1.4 m/s)"},
    "step_hz": {"value": 2.0, "src": "anatomy-dynamics.md topic 4 (derived from S26)"},
    "harmonics": {"value": 4, "src": "[design] dispatch: up to the 4th"},
    "wobble_amplitude_deg": {"value": 1.0, "src": "[design] dispatch: Coulomb equivalent at 1 deg"},
    "walk_bound": {"value": "p95", "src": "[design] dispatch (reversal.json p95 as the oscillating amplitude, an upper bound)"},
    "half_preload_factor": {"value": 0.5, "src": "[design] dispatch"},
    "sensitivity_factors": {"value": [0.5, 1.0, 2.0], "src": "[design] dispatch"},
    "free_cable_mm": {"value": 12.0, "src": "[design] targets.json r2.free_cable_mm fallback (round 1 GAP_TENDON)"},
    "pivot_mu": {"value": 0.08, "src": "fallback only: targets.json r2.pivot.mu [placeholder until sourced]"},
    "pivot_r_ball_mm": {"value": 9.0, "src": "fallback only: targets.json r2.pivot.r_ball_mm [placeholder]"},
    "pivot_washer_mm": {"value": 30.0, "src": "fallback only: targets.json r2.pivot.washer_mm [design]"},
    "pivot_bone_fraction": {"value": 0.5, "src": "fallback only: targets.json r2.pivot.bone_height_fraction_of_pitch [design]"},
    "petg_ez_mpa": {"value": 1087.0, "src": "fallback only: targets.json print.petg.e_z_mpa (round 1 sources topic 8)"},
    "steel_e_mpa": {"value": 210000.0, "src": "spinelib.E_STEEL"},
    "steel_nu": {"value": 0.3, "src": "spinelib.NU_STEEL"},
    "strap_stop_speed_rad_s": {"value": 1.4, "src": "[design] dispatch: a walking-range block angular velocity for the stop-landing energy"},
}


def cv(k):
    return C[k]["value"]


def eta_from_rebound(r):
    return -math.log(r) / math.pi


ETA_PU = {"low": eta_from_rebound(cv("rebound_high")), "high": eta_from_rebound(cv("rebound_low"))}


# ================================================================================================================ helpers

def rnd(o, n=5):
    if isinstance(o, float):
        if not math.isfinite(o):
            return None
        if o == 0:
            return 0.0
        return float(f"{o:.{n}g}")
    if isinstance(o, dict):
        return {str(k): rnd(v, n) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [rnd(v, n) for v in o]
    if isinstance(o, (np.floating,)):
        return rnd(float(o), n)
    if isinstance(o, (np.integer,)):
        return int(o)
    return o


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def find_keys(obj, words, path=""):
    """Every (path, value) whose key contains one of words (for optional keys the column worker may add)."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else k
            if any(w in k for w in words) and not isinstance(v, (dict, list)):
                out.append((p, v))
            if isinstance(v, dict):
                out += find_keys(v, words, p)
    return out


# ================================================================================================================ inertia

def inertia():
    import mujoco
    m = mujoco.MjModel.from_xml_path(str(REPO / cv("model_xml")))
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    ab = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "abdomen")
    j = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "lsj_fe")
    p = d.xanchor[j].copy()

    def under(b):
        while b > 0:
            if b == ab:
                return True
            b = m.body_parentid[b]
        return False

    ids = [b for b in range(m.nbody) if under(b)]
    M = float(sum(m.body_mass[b] for b in ids))
    com = sum(m.body_mass[b] * d.xipos[b] for b in ids) / M
    I = np.zeros((3, 3))
    for b in ids:
        R = d.ximat[b].reshape(3, 3)
        r = d.xipos[b] - p
        I += R @ np.diag(m.body_inertia[b]) @ R.T + m.body_mass[b] * (r @ r * np.eye(3) - np.outer(r, r))
    rel = com - p
    return {"bodies": sorted(m.body(b).name for b in ids), "mass_kg": M, "com_above_lsj_m": float(rel[2]), "com_forward_of_lsj_m": float(rel[0]),
            "com_lateral_m": float(rel[1]), "I_roll_kgm2": float(I[0, 0]), "I_pitch_kgm2": float(I[1, 1]), "I_yaw_kgm2": float(I[2, 2]),
            "I_about_com_pitch_kgm2": float(I[1, 1] - M * (rel[0] ** 2 + rel[2] ** 2)), "I_about_com_roll_kgm2": float(I[0, 0] - M * (rel[1] ** 2 + rel[2] ** 2)),
            "pose": "qpos0 (all joints zero: upright, arms hanging; the model has no keyframe)", "lsj_anchor_world_m": [float(x) for x in p],
            "mass_check": {"expected_kg": cv("mass_check_kg"), "ok_within_0p1": abs(M - cv("mass_check_kg")) <= 0.1}}


# ================================================================================================================ column model from column.json

def tg_get(path, fallback_key):
    t = sl.targets()
    cur = t
    try:
        for k in path:
            cur = cur[k]
        return float(cur), "targets.json " + ".".join(path)
    except (KeyError, TypeError, ValueError):
        return float(cv(fallback_key)), "fallback constant " + fallback_key


def family_of(name, v):
    return v.get("family") or name.split()[0]


def pick_primary(variants):
    """Primary variant per family: D prefers a name with 'keyed', then 'D matched, free-slip'; B prefers 'B matched'; K the first feasible."""
    out = {}
    names = sorted(variants)
    fam = {n: family_of(n, variants[n]) for n in names}
    rules = {"D": ["keyed", "D matched, free-slip", "D matched", "D"], "B": ["B matched", "B"], "K": ["K"]}
    for f, prefs in rules.items():
        cands = [n for n in names if fam[n] == f and variants[n].get("feasible", True) and "design" in variants[n]]
        for p in prefs:
            hit = [n for n in cands if p in n]
            if hit:
                out[f] = (hit[0], f"first variant whose name contains '{p}'")
                break
    return out


def build_model(name, v, col, lvls, preload_scale=1.0, k_actual=True):
    """Per-level data for the frozen-share model at the variant's design preload (times preload_scale)."""
    fam = family_of(name, v)
    n = len(lvls)
    notes = []
    k = col["constants"]["group_stiffness_n_per_mm"]
    if fam == "K" and k_actual:
        kk = (((col.get("design_points") or {}).get("K_3x4") or {}).get("detail") or {}).get("retention_inputs", {}).get("group_stiffness_n_per_mm")
        if kk:
            k = kk
            notes.append("K group stiffness from design_points.K_3x4 (the cable count that passes G5; third pass)")
    kb, kf, ks = float(k["back"]), float(k["front"]), float(k["side"])
    pre = {g: float(x) * preload_scale for g, x in v["design"]["preload"].items()}
    N = pre["back"] + pre["front"] + 2 * pre["side"]
    lev = v.get("levers") or {}
    back = np.array(lev.get("back") or col["layouts"][v["layout"]]["back"], float)
    front = np.array(lev.get("front") or col["layouts"][v["layout"]]["front"], float)
    if "side" in lev:
        side = np.array(lev["side"], float)
    else:
        side = np.array([lv["width"] / 2 + 6.0 for lv in lvls])
        notes.append("side levers: width/2 + 6 mm (round 1 side boss) [fallback]")
    s_fe = np.array([lv["flex_deg"] for lv in lvls])
    s_fe = s_fe / s_fe.sum()
    s_lb = np.array([lv["lb_deg"] for lv in lvls])
    s_lb = s_lb / s_lb.sum()
    gap, gsrc = tg_get(("r2", "free_cable_mm"), "free_cable_mm")
    ez, esrc = tg_get(("print", "petg", "e_z_mpa"), "petg_ez_mpa")

    def pitch(i):
        p = lvls[i]["pitch_below"]
        return p if p else lvls[i - 1]["pitch_below"]

    comp = {"disc_pu": np.zeros(n), "print_petg": np.zeros(n), "steel_hertz": np.zeros(n)}
    tilt_fe = np.zeros(n)
    tilt_lb = np.zeros(n)
    tilt_mat = "none"
    c_fe = np.full(n, -gap / 4)
    c_lb = np.full(n, -gap / 4)
    fr = None
    if fam == "D":
        dc = v.get("disc_checks") or (v.get("discs") or {}).get("discs")
        for i, q in enumerate(dc):
            kax = q.get("k_axial_n_per_mm", q.get("k_axial"))
            comp["disc_pu"][i] = 1.0 / kax
            comp["print_petg"][i] = (pitch(i) - lvls[i]["t_mean"]) / (ez * q["area_mm2"])
            tilt_fe[i] = q.get("k_fe_nm_per_deg", 0.0) * 1000 * 180 / math.pi
            tilt_lb[i] = q.get("k_lb_nm_per_deg", 0.0) * 1000 * 180 / math.pi
        tilt_mat = "disc_pu"
    elif fam == "B":
        ring = v["ring"]
        tilt_fe = np.array(ring["k_forward"], float)
        tilt_lb = np.array(ring["k_side"], float)
        tilt_mat = "ring_pu"
        wd, _ = tg_get(("r2", "pivot", "washer_mm"), "pivot_washer_mm")
        bf, _ = tg_get(("r2", "pivot", "bone_height_fraction_of_pitch"), "pivot_bone_fraction")
        for i in range(n):
            comp["print_petg"][i] = bf * pitch(i) / (ez * math.pi * (wd / 2) ** 2)
        fr = []
        mu, _ = tg_get(("r2", "pivot", "mu"), "pivot_mu")
        rb, _ = tg_get(("r2", "pivot", "r_ball_mm"), "pivot_r_ball_mm")
        rows = v.get("friction")
        if rows and preload_scale == 1.0:
            fr = [float(r["standing"]["friction_nm"]) for r in rows]
            frs = "column.json friction rows (standing)"
        else:
            fr = [mu * N * rb / 1000.0] * n
            frs = f"mu N r_ball (mu {mu}, r_ball {rb} mm, N {N:.0f} N)"
        notes.append("pivot friction: " + frs)
    elif fam == "K":
        cr = v["crowns"]
        E = cv("steel_e_mpa")
        e_star = E / (2 * (1 - cv("steel_nu") ** 2))
        for i, x in enumerate(cr):
            comp["print_petg"][i] = (pitch(i) - lvls[i]["t_mean"]) / (ez * lvls[i]["area"])
            r_eq = math.sqrt(min(x["r_flex"], x["r_ext"]) * x["r_lb"])
            a = (9 / (16 * r_eq * e_star ** 2)) ** (1 / 3)
            comp["steel_hertz"][i] = a * (2 / 3) * N ** (-1 / 3)      # tangent at the operating squeeze
        c_fe = np.array([x["r_flex"] - gap / 4 for x in cr])
        c_lb = np.array([x["r_lb"] - gap / 4 for x in cr])
        tilt_mat = "none"
    return {"name": name, "family": fam, "preload": pre, "N": N, "kb": kb, "kf": kf, "ks": ks, "b": float(s_fe @ back), "f": float(s_fe @ front),
            "s": float(s_lb @ side), "s_fe": s_fe, "s_lb": s_lb, "comp": comp, "tilt_fe": tilt_fe, "tilt_lb": tilt_lb, "tilt_mat": tilt_mat,
            "c_fe": c_fe, "c_lb": c_lb, "friction_nm": fr, "notes": notes + [f"gap {gsrc}", f"print E_z {esrc}"]}


def eta_table(level):
    return {"disc_pu": ETA_PU[level], "ring_pu": ETA_PU[level], "print_petg": cv("eta_petg"), "steel_hertz": cv("eta_steel_solid"),
            "cable": cv("eta_steel_cable"), "geometric": cv("eta_geometric")}


def ka_of(md, joint_scale=1.0):
    Ctot = sum(float(a.sum()) for a in md["comp"].values())
    return joint_scale / Ctot, Ctot


def rot(md, axis, tendon_scale=1.0, joint_scale=1.0, drop=()):
    """Frozen-share held rotational stiffness (N m/rad) and its energy split (N m/rad per material). drop: tendon groups taken out (slack)."""
    ka, Ctot = ka_of(md, joint_scale)
    if axis == "fe":
        groups = {"back": (md["kb"], md["b"]), "front": (md["kf"], -md["f"]), "left": (md["ks"], 0.0), "right": (md["ks"], 0.0)}
        s, tilt, c = md["s_fe"], md["tilt_fe"], md["c_fe"]
    else:
        groups = {"left": (md["ks"], md["s"]), "right": (md["ks"], -md["s"]), "back": (md["kb"], 0.0), "front": (md["kf"], 0.0)}
        s, tilt, c = md["s_lb"], md["tilt_lb"], md["c_lb"]
    groups = {g: (kk * tendon_scale, l) for g, (kk, l) in groups.items() if g not in drop}
    gsq = sum(kk * l for kk, l in groups.values()) / (ka + sum(kk for kk, _ in groups.values()))
    e = {g: l - gsq for g, (kk, l) in groups.items()}
    K_t = sum(kk * e[g] * l for g, (kk, l) in groups.items())
    U = {"cable": sum(kk * e[g] ** 2 for g, (kk, l) in groups.items())}
    Uax = ka * gsq ** 2
    for m_, arr in md["comp"].items():
        U[m_] = U.get(m_, 0.0) + Uax * float(arr.sum()) * joint_scale / (Ctot * joint_scale) if Ctot > 0 else 0.0
    Ut = float(np.sum(s ** 2 * tilt))
    if md["tilt_mat"] != "none":
        U[md["tilt_mat"]] = U.get(md["tilt_mat"], 0.0) + Ut
    U["geometric"] = float(np.sum(s ** 2 * md["N"] * c))
    K = K_t + Ut + U["geometric"]
    resid = K - sum(U.values())
    U = {k: v / 1000.0 for k, v in U.items()}
    return {"K_nm_per_rad": K / 1000.0, "energy_nm_per_rad": U, "identity_residual": resid / 1000.0, "squash_mm_per_rad": gsq,
            "stretch_mm_per_rad": e, "dT_n_per_rad": {g: kk * e[g] for g, (kk, l) in groups.items()}}


def axial(md, tendon_scale=1.0, joint_scale=1.0, with_tendons=True):
    ka, Ctot = ka_of(md, joint_scale)
    kt = (md["kb"] + md["kf"] + 2 * md["ks"]) * tendon_scale if with_tendons else 0.0
    U = {m_: ka * float(arr.sum()) / Ctot for m_, arr in md["comp"].items()}
    U["cable"] = kt
    return {"K_n_per_mm": ka + kt, "joints_n_per_mm": ka, "tendons_n_per_mm": kt, "energy_n_per_mm": U}


def mix(U, eta):
    mat = {k: v for k, v in U.items() if k != "geometric" and v > 0}
    tot = sum(mat.values())
    diss = sum(eta[k] * v for k, v in mat.items())
    return (diss / tot if tot > 0 else 0.0), diss


# ================================================================================================================ responses

def T_hyst(f, fn, eta):
    r = f / fn
    return math.sqrt((1 + eta ** 2) / ((1 - r * r) ** 2 + eta ** 2))


def T_rot(f, K, Knet, I, eta_on_K):
    w = 2 * math.pi * f
    return abs(complex(K, eta_on_K * K) / complex(Knet - I * w * w, eta_on_K * K))


def band_avg(fun, lo, hi, step):
    fs = np.arange(lo, hi + step / 2, step)
    return float(np.mean([fun(f) for f in fs]))


def pulse_ratio(m, K, Knet, zeta, tau):
    """Peak block acceleration / peak base acceleration for a half-sine base acceleration of duration tau (viscous equivalent)."""
    c = 2 * zeta * math.sqrt(K * m)
    sysm = signal.lti([c, K], [m, c, Knet])
    dt = cv("pulse_dt_s")
    t = np.arange(0.0, cv("pulse_window_s") + dt / 2, dt)
    u = np.where(t <= tau, np.sin(math.pi * t / tau), 0.0)
    _, y, _ = signal.lsim(sysm, u, t)
    return float(np.max(np.abs(y)))


def dmf(r, zeta):
    return 1.0 / math.sqrt((1 - r * r) ** 2 + (2 * zeta * r) ** 2)


# ================================================================================================================ analyses

def axial_block(md, inr, eta_lvl):
    eta = eta_table(eta_lvl)
    m = inr["mass_kg"]
    lo, hi = cv("impact_band_hz")
    out = {}
    for case, wt in (("taut", True), ("joints_alone", False)):
        a = axial(md, with_tendons=wt)
        K = a["K_n_per_mm"] * 1000.0
        e_mix, diss = mix(a["energy_n_per_mm"], eta)
        fn = math.sqrt(K / m) / (2 * math.pi)
        zeta = e_mix / 2
        out[case] = {"K_n_per_mm": a["K_n_per_mm"], "f_n_hz": fn, "eta_eff": e_mix, "zeta_equiv": zeta,
                     "T_band_avg": band_avg(lambda f: T_hyst(f, fn, e_mix), lo, hi, cv("band_grid_hz")),
                     "T_band_max": max(T_hyst(f, fn, e_mix) for f in np.arange(lo, hi + 0.05, 0.1)),
                     "T_sweep_1hz": [T_hyst(float(f), fn, e_mix) for f in range(int(cv("sweep_hz")[0]), int(cv("sweep_hz")[1]) + 1)],
                     "pulse_ratio": {f"{int(ms)}ms": pulse_ratio(m, K, K, zeta, ms / 1000.0) for ms in cv("pulse_ms")},
                     "energy_share": {k: v / sum(a["energy_n_per_mm"].values()) for k, v in a["energy_n_per_mm"].items()}}
    return out


def rot_block(md, inr, axis, eta_lvl, tendon_scale=1.0, joint_scale=1.0, drop=()):
    eta = eta_table(eta_lvl)
    r = rot(md, axis, tendon_scale, joint_scale, drop)
    I = inr["I_pitch_kgm2"] if axis == "fe" else inr["I_roll_kgm2"]
    mgh = inr["mass_kg"] * cv("g") * inr["com_above_lsj_m"]
    K = r["K_nm_per_rad"]
    Knet = K - mgh
    e_mix, diss = mix(r["energy_nm_per_rad"], eta)
    zeta = diss / (2 * Knet) if Knet > 0 else None
    fn = math.sqrt(Knet / I) / (2 * math.pi) if Knet > 0 else None
    return r, {"K_nm_per_rad": K, "K_nm_per_deg": K * math.pi / 180, "mgh_nm_per_rad": mgh, "K_net_nm_per_rad": Knet, "I_kgm2": I,
               "f_n_hz": fn, "eta_mix": e_mix, "zeta_brief_eta_mix_over_2": e_mix / 2, "zeta": zeta,
               "eta_on_K": diss / K if K > 0 else None,
               "energy_share": {k: v / K for k, v in r["energy_nm_per_rad"].items()}, "identity_residual_nm_per_rad": r["identity_residual"]}


def slack_moments(md, axis, preload):
    """Frozen-share moment (N m, share-weighted) at which each idle group goes slack, per sign, and the one-sided stiffness after it."""
    r = rot(md, axis)
    K = r["K_nm_per_rad"]
    out = {}
    T0 = {"back": preload["back"], "front": preload["front"], "left": preload["side"], "right": preload["side"]}
    for sign, lab in ((1, "positive"), (-1, "negative")):
        best = None
        for g, dT in r["dT_n_per_rad"].items():
            rate = dT * sign
            if rate < -1e-9:
                th = T0[g] / -rate
                Mg = K * th
                if best is None or Mg < best[1]:
                    best = (g, Mg)
        if best:
            one = rot(md, axis, drop=(best[0],))["K_nm_per_rad"]
            out[lab] = {"group": best[0], "moment_nm": best[1], "K_after_nm_per_rad": one}
    return out


def walk_moment(rev, axis, lvls, s):
    mode = rev["largest_by_axis_and_bound"][f"{axis}_{cv('walk_bound')}"]["mode"]
    ent = rev["modes"][mode]["reversal"][axis][cv("walk_bound")]
    lsj = ent["lsj_range_nm"][1]
    if rev.get("levels") == [lv["level"] for lv in lvls] and ent.get("profile_nm"):
        prof = np.array(ent["profile_nm"], float)
        src = "reversal.json profile_nm"
    else:
        prof = np.array([sl.moment_at(lv["height"], lsj, ent["tj_range_nm"][1]) for lv in lvls])
        src = "spinelib.moment_at from reversal.json LSJ/TJ peaks"
    return {"mode": mode, "lsj_nm": lsj, "share_weighted_nm": float(s @ prof), "profile_source": src}


def wobble(md, inr, axis, eta_lvl, rev, lvls):
    r, b = rot_block(md, inr, axis, eta_lvl)
    if b["f_n_hz"] is None:
        return b
    fs, fst = cv("stride_hz"), cv("step_hz")
    harm = sorted({k * fs for k in range(1, cv("harmonics") + 1)} | {k * fst for k in range(1, cv("harmonics") + 1)})
    ch = cv("human_trunk_damping_nms_per_rad")
    kh = cv("human_trunk_stiffness_nm_per_rad")
    b["human_reference"] = {"zeta_if_human_trunk_damping_on_this_column": [c / (2 * math.sqrt(b["K_net_nm_per_rad"] * b["I_kgm2"])) for c in ch],
                            "zeta_human_trunk_on_its_own_stiffness": [c / (2 * math.sqrt(kh * b["I_kgm2"])) for c in ch],
                            "f_n_human_stiffness_hz": math.sqrt(max(kh - b["mgh_nm_per_rad"], 0.0) / b["I_kgm2"]) / (2 * math.pi),
                            "note": "S25 damping 33.4 to 47.8 N m s/rad and stiffness 590 N m/rad (muscle, semi-seated quick release) with this trunk's inertia; reference only"}
    b["dmf_at_hz"] = {f"{h:g}": dmf(h / b["f_n_hz"], b["zeta"]) for h in harm}
    b["harmonic_labels"] = {f"{h:g}": ", ".join([f"stride x{k}" for k in range(1, 5) if abs(k * fs - h) < 1e-9] +
                                                [f"step x{k}" for k in range(1, 5) if abs(k * fst - h) < 1e-9]) for h in harm}
    wm = walk_moment(rev, axis, lvls, md["s_fe"] if axis == "fe" else md["s_lb"])
    fexc = fst if axis == "fe" else fs
    d = dmf(fexc / b["f_n_hz"], b["zeta"])
    b["walk"] = {**wm, "excitation_hz": fexc, "dmf": d, "amplitude_deg": math.degrees(wm["share_weighted_nm"] / b["K_net_nm_per_rad"] * d),
                 "amplitude_deg_lsj_value": math.degrees(wm["lsj_nm"] / b["K_net_nm_per_rad"] * d)}
    sm = slack_moments(md, axis, md["preload"])
    b["slack"] = sm
    lim = min(x["moment_nm"] for x in sm.values()) if sm else math.inf
    b["walk"]["tendon_slack_within_amplitude"] = wm["share_weighted_nm"] * d > lim
    b["walk"]["slack_moment_nm"] = lim
    b["walk"]["slack_margin_static"] = lim / wm["share_weighted_nm"]
    b["walk"]["slack_margin_with_dmf"] = lim / (wm["share_weighted_nm"] * d)
    if b["walk"]["tendon_slack_within_amplitude"]:
        b["walk"]["note"] = "a tendon goes slack inside the walking amplitude: the linear estimate is invalid (a lower bound on motion)"
    if md["friction_nm"] is not None:
        s = md["s_fe"] if axis == "fe" else md["s_lb"]
        th0 = math.radians(cv("wobble_amplitude_deg"))
        mf = float(np.dot(s, md["friction_nm"]))
        eta_c = 4 * mf / (math.pi * b["K_net_nm_per_rad"] * th0)
        b["coulomb"] = {"share_weighted_friction_nm": mf, "amplitude_deg": cv("wobble_amplitude_deg"), "eta_equiv": eta_c, "zeta_equiv": eta_c / 2,
                        "zeta_total": b["zeta"] + eta_c / 2, "rule": "energy per cycle 4 sum(s_i M_f,i) th0; eta = 4 sum(s_i M_f,i) / (pi K_net th0); zeta = eta / 2",
                        "stick_amplitude_deg": math.degrees(mf / b["K_net_nm_per_rad"])}
    return b


def rot_transient(md, inr, axis, eta_lvl):
    r, b = rot_block(md, inr, axis, eta_lvl)
    lo, hi = cv("impact_band_hz")
    eK = b["eta_on_K"]
    K, Kn, I = b["K_nm_per_rad"], b["K_net_nm_per_rad"], b["I_kgm2"]
    return {"T_band_avg": band_avg(lambda f: T_rot(f, K, Kn, I, eK), lo, hi, cv("band_grid_hz")),
            "T_sweep_1hz": [T_rot(float(f), K, Kn, I, eK) for f in range(int(cv("sweep_hz")[0]), int(cv("sweep_hz")[1]) + 1)],
            "pulse_ratio": {f"{int(ms)}ms": pulse_ratio(I, K, Kn, b["zeta"], ms / 1000.0) for ms in cv("pulse_ms")}, "f_n_hz": b["f_n_hz"]}


def table_check(md, v, col, lvls):
    """Governing share-weighted moment / column.json's frozen-share nod at the design preload (taut regime)."""
    g = v.get("grid") or {}
    pre = v["design"]["preload"]
    try:
        idx = [i for i, (fr, sd) in enumerate(zip(g["front"], g["side"])) if abs(fr - pre["front"]) < 1e-6 and abs(sd - pre["side"]) < 1e-6]
        if not idx:
            return {"available": False, "why": "design preload not on the grid"}
        nod = g["lumped_nod_gov_deg"][idx[0]]
        gov = np.array(col["constants"]["governing_moment_nm"], float)
        Mg = float(md["s_fe"] @ gov)
        return {"available": True, "governing_share_weighted_nm": Mg, "frozen_share_nod_deg": nod, "K_from_table_nm_per_rad": Mg / math.radians(nod)}
    except (KeyError, TypeError, ZeroDivisionError):
        return {"available": False, "why": "grid keys absent"}


def overrides(v):
    """held_* keys the column worker may add; returns (pitch N m/deg, axial N/mm) or None."""
    hs = find_keys(v, ["held_stiffness_nm_per_deg"])
    ha = find_keys(v, ["held_axial_stiffness_n_per_mm"])
    return (hs[0] if hs else None), (ha[0] if ha else None)


def analyse(name, v, col, lvls, inr, rev, full=True):
    out = {"variant": name, "family": family_of(name, v)}
    for lab, sc in (("sized", 1.0), ("half_preload", cv("half_preload_factor"))):
        md = build_model(name, v, col, lvls, sc)
        blk = {"preload_n": md["preload"], "standing_squeeze_n": md["N"], "share_weighted_levers_mm": {"back": md["b"], "front": md["f"], "side": md["s"]},
               "notes": md["notes"]}
        hs, ha = overrides(v) if sc == 1.0 else (None, None)
        blk["stiffness_source"] = {"rotational": f"column.json {hs[0]}" if hs else "derived (frozen-share model, this script)",
                                   "axial": f"column.json {ha[0]}" if ha else "derived (joints in series + taut tendons, this script)"}
        for el in ("low", "high"):
            e = {"axial": axial_block(md, inr, el), "pitch": wobble(md, inr, "fe", el, rev, lvls), "roll": wobble(md, inr, "lat", el, rev, lvls)}
            if full:
                e["pitch_transient"] = rot_transient(md, inr, "fe", el)
                e["roll_transient"] = rot_transient(md, inr, "lat", el)
            if hs or ha:
                e["override_note"] = "column.json held stiffness present; this block keeps the derived value, the json value is recorded in stiffness_source"
            blk[f"eta_pu_{el}"] = e
        if sc == 1.0:
            if md["family"] == "K":                       # column.json's frozen-share nod table is at the 2/2/1 cable count: compare like for like
                mk = build_model(name, v, col, lvls, sc, k_actual=False)
                blk["table_check"] = table_check(mk, v, col, lvls)
                blk["table_check"]["K_this_script_same_cables_nm_per_rad"] = rot(mk, "fe")["K_nm_per_rad"]
                tc = blk["table_check"]
                if tc.get("available"):
                    tc["like_for_like_within_2pct"] = abs(tc["K_this_script_same_cables_nm_per_rad"] / tc["K_from_table_nm_per_rad"] - 1) <= 0.02
                tc["available_at_same_cables"] = tc.get("available", False)
                tc["available"] = False                     # the K blocks below are at K_3x4's cable count, not the table's
                tc["why"] = "column.json's frozen-share nod table is at 2/2/1 cables; the K blocks use K_3x4's cable count (compared like for like here)"
            else:
                blk["table_check"] = table_check(md, v, col, lvls)
            if hs:
                blk["json_held_stiffness_nm_per_deg"] = hs[1]
            if ha:
                blk["json_held_axial_n_per_mm"] = ha[1]
        out[lab] = blk
    tw = find_keys(v, ["torsion", "twist_stiffness"]) + find_keys(col.get("constants", {}), ["torsion", "twist_stiffness"])
    if tw:
        p, val = tw[0]
        try:
            Kt = float(val)
            if "per_deg" in p:
                Kt *= 180 / math.pi
            fn = math.sqrt(Kt / inr["I_yaw_kgm2"]) / (2 * math.pi)
            out["yaw"] = {"source": f"column.json {p}", "K_nm_per_rad": Kt, "f_n_hz": fn}
        except (TypeError, ValueError):
            out["yaw"] = {"skipped": f"key {p} not a number"}
    else:
        out["yaw"] = {"skipped": "no torsion stiffness in column.json (no key containing 'torsion' or 'twist_stiffness'); yaw not estimated"}
    return out


def _hs_pick(hs):
    """(pitch couple, roll couple, pitch walking profile) in N m/deg from a held_stiffness_nm_per_deg dict; pitch = the smaller direction."""
    fe = hs["fe_couple"]
    wp = hs["fe_walking_profile"]
    return min(fe["back"], fe["forward"]), float(hs["side_couple"]), min(wp["back"], wp["forward"])


LVLS_CACHE = {}


def yaw_of(lvls, pre, levers, torsion=None):
    """Rule 12: per level disc torsion + tendon geometric twist stiffness, levels in series (N m/rad)."""
    ks = []
    for i in range(len(lvls)):
        h = lvls[i]["pitch_below"] or lvls[i - 1]["pitch_below"]
        kt = (pre["back"] * levers["back"][i] ** 2 + pre["front"] * levers["front"][i] ** 2 + 2 * pre["side"] * levers["side"][i] ** 2) / h / 1000.0
        kd = float(torsion[i]) if torsion else 0.0
        ks.append(kt + kd)
    return 1.0 / sum(1.0 / x for x in ks), ks


def full_row(label, hs_u, hax, hs_s, pre, levers, torsion, inr, rev, eta_on_k, note):
    mgh = inr["mass_kg"] * cv("g") * inr["com_above_lsj_m"]
    kp, kr, kwp = _hs_pick(hs_u)
    out = {"label": label, "note": note, "preload_n": pre, "pitch_couple_nm_per_deg": kp, "roll_couple_nm_per_deg": kr,
           "pitch_walking_profile_nm_per_deg": kwp, "axial_n_per_mm": hax}
    r2d = 180.0 / math.pi
    fe_mode = rev["largest_by_axis_and_bound"][f"fe_{cv('walk_bound')}"]["mode"]
    m_lsj = rev["modes"][fe_mode]["reversal"]["fe"][cv("walk_bound")]["lsj_range_nm"][1]
    for el in ("low", "high"):
        ek = eta_on_k[el]
        blk = {}
        for ax, kdeg, I in (("pitch", kp, inr["I_pitch_kgm2"]), ("roll", kr, inr["I_roll_kgm2"])):
            K = kdeg * r2d
            Kn = K - mgh
            blk[ax] = {"K_nm_per_rad": K, "K_net_nm_per_rad": Kn, "f_n_hz": math.sqrt(Kn / I) / (2 * math.pi) if Kn > 0 else None,
                       "zeta": ek[ax] * K / (2 * Kn) if Kn > 0 else None}
        Ka = hax * 1000.0
        blk["axial"] = {"K_n_per_mm": hax, "f_n_hz": math.sqrt(Ka / inr["mass_kg"]) / (2 * math.pi), "zeta": ek["axial"] / 2}
        for cfg, hs in (("unsealed", hs_u), ("sealed", hs_s)):
            if hs is None:
                continue
            kc, _, kw = _hs_pick(hs)
            Kc, Kw = kc * r2d - mgh, kw * r2d - mgh
            if Kc <= 0 or Kw <= 0:
                blk[f"walk_{cfg}"] = {"skipped": "K_net <= 0"}
                continue
            fn = math.sqrt(Kc / inr["I_pitch_kgm2"]) / (2 * math.pi)
            z = ek["pitch"] * kc * r2d / (2 * Kc)
            d = dmf(cv("step_hz") / fn, z)
            blk[f"walk_{cfg}"] = {"mode": fe_mode, "lsj_nm": m_lsj, "f_n_hz": fn, "zeta": z, "dmf": d, "amplitude_deg": math.degrees(m_lsj / Kw * d),
                                  "walking_profile_nm_per_deg": kw, "couple_nm_per_deg": kc}
        out[f"eta_pu_{el}"] = blk
    if hs_s is not None:
        out["sealed_pitch_couple_nm_per_deg"], out["sealed_roll_couple_nm_per_deg"], out["sealed_pitch_walking_profile_nm_per_deg"] = _hs_pick(hs_s)
    ky, per = yaw_of(LVLS_CACHE["lvls"], pre, levers, torsion)
    out["yaw"] = {"K_nm_per_rad": ky, "K_nm_per_deg": ky / r2d, "f_n_hz": math.sqrt(ky / inr["I_yaw_kgm2"]) / (2 * math.pi),
                  "per_level_nm_per_rad": per, "disc_torsion_included": bool(torsion), "lower_bound": not bool(torsion), "rule": "docstring 12"}
    return out


def full_solve(col, inr, rev, lvls, fam_out):
    """Rules 11 and 12: rows per design point (column.json) and per carried column (leadcheck.json, if present)."""
    LVLS_CACHE["lvls"] = lvls
    lc_p = DATA / "leadcheck.json"
    lc = load(lc_p) if lc_p.exists() else {}
    j1 = (lc.get("job1_walking_sealed") or {}).get("families", {})
    eta = {}
    for f, r in fam_out.items():
        eta[f] = {el: {"pitch": r["sized"][f"eta_pu_{el}"]["pitch"]["eta_on_K"] or 0.0, "roll": r["sized"][f"eta_pu_{el}"]["roll"]["eta_on_K"] or 0.0,
                       "axial": r["sized"][f"eta_pu_{el}"]["axial"]["taut"]["eta_eff"]} for el in ("low", "high")}
    rows = {}
    for name in ("D_keyed", "B", "K", "K_3x4"):
        dp = (col.get("design_points") or {}).get(name)
        if not dp or name[0] not in eta:
            continue
        det = dp["detail"]
        hs_s = ((j1.get(name) or {}).get("held_stiffness") or {}).get("sealed", {}).get("held_stiffness_nm_per_deg")
        note = {"K": "solver design point, 2/2/1 cables (cables fail G5)", "K_3x4": "K with the cable count that passes (3 per group)"}.get(name, "second-pass design point")
        rows[name] = full_row(name, det["held_stiffness_nm_per_deg"], det["held_axial_stiffness_n_per_mm"], hs_s, dp["preload"], det["levers"],
                              det.get("torsion_nm_per_rad"), inr, rev, eta[name[0]], note)
    for name, fam in (("D_keyed_core", "D"), ("B_custom_core", "B")):
        c = (lc.get("carried") or {}).get(name)
        if not c or fam not in eta:
            continue
        lev = c.get("levers_mm")
        if not lev:
            continue
        tor = c.get("torsion_nm_per_rad") if fam == "D" else None
        hu, hsl = c["held_stiffness_unsealed"], c["held_stiffness_sealed"]
        rows[name] = full_row(name, hu["held_stiffness_nm_per_deg"], hu["held_axial_stiffness_n_per_mm"], hsl["held_stiffness_nm_per_deg"], c["preload"],
                              lev, tor, inr, rev, eta[fam], "leadcheck.json carried column")
    return {"rows": rows, "rule": "docstring 11 and 12", "leadcheck_json_used": bool(lc)}


def sensitivity(name, v, col, lvls, inr):
    md = build_model(name, v, col, lvls, 1.0)
    rows = []
    lo, hi = cv("impact_band_hz")
    eta = eta_table("low")
    m = inr["mass_kg"]
    for what in ("tendon", "joint_axial"):
        for fct in cv("sensitivity_factors"):
            ts, js = (fct, 1.0) if what == "tendon" else (1.0, fct)
            a = axial(md, ts, js)
            e_mix, _ = mix(a["energy_n_per_mm"], eta)
            fn_ax = math.sqrt(a["K_n_per_mm"] * 1000 / m) / (2 * math.pi)
            _, p = rot_block(md, inr, "fe", "low", ts, js)
            _, rl = rot_block(md, inr, "lat", "low", ts, js)
            rows.append({"parameter": what, "factor": fct, "axial_f_n_hz": fn_ax, "axial_T_band_avg": band_avg(lambda f: T_hyst(f, fn_ax, e_mix), lo, hi, cv("band_grid_hz")),
                         "pitch_f_n_hz": p["f_n_hz"], "roll_f_n_hz": rl["f_n_hz"], "pitch_zeta": p["zeta"]})
    return rows


NOISE = [
    {"source": "flexion strap reaching its length", "mechanism": "the strap snaps taut; the level's angular velocity is arrested over the strap's stretch; a stiff strap gives a short, high force pulse that rings the printed vertebra",
     "families": "D, B, K", "quiet_it": "a strap with some elastic lead-in (urethane-backed or a sprung anchor); the drive slows before the column's range (soft limit in the controller); rest the strap on a pad",
     "tag": "qualitative"},
    {"source": "spinous (extension) stop landing", "mechanism": "printed or screw head meets the pad; with a hard pad the impact is a click; energy is the level's share of the block's kinetic energy at the landing speed",
     "families": "D, B, K", "quiet_it": "cast urethane pad (80A) on the stop screw instead of a hard pad; controller slow-down near the end of range", "tag": "qualitative"},
    {"source": "side strap reaching its length", "mechanism": "as the flexion strap, in side bend", "families": "D, B, K",
     "quiet_it": "as the flexion strap", "tag": "qualitative"},
    {"source": "cables in tube liners", "mechanism": "stick-slip of the 7x19 strand at the tube mouths when the tension changes slowly under a kink (squeak, tick); strand wires rubbing the liner at each step",
     "families": "D, B, K", "quiet_it": "PTFE liners with radiused (flared) mouths; dry-film or PTFE-coated cable; keep tension changes away from zero (preload does this)", "tag": "qualitative"},
    {"source": "tendon going slack and taut", "mechanism": "a slack cable slaps its tube and snaps taut on reversal (lost motion is also a knock)",
     "families": "any family whose preload does not cover the reversal (K at sized cable count; any family at half preload if a tendon slackens)",
     "quiet_it": "preload above the reversal bound (G2)", "tag": "qualitative"},
    {"source": "crown rolling on plate", "mechanism": "steel-on-steel rolling contact under kN squeeze: low noise if clean and greased, grit or fretting gives a grinding tick; a sprung take-up can chatter",
     "families": "K", "quiet_it": "grease under a loose cover; keep grit out; damp the take-up spring", "tag": "qualitative"},
    {"source": "bored spherical pivot", "mechanism": "stick-slip of the liner at low sliding speed under the constant squeeze (creak), most at slow bends and reversals",
     "families": "B", "quiet_it": "PTFE-lined maintenance-free pivot (ELGOGLIDE-type) with lower static-kinetic difference; the urethane ring in parallel damps the slip", "tag": "qualitative"},
    {"source": "disc on its end rings", "mechanism": "an unbonded disc creeping on its rings under shear (squeak of urethane on a smooth face) if the keys have play",
     "families": "D", "quiet_it": "keys cast in with no clearance; textured ring faces", "tag": "qualitative"},
    {"source": "facet pads touching in twist", "mechanism": "printed surfaces knocking at the twist limit", "families": "D, B, K",
     "quiet_it": "urethane facet pads (already in the list)", "tag": "qualitative"},
    {"source": "drive and pulleys", "mechanism": "gear mesh and cable on pulley; outside the column", "families": "all", "quiet_it": "outside this estimate", "tag": "qualitative"},
]


def noise(inr, prim_levels):
    I = inr["I_pitch_kgm2"]
    w = cv("strap_stop_speed_rad_s")
    ke = 0.5 * I * w * w
    return {"rows": NOISE, "stop_energy": {"block_angular_velocity_rad_s": w, "I_pitch_kgm2": I, "trunk_kinetic_energy_j": ke,
                                           "note": "upper bound if a stop had to arrest the whole trunk; with the drive slowing the shaft first, the stop sees the level's share of the relative motion only",
                                           "tag": "qualitative"}}


# ================================================================================================================ main

def compute():
    col = load(DATA / "column.json")
    rev = load(DATA / "reversal.json")
    first = col.get("first_moving_level", "T9/10")
    lvls = sl.levels(first)
    inr = inertia()
    variants = col["variants"]
    prim = pick_primary(variants)
    fam_out = {}
    for f, (nm, why) in sorted(prim.items()):
        r = analyse(nm, variants[nm], col, lvls, inr, rev, full=True)
        r["selected_because"] = why
        r["sensitivity"] = sensitivity(nm, variants[nm], col, lvls, inr)
        fam_out[f] = r
    fs = full_solve(col, inr, rev, lvls, fam_out)
    for f, dpn in (("D", "D_keyed"), ("B", "B"), ("K", "K_3x4")):
        if f in fam_out and dpn in fs["rows"]:
            fam_out[f]["yaw_full_solve"] = {**fs["rows"][dpn]["yaw"], "design_point": dpn}
    others = {}
    for nm in sorted(variants):
        v = variants[nm]
        if "design" not in v or any(nm == p[0] for p in prim.values()):
            continue
        try:
            r = analyse(nm, v, col, lvls, inr, rev, full=False)
            s = r["sized"]["eta_pu_low"]
            others[nm] = {"family": r["family"], "axial_taut_f_n_hz": s["axial"]["taut"]["f_n_hz"], "axial_joints_alone_f_n_hz": s["axial"]["joints_alone"]["f_n_hz"],
                          "pitch_f_n_hz": s["pitch"]["f_n_hz"], "roll_f_n_hz": s["roll"]["f_n_hz"], "pitch_zeta_low": s["pitch"]["zeta"],
                          "pitch_zeta_high": r["sized"]["eta_pu_high"]["pitch"]["zeta"]}
        except (KeyError, TypeError, ValueError, IndexError) as exc:
            others[nm] = {"skipped": f"{type(exc).__name__}: {exc}"}
    return {"schema": "dg-006-dynamics/1", "constants": C, "eta_pu": {"low": ETA_PU["low"], "high": ETA_PU["high"],
            "from_rebound": [cv("rebound_high"), cv("rebound_low")], "tag": "derived/recalled: tan delta unsourced"},
            "inertia": inr, "levels": [lv["level"] for lv in lvls], "first_moving_level": first, "families": fam_out, "other_variants": others,
            "full_solve": fs,
            "noise": noise(inr, lvls),
            "outside_estimate": ["the drives' own impedance: the shafts are 'held' by actuators; gearbox, belt and controller compliance in series lower every frequency here",
                                 "tube-mouth friction (round 1 C2/C22: 6.5 to 17 % of tension) as a damper",
                                 "soft tissue, skin and the shell", "yaw unless a torsion stiffness is in column.json"],
            "column_json_used": {"schema": col.get("schema"), "variants": sorted(variants)}}


def fmt(x, n=2):
    if x is None:
        return "-"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, (int, float)):
        return f"{x:.{n}f}"
    return str(x)


def table(head, rows):
    L = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    L += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return L + [""]


def tables(o):
    inr = o["inertia"]
    L = ["# dg-006 dynamics tables (ticket D3, D12)", "",
         "Written by `package/scripts/dynamics.py` (no hand editing). First-order linear estimates; model and assumptions in the script's docstring.",
         f"Urethane loss factor from rebound 30 to 50 % via eta = -ln(R)/pi (recalled, unsourced; tan delta unsourced): low {fmt(o['eta_pu']['low'], 3)}, high {fmt(o['eta_pu']['high'], 3)}. "
         "Steel cable and solid steel 0.01 [design], PETG 0.03 [design].", "",
         "## Inertia above the lumbosacral joint (sim/models/freyja.xml, qpos0)", ""]
    L += table(["Mass kg", "CoM above LSJ m", "CoM forward m", "I pitch kg m2", "I roll kg m2", "I yaw kg m2", "m g h N m/rad"],
               [[fmt(inr["mass_kg"], 3), fmt(inr["com_above_lsj_m"], 4), fmt(inr["com_forward_of_lsj_m"], 4), fmt(inr["I_pitch_kgm2"], 3), fmt(inr["I_roll_kgm2"], 3),
                 fmt(inr["I_yaw_kgm2"], 3), fmt(inr["mass_kg"] * 9.81 * inr["com_above_lsj_m"], 1)]])
    L += ["## Shock (i): axial, pelvis to block", ""]
    rows = []
    for f, r in o["families"].items():
        for lab in ("sized", "half_preload"):
            for el in ("low", "high"):
                a = r[lab][f"eta_pu_{el}"]["axial"]
                for case in ("taut", "joints_alone"):
                    x = a[case]
                    rows.append([f, lab, el, case, fmt(x["K_n_per_mm"], 0), fmt(x["f_n_hz"], 1), fmt(x["eta_eff"], 3), fmt(x["T_band_avg"], 2), fmt(x["T_band_max"], 2),
                                 fmt(x["pulse_ratio"]["20ms"], 2), fmt(x["pulse_ratio"]["50ms"], 2)])
    L += table(["Family", "Preload", "eta PU", "Case", "K axial N/mm", "f_n Hz", "eta eff", "|T| 9-25 Hz avg", "|T| max in band", "Pulse 20 ms", "Pulse 50 ms"], rows)
    L += [f"Human reference: L3 / shank peak 0.21 (barefoot) to 0.30 (shod) in walking (S18). That ratio is shank to L3 and includes heel pad, knee, hip and pelvis; "
          "the column's figure is pelvis to block only.", ""]
    L += ["## Rotational transient: pelvis pitch or roll jerk to block", ""]
    rows = []
    for f, r in o["families"].items():
        for el in ("low", "high"):
            for ax in ("pitch", "roll"):
                x = r["sized"][f"eta_pu_{el}"][f"{ax}_transient"]
                rows.append([f, el, ax, fmt(x["f_n_hz"], 1), fmt(x["T_band_avg"], 3), fmt(x["pulse_ratio"]["20ms"], 2), fmt(x["pulse_ratio"]["50ms"], 2)])
    L += table(["Family", "eta PU", "Axis", "f_n Hz", "|T| 9-25 Hz avg", "Pulse 20 ms", "Pulse 50 ms"], rows)
    L += ["## Wobble (ii): trunk on the held column", ""]
    rows = []
    for f, r in o["families"].items():
        for lab in ("sized", "half_preload"):
            for el in ("low", "high"):
                for ax in ("pitch", "roll"):
                    x = r[lab][f"eta_pu_{el}"][ax]
                    w = x.get("walk", {})
                    cz = x.get("coulomb")
                    rows.append([f, lab, el, ax, fmt(x["K_nm_per_deg"], 1), fmt(x["f_n_hz"], 2), fmt(x["eta_mix"], 3), fmt(x["zeta"], 3),
                                 fmt(cz["zeta_equiv"], 3) if cz else "-", fmt(w.get("excitation_hz"), 1), fmt(w.get("dmf"), 3), fmt(w.get("share_weighted_nm"), 1),
                                 fmt(w.get("amplitude_deg"), 3), fmt(w.get("amplitude_deg_lsj_value"), 3), fmt(w.get("slack_moment_nm"), 1),
                                 fmt(w.get("tendon_slack_within_amplitude"))])
    L += table(["Family", "Preload", "eta PU", "Axis", "K N m/deg", "f_n Hz", "eta mix", "zeta", "zeta Coulomb (B, 1 deg)", "Exc Hz", "DMF", "M walk (share-wt) N m",
                "Amplitude deg", "Amplitude at LSJ value deg", "Slack moment N m", "Tendon slack in walk"], rows)
    hr = next(iter(o["families"].values()))["sized"]["eta_pu_low"]["pitch"]["human_reference"]
    L += [f"Human reference (S25 trunk damping 33 to 48 N m s/rad, muscle): on this column's pitch stiffness and inertia it would give zeta "
          f"{fmt(hr['zeta_if_human_trunk_damping_on_this_column'][0], 3)} to {fmt(hr['zeta_if_human_trunk_damping_on_this_column'][1], 3)}; on the human trunk's own 590 N m/rad, zeta "
          f"{fmt(hr['zeta_human_trunk_on_its_own_stiffness'][0], 2)} to {fmt(hr['zeta_human_trunk_on_its_own_stiffness'][1], 2)} at f_n {fmt(hr['f_n_human_stiffness_hz'], 2)} Hz. "
          "In vitro disc loss angle 3.4 to 7.7 deg at 1 Hz (S28) means eta 0.06 to 0.14 for the passive segment alone.", "",
          "Dynamic magnification at the stride and step harmonics (sized preload, eta PU low):", ""]
    rows = []
    for f, r in o["families"].items():
        for ax in ("pitch", "roll"):
            x = r["sized"]["eta_pu_low"][ax]
            if "dmf_at_hz" in x:
                rows.append([f, ax, fmt(x["f_n_hz"], 2)] + [fmt(x["dmf_at_hz"][h], 3) for h in sorted(x["dmf_at_hz"], key=float)])
    hz = sorted(next(iter(o["families"].values()))["sized"]["eta_pu_low"]["pitch"]["dmf_at_hz"], key=float)
    lab = next(iter(o["families"].values()))["sized"]["eta_pu_low"]["pitch"]["harmonic_labels"]
    L += table(["Family", "Axis", "f_n Hz"] + [f"{h} Hz ({lab[h]})" for h in hz], rows)
    L += ["Check: frozen-share stiffness from column.json's nod table (governing share-weighted moment / frozen-share nod at the design preload) against this script's:", ""]
    rows = []
    for f, r in o["families"].items():
        tc = r["sized"]["table_check"]
        mine = r["sized"]["eta_pu_low"]["pitch"]["K_nm_per_rad"]
        rows.append([f, r["variant"], fmt(tc.get("K_from_table_nm_per_rad"), 0), fmt(mine, 0), r["sized"]["stiffness_source"]["rotational"]])
    L += table(["Family", "Variant", "K from table N m/rad", "K this script N m/rad", "Source used"], rows)
    L += ["Energy shares of the pitch stiffness (sized, fraction of K):", ""]
    rows = []
    keys = ["cable", "disc_pu", "ring_pu", "print_petg", "steel_hertz", "geometric"]
    for f, r in o["families"].items():
        es = r["sized"]["eta_pu_low"]["pitch"]["energy_share"]
        rows.append([f] + [fmt(es.get(k, 0.0), 3) for k in keys])
    L += table(["Family"] + keys, rows)
    L += ["## Sensitivity (sized preload, eta PU low)", ""]
    rows = []
    for f, r in o["families"].items():
        for s in r["sensitivity"]:
            rows.append([f, s["parameter"], fmt(s["factor"], 1), fmt(s["axial_f_n_hz"], 1), fmt(s["axial_T_band_avg"], 3), fmt(s["pitch_f_n_hz"], 2), fmt(s["roll_f_n_hz"], 2), fmt(s["pitch_zeta"], 3)])
    L += table(["Family", "Scaled", "Factor", "Axial f_n Hz", "Axial |T| 9-25 avg", "Pitch f_n Hz", "Roll f_n Hz", "Pitch zeta"], rows)
    if o["other_variants"]:
        L += ["## Other column.json variants (sized, summary)", ""]
        rows = [[nm, x.get("family", "-"), fmt(x.get("axial_taut_f_n_hz"), 1), fmt(x.get("axial_joints_alone_f_n_hz"), 1), fmt(x.get("pitch_f_n_hz"), 2), fmt(x.get("roll_f_n_hz"), 2),
                 fmt(x.get("pitch_zeta_low"), 3), fmt(x.get("pitch_zeta_high"), 3)] for nm, x in o["other_variants"].items()]
        L += table(["Variant", "Family", "Axial f_n taut", "Axial f_n joints alone", "Pitch f_n", "Roll f_n", "Pitch zeta (PU low)", "(PU high)"], rows)
    fsr = o.get("full_solve", {}).get("rows", {})
    if fsr:
        L += ["## Full-solve stiffness (third pass; the frozen-share rows above are the second row)", "",
              "Held stiffnesses from column.py's full solver (design points) and leadcheck.json (sealed walking configuration, carried columns). "
              "Loss ratio from the same family's frozen-share energy split. Walking amplitude = M_lsj / (K_walking_profile - m g h) x DMF at the step frequency. "
              "Yaw: disc torsion (D) plus tendon twist T r^2 / h, levels in series; B and K rows are lower bounds.", ""]
        rows = []
        for nm, x in fsr.items():
            for el in ("low", "high"):
                b = x[f"eta_pu_{el}"]
                wu, ws = b.get("walk_unsealed", {}), b.get("walk_sealed", {})
                rows.append([nm, el, fmt(x["pitch_couple_nm_per_deg"], 1), fmt(x.get("sealed_pitch_couple_nm_per_deg"), 1), fmt(x["roll_couple_nm_per_deg"], 1),
                             fmt(x["axial_n_per_mm"], 0), fmt(b["pitch"]["f_n_hz"], 2), fmt(b["roll"]["f_n_hz"], 2), fmt(b["axial"]["f_n_hz"], 1),
                             fmt(x["yaw"]["f_n_hz"], 2) + (" (lower bound)" if x["yaw"]["lower_bound"] else ""), fmt(b["pitch"]["zeta"], 3),
                             fmt(wu.get("amplitude_deg"), 3), fmt(ws.get("amplitude_deg"), 3)])
        L += table(["Point", "eta PU", "Pitch N m/deg", "Pitch sealed", "Roll N m/deg", "Axial N/mm", "f_n pitch Hz", "f_n roll Hz", "f_n axial Hz",
                    "f_n yaw Hz", "zeta pitch", "Walk amp unsealed deg", "Walk amp sealed deg"], rows)
    L += ["## Yaw", ""] + [f"- {f}: " + (f"f_n {fmt(r['yaw']['f_n_hz'], 2)} Hz from {r['yaw']['source']}" if "f_n_hz" in r["yaw"] else r["yaw"].get("skipped", "-"))
                           for f, r in o["families"].items()] + [""]
    yf = [(f, r["yaw_full_solve"]) for f, r in o["families"].items() if "yaw_full_solve" in r]
    if yf:
        L += ["Full-solve yaw (docstring 12; replaces the skip above):", ""]
        L += [f"- {f}: f_n {fmt(y['f_n_hz'], 2)} Hz, K {fmt(y['K_nm_per_deg'], 2)} N m/deg ({y['design_point']}; "
              + ("disc torsion + tendon twist" if y["disc_torsion_included"] else "tendon twist only: a lower bound") + ")" for f, y in yf] + [""]
    L += ["## Noise (D12, qualitative)", ""]
    L += table(["Source", "Mechanism", "Families", "How to quiet it", "Tag"], [[x["source"], x["mechanism"], x["families"], x["quiet_it"], x["tag"]] for x in o["noise"]["rows"]])
    se = o["noise"]["stop_energy"]
    L += [f"Trunk kinetic energy at {fmt(se['block_angular_velocity_rad_s'], 1)} rad/s: {fmt(se['trunk_kinetic_energy_j'], 2)} J (I pitch {fmt(se['I_pitch_kgm2'], 2)} kg m2); {se['note']} (qualitative).", ""]
    L += ["## Outside this estimate", ""] + [f"- {x}" for x in o["outside_estimate"]] + [""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DATA))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    o = rnd(compute())
    (out / "dynamics.json").write_text(json.dumps(o, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (out / "dynamics_tables.md").write_text(tables(o) + "\n", encoding="utf-8")
    return o


if __name__ == "__main__":
    main()
