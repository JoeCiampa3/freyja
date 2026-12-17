"""
Memo 128: the human walking timing reference for the prototype controller's gates (M3, M4 "looks human"), scaled to Freyja's leg length.
It supplies a reference band and decides no pass or fail.

    python sim/scripts/gait_spatiotemporal.py extract [--write]     PC: needs the processed Camargo arrays
    python sim/scripts/gait_spatiotemporal.py figure --out PNG      from the tracked file, anywhere

Per subject and treadmill speed of the processed Camargo et al. 2021 arrays (data/camargo2021/processed, read as gait.py reads them; nothing
is re-ingested), over the strides the ingest accepted:
  stride time      right heel strike to the next right heel strike (`duration_s`), mean over the subject's strides;
  cadence          120 / mean stride time, steps per minute (= 60 v / s, so cadence and step length stay consistent);
  step length      treadmill step length: the belt speed (the nominal speed; the ingest keeps strides whose plateau is within
                   `speed_tol_mps` of it) times the mean step time, half the mean stride time. Not a distance between footprints;
  double support   the fraction of the stride with both plates above the ingest's contact threshold (`contact_force_n`, the threshold that
                   finds heel strike), from the ingest's event phases: right heel strike to left toe-off (`contra_to_phase`) plus left
                   heel strike (`contra_hs_phase`) to right toe-off (`toe_off_phase`);
  step width       the lab-x distance (lab x is the subject's right, sim/scenarios/gait/camargo_mapping.yaml) from the left heel marker at
                   the left heel strike to the right heel marker at the stride's two right heel strikes, the two steps averaged. Measured
                   on a split-belt treadmill, where the belt gap can widen the step.

Scaling (Hof 1996, Gait & Posture 4:222-223): v^ = v / sqrt(g L), s^ = s / L, f^ = f / sqrt(g / L); double support is dimensionless.
L is the hip-to-ankle length: the subject's SUBJECT_LEG_FRACTION x stature (retarget.py, as gait.py uses it), Freyja's from the model at the
neutral pose (retarget.leg_length_ratio). For each subject, s^, double support and w^ = w / L are each fitted against v^ over that
subject's speeds with a straight line (least squares), evaluated at Freyja's v^ for each target speed and converted back with Freyja's L;
cadence there is 60 v / s and stride time 2 s / v. The band across subjects is the mean, the sample SD (ddof 1) and mean +/- 2 SD, for every
subject and without the gait spec's offset and pitch-flagged subjects. The unscaled values (each subject's own at the nominal speed) sit
beside it. If Freyja's v^ at a target speed is outside the range of v^ the subjects walked, the build stops (ExtrapolationError); where it
is outside one subject's own range, the file says by how much.

Two sensitivities, reported and never used for the band: s^ fitted as a power law (s^ = a v^^b, Grieve's form) in place of the line, and the
leg taken as Hof's hip-to-floor length (subjects SUBJECT_FLOOR_FRACTION x stature, Freyja's hip above her sole at the neutral pose).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import retarget  # noqa: E402
import runrecord  # noqa: E402
import simrun  # noqa: E402

GENERATED_BY = "sim/scripts/gait_spatiotemporal.py extract"
SCHEMA = "walk-spatiotemporal/1"
G = 9.81  # m/s2, Hof's g
SPEC_FILE = REPO / "sim" / "scenarios" / "gait" / "walk_treadmill.yaml"
MANIFEST_FILE = REPO / "data" / "camargo2021" / "manifest.json"
PROCESSED_DIR = REPO / "data" / "camargo2021" / "processed"
OUT_FILE = REPO / "sim" / "benchmarks" / "walk_spatiotemporal.json"
TARGETS = ("0.5", "1.4")  # m/s: v1's acceptance speed and the sizing speed the controller gates use
# Hip (greater trochanter) height / stature, Winter, Biomechanics and Motor Control of Human Movement (the segment-length figure retarget.py's
# SUBJECT_LEG_FRACTION comes from: 0.491 = 0.530 - 0.039, the ankle's height). Only the hip-to-floor sensitivity uses it.
SUBJECT_FLOOR_FRACTION = 0.530
ROUND = 4
QUANTITIES = ("stride_s", "cadence_spm", "step_length_m", "double_support_frac", "step_width_m")
ATTRIBUTION = "Camargo, Ramanathan, Flanagan & Young (2021), J. Biomech. 119:110320, CC BY 4.0; processed here, not endorsed by the authors"


class ExtrapolationError(ValueError):
    pass


# ------------------------------------------------------------------------------ per stride and per subject (pure)

def stride_measures(duration_s, toe_off_phase, contra_hs_phase, contra_to_phase) -> dict:
    """Per stride: the stride time (s) and the double-support fraction of the stride, from the ingest's event phases."""
    to, hs, cto = (np.asarray(x, float) for x in (toe_off_phase, contra_hs_phase, contra_to_phase))
    return {"stride_s": np.asarray(duration_s, float), "double_support_frac": cto + (to - hs)}


