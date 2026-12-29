"""analysis/ribcage_fit.py (memo 108, Joe's ribcage idea of 2026-12-10): a published skeleton fitted to Freyja's body mesh, its torso bones
exported for the CAD workbench, and the room the ribcage leaves inside the thorax.

The bones (memo 172b): C7 to L1, ribs, cartilage, sternum, collarbones, shoulder blades and humeri are the female ones analysis/skeleton_refit.py placed inside the
inner skin; run that first. The rest of this file's method is memo 108's: it still fits BodyParts3D v3.0's male for the femoral heads, the check of the hips, and
torso_skeleton_fit.py carries that male fit on for the lumbar spine (L2 to L5).

Source of the male: BodyParts3D v3.0 (20110915), binary STL per FMA part, CC BY-SA 2.1 Japan (attribution in data/skeleton/ATTRIBUTION.md).
The raw files stay outside the repo (CLAUDE.md rule 8): pass their folder as --source (no environment variable, so the test records'
environment inventory, tools/testkit/deps.py ENV_VARS, is untouched). The method is tools/skeleton/fit.py's
docstring. Frame: the CAD workbench (ISB, mm: x anterior, y up, z right), the frame of cad/workbench/mesh/freyja-body-v4-workbench.obj.

Volumes are counted on a 2 mm grid inside the inner skin (the cover by region, tools/envelope/cover.py), between the envelope's own planes (thorax: TJC to CJC mesh
heights; abdomen: LJC to TJC), arms removed as the envelope removes them (below the axilla, the section's component on the midline; above it, the
shoulder planes); this reproduces data/envelope/thorax.yaml's inner volume. The ribcage's enclosure is, at each 2 mm row, the convex
hull of the cage bones (ribs, costal cartilage, sternum) within 8 mm of that height. "Frame" is the cage plus the vertebrae, grown by t mm on every
face for t = 0, 2, 3, 4 (real ribs are thin; a printed or machined rib needs more section).

Heights (memo 112c, Joe's choice of 2026-12-12): the source's femoral head, T12/L1 disc and C7/T1 disc map to Freyja's HJC height, the T12/L1
height that data/skeleton/tjc_audit.json estimates without the TJC (the mean of three), and the CJC height. Memo 108 mapped T12/L1 to the TJC,
which is Dumas's thorax/abdomen boundary at the 10th-rib level, about L1/L2, not T12/L1 (memo 112b); the model's TJC is unchanged.

Writes data/skeleton/ribcage_fit.json (generated, banner keys, no timestamps), data/skeleton/ribcage_fit.png, and the fitted bones (the wide rule)
as cad/workbench/mesh/ribcage/freyja-ribcage-<group>.obj, decimated to 2 mm, for Insert Mesh (mm, at the origin) in the workbench document.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from envelope import cover, ledger  # noqa: E402
from skeleton import fit, geometry as g, placed  # noqa: E402

MESH = "cad/workbench/mesh/freyja-body-v4-workbench.obj"
PARAMS = "cad/workbench/params.json"
THORAX = "data/envelope/thorax.yaml"
AUDIT = "data/skeleton/tjc_audit.json"
OUT_JSON = "data/skeleton/ribcage_fit.json"
OUT_PNG = "data/skeleton/ribcage_fit.png"
OUT_MESH = "cad/workbench/mesh/ribcage"
GRID = g.Grid(o=np.array([-120.0, 940.0, -280.0]), h=2.0, shape=(190, 270, 280))
HULL_HALF_MM = 8.0               # rows of the cage hull take the bones within 8 mm: one rib's section plus the next rib's edge
GROW_MM = (0, 2, 3, 4)
DECIMATE_MM = 2.0
STATIONS = np.arange(1000.0, 1481.0, 10.0)
EXPORT_GROUPS = ("ribs", "cartilage", "sternum", "spine", "girdle")


def sha12(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:12]


def load(root: Path, source: Path):
    parts = {}
    for k in sorted(fit.PARTS):
        v, f = g.read_stl(source / f"{k}.stl")
        parts[k] = (g.bp3d_to_isb(v), f)
    prm = {p["name"]: p["value"] for p in json.loads((root / PARAMS).read_text())["parameters"]}
    th = yaml.safe_load((root / THORAX).read_text())
    return parts, prm, th


def inputs_hash(root: Path, source: Path) -> str:
    h = hashlib.sha256()
    for rel in (MESH, PARAMS, THORAX, AUDIT, placed.RESULT, cover.TABLE, cover.REGIONS, "tools/skeleton/fit.py", "tools/skeleton/geometry.py", "tools/envelope/cover.py", "analysis/ribcage_fit.py"):
        h.update((root / rel).read_bytes())
    for k in sorted(fit.PARTS):
        h.update((source / f"{k}.stl").read_bytes())
    return h.hexdigest()[:12]


def body_masks(fr_skin, planes, axilla, lateral):
    """(torso, inner skin) on GRID: the body's cells, arms removed as the envelope removes them, and those of them under the cover by region (tools/envelope/cover.py)."""
    from scipy import ndimage
    ins = g.voxel_inside(*fr_skin, GRID.o, GRID.h, GRID.shape)
    yc, zc = GRID.centres(1), GRID.centres(2)
    torso = np.zeros_like(ins)
    mid = int(np.argmin(np.abs(zc)))
    for j, y in enumerate(yc):
        sl = ins[:, j, :]
        if y < axilla:
            lab, _ = ndimage.label(sl)
            keep = np.unique(lab[:, mid])
            torso[:, j, :] = np.isin(lab, keep[keep > 0])
        else:
            torso[:, j, :] = sl & (np.abs(zc)[None, :] <= lateral)
    return torso, inner_skin(fr_skin, ins, torso, GRID)


