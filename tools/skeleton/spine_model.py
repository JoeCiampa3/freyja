"""The spine model (spine-model brief 1, memo 130): the fitted vertebrae T1 to L5 over a fixed pelvis, posed as a human spine and as the V1
column with no springs, both from one rest geometry.

Rest. The fitted skeleton's sculpt posture in the CAD workbench frame (mm, x anterior, y up, z right), the frame of `torso_fit.json` and of the
workbench body mesh. Each level T1/2 .. L5/S1 has a centre and a frame (n, ap, ml): the area-weighted centroid of its disc mesh and round 2's
`levels.frame_from_normal` of the disc's least principal axis (`levels.measure_disc`'s first steps, imported read-only). At zero bend every
vertebra is at its fitted position.

Angles, degrees, per level: fe + = flexion (the upper vertebra's top goes anterior: a turn about -ml), lb + = bend to the right (about +ap),
ar + = about +n (right hand: the upper front turns to the person's left; twist_fit's sign). One level's turn is R = R(-ml, fe) R(ap, lb)
R(n, ar) about the rest axes [design: one fixed order; the pose table moves one axis at a time except walking]. The chain runs up from the
pelvis: X(upper) = X(lower) T(level), T(level) the turn about the level's centre, so a lower level's turn carries everything above it.

Human: all 17 levels, per-level angle = total x rom.json `shares.whole_t1_s1` (in vivo where it exists; the source tags ride along),
about the disc centre. A total past what the ranges allow is refused with a message, never clipped (`RangeRefused`).
Machine (memo 124's V1 column, no springs): T1/2 .. T7/8 rigid; T8/9 the twist joint, twist only, about `twist_choice.json`'s
recommended axis, range +/- its range_each_way_deg; T9/10 .. L5/S1 the pivots, which bend forward/back and to the side as round 3's solver
gives (`spine_machine.py`) and do not twist (their 1.6 deg play is not modelled). Pivot centre: the disc centre moved by `detail.json`
pivot_fit's seat shift along ap and its drop along -n [assumption: the dome's sphere centre height is not in round 3's files; round 3's
2D model turns about the unmoved disc centres].

`fy skeleton spine-model [--check]` writes `data/skeleton/spine_model.json` (`spine-model/1`): the levels, the vertebrae, both variants'
joints and ranges, and the solver's inputs (round 3's column arrays for the page). No mesh vertices.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
SCHEMA = "spine-model/1"
OUT = "data/skeleton/spine_model.json"
R3 = "experiments/dg-007-spine-column-r3/package"
R3_SCRIPTS = f"{R3}/scripts"
R2_SCRIPTS = f"{R3}/r2/package/scripts"
ROM = f"{R3}/data/rom.json"
TWIST = f"{R3}/data/twist_choice.json"
DETAIL = f"{R3}/data/detail.json"
DISCS = "cad/workbench/mesh/skeleton/freyja-skeleton-discs.obj"
COLUMN = "data/skeleton/spine_column.json"
CODE_INPUTS = [f"{R3_SCRIPTS}/springlib.py", f"{R3_SCRIPTS}/build_spring_model.py", f"{R3_SCRIPTS}/lead_column.py", f"{R3_SCRIPTS}/meshlib.py",
               f"{R3_SCRIPTS}/r2path.py", f"{R2_SCRIPTS}/column.py", f"{R2_SCRIPTS}/spinelib.py", f"{R2_SCRIPTS}/levels.py",
               f"{R2_SCRIPTS}/leadcheck.py"]
# the round 2 files round 3's solver reads when it builds the column (tests/test_spine_diff.py traces the reads)
SOLVER_DATA = ([f"{R3}/r2/package/data/{n}.json" for n in ("leadcheck", "levels", "reversal", "targets")] + [f"{R3}/r2/inputs/spine_articulation.json"]
               + [f"{R3}/data/{n}.json" for n in ("spring_fit3", "spring_set")])      # the spring presets (memo 130, decision 2)

VERTEBRAE = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5"]
BASE = "pelvis"
LEVELS = [f"{a}/{b[1:] if a[0] == b[0] else b}" for a, b in zip(VERTEBRAE, VERTEBRAE[1:] + ["S1"])]
TWIST_LEVEL = "T8/9"
PIVOTS = LEVELS[LEVELS.index("T9/10"):]
AXES = ("fe", "lb", "ar")
ROUND = 6
HUMAN_KEYS = {"flex": "flex_deg", "ext": "ext_deg", "lb": "lb_each_way_deg", "ar": "ar_each_way_deg"}


class RangeRefused(ValueError):
    """A commanded total the variant cannot take without a level past its range."""


def _rel(p) -> str:
    return Path(p).as_posix()


def _sha12(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:12]


def _num(x, nd=ROUND) -> float:
    return round(float(x), nd) + 0.0


def _vec(v, nd=ROUND) -> list:
    return [_num(c, nd) for c in v]


def upper_lower(level: str):
    """('T8', 'T9') for 'T8/9'; L5/S1's lower is the pelvis (S1 is part of it)."""
    i = LEVELS.index(level)
    return VERTEBRAE[i], (VERTEBRAE[i + 1] if i + 1 < len(VERTEBRAE) else BASE)


