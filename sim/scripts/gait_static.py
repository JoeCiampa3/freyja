"""
Memo 134: the quiet-standing knee angle of each Camargo et al. 2021 subject, read from the raw static IK trials, beside that subject's
straightest stance knee and heel-strike knee at 1.4 m/s from memo 131 (sim/benchmarks/walk_kinematics.json). Memo 131 found the walking knee
5 to 10 deg more flexed than textbook gait and could not tell a zero offset of the OpenSim knee from real flexion; this says how bent the
knee reads when the subject stands still. It applies no correction and decides no pass or fail.

    python sim/scripts/gait_static.py extract [--write]     PC: needs the raw archives (CAMARGO_RAW_DIR or sim/local_config.json)
    python sim/scripts/gait_static.py figure --out PNG      from the tracked file, anywhere

A script of its own rather than a subcommand of gait_kinematics.py, for memo 131's reason: that script's own bytes are in the inputs hash of
the tracked walk_kinematics.json, so an edit there would leave memo 131's file stale.

Read-only on the raw data. Per subject of data/camargo2021/ingest_spec.yaml, every static IK trial the ingest reads (the members matching
/static/ik/*.mat, read with analysis/ingest_camargo.read_table), each trial's sha256 checked against the manifest's files_sha256 (the ingest
hashed the same files for the pelvis's static numbers). Per trial, over all its frames: mean, SD (ddof 0, the within-trial spread), peak-to-peak,
minimum and maximum of
  knee_flexion_{r,l}_deg        the mapping's sign (-1) times knee_angle_{r,l}: flexion positive, as memo 131 for walking
  hip_flexion_{r,l}_deg         the mapping's sign (+1) times hip_flexion_{r,l}
  ankle_dorsiflexion_{r,l}_deg  the mapping's sign (+1) times ankle_angle_{r,l}; the mapping's -3.4 deg model offset (memo 12, a Freyja foot
                                convention) is NOT applied: this is the dataset's own zero
  pelvis_pitch_anterior_deg     the mapping's pelvis_pitch: minus pelvis_list (in this lab pelvis_list is the sagittal pitch)
and the trial's sample count, duration (last minus first time stamp) and rate. A subject's standing value is the mean over its static trials.
A trial whose knee (either side) moves more than KNEE_DRIFT_PTP_DEG peak to peak is listed in `drift`, never dropped. A subject with no static
trial is listed in `no_static_trial`, never dropped silently. A standing knee below STOP_LOW_DEG or above STOP_HIGH_DEG is listed in
`out_of_range`: the prompt's stop rule (a finding to report before any conclusion is drawn on it).

The walking values are memo 131's own per-subject numbers, read from walk_kinematics.json (its `subjects.<s>.unscaled.1.4`, the subject's own
mean at 1.4 m/s, and `scaled.1.4`, Hof-scaled to Freyja's leg), not re-derived: knee_stance_min_deg, knee_hs_deg and knee_swing_peak_deg
(the swing peak is the sign check: flexion positive must put it near 60 to 70 deg). The file's bytes are in this file's inputs hash.

Context, report only. The dataset also ships `ik_offset` trials: its readme calls them "inverse kinematics with angles relative to the angles
found during the static pose". Per subject, the static ik_offset trial's channel means (zero if it is the static trial minus its own mean) and,
for the subject's first treadmill trial, max |(ik - ik_offset) - the static mean| over the seven dataset channels above.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "analysis"))
import gait_spatiotemporal as gs  # noqa: E402
import ingest_camargo as ic  # noqa: E402

GENERATED_BY = "sim/scripts/gait_static.py extract"
SCHEMA = "walk-static-knee/1"
SPEC_FILE = REPO / "data" / "camargo2021" / "ingest_spec.yaml"
MANIFEST_FILE = REPO / "data" / "camargo2021" / "manifest.json"
MAPPING_FILE = REPO / "sim" / "scenarios" / "gait" / "camargo_mapping.yaml"
WALK_FILE = REPO / "sim" / "benchmarks" / "walk_kinematics.json"
OUT_FILE = REPO / "sim" / "benchmarks" / "walk_static_knee.json"
SPEED = "1.4"
KNEE_DRIFT_PTP_DEG = 2.0  # deg, peak to peak over a static trial: the prompt's drift line; such trials are reported, never dropped
STOP_LOW_DEG, STOP_HIGH_DEG = -2.0, 15.0  # deg, the prompt's stop rule on a subject's standing knee (either side)
STATIC_IK = re.compile(r"/static/ik/.*\.mat$")  # the ingest's own pattern (ingest_subject)

# output channel -> (where the mapping holds its dataset channel and sign)
CHANNELS = {"knee_flexion_r_deg": ("joints", "knee_right"), "knee_flexion_l_deg": ("joints", "knee_left"),
            "hip_flexion_r_deg": ("joints", "hip_fe_right"), "hip_flexion_l_deg": ("joints", "hip_fe_left"),
            "ankle_dorsiflexion_r_deg": ("joints", "ankle_pdflex_right"), "ankle_dorsiflexion_l_deg": ("joints", "ankle_pdflex_left"),
            "pelvis_pitch_anterior_deg": ("frame", "pelvis_pitch")}
KNEES = ("knee_flexion_r_deg", "knee_flexion_l_deg")
WALK_KEYS = ("knee_stance_min_deg", "knee_hs_deg", "knee_swing_peak_deg")


# ------------------------------------------------------------------------------ signs and one trial (pure)

def sign_rule(mapping: dict) -> dict:
    """{output channel: {dataset, sign}} from camargo_mapping.yaml."""
    out = {}
    for name, (where, key) in CHANNELS.items():
        e = mapping[where][key]
        out[name] = {"dataset": e["dataset"] if where == "joints" else e["coordinate"], "sign": int(e["sign"])}
    return out


def trial_stats(tbl: dict, mapping: dict) -> dict:
    t = np.asarray(tbl["Header"], float)
    out = {"n_samples": int(t.size), "duration_s": float(t[-1] - t[0]), "rate_hz": float(1.0 / np.median(np.diff(t)))}
    for name, r in sign_rule(mapping).items():
        x = r["sign"] * np.asarray(tbl[r["dataset"]], float)
        out[name] = {"mean": float(np.mean(x)), "sd": float(np.std(x)), "ptp": float(np.ptp(x)), "min": float(np.min(x)), "max": float(np.max(x))}
    return out


def subject_static(trials, mapping: dict) -> dict:
    """trials: [(stem, sha256, table)]. The per-trial numbers, the mean over trials and the drifting trials."""
    stats = {stem: dict(trial_stats(tbl, mapping), sha256=sha) for stem, sha, tbl in trials}
    drift = [{"trial": stem, "channel": k, "ptp_deg": s[k]["ptp"]} for stem, s in sorted(stats.items()) for k in KNEES
             if s[k]["ptp"] > KNEE_DRIFT_PTP_DEG]
    mean = {k: float(np.mean([s[k]["mean"] for s in stats.values()])) for k in CHANNELS} if stats else None
    return {"n_trials": len(stats), "trials": stats, "mean": mean, "drift": drift}


def dataset_means(trials, mapping: dict) -> dict:
    """The static mean of each dataset channel in the dataset's own sign, over the subject's trials."""
    chans = [r["dataset"] for r in sign_rule(mapping).values()]
    return {c: float(np.mean([np.mean(tbl[c]) for _, _, tbl in trials])) for c in chans}


def offset_residual(ik: dict, ik_offset: dict, static_mean: dict) -> float:
    """max |(ik - ik_offset) - static mean| over the channels of static_mean: 0 when ik_offset is ik less the static pose."""
    return float(max(np.nanmax(np.abs(np.asarray(ik[c], float) - np.asarray(ik_offset[c], float) - m)) for c, m in static_mean.items()))


def compare(standing_r: float, walk: dict) -> dict:
    """The subject's walking knee at 1.4 m/s (unscaled and scaled, memo 131) less its standing right knee."""
    out = {}
    for kind in ("unscaled", "scaled"):
        w = walk[kind]
        out[kind] = {**{k: w[k] for k in WALK_KEYS},
                     "stance_min_minus_standing_deg": w["knee_stance_min_deg"] - standing_r,
                     "hs_minus_standing_deg": w["knee_hs_deg"] - standing_r}
    return out


