"""analysis/skeleton_refit.py (memo 172): the female skeleton inside the v4 body's inner skin, and Freyja's shoulder joint and upper arm read off it.

    python analysis/skeleton_refit.py --source DIR      # DIR: the female source set (data/skeleton/ATTRIBUTION.md), outside the repo

Method: tools/skeleton/girdle.py. The body is data/makehuman/freyja-body-v4.obj in the workbench frame, the inner skin tools/envelope/cover.py's regional
cover. Heights: the scan's T12/L1 and C7/T1 discs map to data/skeleton/tjc_audit.json's T12/L1 height and the workbench's CJC, as in the ribcage fit (memo
112c), both typed in skeleton_refit_inputs.yaml. After the fit any bone point still short of the cover is moved in by the least smooth push (tuck) and the push is recorded.

Elbow: the point of the upper arm's centre line (adr-0042 D1) level with the mesh's own elbow landmark; neither the sheet's length nor the ball enters it. The
humerus runs from the ball to it with one scale.

Writes data/skeleton/skeleton_refit.json (generated, no timestamps) and, gitignored, cad/workbench/mesh/skeleton/freyja-refit-<group>.obj and
freyja-refit-parts.npz, the same bones at full resolution (tools/skeleton/placed.py), which the ribcage, torso and spine analyses read.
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
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "analysis")]

from envelope import arms, cover, meshio, trial  # noqa: E402
from skeleton import fit, geometry as g, girdle, placed as placed_file, torso  # noqa: E402

BODY = "data/makehuman/freyja-body-v4.obj"
PARAMS = "cad/workbench/params.json"
AUDIT = "data/skeleton/tjc_audit.json"
ARM_IDS = "data/envelope/arm_bodies.json"
INPUTS = "data/skeleton/skeleton_refit_inputs.yaml"
OUT = "data/skeleton/skeleton_refit.json"
MESHES = "cad/workbench/mesh/skeleton"
DRIFT_MM = 2.0                                  # the anchors may drift this far from the repo's heights before the fit is due again: 0.7 % of the span between them
SOLE_MM = 9.96                                  # the body mesh's sole under its own origin (cad/workbench/README.md)
STATIONS = np.arange(1050.0, 1481.0, 10.0)
LOW_MM = 1040.0                                 # any height under the cage: it only carries the thorax's height scale below T12/L1
DECIMATE_MM = 2.0
CODE = ("analysis/skeleton_refit.py", "tools/skeleton/girdle.py", "tools/skeleton/fit.py", "tools/skeleton/geometry.py", "tools/envelope/cover.py", "tools/envelope/arms.py")
VARIANTS = {"scale 1.00": {"scale": 1.0}, "scale 1.10": {"scale": 1.10}, "rib gap 6 mm": {"gap": 6.0},
            "shoulder blade 10 deg lower": {"scap": -3.0}, "shoulder blade 10 deg higher": {"scap": 17.0}}


def body(root):
    V0, polys = meshio.read_obj(root / BODY)[:2]
    return np.c_[V0[:, 2] * 100, V0[:, 1] * 100 + SOLE_MM, -V0[:, 0] * 100], trial.triangulate(polys)


def to_mesh(p):
    """workbench (x forward, y up, z right) -> the envelope's mesh frame (x forward, y left, z up)."""
    return np.array([p[0], -p[2], p[1]])


def to_bench(p):
    return np.array([p[0], p[2], -p[1]])


def previous_joint(root) -> dict:
    """The shoulder joint and elbow the refit started from, mesh frame. Kept as typed inputs: the registration's own nodes follow this file's result."""
    d = yaml.safe_load((root / INPUTS).read_text(encoding="utf-8"))["previous_joint"]
    return {k: np.array(d[k], float) for k in ("sjc", "elbow")}


def anchors(root) -> dict:
    """The neck joint and the height of T12/L1 the fit hangs on, typed (INPUTS)."""
    return {k: v for k, v in yaml.safe_load((root / INPUTS).read_text(encoding="utf-8"))["anchors"].items() if k != "source" and k != "frame"}


