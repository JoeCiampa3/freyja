"""
The Tools menu's trunk-joints view (record 0040, proposed): the sculpt with the trunk joints placed in it, for a ballpark check by eye.

Everything comes from data/envelope/trunk_joints.json (`fy envelope trunk-joints`) and the sculpt it names; nothing is computed here but the
frame change the result records (the sculpt's sole and midline, then the trunk frame's two constants: x from the hip line, z from the HJC). That
change is exact above the HJC node; below it the legs carry the registration's shear, which this view does not apply, so the legs are drawn
unconformed. No MuJoCo, no SciPy: the numbers are the result's.
"""
from __future__ import annotations

from envelope import meshio

RESULT = "data/envelope/trunk_joints.json"
RECORD = "rm.v1-trunk-offset-decided"


def _p(xz):
    return [xz[0], 0.0, xz[1]]


def _mesh(root, res):
    v, polys = meshio.read_obj(root / res["mesh_file"])
    V = meshio.to_sheet_mm(v)
    iu = res["inputs_used"]
    fr = iu["frame_constants_mm"]
    V[:, 0] += fr["dx"]
    V[:, 1] -= iu["mesh_y_mid_mm"]
    V[:, 2] += fr["dz"] - iu["mesh_sole_z_mm"]
    tris = [(p[0], p[i], p[i + 1]) for p in polys if max(p) < len(V) for i in range(1, len(p) - 1)]
    return {"v": [round(float(c), 1) for c in V.reshape(-1)], "f": [int(i) for t in tris for i in t]}


def trunk_joints_doc(app) -> tuple[int, dict]:
    import json
    root = app.root
    p = root / RESULT
    if not p.exists():
        return 404, {"error": f"{RESULT} is missing: run python tools/fy envelope trunk-joints"}
    res = json.loads(p.read_text(encoding="utf-8"))
    key = (p.stat().st_mtime_ns, (root / res["mesh_file"]).stat().st_mtime_ns)
    cache = getattr(app, "_trunkview_cache", None)
    if cache and cache[0] == key:
        return 200, cache[1]
    ss, ds, zp = res["sculpt_stance"], res["design_stance"], res["zero_pose"]
    doc = {
        "source": RESULT, "record": RECORD, "mesh_file": res["mesh_file"], "frame": res["frame"] + "; y left from the midline",
        "mesh": _mesh(root, res),
        "points": {"placed": {k: _p(res["placed"][k]) for k in ("ljc", "tjc", "cjc")},
                   "landmarks": {k: _p(res["landmarks"][k]) for k in ("c7", "sup", "msr10_predicted", "vertex")}},
        "chains": {
            "sculpt_stance": {"label": "model in the sculpt stance (proposed)", "points": [_p(ss["model_stack"][k]) for k in ("ljc", "tjc", "cjc")] + [_p(ss["model_vertex"][:2])]},
            "design_stance": {"label": "model in the design stance (today)", "points": [_p(ds["stack"][k]) for k in ("ljc", "tjc", "cjc")]},
            "zero_pose": {"label": "model in the zero pose", "points": [_p(zp["stack"][k]) for k in ("ljc", "tjc", "cjc")]},
        },
        "angles_deg": res["angles_deg"], "gates": {k: g["pass"] for k, g in res["gates"].items()},
        "margins_mm": {"sculpt_stance": ss["skin_margin_mm"], "design_stance": ds["skin_margin_mm"], "zero_pose": zp["skin_margin_mm"]},
        "corridor_best_d_mm": res["corridor_best_d_mm"],
    }
    app._trunkview_cache = (key, doc)
    return 200, doc
