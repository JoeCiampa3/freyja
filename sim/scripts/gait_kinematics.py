"""
Memo 131: the human knee, pelvis-height and heel-lift reference for the whole-body controller (standing and stepping on near-straight legs),
scaled to Freyja's leg the way memo 128 scaled cadence and step length. It supplies a reference band and decides no pass or fail.

    python sim/scripts/gait_kinematics.py extract [--write]                        PC: needs the processed Camargo arrays
    python sim/scripts/gait_kinematics.py figure --which knee|pelvis --out PNG     from the tracked file, anywhere

A script of its own rather than subcommands of gait_spatiotemporal.py: that script's own bytes are in the inputs hash of the tracked
walk_spatiotemporal.json, so an edit there would leave memo 128's file stale. Its loaders, band statistic, Hof scaling, leg lengths, file
stamping and extrapolation guard are imported and used unchanged.

Per subject and treadmill speed of the processed Camargo et al. 2021 arrays (data/camargo2021/processed; nothing is re-ingested), right limb,
over the strides the ingest accepted, on the ingest's 101-point phase grid (right heel strike to the next). Per stride, then the subject's
mean over its strides:
  knee flexion   the mapping's sign times the dataset's knee_angle_r (camargo_mapping.yaml: sign -1, the dataset is negative in flexion), deg:
                 at heel strike (phase 0); the loading peak, the largest flexion on the grid points in phases 0 to 0.25; the straightest point,
                 the smallest flexion on the grid points from that peak to the last one at or before the ingest's contra_hs_phase (flagged
                 when it falls on that window's last point, so the window and not the knee set it); at toe_off_phase (linear interpolation);
                 the swing peak, the largest flexion on the grid points at or after toe-off. The mean curve is the mean of the strides' curves.
  pelvis height  the OpenSim pelvis origin's translation along the lab's vertical axis (pelvis_ty here: the vertical lab axis is the one the
                 mapping's lab_to_model sends to the model's z, read from the file, not assumed), m: per-stride peak-to-peak, and the curve
                 with each stride's own mean removed. The phases of the low and high within each step (right heel strike to the left one,
                 and the left one to the next right one) per stride; and the phases of the low and high of the subject's mean curve, also
                 measured from the heel strike before them (the two steps are near mirror images, so which one holds the deeper low or
                 the higher high differs by subject, and the stride phase alone is bimodal across subjects; memo 131). It is a
                 point fixed in the pelvis, not the centre of mass. The hip-centre midpoint's peak-to-peak (retarget.dataset_hip_mid_lab, the
                 point gait.py roots the model at) is a sensitivity.
  heel lift      the phase at which the right heel marker first rises HEEL_RISE_M above its lowest point in single support (the grid
                 points from the contralateral toe-off, contra_to_phase, to toe-off), searched forward from that lowest point and
                 interpolated linearly between grid points; and that phase minus the contralateral heel strike and minus toe-off. Also at
                 half and double the rise, and at the rise from the lowest point over all of stance (sensitivities). A stride that never
                 rises is an error, never a dropped stride. Why single support (Joe's choice at memo 131, after the first build): the
                 posterior heel marker is lowest at the heel-strike instant and climbs 7 to 12 mm as the foot rolls flat about the heel,
                 so measured from all of stance a 10 mm rise is crossed during that roll at 1.4 m/s, not at heel-off.

HEEL_RISE_M = 10 mm, chosen before any lift was computed. The concern is marker noise and marker motion that is not heel rise: optical marker
noise on a treadmill is of order 1 mm (belt vibration, soft-tissue and shoe motion), and the posterior heel marker moves a few mm in flat
stance as the heel pad loads and the foot rolls. 10 mm is about ten times the noise and above that motion, and small against the heel's
rise by toe-off (several centimetres), so it marks the start of the rise and not the noise. 5 and 20 mm bracket it.

Scaling (Hof 1996, Gait & Posture 4:222-223), as memo 128: per subject, each quantity is fitted against v^ = v / sqrt(g L) over the subject's
speeds with a least-squares straight line and evaluated at Freyja's v^ for each target speed. Angles and phases are dimensionless and used as
they come out; lengths are fitted as x / L and multiplied back by Freyja's L. Each phase point of the curves is fitted the same way. L is the
hip-to-ankle length, SUBJECT_LEG_FRACTION x stature for a subject and the model's at the neutral pose for Freyja. The band across subjects is
the mean, the sample SD (ddof 1) and mean +/- 2 SD, for every subject and without the gait spec's offset and pitch-flagged subjects; the
unscaled values (each subject's own at the nominal speed) beside it. Memo 128's guard runs first: if Freyja's v^ at a target speed is outside
the range of v^ the subjects walked, the build stops (gait_spatiotemporal.ExtrapolationError) and writes nothing; where it is outside one
subject's own range, the file says by how much. Piecewise-linear interpolation through each subject's own points (memo 128's finding 1) is a
sensitivity, never the band.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gait_spatiotemporal as gs  # noqa: E402
import retarget  # noqa: E402
import runrecord  # noqa: E402
import simrun  # noqa: E402

GENERATED_BY = "sim/scripts/gait_kinematics.py extract"
SCHEMA = "walk-kinematics/1"
SPEC_FILE = gs.SPEC_FILE
MANIFEST_FILE = gs.MANIFEST_FILE
PROCESSED_DIR = gs.PROCESSED_DIR
MAPPING_FILE = REPO / "sim" / "scenarios" / "gait" / "camargo_mapping.yaml"
OUT_FILE = REPO / "sim" / "benchmarks" / "walk_kinematics.json"
TARGETS = gs.TARGETS
HEEL_RISE_M = 0.010  # m, the heel-lift rise; why in the module docstring. Chosen before any lift was computed
LOADING_WINDOW = (0.0, 0.25)  # phase, the loading response the knee's loading peak is taken in (the prompt's window)
N_PHASE = 101
PHASE = np.linspace(0.0, 1.0, N_PHASE)
ATTRIBUTION = gs.ATTRIBUTION

SCALARS = ("knee_hs_deg", "knee_loading_peak_deg", "knee_loading_peak_phase", "knee_stance_min_deg", "knee_stance_min_phase",
           "knee_toe_off_deg", "knee_swing_peak_deg", "knee_swing_peak_phase", "toe_off_phase", "contra_hs_phase",
           "pelvis_ptp_m", "pelvis_low_phase", "pelvis_high_phase", "pelvis_low_after_hs_phase", "pelvis_high_after_hs_phase",
           "pelvis_right_step_low_phase", "pelvis_right_step_high_phase",
           "pelvis_left_step_low_phase", "pelvis_left_step_high_phase", "heel_lift_phase", "heel_lift_minus_contra_hs",
           "heel_lift_minus_toe_off")
HEEL_SENSITIVITIES = ("half", "double", "stance_reference")
SENSITIVITY_SCALARS = ("hip_mid_ptp_m",) + tuple(f"heel_lift_{k}_{q}" for k in HEEL_SENSITIVITIES
                                                  for q in ("phase", "minus_contra_hs", "minus_toe_off"))
HEEL_REFERENCE = ("single support: the lowest heel-marker height on the grid points from the contralateral toe-off (contra_to_phase) to "
                  "toe-off (Joe's choice at memo 131, made after the literal whole-stance reference was seen to sit at the heel-strike "
                  "instant, below the flat foot; that reference is the stance_reference sensitivity)")
CURVES = ("knee_flexion_deg", "pelvis_height_m")
LENGTHS = {"pelvis_ptp_m", "hip_mid_ptp_m", "pelvis_height_m"}  # fitted as x / L, converted back with Freyja's L


# ------------------------------------------------------------------------------ axes and signs (pure)

def vertical_axis(mapping: dict) -> tuple:
    """(index, sign) of the lab axis that the mapping's lab_to_model sends to the model's vertical (z): lab y, +1, for Camargo."""
    row = np.asarray(mapping["frame"]["lab_to_model"], float)[2]
    i = int(np.argmax(np.abs(row)))
    if abs(abs(row[i]) - 1.0) > 1e-12 or np.count_nonzero(row) != 1:
        raise ValueError(f"lab_to_model's z row {row.tolist()} is not a signed lab axis")
    return i, float(np.sign(row[i]))


def knee_flexion(ik, mapping: dict):
    """(n, 101) right-knee flexion, deg, flexion positive: the mapping's sign times its dataset channel."""
    j = mapping["joints"]["knee_right"]
    return j["sign"] * np.asarray(ik, float)[:, :, retarget._channels().index(j["dataset"])]