def r3_import(root=REPO):
    """Round 3's scripts on sys.path (read-only use) and the modules this model needs."""
    for d in (R3_SCRIPTS, R2_SCRIPTS):
        p = str(Path(root) / d)
        if p not in sys.path:
            sys.path.insert(0, p)
    import build_spring_model as B   # noqa: E402
    import levels as L2              # noqa: E402
    import meshlib as ml             # noqa: E402
    import springlib as S            # noqa: E402
    return S, B, L2, ml


# ------------------------------------------------------------------------------------------------------------------------- rotations

def rot(axis, deg) -> np.ndarray:
    """3x3 turn of `deg` about the unit vector `axis` (right hand, Rodrigues)."""
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def about(point, R) -> np.ndarray:
    """4x4: turn R about `point`."""
    p = np.asarray(point, float)
    X = np.eye(4)
    X[:3, :3] = R
    X[:3, 3] = p - R @ p
    return X


def level_turn(frame: dict, fe=0.0, lb=0.0, ar=0.0) -> np.ndarray:
    """R(-ml, fe) R(ap, lb) R(n, ar), the rest axes in the workbench frame."""
    ap, n, ml = (np.asarray(frame[k], float) for k in ("ap", "n", "ml"))
    return rot(-ml, fe) @ rot(ap, lb) @ rot(n, ar)


def chain(model: dict, joints: dict) -> dict:
    """{bone: 4x4} from {level: 4x4 turn of the upper over the lower}, pelvis fixed; a level absent turns nothing."""
    X = {BASE: np.eye(4)}
    for level in reversed(LEVELS):
        up, lo = upper_lower(level)
        X[up] = X[lo] @ joints.get(level, np.eye(4))
    return X


def pose_human(model: dict, total: dict) -> tuple:
    """(per-level angles {level: {fe, lb, ar}}, bone transforms) for whole-spine totals {fe, lb, ar} (deg)."""
    ang = human_angles(model, total)
    lv = {L["name"]: L for L in model["levels"]}
    joints = {k: about(lv[k]["centre_mm"], level_turn(lv[k]["frame"], **a)) for k, a in ang.items()}
    return ang, chain(model, joints)


def human_angles(model: dict, total: dict) -> dict:
    """total x share per level and axis; RangeRefused when a total is past the sum of the in-vivo ranges or would put a level past its
    own range (the rom.json shares are rounded to 4 places, so the second limit is a little below the first)."""
    lim = model["human"]["limits_deg"]
    out = {L["name"]: {"fe": 0.0, "lb": 0.0, "ar": 0.0} for L in model["levels"]}
    for ax in AXES:
        t = float(total.get(ax, 0.0))
        if t == 0.0:
            continue
        key = ("flex" if t > 0 else "ext") if ax == "fe" else ax
        word = {"flex": "forward", "ext": "back", "lb": "side", "ar": "twist"}[key]
        sm, mx = lim[key]["sum_of_ranges"], lim[key]["largest_total"]
        if abs(t) > mx:
            raise RangeRefused(f"human: {word} {abs(t):.2f} deg is past what the in-vivo ranges allow: their sum is {sm:.2f} deg, and with "
                               f"rom.json's rounded shares the largest total that keeps every level inside its range is {mx:.4f} deg "
                               f"({lim[key]['limiting_level']}); refused, not clipped")
        for L in model["levels"]:
            out[L["name"]][ax] = t * L["human"]["shares"][key]
    return out