def summary(values) -> dict:
    """Across subjects: n, median, quartiles (numpy's linear percentiles), IQR, minimum, maximum, mean, sample SD."""
    v = np.asarray([x for x in values if x is not None], float)
    if not v.size:
        return {"n": 0}
    q25, med, q75 = (float(x) for x in np.percentile(v, [25, 50, 75]))
    return {"n": int(v.size), "median": med, "q25": q25, "q75": q75, "iqr": q75 - q25, "min": float(v.min()), "max": float(v.max()),
            "mean": float(v.mean()), "sd": float(v.std(ddof=1)) if v.size > 1 else 0.0}


def out_of_range(means: dict) -> list:
    return [{"subject": s, "channel": k, "deg": means[s][k]} for s in sorted(means) if means[s] for k in KNEES
            if not STOP_LOW_DEG <= means[s][k] <= STOP_HIGH_DEG]


def _pearson(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.corrcoef(a, b)[0, 1]) if a.size > 2 else None


# ------------------------------------------------------------------------------ the raw archives

def raw_reader(raw: Path | None = None):
    """A function subject -> {static_ik, static_ik_offset: [(stem, sha256, table)], treadmill: (stem, ik, ik_offset) or None}."""
    raw = Path(raw or ic.raw_dir())

    def read(subject):
        with zipfile.ZipFile(raw / f"{subject}.zip") as zf:
            names = zf.namelist()

            def load(pattern):
                out = []
                for n in sorted(x for x in names if re.search(pattern, x)):
                    blob = zf.read(n)
                    out.append((Path(n).stem, hashlib.sha256(blob).hexdigest(), ic.read_table(blob)))
                return out
            tread = sorted(n for n in names if re.search(r"/treadmill/ik/.*\.mat$", n))
            pair = None
            if tread and tread[0].replace("/ik/", "/ik_offset/") in names:
                pair = (Path(tread[0]).stem, ic.read_table(zf.read(tread[0])), ic.read_table(zf.read(tread[0].replace("/ik/", "/ik_offset/"))))
            return {"static_ik": load(STATIC_IK.pattern), "static_ik_offset": load(r"/static/ik_offset/.*\.mat$"), "treadmill": pair}
    return read