def pelvis_vertical(ik, mapping: dict):
    """(n, 101) the OpenSim pelvis origin's height along the lab vertical, m."""
    up, sign = vertical_axis(mapping)
    return sign * np.asarray(ik, float)[:, :, retarget._channels().index(("pelvis_tx", "pelvis_ty", "pelvis_tz")[up])]


# ------------------------------------------------------------------------------ per stride (pure)

def _upto(p):
    """Index of the last grid point at or before phase p."""
    return int(np.searchsorted(PHASE, p + 1e-12, side="right") - 1)


def _from(p):
    """Index of the first grid point at or after phase p."""
    return int(np.searchsorted(PHASE, p - 1e-12, side="left"))


def knee_measures(flex, toe_off_phase, contra_hs_phase) -> dict:
    """Per stride, the knee's five points (module docstring)."""
    flex = np.asarray(flex, float)
    out = {k: np.empty(len(flex)) for k in ("knee_hs_deg", "knee_loading_peak_deg", "knee_loading_peak_phase", "knee_stance_min_deg",
                                            "knee_stance_min_phase", "knee_toe_off_deg", "knee_swing_peak_deg", "knee_swing_peak_phase")}
    out["knee_stance_min_at_window_end"] = np.zeros(len(flex), bool)
    lo, hi = _from(LOADING_WINDOW[0]), _upto(LOADING_WINDOW[1])
    for i, (f, to, chs) in enumerate(zip(flex, np.asarray(toe_off_phase, float), np.asarray(contra_hs_phase, float))):
        pk = lo + int(np.argmax(f[lo:hi + 1]))
        end = _upto(chs)
        if end < pk:
            raise ValueError(f"stride {i}: the contralateral heel strike ({chs:.3f}) is before the loading peak ({PHASE[pk]:.2f})")
        mn = pk + int(np.argmin(f[pk:end + 1]))
        sw = _from(to) + int(np.argmax(f[_from(to):]))
        out["knee_hs_deg"][i] = f[0]
        out["knee_loading_peak_deg"][i], out["knee_loading_peak_phase"][i] = f[pk], PHASE[pk]
        out["knee_stance_min_deg"][i], out["knee_stance_min_phase"][i] = f[mn], PHASE[mn]
        out["knee_stance_min_at_window_end"][i] = mn == end
        out["knee_toe_off_deg"][i] = np.interp(to, PHASE, f)
        out["knee_swing_peak_deg"][i], out["knee_swing_peak_phase"][i] = f[sw], PHASE[sw]
    return out


