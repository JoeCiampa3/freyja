"""dg-014: the adduction map, put together from the contact grid (contact_map.py) and the sourced joint end (data/sources.yaml).

One entry point:
    python experiments/dg-014-shoulder-adduction-map/package/scripts/adduction_map.py [--grid DIR] [--check DIR] [--out DIR] [--fig-dir DIR]

For every flexion angle of the grid it gives, in degrees of adduction of the model's second shoulder hinge (positive toward the midline):
  free      first contact of the arm (upper arm and forearm, hard skin, 0 mm) with the rest of the body: below it nothing touches
  hand      the same with the hand included (the mesh's hand has a splayed thumb; reported, not used as the reference)
  give10    the line where the arm's skin is 10 mm inside the body's (the ticket's soft-tissue sensitivity)
  forearm   first contact of the forearm alone: past it the arm's distal half is in the body, whatever the shoulder's shells do
  joint     the sourced joint end, horizontal adduction past the sagittal plane at 90 degrees of flexion (a constant)
  hard      min(joint, forearm)
The zone between `free` and `hard` is where the upper arm presses on the chest: reachable only if the shells there give way or are cut back.

It also writes the short table (gate G3), the depth the daily tasks and adr-0025's required set need, the distance from the gimbal's lower
singular end to each zone, the model's own primitive-geom contact line, and what each treatment option does to the committed runs (gate G4's
static part; the simulated part is treatments.py). No timestamps, no absolute paths, sorted keys.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import contact_map as cm  # noqa: E402

REPO = cm.REPO
PACKAGE = cm.PACKAGE
SOURCES = PACKAGE / "data" / "sources.yaml"
AXIS = REPO / "data" / "shoulder" / "axis_search.json"
AXIS_INPUTS = REPO / "data" / "shoulder" / "inputs" / "axis_search.yaml"
SNAPSHOT = REPO / "params" / "snapshot.csv"
G3_GATE_DEG = 2.0            # the ticket's G3
GIVE_MM = (10.0, 20.0, 30.0)
ARM_NO_HAND = (0, 1)         # indices into contact_map.ARM: upper arm, forearm
FOREARM = (1,)
ARM_ALL = (0, 1, 2)


def rel(p) -> str:
    return Path(p).resolve().relative_to(REPO).as_posix()


def sha12(p) -> str:
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]


def direction(fe, aa):
    """Humerus direction in thorax axes (x anterior, y left, z up), right arm, for the model's chain: fe about -y, then aa about the carried x."""
    f, a = np.radians(fe), np.radians(aa)
    return np.stack([np.cos(a) * np.sin(f), np.sin(a), -np.cos(a) * np.cos(f)], axis=-1)


def from_isb(plane, elevation):
    """ISB plane of elevation (0 abduction, +90 forward) and elevation (from straight down), right arm -> (fe, aa) of the model's chain."""
    p, t = np.radians(plane), np.radians(elevation)
    d = np.array([np.sin(t) * np.sin(p), -np.sin(t) * np.cos(p), -np.cos(t)])
    return float(np.degrees(np.arctan2(d[0], -d[2]))), float(np.degrees(np.arcsin(d[1])))


def from_direction(d):
    return float(np.degrees(np.arctan2(d[0], -d[2]))), float(np.degrees(np.arcsin(d[1] / np.linalg.norm(d))))


def load_grid(directory):
    z = np.load(Path(directory) / "contact_map_grid.npz")
    assert tuple(z["segments"]) == cm.ARM and tuple(z["obstacles"]) == cm.OBSTACLES
    return z["fe_deg"], z["aa_deg"], z["depth_by_pair_mm"]


def depth_of(pairs, segs):
    return pairs[:, :, :, list(segs)].max(axis=(2, 3))


def line(aa, depth, tol):
    """First contact per flexion row (contact_map.limit): None where the row never clears or never touches, with the state."""
    out, states = [], []
    for row in depth:
        v, state, _ = cm.limit(aa, row, tol)
        out.append(np.nan if v is None else v)
        states.append(state)
    return np.array(out), states


def who(aa, pairs, segs, tol=0.0):
    out = []
    for row in pairs:
        sub = row[:, :, list(segs)]
        v, state, k = cm.limit(aa, sub.max(axis=(1, 2)), tol)
        if k is None:
            out.append(None)
            continue
        i, j = np.unravel_index(int(np.argmax(sub[k])), sub[k].shape)
        out.append(f"{cm.ARM[list(segs)[j]]} on {cm.OBSTACLES[i]}")
    return out