# ------------------------------------------------------------------------------ the file

def _rel(p: Path) -> str:
    p = Path(p).resolve()
    return p.relative_to(REPO).as_posix() if p.is_relative_to(REPO) else p.name


def build(*, spec_path=None, manifest_path=None, walk_path=None, mapping_path=None, reader=None) -> dict:
    spec_path, manifest_path = Path(spec_path or SPEC_FILE), Path(manifest_path or MANIFEST_FILE)
    walk_path, mapping_path = Path(walk_path or WALK_FILE), Path(mapping_path or MAPPING_FILE)
    reader = reader or raw_reader()
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    mapping = yaml.safe_load(mapping_path.read_text(encoding="utf-8"))
    walk = json.loads(walk_path.read_text(encoding="utf-8"))["subjects"]
    hashed = manifest.get("files_sha256", {})
    subjects, trial_hashes = {}, []
    for s in spec["subjects"]:
        got = reader(s)
        st = subject_static(got["static_ik"], mapping)
        entry = {"n_static_trials": st["n_trials"], "trials": st["trials"], "drift": st["drift"], "standing": st["mean"],
                 "static_ik_in_manifest": bool(got["static_ik"]) and all(hashed.get(f"{s}/{stem}/ik") == sha for stem, sha, _ in got["static_ik"])}
        trial_hashes += [f"{s}/{stem}/ik {sha}" for stem, sha, _ in got["static_ik"]]
        trial_hashes += [f"{s}/{stem}/ik_offset {sha}" for stem, sha, _ in got["static_ik_offset"]]
        if st["mean"] is not None:
            dm = dataset_means(got["static_ik"], mapping)
            off = {"static_mean_abs_max_deg": max(abs(v) for v in dataset_means(got["static_ik_offset"], mapping).values())
                   if got["static_ik_offset"] else None,
                   "treadmill_trial": got["treadmill"][0] if got["treadmill"] else None,
                   "treadmill_residual_max_deg": offset_residual(got["treadmill"][1], got["treadmill"][2], dm) if got["treadmill"] else None}
            entry["ik_offset"] = off
            if s in walk:
                entry["walking_1p4"] = compare(st["mean"]["knee_flexion_r_deg"],
                                               {k: walk[s][k][SPEED] for k in ("unscaled", "scaled")})
        subjects[s] = entry
    have = [s for s in subjects if subjects[s]["standing"] is not None]
    walked = [s for s in have if "walking_1p4" in subjects[s]]
    std = lambda k: [subjects[s]["standing"][k] for s in have]
    summ = {"standing": {k: summary(std(k)) for k in CHANNELS},
            "standing_knee_right_minus_left_deg": summary([a - b for a, b in zip(std(KNEES[0]), std(KNEES[1]))])}
    for kind in ("unscaled", "scaled"):
        summ[kind] = {k: summary([subjects[s]["walking_1p4"][kind][k] for s in walked])
                      for k in WALK_KEYS + ("stance_min_minus_standing_deg", "hs_minus_standing_deg")}
    corr = {f"knee_flexion_r_deg~{k}": _pearson(std("knee_flexion_r_deg"), std(k))
            for k in ("hip_flexion_r_deg", "ankle_dorsiflexion_r_deg", "pelvis_pitch_anterior_deg", "knee_flexion_l_deg")}
    files = [Path(__file__), Path(ic.__file__), Path(gs.__file__), spec_path, manifest_path, walk_path, mapping_path]
    h = hashlib.sha256()
    for p in files:
        h.update(Path(p).read_bytes().replace(b"\r\n", b"\n"))
    h.update("\n".join(sorted(trial_hashes)).encode())
    return gs._round({
        "attribution": gs.ATTRIBUTION,
        "correlation_across_subjects": corr,
        "dataset_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "definitions": {
            "trial": "every frame of a static/ik trial: mean, SD (ddof 0), ptp, min, max; duration is the last minus the first time stamp",
            "standing": "the subject's mean over its static/ik trials",
            "signs": "the mapping's sign times the dataset channel (sign_rule): knee and hip flexion positive, ankle dorsiflexion positive "
                     "(the dataset's zero; the mapping's -3.4 deg Freyja foot offset not applied), pelvis anterior pitch positive (minus pelvis_list)",
            "walking_1p4": f"memo 131's per-subject numbers from {_rel(walk_path)}: unscaled, the subject's own mean at 1.4 m/s; scaled, Hof-scaled "
                           "to Freyja's leg; *_minus_standing_deg subtract the subject's standing right knee",
            "summary": "across subjects: median, numpy linear quartiles, IQR, min, max, mean, sample SD (ddof 1)",
            "drift": f"a static trial whose knee (either side) moves more than {KNEE_DRIFT_PTP_DEG} deg peak to peak; reported, not dropped",
            "out_of_range": f"a standing knee below {STOP_LOW_DEG} or above {STOP_HIGH_DEG} deg: the prompt's stop rule",
            "ik_offset": "the dataset's ik_offset product ('angles relative to the angles found during the static pose', dataset readme): "
                         "static_mean_abs_max_deg, the largest |mean| of the seven channels in the static ik_offset trial; "
                         "treadmill_residual_max_deg, max |(ik - ik_offset) - static mean| over the first treadmill trial",
            "correlation_across_subjects": "Pearson r across subjects of the standing right knee with each named standing angle",
        },
        "drift": [dict(d, subject=s) for s in subjects for d in subjects[s]["drift"]],
        "generated_by": GENERATED_BY,
        "input_files": [_rel(p) for p in files],
        "inputs": "sha256:" + h.hexdigest()[:12],
        "no_static_trial": [s for s in subjects if subjects[s]["standing"] is None],
        "out_of_range": out_of_range({s: subjects[s]["standing"] for s in have}),
        "schema": SCHEMA,
        "sign_rule": sign_rule(mapping),
        "speed_mps": SPEED,
        "subjects": subjects,
        "summary": summ,
        "thresholds": {"knee_drift_ptp_deg": KNEE_DRIFT_PTP_DEG, "stop_low_deg": STOP_LOW_DEG, "stop_high_deg": STOP_HIGH_DEG},
    })