def pelvis_measures(y, contra_hs_phase) -> dict:
    """Per stride: peak-to-peak, the curve with the stride's mean removed, and the phases of each step's low and high."""
    y = np.asarray(y, float)
    out = {"pelvis_ptp_m": np.ptp(y, axis=1), "curve": y - y.mean(axis=1, keepdims=True), "closure_m": y[:, -1] - y[:, 0]}
    for k in ("right_step_low", "right_step_high", "left_step_low", "left_step_high"):
        out[f"pelvis_{k}_phase"] = np.empty(len(y))
    for i, (c, chs) in enumerate(zip(y, np.asarray(contra_hs_phase, float))):
        r, l0 = _upto(chs), _from(chs)
        out["pelvis_right_step_low_phase"][i] = PHASE[int(np.argmin(c[:r + 1]))]
        out["pelvis_right_step_high_phase"][i] = PHASE[int(np.argmax(c[:r + 1]))]
        out["pelvis_left_step_low_phase"][i] = PHASE[l0 + int(np.argmin(c[l0:]))]
        out["pelvis_left_step_high_phase"][i] = PHASE[l0 + int(np.argmax(c[l0:]))]
    return out


def curve_extremes(curve) -> dict:
    c = np.asarray(curve, float)
    return {"low_phase": float(PHASE[int(np.argmin(c))]), "high_phase": float(PHASE[int(np.argmax(c))])}