def pose_machine(model: dict, angles: dict) -> dict:
    """Bone transforms from machine per-level angles {level: {fe, lb, ar}}: pivots turn fe and lb about the pivot centre, T8/9 turns ar about
    the twist axis, the rest are rigid (a nonzero angle there is an error)."""
    lv = {L["name"]: L for L in model["levels"]}
    tw = model["machine"]["twist"]
    joints = {}
    for k, a in angles.items():
        m = lv[k]["machine"]
        if m["kind"] == "pivot":
            if a.get("ar", 0.0):
                raise ValueError(f"machine: {k} is a pivot; it does not twist")
            joints[k] = about(m["pivot_mm"], level_turn(lv[k]["frame"], a.get("fe", 0.0), a.get("lb", 0.0), 0.0))
        elif m["kind"] == "twist":
            if a.get("fe", 0.0) or a.get("lb", 0.0):
                raise ValueError(f"machine: {k} only twists")
            joints[k] = about(tw["axis_point_mm"], rot(tw["axis_dir"], a.get("ar", 0.0)))
        elif any(a.get(x, 0.0) for x in AXES):
            raise ValueError(f"machine: {k} is inside the rigid block")
    return chain(model, joints)


def apply(X: np.ndarray, P) -> np.ndarray:
    P = np.asarray(P, float)
    return P @ X[:3, :3].T + X[:3, 3]


# ------------------------------------------------------------------------------------------------------------------------- build

def disc_frames(root=REPO) -> dict:
    """{level: (centre, {n, ap, ml})} from the disc meshes: round 2's surface_pca and frame_from_normal."""
    S, B, L2, ml = r3_import(root)
    discs = ml.read_obj(Path(root) / DISCS)
    out = {}
    for level in LEVELS:
        up, lo = upper_lower(level)
        V, F = discs[f"{up}-{'S1' if lo == BASE else lo}_intervertebral_disc"]
        c, axes = L2.surface_pca(V, F)
        n = axes[:, 2]
        if n[1] < 0:
            n = -n
        n, ap, mlv = L2.frame_from_normal(n)
        out[level] = (c, {"n": n, "ap": ap, "ml": mlv})
    return out


def _tag(e: dict) -> dict:
    return {"tag": e.get("tag", "unsourced"), "source": e.get("source", "")}


def human_part(rom: dict) -> dict:
    iv, sh = rom["in_vivo"], rom["shares"]["whole_t1_s1"]
    per, limits = {}, {}
    for key, rk in HUMAN_KEYS.items():
        vals = {L: float(iv[rk][L]["value"]) for L in LEVELS}
        ratio = {L: vals[L] / sh[key][L] for L in LEVELS}
        worst = min(LEVELS, key=lambda L: (ratio[L], LEVELS.index(L)))
        limits[key] = {"sum_of_ranges": _num(sum(vals.values())), "sum_of_shares": _num(sum(sh[key][L] for L in LEVELS)),
                       "largest_total": _num(min(sum(vals.values()), ratio[worst])), "limiting_level": worst}
        for L in LEVELS:
            d = per.setdefault(L, {"ranges_deg": {}, "shares": {}, "sources": {}})
            d["ranges_deg"][key] = _num(vals[L])
            d["shares"][key] = float(sh[key][L])
            d["sources"][key] = _tag(iv[rk][L])
    return {"per_level": per, "limits_deg": limits}