def bilinear(fe, aa, grid, f, a):
    f = float(np.clip(f, fe[0], fe[-1]))
    a = float(np.clip(a, aa[0], aa[-1]))
    i = int(np.clip(np.searchsorted(fe, f) - 1, 0, len(fe) - 2))
    j = int(np.clip(np.searchsorted(aa, a) - 1, 0, len(aa) - 2))
    u = (f - fe[i]) / (fe[i + 1] - fe[i])
    v = (a - aa[j]) / (aa[j + 1] - aa[j])
    return float((1 - u) * (1 - v) * grid[i, j] + u * (1 - v) * grid[i + 1, j] + (1 - u) * v * grid[i, j + 1] + u * v * grid[i + 1, j + 1])


def joint_end():
    doc = yaml.safe_load(SOURCES.read_text(encoding="utf-8"))
    src = {s["id"]: s for s in doc["sources"]}
    rows = {(v["quantity"], v.get("sex")): v for v in src["moromizato_2016"]["values"]}
    f = rows[("shoulder horizontal flexion", "female")]
    m = rows[("shoulder horizontal flexion", "male")]
    jarm = next(v for v in src["jarm_joa_standard"]["values"] if v["quantity"].startswith("horizontal flexion"))
    return {"value_deg": round(f["value"] - 90.0, 1), "sd_deg": f["sd"], "n": f["n"], "horizontal_flexion_deg": f["value"],
            "source": "Moromizato et al. 2016, J Physiol Anthropol 35:23, doi 10.1186/s40101-016-0112-8, Table 1, Shoulder horizontal flexion, Female mean and SD",
            "verbatim": f["verbatim"], "assumption": "zero of horizontal flexion is the arm abducted 90 degrees (the JARM definition); the paper's Methods do not state it",
            "compare": {"moromizato_male_deg": round(m["value"] - 90.0, 1), "jarm_reference_deg": round(jarm["value"] - 90.0, 1)},
            "away_from_fe_90": {"tag": "[design]", "what": "the value is measured at 90 degrees of flexion only; carrying it as a constant to every other flexion angle is this goal's choice",
                                "jarm_supplementary_adduction": jarm_anchors(src)}}


def jarm_anchors(src):
    """The Japanese standard's supplementary adduction test (75 degrees from vertical, done at 20 or 45 degrees of flexion), as the model's two angles:
    the humerus is 75 degrees from straight down in the plane that holds the vertical and the direction (sin fe0, 0, -cos fe0) turned toward the midline."""
    v = next(x for x in src["jarm_table_reprints"]["values"] if x["quantity"].startswith("adduction, supplementary"))
    out = []
    for fe0 in (20.0, 45.0):
        # a rotation of the arm, already flexed by fe0, about the anteroposterior axis through the shoulder until it is 75 degrees from the vertical line
        f0 = np.radians(fe0)
        best = min(((abs(np.degrees(np.arccos(np.cos(a) * np.cos(f0))) - float(v["value"])), np.degrees(a)) for a in np.radians(np.arange(0.0, 90.0, 0.01))))
        out.append({"at_flexion_deg": fe0, "from_vertical_deg": float(v["value"]), "as_aa_deg": round(float(best[1]), 1)})
    return {"read": src["jarm_table_reprints"]["read"], "verbatim": v["verbatim"], "anchors": out,
            "reading": "a reference value, not a sample mean, read in a reprint; it says the joint's own end at low flexion is past 47.1, so the constant is on the low side there"}


def tasks():
    """The daily tasks with a plane of elevation past 90 that data/sources.yaml holds, as (fe, aa); and adr-0025's B1 cross-body edge."""
    doc = yaml.safe_load(SOURCES.read_text(encoding="utf-8"))
    src = {s["id"]: s for s in doc["sources"]}
    def val(sid, start):
        return next(v["value"] for v in src[sid]["values"] if v["quantity"].startswith(start))
    raw = [("touch the other shoulder", "sheikhzadeh_2008", val("sheikhzadeh_2008", "humerothoracic plane of elevation, touch contralateral shoulder"), 54.0),
           ("touch the other ear", "sheikhzadeh_2008", val("sheikhzadeh_2008", "humerothoracic plane of elevation, touch contralateral ear"), 62.0),
           ("perineal care, other-side arm", "gates_2016", val("gates_2016", "plane of elevation, perineal care"), 63.0),
           ("deodorant", "gates_2016", val("gates_2016", "plane of elevation, deodorant"), 55.0)]
    out = []
    for name, sid, plane, elev in raw:
        f, a = from_isb(plane, elev)
        out.append({"task": name, "source": sid, "isb_plane_deg": plane, "isb_elevation_deg": elev, "fe_deg": round(f, 1), "aa_deg": round(a, 1)})
    return out


