"""analysis/spine_column.py (memo 115, Joe's choice of 2026-12-12): the spine as placeholder volumes per zone, one vertical cylinder per vertebra
T1 to L5, from the fitted skeleton (analysis/torso_skeleton_fit.py's bones: memo 108's slice warp above L1, memo 112c's blend for L2 to L5),
grown by the route allowance. Method and zones: tools/skeleton/column.py's docstring.

Harmonia's volume (zones/<zone>/harmonia_l) is the vertebrae themselves grown by the allowance, inside the inner skin, per segment, less the T1 to L1
bone the thorax frame allowance already counts: the budget follows the bone's shape, the cylinders are the simple shape the placing analyses
take (they hold about 1.7 times as much). Both are reported at allowances 0, 5 and 10 mm.

Checks written beside the cylinders: each level's vertebral body centre, the tip of its spinous process (its most posterior vertex) with its signed
depth under the skin (positive inside), the bone's own footprint radius, and per zone the levels, the height span and the keep-out volume.
No published soft-tissue depth over the thoracic spinous processes was found for this memo; the depths are reported, not gated.

Writes data/skeleton/spine_column.json (generated, banner keys, no timestamps) and data/skeleton/spine_column.png (side and top views).
`fy envelope column` turns the JSON into the reserved components of each trunk body.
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

from skeleton import column, fit, torso  # noqa: E402
import torso_skeleton_fit as tsf  # noqa: E402

OUT_JSON = "data/skeleton/spine_column.json"
OUT_PNG = "data/skeleton/spine_column.png"
# T1 to T12 and L1 are memo 108's (fit.SPINE_ORDER without C7); L2 to L5 memo 112's (torso.LUMBAR_ORDER after L1)
PART_OF = dict(zip(column.LEVELS, fit.SPINE_ORDER[1:] + torso.LUMBAR_ORDER[1:]))


def inputs_hash(root: Path, source: Path, pelvis_source: Path) -> str:
    h = hashlib.sha256(tsf.inputs_hash(root, source, pelvis_source).encode())
    for rel in ("tools/skeleton/column.py", "analysis/spine_column.py"):
        h.update((root / rel).read_bytes())
    return h.hexdigest()[:12]


def r2(a):
    return [round(float(x), 2) for x in a]


def figure(path: Path, fr_skin, verts, levels):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from skeleton import geometry as g
    V, F = fr_skin
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 8), gridspec_kw={"width_ratios": [1, 1.25]})
    prof = []
    for y in np.arange(960.0, 1460.0, 5.0):           # the mid-sagittal skin: each section's front and back at the midline
        L = g.torso_loop(V, F, y)
        if L is not None and (m := np.abs(L[:, 1]) < 10.0).any():
            prof.append((L[m, 0].min(), L[m, 0].max(), y))
    prof = np.array(prof)
    a.plot(prof[:, 0], prof[:, 2], "-", color="0.5", lw=0.8)
    a.plot(prof[:, 1], prof[:, 2], "-", color="0.5", lw=0.8)
    colours = {"cage_block": "tab:blue", "junction": "tab:orange", "lumbar": "tab:green"}
    for lv in levels:
        v = verts[lv["level"]]
        a.plot(v[::7, 0], v[::7, 1], ",", color="0.25")
        cx, _ = lv["centre_xz_mm"]
        r = lv["diameter_mm"] / 2.0
        lo, hi = lv["y_mm"]
        a.add_patch(plt.Rectangle((cx - r, lo), 2 * r, hi - lo, fill=False, color=colours[lv["zone"]], lw=1.0))
        a.text(cx + r + 3, (lo + hi) / 2, lv["level"], fontsize=6, va="center")
    a.set_aspect("equal")
    a.set_xlabel("x anterior (mm)")
    a.set_ylabel("y up (mm)")
    a.set_title("Side view: mid-sagittal skin, fitted vertebrae, keep-out per level")
    for lv in levels:
        if lv["level"] in ("T6", "T11", "L3"):
            L = g.torso_loop(V, F, (lv["y_mm"][0] + lv["y_mm"][1]) / 2)
            if L is not None:
                b.plot(L[:, 0], L[:, 1], "-", color=colours[lv["zone"]], lw=0.7)
            cx, cz = lv["centre_xz_mm"]
            b.add_patch(plt.Circle((cx, cz), lv["diameter_mm"] / 2, fill=False, color=colours[lv["zone"]]))
            v = verts[lv["level"]]
            b.plot(v[::5, 0], v[::5, 2], ",", color=colours[lv["zone"]])
            b.text(cx, cz + lv["diameter_mm"] / 2 + 3, lv["level"], fontsize=7, ha="center")
    b.set_aspect("equal")
    b.set_xlabel("x anterior (mm)")
    b.set_ylabel("z right (mm)")
    b.set_title("Top view at T6, T11, L3: skin section, vertebra, keep-out")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def run(root: Path, source: Path, pelvis_source: Path) -> dict:
    b = tsf.fit_bones(root, source, pelvis_source)
    verts = {lv: b.fitted[k][0] for lv, k in PART_OF.items()}
    centres = {lv: fit.body_centre(v) for lv, v in verts.items()}
    sl = column.slabs([centres[lv][1] for lv in column.LEVELS])
    tips = {lv: v[np.argmin(v[:, 0])] for lv, v in verts.items()}
    depth = torso.skin_depth(*b.fr_skin, np.vstack([tips[lv] for lv in column.LEVELS]))
    levels = []
    from skeleton import geometry as g
    for lv, s, d in zip(column.LEVELS, sl, depth):
        c = column.level_cylinder(verts[lv], s)
        L = g.torso_loop(*b.fr_skin, (s[0] + s[1]) / 2.0)
        back = float(L[np.abs(L[:, 1]) < 10.0, 0].min())       # the back skin at the midline, mid-slab
        inside = round(c["centre_xz_mm"][0] - c["diameter_mm"] / 2.0 - back, 1)
        levels.append({"level": lv, "zone": column.zone_of(lv), "part": PART_OF[lv], "body_centre_mm": r2(centres[lv]),
                       "centre_xz_mm": r2(c["centre_xz_mm"]), "bone_radius_mm": round(c["bone_radius_mm"], 3),
                       "diameter_mm": round(c["diameter_mm"], 3), "y_mm": [round(c["y_mm"][0], 3), round(c["y_mm"][1], 3)],
                       "centre_behind_body_mm": round(float(centres[lv][0] - c["centre_xz_mm"][0]), 2),
                       "keep_out_back_inside_skin_mm": inside,
                       "spinous_tip": {"mm": r2(tips[lv]), "skin_depth_mm": round(float(d), 1)}})
    # the slab ends share their value exactly (rounding each end on its own could split them by 0.001)
    for a, nxt in zip(levels, levels[1:]):
        nxt["y_mm"][1] = a["y_mm"][0]
    zones = {}
    for z, lvs in column.ZONES.items():
        mine = [x for x in levels if x["zone"] == z]
        zones[z] = {"levels": lvs, "y_mm": [mine[-1]["y_mm"][0], mine[0]["y_mm"][1]],
                    "keep_out_l": round(sum(np.pi * (x["diameter_mm"] / 2) ** 2 * (x["y_mm"][1] - x["y_mm"][0]) for x in mine) / 1e6, 4),
                    "diameter_mm": [min(x["diameter_mm"] for x in mine), max(x["diameter_mm"] for x in mine)],
                    "spinous_skin_depth_mm": [min(x["spinous_tip"]["skin_depth_mm"] for x in mine), max(x["spinous_tip"]["skin_depth_mm"] for x in mine)]}
    # ---- usable volume: each zone's keep-out inside the inner skin (memo 108's grid and masks), per trunk segment (planes as memo 108 takes them)
    import ribcage_fit as rf
    nodes = b.th["mesh_nodes_mm"]
    planes = {"abdomen": (nodes["tjc"] - b.prm["abdomen_len"], nodes["tjc"]), "thorax": (nodes["tjc"], nodes["cjc"])}
    _, shell = rf.body_masks(b.fr_skin, planes, b.th["axilla_mesh_mm"], b.th["shoulder_plane_lateral_mm"])
    G = rf.GRID
    xc, yc, zc = G.centres(0), G.centres(1), G.centres(2)

    def keep_out(z, allowance):
        m = np.zeros(G.shape, bool)
        for x in levels:
            if x["zone"] == z:
                cx, cz = x["centre_xz_mm"]
                disc = (xc[:, None] - cx) ** 2 + (zc[None, :] - cz) ** 2 <= (x["bone_radius_mm"] + allowance) ** 2
                rows = (yc >= x["y_mm"][0]) & (yc < x["y_mm"][1])
                m |= disc[:, None, :] & rows[None, :, None]
        return m

    from scipy import ndimage
    all_bone = np.zeros(G.shape, bool)
    for lv in column.LEVELS:
        all_bone |= g.voxel_inside(*b.fitted[PART_OF[lv]], G.o, G.h, G.shape)
    dist = ndimage.distance_transform_edt(~all_bone) * G.h        # 0 in the bone, else the distance to it
    for z, lvs in column.ZONES.items():
        m = keep_out(z, column.ALLOWANCE_MM)
        zones[z]["in_inner_skin_l"] = {seg: round(G.litres(m & shell & rf.band(seg, planes)), 4) for seg in planes}
        zones[z]["in_inner_skin_l"]["above_cjc"] = round(G.litres(m & shell & ((yc >= nodes["cjc"])[None, :, None])), 4)
        bone = np.zeros(G.shape, bool)
        for lv in lvs:
            bone |= g.voxel_inside(*b.fitted[PART_OF[lv]], G.o, G.h, G.shape)
        zones[z]["bone_in_inner_skin_l"] = {seg: round(G.litres(bone & shell & rf.band(seg, planes)), 4) for seg in planes}
        zones[z]["bone_volume_l"] = round(sum(g.mesh_volume(*b.fitted[PART_OF[lv]]) for lv in lvs) / 1e6, 4)
        # T1 to L1 are memo 108's "spine" group, which the thorax frame allowance already counts at bone size (cage_cover frame_l); L2 to L5 are not
        in_frame = all(fit.PARTS.get(PART_OF[lv], ("", ""))[1] == "spine" for lv in lvs)
        zones[z]["bone_in_thorax_frame_allowance"] = in_frame
        # sensitivity (memo 115): the same less the frame's bone, at other route allowances; the cylinders and the board use ALLOWANCE_MM
        less = zones[z]["bone_in_inner_skin_l"]["thorax"] if in_frame else 0.0
        zones[z]["cylinders_less_frame_bone_l_by_allowance_mm"] = {
            f"{a:g}": {seg: round(G.litres(keep_out(z, a) & shell & rf.band(seg, planes)) - (less if seg == "thorax" else 0.0), 4) for seg in planes}
            for a in column.ALLOWANCE_SENSITIVITY_MM}
        # the bone itself grown by the allowance (its own shape, not a circle), within the zone's slabs: what the column needs if its shells follow the bone
        rows = ((yc >= zones[z]["y_mm"][0]) & (yc < zones[z]["y_mm"][1]))[None, :, None]
        zones[z]["grown_bone_less_frame_bone_l_by_allowance_mm"] = {
            f"{a:g}": {seg: round(G.litres((dist <= a) & rows & shell & rf.band(seg, planes)) - (less if seg == "thorax" else 0.0), 4) for seg in planes}
            for a in column.ALLOWANCE_SENSITIVITY_MM}
        # Harmonia's budget is bookkeeping, not placement: it takes the bone grown by the allowance (the room the column needs), not the circles
        zones[z]["harmonia_l"] = zones[z]["grown_bone_less_frame_bone_l_by_allowance_mm"][f"{column.ALLOWANCE_MM:g}"]
    joints = {j:[round(b.prm[f"{j}_x"], 2), round(b.prm[f"{j}_y"], 2)] for j in ("cjc", "tjc", "ljc")}
    res = {"schema": "spine-column/1", "generated_by": "analysis/spine_column.py",
           "inputs": f"sha256:{inputs_hash(root, source, pelvis_source)}",
           "frame": "CAD workbench, ISB mm: x anterior, y up, z right (cad/workbench/params.json), the mesh posture",
           "allowance_mm": column.ALLOWANCE_MM,
           "rule": "per level: the smallest circle around the fitted vertebra seen from above, grown by allowance_mm; from halfway to the level above to halfway to the level below",
           "zones_not_placed": column.ZONES_NOT_PLACED,
           "model_joints_xy_mm": joints,
           "levels": levels, "zones": zones,
           "literature": {"spinous_soft_tissue": "none found for women by level (memo 115); depths are reported, not gated"}}
    figure(root / OUT_PNG, b.fr_skin, verts, levels)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", required=True, help="folder of the BodyParts3D v3.0 binary STL files")
    ap.add_argument("--pelvis-source", required=True, help="the NIH 3D female pelvis STL (vh_f_pelvis), ASCII or binary")
    a = ap.parse_args(argv)
    res = run(ROOT, Path(a.source), Path(a.pelvis_source))
    out = ROOT / OUT_JSON
    out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT_JSON}: " + "; ".join(f"{z} {s['keep_out_l']} l, D {s['diameter_mm'][0]:.0f}-{s['diameter_mm'][1]:.0f} mm, spinous depth "
                                            f"{s['spinous_skin_depth_mm'][0]}..{s['spinous_skin_depth_mm'][1]} mm" for z, s in res["zones"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
