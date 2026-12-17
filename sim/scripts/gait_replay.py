"""
Body mesh brief 1, T5: a walking stride from the gait pipeline, written in the sim pane's replay format so the body can be seen walking.

    python tools/fy gait replay <spec> --speed S [--subject ID] [--strides N]

The stride is one subject-stride of the spec's dataset at that speed, retargeted onto the model by the gait pipeline's own code
(`gait.stride_cycles`, the cycle `gait.run_stride` computes the loads on), so a replay cannot differ from what the loads were computed on.
The pipeline's unit is the subject-stride, so the brief's "subject" reads "subject-stride": by default the stride whose sagittal hip, knee
and ankle angle curves (both sides, the dataset's 101 phase points, degrees) have the smallest RMS distance to the mean curve of every stride
of the spec at that speed; `--subject` keeps the default rule within that subject's strides.

The cycle is sampled at the model's timestep, 0.002 s (the runs' 500 Hz), over N consecutive strides (default 3). The cycle is periodic and
the treadmill has no forward progression, so the replay adds speed times t to the root's x (the walking direction: the belt carries the
ground along -x) and says so in its note.

Writes sim/gait/<gait id>/replay/<speed>-<subject>-s<stride>.npz in the run format (t, qpos, qpos_names from simrun.qpos_names, joint_names,
q, qd) and a .json beside it (gait-replay/1: spec, gait id, speed, subject, stride, strides, the note, the Camargo et al. 2021 attribution).
<gait id> is the newest record of the spec in sim/gait/ (`fy gait <spec>`). Both files are gitignored, as gait.json is. No `tau`: the pipeline
computes method B's torques at the stride's 101 phase points, not at these samples. Kinematics only: no contact solver runs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import mujoco
import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gait  # noqa: E402
import retarget  # noqa: E402
import simrun  # noqa: E402

VERSION = "1"
SCHEMA = "gait-replay/1"
DT = 0.002  # s: the model's timestep, the runs' 500 Hz
DEFAULT_STRIDES = 3
SAGITTAL = ("hip_flexion_r", "hip_flexion_l", "knee_angle_r", "knee_angle_l", "ankle_angle_r", "ankle_angle_l")
LABEL = "gait replay: kinematics only, no contact forces"
GENERATED_BY = "sim/scripts/gait_replay.py (fy gait replay)"


class ReplayError(Exception):
    pass


def _speed_key(spec: dict, speed) -> str:
    """The spec's own speed string (as gait._tasks keys the processed arrays) for `speed`, or ReplayError."""
    keys = [str(x) for x in spec["speeds_mps"]]
    for k in keys:
        if abs(float(k) - float(speed)) < 1e-9:
            return k
    raise ReplayError(f"{spec['name']} has no speed {speed} m/s: its speeds are {', '.join(keys)}")


def _strides(spec: dict, manifest: dict, speed_key: str) -> list:
    """[(subject, index)] of the spec at that speed, as the pipeline selects them (its subjects and its stride cap), in subject order."""
    subjects = spec.get("subjects") or list(manifest["subjects"])
    counts = {s: manifest["subjects"][s]["strides"][speed_key] for s in subjects}
    return [(s, i) for s, idx in sorted(gait.capped_indices(counts, spec.get("stride_cap_per_subject")).items()) for i in idx]


def sagittal_curves(processed: Path, strides: list, speed_key: str) -> np.ndarray:
    """(n, 101, 6): each stride's sagittal hip, knee and ankle angles, both sides, in the dataset's degrees."""
    cols = [retarget._channels().index(c) for c in SAGITTAL]
    return np.array([gait._subject_arrays(processed, s)[f"{speed_key}_ik"][i][:, cols] for s, i in strides], float)


def choose(spec: dict, manifest: dict, processed: Path, speed_key: str, subject: str | None = None) -> dict:
    """The stride closest to the speed's mean curve (RMS over the 101 points and 6 angles, degrees); ties go to the first in subject order.
    `subject` keeps the rule within that subject's strides; the mean stays the speed's."""
    strides = _strides(spec, manifest, speed_key)
    if not strides:
        raise ReplayError(f"{spec['name']} selects no stride at {speed_key} m/s")
    curves = sagittal_curves(processed, strides, speed_key)
    mean = curves.mean(axis=0)
    rms = np.sqrt(((curves - mean) ** 2).mean(axis=(1, 2)))
    pool = [k for k, (s, _) in enumerate(strides) if subject is None or s == subject]
    if not pool:
        raise ReplayError(f"{spec['name']} has no stride of subject {subject} at {speed_key} m/s")
    best = min(pool, key=lambda k: (rms[k], k))
    s, i = strides[best]
    return {"subject": s, "index": int(i), "rms_deg": float(rms[best]), "strides_in_mean": len(strides),
            "rule": "smallest RMS distance of the sagittal hip, knee and ankle angles (both sides, 101 phase points, degrees) to the speed's mean"
                    + ("" if subject is None else f", within subject {subject}'s strides")}