def live_anchors(root) -> dict:
    """The same two as the repo has them now."""
    prm = {p["name"]: p["value"] for p in json.loads((root / PARAMS).read_text(encoding="utf-8"))["parameters"]}
    return {"cjc_mm": [prm[f"cjc_{a}"] for a in "xyz"], "t12_l1_height_mm": json.loads((root / AUDIT).read_text(encoding="utf-8"))["mean_t12_l1_height_mm"]}


def fit_values(root) -> dict:
    """What the fit reads beside the body: the anchors and the arm's vertex ids. The record's hash takes these ids, not their file's bytes, which also carry the shoulder."""
    return {**anchors(root), "vertex_ids": json.loads((root / ARM_IDS).read_text(encoding="utf-8"))["registration"]["vertex_ids"]}


def arm_line(root, ids):
    """The upper arm's centre line on this body, a property of the skin alone: (a point, its direction down the arm, the elbow, the wrist, the residuals), workbench frame.

    The line is adr-0042 D1's least-squares line through the section centroids, cut square to the previous shoulder-to-elbow axis (previous_joint), where the sections are the arm's own. The
    elbow is the point of it level with the mesh's elbow landmark (the Ruler chords' ends), the wrist D1's on the forearm from there."""
    inp = trial.load_inputs(root, root / BODY)
    V, prev = inp.V, previous_joint(root)
    a, e = prev["sjc"], prev["elbow"]
    L = float(np.linalg.norm(e - a))
    fr = arms.ArmFrame(a, e - a, 1.0)
    c = arms.centre_line(V, inp.F, fr, L)
    p, q = fr.inverse(np.array([[np.polyval(c["fx"], z), np.polyval(c["fy"], z), z] for z in (0.0, -L)]))
    t = (q - p) / np.linalg.norm(q - p)
    mark = 0.5 * (V[ids["upper_arm_chord_end"]] + V[ids["forearm_chord_start"]])
    chord = V[ids["forearm_chord_end"]]
    elb = p + t * float((mark - p) @ t)
    wrist = arms.d1_nodes(V, inp.F, a, mark, chord, {"upper_arm": float(np.linalg.norm(elb - a)), "forearm": float(np.linalg.norm(chord - mark))})["wrist"]
    return to_bench(p), to_bench(t), to_bench(elb), to_bench(wrist), c["residual_rms_mm"]


def off_line(ball, p, t):
    """The distance from the ball to the arm's centre line carried up past the shoulder, mm."""
    return float(np.linalg.norm(np.cross(ball - p, t)))


def humerus_map(v, ball0, ball, elb):
    """The scan's right humerus with its ball on `ball` and the middle of its lower end on `elb`, one scale."""
    e0 = v[v[:, 1] < v[:, 1].min() + 15.0].mean(0)
    s = np.linalg.norm(elb - ball) / np.linalg.norm(e0 - ball0)
    R = torso.rotation_between(e0 - ball0, elb - ball)
    return lambda p: ball + s * (p - ball0) @ R.T, float(s)


def r1(a):
    return [round(float(x), 1) for x in np.atleast_1d(a)]


