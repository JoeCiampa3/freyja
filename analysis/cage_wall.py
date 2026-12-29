"""analysis/cage_wall.py (body plans brief 2, memo 136): the ribcage wall Joe chose (memo 109b: the wide fit moved out to 7 mm under the skin) as
a table that the placement tool can read without the skeleton's meshes.

The wall is analysis/cage_cover.py's, by its own functions: per 2 mm row of the thorax, the wall's radius from the row's centre every 1 degree.
Here it is carried into the thorax's oracle frame (tools/envelope: x anterior, y left, z up, origin on the hip line at the CJC plane) by the live
trunk map, as tools/envelope/column.py carries the spine; above the hip that map only translates in x and y and stretches z, so a row stays a row.
Each row also holds, per angle, the outer band's region there (cage_cover's regions: breast, shoulder, back, rib cover).

Reads the gitignored meshes analysis/ribcage_fit.py writes. Writes data/skeleton/cage_wall.json (generated, banner keys, no timestamps).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))

import cage_cover as cc  # noqa: E402
import ribcage_fit as rf  # noqa: E402
from skeleton import fit, geometry as g  # noqa: E402

OUT_JSON = "data/skeleton/cage_wall.json"
COVER_MM = 7.0          # Joe, 2026-12-11 (memo 109b); bodyplan/zones.yaml's cover
STEP_OUT = 3            # every 3rd of cage_cover's 1 degree rays is written
CODES = {"breast": "b", "shoulder": "s", "back": "k", "rib_cover": "c"}


def workbench_rows(root: Path) -> tuple:
    """(rows, inside litres): cage_cover's wall at COVER_MM, per row (y, centre, radii every 1 degree), in the workbench frame."""
    import yaml
    from scipy.spatial import ConvexHull
    th = yaml.safe_load((root / rf.THORAX).read_text())
    nodes = th["mesh_nodes_mm"]
    planes = {"thorax": (nodes["tjc"], nodes["cjc"])}
    skin, shell = rf.body_masks(g.read_obj(root / rf.MESH), planes, th["axilla_mesh_mm"], th["shoulder_plane_lateral_mm"])
    G = rf.GRID
    T, S = (m & rf.band("thorax", planes) for m in (shell, skin))
    meshes = cc.load_meshes(root)
    cage = np.vstack([meshes[k] for k in fit.CAGE])
    hull = g.section_hull(cage, G, rf.HULL_HALF_MM)
    new = hull.copy()
    xc, yc, zc = G.centres(0), G.centres(1), G.centres(2)
    th_ = np.radians(np.arange(-180.0, 180.0, cc.STEP_DEG))
    rows = []
    for j, y in enumerate(yc):
        if not planes["thorax"][0] <= y < planes["thorax"][1]:
            continue
        P = cage[np.abs(cage[:, 1] - y) < rf.HULL_HALF_MM][:, [0, 2]]
        if len(P) < 4 or not hull[:, j, :].any():
            continue
        poly = P[ConvexHull(P).vertices]
        c = poly.mean(axis=0)
        r_h = g.polar(poly, c, th_)
        r_s, r_i = (cc._ray_exit(m[:, j, :], xc, zc, c, th_) for m in (S, T))
        near = lambda k: meshes[k][np.abs(meshes[k][:, 1] - y) < rf.HULL_HALF_MM][:, [0, 2]]
        r = cc.moved_radius(r_h, r_s, np.degrees(th_), y, COVER_MM, th["axilla_mesh_mm"], cc._sector_min(near("girdle"), c, th_, r_h),
                            cc._sector_min(near("spine"), c, th_, r_h), r_i)
        new[:, j, :] |= cc._fill_polygon(c + np.c_[np.cos(th_), np.sin(th_)] * r[:, None], xc, zc)
        rows.append((float(y), c, r))
    back_y = float(meshes["girdle"][:, 1].min())
    return rows, th_, G.litres(new & T), th["axilla_mesh_mm"], back_y


def to_oracle(root: Path, rows, th_, axilla, back_y) -> list:
    """The rows in the thorax's oracle frame. The workbench's z is right and the oracle's y is left, so an angle from +x towards z becomes its
    negative towards y."""
    from envelope import bodies as bd, liveorigin, masses, trial
    from envelope.column import workbench_to_mesh
    inp = trial.load_inputs(root, root / "data/makehuman/freyja-body-v4.obj")
    reg = trial.make_registration(inp, trial.find_features(inp), "chords")
    tm = bd.trunk_map(inp, reg, masses.load_dumas_table1(root))
    o = np.asarray(liveorigin.live_origins(inp, reg, tm)["thorax"], float)
    out = []
    for y, c, r in rows:
        p = tm.apply(workbench_to_mesh([[c[0], y, c[1]]]))[0] - o
        order = np.argsort((-np.degrees(th_)) % 360.0)[::STEP_OUT]
        names = cc.region_of(y, np.degrees(th_)[order], axilla, back_y)
        out.append({"z_mm": round(float(p[2]), 2), "centre_xy_mm": [round(float(p[0]), 2), round(float(p[1]), 2)],
                    "r_mm": [round(float(x), 1) for x in r[order]], "region": "".join(CODES[n] for n in names)})
    return sorted(out, key=lambda e: -e["z_mm"])


def run(root: Path) -> dict:
    rows, th_, inside_l, axilla, back_y = workbench_rows(root)
    cover = json.loads((root / cc.OUT_JSON).read_text(encoding="utf-8"))
    want = cover["cover"][f"{COVER_MM:g}"]["volumes"]["t0"]["cage_enclosure_l"]
    h = hashlib.sha256((root / cc.OUT_JSON).read_bytes() + (root / "data/envelope/thorax.yaml").read_bytes() + Path(__file__).read_bytes())
    return {"schema": "cage-wall/1", "generated_by": "analysis/cage_wall.py", "inputs": f"sha256:{h.hexdigest()[:12]}", "cover_mm": COVER_MM,
            "frame": "thorax oracle frame, mm: x anterior, y left, z up, origin on the hip line at the CJC plane; angles from +x towards +y",
            "angle_step_deg": STEP_OUT * cc.STEP_DEG, "region_codes": {v: k for k, v in CODES.items()},
            "check": {"enclosure_l": round(inside_l, 4), "cage_cover_enclosure_l": want, "diff_pct": round(100 * (inside_l - want) / want, 3)},
            "rows": to_oracle(root, rows, th_, axilla, back_y)}


def dumps(res: dict) -> str:
    """One row of the table a line, so that a rerun's diff reads."""
    head = {k: v for k, v in res.items() if k != "rows"}
    body = json.dumps(head, indent=1, sort_keys=True)[:-2]
    return body + ',\n "rows": [\n' + ",\n".join("  " + json.dumps(r, sort_keys=True) for r in res["rows"]) + "\n ]\n}\n"


def main(argv=None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    res = run(ROOT)
    (ROOT / OUT_JSON).write_text(dumps(res), encoding="utf-8", newline="\n")
    print(f"wrote {OUT_JSON}: {len(res['rows'])} rows, enclosure {res['check']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
