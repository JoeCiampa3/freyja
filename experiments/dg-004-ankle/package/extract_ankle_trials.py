"""dg-004-ankle: extract the ankle's walking trials from the hip goal's exported per-stride arrays, read by hash.

No gait run is made in the cloud (the raw dataset is not there; the brief freezes the committed gait products as the walking data). The hip
goal exported every subject-stride of `walk_treadmill` through method A_filtered on Joe's PC (branch exp/daedalus-dg-001-hip-arch, commit
38013596, experiments/dg-001-hip-arch/package/data/trials_walk_treadmill.{npy,json}; written by that package's export_trials.py). This script
reads that blob with `git show <commit>:<path>` (default) or from local copies (--npy, --json), checks the npy's sha256 against the json's
`npy_sha256`, and repacks the ankle's channels per stride-limb in the knee goal's format (experiments/dg-002-knee/package/emit_knee_trials.py).

    python experiments/dg-004-ankle/package/extract_ankle_trials.py [--commit SHA] [--npy FILE --json FILE] [--out DIR]

Writes, under experiments/dg-004-ankle/package/data/ (deterministic: no timestamps, no absolute paths):
    ankle_trials_<0p5|1p4|1p6>.npy  int16, shape (stride-limbs, 9, 100), right limb then left limb per subject-stride, value = round(x / scale)
    ankle_trials.json               channels, scales, signs, one row per stride-limb (subject, side, index, duration_s, leg_ratio), per-file
                                    sha256, the source commit, path and sha256, Freyja's mass and the source's attribution

Channels:
    pf_angle_deg     ankle_pdflex angle, degrees, positive in dorsiflexion (the model's sign; range -62.1..25.0)
    pf_speed_rad_s   ankle_pdflex speed, rad/s, positive in dorsiflexion
    pf_tau_a_nm      ankle_pdflex torque, method A_filtered on Freyja (basis A), N m, positive toward dorsiflexion: push-off is negative
    pf_tau_d_nm      ankle_pdflex dataset-direct (basis D): the dataset's inverse-dynamics moment per kg of the subject (already sign-mapped to
                     the model hinge by the export) x Freyja's mass x the stride's leg-length ratio, N m, same sign as pf_tau_a_nm
    ie_angle_deg     ankle_ie angle, degrees, positive in inversion (the model's sign, checks' joint polarity; range -19.2..36.2)
    ie_speed_rad_s   ankle_ie speed, rad/s, positive in inversion
    ie_tau_a_nm      ankle_ie torque, method A_filtered (the only basis; sim/runs/ENVELOPE.md marks it unverified), N m, positive toward inversion
    knee_angle_deg   knee angle, degrees of flexion (for the knee's share of the shank and two-joint geometry)
    stance           1 while the foot is on the force plate, else 0 (the export's flag)

Sign check (done at extraction, printed): the dataset's moment per kg correlates positively with tau_nm over every frame (pf r ~ 0.96-0.97 per
side), so the export's sign mapping already gives the model's sign and no sign is applied here.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]

SOURCE_COMMIT = "38013596ade61a933993807146d7bfa1112bd43f"
SOURCE_PATH = "experiments/dg-001-hip-arch/package/data/trials_walk_treadmill"
SPEEDS = ("0.5", "1.4", "1.6")
CHANNELS = ("pf_angle_deg", "pf_speed_rad_s", "pf_tau_a_nm", "pf_tau_d_nm", "ie_angle_deg", "ie_speed_rad_s", "ie_tau_a_nm", "knee_angle_deg", "stance")
# int16 steps: angles 0.01 deg (+-327 deg), speeds 0.001 rad/s (+-32.7 rad/s), torques 0.01 N m (+-327 N m), stance 1. The source's largest
# magnitudes (ankle 182 N m, 7.6 rad/s; ie 113 N m, 6.0 rad/s) sit well inside; an overflow stops the script.
SCALES = {"pf_angle_deg": 0.01, "pf_speed_rad_s": 0.001, "pf_tau_a_nm": 0.01, "pf_tau_d_nm": 0.01, "ie_angle_deg": 0.01, "ie_speed_rad_s": 0.001,
          "ie_tau_a_nm": 0.01, "knee_angle_deg": 0.01, "stance": 1.0}
SIGNS = ("ankle_pdflex: angle, speed and torque positive in dorsiflexion (model axis 0 -1 0), so the push-off moment is negative; ankle_ie: "
         "positive in inversion; knee: positive in flexion; pf_tau_d_nm carries the export's sign mapping (dataset ankle_angle +dorsiflexion, sign 1), "
         "checked here by its positive correlation with pf_tau_a_nm")


def _git_bytes(commit: str, path: str) -> bytes:
    return subprocess.run(["git", "show", f"{commit}:{path}"], cwd=REPO, capture_output=True, check=True).stdout


def read_source(commit: str, npy: str | None, js: str | None):
    """The source array (strides, frames, channels) float and its json, after the sha256 check. Returns (array, meta, npy sha256)."""
    if (npy is None) != (js is None):
        raise SystemExit("give both --npy and --json, or neither")
    raw = Path(npy).read_bytes() if npy else _git_bytes(commit, SOURCE_PATH + ".npy")
    meta = json.loads(Path(js).read_text(encoding="utf-8") if js else _git_bytes(commit, SOURCE_PATH + ".json").decode("utf-8"))
    sha = hashlib.sha256(raw).hexdigest()
    if sha != meta["npy_sha256"]:
        raise SystemExit(f"source npy sha256 {sha} does not match the json's npy_sha256 {meta['npy_sha256']}")
    arr = np.load(io.BytesIO(raw))
    if list(arr.shape) != list(meta["shape"]) or len(meta["strides"]) != arr.shape[0]:
        raise SystemExit(f"source shape {arr.shape} does not match the json ({meta['shape']}, {len(meta['strides'])} strides)")
    return arr.astype(np.float64), meta, sha


def limb_block(arr, meta, side: str) -> np.ndarray:
    """One limb's channels for every stride, (strides, 9, 100), float, in CHANNELS order."""
    ch = meta["channels"]
    g = lambda name: arr[:, :, ch.index(name)]  # noqa: E731
    mass = float(meta["freyja_mass_kg"])
    leg = np.array([s["leg_length_ratio"] for s in meta["strides"]], float)[:, None]
    pf, ie = f"ankle_pdflex_{side}", f"ankle_ie_{side}"
    tau_d = g(f"{pf}.tau_dataset_nm_per_kg") * mass * leg
    if not np.isfinite(tau_d).all():
        raise SystemExit(f"{pf}: the dataset moment has non-finite samples")
    cols = [np.degrees(g(f"{pf}.q_rad")), g(f"{pf}.qd_rad_s"), g(f"{pf}.tau_nm"), tau_d, np.degrees(g(f"{ie}.q_rad")), g(f"{ie}.qd_rad_s"),
            g(f"{ie}.tau_nm"), np.degrees(g(f"knee_{side}.q_rad")), g(f"stance_{side}")]
    return np.stack(cols, axis=1)