def heel_lift_phase(heel_y, start_phase, toe_off_phase, rise_m):
    """Per stride, the phase at which the heel marker first rises rise_m above its lowest point on the grid points from start_phase to
    toe-off, searched forward from that point, linear between grid points. start_phase is the contralateral toe-off for the band (single
    support) and 0 for the literal stance reference (a sensitivity)."""
    out = np.empty(len(heel_y))
    for i, (y, s0, to) in enumerate(zip(np.asarray(heel_y, float), np.asarray(start_phase, float), np.asarray(toe_off_phase, float))):
        a = _from(s0)
        k = a + int(np.argmin(y[a:_upto(to) + 1]))
        thr = y[k] + rise_m
        above = np.nonzero(y[k:] >= thr)[0]
        if not above.size:
            raise ValueError(f"stride {i}: the heel never rises {rise_m * 1000:.1f} mm above its lowest stance height")
        j = k + int(above[0])
        out[i] = PHASE[j - 1] + (thr - y[j - 1]) / (y[j] - y[j - 1]) * (PHASE[j] - PHASE[j - 1])
    return out


def subject_speed(strides: dict, mapping: dict, *, hip_in_pelvis_os) -> dict:
    """One subject at one speed: the stride count, the subject means of SCALARS and SENSITIVITY_SCALARS, the mean curves, and diagnostics."""
    ik, to, chs = strides["ik"], np.asarray(strides["toe_off_phase"], float), np.asarray(strides["contra_hs_phase"], float)
    up, sign = vertical_axis(mapping)
    flex = knee_flexion(ik, mapping)
    knee = knee_measures(flex, to, chs)
    pel = pelvis_measures(pelvis_vertical(ik, mapping), chs)
    heel = sign * np.asarray(strides["foot_markers"], float)[:, :, 0, 0, up]
    hip = sign * np.array([retarget.dataset_hip_mid_lab(ik[i], hip_in_pelvis_os)[:, up] for i in range(len(ik))])
    per = {k: v for k, v in knee.items() if k != "knee_stance_min_at_window_end"}
    per.update({k: pel[k] for k in pel if k.endswith("_phase") or k == "pelvis_ptp_m"})
    per.update(toe_off_phase=to, contra_hs_phase=chs, hip_mid_ptp_m=np.ptp(hip, axis=1))
    cto = np.asarray(strides["contra_to_phase"], float)
    for key, start, r in (("", cto, HEEL_RISE_M), ("half_", cto, HEEL_RISE_M / 2), ("double_", cto, HEEL_RISE_M * 2),
                          ("stance_reference_", np.zeros(len(ik)), HEEL_RISE_M)):
        lift = heel_lift_phase(heel, start, to, r)
        per[f"heel_lift_{key}phase"], per[f"heel_lift_{key}minus_contra_hs"], per[f"heel_lift_{key}minus_toe_off"] = lift, lift - chs, lift - to
    curves = {"knee_flexion_deg": flex.mean(axis=0), "pelvis_height_m": pel["curve"].mean(axis=0)}
    scalars = {k: float(np.mean(per[k])) for k in SCALARS + SENSITIVITY_SCALARS if k in per}
    ext = curve_extremes(curves["pelvis_height_m"])
    scalars.update({f"pelvis_{k}": v for k, v in ext.items()})
    # the same extremes measured from the heel strike before them (right at 0, left at the mean contra_hs_phase): the two steps are near
    # mirror images, so which step holds the deeper low or the higher high differs by subject, and the phase alone is bimodal
    after = lambda p: p - float(np.mean(chs)) if p >= float(np.mean(chs)) else p
    scalars.update(pelvis_low_after_hs_phase=after(ext["low_phase"]), pelvis_high_after_hs_phase=after(ext["high_phase"]))
    sd = lambda a: float(np.std(a, ddof=1)) if len(a) > 1 else 0.0
    return {"n": int(len(ik)), "scalars": scalars, "curves": {k: v.tolist() for k, v in curves.items()},
            "diagnostics": {"knee_stance_min_at_window_end": int(knee["knee_stance_min_at_window_end"].sum()),
                            "pelvis_closure_abs_mean_m": float(np.mean(np.abs(pel["closure_m"]))),
                            "heel_climb_to_flat_m": float(np.mean([y[_from(c):_upto(t) + 1].min() - y[0]
                                                                   for y, c, t in zip(heel, cto, to)])),
                            "knee_stance_min_sd_deg": sd(knee["knee_stance_min_deg"]),
                            "pelvis_ptp_sd_m": sd(pel["pelvis_ptp_m"])}}


# ------------------------------------------------------------------------------ the reference (pure)

def _fit_eval(x, y, xq, form="line"):
    if form == "piecewise":
        return gs.interp_linear(x, y, xq)
    a, b = gs.fit_line(x, y)
    return a + b * xq