def step_width_m(foot_markers, contra_hs_phase):
    """Per stride: the lab-x distance from the left heel at its strike to the right heel at the stride's two right heel strikes, averaged.
    foot_markers is (n, 101, foot R/L, heel/toe, xyz) in metres, lab x the subject's right."""
    fm = np.asarray(foot_markers, float)
    ph = np.linspace(0.0, 1.0, fm.shape[1])
    left = np.array([np.interp(h, ph, fm[i, :, 1, 0, 0]) for i, h in enumerate(np.asarray(contra_hs_phase, float))])
    return 0.5 * ((fm[:, 0, 0, 0, 0] - left) + (fm[:, -1, 0, 0, 0] - left))


def subject_speed_means(strides: dict, speed: float) -> dict:
    """One subject at one speed: the stride count and the subject's mean of each quantity (see the module docstring)."""
    m = stride_measures(strides["duration_s"], strides["toe_off_phase"], strides["contra_hs_phase"], strides["contra_to_phase"])
    T = float(np.mean(m["stride_s"]))
    return {"n": int(len(m["stride_s"])), "stride_s": T, "cadence_spm": 120.0 / T, "step_length_m": float(speed) * T / 2.0,
            "double_support_frac": float(np.mean(m["double_support_frac"])),
            "step_width_m": float(np.mean(step_width_m(strides["foot_markers"], strides["contra_hs_phase"])))}


def band(values) -> dict:
    v = np.asarray(values, float)
    mean, sd = float(v.mean()), float(v.std(ddof=1)) if v.size > 1 else 0.0
    return {"n": int(v.size), "mean": mean, "sd": sd, "lo": mean - 2 * sd, "hi": mean + 2 * sd}


def v_hat(v, L):
    return v / math.sqrt(G * L)


def f_hat(f, L):
    return f / math.sqrt(G / L)


def fit_line(x, y) -> tuple:
    """(intercept, slope) of the least-squares line y = a + b x."""
    b, a = np.polyfit(np.asarray(x, float), np.asarray(y, float), 1)
    return float(a), float(b)


def fit_power(x, y) -> tuple:
    """(a, b) of y = a x^b, least squares on the logarithms."""
    b, la = np.polyfit(np.log(np.asarray(x, float)), np.log(np.asarray(y, float)), 1)
    return float(math.exp(la)), float(b)


def interp_linear(x, y, xq) -> float:
    """Piecewise-linear interpolation through the points (x, y), the end segments extended past the ends."""
    order = np.argsort(np.asarray(x, float))
    x, y = np.asarray(x, float)[order], np.asarray(y, float)[order]
    i = int(np.clip(np.searchsorted(x, xq) - 1, 0, len(x) - 2))
    return float(y[i] + (y[i + 1] - y[i]) * (xq - x[i]) / (x[i + 1] - x[i]))


FORMS = ("line", "power", "piecewise")  # the band uses the line; the other two are sensitivities