def b1_edge():
    inp = yaml.safe_load(AXIS_INPUTS.read_text(encoding="utf-8"))["required"]["B1"]
    plane = float(inp["plane_max"]["value"])
    return plane, [from_isb(plane, t) for t in np.arange(float(inp["elevation_min"]["value"]), float(inp["elevation_max"]["value"]) + 0.5, 1.0)]


def singular_end():
    u1 = np.array(json.loads(AXIS.read_text(encoding="utf-8"))["basins"][1]["u1"], float)
    low = -u1 if u1[2] > 0 else u1            # the lower end: down, forward, medial (adr-0025 D2b)
    return low / np.linalg.norm(low)


def angle_to_region(fe, aa, mask, d):
    """Smallest angle (deg) from direction d to any grid pose in `mask`, and that pose."""
    F, A = np.meshgrid(fe, aa, indexing="ij")
    D = direction(F, A)
    ang = np.degrees(np.arccos(np.clip(D @ d, -1, 1)))
    ang = np.where(mask, ang, np.inf)
    k = np.unravel_index(int(np.argmin(ang)), ang.shape)
    return float(ang[k]), float(fe[k[0]]), float(aa[k[1]])


def primitive_line(fe_values, aa_values):
    """The model's own contact: first adduction at which MuJoCo reports a contact (distance < 0) between a right-arm geom and any other body's geom, per flexion."""
    import mujoco
    m = mujoco.MjModel.from_xml_path(str(cm.MODEL))
    d = mujoco.MjData(m)
    q = {n: m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)] for n in ("shoulder_fe_right", "shoulder_aa_right")}
    arm = {mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n) for n in ("upper_arm_right", "forearm_right", "hand_right")}
    out = []
    for f in fe_values:
        first = None
        for a in aa_values:
            d.qpos[:] = m.qpos0
            d.qpos[q["shoulder_fe_right"]] = np.radians(f)
            d.qpos[q["shoulder_aa_right"]] = np.radians(a)
            mujoco.mj_forward(m, d)
            hit = any(c.dist < 0 and ((m.geom_bodyid[c.geom1] in arm) != (m.geom_bodyid[c.geom2] in arm)) for c in d.contact[:d.ncon])
            if hit:
                first = float(a)
                break
        out.append(first)
    return out


STEP_DEG = 6.0               # a change larger than this between neighbouring rows is a step of the first-contact function (a new body enters the sweep), not a slope


def steps_of(fe, y):
    """Intervals [fe_i, fe_i+1] across which the line steps by more than STEP_DEG."""
    return [(float(fe[i]), float(fe[i + 1])) for i in range(len(fe) - 1) if abs(y[i + 1] - y[i]) > STEP_DEG]


def table_value(tx, ty, steps, f):
    """The table's reading at flexion f: linear between rows; inside a step interval the lower of its two ends (the safe side)."""
    f = np.atleast_1d(np.asarray(f, float))
    out = np.interp(f, tx, ty)
    for lo, hi in steps:
        inside = (f > lo) & (f < hi)
        out[inside] = min(float(np.interp(lo, tx, ty)), float(np.interp(hi, tx, ty)))
    return out


def primitive_pairs():
    """Which arm-body geom pairs the model collides at all, at fe 90 and aa 47 (deep in the chest by the map): MuJoCo filters a body against its parent."""
    import mujoco
    m = mujoco.MjModel.from_xml_path(str(cm.MODEL))
    d = mujoco.MjData(m)
    q = {n: m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)] for n in ("shoulder_fe_right", "shoulder_aa_right")}
    ua = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "upper_arm_right")
    th = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "thorax")
    d.qpos[:] = m.qpos0
    d.qpos[q["shoulder_fe_right"]] = np.radians(90.0)
    d.qpos[q["shoulder_aa_right"]] = np.radians(47.0)
    mujoco.mj_forward(m, d)
    pairs = sorted({tuple(sorted((m.body(m.geom_bodyid[c.geom1]).name, m.body(m.geom_bodyid[c.geom2]).name))) for c in d.contact[:d.ncon] if c.dist < 0})
    return {"upper_arm_parent_is_thorax": bool(m.body_parentid[ua] == th),
            "filterparent_disabled": bool(m.opt.disableflags & mujoco.mjtDisableBit.mjDSBL_FILTERPARENT),
            "contacts_at_fe_90_aa_47": [list(p_) for p_ in pairs if any("arm" in x or "hand" in x for x in p_) and any("right" in x for x in p_)]}