def stride_task(spec: dict, manifest: dict, model_path: Path, processed: Path, speed_key: str, subject: str, index: int) -> dict:
    """The pipeline's own task for that subject-stride (gait._tasks, the spec's first trunk mode, as a record's first)."""
    tasks = gait._tasks(spec, manifest, model_path, processed, list(spec["methods"]), float(spec["smoothing"]["cutoff_hz"]),
                        float(spec["pelvis_pitch_offset_deg"]), spec.get("stride_cap_per_subject"), False, False, False)
    for t in tasks:
        if t["speed"] == speed_key and t["subject"] == subject and t["index"] == index:
            return t
    raise ReplayError(f"{spec['name']} has no stride {subject} {index} at {speed_key} m/s")


class Replay:
    """The cycle played forward: pose(t) is the cycle at t with speed times t added to the root's x (and the speed to its x velocity)."""

    def __init__(self, cycle, speed_mps: float):
        self.cycle, self.speed = cycle, float(speed_mps)
        m = cycle.model
        free = [j for j in range(m.njnt) if m.jnt_type[j] == mujoco.mjtJoint.mjJNT_FREE]
        if len(free) != 1:
            raise ReplayError("the model needs exactly one free joint (the root) to walk forward")
        self.x_adr, self.x_dof = int(m.jnt_qposadr[free[0]]), int(m.jnt_dofadr[free[0]])

    def pose(self, t: float):
        q, qd, _ = self.cycle.eval(t)
        q, qd = q.copy(), qd.copy()
        q[self.x_adr] += self.speed * t
        qd[self.x_dof] += self.speed
        return q, qd


def sample(replay: Replay, strides: int) -> dict:
    """The run-format arrays: every DT over [0, strides * T)."""
    m = replay.cycle.model
    n = int(np.ceil(strides * replay.cycle.T / DT - 1e-9))
    t = np.arange(n) * DT
    rows = [replay.pose(x) for x in t]
    qpos = np.array([r[0] for r in rows])
    qvel = np.array([r[1] for r in rows])
    hinges = [j for j in range(m.njnt) if m.jnt_type[j] != mujoco.mjtJoint.mjJNT_FREE]
    names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) or f"joint{j}" for j in hinges]
    return {"t": t, "qpos": qpos, "qpos_names": np.array(simrun.qpos_names(m)), "joint_names": np.array(names),
            "q": qpos[:, [int(m.jnt_qposadr[j]) for j in hinges]], "qd": qvel[:, [int(m.jnt_dofadr[j]) for j in hinges]]}


def newest_record(gait_dir: Path, spec_name: str) -> Path:
    pat = re.compile(r"^[0-9]{8}-[0-9]{4}-" + re.escape(spec_name) + r"$")
    dirs = sorted((d for d in gait_dir.iterdir() if d.is_dir() and pat.match(d.name)), key=lambda d: d.name) if gait_dir.is_dir() else []
    if not dirs:
        raise ReplayError(f"no record of {spec_name} in {gait_dir.as_posix()}: run `fy gait {spec_name}` first")
    return dirs[-1]


def stem(speed_key: str, subject: str, index: int) -> str:
    return f"{gait.speed_tag(speed_key)}-{subject}-s{index:02d}"