def _curve_band(curves) -> dict:
    a = np.asarray(curves, float)
    mean = a.mean(axis=0)
    sd = a.std(axis=0, ddof=1) if len(a) > 1 else np.zeros(a.shape[1])
    return {"n": int(len(a)), "mean": mean.tolist(), "sd": sd.tolist(), "lo": (mean - 2 * sd).tolist(), "hi": (mean + 2 * sd).tolist()}


def reference(subjects: dict, leg_F: float, *, exclusions: dict, targets=TARGETS) -> dict:
    """Per-subject fits and the bands at Freyja's leg length leg_F (m). subjects: {name: {"height_m", "speeds": {speed: subject_speed}}}."""
    per, piece = {}, {}
    for name in sorted(subjects):
        sub = subjects[name]
        L = retarget.SUBJECT_LEG_FRACTION * sub["height_m"]
        speeds = sorted(sub["speeds"], key=float)
        if len(speeds) < 2:
            raise ValueError(f"{name}: {len(speeds)} speed(s); a fit needs two")
        x = np.array([gs.v_hat(float(sp), L) for sp in speeds])
        norm = lambda q: (1.0 / L) if q in LENGTHS else 1.0
        back = lambda q: leg_F if q in LENGTHS else 1.0
        ys = {q: [sub["speeds"][s]["scalars"][q] * norm(q) for s in speeds] for q in SCALARS + SENSITIVITY_SCALARS}
        cs = {c: np.array([sub["speeds"][s]["curves"][c] for s in speeds]) * norm(c) for c in CURVES}
        scaled, scurves, piece[name] = {}, {}, {}
        for sp in targets:
            xq = gs.v_hat(float(sp), leg_F)
            scaled[sp] = {q: _fit_eval(x, y, xq) * back(q) for q, y in ys.items()}
            piece[name][sp] = {q: _fit_eval(x, ys[q], xq, "piecewise") * back(q) for q in SCALARS}
            scurves[sp] = {c: [_fit_eval(x, cs[c][:, k], xq) * back(c) for k in range(N_PHASE)] for c in CURVES}
        resid = {}
        for q in SCALARS:
            a, b = gs.fit_line(x, ys[q])
            resid[q] = dict(zip(speeds, (np.asarray(ys[q]) - (a + b * x)).tolist()))
        per[name] = {"height_m": sub["height_m"], "leg_m": L, "v_hat": dict(zip(speeds, x.tolist())),
                     "n": {s: sub["speeds"][s]["n"] for s in speeds},
                     "unscaled": {s: sub["speeds"][s]["scalars"] for s in speeds},
                     "unscaled_curves": {s: sub["speeds"][s]["curves"] for s in speeds},
                     "diagnostics": {s: sub["speeds"][s]["diagnostics"] for s in speeds},
                     "scaled": scaled, "scaled_curves": scurves, "line_residual": resid}
    sets = {"all": set()}
    if "offset" in exclusions:
        sets["without_offset"] = set(exclusions["offset"])
    if "pitch_flagged" in exclusions:
        sets["without_pitch_flagged"] = set(exclusions["pitch_flagged"])
    bands, curve_bands = {}, {}
    for sp in targets:
        bands[sp], curve_bands[sp] = {}, {}
        for key, drop in sets.items():
            names = [n for n in per if n not in drop]
            bands[sp][key] = {"subjects": names,
                              "scaled": {q: gs.band([per[n]["scaled"][sp][q] for n in names]) for q in SCALARS},
                              "unscaled": {q: gs.band([per[n]["unscaled"][sp][q] for n in names]) for q in SCALARS}}
            curve_bands[sp][key] = {"scaled": {c: _curve_band([per[n]["scaled_curves"][sp][c] for n in names]) for c in CURVES},
                                    "unscaled": {c: _curve_band([per[n]["unscaled_curves"][sp][c] for n in names]) for c in CURVES}}
    names = list(per)
    both = lambda q, sp: {"scaled": gs.band([per[n]["scaled"][sp][q] for n in names]),
                          "unscaled": gs.band([per[n]["unscaled"][sp][q] for n in names])}
    sensitivity = {
        "note": ("every subject. hip_mid_ptp_m: the hip-centre midpoint's peak-to-peak in place of the pelvis origin's. heel_rise: the heel "
                 "lift at half and double heel_rise_m, and at heel_rise_m from the lowest point over all of stance (stance_reference). "
                 "piecewise_linear: each subject's own points interpolated in place of the line. "
                 "line_residual_mean: measured minus line at each speed, the subject mean"),
        "hip_mid_ptp_m": {sp: both("hip_mid_ptp_m", sp) for sp in targets},
        "heel_rise": {k: {sp: {kind: {f"heel_lift_{q}": both(f"heel_lift_{k}_{q}", sp)[kind]
                                      for q in ("phase", "minus_contra_hs", "minus_toe_off")} for kind in ("scaled", "unscaled")}
                          for sp in targets} for k in HEEL_SENSITIVITIES},
        "piecewise_linear": {sp: {q: {k: gs.band([piece[n][sp][q] for n in names])[k] for k in ("mean", "sd")} for q in SCALARS}
                             for sp in targets},
        "line_residual_mean": {q: {s: float(np.mean([per[n]["line_residual"][q][s] for n in names])) for s in per[names[0]]["line_residual"][q]}
                               for q in SCALARS},
    }
    return {"subjects": per, "bands": bands, "curve_bands": curve_bands, "sensitivity": sensitivity,
            "freyja_v_hat": {sp: gs.v_hat(float(sp), leg_F) for sp in targets}}


