"""
The L4/5 bench layout document (spine pivot CAD brief 1, T2): `data/spine_bench/l45_layout.json` as a Fusion build plan.

`plan(root)` turns the layout into what `cad/fusion_addin/spine_bench_builder.py` builds in a new, unsaved document that Joe saves as "Freyja L45 Bench":
user parameters with the `l45_` prefix (scalars, and every feature point as `<name>_x`, `_y`, `_z`, as for the workbench), one sketch per feature group
whose dimensions are those parameters' names, and the L4 and L5 meshes in the bench frame. `write_meshes(root)` writes those meshes (gitignored, from
the fitted lumbar mesh of `analysis/torso_skeleton_fit.py`) with the layout's transform, bench = R (workbench - pivot). Nothing here talks to Fusion
(`fy cad bench` does, through `transport`); imports neither `mujoco` nor `adsk`.

Frame: the bench frame of CONVENTIONS section 3, which is Fusion's default Y up: x forward, y up (the L4/5 disc normal), z right, mm, origin the pivot.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from . import units

REPO = Path(__file__).resolve().parents[2]
DOCUMENT = "Freyja L45 Bench"
LAYOUT = "data/spine_bench/l45_layout.json"
LUMBAR_MESH = "cad/workbench/mesh/skeleton/freyja-skeleton-lumbar.obj"
MESH_DIR = "cad/spine_bench/mesh"             # gitignored: bone derived from BodyParts3D (CC BY-SA 2.1 JP), like cad/workbench/mesh/skeleton/
VERTEBRAE = {"L4": "fourth_lumbar_vertebra", "L5": "fifth_lumbar_vertebra"}   # bench name -> object in the lumbar OBJ (one `o` per vertebra)
PREFIX = "l45_"
OWNER_TAG = "fy:"
GROUPS = ("pivot", "plates", "tendons", "stops", "facets", "tabs", "fixture")

# scalars: (short name, layout path, comment); a path ending in #i takes element i of a list value
SCALARS = (
    ("r_p", "pivot/r_p", "dome sphere radius"),
    ("rim", "pivot/rim", "cup rim radial width"),
    ("seat_od", "pivot/seat_od", "cup seat outer diameter"),
    ("bore_d", "pivot/bore_d", "centre bore through dome, cup and plates"),
    ("cup_wall", "pivot/cup_wall", "cup wall under the dome, along the bore axis at the bore edge"),
    ("dome_h", "pivot/dome_height", "dome height"),
    ("bore_edge", "pivot/bore_edge_below_centre", "bore edge below the pivot centre"),
    ("cup_bot", "pivot/cup_bottom_below_centre", "cup bottom below the pivot centre"),
    ("cup_recess", "pivot/cup_recess_below_mean_face", "cup recess below L5's mean face"),
    ("cup_pretilt", "pivot/cup_pre_tilt_deg", "cup pre-tilt toward forward bend (its recess, wall and rim are along its own axis)"),
    ("plate_t", "plates/thickness", "end plate thickness"),
    ("ctube_od", "plates/centre_tube#0", "centre tube outer diameter"),
    ("ctube_id", "plates/centre_tube#1", "centre tube inner diameter"),
    ("rope_d", "tendons/rope_d", "tendon rope diameter"),
    ("bush_od", "tendons/bush/od", "mouth bush outer diameter"),
    ("bush_bore", "tendons/bush/bore", "mouth bush bore"),
    ("bush_len", "tendons/bush/length", "mouth bush length"),
    ("bush_fl_od", "tendons/bush/flange_od", "mouth bush flange diameter"),
    ("bush_fl_t", "tendons/bush/flange_t", "mouth bush flange thickness"),
    ("liner_od", "tendons/liner#0", "tube liner outer diameter"),
    ("liner_id", "tendons/liner#1", "tube liner inner diameter"),
    ("boss_r", "bosses/radius", "tendon boss radius round each tube"),
    ("lev_back", "tendons/levers/back", "back tendon lever about the pivot"),
    ("lev_front", "tendons/levers/front", "front tendon lever"),
    ("lev_side", "tendons/levers/side", "side tendon lever"),
    ("gap_fwd", "stops/gaps/forward/rule", "forward stop gap at the stop lever (the flexion strap takes it)"),
    ("gap_back", "stops/gaps/back/rule", "back stop gap at the stop lever (the spinous pads close it)"),
    ("gap_side", "stops/gaps/side_left/rule", "side strap gap (each side)"),
    ("sp_lever", "stops/levers/spinous_and_strap", "spinous stop and flexion strap lever"),
    ("side_lever", "stops/levers/side_strap", "side strap lever"),
    ("sp_pad_d", "stops/spinous/pad_d", "spinous pad diameter (round 3 rule)"),
    ("sp_pad_t", "stops/spinous/pad_t", "spinous pad thickness"),
    ("sp_nar_ml", "stops/spinous/proposal_narrow_pad/size_ml_ap#0", "proposal: narrow spinous pad, ml"),
    ("sp_nar_ap", "stops/spinous/proposal_narrow_pad/size_ml_ap#1", "proposal: narrow spinous pad, ap"),
    ("sp_nar_drop", "stops/spinous/proposal_narrow_pad/height_move_down", "proposal: narrow pad stack moved down"),
    ("fs_pad_d", "stops/flexion_strap/pad_d", "flexion strap pad diameter"),
    ("ss_pad_d", "stops/side_straps/pad_d", "side strap pad diameter"),
    ("ss_pad_t", "stops/side_straps/pad_t", "side strap pad thickness"),
    ("fct_pad", "facets/pad_bom#0", "facet pad side"),
    ("fct_pad_t", "facets/pad_bom#2", "facet pad thickness"),
    ("fct_gap_l", "facets/pads/left/gap", "left facet pad gap"),
    ("fct_gap_r", "facets/pads/right/gap", "right facet pad gap"),
    ("tab_w", "tabs/width", "lift tab width"),
    ("tab_reach", "tabs/reach", "lift tab reach"),
    ("lever_arm", "fixture/lever_arm", "load lever arm"),
    ("tie_d", "centre_tie/rope_d", "centre tie rope diameter"),
)

TENDONS = ("back_L", "back_R", "front_L", "front_R", "side_L", "side_R")
_T = {"back_L": "bl", "back_R": "br", "front_L": "fl", "front_R": "fr", "side_L": "sl", "side_R": "sr"}
_PLATES = {"l4_upper": "p4u", "l4_lower": "p4l", "l5_upper": "p5u", "l5_lower": "p5l"}
_TABS = {f"{p}_{s}": f"t{p[1]}{p[3]}_{s[0]}" for p in ("l4_upper", "l4_lower", "l5_upper", "l5_lower") for s in ("front", "back")}


def _points() -> list:
    """(group, short name, layout path, comment), in sketch order."""
    pts = []
    for key, n in _PLATES.items():
        pts += [("plates", f"{n}_tube", f"plates/{key}/tube_face_centre", f"{key} plate, tube face centre"),
                ("plates", f"{n}_out", f"plates/{key}/outer_face_centre", f"{key} plate, outer face centre")]
    for t in TENDONS:
        n = _T[t]
        pts += [("tendons", f"{n}_top", f"tendons/paths/{t}/l4_top_mouth", f"{t}: L4 top mouth (adjuster seat)"),
                ("tendons", f"{n}_a", f"tendons/paths/{t}/l4_mouth", f"{t}: L4 lower mouth"),
                ("tendons", f"{n}_b", f"tendons/paths/{t}/l5_mouth", f"{t}: L5 upper mouth"),
                ("tendons", f"{n}_bot", f"tendons/paths/{t}/l5_bottom_mouth", f"{t}: L5 bottom mouth (terminal seat)")]
    pts += [("stops", "sp_c", "stops/spinous/centre", "spinous stop centre"),
            ("stops", "sp_l4", "stops/spinous/l4_face", "spinous stop, L4 pad face"),
            ("stops", "sp_l5", "stops/spinous/l5_face", "spinous stop, L5 pad face"),
            ("stops", "fs_up", "stops/flexion_strap/upper_anchor", "flexion strap, upper anchor"),
            ("stops", "fs_lo", "stops/flexion_strap/lower_anchor", "flexion strap, lower anchor"),
            ("stops", "ssl_up", "stops/side_straps/left/upper_anchor", "left side strap, upper anchor"),
            ("stops", "ssl_lo", "stops/side_straps/left/lower_anchor", "left side strap, lower anchor"),
            ("stops", "ssr_up", "stops/side_straps/right/upper_anchor", "right side strap, upper anchor"),
            ("stops", "ssr_lo", "stops/side_straps/right/lower_anchor", "right side strap, lower anchor"),
            ("facets", "fct_l", "facets/pads/left/centre", "left facet pad centre"),
            ("facets", "fct_r", "facets/pads/right/centre", "right facet pad centre")]
    for key, n in _TABS.items():
        pts.append(("tabs", n, f"tabs/faces/{key}/centre", f"lift tab {key}, face centre"))
    pts += [("fixture", "fx_ind", "fixture/indicator_target", "indicator target on the lever"),
            ("fixture", "fx_side", "fixture/load_points/side", "side load point"),
            ("fixture", "fx_adapt", "fixture/l5_adapter_face", "L5 adapter face (on L5's lower plate)"),
            ("fixture", "tie_top", "centre_tie/top_anchor", "centre tie, top anchor"),
            ("fixture", "tie_bot", "centre_tie/bottom_anchor", "centre tie, bottom anchor")]
    return pts


POINTS = tuple(_points())

# lines per group: pairs of point names ("o" is the pivot centre, the sketch origin)
LINES = {
    "plates": [(f"{n}_tube", f"{n}_out") for n in _PLATES.values()],
    "tendons": [(f"{n}_{a}", f"{n}_{b}") for n in _T.values() for a, b in (("top", "a"), ("a", "b"), ("b", "bot"))],
    "stops": [("sp_l4", "sp_l5"), ("fs_up", "fs_lo"), ("ssl_up", "ssl_lo"), ("ssr_up", "ssr_lo")],
    "fixture": [("o", "fx_ind"), ("o", "fx_side"), ("tie_top", "tie_bot")],
}
# circles per group in the sketch plane (XY): (centre point, diameter expression)
CIRCLES = {
    "pivot": [("o", "2 * l45_r_p"), ("o", "l45_seat_od"), ("o", "l45_bore_d")],
    "stops": [("sp_c", "l45_sp_pad_d")],
}


def _get(layout: dict, path: str):
    key, _, idx = path.partition("#")
    node = layout
    for part in key.split("/"):
        node = node[part]
    val = node["value"]
    return (val[int(idx)] if idx else val), node["unit"], node["source"]


def _param(name, value, unit, comment, source):
    return {"name": PREFIX + name, "expression": units.format_expression(float(value), unit), "unit": unit, "value": float(value),
            "comment": f"{OWNER_TAG} {comment} [{source}]"}


def load_layout(root=REPO) -> dict:
    return json.loads((Path(root) / LAYOUT).read_text(encoding="utf-8"))


def plan(root=REPO, layout: dict | None = None) -> dict:
    """The build plan: parameters, sketches and meshes. Values in mm; the Fusion side converts."""
    lay = layout or load_layout(root)
    params, coords = [], {"o": (0.0, 0.0, 0.0)}
    for name, path, comment in SCALARS:
        v, u, src = _get(lay, path)
        params.append(_param(name, v, u if u in ("mm", "deg") else "unitless", comment, src))
    for _group, name, path, comment in POINTS:
        v, u, src = _get(lay, path)
        assert u == "mm" and len(v) == 3, path
        coords[name] = tuple(float(c) for c in v)
        for axis, c in zip("xyz", v):
            params.append(_param(f"{name}_{axis}", c, "mm", f"{comment}, {axis}", src))
    sketches = []
    for g in GROUPS:
        pts = [{"name": n, "xyz": coords[n], "x": f"{PREFIX}{n}_x", "y": f"{PREFIX}{n}_y", "z": f"{PREFIX}{n}_z"}
               for grp, n, _p, _c in POINTS if grp == g]
        lines = [{"from": a, "to": b, "from_xyz": coords[a], "to_xyz": coords[b]} for a, b in LINES.get(g, [])]
        circles = [{"centre": c, "centre_xyz": coords[c], "d": d, "d_mm": _eval(d, params)} for c, d in CIRCLES.get(g, [])]
        sketches.append({"name": f"l45 {g}", "group": g, "points": pts, "lines": lines, "circles": circles})
    meshes = [{"name": f"{lab} (bench frame)", "path": f"{MESH_DIR}/{lab}.obj"} for lab in VERTEBRAE]
    return {"document": DOCUMENT, "prefix": PREFIX, "owner_tag": OWNER_TAG, "frame": lay["frame"]["description"]["value"],
            "layout_inputs": lay["inputs"], "parameters": params, "sketches": sketches, "meshes": meshes}


def _eval(expr: str, params: list) -> float:
    env = {p["name"]: p["value"] for p in params}
    a, _, b = expr.partition(" * ")
    return float(a) * env[b] if b else env[a]


# ------------------------------------------------------------------------------------------------------------------- meshes

def read_obj_objects(path) -> dict:
    """OBJ -> {object name: (vertices (n, 3), triangles (m, 3))}, indices local to each object; polygons are fanned."""
    out, name, V, F, base = {}, None, [], [], 0
    allV = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("o "):
            if name is not None:
                out[name] = (V, F)
            name, V, F, base = line[2:].strip(), [], [], len(allV)
        elif line.startswith("v "):
            p = [float(t) for t in line.split()[1:4]]
            allV.append(p)
            V.append(p)
        elif line.startswith("f "):
            idx = [int(t.split("/")[0]) - 1 - base for t in line.split()[1:]]
            F += [(idx[0], idx[i], idx[i + 1]) for i in range(1, len(idx) - 1)]
    if name is not None:
        out[name] = (V, F)
    return {k: (np.asarray(v, float), np.asarray(f, int)) for k, (v, f) in out.items()}


def bench_transform(layout: dict):
    R = np.array(layout["frame"]["rotation"]["value"], float)
    P = np.array(layout["frame"]["pivot_workbench"]["value"], float)
    return R, P


def write_meshes(root=REPO, layout: dict | None = None) -> list:
    """L4.obj and L5.obj in the bench frame under MESH_DIR. Returns [(path, sha256 prefix of the source)]."""
    root = Path(root)
    lay = layout or load_layout(root)
    src = root / LUMBAR_MESH
    objs = read_obj_objects(src)
    R, P = bench_transform(lay)
    out_dir = root / MESH_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256(src.read_bytes()).hexdigest()[:12]
    written = []
    for lab, obj in VERTEBRAE.items():
        V, F = objs[obj]
        W = (V - P) @ R.T
        path = out_dir / f"{lab}.obj"
        lines = [f"# {lab} in the L4/5 bench frame (CONVENTIONS section 3), mm; from {LUMBAR_MESH} sha256:{sha} by tools/cad/spine_bench.py",
                 "# BodyParts3D (c) The Database Center for Life Science, CC BY-SA 2.1 JP (data/skeleton/ATTRIBUTION.md)", f"o {lab}"]
        lines += [f"v {x:.4f} {y:.4f} {z:.4f}" for x, y, z in W]
        lines += [f"f {a + 1} {b + 1} {c + 1}" for a, b, c in F]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        written.append((path.relative_to(root).as_posix(), sha))
    return written
