"""analysis/tjc_audit.py (memo 112b, Joe's ask of 2026-12-12): is the model's TJC at Freyja's T12/L1, as memo 108's ribcage fit assumed?

Memo 108 mapped the source skeleton's heights through three pairs: femoral head to the HJC, T12/L1 to the TJC, C7/T1 to the CJC. So the fitted
T12/L1 sits at the TJC's height by construction, and seeing the TJC on the fitted T12/L1 in CAD confirms nothing. This audit estimates T12/L1's
height three ways that do not use the TJC, then refits the ribcage with T12/L1 there and reports what moves. It writes no meshes and changes no
fit: the refits are sensitivities.

  rib 10:     her ANSUR II tenth-rib height (the lowest point of the 10th rib, the landmark the model's back TJC estimate uses) plus the source's
              own rise from its 10th rib's lowest point to its T12/L1 disc, scaled by the trunk's LJC-to-CJC ratio.
  proportion: T12/L1 at the source's fraction of the way from L5/S1 to C7/T1, between her LJC and CJC.
  lumbar:     her LJC plus a lumbar column of the women's mean length (Hay 2015, 179 mm) at the lean of the LJC-to-T12/L1 chord in the
              memo 108 anchoring (its own first refit, so the audit reads no fit output and the ribcage fit can read the audit).

Memo 112c: Joe chose to re-anchor (2026-12-12), so analysis/ribcage_fit.py now maps T12/L1 to this audit's mean; the 'memo 108' refit
here stays as the before row.

Writes data/skeleton/tjc_audit.json (generated, banner keys, no timestamps) and data/skeleton/tjc_audit.png.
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

import ribcage_fit as rf  # noqa: E402
import torso_skeleton_fit as tf  # noqa: E402
from skeleton import fit, geometry as g, torso  # noqa: E402

TRUNK_JOINTS = "data/envelope/trunk_joints.json"
OUT_JSON = "data/skeleton/tjc_audit.json"
OUT_PNG = "data/skeleton/tjc_audit.png"
RIB10 = {"r": "FMA8445", "l": "FMA8472"}


def inputs_hash(root: Path, source: Path) -> str:
    h = hashlib.sha256()
    for rel in (rf.MESH, rf.PARAMS, rf.THORAX, TRUNK_JOINTS, "tools/skeleton/fit.py", "tools/skeleton/geometry.py",
                "tools/skeleton/torso.py", "analysis/ribcage_fit.py", "analysis/tjc_audit.py"):
        h.update((root / rel).read_bytes())
    for k in sorted(set(fit.PARTS) | {torso.L5_S1_DISC} | set(torso.LUMBAR_ORDER)):
        h.update((source / f"{k}.stl").read_bytes())
    return h.hexdigest()[:12]


def refit(src, skin_bp, fr_skin, prm, t12_y, shell, planes):
    """Memo 108's wide fit with T12/L1 mapped to t12_y instead of the TJC's height."""
    d = fit.disc_centres(src)
    fem = fit.head_centre(src["FMA24474"][0])[0]
    hmap = fit.HeightMap(bp=[float(fem[1]), float(d["t12_l1"][1]), float(d["c7_t1"][1])], fr=[prm["hjc_y"], float(t12_y), prm["cjc_y"]])
    cage_src = np.vstack([v for k, (v, _) in src.items() if fit.PARTS[k][1] in fit.FRAME])
    st = fit.stations(fr_skin, skin_bp, cage_src, hmap, rf.STATIONS)
    czb = float(np.median([fit.body_centre(src[k][0])[2] for k in fit.SPINE_ORDER]))
    warp = fit.SliceWarp(st, hmap, czb, lateral="wide")
    fitted = {k: (warp(v), f) for k, (v, f) in src.items()}
    vols, _, _ = rf.volumes(fitted, shell, planes)
    frame_pts = np.vstack([v for k, (v, _) in fitted.items() if fit.PARTS[k][1] in fit.FRAME])
    depth = fit.soft_tissue(fr_skin, frame_pts, np.arange(1110.0, 1421.0, 20.0))
    by_angle = {}
    for (_, a), x in depth.items():
        by_angle.setdefault(a, []).append(x)
    dd = fit.disc_centres(fitted)
    tjc = np.array([prm["tjc_x"], prm["tjc_y"], 0.0])
    rib10 = {s: float(fitted[k][0][:, 1].min()) for s, k in RIB10.items()}
    ljc = np.array([prm["ljc_x"], prm["ljc_y"], 0.0])
    keys = ("inner_t5_l", "cage_enclosure_l", "frame_t0_l", "cavity_t0_l", "frame_t3_l", "cavity_t3_l", "frame_t0_outside_shell_l")
    return {
        "t12_l1_mm": [round(float(x), 1) for x in dd["t12_l1"]],
        "c7_t1_mm": [round(float(x), 1) for x in dd["c7_t1"]],
        "tjc_minus_t12_l1_mm": [round(float(x), 1) for x in tjc - dd["t12_l1"]],
        "tjc_lumbar_levels_below_t12_l1": round(float((dd["t12_l1"][1] - tjc[1]) / ((dd["t12_l1"][1] - prm["ljc_y"]) / 5.0)), 2),
        "rib10_lowest_mm": {s: round(v, 1) for s, v in rib10.items()},
        "lumbar_chord_ljc_to_t12_l1_mm": round(float(np.linalg.norm(dd["t12_l1"] - ljc)), 1),
        "thorax": {k: vols["thorax"][k] for k in keys},
        "abdomen": {k: vols["abdomen"][k] for k in ("inner_t5_l", "ribs_t0_l", "cartilage_t0_l", "frame_t0_outside_shell_l")},
        "skin_to_bone_mm": {str(a): {"min": round(float(np.nanmin(x)), 1), "median": round(float(np.nanmedian(x)), 1)} for a, x in sorted(by_angle.items())},
    }, fitted


def figure(path, fr_skin, fits, prm):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, len(fits), figsize=(5.2 * len(fits), 8.5))
    V = fr_skin[0]
    sk = V[np.abs(V[:, 2]) < 10]
    col = {"ribs": "0.25", "cartilage": "0.55", "sternum": "tab:red", "spine": "tab:blue"}
    for a, (name, fitted) in zip(np.atleast_1d(ax), fits.items()):
        a.plot(sk[:, 0], sk[:, 1], ".", ms=1.2, c="0.75")
        for k, (v, _) in fitted.items():
            gr = fit.PARTS[k][1]
            if gr in col:
                a.plot(v[::10, 0], v[::10, 1], ",", c=col[gr])
        d = fit.disc_centres(fitted)
        a.plot(*d["t12_l1"][:2], "o", c="tab:green", ms=7, label="fitted T12/L1")
        a.plot(prm["tjc_x"], prm["tjc_y"], "x", c="tab:orange", ms=10, mew=2, label="model TJC")
        a.plot(prm["ljc_x"], prm["ljc_y"], "x", c="tab:purple", ms=10, mew=2, label="model LJC")
        a.axhline(prm["tjc_y"], c="tab:orange", lw=0.5)
        a.set_xlim(-130, 190)
        a.set_ylim(940, 1480)
        a.set_aspect("equal")
        a.set_title(name, fontsize=9)
        a.legend(fontsize=7, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=70)
    plt.close(fig)


def run(root: Path, source: Path) -> dict:
    parts, prm, th = rf.load(root, source)
    skin_bp = parts.pop("FMA7163")
    fr_skin = g.read_obj(root / rf.MESH)
    src = dict(parts)
    v5, f5 = g.read_stl(source / f"{torso.L5_S1_DISC}.stl")
    l5s1 = tf.mesh_centroid(g.bp3d_to_isb(v5), f5)
    d = fit.disc_centres(src)
    rib10_src = {s: float(src[k][0][:, 1].min()) for s, k in RIB10.items()}
    rise = float(d["t12_l1"][1] - np.mean(list(rib10_src.values())))
    lumbar_y = {lab: round(float(fit.body_centre(g.bp3d_to_isb(g.read_stl(source / f"{k}.stl")[0]))[1]), 1)
                for lab, k in zip(torso.LUMBAR_LABELS, torso.LUMBAR_ORDER)}
    trunk_scale = (prm["cjc_y"] - prm["ljc_y"]) / (d["c7_t1"][1] - l5s1[1])
    tj = json.loads((root / TRUNK_JOINTS).read_text())
    tenth = tj["inputs_used"]["landmark_heights_mesh_mm"]["tenth_rib"]
    tenth_sd = tj["inputs_used"]["landmark_height_sd_mm"]["tenth_rib"]
    nodes = th["mesh_nodes_mm"]
    planes = {"abdomen": (nodes["tjc"] - prm["abdomen_len"], nodes["tjc"]), "thorax": (nodes["tjc"], nodes["cjc"])}
    _, shell = rf.body_masks(fr_skin, planes, th["axilla_mesh_mm"], th["shoulder_plane_lateral_mm"])
    base_name = "memo 108 (T12/L1 at the TJC)"
    base, base_fitted = refit(src, skin_bp, fr_skin, prm, prm["tjc_y"], shell, planes)
    t12_base = np.array(base["t12_l1_mm"])
    lean = float(np.degrees(np.arctan2(t12_base[0] - prm["ljc_x"], t12_base[1] - prm["ljc_y"])))
    hay = tf.HAY2015_LUMBAR_MM
    est = {
        "rib10": torso.t12_l1_from_rib10(tenth, rise, trunk_scale),
        "proportion": torso.t12_l1_from_proportion(prm["ljc_y"], prm["cjc_y"], float(l5s1[1]), float(d["t12_l1"][1]), float(d["c7_t1"][1])),
        "lumbar": torso.t12_l1_from_lumbar_length(prm["ljc_y"], hay["mean"], lean),
    }
    sd = {"rib10": tenth_sd, "lumbar": hay["sd"] * np.cos(np.radians(lean))}
    mean = float(np.mean(list(est.values())))

    variants = {base_name: prm["tjc_y"], "lowest estimate": min(est.values()), "mean of the three": round(mean, 1),   # the value written, which analysis/ribcage_fit.py reads
                "highest estimate": max(est.values())}
    out, figs = {}, {}
    for name, y in variants.items():
        out[name], fitted = (base, base_fitted) if name == base_name else refit(src, skin_bp, fr_skin, prm, y, shell, planes)
        out[name]["t12_l1_height_set_mm"] = round(float(y), 1)
        if name in ("memo 108 (T12/L1 at the TJC)", "mean of the three"):
            figs[f"{name}: T12/L1 at {y:.0f} mm"] = fitted
    base = out["memo 108 (T12/L1 at the TJC)"]
    for name, r in out.items():
        r["thorax_change_from_memo108_l"] = {k: round(r["thorax"][k] - base["thorax"][k], 4) for k in r["thorax"]}

    res = {"schema": "tjc-audit/1", "generated_by": "analysis/tjc_audit.py", "inputs": f"sha256:{inputs_hash(root, source)}",
           "frame": "CAD workbench, ISB mm: x anterior, y up, z right, the mesh posture",
           "model_tjc_mm": [round(prm["tjc_x"], 1), round(prm["tjc_y"], 1), 0.0],
           "model_tjc_basis": {"method": tj["tjc_estimates"]["method"],
                               "weight_on_neck_estimate_z": tj["tjc_estimates"]["combination"]["z"]["weight_on_neck_estimate"],
                               "ansur_tenth_rib_height_mm": round(tenth, 2), "ansur_tenth_rib_sd_mm": round(tenth_sd, 2)},
           "source": {"t12_l1_mm": [round(float(x), 1) for x in d["t12_l1"]], "rib10_lowest_mm": {s: round(v, 1) for s, v in rib10_src.items()},
                      "rise_rib10_to_t12_l1_mm": round(rise, 1), "l5_s1_mm": [round(float(x), 1) for x in l5s1],
                      "lumbar_body_centres_y_mm": lumbar_y},
           "estimates_t12_l1_height_mm": {k: round(v, 1) for k, v in est.items()},
           "estimates_sd_mm": {k: round(float(v), 1) for k, v in sd.items()},
           "estimates_above_tjc_mm": {k: round(v - prm["tjc_y"], 1) for k, v in est.items()},
           "mean_t12_l1_height_mm": round(mean, 1), "mean_above_tjc_mm": round(mean - prm["tjc_y"], 1),
           "constants": {"trunk_scale": round(float(trunk_scale), 4), "lumbar_lean_deg": round(lean, 2), "hay2015_lumbar_mm": hay},
           "refits": out}
    rf_png = root / OUT_PNG
    rf_png.parent.mkdir(parents=True, exist_ok=True)
    figure(rf_png, fr_skin, figs, prm)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", required=True, help="folder of the BodyParts3D v3.0 binary STL files")
    a = ap.parse_args(argv)
    res = run(ROOT, Path(a.source))
    (ROOT / OUT_JSON).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT_JSON}: T12/L1 estimates {res['estimates_t12_l1_height_mm']} (TJC {res['model_tjc_mm'][1]}), mean {res['mean_above_tjc_mm']} mm above")
    return 0


if __name__ == "__main__":
    sys.exit(main())