def inner_skin(fr_skin, ins, region, G):
    """The cells of `region` inside the inner skin, on the grid G."""
    from scipy import ndimage
    sd = (ndimage.distance_transform_edt(ins) - ndimage.distance_transform_edt(~ins)) * G.h
    return region & (cover.on_grid(cover.of_mesh(ROOT, *fr_skin), G.o, G.h, sd, region) > 0)


def band(name, planes):
    lo, hi = planes[name]
    yc = GRID.centres(1)
    return ((yc >= lo) & (yc < hi))[None, :, None]


def volumes(fitted, shell, planes):
    groups = {}
    for k, (v, f) in fitted.items():
        groups.setdefault(fit.PARTS[k][1], []).append((v, f))
    vox = {gr: np.any([g.voxel_inside(v, f, GRID.o, GRID.h, GRID.shape) for v, f in groups[gr]], axis=0) for gr in fit.FRAME + ("girdle",)}
    cage_pts = np.vstack([v for gr in fit.CAGE for v, _ in groups[gr]])
    hull = g.section_hull(cage_pts, GRID, HULL_HALF_MM)
    frame = np.any([vox[gr] for gr in fit.FRAME], axis=0)
    grown = {t: g.grow(frame, GRID, t) for t in GROW_MM}
    grown_groups = {(gr, t): g.grow(vox[gr], GRID, t) for gr in fit.FRAME for t in GROW_MM}
    out = {}
    for seg in planes:
        T = shell & band(seg, planes)
        e = {"inner_l": GRID.litres(T), "cage_enclosure_l": GRID.litres(hull & T), "outside_cage_l": GRID.litres(T & ~hull),
             "girdle_bone_l": GRID.litres(vox["girdle"] & T)}
        for t in GROW_MM:
            e[f"frame_t{t}_l"] = GRID.litres(grown[t] & T)
            e[f"cavity_t{t}_l"] = GRID.litres(hull & T & ~grown[t])
            for gr in fit.FRAME:
                e[f"{gr}_t{t}_l"] = GRID.litres(grown_groups[(gr, t)] & T)
        e["frame_t0_outside_shell_l"] = GRID.litres(frame & band(seg, planes) & ~shell)
        out[seg] = {k: round(v, 4) for k, v in sorted(e.items())}
    return out, hull, vox


def landmark_checks(fitted, prm):
    d = fit.disc_centres(fitted)
    fh = {s: fit.head_centre(fitted[k][0])[0] for s, k in (("right", "FMA24474"), ("left", "FMA24475"))}
    hh = {s: fit.head_centre(fitted[k][0], depth=45.0, keep_mm=2.5)[0] for s, k in (("right", "FMA23130"), ("left", "FMA23131"))}
    P = lambda n: np.array([prm[f"{n}_x"], prm[f"{n}_y"], prm[f"{n}_z"]])
    r = lambda a: [round(float(x), 1) for x in a]
    return {
        "cjc_vs_fitted_c7_t1": {"workbench": r(P("cjc")), "fitted": r(d["c7_t1"]), "workbench_minus_fitted": r(P("cjc") - d["c7_t1"])},
        "tjc_vs_fitted_t12_l1": {"workbench": r(P("tjc")), "fitted": r(d["t12_l1"]), "workbench_minus_fitted": r(P("tjc") - d["t12_l1"])},
        "hjc_vs_fitted_femoral_head_right": {"workbench": r(P("hjc")), "fitted": r(fh["right"]), "workbench_minus_fitted": r(P("hjc") - fh["right"])},
        "sjc_vs_fitted_humeral_head_right": {"workbench": r(P("sjc")), "fitted": r(hh["right"]), "workbench_minus_fitted": r(P("sjc") - hh["right"])},
    }


