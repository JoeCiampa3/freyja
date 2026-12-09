"""dg-001-hip-arch: export the gait trials the hip map needs (adr-0009 D1: every hinge of the joint sampled at the same instants).

The gait record keeps only per-hinge stride-peak statistics (adr-0009 Consequences). This script reruns method A_filtered of one gait spec
through the repo's own pipeline (`sim/scripts/gait.py`, `run_stride` with `keep_torque`) and keeps, per subject-stride and per frame, the
angle, speed and torque of the leg and lumbosacral hinges, the dataset's own moment per kg of the subject where the mapping has one, the
stance flags and the pelvis orientation. It changes nothing in `sim/`; it needs the processed Camargo arrays
(`data/camargo2021/processed/`, gitignored), so it runs where they are (Joe's PC).

    python experiments/dg-001-hip-arch/package/export_trials.py --spec walk_treadmill [--workers N] [--cap N] [--out DIR] [--processed DIR] [--tag T]

Output, under experiments/dg-001-hip-arch/package/data/ by default:
    trials_<spec>.npy    float32, (strides, 100 frames, channels)
    trials_<spec>.json   the channel names, the stride table and the hashes of what it was made from (no timestamp, no absolute path)

Data: Camargo, Ramanathan, Flanagan & Young (2021), J. Biomech. 119:110320, Mendeley Data v2, CC BY 4.0. Processed; not endorsed by the authors.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "analysis"))
sys.path.insert(0, str(REPO / "sim" / "scripts"))

JOINTS = ("hip_fe_right", "hip_aa_right", "hip_ier_right", "hip_fe_left", "hip_aa_left", "hip_ier_left",
          "knee_right", "knee_left", "ankle_pdflex_right", "ankle_pdflex_left", "ankle_ie_right", "ankle_ie_left",
          "lsj_fe", "lsj_lat", "lsj_ax")
METHOD = "A_filtered"
QUANTITIES = ("q_rad", "qd_rad_s", "tau_nm", "tau_dataset_nm_per_kg")
EXTRA = ("stance_right", "stance_left", "pelvis_qw", "pelvis_qx", "pelvis_qy", "pelvis_qz")
CR_JOINTS = ("lsj_fe", "lsj_lat", "lsj_ax")  # the hinges whose rows depend on the trunk mode; exported a second time under counter_rotate


def channels() -> list:
    return [f"{j}.{k}" for j in JOINTS for k in QUANTITIES] + list(EXTRA)


def cr_channels() -> list:
    return [f"{j}.{k}" for j in CR_JOINTS for k in QUANTITIES[:3]]


def export_stride(task: dict) -> dict:
    """One subject-stride: gait.run_stride's own A_filtered torques, with the hinge angles and speeds of the same cycle (rebuilt exactly as
    run_stride builds it for method A: the toe welded) and the dataset's moment. Returns plain arrays."""
    import gait
    import gaitloads
    import retarget
    out = gait.run_stride(dict(task, keep_torque=True))
    c = gait._ctx(task["model_path"], task.get("stand_pose", "design"))
    z = gait._subject_arrays(task["processed"], task["subject"])
    sp, i = task["speed"], task["index"]
    ik, idm, fp = z[f"{sp}_ik"][i], z[f"{sp}_id"][i], z[f"{sp}_fp"][i]
    T = float(z[f"{sp}_duration_s"][i])
    sub = task["subject_info"]
    ratio = retarget.leg_length_ratio(c.model, sub["height_m"])
    hip = sub.get("hip_in_pelvis_os_m")
    ref = task["root_reference"] if hip is not None else "pelvis_origin"
    stance = fp[:, :, 6] >= gaitloads.STANCE_FLAG
    cyc = retarget.Cycle(c.model, c.mapping, c.stand, ik, T, ratio, cutoff_hz=task["cutoff_hz"], pitch_offset_deg=task["pitch_offset_deg"],
                         root_rule=task["root_rule"], hip_in_pelvis_os=hip, root_ref=ref, pitch_mean=task["pitch_mean"], trunk=task["trunk"],
                         pelvis_frame_offset_deg=gait.frame_offset_deg(task.get("pelvis_frame_offset", "none"), sub), toe="welded", stance=stance)
    q, qd, _ = cyc.grid()
    nf = gait.N_FRAMES
    joints = task["export_joints"]
    full = joints == list(JOINTS)
    cols = []
    for j in joints:
        qa, da = c.hinge[j]
        cols += [q[:nf, qa], qd[:nf, da], np.asarray(out["torque"][METHOD][j], float)]
        if full:
            spec_j = c.mapping["joints"].get(j)
            cols.append(spec_j["sign"] * idm[:nf, gait.ic.ID_CHANNELS.index(spec_j["dataset"] + "_moment")] / sub["mass_kg"]
                        if spec_j else np.full(nf, np.nan))
    if full:
        cols += [stance[0, :nf].astype(float), stance[1, :nf].astype(float)] + [q[:nf, 3 + k] for k in range(4)]
    return {"subject": task["subject"], "speed": sp, "index": int(i), "duration_s": T, "leg_length_ratio": float(ratio),
            "subject_mass_kg": float(sub["mass_kg"]), "subject_height_m": float(sub["height_m"]),
            "data": np.stack(cols, axis=1).astype(np.float32)}


