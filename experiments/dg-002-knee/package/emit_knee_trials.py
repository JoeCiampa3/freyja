"""dg-002-knee: emit the knee's walking trials (angle, speed, torque per frame of every stride-limb) from the gait pipeline as it stands.

Runs only where the processed gait arrays are (Joe's PC: `data/camargo2021/processed/`, gitignored). It changes nothing in the pipeline: each
subject-stride goes through `knee_gain.knee_stride` (method A_filtered exactly as `gait.run_stride` does it, rigid trunk, the spec's smoothing),
and the dataset-direct row is the dataset's own inverse-dynamics knee moment per kg of the subject times Freyja's mass times the stride's
leg-length ratio, in the model's sign (`knee_gain.limb_series`'s tauD, computed here from the processed arrays alone so that no raw archive is
needed).

    python experiments/dg-002-knee/package/emit_knee_trials.py --processed <dir with ABxx.npz> [--workers 12] [--speeds 0.5 1.4 1.6] [--cap N]

Writes, under experiments/dg-002-knee/package/data/ (deterministic: no timestamps, no absolute paths):
    knee_trials_<speed>.npy   int16, shape (stride-limbs, 5, 100): channels angle, speed, tau_a, tau_d, fz_a, each value = round(x / scale)
    knee_trials.json          the scales, units and signs, one row per stride-limb (subject, side, stride index, duration, leg ratio), the
                              commit, the snapshot, model, spec and manifest hashes, and the Camargo et al. 2021 attribution (CC BY 4.0)

Signs (knee_gain.py's): torque about the model's knee hinge, positive in the direction of increasing flexion (the actuator's torque), so the
loading response is negative (extension); angle degrees of flexion; speed rad/s positive in flexion. fz_a is the vertical ground force method A
puts on that limb's foot (N, already scaled to Freyja; zero in swing).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

CHANNELS = ("angle_deg", "speed_rad_s", "tau_a_nm", "tau_d_nm", "fz_a_n")
SCALES = {"angle_deg": 0.01, "speed_rad_s": 0.001, "tau_a_nm": 0.01, "tau_d_nm": 0.01, "fz_a_n": 0.1}  # int16 steps; +-327 deg, 32 rad/s, 327 N m, 3276 N
ATTRIBUTION = ("Derived from Camargo, Ramanathan, Flanagan, Young 2021, 'A comprehensive, open-source dataset of lower limb biomechanics in multiple "
               "conditions of stairs, ramps, and level-ground ambulation and transitions', J. Biomech. 119:110320, CC BY 4.0 (data/camargo2021/ATTRIBUTION.md)")


def _sha12(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]


def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()


def one(task: dict) -> dict:
    """One subject-stride: both limbs' five channels, (2, 5, 100) float64, with the stride's duration and leg ratio."""
    import gait
    import knee_gain
    S = knee_gain.knee_stride(task)
    c = gait._ctx(task["model_path"])
    z = gait._subject_arrays(task["processed"], task["subject"])
    sp, i, nf = task["speed"], task["index"], gait.N_FRAMES
    idm = z[f"{sp}_id"][i][:nf]
    k = c.mass * S["leg_ratio"] / task["subject_info"]["mass_kg"]
    out = np.zeros((2, len(CHANNELS), nf))
    for n, side in enumerate(("right", "left")):
        j = f"knee_{side}"
        spec_j = c.mapping["joints"][j]
        tau_d = spec_j["sign"] * idm[:, gait.ic.ID_CHANNELS.index(spec_j["dataset"] + "_moment")] * k
        out[n] = [S["knee_angle_deg"][side], S["knee_speed_rad_s"][side], S["tau"][j], tau_d, S["force"][f"foot_{side}"][:, 2]]
    return {"subject": task["subject"], "index": int(i), "duration_s": float(z[f"{sp}_duration_s"][i]), "leg_ratio": float(S["leg_ratio"]), "data": out}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--processed", required=True, help="the directory holding the processed ABxx.npz files")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--speeds", nargs="+", default=["0.5", "1.4", "1.6"])
    ap.add_argument("--cap", type=int, default=None, help="first N strides per subject (a smoke run); the committed file uses none")
    ap.add_argument("--out", default=str(HERE / "data"))
    ns = ap.parse_args(argv)
    import gait
    spec = gait.load_spec("walk_treadmill")
    manifest_path = REPO / spec["dataset"]["manifest"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    tasks = gait._tasks(spec, manifest, gait.simrun.MODEL_FILE, Path(ns.processed), ["A_filtered"], float(spec["smoothing"]["cutoff_hz"]),
                        float(spec["pelvis_pitch_offset_deg"]), ns.cap, False, False, False, trunk="rigid")
    out_dir = Path(ns.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {"schema": "dg-002-knee-trials/1", "generated_by": "experiments/dg-002-knee/package/emit_knee_trials.py",
            "git_commit": _git("rev-parse", "HEAD"), "git_dirty": bool(_git("status", "--porcelain", "--untracked-files=no")),
            "snapshot_sha256": json.loads((REPO / "params" / "snapshot.meta.json").read_text(encoding="utf-8"))["snapshot_sha256"][:12],
            "model_sha256": _sha12(Path(gait.simrun.MODEL_FILE)), "spec_sha256": _sha12(gait.SPECS_DIR / "walk_treadmill.yaml"),
            "manifest_sha256": _sha12(manifest_path), "method": "A_filtered, rigid trunk, the spec's smoothing; tau_d is the dataset-direct row",
            "stride_cap_per_subject": ns.cap, "channels": list(CHANNELS), "scales": SCALES, "frames": gait.N_FRAMES,
            "signs": "torque positive in increasing flexion (actuator torque); angle degrees of flexion; speed rad/s positive in flexion",
            "freyja_mass_kg": None, "attribution": ATTRIBUTION, "speeds": {}}
    for speed in ns.speeds:
        todo = [t for t in tasks if t["speed"] == str(speed)]
        if not todo:
            print(f"no strides at {speed} m/s in the spec", file=sys.stderr)
            return 1
        if ns.workers <= 1:
            res = [one(t) for t in todo]
        else:
            with ProcessPoolExecutor(max_workers=ns.workers) as ex:
                res = list(ex.map(one, todo, chunksize=4))
        rows, blocks = [], []
        for r in res:
            for n, side in enumerate(("right", "left")):
                rows.append({"subject": r["subject"], "side": side, "index": r["index"], "duration_s": round(r["duration_s"], 6), "leg_ratio": round(r["leg_ratio"], 6)})
                blocks.append(r["data"][n])
        arr = np.stack(blocks)  # (limbs, 5, 100)
        q = np.empty(arr.shape, np.int16)
        for ci, name in enumerate(CHANNELS):
            v = np.rint(arr[:, ci, :] / SCALES[name])
            if np.abs(v).max() > 32767:
                print(f"{name} at {speed} m/s overflows int16 at its scale: {np.abs(arr[:, ci, :]).max():.3f}", file=sys.stderr)
                return 1
            q[:, ci, :] = v.astype(np.int16)
        tag = str(speed).replace(".", "p")
        np.save(out_dir / f"knee_trials_{tag}.npy", q)
        ext = -arr[:, 2, :].min(axis=1)  # extension peak per stride-limb, A
        ext_d = -arr[:, 3, :].min(axis=1)
        spd = np.abs(arr[:, 1, :]).max(axis=1)
        meta["speeds"][str(speed)] = {"file": f"knee_trials_{tag}.npy", "stride_limbs": len(rows), "subject_strides": len(res), "rows": rows,
                                      "sha256": hashlib.sha256((out_dir / f"knee_trials_{tag}.npy").read_bytes()).hexdigest()}
        print(f"{speed} m/s: {len(res)} subject-strides, {len(rows)} stride-limbs; extension peak p95 / max, N m: A_filtered {np.percentile(ext, 95):.1f} / {ext.max():.1f}, "
              f"dataset-direct {np.percentile(ext_d, 95):.1f} / {ext_d.max():.1f}; peak |speed| p95 / max {np.percentile(spd, 95):.2f} / {spd.max():.2f} rad/s")
    meta["freyja_mass_kg"] = round(float(gait._ctx(gait.simrun.MODEL_FILE).mass), 4)
    (out_dir / "knee_trials.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {len(ns.speeds)} arrays and knee_trials.json to {out_dir.relative_to(REPO).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