def short_table(fe, y, fe_check, y_check, gate=G3_GATE_DEG):
    """Greedy breakpoints (a subset of the grid's own rows, both ends of every step always kept) until the table is within three quarters of
    `gate` of every row of the check grid outside the step intervals (three quarters, so the table is not built on the gate's edge)."""
    steps = steps_of(fe, y)
    keep = {0, len(fe) - 1} | {int(np.argmin(np.abs(fe - e))) for st in steps for e in st}
    outside = np.ones(len(fe_check), bool)
    for lo, hi in steps:
        outside &= ~((fe_check > lo) & (fe_check < hi))
    while True:
        k = sorted(keep)
        err = np.where(outside, np.abs(table_value(fe[k], y[k], steps, fe_check) - y_check), 0.0)
        if err.max() <= gate * 0.75 or len(keep) == len(fe):
            return k, steps
        worst = float(fe_check[int(np.argmax(err))])
        keep.add(int(next(i for i in np.argsort(np.abs(fe - worst)) if i not in keep)))


def snapshot_value(key):
    for row in SNAPSHOT.read_text(encoding="utf-8").splitlines():
        p = row.split(",")
        if p[0] == key:
            return float(p[1])
    raise KeyError(key)


def build(grid_dir, check_dir):
    fe, aa, pairs = load_grid(grid_dir)
    arm = depth_of(pairs, ARM_NO_HAND)
    free, free_state = line(aa, arm, 0.0)
    hand, _ = line(aa, depth_of(pairs, ARM_ALL), 0.0)
    forearm, forearm_state = line(aa, depth_of(pairs, FOREARM), 0.0)
    gives = {g: line(aa, arm, g)[0] for g in GIVE_MM}
    clear5, _ = line(aa, arm, -5.0)
    joint = joint_end()
    J = joint["value_deg"]
    hard = np.where(np.isnan(forearm), J, np.minimum(forearm, J))
    binds_free = who(aa, pairs, ARM_NO_HAND)
    binds_fore = who(aa, pairs, FOREARM)

    rows = []
    for i, f in enumerate(fe):
        rows.append({"fe_deg": float(f), "free_deg": r(free[i]), "free_binds": binds_free[i], "with_hand_deg": r(hand[i]), "clear_5mm_deg": r(clear5[i]),
                     **{f"give_{int(g)}mm_deg": r(gives[g][i]) for g in GIVE_MM},
                     "forearm_deg": r(forearm[i]), "forearm_binds": binds_fore[i], "hard_deg": r(hard[i]),
                     "hard_binds": "joint" if (np.isnan(forearm[i]) or forearm[i] >= J) else binds_fore[i]})

    # G3: the short table against the finer grid
    table = None
    if check_dir is not None:
        fe_c, aa_c, pairs_c = load_grid(check_dir)
        free_c, _ = line(aa_c, depth_of(pairs_c, ARM_NO_HAND), 0.0)
        fore_c, _ = line(aa_c, depth_of(pairs_c, FOREARM), 0.0)
        hard_c = np.where(np.isnan(fore_c), J, np.minimum(fore_c, J))
        kf, sf = short_table(fe, free, fe_c, free_c)
        kh, sh = short_table(fe, hard, fe_c, hard_c)
        keep = sorted(set(kf) | set(kh))
        tx = fe[keep]
        tf = np.round(free[keep], 1)
        th = np.round(hard[keep], 1)                      # the rounded table is what a tool holds: it is checked as rounded
        def errs(ty, steps, yc):
            e = table_value(tx, ty, steps, fe_c) - yc
            inside = np.zeros(len(fe_c), bool)
            for lo, hi in steps:
                inside |= (fe_c > lo) & (fe_c < hi)
            return (float(np.abs(e[~inside]).max()), int(inside.sum()), float(e[inside].max()) if inside.any() else None, float(e[inside].min()) if inside.any() else None)
        ef, eh = errs(tf, sf, free_c), errs(th, sh, hard_c)
        table = {"rows": [{"fe_deg": float(x), "free_deg": float(a_), "hard_deg": float(b_)} for x, a_, b_ in zip(tx, tf, th)],
                 "rule": "linear between rows; inside a step interval the lower of the interval's two ends",
                 "steps_free": [list(s_) for s_ in sf], "steps_hard": [list(s_) for s_ in sh], "step_threshold_deg": STEP_DEG,
                 "gate_deg": G3_GATE_DEG, "rounded_to_deg": 0.1,
                 "largest_error_free_deg": round(ef[0], 3), "largest_error_hard_deg": round(eh[0], 3),
                 "check_angles_inside_steps": {"free": ef[1], "hard": eh[1]},
                 "inside_steps_hard_table_minus_computed_deg": {"max": None if eh[2] is None else round(eh[2], 2), "min": None if eh[3] is None else round(eh[3], 2)},
                 "inside_steps_hard_table_can_be_under_by_deg": [round(abs(float(np.interp(hi, tx, th)) - float(np.interp(lo, tx, th))), 1) for lo, hi in sh],
                 "checked_against": {"grid": Path(check_dir).name, "flexion_angles": int(len(fe_c)), "fe_step_deg": float(fe_c[2] - fe_c[1])},
                 "passes": bool(max(ef[0], eh[0]) <= G3_GATE_DEG)}

    # what the daily tasks and the required set need
    need = []
    for t in tasks():
        dep = bilinear(fe, aa, arm, t["fe_deg"], t["aa_deg"])
        need.append({**t, "free_at_fe_deg": r(np.interp(t["fe_deg"], fe, free)), "hard_at_fe_deg": r(np.interp(t["fe_deg"], fe, hard)),
                     "depth_mm": round(dep, 1), "zone": zone(t["aa_deg"], np.interp(t["fe_deg"], fe, free), np.interp(t["fe_deg"], fe, hard))})
    plane, edge = b1_edge()
    deps = [(bilinear(fe, aa, arm, f, a), f, a) for f, a in edge]
    worst = max(deps)
    short = max(((a - float(np.interp(f, fe, free))), f, a) for f, a in edge)
    b1 = {"plane_deg": plane, "largest_depth_mm": round(worst[0], 1), "at_fe_deg": round(worst[1], 1), "at_aa_deg": round(worst[2], 1),
          "largest_shortfall_of_free_deg": round(short[0], 1), "shortfall_at_fe_deg": round(short[1], 1), "shortfall_at_aa_deg": round(short[2], 1),
          "edge_points_past_free": int(sum(a > float(np.interp(f, fe, free)) for f, a in edge)), "edge_points": len(edge),
          "edge_points_past_hard": int(sum(a > float(np.interp(f, fe, hard)) for f, a in edge))}

    # what leaving the hand out of the reference arm costs: the free line with the hand counted, less the reference free line
    both = ~np.isnan(hand) & ~np.isnan(free)
    dh = np.where(both, hand - free, 0.0)
    ih = int(np.argmin(dh))
    hand_cost = {"largest_drop_of_the_free_line_with_the_hand_deg": r(-dh[ih]), "at_fe_deg": r(fe[ih]),
                 "flexion_angles_where_the_hand_lowers_it_by_over_half_a_degree": [r(f) for f, d in zip(fe, dh) if d < -0.5],
                 "with_the_hand_at_fe_0_deg": r(np.interp(0.0, fe, np.where(np.isnan(hand), 0.0, hand)))}

    # the same three questions with the keep-out moved 25, 50 and 100 mm down the arm (5 degree grids). 195 mm leaves 98 of the upper arm's
    # 293 mm in the contact test: it is carried as the far end of the sensitivity, not as a candidate.
    by_keepout = {}
    for name in ("keepout120", "keepout145", "keepout195"):
        gd = Path(grid_dir).parent / name
        if not (gd / "contact_map_grid.npz").exists():
            continue
        fe_k, aa_k, pairs_k = load_grid(gd)
        arm_k = depth_of(pairs_k, ARM_NO_HAND)
        free_k, _ = line(aa_k, arm_k, 0.0)
        s0k = json.loads((gd / "contact_map.json").read_text(encoding="utf-8"))["keepout"]["s0_mm"]
        tk = [{"task": t["task"], "depth_mm": round(bilinear(fe_k, aa_k, arm_k, t["fe_deg"], t["aa_deg"]), 1),
               "zone": "free" if t["aa_deg"] <= float(np.interp(t["fe_deg"], fe_k, free_k)) else "press"} for t in need]
        dk = [bilinear(fe_k, aa_k, arm_k, f, a) for f, a in edge]
        low_k = singular_end()
        mask_k = aa_k[None, :] <= np.where(np.isnan(free_k), aa_k[-1], free_k)[:, None]
        by_keepout[name] = {"keepout_mm": s0k, "free_at_fe_90_deg": r(np.interp(90.0, fe_k, free_k)), "tasks": tk,
                            "b1_edge_points_past_free": int(sum(a > float(np.interp(f, fe_k, free_k)) for f, a in edge)), "b1_largest_depth_mm": round(max(dk), 1),
                            "b1_largest_shortfall_of_free_deg": round(max(a - float(np.interp(f, fe_k, free_k)) for f, a in edge), 1),
                            "singular_end_angle_to_free_zone_deg": round(angle_to_region(fe_k, aa_k, mask_k, low_k)[0], 1)}

    # the gimbal's lower singular end
    low = singular_end()
    sf, sa = from_direction(low)
    A = aa[None, :]
    free_mask = A <= np.where(np.isnan(free), aa[-1], free)[:, None]
    give10_mask = A <= np.where(np.isnan(gives[10.0]), aa[-1], gives[10.0])[:, None]
    hard_mask = A <= hard[:, None]
    sing = {"fe_deg": round(sf, 2), "aa_deg": round(sa, 2), "direction_xyz": [round(float(x), 4) for x in low],
            "depth_there_mm": round(bilinear(fe, aa, arm, sf, sa), 1),
            "angle_to_free_zone_deg": rr(angle_to_region(fe, aa, free_mask, low)), "angle_to_10mm_give_deg": rr(angle_to_region(fe, aa, give10_mask, low)),
            "angle_to_hard_zone_deg": rr(angle_to_region(fe, aa, hard_mask, low)),
            "adr_0025_worst_angle_over_required_set_deg": round(float(json.loads(AXIS.read_text(encoding="utf-8"))["basins"][1]["active"][0]["angle_deg"]), 2)}

    # the treatment options, static part: what each box does at the poses the repo already runs
    box_now = snapshot_value("shoulder_adduction")
    i0 = int(np.argmin(np.abs(fe)))
    sweep_top = 0.99 * J
    prim = primitive_line(fe, np.arange(-40.0, 90.01, 0.5))
    treat = {"box_today_deg": box_now, "box_proposed_deg": J,
             "standing_arm": {"fe_deg": 0.0, "aa_deg": 0.0, "margin_to_box_today_deg": box_now - 0.0, "margin_to_box_proposed_deg": J,
                              "free_line_at_fe_0_deg": r(free[i0]), "with_hand_at_fe_0_deg": r(hand[i0]),
                              "depth_arm_mm": round(float(bilinear(fe, aa, arm, 0.0, 0.0)), 1), "depth_with_hand_mm": round(float(bilinear(fe, aa, depth_of(pairs, ARM_ALL), 0.0, 0.0)), 1)},
             "rom_sweep_adduction_leg": {"fe_deg": 0.0, "top_today_deg": 0.99 * box_now, "top_proposed_deg": round(sweep_top, 2),
                                         "depth_at_top_proposed_mm": round(float(bilinear(fe, aa, depth_of(pairs, ARM_ALL), 0.0, sweep_top)), 1),
                                         "degrees_past_free_line": round(sweep_top - float(free[i0]), 1)},
             "share_of_flexion_range_where_box_proposed_exceeds_free": round(float(np.mean(np.where(np.isnan(free), False, J > free))), 3),
             "share_of_flexion_range_where_box_proposed_exceeds_hard": round(float(np.mean(J > hard + 1e-9)), 3),
             "model_primitive_contact_deg": [None if p is None else round(p, 1) for p in prim],
             "model_primitive_pairs": primitive_pairs(),
             "model_primitive_minus_free_deg": {"min": r(np.nanmin(np.array([np.nan if p is None else p for p in prim]) - free)),
                                                "max": r(np.nanmax(np.array([np.nan if p is None else p for p in prim]) - free)),
                                                "flexion_angles_without_primitive_contact": int(sum(p is None for p in prim))},
             "model_primitive_minus_forearm_deg": {"min": r(np.nanmin(np.array([np.nan if p is None else p for p in prim]) - forearm)),
                                                   "max": r(np.nanmax(np.array([np.nan if p is None else p for p in prim]) - forearm))}}
    treat["rom_sweep_adduction_leg"]["with_a_cap_at_the_free_line"] = {"top_deg": round(min(sweep_top, max(float(free[i0]), 0.0)), 2),
                                                                         "depth_mm": round(float(bilinear(fe, aa, arm, 0.0, min(sweep_top, max(float(free[i0]), 0.0)))), 1),
                                                                         "what": "the sweep's adduction end set to the smaller of 99 percent of the box and the map's free line at the sweep's flexion (floored at 0): a reader that does not exist yet"}

    joint["depth_at_fe_90_mm"] = round(bilinear(fe, aa, arm, 90.0, J), 1)
    joint["free_at_fe_90_deg"] = r(np.interp(90.0, fe, free))
    cmj = json.loads((Path(grid_dir) / "contact_map.json").read_text(encoding="utf-8"))
    doc = {"schema": "dg-014-adduction-map/1", "generated_by": rel(__file__),
           "inputs": {"grid": rel(grid_dir), "grid_settings": cmj["settings"], "keepout_s0_mm": cmj["keepout"]["s0_mm"], "body_inputs_sha256_12": cmj["inputs"]["body_inputs_sha256_12"],
                      "sources": {"path": rel(SOURCES), "sha256_12": sha12(SOURCES)}, "axis_search": {"path": rel(AXIS), "sha256_12": sha12(AXIS)},
                      "model": {"path": rel(cm.MODEL), "sha256_12": sha12(cm.MODEL)}},
           "definitions": {"fe": "shoulder_fe, degrees, positive flexion", "aa": "shoulder_aa, degrees, positive adduction (toward the midline)",
                           "pose": "rotation 0, elbow straight, wrist 0, everything else at the model's zero pose; right arm, the left is its mirror",
                           "reference_arm": "upper arm below the keep-out and forearm; the hand is reported separately"},
           "joint": joint, "map": rows, "table": table, "tasks": need, "required_set_b1_cross_body_edge": b1, "singular_end": sing, "keepout_sensitivity": by_keepout, "hand_left_out": hand_cost, "treatments": treat}
    return doc, (fe, aa, arm, free, hand, forearm, hard, gives, prim)