def sign_check(arr, meta) -> dict:
    """Pearson r of the dataset's moment per kg against tau_nm over every frame, per hinge and side (positive means the model's sign)."""
    ch, out = meta["channels"], {}
    for j in ("ankle_pdflex", "ankle_ie"):
        for side in ("right", "left"):
            a, d = arr[:, :, ch.index(f"{j}_{side}.tau_nm")].ravel(), arr[:, :, ch.index(f"{j}_{side}.tau_dataset_nm_per_kg")].ravel()
            ok = np.isfinite(d)
            out[f"{j}_{side}"] = float(np.corrcoef(a[ok], d[ok])[0, 1])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--commit", default=SOURCE_COMMIT)
    ap.add_argument("--npy", default=None, help="a local copy of the source .npy (instead of git show)")
    ap.add_argument("--json", default=None, help="a local copy of the source .json (instead of git show)")
    ap.add_argument("--out", default=str(HERE / "data"))
    ns = ap.parse_args(argv)
    arr, src, sha = read_source(ns.commit, ns.npy, ns.json)
    r = sign_check(arr, src)
    print("sign check, r(dataset moment per kg, tau_nm) over all frames: " + ", ".join(f"{k} {v:+.3f}" for k, v in r.items()))
    if min(r["ankle_pdflex_right"], r["ankle_pdflex_left"]) <= 0.0:
        raise SystemExit("the dataset's pf moment does not carry the model's sign")
    blocks = {"right": limb_block(arr, src, "right"), "left": limb_block(arr, src, "left")}
    out_dir = Path(ns.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {"schema": "dg-004-ankle-trials/1", "generated_by": "experiments/dg-004-ankle/package/extract_ankle_trials.py",
            "source": {"commit": ns.commit, "path": SOURCE_PATH + ".npy", "json": SOURCE_PATH + ".json", "npy_sha256": sha,
                       "schema": src.get("schema"), "method": src.get("method"), "trunk_mode": src.get("trunk_mode"),
                       "model_sha256": src.get("model_sha256"), "snapshot_sha256": src.get("snapshot_sha256"), "git_commit": src.get("git_commit")},
            "sign_check_r": {k: round(v, 4) for k, v in r.items()},
            "channels": list(CHANNELS), "scales": SCALES, "signs": SIGNS, "frames": int(arr.shape[1]),
            "freyja_mass_kg": src["freyja_mass_kg"], "attribution": src["attribution"],
            "basis": {"A": "pf_tau_a_nm: method A_filtered on Freyja's model", "D": "pf_tau_d_nm: dataset moment per kg x freyja_mass_kg x leg_length_ratio"},
            "speeds": {}}
    for speed in SPEEDS:
        idx = [i for i, s in enumerate(src["strides"]) if s["speed"] == speed]
        if not idx:
            raise SystemExit(f"no strides at {speed} m/s in the source")
        rows, data = [], []
        for i in idx:
            s = src["strides"][i]
            for side in ("right", "left"):
                rows.append({"subject": s["subject"], "side": side, "index": int(s["index"]), "duration_s": round(float(s["duration_s"]), 6),
                             "leg_ratio": round(float(s["leg_length_ratio"]), 6)})
                data.append(blocks[side][i])
        x = np.stack(data)  # (limbs, 9, frames)
        q = np.empty(x.shape, np.int16)
        for ci, name in enumerate(CHANNELS):
            v = np.rint(x[:, ci, :] / SCALES[name])
            if np.abs(v).max() > 32767:
                raise SystemExit(f"{name} at {speed} m/s overflows int16 at scale {SCALES[name]}: |x| max {np.abs(x[:, ci, :]).max():.3f}")
            q[:, ci, :] = v.astype(np.int16)
        tag = speed.replace(".", "p")
        path = out_dir / f"ankle_trials_{tag}.npy"
        np.save(path, q)
        meta["speeds"][speed] = {"file": path.name, "stride_limbs": len(rows), "subject_strides": len(idx), "rows": rows,
                                 "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        pk = lambda c: np.abs(x[:, CHANNELS.index(c), :]).max(axis=1)  # noqa: E731
        a, d = pk("pf_tau_a_nm"), pk("pf_tau_d_nm")
        print(f"{speed} m/s: {len(idx)} subject-strides, {len(rows)} stride-limbs; pf |tau| peak p95 / max, N m: A {np.percentile(a, 95):.1f} / {a.max():.1f}, "
              f"D {np.percentile(d, 95):.1f} / {d.max():.1f}; ie |tau| A {np.percentile(pk('ie_tau_a_nm'), 95):.1f} / {pk('ie_tau_a_nm').max():.1f}")
    (out_dir / "ankle_trials.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    try:
        shown = out_dir.resolve().relative_to(REPO).as_posix()
    except ValueError:
        shown = out_dir.name
    print(f"wrote {len(SPEEDS)} arrays and ankle_trials.json to {shown}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