# ------------------------------------------------------------------------------ the data and the file

def load_subjects(manifest: dict, processed: Path, speeds, mapping: dict) -> dict:
    out = {}
    for name in sorted(manifest["subjects"]):
        z = np.load(Path(processed) / f"{name}.npz")
        out[name] = {"height_m": float(manifest["subjects"][name]["height_m"]), "speeds": {}}
        for sp in speeds:
            if f"{sp}_ik" in z.files and len(z[f"{sp}_ik"]):
                st = {k: z[f"{sp}_{k}"] for k in ("ik", "toe_off_phase", "contra_hs_phase", "contra_to_phase", "foot_markers")}
                out[name]["speeds"][sp] = subject_speed(st, mapping, hip_in_pelvis_os=np.asarray(z["hip_in_pelvis_os_m"], float))
    return out


NOT_EXTRACTED = [{"quantity": "quiet_stand_knee",
                  "why": "the processed arrays reduce the static trials to pelvis numbers (static_pelvis_pitch_deg, static_pelvis_roll_deg, "
                         "static_dumas_tilt_deg); no static knee angle is stored",
                  "needs": "the knee_angle_r and knee_angle_l channels of each subject's static/ik trial in the raw archives, averaged over "
                           "the trial: an ingest change (locked here) or a separate read of the raw files on the PC"}]