def run(root: Path, source: Path) -> dict:
    src = {k: g.read_stl(source / f"{k}.stl") for k in fit.PARTS if (source / f"{k}.stl").exists()}
    skin_ct = src.pop("FMA7163")
    V, F = body(root)
    C = cover.of_mesh(root, V, F, recommended=True)           # never thinner than the depth in use, and Joe's settings (the pelvis) touch no bone fitted here: so they cannot move the shoulder joint
    live = fit_values(root)
    cjc, before = np.array(live["cjc_mm"], float), to_bench(previous_joint(root)["sjc"])
    d = fit.disc_centres(src)
    t12, c7 = float(d["t12_l1"][1]), float(d["c7_t1"][1])
    t12_f = float(live["t12_l1_height_mm"])
    scale = (cjc[1] - t12_f) / (c7 - t12)
    hmap = fit.HeightMap(bp=[t12 - (t12_f - LOW_MM) / scale, t12, c7], fr=[LOW_MM, t12_f, cjc[1]])
    cage = np.vstack([v for k, (v, _) in src.items() if fit.PARTS[k][1] in fit.FRAME])
    st = fit.stations((V, F), skin_ct, cage, hmap, STATIONS)
    warp = girdle.TorsoWarp(st, hmap, float(np.median([fit.body_centre(src[k][0])[2] for k in fit.SPINE_ORDER])), scale)
    placed = {k: warp(v) for k, (v, _) in src.items() if fit.PARTS[k][1] in fit.FRAME}

    sh = girdle.Shoulder({k: v for k, (v, _) in src.items()}, placed, (V, F), C)
    x, cost = sh.solve(scale)
    ball, radius = sh.ball(x)
    clav, scap, s = sh.maps(x)
    p0, t0, elb, wrist, line_res = arm_line(root, live["vertex_ids"])
    hum, s_hum = humerus_map(src[girdle.HUMERUS][0], sh.ball0, ball, elb)
    placed |= {girdle.CLAVICLE: clav(src[girdle.CLAVICLE][0]), girdle.SCAPULA: scap(src[girdle.SCAPULA][0]), girdle.HUMERUS: hum(src[girdle.HUMERUS][0])}
    bones = {}
    for k in sorted(placed):
        v, moved = girdle.tuck(placed[k], C.margin)
        placed[k] = v
        bones[k] = {"name": fit.PARTS[k][0], "least_margin_mm": round(float(C.margin(v).min()), 2), "tucked_mm": round(moved, 2)}
    for r, l in ((girdle.CLAVICLE, "FMA13323"), (girdle.SCAPULA, "FMA13396"), (girdle.HUMERUS, "FMA23131")):
        placed[l], src[l] = placed[r] * [1, 1, -1], (src[l][0], src[r][1][:, ::-1])
        bones[l] = {"name": fit.PARTS[l][0], "least_margin_mm": round(float(C.margin(placed[l]).min()), 2), "tucked_mm": bones[r]["tucked_mm"], "mirrored_from": r}

    sens = {}

    def variant(v):
        pose = dict(girdle.POSE, scapula_deg=(v.get("scap", girdle.POSE["scapula_deg"][0]), 0.0, 0.0))
        xv, _ = sh.solve(v.get("scale", scale), v.get("gap", girdle.RIB_GAP_MM), pose, starts=(tuple(x[:6]),))
        b = sh.ball(xv)[0]
        return {"ball_mm": r1(b), "ball_to_elbow_mm": round(float(np.linalg.norm(elb - b)), 1), "off_arm_middle_line_mm": round(off_line(b, p0, t0), 1), "scale": round(float(xv[6]), 3)}
    for name, v in VARIANTS.items():
        sens[name] = variant(v)
    discs = fit.disc_centres({k: (placed[k], None) for k in fit.SPINE_ORDER})
    sc, cage_v = placed[girdle.SCAPULA], np.vstack([v for k, v in placed.items() if fit.PARTS[k][1] == "ribs"])
    h = hashlib.sha256()
    h.update(json.dumps(live, sort_keys=True).encode())
    for rel in (BODY, INPUTS, cover.TABLE, cover.REGIONS, *CODE):
        h.update((root / rel).read_bytes())
    for k in sorted(set(src) | {"FMA7163"}):
        h.update((source / f"{k}.stl").read_bytes())
    res = {"schema": "skeleton-refit/1", "generated_by": "analysis/skeleton_refit.py", "inputs": f"sha256:{h.hexdigest()[:12]}",
           "source": "Visible Human Female CT bones on BodyParts3D triangles (data/skeleton/ATTRIBUTION.md)", "body": BODY,
           "frame": "CAD workbench, mm: x forward, y up, z right",
           "height_map": {"scan_mm": [round(t12, 2), round(c7, 2)], "freyja_mm": [round(t12_f, 2), round(cjc[1], 2)], "scale": round(scale, 4)},
           "torso": {"notes": {k: round(v, 3) for k, v in warp.notes.items()}, "cage_half_width_mm": round(float(np.abs(cage_v[:, 2]).max()), 1),
                     "c7_t1_disc_mm": r1(discs["c7_t1"]), "t12_l1_disc_mm": r1(discs["t12_l1"]),
                     "cjc_minus_c7_t1_disc_mm": r1(cjc - discs["c7_t1"])},
           "shoulder_fit": {"clavicle_turn_deg": r1(np.degrees(x[:3])), "scapula_turn_deg": r1(np.degrees(x[3:6])), "scale": round(float(s), 3), "cost": round(cost, 2),
                            "rib_gap_mm": {"scapula": round(float(sh.rib_gap(sc).min()), 1), "clavicle": round(float(sh.rib_tree.query(placed[girdle.CLAVICLE])[0].min()), 1)},
                            "acromion_half_breadth_mm": round(float(sc[sc[:, 1] > ball[1]][:, 2].max()), 1)},
           "shoulder_joint": {"ball_mm": r1(ball), "ball_radius_mm": round(radius, 1), "today_mm": r1(before), "ball_minus_today_mm": r1(ball - before),
                              "off_arm_middle_line_mm": round(off_line(ball, p0, t0), 1), "today_off_arm_middle_line_mm": round(off_line(before, p0, t0), 1),
                              "arm_line_residual_rms_mm": r1(line_res)},
           "upper_arm": {"elbow_mm": r1(elb), "wrist_mm": r1(wrist), "ball_to_elbow_mm": round(float(np.linalg.norm(elb - ball)), 1), "today_to_elbow_mm": round(float(np.linalg.norm(elb - before)), 1), "humerus_scale": round(s_hum, 3),
                         "forearm_mm": round(float(np.linalg.norm(wrist - elb)), 1)},
           "sensitivity": sens, "largest_shift_in_sensitivity_mm": r1(np.max([np.abs(np.array(v["ball_mm"]) - ball) for v in sens.values()], axis=0)), "bones": bones}
    out = root / MESHES
    out.mkdir(parents=True, exist_ok=True)
    head = [f"GENERATED by analysis/skeleton_refit.py ({res['inputs']}). Do not edit; rerun.",
            "Shape: Visible Human Female CT, University of Denver, CC BY 4.0. Triangles: BodyParts3D, (c) The Database Center for Life Science, CC BY-SA 2.1 Japan.",
            "CAD workbench frame, mm: x anterior, y up, z right. Insert Mesh with units mm at the origin."]
    placed_file.save(root, res["inputs"], {k: (placed[k], src[k][1]) for k in sorted(placed)})
    for gr in ("ribs", "cartilage", "sternum", "spine", "girdle", "arm"):
        items = [(fit.PARTS[k][0].replace(" ", "_"), *g.decimate(placed[k], src[k][1], DECIMATE_MM)) for k in sorted(placed) if fit.PARTS[k][1] == gr]
        g.write_obj(out / f"freyja-refit-{gr}.obj", items, head + [f"group: {gr}; {len(items)} parts"])
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", required=True, help="folder of the female source STLs")
    res = run(ROOT, Path(ap.parse_args(argv).source))
    (ROOT / OUT).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: res[k] for k in ("height_map", "torso", "shoulder_fit", "shoulder_joint", "upper_arm", "sensitivity", "largest_shift_in_sensitivity_mm")}, indent=0))
    print("tucked", {b["name"]: b["tucked_mm"] for b in res["bones"].values() if b["tucked_mm"] > 0})
    return 0


if __name__ == "__main__":
    sys.exit(main())