def _evaluator(form, x, y, key):
    if form == "piecewise":
        return lambda q: interp_linear(x, y, q)
    if form == "power" and key == "s_hat":
        a, b = fit_power(x, y)
        return lambda q: a * q ** b
    a, b = fit_line(x, y)
    return lambda q: a + b * q


# ------------------------------------------------------------------------------ the reference (pure)

def _scaled_at(ev, vh, v, L_F) -> dict:
    s = ev["s_hat"](vh) * L_F
    return {"step_length_m": s, "cadence_spm": 60.0 * v / s, "stride_s": 2.0 * s / v,
            "double_support_frac": ev["double_support_frac"](vh), "step_width_m": ev["w_hat"](vh) * L_F}


def reference(subjects: dict, leg_F: float, *, exclusions: dict, targets=TARGETS, leg_of=None, form="line") -> dict:
    """The per-subject fits and the bands at Freyja's leg length leg_F (m). subjects: {name: {"height_m", "speeds": {speed: means}}};
    exclusions: {"offset": [...], "pitch_flagged": [...]} (either optional); leg_of(stature) gives a subject's L (default
    SUBJECT_LEG_FRACTION x stature). form: "line" (the band), "power" (s^ = a v^^b, the others still lines) or "piecewise" (linear
    interpolation through the subject's own points, the end segments extended); the sensitivities."""
    if form not in FORMS:
        raise ValueError(f"form must be one of {FORMS}, got {form!r}")
    leg_of = leg_of or (lambda h: retarget.SUBJECT_LEG_FRACTION * h)
    per = {}
    for name in sorted(subjects):
        sub = subjects[name]
        L = leg_of(sub["height_m"])
        speeds = sorted(sub["speeds"], key=float)
        if len(speeds) < 2:
            raise ValueError(f"{name}: {len(speeds)} speed(s); a fit needs two")
        x = np.array([v_hat(float(sp), L) for sp in speeds])
        ys = {"s_hat": [sub["speeds"][sp]["step_length_m"] / L for sp in speeds],
              "double_support_frac": [sub["speeds"][sp]["double_support_frac"] for sp in speeds],
              "w_hat": [sub["speeds"][sp]["step_width_m"] / L for sp in speeds]}
        fits = {k: fit_line(x, y) for k, y in ys.items()}
        rms = {k: float(np.sqrt(np.mean((np.asarray(y) - (fits[k][0] + fits[k][1] * x)) ** 2))) for k, y in ys.items()}
        ev = {k: _evaluator(form, x, y, k) for k, y in ys.items()}
        per[name] = {"height_m": sub["height_m"], "leg_m": L, "v_hat": dict(zip(speeds, x.tolist())),
                     "fit": {k: {"intercept": fits[k][0], "slope": fits[k][1], "rms_residual": rms[k]} for k in fits},
                     "scaled": {sp: _scaled_at(ev, v_hat(float(sp), leg_F), float(sp), leg_F) for sp in targets},
                     "unscaled": {sp: sub["speeds"][sp] for sp in speeds}}
    lo = min(min(p["v_hat"].values()) for p in per.values())
    hi = max(max(p["v_hat"].values()) for p in per.values())
    freyja_vh = {sp: v_hat(float(sp), leg_F) for sp in targets}
    for sp, vh in freyja_vh.items():
        if not lo <= vh <= hi:
            rel = vh / hi - 1 if vh > hi else vh / lo - 1
            raise ExtrapolationError(f"Freyja's v^ at {sp} m/s is {vh:.4f}, outside the {lo:.4f} to {hi:.4f} the subjects walked "
                                     f"({rel:+.1%} past the nearest end); stopping before extrapolating")
    per_subject = {}
    for sp, vh in freyja_vh.items():
        per_subject[sp] = {}
        for name, p in per.items():
            a, b = min(p["v_hat"].values()), max(p["v_hat"].values())
            if vh < a or vh > b:
                per_subject[sp][name] = vh / a - 1 if vh < a else vh / b - 1
    sets = {"all": set()}
    if "offset" in exclusions:
        sets["without_offset"] = set(exclusions["offset"])
    if "pitch_flagged" in exclusions:
        sets["without_pitch_flagged"] = set(exclusions["pitch_flagged"])
    bands = {}
    for sp in targets:
        bands[sp] = {}
        for key, drop in sets.items():
            names = [n for n in per if n not in drop]
            bands[sp][key] = {"subjects": names,
                              "scaled": {q: band([per[n]["scaled"][sp][q] for n in names]) for q in QUANTITIES},
                              "unscaled": {q: band([per[n]["unscaled"][sp][q] for n in names]) for q in QUANTITIES}}
    return {"subjects": per, "bands": bands, "freyja_v_hat": freyja_vh,
            "extrapolation": {"pooled_v_hat_range": [lo, hi], "outside_pooled_range": False, "per_subject": per_subject}}