def build(*, manifest_path=None, processed=None, spec_path=None, model_path=None, mapping_path=None) -> dict:
    import mujoco
    manifest_path, spec_path = Path(manifest_path or MANIFEST_FILE), Path(spec_path or SPEC_FILE)
    processed, model_path = Path(processed or PROCESSED_DIR), Path(model_path or simrun.MODEL_FILE)
    mapping_path = Path(mapping_path or MAPPING_FILE)
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    mapping = yaml.safe_load(mapping_path.read_text(encoding="utf-8"))
    speeds = [str(s) for s in spec["speeds_mps"]]
    missing = [sp for sp in TARGETS if sp not in speeds]
    if missing:
        raise ValueError(f"target speed(s) {missing} are not in the gait spec's speeds {speeds}")
    exclusions = {"offset": sorted(spec.get("offset_subjects") or []), "pitch_flagged": sorted(spec.get("pitch_flag_subjects") or [])}
    hip_ankle, _ = gs.freyja_legs(mujoco.MjModel.from_xml_path(str(model_path)))
    # memo 128's guard and per-subject report, unchanged: it raises ExtrapolationError before anything is computed or written
    extrapolation = gs.reference(gs.load_subjects(manifest, processed, speeds), hip_ankle, exclusions=exclusions)["extrapolation"]
    ref = reference(load_subjects(manifest, processed, speeds, mapping), hip_ankle, exclusions=exclusions)
    up, sign = vertical_axis(mapping)
    legs = [s["leg_m"] for s in ref["subjects"].values()]
    return gs._round({
        "attribution": ATTRIBUTION,
        "bands": ref["bands"],
        "curve_bands": ref["curve_bands"],
        "dataset_manifest_sha256": runrecord.sha256_file(manifest_path),
        "definitions": {
            "phase": "fraction of the stride from right heel strike, the ingest's 101-point grid; right limb throughout",
            "knee": "flexion positive, deg (the mapping's sign -1 on knee_angle_r); per stride, then the subject mean",
            "knee_loading_peak": f"largest flexion on the grid points in phases {LOADING_WINDOW[0]} to {LOADING_WINDOW[1]}",
            "knee_stance_min": "smallest flexion on the grid points from the loading peak to the last at or before contra_hs_phase; "
                               "diagnostics count the strides where it falls on that last point",
            "knee_toe_off": "flexion at toe_off_phase, linear between grid points",
            "knee_swing_peak": "largest flexion on the grid points at or after toe_off_phase",
            "pelvis": f"the OpenSim pelvis origin along lab axis {'xyz'[up]} (sign {sign:+.0f}), the lab vertical by the mapping's "
                      "lab_to_model; not the centre of mass. ptp per stride; the curve with each stride's mean removed; step lows and highs "
                      "per stride within right heel strike to contra_hs_phase and contra_hs_phase to the next right heel strike; "
                      "pelvis_low_phase and pelvis_high_phase from the subject's mean curve, and the same measured from the heel strike "
                      "before them (pelvis_low_after_hs_phase, pelvis_high_after_hs_phase; the left one at the mean contra_hs_phase)",
            "heel_lift": "first phase the right heel marker is heel_rise_m above its lowest point in single support (contra_to_phase to "
                         "toe-off), searched forward from it, linear between grid points; minus contra_hs_phase and minus toe_off_phase",
            "scaling": "Hof 1996: v^ = v / sqrt(g L); angles and phases as they come out; lengths fitted as x / L and times Freyja's L; "
                       "L hip-to-ankle; g 9.81",
            "fit": "per subject, a least-squares straight line against v^ over the subject's speeds, evaluated at Freyja's v^; each "
                   "phase point of the curves the same way",
            "band": "across subjects: mean, sample SD (ddof 1), lo = mean - 2 SD, hi = mean + 2 SD",
            "unscaled": "each subject's own mean at the nominal speed",
        },
        "exclusions": exclusions,
        "extrapolation": extrapolation,
        "freyja": {"leg_hip_ankle_m": hip_ankle, "v_hat": ref["freyja_v_hat"]},
        "generated_by": GENERATED_BY,
        "heel_reference": HEEL_REFERENCE,
        "heel_rise_m": {"chosen": HEEL_RISE_M, "half": HEEL_RISE_M / 2, "double": HEEL_RISE_M * 2},
        "inputs": gs.inputs_hash([Path(__file__), Path(gs.__file__), REPO / "sim" / "scripts" / "retarget.py", manifest_path, spec_path,
                                  mapping_path, model_path]),
        "model_sha256": runrecord.sha256_file(model_path),
        "not_extracted": NOT_EXTRACTED,
        "schema": SCHEMA,
        "sensitivity": ref["sensitivity"],
        "speeds_mps": speeds,
        "subject_legs_m": {"min": min(legs), "max": max(legs), "mean": float(np.mean(legs))},
        "subjects": ref["subjects"],
        "targets_mps": list(TARGETS),
        "vertical_axis": {"lab_axis": "xyz"[up], "pelvis_channel": ("pelvis_tx", "pelvis_ty", "pelvis_tz")[up], "sign": sign},
    })


_LIST = "@@numbers@@"


def _inline(x):
    """Each list of numbers becomes one marked string, so the file keeps a curve on one line."""
    if isinstance(x, dict):
        return {k: _inline(v) for k, v in x.items()}
    if isinstance(x, list):
        if x and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in x):
            return _LIST + json.dumps(x, allow_nan=False)
        return [_inline(v) for v in x]
    return x


def dumps(obj) -> str:
    s = json.dumps(_inline(obj), indent=1, sort_keys=True, allow_nan=False)
    return re.sub('"' + _LIST + r'(\[[^"]*\])"', r"\1", s) + "\n"


# ------------------------------------------------------------------------------ the figures

INK, INK2, GRID, SCALED, UNSCALED, SHADE = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230", "#f2f2f2"  # memo 128's slots 1, 2