def zone(a, free, hard):
    return "free" if a <= free else ("press" if a <= hard else "blocked")


def r(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) or (hasattr(x, "dtype") and np.isnan(x)) else round(float(x), 2)


def rr(t):
    return {"angle_deg": round(t[0], 1), "nearest_fe_deg": t[1], "nearest_aa_deg": t[2]}


def figure(doc, arrays, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fe, aa, arm, free, hand, forearm, hard, gives, prim = arrays
    J = doc["joint"]["value_deg"]
    ink, ink2, grid = "#191919", "#666666", "#e3e3e3"
    blue, orange, aqua = "#257de0", "#f47230", "#00b894"
    fig, ax = plt.subplots(figsize=(13, 7.4), dpi=150)
    top = 62.0
    ax.set_xlim(fe[0], fe[-1]); ax.set_ylim(-32, top)
    # zones: blocked (grey), press on the chest (one orange hue, deeper = darker), free (white)
    ax.fill_between(fe, hard, top, color="#c9c9c9", lw=0, zorder=1)
    for lo, col in ((free, "#fde3d3"), (gives[10.0], "#f9c3a3"), (gives[20.0], "#f3a074"), (gives[30.0], "#e5804d")):
        lo_c = np.minimum(np.where(np.isnan(lo), hard, lo), hard)
        ax.fill_between(fe, lo_c, hard, color=col, lw=0, zorder=2)
    ax.plot(fe, np.minimum(free, hard), color=ink, lw=2.2, zorder=5)
    ax.plot(fe, hard, color=ink, lw=1.2, ls=(0, (5, 3)), zorder=5)
    ax.axhline(J, color=blue, lw=2, zorder=4)
    ax.axhline(0, color=ink2, lw=1.0, zorder=3)
    # the model's box today: adduction ends at 0
    ax.annotate("today's limit in the sheet and model: 0", xy=(fe[0] + 3, 0), xytext=(fe[0] + 3, -4.2), color=ink2, fontsize=10, va="top")
    ax.annotate(f"proposed sheet value: {J:.1f}° (women's cross-body reach at 90°, Moromizato 2016)", xy=(fe[0] + 3, J), xytext=(fe[0] + 3, J + 1.2), color=ink, fontsize=10, va="bottom")
    ax.text(100, 56, "blocked: past the joint's end,\nor the forearm is in the body", color=ink, fontsize=10.5, ha="left", va="center")
    ax.text(97, 33, "upper arm presses on the chest\n(darker = deeper: 10, 20, 30 mm)\nneeds soft or cut-back shells", color=ink, fontsize=10.5, ha="center", va="center")
    ax.text(120, -24, "free: nothing touches (hand not counted)", color=ink, fontsize=11, ha="center")
    ax.annotate("first contact, hard skin", xy=(122, float(np.interp(122, fe, free))), xytext=(128, 12), color=ink, fontsize=10,
                arrowprops=dict(arrowstyle="-", color=ink2, lw=0.8))
    ax.annotate("head in the way", xy=(160, float(np.interp(160, fe, hard))), xytext=(150, 40.5), color=ink, fontsize=10, ha="center",
                arrowprops=dict(arrowstyle="-", color=ink2, lw=0.8))
    ax.text(9, 23, "forearm meets the\ntrunk or thigh", color=ink, fontsize=10, ha="center", va="center")
    # markers
    ax.plot([0], [0], marker="o", ms=9, color=blue, mec="white", mew=2, zorder=8, ls="none")
    ax.annotate("standing arm", xy=(0, 0), xytext=(4, -9), color=ink, fontsize=10, arrowprops=dict(arrowstyle="-", color=ink2, lw=0.8))
    ax.plot([-20, 25], [-13, -13], color=blue, lw=4, solid_capstyle="round", zorder=7)
    ax.text(2.5, -15.2, "arm swing in walking: flexion only, adduction about 0 (extent illustrative, drawn below the 0 line)", color=ink, fontsize=9.5, ha="left", va="top")
    for k, t in enumerate(doc["tasks"]):
        ax.plot([t["fe_deg"]], [t["aa_deg"]], marker="s", ms=8, color=aqua, mec="white", mew=2, zorder=8, ls="none")
    t0 = doc["tasks"][0]
    ax.annotate("daily cross-body tasks\n(touch the other shoulder, ear, …)", xy=(t0["fe_deg"], t0["aa_deg"]), xytext=(66, 22.5), color=ink, fontsize=10, ha="left",
                arrowprops=dict(arrowstyle="-", color=ink2, lw=0.8))
    s = doc["singular_end"]
    ax.plot([s["fe_deg"]], [s["aa_deg"]], marker="X", ms=12, color=orange, mec="white", mew=1.5, zorder=8, ls="none")
    ax.annotate("shoulder gimbal's\nsingular direction", xy=(s["fe_deg"], s["aa_deg"]), xytext=(14, 54.5), color=ink, fontsize=10, ha="left", va="center",
                arrowprops=dict(arrowstyle="-", color=ink2, lw=0.8))
    ax.set_xlabel("shoulder flexion, degrees (0 = arm hanging, 90 = pointing forward, 172 = overhead)", color=ink, fontsize=11)
    ax.set_ylabel("adduction, degrees (toward the midline)", color=ink, fontsize=11)
    ax.set_xticks([-57.3, -30, 0, 30, 60, 90, 120, 150, 172]); ax.set_xticklabels(["-57", "-30", "0", "30", "60", "90", "120", "150", "172"])
    ax.set_yticks([-30, -20, -10, 0, 10, 20, 30, 40, 50, 60])
    ax.grid(color=grid, lw=0.6, zorder=0); ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(ink2)
    ax.tick_params(colors=ink2, labelsize=10)
    ax.set_title("How far the arm can adduct at each flexion angle, and what stops it (right arm, elbow straight)", color=ink, fontsize=13, loc="left", pad=12)
    fig.tight_layout()
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--grid", default=str(PACKAGE / "data" / "fine"))
    ap.add_argument("--check", default=str(PACKAGE / "data" / "finer"))
    ap.add_argument("--out", default=str(PACKAGE / "data"))
    ap.add_argument("--fig-dir", default=str(PACKAGE / "figures"))
    a = ap.parse_args(argv)
    check = a.check if (Path(a.check) / "contact_map_grid.npz").exists() else None
    doc, arrays = build(a.grid, check)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "adduction_map.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    Path(a.fig_dir).mkdir(parents=True, exist_ok=True)
    figure(doc, arrays, Path(a.fig_dir) / "adduction_map.png")
    t = doc["table"]
    print(f"joint end {doc['joint']['value_deg']} deg; table rows {len(t['rows']) if t else 'n/a'}; "
          f"G3 errors free {t['largest_error_free_deg'] if t else 'n/a'} hard {t['largest_error_hard_deg'] if t else 'n/a'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