def machine_part(root, frames) -> tuple:
    S, B, L2, ml = r3_import(root)
    det = json.loads((Path(root) / DETAIL).read_text(encoding="utf-8"))
    pf = {r["level"]: r["chosen"] for r in det["pivot_fit"]["levels"]}
    tw = json.loads((Path(root) / TWIST).read_text(encoding="utf-8"))["recommended"]
    sh = S.load_shares()
    assert sh["levels"] == PIVOTS, sh["levels"]
    lad = B.lead_as_detailed()
    per = {}
    for i, L in enumerate(PIVOTS):
        c, f = frames[L]
        ch = pf[L]
        drop = float(ch.get("pivot_drop_mm", 0.0))
        p = c + float(ch["ap_mm"]) * f["ap"] - drop * f["n"]
        per[L] = {"kind": "pivot", "pivot_mm": _vec(p), "seat_shift_ap_mm": _num(ch["ap_mm"]), "seat_drop_mm": _num(drop),
                  "r_p_mm": _num(ch["r_p_mm"]),
                  "stops_deg": {k: _num(sh["ranges_deg"][k][i]) for k in ("flex", "ext", "lb")},
                  "lever_back_mm": _num(lad["levers_back_mm"][i]), "moving_column_shares": {k: _num(sh["shares"][k][i]) for k in ("flex", "ext", "lb")}}
    per[TWIST_LEVEL] = {"kind": "twist"}
    for L in LEVELS[:LEVELS.index(TWIST_LEVEL)]:
        per[L] = {"kind": "rigid"}
    twist = {"level": tw["level"], "option": tw["option"], "axis_point_mm": _vec(tw["axis_point_mm"]), "axis_dir": _vec(tw["axis_dir"]),
             "range_each_way_deg": _num(tw["range_each_way_deg"]), "stop_deg": _num(tw["stop_deg"])}
    assert twist["level"] == TWIST_LEVEL, twist["level"]
    sums = {k: _num(sum(sh["ranges_deg"][k])) for k in ("flex", "ext", "lb")}
    sums["ar"] = twist["range_each_way_deg"]
    from . import spine_machine as smc
    pr, info, ls = smc.presets(root)
    axes = {k: B.axis_data(False, v["levers_back_mm"]) for k, v in ls.items()}
    ring = B.axis_data(True)
    sets = {}
    for k in smc.SETS:
        st = pr[k]
        ax = {}
        for a in ("fe", "lat"):
            d = dict(axes[st["levers"]][a], T0=[float(st["pre"][g]) for g in B.PRE_ORDER[a]])
            if st["ring"]:                       # the page's buildColumns: the ring's joint stiffness on the lever set's arrays
                d.update(kj_pos=ring[a]["kj_pos"], kj_neg=ring[a]["kj_neg"])
            ax[a] = d
        sets[k] = {"label": info["labels"][k], "note": st["note"], "source": info["sources"][k], "levers": st["levers"], "ring": bool(st["ring"]),
                   "axes": ax, "spring_set": json.loads(json.dumps(smc.spring_set(k, root)))}
    solver = {"default": smc.DEFAULT_SET, "order": list(smc.SETS), "names": PIVOTS, "sets": sets, "x_limit": B.X_LIMIT,
              "reach_backoff_rad": B.REACH_BACKOFF_RAD,
              "what": "round 3's spring presets on its lead column (the page's presets less 'formula'); 'off', stops only, is the brief's machine",
              "source": f"{R3_SCRIPTS}/build_spring_model.py presets, lever_sets, axis_data, PRE_ORDER, state_to_set"}
    return per, twist, solver, sums