def figure(obj: dict, path, *, which="knee") -> Path:
    """The band (mean +/- 2 SD, every subject) over the stride at each target speed, scaled to Freyja, with the unscaled mean dashed and
    stance (heel strike to the scaled mean toe-off) shaded. which: knee (deg) or pelvis (mm, scaled to Freyja's leg)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    curve, k = {"knee": ("knee_flexion_deg", 1.0), "pelvis": ("pelvis_height_m", 1000.0)}[which]
    L_F = obj["freyja"]["leg_hip_ankle_m"]
    ph = np.linspace(0, 100, N_PHASE)
    fig, axes = plt.subplots(1, len(obj["targets_mps"]), figsize=(9.6, 4.4), dpi=110, sharey=True)
    axes = np.atleast_1d(axes)
    for ax, sp in zip(axes, obj["targets_mps"]):
        cb = obj["curve_bands"][sp]["all"]
        sc, un = cb["scaled"][curve], cb["unscaled"][curve]
        b = obj["bands"][sp]["all"]["scaled"]
        to = b["toe_off_phase"]["mean"] * 100
        ax.axvspan(0, to, color=SHADE, zorder=0, lw=0)
        for x0, x1, word in ((0, to, "stance"), (to, 100, "swing")):
            ax.text((x0 + x1) / 2, 0.98, word, transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8, color=INK2)
        ax.fill_between(ph, np.array(sc["lo"]) * k, np.array(sc["hi"]) * k, color=SCALED, alpha=0.18, lw=0, zorder=1,
                        label="scaled to Freyja, mean +/- 2 SD")
        ax.plot(ph, np.array(sc["mean"]) * k, color=SCALED, lw=2, zorder=3, label="scaled to Freyja, mean")
        ax.plot(ph, np.array(un["mean"]) * k, color=UNSCALED, lw=2, ls=(0, (4, 2)), zorder=2, label="subjects as walked, mean")
        if which == "knee":
            x, y = b["knee_stance_min_phase"]["mean"] * 100, b["knee_stance_min_deg"]["mean"]
            ax.scatter([x], [y], s=40, color=SCALED, edgecolors="white", linewidths=2, zorder=4)
            ax.annotate(f"straightest {y:.1f} deg (stride mean)", (x, y), xytext=(0, -16), textcoords="offset points", ha="center",
                        fontsize=8, color=INK)
        else:
            p = b["pelvis_ptp_m"]
            ax.text(0.02, 0.04, f"rise and fall per stride {p['mean'] * 1000:.1f} +/- {p['sd'] * 1000:.1f} mm (mean +/- SD)",
                    transform=ax.transAxes, fontsize=8, color=INK)
        ax.set_title(f"{sp} m/s (Freyja v^ {obj['freyja']['v_hat'][sp]:.3f})", fontsize=9, color=INK, loc="left")
        ax.set_xlabel("stride from right heel strike (%)", color=INK2)
        ax.set_xlim(0, 100)
        ax.grid(True, color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(INK2)
        ax.tick_params(colors=INK2, labelsize=8)
    axes[0].set_ylabel({"knee": "knee flexion (deg, flexion positive)", "pelvis": "pelvis height about its stride mean (mm)"}[which],
                       color=INK2)
    axes[0].legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0.0, 0.93))
    n = obj["bands"][obj["targets_mps"][0]]["all"]["scaled"]["knee_hs_deg"]["n"]
    what = {"knee": "Right knee flexion", "pelvis": "Pelvis origin height (OpenSim; not the centre of mass)"}[which]
    fig.suptitle(f"{what}, {n} Camargo subjects scaled to Freyja's leg (L = {L_F:.3f} m, Hof 1996)",
                 fontsize=9.5, color=INK, x=0.01, ha="left")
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
    f.add_argument("--which", choices=("knee", "pelvis"), default="knee")
    f.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "figure":
        print("wrote", figure(json.loads(OUT_FILE.read_text(encoding="utf-8")), Path(args.out), which=args.which))
        return 0
    obj = build()
    print(f"Freyja L {obj['freyja']['leg_hip_ankle_m']} m; v^ {obj['freyja']['v_hat']}")
    for sp in TARGETS:
        b = obj["bands"][sp]["all"]
        print(sp, " ".join(f"{q} {b['scaled'][q]['mean']} ({b['unscaled'][q]['mean']})" for q in
                           ("knee_stance_min_deg", "pelvis_ptp_m", "heel_lift_phase")))
    if args.write:
        OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(OUT_FILE, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(dumps(obj))
        print("wrote", OUT_FILE.relative_to(REPO) if OUT_FILE.is_relative_to(REPO) else OUT_FILE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