def build(spec_name: str, speed, subject: str | None = None, strides: int = DEFAULT_STRIDES, *, specs_dir=None, model_path=None,
          processed=None, manifest_path=None, gait_dir=None):
    """(arrays, doc, record dir, stem): nothing written."""
    if isinstance(strides, bool) or not isinstance(strides, int) or strides < 1:
        raise ReplayError("--strides must be a whole number of strides, at least 1")
    spec = gait.load_spec(spec_name, specs_dir)
    model_path = Path(model_path or simrun.MODEL_FILE)
    manifest_path = Path(manifest_path or REPO / spec["dataset"]["manifest"])
    processed = Path(processed or REPO / spec["dataset"]["processed"])
    record = newest_record(Path(gait_dir or gait.GAIT_DIR), spec["name"])
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    sp = _speed_key(spec, speed)
    if subject is not None and subject not in (spec.get("subjects") or list(manifest["subjects"])):
        raise ReplayError(f"{spec['name']} has no subject {subject}")
    pick = choose(spec, manifest, processed, sp, subject)
    task = stride_task(spec, manifest, model_path, processed, sp, pick["subject"], pick["index"])
    cyc, _, free_toe = gait.stride_cycles(task)
    rp = Replay(cyc, float(sp))
    arrays = sample(rp, strides)
    model_sha = hashlib.sha256(model_path.read_bytes()).hexdigest()
    spec_sha = gait._sha(spec)
    rec = {}
    rj = record / "gait.json"
    if rj.is_file():
        rec = json.loads(rj.read_text(encoding="utf-8"))
    note = [f"{LABEL}: the dataset's retargeted kinematics posed on the model; no contact solver ran and no contact forces were recorded",
            f"treadmill: the cycle has no forward progression, so the replay adds speed times t ({float(sp):g} m/s) to the root's x",
            f"{strides} consecutive strides of one subject-stride ({pick['subject']}, stride {pick['index']}, {cyc.T:.3f} s), the cycle repeated: "
            "the joints are periodic, the root walks on",
            "no torques: the pipeline computes method B's torques at the stride's 101 phase points, not at these samples"]
    if rec and rec.get("spec_sha256") != spec_sha:
        note.append(f"the record {record.name} was made from another version of the spec (its spec sha256 {str(rec.get('spec_sha256'))[:12]}, "
                    f"today's {spec_sha[:12]}): the replay follows today's spec")
    if rec and rec.get("model_sha256") != model_sha:
        note.append(f"the record {record.name} was made on another sim/models/freyja.xml ({str(rec.get('model_sha256'))[:12]}): the replay is "
                    "posed on today's model")
    doc = {"schema": SCHEMA, "generated_by": GENERATED_BY, "version": VERSION, "spec": spec["name"], "spec_sha256": spec_sha,
           "gait_id": "gait." + record.name, "speed_mps": float(sp), "subject": pick["subject"], "stride_index": pick["index"],
           "strides": strides, "stride_s": float(cyc.T), "timestep_s": DT, "frames": int(len(arrays["t"])),
           "duration_s": float(len(arrays["t"]) * DT), "model_sha256": model_sha, "kinematics_only": True, "label": LABEL,
           "toe": "rolling" if free_toe else "welded", "trunk": task["trunk"], "selection": pick, "note": note,
           "attribution": gait.ATTRIBUTION, "retarget_version": retarget.VERSION, "gait_version": gait.VERSION}
    return arrays, doc, record, stem(sp, pick["subject"], pick["index"])


def write(arrays: dict, doc: dict, record: Path, name: str):
    """(npz path, json path) in record/replay/."""
    out = record / "replay"
    out.mkdir(exist_ok=True)
    npz, js = out / f"{name}.npz", out / f"{name}.json"
    np.savez_compressed(npz, **arrays)
    with open(js, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, sort_keys=True, indent=1) + "\n")
    return npz, js


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy gait replay", description="a walking stride from the gait pipeline, for the sim pane (body mesh brief 1, T5)")
    ap.add_argument("spec", help="name of a file in sim/scenarios/gait/ (without .yaml)")
    ap.add_argument("--speed", type=float, required=True, help="one of the spec's speeds, m/s")
    ap.add_argument("--subject", help="keep the default rule within this subject's strides")
    ap.add_argument("--strides", type=int, default=DEFAULT_STRIDES, help=f"consecutive strides (default {DEFAULT_STRIDES})")
    ap.add_argument("--gait-dir", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    try:
        arrays, doc, record, name = build(a.spec, a.speed, a.subject, a.strides, gait_dir=a.gait_dir)
    except (ReplayError, gait.GaitError) as e:
        print(f"fy gait replay: {e}", file=sys.stderr)
        return 1
    npz, js = write(arrays, doc, record, name)
    rel = lambda p: p.relative_to(REPO).as_posix() if p.is_relative_to(REPO) else p.as_posix()
    print(f"{rel(npz)}: {doc['strides']} strides of {doc['subject']} stride {doc['stride_index']} ({doc['speed_mps']:g} m/s, {doc['stride_s']:.3f} s each; "
          f"RMS {doc['selection']['rms_deg']:.2f} deg from the mean of {doc['selection']['strides_in_mean']}), {doc['frames']} frames at {1 / DT:g} Hz; "
          f"kinematics only. Beside it: {js.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