# ------------------------------------------------------------------------------ the model and the data

def freyja_legs(model) -> tuple:
    """(hip-to-ankle, hip-to-floor) lengths of Freyja's right leg at the neutral pose, m. The first is retarget.leg_length_ratio's; the
    second is the hip centre's height above the lowest corner of the right foot and toe (box geoms)."""
    import mujoco
    hip_ankle = retarget.leg_length_ratio(model, 1.0) * retarget.SUBJECT_LEG_FRACTION
    d = mujoco.MjData(model)
    mujoco.mj_forward(model, d)
    body = lambda n: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, n)
    feet = {body("foot_right"), body("toe_right")}
    corners = np.array([[a, b, c] for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], float)
    low = []
    for g in range(model.ngeom):
        if model.geom_bodyid[g] in feet:
            if model.geom_type[g] != mujoco.mjtGeom.mjGEOM_BOX:
                raise ValueError(f"freyja_legs reads box feet; geom {g} of the right foot is type {model.geom_type[g]}")
            R = d.geom_xmat[g].reshape(3, 3)
            low.append(float((d.geom_xpos[g] + (corners * model.geom_size[g]) @ R.T)[:, 2].min()))
    return float(hip_ankle), float(d.xpos[body("thigh_right")][2] - min(low))


def load_subjects(manifest: dict, processed: Path, speeds) -> dict:
    out = {}
    for name in sorted(manifest["subjects"]):
        z = np.load(Path(processed) / f"{name}.npz")
        out[name] = {"height_m": float(manifest["subjects"][name]["height_m"]), "speeds": {}}
        for sp in speeds:
            keys = ("duration_s", "toe_off_phase", "contra_hs_phase", "contra_to_phase", "foot_markers")
            if f"{sp}_duration_s" in z.files and len(z[f"{sp}_duration_s"]):
                out[name]["speeds"][sp] = subject_speed_means({k: z[f"{sp}_{k}"] for k in keys}, float(sp))
    return out


def inputs_hash(paths) -> str:
    h = hashlib.sha256()
    for p in paths:
        h.update(Path(p).read_bytes().replace(b"\r\n", b"\n"))
    return "sha256:" + h.hexdigest()[:12]