def build(root=REPO) -> dict:
    root = Path(root)
    rom = json.loads((root / ROM).read_text(encoding="utf-8"))
    col = json.loads((root / COLUMN).read_text(encoding="utf-8"))
    frames = disc_frames(root)
    hum = human_part(rom)
    mach, twist, solver, msums = machine_part(root, frames)
    levels = []
    for L in LEVELS:
        up, lo = upper_lower(L)
        c, f = frames[L]
        levels.append({"name": L, "upper": up, "lower": lo, "centre_mm": _vec(c), "frame": {k: _vec(f[k]) for k in ("ap", "n", "ml")},
                       "human": hum["per_level"][L], "machine": mach[L]})
    cl = {x["level"]: x for x in col["levels"]}
    verts = [{"name": v, "body_centre_mm": _vec(cl[v]["body_centre_mm"]), "spinous_tip_mm": _vec(cl[v]["spinous_tip"]["mm"]),
              "rest": "the fitted position (identity at zero bend)"} for v in VERTEBRAE]
    files = [ROM, TWIST, DETAIL, DISCS, COLUMN] + CODE_INPUTS + SOLVER_DATA
    input_files = {k: _sha12(root / k) for k in sorted(files)}
    inputs = hashlib.sha256("".join(f"{k} {v}\n" for k, v in input_files.items()).encode()).hexdigest()[:12]
    return {
        "schema": SCHEMA, "generated_by": "tools/skeleton/spine_model.py (fy skeleton spine-model)", "inputs": f"sha256:{inputs}",
        "input_files": input_files,
        "frame": "CAD workbench, mm: x anterior, y up, z right; the fitted skeleton's sculpt posture (torso_fit.json's frame)",
        "conventions": {"angles": "deg per level: fe + flexion (about -ml), lb + right (about +ap), ar + about +n (upper front to the left)",
                        "order": "R = R(-ml, fe) R(ap, lb) R(n, ar) about the rest axes; X(upper) = X(lower) T(level) from the fixed pelvis up",
                        "level_frame": "disc mesh centroid; n = least principal axis (up), ap in the x-y plane anterior, ml = ap x n (right)"},
        "vertebrae": verts, "base": BASE, "levels": levels,
        "human": {"shares": "rom.json shares.whole_t1_s1", "ranges": "rom.json in_vivo", "limits_deg": hum["limits_deg"]},
        "machine": {"twist": twist, "pivots": PIVOTS, "stop_sums_deg": msums, "solver": solver,
                    "pivot_centre": "disc centre + detail.json pivot_fit seat shift along ap - its drop along n [assumption]",
                    "lumbar_twist": "0: the pivots' 1.6 deg play is not modelled"},
    }


def dumps(doc: dict) -> str:
    return json.dumps(doc, sort_keys=True, indent=1) + "\n"


def stale_inputs(doc: dict, root=REPO) -> list:
    """The recorded inputs that are absent or no longer hash as recorded, by path."""
    return sorted(k for k, v in doc["input_files"].items() if not (Path(root) / k).exists() or _sha12(Path(root) / k) != v)


def check_file(rel: str, command: str, root=REPO, out=print) -> int:
    """`--check` for a generated file with `input_files`: 0 when every input hashes as recorded; else 1, naming the inputs that moved and
    those that are absent (a gitignored mesh absent here cannot be checked)."""
    root = Path(root)
    target = root / rel
    if not target.exists():
        out(f"fy skeleton {command}: {rel} is missing; run `fy skeleton {command}`")
        return 1
    doc = json.loads(target.read_text(encoding="utf-8"))
    bad = stale_inputs(doc, root)
    absent = [k for k in bad if not (root / k).exists()]
    moved = [k for k in bad if k not in absent]
    if not bad:
        out(f"fy skeleton {command}: {rel} is current")
        return 0
    words = ([f"{', '.join(moved)} moved"] if moved else []) + ([f"{', '.join(absent)} absent, cannot be checked"] if absent else [])
    out(f"fy skeleton {command}: {rel} is {'stale' if moved else 'unchecked'}: {'; '.join(words)}")
    return 1


def load(root=REPO) -> dict:
    return json.loads((Path(root) / OUT).read_text(encoding="utf-8"))


def run(root=REPO, check=False, out=print) -> int:
    root = Path(root)
    target = root / OUT
    if check:
        return check_file(OUT, "spine-model", root, out)
    text = dumps(build(root))
    old = target.read_text(encoding="utf-8") if target.exists() else None
    if old != text:
        target.write_text(text, encoding="utf-8", newline="\n")
    out(f"spine model: {len(LEVELS)} levels, {len(VERTEBRAE)} vertebrae; {OUT} {'unchanged' if old == text else 'written'}")
    return 0