def figure(path, fr_skin, fitted, shell, hull, planes):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    xc, yc, zc = GRID.centres(0), GRID.centres(1), GRID.centres(2)
    heights = [1130.0, 1200.0, 1260.0, 1320.0, 1380.0]
    fig, ax = plt.subplots(2, 4, figsize=(18, 9.5))
    col = {"ribs": "k", "cartilage": "0.45", "sternum": "tab:red", "spine": "tab:blue", "girdle": "tab:green"}
    V = fr_skin[0]
    for a, (i, j, lab) in zip(ax[0, :2], ((0, 1, "sagittal (x forward)"), (2, 1, "coronal (z right)"))):
        sk = V[np.abs(V[:, 2 if i == 0 else 0] - (0 if i == 0 else 20)) < 6]
        a.plot(sk[:, i], sk[:, j], ".", ms=1.5, c="0.7")
        for k, (v, _) in fitted.items():
            gr = fit.PARTS[k][1]
            if gr in col:
                a.plot(v[::15, i], v[::15, j], ",", c=col[gr])
        for n, (lo, hi) in planes.items():
            for y in (lo, hi):
                a.axhline(y, c="tab:orange", lw=0.6)
        a.set_aspect("equal")
        a.set_ylim(940, 1500)
        a.set_title(lab, fontsize=9)
    for a, h in zip(list(ax[0, 2:]) + list(ax[1, :]), heights):
        j = int(np.argmin(np.abs(yc - h)))
        a.contourf(zc, xc, shell[:, j, :].astype(float), levels=[0.5, 1.5], colors=["#dfe8f5"])
        a.contour(zc, xc, hull[:, j, :].astype(float), levels=[0.5], colors=["tab:purple"], linewidths=1)
        L = g.torso_loop(*fr_skin, h)
        if L is not None:
            a.plot(np.r_[L[:, 1], L[0, 1]], np.r_[L[:, 0], L[0, 0]], c="0.5", lw=0.8)
        for k, (v, _) in fitted.items():
            gr = fit.PARTS[k][1]
            if gr in col:
                m = np.abs(v[:, 1] - h) < 1.5
                a.plot(v[m, 2], v[m, 0], ",", c=col[gr])
        a.set_aspect("equal")
        a.set_xlim(-200, 200)
        a.set_ylim(-110, 190)
        a.set_title(f"y = {h:.0f} mm: skin (grey), inner skin (blue), cage enclosure (purple)", fontsize=8)
    ax[1, 3].axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=70)
    plt.close(fig)


def export_meshes(root, fitted, header):
    out = root / OUT_MESH
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for gr in EXPORT_GROUPS:
        items = []
        for k in sorted(fitted):
            if fit.PARTS[k][1] == gr:
                v, f = g.decimate(*fitted[k], DECIMATE_MM)
                items.append((fit.PARTS[k][0].replace(" ", "_"), v, f))
        p = out / f"freyja-ribcage-{gr}.obj"
        g.write_obj(p, items, header + [f"group: {gr}; {len(items)} parts; decimated to {DECIMATE_MM} mm"])
        files[gr] = {"file": p.relative_to(root).as_posix(), "parts": len(items), "triangles": int(sum(len(f) for _, _, f in items)),
                     "sha256_12": sha12(p.read_bytes())}
    return files