def dumps(obj) -> str:
    return json.dumps(obj, indent=1, sort_keys=True, allow_nan=False) + "\n"


# ------------------------------------------------------------------------------ the figure

INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
STAND, STRAIGHT, HS = "#257de0", "#f47230", "#00b894"  # categorical slots 1 to 3 (memo 131 used 1 and 2), each with its own marker


def figure(obj: dict, path) -> Path:
    """Per subject, sorted by the standing right knee: the standing knee, and the straightest stance knee and heel-strike knee at 1.4 m/s
    (each subject's own, unscaled), all right knee, flexion positive."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    subs = sorted((s for s, e in obj["subjects"].items() if e.get("walking_1p4")), key=lambda s: (obj["subjects"][s]["standing"]["knee_flexion_r_deg"], s))
    x = np.arange(len(subs))
    stand = [obj["subjects"][s]["standing"]["knee_flexion_r_deg"] for s in subs]
    w = [obj["subjects"][s]["walking_1p4"]["unscaled"] for s in subs]
    mn, hs = [v["knee_stance_min_deg"] for v in w], [v["knee_hs_deg"] for v in w]
    fig, ax = plt.subplots(figsize=(9.6, 4.6), dpi=110)
    ax.vlines(x, np.minimum(stand, mn), np.maximum(stand, mn), color=GRID, lw=2, zorder=1)
    ax.axhline(0, color=INK2, lw=0.8, zorder=1)
    ax.scatter(x, stand, s=56, marker="o", color=STAND, edgecolors="white", linewidths=1.5, zorder=4, label="standing still (static trial)")
    ax.scatter(x, mn, s=60, marker="D", color=STRAIGHT, edgecolors="white", linewidths=1.5, zorder=3, label="straightest in stance, 1.4 m/s")
    ax.scatter(x, hs, s=52, marker="s", color=HS, edgecolors="white", linewidths=1.5, zorder=3, label="at heel strike, 1.4 m/s")
    sm = obj["summary"]
    ax.text(0.99, 0.03, f"median standing {sm['standing']['knee_flexion_r_deg']['median']:.1f} deg; median straightest minus standing "
            f"{sm['unscaled']['stance_min_minus_standing_deg']['median']:.1f} deg", transform=ax.transAxes, ha="right", fontsize=8, color=INK)
    ax.set_xticks(x, subs, fontsize=8, rotation=0)
    ax.set_xlim(-0.6, len(subs) - 0.4)
    ax.set_ylabel("right knee flexion (deg, flexion positive)", color=INK2)
    ax.set_xlabel("subject, sorted by standing knee", color=INK2)
    ax.grid(True, axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=8)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle(f"Right knee flexion standing still and walking at 1.4 m/s, {len(subs)} Camargo subjects (OpenSim knee_angle_r, "
                 "each subject's own, unscaled)", fontsize=9.5, color=INK, x=0.01, ha="left")
    fig.tight_layout()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)
    return path


# ------------------------------------------------------------------------------ driver

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract")
    e.add_argument("--write", action="store_true")
    f = sub.add_parser("figure")
    f.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "figure":
        print("wrote", figure(json.loads(OUT_FILE.read_text(encoding="utf-8")), Path(args.out)))
        return 0
    obj = build(reader=raw_reader())
    sm = obj["summary"]
    print("standing right knee", {k: sm["standing"]["knee_flexion_r_deg"].get(k) for k in ("n", "median", "q25", "q75", "min", "max")})
    print("straightest minus standing (unscaled)", {k: sm["unscaled"]["stance_min_minus_standing_deg"].get(k) for k in ("median", "min", "max")})
    for key in ("no_static_trial", "drift", "out_of_range"):
        if obj[key]:
            print(f"{key.upper()}: {obj[key]}")
    if args.write:
        OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(OUT_FILE, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(dumps(obj))
        print("wrote", OUT_FILE.relative_to(REPO) if OUT_FILE.is_relative_to(REPO) else OUT_FILE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