def _round(x):
    if isinstance(x, float):
        return round(x, ROUND) + 0.0
    if isinstance(x, dict):
        return {str(k): _round(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_round(v) for v in x]
    return x


def _residual(p: dict, key: str, sp: str) -> float:
    """Measured minus the line for one subject's record p, quantity key (s_hat, double_support_frac or w_hat), at speed sp."""
    y = {"s_hat": p["unscaled"][sp]["step_length_m"] / p["leg_m"], "w_hat": p["unscaled"][sp]["step_width_m"] / p["leg_m"],
         "double_support_frac": p["unscaled"][sp]["double_support_frac"]}[key]
    return y - (p["fit"][key]["intercept"] + p["fit"][key]["slope"] * p["v_hat"][sp])


def build(*, manifest_path=None, processed=None, spec_path=None, model_path=None) -> dict:
    import mujoco
    manifest_path, spec_path = Path(manifest_path or MANIFEST_FILE), Path(spec_path or SPEC_FILE)
    processed, model_path = Path(processed or PROCESSED_DIR), Path(model_path or simrun.MODEL_FILE)
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    speeds = [str(s) for s in spec["speeds_mps"]]
    missing = [sp for sp in TARGETS if sp not in speeds]
    if missing:
        raise ValueError(f"target speed(s) {missing} are not in the gait spec's speeds {speeds}")
    exclusions = {"offset": sorted(spec.get("offset_subjects") or []), "pitch_flagged": sorted(spec.get("pitch_flag_subjects") or [])}
    hip_ankle, hip_floor = freyja_legs(mujoco.MjModel.from_xml_path(str(model_path)))
    subjects = load_subjects(manifest, processed, speeds)
    ref = reference(subjects, hip_ankle, exclusions=exclusions)
    power = reference(subjects, hip_ankle, exclusions=exclusions, form="power")
    piece = reference(subjects, hip_ankle, exclusions=exclusions, form="piecewise")
    floor = reference(subjects, hip_floor, exclusions=exclusions, leg_of=lambda h: SUBJECT_FLOOR_FRACTION * h)
    ms = lambda r, sp, qs: {q: {k: r["bands"][sp]["all"]["scaled"][q][k] for k in ("mean", "sd")} for q in qs}
    sensitivity = {
        "power_law_step_length": {sp: ms(power, sp, ("step_length_m", "cadence_spm", "stride_s")) for sp in TARGETS},
        "piecewise_linear": {sp: ms(piece, sp, QUANTITIES) for sp in TARGETS},
        "hip_to_floor_leg": {"freyja_leg_m": hip_floor, "subject_leg_fraction": SUBJECT_FLOOR_FRACTION,
                             "freyja_v_hat": floor["freyja_v_hat"], "bands": {sp: ms(floor, sp, QUANTITIES) for sp in TARGETS}},
        "line_residual_mean": {q: {sp: float(np.mean([_residual(p, q, sp) for p in ref["subjects"].values()])) for sp in speeds}
                               for q in ("s_hat", "double_support_frac", "w_hat")},
        "note": ("every subject; the band itself uses the line and the hip-to-ankle leg. power_law_step_length fits s^ = a v^^b; "
                 "piecewise_linear interpolates each subject's own points; line_residual_mean is measured minus line at each speed, "
                 "the subject mean"),
    }
    legs = [s["leg_m"] for s in ref["subjects"].values()]
    return _round({
        "attribution": ATTRIBUTION,
        "bands": ref["bands"],
        "dataset_manifest_sha256": runrecord.sha256_file(manifest_path),
        "definitions": {
            "stride_s": "right heel strike to the next right heel strike, subject mean",
            "cadence_spm": "120 / mean stride time, steps per minute; scaled: 60 v / s at Freyja's step length",
            "step_length_m": "treadmill step length: nominal belt speed x mean step time (half the mean stride time), not a footprint distance",
            "double_support_frac": "fraction of the stride with both treadmill plates above the ingest's contact_force_n, from the event phases",
            "step_width_m": "lab-x distance from the left heel marker at left heel strike to the right heel marker at the two right heel strikes "
                            "(split-belt treadmill)",
            "scaling": "Hof 1996: v^ = v / sqrt(g L), s^ = s / L, w^ = w / L, f^ = f / sqrt(g / L); L hip-to-ankle; g 9.81",
            "fit": "per subject, s^, double support and w^ each a least-squares straight line against v^ over the subject's speeds, "
                   "evaluated at Freyja's v^",
            "band": "across subjects: mean, sample SD (ddof 1), lo = mean - 2 SD, hi = mean + 2 SD",
            "unscaled": "each subject's own mean at the nominal speed",
        },
        "exclusions": exclusions,
        "extrapolation": ref["extrapolation"],
        "freyja": {"leg_hip_ankle_m": hip_ankle, "leg_hip_floor_m": hip_floor, "v_hat": ref["freyja_v_hat"]},
        "generated_by": GENERATED_BY,
        "inputs": inputs_hash([Path(__file__), REPO / "sim" / "scripts" / "retarget.py", manifest_path, spec_path, model_path]),
        "model_sha256": runrecord.sha256_file(model_path),
        "not_extracted": [],
        "schema": SCHEMA,
        "sensitivity": sensitivity,
        "speeds_mps": speeds,
        "subject_legs_m": {"min": min(legs), "max": max(legs), "mean": float(np.mean(legs))},
        "subjects": ref["subjects"],
        "targets_mps": list(TARGETS),
    })


def dumps(obj) -> str:
    return json.dumps(obj, indent=1, sort_keys=True, allow_nan=False) + "\n"


# ------------------------------------------------------------------------------ the figure

INK, INK2, GRID, SCALED, UNSCALED, POINTS = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230", "#9c9c9c"  # dataviz default slots 1, 2


def figure(obj: dict, path) -> Path:
    """Step length against speed: every subject's points scaled to Freyja (v^ sqrt(g L_F), s^ L_F) with its fitted line, and the band
    (mean +/- 2 SD) at the target speeds, scaled and unscaled side by side."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    L_F = obj["freyja"]["leg_hip_ankle_m"]
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=110)
    for p in obj["subjects"].values():
        vs = [vh * math.sqrt(G * L_F) for vh in p["v_hat"].values()]
        ss = [p["unscaled"][sp]["step_length_m"] / p["leg_m"] * L_F for sp in p["v_hat"]]
        a, b = p["fit"]["s_hat"]["intercept"], p["fit"]["s_hat"]["slope"]
        xs = np.linspace(min(vs), max(vs), 2)
        ax.plot(xs, [(a + b * x / math.sqrt(G * L_F)) * L_F for x in xs], color=POINTS, lw=0.6, alpha=0.5, zorder=1)
        ax.scatter(vs, ss, s=10, color=POINTS, zorder=2, linewidths=0)
    for k, (key, colour, dx, name) in enumerate((("scaled", SCALED, -0.03, "band scaled to Freyja (line fit)"),
                                                 ("unscaled", UNSCALED, 0.03, "band unscaled (subjects as walked)"))):
        for sp in obj["targets_mps"]:
            bd = obj["bands"][sp]["all"][key]["step_length_m"]
            x = float(sp) + dx
            ax.errorbar([x], [bd["mean"]], yerr=[[bd["mean"] - bd["lo"]], [bd["hi"] - bd["mean"]]], fmt="o", ms=8, color=colour,
                        mec="white", mew=2, elinewidth=2, capsize=4, zorder=4, label=name if sp == obj["targets_mps"][0] else None)
            ax.annotate(f"{bd['mean']:.3f}", (x, bd["mean"]), xytext=(-8 if key == "scaled" else 8, 0), textcoords="offset points",
                        ha="right" if key == "scaled" else "left", va="center", fontsize=8, color=INK)
    ax.set_xlabel("treadmill speed at Freyja's leg length (m/s)", color=INK2)
    ax.set_ylabel("treadmill step length (m)", color=INK2)
    ax.set_title(f"Step length against speed, 17 Camargo subjects scaled to Freyja's leg (L = {L_F:.3f} m, Hof 1996)\n"
                 "grey: each subject's three speeds and line, scaled; bars: mean +/- 2 SD", fontsize=9, color=INK, loc="left")
    ax.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=8)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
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
    obj = build()
    print(f"Freyja L {obj['freyja']['leg_hip_ankle_m']} m; subjects {obj['subject_legs_m']}")
    for sp in TARGETS:
        b = obj["bands"][sp]["all"]
        print(sp, " ".join(f"{q} {b['scaled'][q]['mean']} ({b['unscaled'][q]['mean']})" for q in QUANTITIES))
    if args.write:
        OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(OUT_FILE, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(dumps(obj))
        print("wrote", OUT_FILE.relative_to(REPO) if OUT_FILE.is_relative_to(REPO) else OUT_FILE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
