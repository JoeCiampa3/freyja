"""dg-003-trunk: export the pelvis (root) motion of every gait stride, so the trunk's loads can be recomputed for any trunk mode in the cloud.

The lumbosacral, thoracolumbar and cervicothoracic torques depend only on the root's motion and the trunk's own joint motion (the foot Jacobians have
no columns above the pelvis; `sim/runs/ENVELOPE.md`). The gait record keeps stride-peak statistics only, and the processed Camargo arrays
(`data/camargo2021/processed/`, gitignored) are on Joe's PC. This script rebuilds each stride's cycle exactly as `sim/scripts/gait.py` builds it for
method A (the toe welded, trunk mode rigid) and keeps, per frame, the root free joint's position, velocity and acceleration and the pipeline's own
A_filtered torque on the five trunk hinges it reports, plus each stride's whole qpos at frame 0 (the trunk and arm hinges are constant in the rigid
mode). It changes nothing in `sim/`. The task construction follows `experiments/dg-001-hip-arch/package/export_trials.py` (the hip goal's exporter,
commit 6b4215d), which ran on the PC.

    python experiments/dg-003-trunk/package/export_root.py --spec walk_treadmill [--workers N] [--cap N] [--out DIR] [--processed DIR] [--tag T]

Output, under experiments/dg-003-trunk/package/data/ by default:
    root_<spec>.npy     float32, (strides, 100 frames, 24 channels)
    root_<spec>_q0.npy  float64, (strides, nq): qpos at frame 0
    root_<spec>.json    the channel names, the stride table and the hashes of what it was made from (no timestamp, no absolute path)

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

METHOD = "A_filtered"
TRUNK_HINGES = ("lsj_fe", "lsj_lat", "lsj_ax", "tj_fe", "cj_fe")   # the trunk hinges the gait record reports
ROOT = ([f"root_pos_{a}" for a in "xyz"] + [f"root_quat_{a}" for a in "wxyz"] + [f"root_qvel_{i}" for i in range(6)]
        + [f"root_qacc_{i}" for i in range(6)])


def channels() -> list:
    return ROOT + [f"{j}.tau_nm" for j in TRUNK_HINGES]


def export_stride(task: dict) -> dict:
    """One subject-stride: the root state on the 100-frame grid of the cycle `gait.run_stride` builds for method A, and its trunk torques."""
    import gait
    import gaitloads
    import retarget
    out = gait.run_stride(dict(task, keep_torque=True))
    c = gait._ctx(task["model_path"], task.get("stand_pose", "design"))
    z = gait._subject_arrays(task["processed"], task["subject"])
    sp, i = task["speed"], task["index"]
    ik, fp = z[f"{sp}_ik"][i], z[f"{sp}_fp"][i]
    T = float(z[f"{sp}_duration_s"][i])
    sub = task["subject_info"]
    ratio = retarget.leg_length_ratio(c.model, sub["height_m"])
    hip = sub.get("hip_in_pelvis_os_m")
    ref = task["root_reference"] if hip is not None else "pelvis_origin"
    stance = fp[:, :, 6] >= gaitloads.STANCE_FLAG
    cyc = retarget.Cycle(c.model, c.mapping, c.stand, ik, T, ratio, cutoff_hz=task["cutoff_hz"], pitch_offset_deg=task["pitch_offset_deg"],
                         root_rule=task["root_rule"], hip_in_pelvis_os=hip, root_ref=ref, pitch_mean=task["pitch_mean"], trunk=task["trunk"],
                         pelvis_frame_offset_deg=gait.frame_offset_deg(task.get("pelvis_frame_offset", "none"), sub), toe="welded", stance=stance)
    q, qd, qdd = cyc.grid()
    nf = gait.N_FRAMES
    cols = [q[:nf, k] for k in range(7)] + [qd[:nf, k] for k in range(6)] + [qdd[:nf, k] for k in range(6)]
    cols += [np.asarray(out["torque"][METHOD][j], float)[:nf] for j in TRUNK_HINGES]
    return {"subject": task["subject"], "speed": sp, "index": int(i), "duration_s": T, "leg_length_ratio": float(ratio),
            "subject_mass_kg": float(sub["mass_kg"]), "subject_height_m": float(sub["height_m"]),
            "data": np.stack(cols, axis=1).astype(np.float32), "q0": np.asarray(q[0], float)}


def _run(tasks, workers):
    if workers <= 1 or len(tasks) < 8:
        return [export_stride(t) for t in tasks]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(export_stride, tasks, chunksize=4))


def _sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def build(spec_name: str, workers: int = 1, cap=None, processed=None, model_path=None) -> tuple:
    import gait
    import mujoco
    import runrecord
    spec = gait.load_spec(spec_name)
    processed = Path(processed or REPO / spec["dataset"]["processed"])
    manifest_path = REPO / spec["dataset"]["manifest"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    model_path = Path(model_path or gait.simrun.MODEL_FILE)
    tasks = gait._tasks(spec, manifest, model_path, processed, [METHOD], float(spec["smoothing"]["cutoff_hz"]),
                        float(spec["pelvis_pitch_offset_deg"]), cap if cap is not None else spec.get("stride_cap_per_subject"),
                        False, False, False, trunk="rigid")
    rows = _run(tasks, workers)
    c = gait._ctx(str(model_path), gait.check_stand_pose(spec))
    m = c.model
    arr = np.stack([r["data"] for r in rows])
    q0 = np.stack([r["q0"] for r in rows])
    joints = [{"name": mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j), "qposadr": int(m.jnt_qposadr[j]), "dofadr": int(m.jnt_dofadr[j])}
              for j in range(m.njnt)]
    meta = {
        "schema": "dg-003-root/1",
        "generated_by": "experiments/dg-003-trunk/package/export_root.py",
        "attribution": gait.ATTRIBUTION,
        "spec": spec_name, "spec_sha256": gait._sha(spec), "method": METHOD, "stride_cap_per_subject": cap,
        "model_sha256": _sha_file(model_path), "snapshot_sha256": _sha_file(Path(gait.simrun.SNAPSHOT_FILE)),
        "dataset_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "git_commit": runrecord.git_state(REPO)["git_commit"],
        "retarget_version": gait.retarget.VERSION, "dynamics_version": gait.dynamics.VERSION, "gait_version": gait.VERSION,
        "env": runrecord.env_versions(),
        "freyja_mass_kg": c.mass, "frames": int(arr.shape[1]), "dtype": "float32", "trunk_mode": "rigid",
        "stand_pose": gait.check_stand_pose(spec), "stand_qpos": [float(x) for x in c.stand],
        "channels": channels(), "joints": joints,
        "units": {"root_pos": "m, world", "root_quat": "w, x, y, z", "root_qvel": "MuJoCo free-joint qvel (linear m/s world, angular rad/s body)",
                  "root_qacc": "MuJoCo free-joint qacc", "tau_nm": "N m about the model hinge, method A_filtered, trunk mode rigid, on Freyja"},
        "strides": [{k: r[k] for k in ("subject", "speed", "index", "duration_s", "leg_length_ratio", "subject_mass_kg", "subject_height_m")} for r in rows],
    }
    return arr, q0, meta


def write(arr, q0, meta, out_dir: Path) -> list:
    out_dir.mkdir(parents=True, exist_ok=True)
    name = meta["spec"] + meta.get("tag", "")
    paths = [out_dir / f"root_{name}.npy", out_dir / f"root_{name}_q0.npy", out_dir / f"root_{name}.json"]
    np.save(paths[0], arr)
    np.save(paths[1], q0)
    meta = dict(meta, npy_sha256=hashlib.sha256(paths[0].read_bytes()).hexdigest(), q0_npy_sha256=hashlib.sha256(paths[1].read_bytes()).hexdigest(),
                shape=list(arr.shape), q0_shape=list(q0.shape))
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
    ap.add_argument("--tag", default="", help="appended to the output file names")
    ns = ap.parse_args(argv)
    arr, q0, meta = build(ns.spec, workers=ns.workers, cap=ns.cap, processed=ns.processed)
    meta["tag"] = ns.tag
    paths = write(arr, q0, meta, Path(ns.out))
    by = {}
    for s in meta["strides"]:
        by[s["speed"]] = by.get(s["speed"], 0) + 1
    print(f"export_root: {ns.spec}: {arr.shape[0]} strides {by}, {arr.shape[1]} frames, {arr.shape[2]} channels; "
          + ", ".join(f"{p.name} {p.stat().st_size / 1e6:.1f} MB" for p in paths))
    ch = meta["channels"]
    for j in ("lsj_fe", "lsj_lat", "lsj_ax"):     # self-check against sim/runs/ENVELOPE.md's rigid rows
        k = ch.index(f"{j}.tau_nm")
        for sp in sorted(by):
            sel = np.array([s["speed"] == sp for s in meta["strides"]])
            pk = np.abs(arr[sel][:, :, k]).max(axis=1)
            print(f"  {j} {sp} m/s: peak |tau| p95 {np.percentile(pk, 95):.1f} max {pk.max():.1f} N m over {int(sel.sum())} strides")
    return 0


if __name__ == "__main__":
    sys.exit(main())