def _run(tasks, workers):
    if workers <= 1 or len(tasks) < 8:
        return [export_stride(t) for t in tasks]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(export_stride, tasks, chunksize=4))


def _sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def whatif_model(hjc_x_mm: float, out_dir: Path) -> Path:
    """A copy of the generated model with the hip joint centres moved to `hjc_x_mm` ahead of the pelvis origin (the thigh bodies' pos x), for a
    sensitivity run only (record 0047 moves it from 56.94 to 43.47 mm; the sheet and the tracked model are not touched). The model has no file
    references, so the copy can live anywhere; it is written under `out_dir` and is not an output."""
    import re
    import gait
    text = Path(gait.simrun.MODEL_FILE).read_text(encoding="utf-8")
    pat = re.compile(r'(<body name="thigh_(?:right|left)" pos=")([-0-9.eE]+)( )')
    new, n = pat.subn(lambda m: f"{m.group(1)}{hjc_x_mm / 1000.0:.13g}{m.group(3)}", text)
    if n != 2:
        raise SystemExit(f"whatif_model: expected the two thigh bodies, replaced {n}")
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / "_whatif_model.xml"
    p.write_text(new, encoding="utf-8", newline="\n")
    return p


def build(spec_name: str, workers: int = 1, cap=None, processed=None, model_path=None) -> tuple:
    import gait
    import runrecord
    spec = gait.load_spec(spec_name)
    processed = Path(processed or REPO / spec["dataset"]["processed"])
    manifest_path = REPO / spec["dataset"]["manifest"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    model_path = Path(model_path or gait.simrun.MODEL_FILE)

    def tasks(trunk, joints):
        ts = gait._tasks(spec, manifest, model_path, processed, [METHOD], float(spec["smoothing"]["cutoff_hz"]),
                         float(spec["pelvis_pitch_offset_deg"]), cap if cap is not None else spec.get("stride_cap_per_subject"),
                         False, False, False, trunk=trunk)
        return [dict(t, export_joints=list(joints)) for t in ts]

    rows = _run(tasks("rigid", JOINTS), workers)
    cr = _run(tasks("counter_rotate", CR_JOINTS), workers)
    assert [(r["subject"], r["speed"], r["index"]) for r in rows] == [(r["subject"], r["speed"], r["index"]) for r in cr]
    c = gait._ctx(str(model_path), gait.check_stand_pose(spec))
    arr = np.stack([r["data"] for r in rows])
    arr_cr = np.stack([r["data"] for r in cr])
    meta = {
        "schema": "dg-001-trials/1",
        "generated_by": "experiments/dg-001-hip-arch/package/export_trials.py",
        "attribution": gait.ATTRIBUTION,
        "spec": spec_name, "spec_sha256": gait._sha(spec), "method": METHOD, "stride_cap_per_subject": cap,
        "model_sha256": _sha_file(model_path), "snapshot_sha256": _sha_file(Path(gait.simrun.SNAPSHOT_FILE)),
        "dataset_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "git_commit": runrecord.git_state(REPO)["git_commit"],
        "retarget_version": gait.retarget.VERSION, "dynamics_version": gait.dynamics.VERSION, "gait_version": gait.VERSION,
        "env": runrecord.env_versions(),
        "freyja_mass_kg": c.mass, "frames": int(arr.shape[1]), "dtype": "float32",
        "trunk_mode": "rigid", "channels": channels(),
        "counter_rotate": {"file_suffix": "_cr", "channels": cr_channels(),
                           "note": "the lumbosacral hinges under trunk mode counter_rotate, same stride order"},
        "units": {"q_rad": "rad", "qd_rad_s": "rad/s", "tau_nm": "N m about the model hinge, method A_filtered, on Freyja",
                  "tau_dataset_nm_per_kg": "the dataset's own inverse-dynamics moment per kg of the subject, sign-mapped to the model hinge; NaN where the mapping has none",
                  "stance": "1 while the foot is in contact (the dataset's force plate)", "pelvis_q": "the root free joint's quaternion (w, x, y, z)"},
        "strides": [{k: r[k] for k in ("subject", "speed", "index", "duration_s", "leg_length_ratio", "subject_mass_kg", "subject_height_m")} for r in rows],
    }
    return arr, arr_cr, meta


def write(arr, arr_cr, meta, out_dir: Path) -> list:
    out_dir.mkdir(parents=True, exist_ok=True)
    name = meta["spec"] + meta.get("tag", "")
    paths = [out_dir / f"trials_{name}.npy", out_dir / f"trials_{name}_cr.npy", out_dir / f"trials_{name}.json"]
    np.save(paths[0], arr)
    np.save(paths[1], arr_cr)
    meta = dict(meta, npy_sha256=hashlib.sha256(paths[0].read_bytes()).hexdigest(), cr_npy_sha256=hashlib.sha256(paths[1].read_bytes()).hexdigest(),
                shape=list(arr.shape), cr_shape=list(arr_cr.shape))
    with open(paths[2], "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(meta, indent=1, sort_keys=True) + "\n")
    return paths


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", default="walk_treadmill")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--cap", type=int, default=None, help="first N strides per subject and speed (a smoke run); default: the spec's")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "data"))
    ap.add_argument("--processed", default=None, help="the processed Camargo arrays, when they are not under this checkout (a worktree)")
    ap.add_argument("--tag", default="", help="appended to the output file names (a capped run that must not overwrite the full one)")
    ap.add_argument("--hjc-x-mm", type=float, default=None, help="a what-if: the hip joint centre this far ahead of the pelvis origin (record 0047: 43.47)")
    ns = ap.parse_args(argv)
    model_path = None
    if ns.hjc_x_mm is not None:
        import tempfile
        model_path = whatif_model(ns.hjc_x_mm, Path(tempfile.mkdtemp(prefix="dg001-")))
    arr, arr_cr, meta = build(ns.spec, workers=ns.workers, cap=ns.cap, processed=ns.processed, model_path=model_path)
    meta["tag"] = ns.tag
    meta["whatif_hjc_x_mm"] = ns.hjc_x_mm
    paths = write(arr, arr_cr, meta, Path(ns.out))
    by = {}
    for s in meta["strides"]:
        by[s["speed"]] = by.get(s["speed"], 0) + 1
    print(f"export_trials: {ns.spec}: {arr.shape[0]} strides {by}, {arr.shape[1]} frames, {arr.shape[2]} channels; "
          + ", ".join(f"{p.name} {p.stat().st_size / 1e6:.1f} MB" for p in paths))
    # self-check against the tracked record: the per-stride peak |torque| statistics the envelope prints
    ch = meta["channels"]
    for j in ("hip_fe_right", "hip_aa_right", "hip_ier_right", "knee_right"):
        k = ch.index(f"{j}.tau_nm")
        for sp in sorted(by):
            sel = np.array([s["speed"] == sp for s in meta["strides"]])
            pk = np.abs(arr[sel][:, :, k]).max(axis=1)
            print(f"  {j} {sp} m/s: peak |tau| p95 {np.percentile(pk, 95):.1f} max {pk.max():.1f} N m over {int(sel.sum())} strides")
    return 0


if __name__ == "__main__":
    sys.exit(main())