def run(root: Path, source: Path) -> dict:
    parts, prm, th = load(root, source)
    skin_bp = parts.pop("FMA7163")
    fr_skin = g.read_obj(root / MESH)
    src = {k: v for k, v in parts.items()}
    d = fit.disc_centres(src)
    fem = fit.head_centre(src["FMA24474"][0])[0]
    t12_y = json.loads((root / AUDIT).read_text())["mean_t12_l1_height_mm"]
    hmap = fit.HeightMap(bp=[float(fem[1]), float(d["t12_l1"][1]), float(d["c7_t1"][1])],
                         fr=[prm["hjc_y"], float(t12_y), prm["cjc_y"]])
    cage_src = np.vstack([v for k, (v, _) in src.items() if fit.PARTS[k][1] in fit.FRAME])
    st = fit.stations(fr_skin, skin_bp, cage_src, hmap, STATIONS)
    czb = float(np.median([fit.body_centre(src[k][0])[2] for k in fit.SPINE_ORDER]))
    nodes = th["mesh_nodes_mm"]
    planes = {"abdomen": (nodes["tjc"] - prm["abdomen_len"], nodes["tjc"]), "thorax": (nodes["tjc"], nodes["cjc"])}
    torso, shell = body_masks(fr_skin, planes, th["axilla_mesh_mm"], th["shoulder_plane_lateral_mm"])
    res = {"schema": "ribcage-fit/1", "generated_by": "analysis/ribcage_fit.py", "inputs": f"sha256:{inputs_hash(root, source)}",
           "source": {"name": "Visible Human Female CT bones on BodyParts3D triangles", "subject": "one woman; the femoral heads one man's", "placed_by": placed.RESULT,
                      "attribution": "data/skeleton/ATTRIBUTION.md", "parts": len(fit.PARTS)},
           "frame": "CAD workbench, ISB mm: x anterior, y up, z right (cad/workbench/params.json)",
           "height_map": {"bodyparts3d_mm": [round(x, 2) for x in hmap.bp], "freyja_mm": [round(x, 3) for x in hmap.fr],
                          "landmarks": ["femoral head centre / hjc_y", "T12/L1 disc / data/skeleton/tjc_audit.json mean_t12_l1_height_mm",
                                        "C7/T1 disc / cjc_y"]},
           "constants": {"arm_halfwidth_mm": fit.ARM_HALFWIDTH_MM, "smooth_stations": fit.SMOOTH_STATIONS, "station_step_mm": 10.0,
                         "grid_mm": GRID.h, "inner_skin": cover.TABLE, "hull_half_mm": HULL_HALF_MM, "decimate_mm": DECIMATE_MM},
           "planes_mm": {k: [round(a, 2), round(b, 2)] for k, (a, b) in planes.items()},
           "inner_ledger_l": {"thorax": th["inner_volume_l"][ledger.INNER]},
           "fits": {}}
    keep = {}
    female = placed.load(root)
    for rule in ("wide",):                    # the name readers know the fit by (memo 108 decision 1); the bones are the placed female ones
        warp = fit.SliceWarp(st, hmap, czb, lateral=rule)
        fitted = {k: female.get(k) or (warp(v), f) for k, (v, f) in src.items()}
        vols, hull, _ = volumes(fitted, shell, planes)
        cage_fit = np.vstack([v for k, (v, _) in fitted.items() if fit.PARTS[k][1] in fit.FRAME])
        depth = fit.soft_tissue(fr_skin, cage_fit, np.arange(1110.0, 1421.0, 20.0))
        by_angle = {}
        for (h, a), x in depth.items():
            by_angle.setdefault(a, []).append(x)
        res["fits"][rule] = {
            "notes": {k: round(v, 2) for k, v in warp.notes.items()},
            "landmarks": landmark_checks(fitted, prm),
            "skin_to_bone_mm": {str(a): {"min": round(float(np.nanmin(x)), 1), "median": round(float(np.nanmedian(x)), 1)}
                                for a, x in sorted(by_angle.items())},
            "skin_to_bone_table_mm": {f"{h:.0f}": {str(a): (None if np.isnan(x) else round(x, 1)) for (hh, a), x in sorted(depth.items()) if hh == h}
                                      for h in sorted({h for h, _ in depth})},
            "volumes": vols}
        keep[rule] = (fitted, hull)
    fitted, hull = keep["wide"]
    header = [f"GENERATED by analysis/ribcage_fit.py from {placed.RESULT} and {MESH} (inputs sha256:{res['inputs'][7:]}). Do not edit; rerun.",
              "Shape: Visible Human Female CT, University of Denver, CC BY 4.0. Triangles: BodyParts3D, (c) The Database Center for Life Science, CC BY-SA 2.1 Japan.",
              "CAD workbench frame, mm: x anterior, y up, z right. Insert Mesh with units mm at the origin."]
    res["meshes"] = export_meshes(root, fitted, header)
    (root / OUT_PNG).parent.mkdir(parents=True, exist_ok=True)
    figure(root / OUT_PNG, fr_skin, fitted, shell, hull, planes)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", required=True, help="folder of the BodyParts3D v3.0 binary STL files")
    a = ap.parse_args(argv)
    res = run(ROOT, Path(a.source))
    out = ROOT / OUT_JSON
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    v = res["fits"]["wide"]["volumes"]["thorax"]
    print(f"wrote {OUT_JSON}: thorax inside the inner skin {v['inner_l']} l, cage enclosure {v['cage_enclosure_l']} l, frame t3 {v['frame_t3_l']} l, "
          f"cavity t3 {v['cavity_t3_l']} l (wide rule)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
