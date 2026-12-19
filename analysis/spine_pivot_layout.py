"""The L4/5 bench article's layout (spine pivot CAD brief 1, T1): every feature of the one-level test article of adr-0056, placed in one frame
from the round 3 package's numbers, for the Fusion layout document Joe models in and for the predictions of T3.

Writes data/spine_bench/l45_layout.json (`spine-bench-layout/1`). With `--figures DIR` it also draws the level from the side and from behind,
at neutral and at each stop, over the fitted L4 and L5 meshes (gitignored; the figures need them, the JSON does not).

Frame (the bench frame, [design, this brief]): mm; the L4/5 level-local frame of the round 3 package (round 2's `levels.json`, spec 3) with its
origin moved to the pivot centre, the dome's sphere centre. x is ap (forward), y the disc normal (up), z ml (right): round 3's [ap, n, ml].
A workbench point p (the CAD workbench's mesh posture, where the bone meshes sit) maps to R (p - pivot); `frame` carries R and the pivot.

Every value is an entry {value, unit, source}. The source is a JSON pointer into one of the package files in SOURCES, or a tag: [design, ...]
for a value chosen here or by the brief, [derived: ...] for one computed here from named inputs, [source: ...] for one carried from a named
text. Round 3's own scripts compute the routing and the frame; they are imported read-only from the package (as tools/skeleton/spine_model.py
does) and nothing in the package is changed.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

OUT = "data/spine_bench/l45_layout.json"
SCHEMA = "spine-bench-layout/1"
R3 = "experiments/dg-007-spine-column-r3/package"
R3_SCRIPTS = f"{R3}/scripts"
R2_SCRIPTS = f"{R3}/r2/package/scripts"
DETAIL = f"{R3}/data/detail.json"
LEAD = f"{R3}/data/lead_column.json"
TWIST = f"{R3}/data/twist_choice.json"
BOM = f"{R3}/data/bom.json"
ROM = f"{R3}/data/rom.json"
MATERIALS = f"{R3}/data/materials.json"
LEVELS = f"{R3}/r2/package/data/levels.json"
TARGETS = f"{R3}/r2/package/data/targets.json"
SOURCES = (DETAIL, LEAD, TWIST, BOM, ROM, MATERIALS, LEVELS, TARGETS)
DISC_MESH = "cad/workbench/mesh/skeleton/freyja-skeleton-discs.obj"
LUMBAR_MESH = "cad/workbench/mesh/skeleton/freyja-skeleton-lumbar.obj"

LEVEL, ABOVE, BELOW = "L4/5", "L3/4", "L5/S1"
LEVEL_INDEX = 7                       # L4/5 in round 3's nine moving levels (detail.json pivot_fit.levels, routing.rows, levers.layout.rows)
ROUND = 4
TENDONS = ("back_L", "back_R", "front_L", "front_R", "side_L", "side_R")

# [design, this brief] choices of this session, each named in the memo
CLEAR_MM = 1.0                # the brief's 1 mm (spec 8.3, check 9): tab faces and moved pads clear their neighbours by it
TAB_WIDTH_MM = 5.0            # a reserved tab is a 5 mm wide tongue of its end plate on the mid-line, between the two tendons of its pair
TAB_REACH_MM = 6.0            # how far a tab reaches past the plate's edge (the body's front rim or back wall)
TIE_ROPE_D_MM = 5.0           # phase A centre tie: 5 mm 7x19 AISI 316 (13.0 kN MBL, round 2 sources W2, fetch-summary)
TIE_STEP_DEG = 0.5            # the range is stepped at the brief's 0.5 deg for the tie's clearance
PAD_NORMAL = "n"              # spinous pads face along the disc normal; facet pads along the twist motion


# ------------------------------------------------------------------------------------------------------------------------- helpers

def E(value, unit, source, nd=ROUND):
    return {"value": _r(value, nd), "unit": unit, "source": source}


def _r(x, nd=ROUND):
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (list, tuple, np.ndarray)):
        return [_r(c, nd) for c in x]
    if isinstance(x, (int, float, np.floating, np.integer)):
        return round(float(x), nd) + 0.0
    return x


def ptr(*keys) -> str:
    """An RFC 6901 pointer from keys ('L4/5' becomes 'L4~15')."""
    return "".join("/" + str(k).replace("~", "~0").replace("/", "~1") for k in keys)


def src(file, *keys) -> str:
    return file + "#" + ptr(*keys)


def resolve(root, file, pointer):
    o = json.loads((Path(root) / file).read_text(encoding="utf-8"))
    for tok in pointer.lstrip("/").split("/") if pointer.strip("/") else []:
        tok = tok.replace("~1", "/").replace("~0", "~")
        o = o[int(tok)] if isinstance(o, list) else o[tok]
    return o


def _load(root, rel):
    return json.loads((Path(root) / rel).read_text(encoding="utf-8"))


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def rot(axis, deg):
    k = unit(axis)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    t = math.radians(deg)
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def to_bench_with(R, pivot, p):
    return np.asarray(R, float) @ (np.asarray(p, float) - np.asarray(pivot, float))


X, Y, Z = np.eye(3)


def pose_R(fwd_deg=0.0, side_deg=0.0):
    """Rotation of L4 about the pivot in the bench frame, as round 3's routing poses (detail_route.pose_rot): forward positive turns the
    front down (about -z), side positive bends to the right (about +x)."""
    return rot(X, side_deg) @ rot(-Z, fwd_deg)


def seg_dist(p, a, b):
    """Distances from points p (k, 3) to the segment ab."""
    p = np.atleast_2d(p)
    ab = b - a
    t = np.clip(((p - a) @ ab) / float(ab @ ab), 0.0, 1.0)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


def box_points(centre, normal, side, thick, step=0.25):
    """Points filling a square prism: `side` square in the plane normal to `normal`, from the centre face `thick` along +normal."""
    nrm = unit(normal)
    u = unit(np.cross(nrm, X if abs(nrm[0]) < 0.9 else Z))
    w = np.cross(nrm, u)
    s = np.arange(-side / 2, side / 2 + 1e-9, step)
    h = np.arange(0.0, thick + 1e-9, step)
    g = np.array([[a, b, c] for a in s for b in s for c in h])
    return np.asarray(centre, float) + g[:, 0:1] * u + g[:, 1:2] * w + g[:, 2:3] * nrm


# ------------------------------------------------------------------------------------------------------------------------- round 3

def r3_import(root=ROOT):
    """Round 3's scripts on sys.path (read-only use): its routing and frames, round 2's leadcheck and levels."""
    for d in (R3_SCRIPTS, R2_SCRIPTS):
        p = str(Path(root) / d)
        if p not in sys.path:
            sys.path.insert(0, p)
    import detail_geom as DG    # noqa: E402
    import detail_route as RT   # noqa: E402
    import leadcheck as L       # noqa: E402
    import levels as LV         # noqa: E402
    return DG, RT, L, LV


def input_files(root=ROOT) -> list:
    """The files whose bytes the layout depends on: the package's data it reads, round 2's vendored data and scripts, round 3's routing
    scripts and this script."""
    root = Path(root)
    files = set(SOURCES) | {f"{R3_SCRIPTS}/{n}" for n in ("detail_geom.py", "detail_route.py", "r2path.py")}
    for d in (f"{R3}/r2/package/data", R2_SCRIPTS, f"{R3}/r2/inputs"):
        files |= {p.relative_to(root).as_posix() for p in (root / d).iterdir() if p.is_file() and p.suffix in (".json", ".py")}
    files.add("analysis/spine_pivot_layout.py")
    return sorted(files)


def inputs_hash(root=ROOT) -> str:
    h = hashlib.sha256()
    for rel in input_files(root):
        h.update(rel.encode() + b"\0" + hashlib.sha256((Path(root) / rel).read_bytes()).hexdigest().encode() + b"\n")
    return h.hexdigest()[:12]


def mesh_disc_centre(root=ROOT):
    """The L4/5 disc's centre in the workbench frame from the fitted disc mesh (tools/skeleton/spine_model.disc_frames: round 2's
    surface_pca)."""
    from skeleton import spine_model as sm
    return np.asarray(sm.disc_frames(root)[LEVEL][0], float)


# ------------------------------------------------------------------------------------------------------------------------- build

def build(root=ROOT) -> dict:
    root = Path(root)
    DG, RT, L, LV = r3_import(root)
    det, tw, bom, rom, lev = (_load(root, f) for f in (DETAIL, TWIST, BOM, ROM, LEVELS))
    tg = _load(root, TARGETS)
    i = LEVEL_INDEX
    names = DG.MOVING
    assert names[i] == LEVEL
    li = [x["level"] for x in lev["levels"]].index(LEVEL)
    lvr = lev["levels"][li]
    geo = DG.level_geo()
    fit = det["pivot_fit"]["levels"]
    ch = fit[i]["chosen"]
    lvls = L.lvls_()

    # ---- frame
    nn, ap, ml = geo[LEVEL]["frame"]
    shift, drop = ch["ap_mm"], ch.get("pivot_drop_mm", 0.0)
    P = DG.to_global(LEVEL, shift, 0.0, -drop)
    R = np.vstack([ap, nn, ml])

    def B(p):
        return R @ (np.asarray(p, float) - P)

    def Bv(v):
        return R @ np.asarray(v, float)

    def level_point(level, a, n_off, m=0.0):
        return B(DG.to_global(level, a, m, n_off))

    t_half = {k: geo[k]["t"] / 2 for k in (ABOVE, LEVEL, BELOW)}
    frame = {
        "description": E("mm; x ap forward, y the L4/5 disc normal up, z ml right; origin the pivot centre (the dome's sphere centre). "
                         "bench = rotation . (workbench - pivot_workbench); the workbench is the CAD workbench's mesh posture", "-",
                         "[design, this brief]"),
        "rotation": E(R, "-", "[derived: round 2 levels.frame_from_normal(levels.json levels[L4/5].disc.normal); rows ap, n, ml]", nd=10),
        "pivot_workbench": E(P, "mm", "[derived: levels.json levels[L4/5].disc.centre_mm + detail.json pivot_fit.levels[7].chosen.ap_mm along ap]"),
        "disc_centre_workbench": E(lvr["disc"]["centre_mm"], "mm", src(LEVELS, "levels", li, "disc", "centre_mm")),
        "disc_centre": E(B(geo[LEVEL]["c"]), "mm", "[derived: the disc centre in the bench frame]"),
        "disc_normal_workbench": E(lvr["disc"]["normal"], "-", src(LEVELS, "levels", li, "disc", "normal")),
        "disc_thickness": E(lvr["disc"]["thickness_mm"]["mean"], "mm", src(LEVELS, "levels", li, "disc", "thickness_mm", "mean")),
        "pivot_ap_shift": E(shift, "mm", src(DETAIL, "pivot_fit", "levels", i, "chosen", "ap_mm")),
    }

    # ---- pivot
    PIV = tg["r2"]["leadcheck"]["pivot_custom"]
    rp, rb = ch["r_p_mm"], PIV["bore_mm"] / 2
    z_bore = math.sqrt(rp ** 2 - rb ** 2)
    pivot = {
        "centre": E([0.0, 0.0, 0.0], "mm", "[design, this brief: the bench origin]"),
        "bore_axis": E([0.0, 1.0, 0.0], "-", "[derived: dome and cup bored along the L4/5 normal through the sphere centre, round 2 pivot_custom; "
                                                          "the cup's pre-tilt (cup_axis) is not applied to its bore here, memo 133]"),
        "r_p": E(rp, "mm", src(DETAIL, "pivot_fit", "levels", i, "chosen", "r_p_mm")),
        "rim": E(ch["rim_mm"], "mm", src(DETAIL, "pivot_fit", "levels", i, "chosen", "rim_mm")),
        "seat_od": E(ch["seat_od_mm"], "mm", src(DETAIL, "pivot_fit", "levels", i, "chosen", "seat_od_mm")),
        "margin": E(ch["margin_mm"], "mm", src(DETAIL, "pivot_fit", "levels", i, "chosen", "margin_mm")),
        "r_rim": E(ch["r_rim_mm"], "mm", src(DETAIL, "pivot_fit", "levels", i, "chosen", "r_rim_mm")),
        "tilt_before_rim_deg": E(ch["tilt_before_rim_deg"], "deg", src(DETAIL, "pivot_fit", "levels", i, "chosen", "tilt_before_rim_deg")),
        "dome_height": E(ch["dome_height_mm"], "mm", src(DETAIL, "pivot_fit", "levels", i, "chosen", "dome_height_mm")),
        "cup_recess_below_mean_face": E(ch["cup_recess_below_mean_face_mm"], "mm", src(DETAIL, "pivot_fit", "levels", i, "chosen", "cup_recess_below_mean_face_mm")),
        "bore_d": E(PIV["bore_mm"], "mm", src(TARGETS, "r2", "leadcheck", "pivot_custom", "bore_mm")),
        "cup_wall": E(PIV["cup_t_mm"], "mm", src(TARGETS, "r2", "leadcheck", "pivot_custom", "cup_t_mm")),
        "bore_edge_below_centre": E(z_bore, "mm", "[derived: sqrt(r_p^2 - (bore/2)^2), round 2 leadcheck.pivot_level z_bore]"),
        "cup_bottom_below_centre": E(z_bore + PIV["cup_t_mm"], "mm", "[derived: z_bore + cup wall; equals cup_recess + t/2 (round 2 pivot_level)]"),
        "pocket_depth_band": E([-0.05, 0.05], "mm", "[design, adr-0056 D2: placeholder until the DMC2 qualification]"),
    }
    # spec 17 check 3: round 2 pre-tilts each cup toward forward bend so its range is centred on the level's (r2 spec 4.1 Tilt, leadcheck.tilt_need);
    # L4/5's seat is not moved (ap 0), so round 2's tilt holds. The cup's recess, wall and rim are along its own axis.
    fl, ex, lb = (rom["v1_target"][k][LEVEL]["value"] for k in ("flex_deg", "ext_deg", "lb_each_way_deg"))
    pre = (fl - ex) / 2
    tbr = ch["tilt_before_rim_deg"]
    cup_axis = pose_R(fwd_deg=pre) @ Y
    pivot["cup_pre_tilt_deg"] = E(pre, "deg", "[derived: (forward - back range) / 2, round 2 leadcheck.tilt_need pre_tilt, rom.json v1_target]")
    pivot["cup_axis"] = E(cup_axis, "-", "[derived: the disc normal turned forward by the pre-tilt, as the routing poses forward bend]", nd=8)
    pivot["rim_margin_deg"] = {
        "forward": E(tbr - (fl - pre), "deg", "[derived: tilt before rim - the dome's tilt from the cup axis at the forward stop]"),
        "back": E(tbr - (ex + pre), "deg", "[derived: the same at the back stop]"),
        "side": E(tbr - math.hypot(pre, lb), "deg", "[derived: the same at the side stop, forward-back neutral]"),
        "corner": E(tbr - math.hypot((fl + ex) / 2, lb), "deg", "[derived: the same at a forward-or-back stop with the side stop: round 2's tilt need]"),
        "untilted_forward": E(tbr - fl, "deg", "[derived: the forward-stop margin if the cup were not pre-tilted]"),
    }

    # ---- plates: dome plates on the mean faces, cup plates under the cup (round 2's pivot_level, detail.json height_stack)
    plate_t = det["plate_choice"]["thickness_mm"]
    hs = {r["vertebra"]: r for r in det["height_stack"]["rows"]}
    cup_l4 = hs["L4"]["cup_recess_mm"] + t_half[ABOVE]           # L3/4's cup in L4's top, below L3/4's pivot centre
    cup_l5 = hs["L5"]["cup_recess_mm"] + t_half[LEVEL]
    a_above = fit[i - 1]["chosen"]["ap_mm"]
    ch_b = fit[i + 1]["chosen"]
    a_below, d_below = ch_b["ap_mm"], ch_b.get("pivot_drop_mm", 0.0)

    def plate(level, a, n_tube, n_out, role, vertebra):
        n = Bv(geo[level]["frame"][0])
        return {"vertebra": vertebra, "role": role, "level_frame": level,
                "normal": E(n, "-", f"[derived: the {level} disc normal in the bench frame]"),
                "tube_face_centre": E(level_point(level, a, n_tube), "mm", f"[derived: on the {level} bore axis, {n_tube:+.4f} mm along its normal]"),
                "outer_face_centre": E(level_point(level, a, n_out), "mm", f"[derived: on the {level} bore axis, {n_out:+.4f} mm along its normal]")}

    plates = {
        "thickness": E(plate_t, "mm", src(DETAIL, "plate_choice", "thickness_mm")),
        "tube_left": {"L4": E(hs["L4"]["tube_left_at_5mm_plates"], "mm", src(DETAIL, "height_stack", "rows", 6, "tube_left_at_5mm_plates")),
                      "L5": E(hs["L5"]["tube_left_at_5mm_plates"], "mm", src(DETAIL, "height_stack", "rows", 7, "tube_left_at_5mm_plates"))},
        "l4_upper": plate(ABOVE, a_above, -(cup_l4 + plate_t), -cup_l4, "L4's upper end plate: L3/4's cup plate as the column draws it; the L4 lever bolts to it", "L4"),
        "l4_lower": plate(LEVEL, shift, t_half[LEVEL] + plate_t, t_half[LEVEL], "the dome's end plate on L4's lower mean face", "L4"),
        "l5_upper": plate(LEVEL, shift, -(cup_l5 + plate_t), -cup_l5, "the cup plate in L5's upper end, under the cup", "L5"),
        "l5_lower": plate(BELOW, a_below, t_half[BELOW] + plate_t, t_half[BELOW], "L5's lower end plate: L5/S1's dome plate; the L5 adapter bolts to it", "L5"),
    }
    p = {k: np.array(plates[k]["tube_face_centre"]["value"]) for k in ("l4_upper", "l4_lower", "l5_upper", "l5_lower")}
    plates["tube_chord_check"] = {
        "L4": E(np.linalg.norm(p["l4_upper"] - p["l4_lower"]), "mm", "[derived: plate face to plate face along the bore chord; spec 4.3's body-height figure is the design value]"),
        "L5": E(np.linalg.norm(p["l5_upper"] - p["l5_lower"]), "mm", "[derived: as L4]"),
    }
    plates["centre_tube"] = E(tg["r2"]["leadcheck"]["core"]["tubes_mm"][0], "mm", src(TARGETS, "r2", "leadcheck", "core", "tubes_mm", 0))

    # ---- tendons: round 3's routing, reproduced with its own code and inputs
    lay = det["levers"]["layout"]
    shifts = det["levers"]["shifts_mm"]
    side = [r["side_mm"] for r in lay["rows"]]
    rt = RT.routing(lay, shifts, side, fit, None)
    mb, rows = rt["_mb"], rt["rows"]
    row = det["levers"]["layout"]["rows"][i]
    e_worst = det["tolerances"][3]["numbers"]["e_worst_mm"]
    rho = row["ratio_new"]
    bush = det["bushes"]["design"]["od8"]
    wall = det["clearances"]["tube_wall_mm"]
    tendons = {
        "levers": {"back": E(row["back_new_mm"], "mm", src(DETAIL, "levers", "layout", "rows", i, "back_new_mm")),
                   "front": E(row["front_new_mm"], "mm", src(DETAIL, "levers", "layout", "rows", i, "front_new_mm")),
                   "side": E(row["side_mm"], "mm", src(DETAIL, "levers", "layout", "rows", i, "side_mm")),
                   "ratio": E(rho, "-", src(DETAIL, "levers", "layout", "rows", i, "ratio_new")),
                   "ratio_tolerance": E((1 + rho) * e_worst / row["back_new_mm"], "-",
                                        "[derived: (1 + 0.57) x detail.json tolerances[3].numbers.e_worst_mm (C56, 0.256 mm all one way) / the back lever]", nd=8)},
        "rope_d": E(tg["r2"]["cables"]["back"]["d_mm"], "mm", src(TARGETS, "r2", "cables", "back", "d_mm")),
        "rope_mbl_kn": E(_load(root, MATERIALS)["cable"]["steel_7x19"]["mbl_kn"]["4.0"], "kN", src(MATERIALS, "cable", "steel_7x19", "mbl_kn", "4.0")),
        "bush": {"bore": E(bush["bore_mm"], "mm", src(DETAIL, "bushes", "design", "od8", "bore_mm")),
                 "od": E(bush["od_mm"], "mm", src(DETAIL, "bushes", "design", "od8", "od_mm")),
                 "length": E(bush["length_mm"], "mm", src(DETAIL, "bushes", "design", "od8", "length_mm")),
                 "flange_od": E(bush["flange_od_mm"], "mm", src(DETAIL, "bushes", "design", "od8", "flange_od_mm")),
                 "flange_t": E(bush["flange_t_mm"], "mm", src(DETAIL, "bushes", "design", "od8", "flange_t_mm")),
                 "placement": E("at every tube mouth, its axis on the tube, pressed into the print from the mouth; flange on the mouth face", "-", "[source: spec 5.4, detail_route R4]")},
        "liner": E([6.0, 4.5], "mm", "[source: bom.json bom[8].item 'tendon tube liner, PTFE 6 x 4.5 mm']"),
        "paths": {},
    }
    sb = {(r["level"], r["tendon"]): r["setback_each_mouth_mm"] for r in det["routing"]["setback_mm"]}
    for tn in TENDONS:
        top = B(mb[tn]["B"][i - 1])          # L3/4's lower mouth: the top of L4's tube
        A, Bm = B(mb[tn]["A"][i]), B(mb[tn]["B"][i])
        bot = B(mb[tn]["A"][i + 1])          # L5/S1's upper mouth: the bottom of L5's tube
        t_row = rows[i]["tendons"][tn]
        d_row = det["routing"]["rows"][i]["tendons"][tn]
        ap_ml = d_row["ap_ml_mm"]
        tendons["paths"][tn] = {
            "lever_point": E([ap_ml[0] - shift, 0.0, ap_ml[1]], "mm", "[derived: detail.json routing.rows[7].tendons.<t>.ap_ml_mm on the mid-plane, about the pivot]"),
            "l4_top_mouth": E(top, "mm", "[derived: detail_route.mouths_bisected, L3/4's lower mouth (the adjuster seat on L4's top)]"),
            "l4_mouth": E(A, "mm", "[derived: detail_route.mouths_bisected, L4/5's upper mouth]"),
            "l5_mouth": E(Bm, "mm", "[derived: detail_route.mouths_bisected, L4/5's lower mouth]"),
            "l5_bottom_mouth": E(bot, "mm", "[derived: detail_route.mouths_bisected, L5/S1's upper mouth (the terminal seat under L5)]"),
            "l4_tube_dir": E(unit(A - top), "-", "[derived: the L4 tube, top mouth to L4/5 mouth]"),
            "l5_tube_dir": E(unit(bot - Bm), "-", "[derived: the L5 tube, L4/5 mouth to bottom mouth]"),
            "free_length": E(np.linalg.norm(Bm - A), "mm", "[derived: the free cable between the L4/5 mouths at neutral]"),
            "setback_each_mouth": E(sb.get((LEVEL, tn), 0.0), "mm", "[derived: detail.json routing.setback_mm (R1c), 0 where none]"),
            "largest_kink_deg": E(d_row["largest_kink_deg"], "deg", src(DETAIL, "routing", "rows", i, "tendons", tn, "largest_kink_deg")),
            "flare_fits": E(d_row["flare_fits"], "-", src(DETAIL, "routing", "rows", i, "tendons", tn, "flare_fits")),
            "least_gap": E(d_row["least_gap_mm"], "mm", src(DETAIL, "routing", "rows", i, "tendons", tn, "least_gap_mm")),
            "kink_check_deg": E(t_row["largest_kink_deg"], "deg", "[derived: detail_route.routing rerun here; equals largest_kink_deg]"),
        }

    # ---- bosses: bush + print wall round each tube (detail.py's boss), and how far each vertebra's stands outside the bone
    rboss = bush["od_mm"] / 2 + wall
    over = det["gates"]["G4"]["tendon_bosses"]["over_allowance"]
    stand = {}
    for k, o in enumerate(over):
        if o["vertebra"] in ("L4", "L5"):
            stand.setdefault(o["vertebra"], {})[o["group"]] = E(o["largest_protrusion_mm"], "mm", src(DETAIL, "gates", "G4", "tendon_bosses", "over_allowance", k, "largest_protrusion_mm"))
    bosses = {"radius": E(rboss, "mm", "[derived: detail.json bushes.design.od8.od_mm / 2 + clearances.tube_wall_mm, detail.py's boss]"),
              "allowance": E(det["clearances"]["boss_max_mm"], "mm", src(DETAIL, "clearances", "boss_max_mm")),
              "surface": E("a cylinder of the radius round each tube from mouth to mouth, in L4 and in L5", "-", "[derived: detail.py pad_plan_clearance's boss]"),
              "standing_outside_bone": stand,
              "note": E("reported, not a bench criterion (adr-0056 D2): L4's bosses stand 17.7 front, 14.2 side, 11.7 back against 10", "-", "[source: adr-0056 D2]")}
    boss_segs = {}
    for tn in TENDONS:
        pth = tendons["paths"][tn]
        boss_segs[("L4", tn)] = (np.array(pth["l4_top_mouth"]["value"]), np.array(pth["l4_mouth"]["value"]))
        boss_segs[("L5", tn)] = (np.array(pth["l5_mouth"]["value"]), np.array(pth["l5_bottom_mouth"]["value"]))
    bush_segs = {}      # the bush length at each L4/5 mouth, the part of the boss that is sure to stand in the disc gap
    for tn in TENDONS:
        pth = tendons["paths"][tn]
        a, b4 = np.array(pth["l4_mouth"]["value"]), np.array(pth["l4_top_mouth"]["value"])
        c, b5 = np.array(pth["l5_mouth"]["value"]), np.array(pth["l5_bottom_mouth"]["value"])
        bush_segs[("L4", tn)] = (a, a + unit(b4 - a) * bush["length_mm"])
        bush_segs[("L5", tn)] = (c, c + unit(b5 - c) * bush["length_mm"])

    # ---- stops
    ranges = {"forward": (rom["v1_target"]["flex_deg"][LEVEL]["value"], src(ROM, "v1_target", "flex_deg", LEVEL, "value")),
              "back": (rom["v1_target"]["ext_deg"][LEVEL]["value"], src(ROM, "v1_target", "ext_deg", LEVEL, "value")),
              "side": (rom["v1_target"]["lb_each_way_deg"][LEVEL]["value"], src(ROM, "v1_target", "lb_each_way_deg", LEVEL, "value"))}
    loc = lvr["local"]
    sp_mid = np.array(loc["spinous"]["gap_mid_local"], float) - [shift, 0, 0]
    lever_sp = abs(loc["spinous"]["gap_mid_local"][0])
    lever_tr = lvr["windows"]["transverse_ml_mm"]
    pads_rows = {r["stop"]: (k, r) for k, r in enumerate(det["pads"]["rows"])}
    back_t = bom["constants"]["backing_t_mm"]["value"]

    def pad_entry(stop):
        k, r = pads_rows[stop]
        j = [q for q, pp in enumerate(r["pads"]) if "UHMW" in pp["material"]][0]
        pp = r["pads"][j]
        side_sq = max(r["backing_d_mm"], pp["d_mm"])
        return {"pad_d": E(pp["d_mm"], "mm", src(DETAIL, "pads", "rows", k, "pads", j, "d_mm")),
                "pad_t": E(pp["thickness_mm"], "mm", src(DETAIL, "pads", "rows", k, "pads", j, "thickness_mm")),
                "pad_material": E(pp["material"], "-", src(DETAIL, "pads", "rows", k, "pads", j, "material")),
                "backing_d": E(r["backing_d_mm"], "mm", src(DETAIL, "pads", "rows", k, "backing_d_mm")),
                "backing_side": E(side_sq, "mm", "[derived: the larger of the backing and the pad, detail.py stop_positions]"),
                "backing_t": E(back_t, "mm", src(BOM, "constants", "backing_t_mm", "value")),
                "force": E(r["force_used_n"], "N", src(DETAIL, "pads", "rows", k, "force_used_n"))}, side_sq, pp["thickness_mm"] + back_t

    rule = {"forward": lever_sp * math.radians(ranges["forward"][0]), "back": lever_sp * math.radians(ranges["back"][0]),
            "side": lever_tr * math.radians(ranges["side"][0])}
    # spinous stop: two pad stacks across the bone gap, facing along n, their faces apart by the back-bend gap; on the mid-line at the
    # spinous gap's ap, as detail.py stop_positions places it (the gap's own ml, levels.json, is reported beside it)
    sp_pad, sp_side, sp_stack = pad_entry("spinous stop")
    bone_gap = loc["spinous"]["gap_mm"]
    sp_c = np.array([sp_mid[0], sp_mid[1], 0.0])
    face_up = sp_c + Y * rule["back"] / 2        # L4's pad face
    face_lo = sp_c - Y * rule["back"] / 2        # L5's pad face
    r_tube = 6.0 / 2 + wall                      # the printed wall round the PTFE liner (6 OD) between the bushes

    def stack_pts(face, up, w_ml, l_ap):
        """Points filling a pad stack: w_ml x l_ap in plan, the stack thickness into its own bone (up: L4's, along +n)."""
        s_m = np.arange(-w_ml / 2, w_ml / 2 + 1e-9, 0.25)
        s_a = np.arange(-l_ap / 2, l_ap / 2 + 1e-9, 0.25)
        h = np.arange(0.0, sp_stack + 1e-9, 0.25) * (1 if up else -1)
        g = np.array([[a, hh, m] for a in s_a for m in s_m for hh in h])
        return np.asarray(face, float) + g

    def clear(pts, segs, r):
        return min(float(seg_dist(pts, a, b).min()) - r for a, b in segs)

    back = ("back_L", "back_R")
    l5_bush = [bush_segs[("L5", tn)] for tn in back]
    l5_tube = [boss_segs[("L5", tn)] for tn in back]
    l4_tube = [boss_segs[("L4", tn)] for tn in back]
    plan_bush = min(math.hypot(max(abs(m) - sp_side / 2, 0.0), max(abs(a - shift - sp_c[0]) - sp_side / 2, 0.0)) - rboss
                    for a, m in (det["routing"]["rows"][i]["tendons"][tn]["ap_ml_mm"] for tn in back))
    span_l5 = sorted([float(l5_tube[0][0][1]), float(l5_tube[0][1][1])])
    up4 = stack_pts(face_up, True, sp_side, sp_side)
    # the narrow pad of the same area that clears the tube wall in plan by CLEAR_MM: half-width = 9 - r_tube - CLEAR_MM
    w_n = 2 * (9.0 - r_tube - CLEAR_MM)
    l_n = math.pi * sp_pad["pad_d"]["value"] ** 2 / 4 / w_n
    move = 0.0
    while clear(stack_pts(face_up - Y * move, True, w_n, l_n), l5_bush, rboss) < CLEAR_MM and move < 30.0:   # 0.05 mm steps down along -n
        move = round(move + 0.05, 2)
    up_n = stack_pts(face_up - Y * move, True, w_n, l_n)
    lo_n = stack_pts(face_lo - Y * move, False, w_n, l_n)
    stops = {
        "ranges_deg": {k: E(v[0], "deg", v[1]) for k, v in ranges.items()},
        "levers": {"spinous_and_strap": E(lever_sp, "mm", "[derived: |levels.json levels[L4/5].local.spinous.gap_mid_local[0]|, round 2 leadcheck spinous_ap]"),
                   "side_strap": E(lever_tr, "mm", src(LEVELS, "levels", li, "windows", "transverse_ml_mm"))},
        "gaps": {"forward": {"lever": E(lever_sp, "mm", "[derived: as levers.spinous_and_strap]"), "rule": E(rule["forward"], "mm", "[derived: lever x forward range (spec check 11): the flexion strap's slack]")},
                 "back": {"lever": E(lever_sp, "mm", "[derived: as levers.spinous_and_strap]"), "rule": E(rule["back"], "mm", "[derived: lever x back range: the gap between the spinous pad faces]")},
                 "side_left": {"lever": E(lever_tr, "mm", "[derived: as levers.side_strap]"), "rule": E(rule["side"], "mm", "[derived: lever x side range: the side strap's slack]")},
                 "side_right": {"lever": E(lever_tr, "mm", "[derived: as levers.side_strap]"), "rule": E(rule["side"], "mm", "[derived: lever x side range]")}},
        "spinous": {**sp_pad,
                    "gap_mid_bone": E(sp_mid, "mm", "[derived: levels.json levels[L4/5].local.spinous.gap_mid_local about the pivot]"),
                    "centre": E(sp_c, "mm", "[derived: the gap's ap and height on the mid-line, detail.py stop_positions (ap, 0)]"),
                    "bone_gap": E(bone_gap, "mm", src(LEVELS, "levels", li, "local", "spinous", "gap_mm")),
                    "normal": E(Y, "-", "[design, this brief: the pads face along the disc normal]"),
                    "stand_proud_each": E((bone_gap - rule["back"]) / 2, "mm", "[derived: each stack stands (bone gap - back gap) / 2 out of its bone face]"),
                    "l4_face": E(face_up, "mm", "[derived: L4's pad face, round 3's position]"),
                    "l5_face": E(face_lo, "mm", "[derived: L5's pad face, round 3's position]"),
                    "plan_clearance_to_back_bosses": E(plan_bush, "mm", "[derived: detail.py pad_plan_clearance's rule; equals detail.json pads.plan_clearance_spinous_to_back_bosses[7]]"),
                    "clearance_3d_l4_stack_to_l5_back_bosses": E(clear(up4, l5_tube, rboss), "mm", "[derived: round 3's boss (bush + wall) along L5's back tubes, 0.25 mm sampling]"),
                    "clearance_3d_l4_stack_to_l5_back_tube_wall": E(clear(up4, l5_tube, r_tube), "mm", "[derived: the 1.5 mm wall round the 6 mm liner only, along L5's back tubes]"),
                    "l5_back_tube_span_y": E(span_l5, "mm", "[derived: L5's back_L tube runs over this height in the bench frame; the pads sit inside it]"),
                    "height_move_down": E(None, "mm", "[derived: no height clears: L5's back tubes run L5's whole height beside the process, so a pad "
                                                     "square centred on the mid-line overlaps their bosses at every height in L5 (adr-0056 D2's premise; a finding for Joe)]"),
                    "proposal_narrow_pad": {
                        "size_ml_ap": E([w_n, l_n], "mm", "[design, this brief, proposed not adopted: the UHMW round pad's area at a half-width that clears the tube wall by 1 mm in plan]"),
                        "height_move_down": E(move, "mm", "[design, proposed: both stacks moved down along -n until L4's stack clears L5's back bush region by 1 mm]"),
                        "clearance_l4_stack_to_l5_bushes": E(clear(up_n, l5_bush, rboss), "mm", "[derived]"),
                        "clearance_l4_stack_to_l5_tube_wall": E(clear(up_n, l5_tube, r_tube), "mm", "[derived]"),
                        "clearance_l5_stack_to_l5_tube_wall": E(clear(lo_n, l5_tube, r_tube), "mm", "[derived: L5's pocket to its own tube wall]"),
                        "clearance_l5_stack_to_l4_tubes": E(clear(lo_n, l4_tube, rboss), "mm", "[derived]")}},
    }
    # flexion strap: anchors on the spinous tips, length taut at the forward stop
    tips = loc["spinous"]["tip_local"]
    up_tip = np.array(tips["upper"], float) - [shift, 0, 0]
    lo_tip = np.array(tips["lower"], float) - [shift, 0, 0]
    taut_f = float(np.linalg.norm(pose_R(ranges["forward"][0]) @ up_tip - lo_tip))
    strap_pad, _, _ = pad_entry("flexion strap anchor")
    stops["flexion_strap"] = {**strap_pad,
                              "upper_anchor": E(up_tip, "mm", "[design, this brief: on L4's spinous tip, levels.json local.spinous.tip_local.upper]"),
                              "lower_anchor": E(lo_tip, "mm", "[design, this brief: on L5's spinous tip, levels.json local.spinous.tip_local.lower]"),
                              "length_taut": E(taut_f, "mm", "[derived: anchor to anchor with L4 at the forward stop]"),
                              "slack_at_neutral": E(taut_f - float(np.linalg.norm(up_tip - lo_tip)), "mm", "[derived: taut length - neutral length; the rule's lever is 42.8, the tips' is longer]")}
    # side straps: anchors on the transverse processes at each vertebra's mid-body height
    tr = loc["transverse"]
    mid_l4 = t_half[LEVEL] + (hs["L4"]["body_height_mm"]) / 2
    mid_l5 = -(t_half[LEVEL] + (hs["L5"]["body_height_mm"]) / 2)
    side_pad, _, _ = pad_entry("side strap anchor")
    stops["side_straps"] = {**side_pad}
    for s, sgn in (("left", -1), ("right", 1)):
        ua = np.array([tr["upper"][s]["ap_mm"] - shift, mid_l4, tr["upper"][s]["ml_mm"]])
        la = np.array([tr["lower"][s]["ap_mm"] - shift, mid_l5, tr["lower"][s]["ml_mm"]])
        taut = float(np.linalg.norm(pose_R(0.0, -sgn * ranges["side"][0]) @ ua - la))     # a strap is taut when L4 bends away from it
        stops["side_straps"][s] = {"upper_anchor": E(ua, "mm", f"[design, this brief: L4's {s} transverse process (levels.json local.transverse.upper) at L4's mid-body height]"),
                                   "lower_anchor": E(la, "mm", f"[design, this brief: L5's {s} transverse process (local.transverse.lower) at L5's mid-body height]"),
                                   "length_taut": E(taut, "mm", "[derived: anchor to anchor at the side stop away from this strap]"),
                                   "slack_at_neutral": E(taut - float(np.linalg.norm(ua - la)), "mm", "[derived: taut length - neutral length]")}

    # ---- facets
    at = tw["recommended"]["anti_twist_below"]["per_level"][LEVEL]
    play = at["play_deg"]
    facets = {"face_needed": E(at["uhmw_face_side_mm"], "mm", src(TWIST, "recommended", "anti_twist_below", "per_level", LEVEL, "uhmw_face_side_mm")),
              "play_deg": E(play, "deg", src(TWIST, "recommended", "anti_twist_below", "per_level", LEVEL, "play_deg")),
              "facet_lever": E(at["facet_lever_mm"], "mm", src(TWIST, "recommended", "anti_twist_below", "per_level", LEVEL, "facet_lever_mm")),
              "facet_force": E(at["facet_force_n"], "N", src(TWIST, "recommended", "anti_twist_below", "per_level", LEVEL, "facet_force_n")),
              "pad_bom": E([10.0, 10.0, 2.0], "mm", "[source: bom.json bom[4].item 'facet stop pad, UHMW-PE 10 x 10 x 2 mm']"),
              "backing_bom": E([10.0, 10.0, 2.0], "mm", "[source: bom.json bom[3].item 'facet stop face backing, 6061, 10 x 10 x 2 mm']"),
              "pads": {}}
    for s in ("left", "right"):
        c = np.array(loc["facets"][s]["mid_local"], float) - [shift, 0, 0]
        rr = math.hypot(c[0], c[2])
        facets["pads"][s] = {"centre": E(c, "mm", f"[derived: levels.json levels[L4/5].local.facets.{s}.mid_local about the pivot]"),
                             "normal": E(unit(np.cross(Y, c * [1, 0, 1])), "-", "[design, this brief: along the motion of a twist about the bore axis, so twist closes the gap]"),
                             "lever": E(rr, "mm", "[derived: distance of the centre from the bore axis]"),
                             "gap": E(math.radians(play) * rr, "mm", "[derived: play x lever, the design play as a gap at the pad]")}

    # ---- reserved tabs: a tongue of each end plate, front and back, on the mid-line
    tabs = {"width": E(TAB_WIDTH_MM, "mm", "[design, this brief]"), "reach": E(TAB_REACH_MM, "mm", "[design, this brief]"),
            "clearance_required": E(CLEAR_MM, "mm", "[design, spec 8.3, check 9]"), "faces": {}}
    ends = {ABOVE: (lev["levels"][li - 1]["local"]), LEVEL: loc, BELOW: lev["levels"][li + 1]["local"]}
    tab_boxes = {}
    for pk in ("l4_upper", "l4_lower", "l5_upper", "l5_lower"):
        pl = plates[pk]
        lvk = pl["level_frame"]
        n = np.array(pl["normal"]["value"])
        mid_n = (np.array(pl["tube_face_centre"]["value"]) + np.array(pl["outer_face_centre"]["value"])) / 2
        a_fwd = Bv(geo[lvk]["frame"][1])
        a_ml = Bv(geo[lvk]["frame"][2])
        centre_line = mid_n                      # on the bore axis, mid-thickness of the plate
        bore_ap = float((centre_line - B(geo[lvk]["c"])) @ a_fwd)
        for which, edge in (("front", ends[lvk]["anterior_rim_ap_mm"]), ("back", ends[lvk]["posterior_wall_ap_mm"])):
            sgn = 1 if which == "front" else -1
            c0 = centre_line + a_fwd * ((edge - bore_ap) + sgn * TAB_REACH_MM / 2)
            tabs["faces"][f"{pk}_{which}"] = {"centre": E(c0, "mm", f"[design, this brief: at the {lvk} {'front rim' if sgn > 0 else 'back wall'} "
                                                                     f"(levels.json local.{'anterior_rim_ap_mm' if sgn > 0 else 'posterior_wall_ap_mm'}) + half the reach]"),
                                              "normal": E(n, "-", "[derived: the plate's normal]"), "ap_dir": E(a_fwd, "-", "[derived]"), "ml_dir": E(a_ml, "-", "[derived]")}
            tab_boxes[(pk, which)] = (c0, n, a_fwd, a_ml)

    def tab_points(key, step=0.5):
        c0, n, a, m = tab_boxes[key]
        g = [(u, w, h) for u in np.arange(-TAB_REACH_MM / 2, TAB_REACH_MM / 2 + 1e-9, step)
             for w in np.arange(-TAB_WIDTH_MM / 2, TAB_WIDTH_MM / 2 + 1e-9, step) for h in np.arange(-plate_t / 2, plate_t / 2 + 1e-9, step)]
        g = np.array(g)
        return c0 + g[:, 0:1] * a + g[:, 1:2] * m + g[:, 2:3] * n

    poses = pose_grid(ranges["forward"][0], ranges["back"][0], ranges["side"][0])
    l4_segs = [boss_segs[("L4", tn)] for tn in TENDONS]
    l5_segs = [boss_segs[("L5", tn)] for tn in TENDONS]
    worst = {}
    for key in tab_boxes:
        pts = tab_points(key)
        mover = key[0].startswith("l4")
        own = l4_segs if mover else l5_segs
        other = l5_segs if mover else l4_segs
        c_own = min(float(seg_dist(pts, a, b).min()) - rboss for a, b in own)
        c_other = math.inf
        for (f, s) in poses:
            Rm = pose_R(f, s)
            if mover:
                q = pts @ Rm.T
                segs = other
            else:
                q = pts
                segs = [(Rm @ a, Rm @ b) for a, b in other]
            c_other = min(c_other, min(float(seg_dist(q, a, b).min()) - rboss for a, b in segs))
        worst[f"{key[0]}_{key[1]}"] = {"to_own_bosses": E(c_own, "mm", "[derived: least distance, tab to its own vertebra's bosses, 0.5 mm sampling]"),
                                       "to_other_bosses_over_range": E(c_other, "mm", "[derived: least over the range poses, tab to the other vertebra's bosses]")}
    tabs["clearance"] = worst
    spans = {}
    for which in ("front", "back"):
        up = tab_boxes[("l4_lower", which)]
        lo = tab_boxes[("l5_upper", which)]
        d = []
        for (f, s) in poses:
            Rm = pose_R(f, s)
            cu = Rm @ (up[0] - up[1] * plate_t / 2)        # the L4 tab's lower face centre
            cl = lo[0] + lo[1] * plate_t / 2               # the L5 tab's upper face centre
            d.append(float(np.linalg.norm(cu - cl)))
        spans[which] = {"neutral": E(d[0], "mm", "[derived: L4 dome plate tab's lower face to L5 cup plate tab's upper face, centre to centre]"),
                        "least": E(min(d), "mm", "[derived: over the range poses]"), "most": E(max(d), "mm", "[derived]")}
    tabs["span_l45"] = spans

    # ---- centre tie (phase A): a rope from L5's lower plate to L4's upper plate along the bores, through the pivot
    tie_bot = np.array(plates["l5_lower"]["outer_face_centre"]["value"])
    tie_top = np.array(plates["l4_upper"]["outer_face_centre"]["value"])
    bores = tie_bores(plates, pivot, tg)
    tie = {"all": (math.inf, None), "single_axis": (math.inf, None)}
    for (f, s) in pose_grid(ranges["forward"][0], ranges["back"][0], ranges["side"][0], step=TIE_STEP_DEG):
        Rm = pose_R(f, s)
        top = Rm @ tie_top
        for name, (a, b, r, moving) in bores.items():
            a2, b2 = (Rm @ a, Rm @ b) if moving else (a, b)
            pts = a2 + np.linspace(0, 1, 41)[:, None] * (b2 - a2)
            c = r - TIE_ROPE_D_MM / 2 - float(seg_dist(pts, tie_bot, top).max())
            for k in ("all", "single_axis"):
                if (k == "all" or f == 0.0 or s == 0.0) and c < tie[k][0]:
                    tie[k] = (c, (f, s, name))
    tie_min, worst_pose = tie["all"]
    tie_1, worst_1 = tie["single_axis"]
    centre_tie = {"rope_d": E(TIE_ROPE_D_MM, "mm", "[design, this brief: 5 mm 7x19 AISI 316, 13.0 kN MBL (round 2 sources/materials.md W2, fetch-summary)]"),
                  "bottom_anchor": E(tie_bot, "mm", "[design, this brief: on L5's lower plate outer face, on its bore axis; a spherical seat]"),
                  "top_anchor": E(tie_top, "mm", "[design, this brief: on L4's upper plate outer face, on its bore axis; a spherical seat under the disc-spring stack]"),
                  "passes_pivot_at_neutral": E(float(seg_dist(np.zeros((1, 3)), tie_bot, tie_top)[0]), "mm", "[derived: the rope line's distance from the pivot centre]"),
                  "least_clearance_to_bores": E(tie_min, "mm", f"[derived: bore radius - rope radius - offset, over the range at {TIE_STEP_DEG:g} deg steps (fb, side and both)]"),
                  "least_at": E(f"forward {worst_pose[0]:+g} deg, side {worst_pose[1]:+g} deg, {worst_pose[2]}", "-", "[derived]"),
                  "least_clearance_single_axis": E(tie_1, "mm", "[derived: as above, poses bending about one axis only (phase A's A1 and A3 loops)]"),
                  "least_single_axis_at": E(f"forward {worst_1[0]:+g} deg, side {worst_1[1]:+g} deg, {worst_1[2]}", "-", "[derived]"),
                  "bores": {k: {"from": E(a, "mm", "[derived]"), "to": E(b, "mm", "[derived]"), "d": E(2 * r, "mm", "[derived: the bore, round 2 pivot_custom / the 16 x 13 tube]"),
                                "moves_with_l4": E(bool(m), "-", "[derived]")} for k, (a, b, r, m) in bores.items()}}

    # ---- fixture interfaces (adr-0056 D3)
    lever_arm = 250.0
    fixture = {
        "lever_arm": E(lever_arm, "mm", "[source: adr-0056 D3: a 250 mm lever with a weight hanger on L4's upper end plate]"),
        "lever_mount": E(tie_top, "mm", "[derived: L4's upper plate outer face centre]"),
        "lever_mount_normal": E(plates["l4_upper"]["normal"]["value"], "-", "[derived]"),
        "load_points": {"forward_back": E(X * lever_arm, "mm", "[design, this brief: the hanger 250 mm ahead of (forward) or behind (back) the pivot, load along -y]"),
                        "side": E(Z * lever_arm, "mm", "[design, this brief: 250 mm to the side, load along -y]"),
                        "twist": E(X * lever_arm, "mm", "[design, this brief: 250 mm along x, load along z, a moment about the bore axis]")},
        "indicator_target": E(X * lever_arm, "mm", "[source: adr-0056 D3: the dial indicator reads the lever at 250 mm]"),
        "indicator_count_deg": E(math.degrees(math.atan(0.00254 / lever_arm)), "deg", "[derived: atan(0.00254 / 250), adr-0056 D3]"),
        "l5_adapter_face": E(tie_bot, "mm", "[derived: L5's lower plate outer face centre; the adapter bolts here]"),
        "l5_adapter_normal": E(plates["l5_lower"]["normal"]["value"], "-", "[derived]"),
        "load_cell": E("5 kN compression cell under the base plate, its axis along the bench y (the adapter takes up L5/S1's tilt)", "-", "[source: adr-0056 D3, D9; axis: design, this brief]"),
        "load_cell_tilt_deg": E(math.degrees(math.acos(float(np.clip(np.array(plates["l5_lower"]["normal"]["value"]) @ Y, -1, 1)))), "deg",
                                "[derived: angle between L5's lower plate normal and the bench y, which the adapter takes up]"),
        "tendon_terminals": {tn: E(tendons["paths"][tn]["l5_bottom_mouth"]["value"], "mm", "[derived: the swaged terminal seats on L5's underside at the L5/S1 mouths]") for tn in TENDONS},
        "tendon_adjusters": {tn: E(tendons["paths"][tn]["l4_top_mouth"]["value"], "mm", "[derived: the M6 adjuster seats on L4's top at the L3/4 mouths]") for tn in TENDONS},
        "adjuster_thread": E("M6 swage stud and locknut", "-", "[source: bom.json bom[15].item, bom[16].item]"),
    }

    parts = {"ids": E(["part.spine.l45_bench.l4", "part.spine.l45_bench.l5", "part.spine.l45_bench.dome", "part.spine.l45_bench.cup",
                       "part.spine.l45_bench.cup_plate", "part.spine.l45_bench.tube_l4", "part.spine.l45_bench.tube_l5",
                       "part.spine.l45_bench.stop_pads", "part.spine.l45_bench.facet_pads", "part.spine.l45_bench.fixture"], "-", "[design, this brief]"),
             "work_item": E("work.spine-l45-cad", "-", "[design, this brief: mode manual, never stamped by Code]")}

    return {"schema": SCHEMA, "generated_by": "analysis/spine_pivot_layout.py", "inputs": f"sha256:{inputs_hash(root)}",
            "input_files": input_files(root),
            "level": E(LEVEL, "-", "[source: adr-0056 D1]"),
            "frame": frame, "pivot": pivot, "plates": plates, "tendons": tendons, "bosses": bosses, "stops": stops, "facets": facets,
            "tabs": tabs, "centre_tie": centre_tie, "fixture": fixture, "parts": parts}


def pose_grid(fwd, back, side, step=None):
    """(forward deg, side deg) poses: neutral, each stop, and forward or back with either side; stepped at `step` when given."""
    if step is None:
        fb = [0.0, fwd, -back]
        sd = [0.0, side, -side]
    else:
        fb = sorted(set([0.0] + [round(x, 6) for x in np.arange(0.0, fwd + 1e-9, step)] + [fwd]
                        + [-round(x, 6) for x in np.arange(0.0, back + 1e-9, step)] + [-back]))
        sd = sorted(set([0.0] + [round(x, 6) for x in np.arange(0.0, side + 1e-9, step)] + [side]
                        + [-round(x, 6) for x in np.arange(0.0, side + 1e-9, step)] + [-side]))
        fb.sort(key=lambda x: (x != 0.0, x))
    return [(f, s) for f in fb for s in sd]


def tie_bores(plates, pivot, tg):
    """The bores the centre tie passes, each (from, to, radius, moves with L4): the L4 tube, the dome and its plate, the cup and its plate,
    the L5 tube. The tube bore is the 16 x 13 tube's 13; the joint bore 14 (round 2 pivot_custom)."""
    rb = pivot["bore_d"]["value"] / 2
    rt = tg["r2"]["leadcheck"]["core"]["tubes_mm"][0][1] / 2
    v = {k: np.array(plates[k]["tube_face_centre"]["value"]) for k in ("l4_upper", "l4_lower", "l5_upper", "l5_lower")}
    o = {k: np.array(plates[k]["outer_face_centre"]["value"]) for k in ("l4_upper", "l5_lower")}
    zb = pivot["bore_edge_below_centre"]["value"]
    return {"l4_upper_plate": (o["l4_upper"], v["l4_upper"], rb, True),
            "l4_tube": (v["l4_upper"], v["l4_lower"], rt, True),
            "dome_and_plate": (v["l4_lower"], -Y * zb, rb, True),
            "cup_and_plate": (-Y * zb, v["l5_upper"], rb, False),
            "l5_tube": (v["l5_upper"], v["l5_lower"], rt, False),
            "l5_lower_plate": (v["l5_lower"], o["l5_lower"], rb, False)}


def _default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def render(result: dict) -> str:
    return json.dumps(result, indent=1, sort_keys=True, default=_default) + "\n"


# ------------------------------------------------------------------------------------------------------------------------- figures

def figures(root, doc, outdir) -> list:
    """Side view (x, y) and view from behind (-z ... z on y, looking forward) at neutral and at each stop, over the fitted L4 and L5 meshes
    (L4 turned with the level). Needs the gitignored lumbar mesh. Returns the files written."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection

    DG, RT, L, LV = r3_import(root)
    meshes = LV.read_obj(Path(root) / LUMBAR_MESH)
    Rb = np.array(doc["frame"]["rotation"]["value"])
    Pw = np.array(doc["frame"]["pivot_workbench"]["value"])
    bone = {}
    for lab in ("L4", "L5"):
        V, F = meshes[LV.VERTEBRA_OBJECTS[lab]]
        bone[lab] = ((np.asarray(V, float) - Pw) @ Rb.T, np.asarray(F, int))
    st = doc["stops"]
    fwd, back, side = (st["ranges_deg"][k]["value"] for k in ("forward", "back", "side"))
    poses = [("neutral", 0.0, 0.0), (f"forward stop {fwd:g} deg", fwd, 0.0), (f"back stop {back:g} deg", -back, 0.0),
             (f"side stop right {side:g} deg", 0.0, side), (f"side stop left {side:g} deg", 0.0, -side)]
    tn = doc["tendons"]["paths"]
    rp = doc["pivot"]["r_p"]["value"]
    written = []
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    for view, (h, vv), xl in (("side", (0, 1), "x, ap forward (mm)"), ("behind", (2, 1), "z, ml right (mm)")):
        fig, axs = plt.subplots(1, len(poses), figsize=(4.0 * len(poses), 5.2), sharey=True)
        for ax, (title, f, s) in zip(axs, poses):
            Rm = pose_R(f, s)
            for lab, col in (("L5", "#9aa5b1"), ("L4", "#c9b48a")):
                V, F = bone[lab]
                W = V @ Rm.T if lab == "L4" else V
                tri = W[F][:, :, [h, vv]]
                ax.add_collection(PolyCollection(tri, facecolors=col, edgecolors="none", alpha=0.10))

            def P2(p, moving):
                q = np.asarray(p, float)
                q = Rm @ q if moving else q
                return q[h], q[vv]
            for k, moving in (("l4_upper", True), ("l4_lower", True), ("l5_upper", False), ("l5_lower", False)):
                a = P2(doc["plates"][k]["tube_face_centre"]["value"], moving)
                b = P2(doc["plates"][k]["outer_face_centre"]["value"], moving)
                ax.plot([a[0], b[0]], [a[1], b[1]], color="#444", lw=6, solid_capstyle="butt", alpha=0.6)
            th = np.linspace(0, 2 * np.pi, 120)
            ax.plot(rp * np.cos(th), rp * np.sin(th), color="#b03a2e", lw=1)
            for t, path in tn.items():
                col = {"back": "#1f77b4", "front": "#2ca02c", "side": "#9467bd"}[t.split("_")[0]]
                pts4 = [P2(path["l4_top_mouth"]["value"], True), P2(path["l4_mouth"]["value"], True)]
                pts5 = [P2(path["l5_mouth"]["value"], False), P2(path["l5_bottom_mouth"]["value"], False)]
                xs = [pts4[0][0], pts4[1][0], pts5[0][0], pts5[1][0]]
                ys = [pts4[0][1], pts4[1][1], pts5[0][1], pts5[1][1]]
                ax.plot(xs, ys, color=col, lw=1.2)
            sp = st["spinous"]
            for k, moving in (("l4_face", True), ("l5_face", False)):
                c = P2(sp[k]["value"], moving)
                ax.plot(c[0], c[1], "s", color="#d62728", ms=5)
            for s_ in ("left", "right"):
                c = P2(doc["facets"]["pads"][s_]["centre"]["value"], False)
                ax.plot(c[0], c[1], "D", color="#ff7f0e", ms=4)
            ax.set_title(title, fontsize=10)
            ax.set_aspect("equal")
            ax.set_xlim(-75, 55) if view == "side" else ax.set_xlim(-65, 65)
            ax.set_ylim(-60, 55)
            ax.set_xlabel(xl, fontsize=8)
            ax.grid(alpha=0.2)
        axs[0].set_ylabel("y, L4/5 disc normal up (mm)", fontsize=8)
        fig.suptitle(f"L4/5 bench article, bench frame (origin the pivot): view {'from the right side' if view == 'side' else 'from behind'}. "
                     "Bone meshes shaded, plates grey, sphere red, tendons blue/green/purple, spinous pads red squares, facet pads orange", fontsize=9)
        fig.tight_layout()
        p = outdir / f"l45-{view}.png"
        fig.savefig(p, dpi=110)
        plt.close(fig)
        written.append(p)
    return written


def main(argv) -> int:
    figs = None
    if argv:
        if len(argv) == 2 and argv[0] == "--figures":
            figs = argv[1]
        else:
            print("usage: analysis/spine_pivot_layout.py [--figures DIR]", file=sys.stderr)
            return 2
    doc = build(ROOT)
    text = render(doc)
    out = ROOT / OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print(f"wrote {OUT}")
    if figs:
        for p in figures(ROOT, doc, ROOT / figs):
            print(f"wrote {p.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    from testkit import attest  # the run attests what it wrote, for the rebuild test (test economy brief 1, T12)
    sys.exit(attest.cli(main, __file__))
