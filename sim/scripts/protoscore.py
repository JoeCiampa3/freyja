"""
The walking scorecard (controller prototype brief 1, section 7 item 3): `fy proto scorecard <milestone>`.

It runs a walking gate's published case on one noise seed exactly as the gate does (proto.run_case: the scenario's controller,
gates.yaml's command, the frozen numerics of options.yaml), measures her walk over the gate's own speed window
(proto.walk_section: 2 m to 10 m at walk-0p5) and sets each number beside the human reference the repo tracks at the commanded
speed. Report only: it changes no gate's verdict and writes no gate result.

Her side (measure): contacts are the gates' own (protometrics.foot_contacts: 5 % of body weight, brief dips merged), a step
is a touchdown inside the window, cadence and mean speed are the gates' own functions (protometrics.cadence, mean_speed).
Step length is mean speed x time per step, which is how the dataset measures it (belt speed x step time); the footprint
distance (sole centre to sole centre along the start line at each landing) is stored beside it. Step width is the sideways
distance between the two sole centres at each landing, double support the share of the time from the first to the last
landing of the window with both feet in contact. The knee is read per stride (a foot's landing to its next) the way
walk_kinematics.json defines its five numbers, both legs, then averaged; her standing knee is the mean of both knees over the
last second before the command starts. Torques are over the window, the larger of the two sides.

The human side (load_references, build_rows), each band mean +/- 2 SD across subjects, Hof-scaled to her leg:
  step rows     gates.yaml references.walk_reference (walk_spatiotemporal.json), sensitivity.piecewise_linear.<speed>: the
                reading gates.yaml uses for its cadence band.
  knee, pelvis  walk_kinematics.json (memo 131), sensitivity.piecewise_linear.<speed>; "above the own standing knee" is derived
                here per subject, subjects.<id>.scaled.<speed>.<key> minus walk_static_knee.json (memo 134)
                subjects.<id>.standing.knee_flexion_r_deg, then mean +/- 2 SD across the subjects in both files.
  torques       gates.yaml references.torque_reference (gait_extract.json), results.<speed>.rigid.joints.<joint>_<side>
                .A_filtered.peak_torque_nm.all: per subject-stride the peak |torque| of her own model driven through that
                person's retargeted walk with the measured ground force scaled to her (gait.py method A_filtered); p95 and
                max across every subject-stride at that treadmill speed, the larger of left and right (as gates.yaml reads
                the maximum for torque_sanity_nm).
A reference file that is not there gives the row NOT_ON_BRANCH; a quantity the repo tracks no human number for (trunk pitch,
RMS torque) gives NO_REFERENCE. Nothing is invented.

Writes sim/benchmarks/proto_scorecard_<milestone>.json (schema proto-scorecard/1; sorted keys, floats to 7 significant
digits, no timestamps or absolute paths; `generated_by`, `inputs` as the gate result files hash them) and
docs/memos/memo129-assets/scorecard_<milestone>.png. --dev writes both under .fy-cache/proto/ instead.

    fy proto scorecard <milestone> [--seed N] [--dev] [--out DIR] [--reference-dir DIR]
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np

import proto
import protometrics as pm
import protoresult as pr

REPO = proto.REPO
SCHEMA = "proto-scorecard/1"
GENERATED_BY = "fy proto scorecard"
NOT_ON_BRANCH = "reference not on this branch"
NO_REFERENCE = "no reference on this branch"         # the repo tracks no human number for this quantity
GROUPS = ("Step", "Trunk", "Knee and hips", "Joint torques")
LEG_JOINTS = ("hip_fe", "hip_aa", "hip_ier", "knee", "ankle_pdflex", "ankle_ie")
BAND_SD = 2.0                                        # gates.yaml references: "mean +/- 2 SD"
LOADING_PHASE = 0.25                                 # walk_kinematics.json definitions.knee_loading_peak: phases 0.0 to 0.25
STANDING_S = 1.0                                     # her standing knee: this long before the command starts
TORQUE_METHOD = "A_filtered"                         # gates.yaml references.torque_reference
KINEMATICS_FILE = "sim/benchmarks/walk_kinematics.json"       # memo 131; on main, read when present
STATIC_KNEE_FILE = "sim/benchmarks/walk_static_knee.json"     # memo 134; on main, read when present
KNEE_ROWS = (("hs", "knee_hs_deg", "Knee bend when the foot lands"),
             ("loading_peak", "knee_loading_peak_deg", "Largest knee bend just after landing"),
             ("stance_min", "knee_stance_min_deg", "Stance knee at its straightest"),
             ("toe_off", "knee_toe_off_deg", "Knee bend when the foot leaves the ground"),
             ("swing_peak", "knee_swing_peak_deg", "Largest knee bend while the leg swings"))
JOINT_LABELS = {"hip_fe": "Hip, swinging the leg forward and back", "hip_aa": "Hip, moving the leg sideways",
                "hip_ier": "Hip, twisting the leg", "knee": "Knee", "ankle_pdflex": "Ankle, pushing the foot down and up",
                "ankle_ie": "Ankle, rolling the foot sideways"}


# ------------------------------------------------------------------------------ her walk (pure: a trace in, numbers out)

def _other(side) -> str:
    return "left" if side == "right" else "right"


def step_events(trace, start_s, end_s) -> list:
    """The landings inside [start_s, end_s], in time order: the start of every contact episode of either foot by the gates' own
    contact rule (protometrics.foot_contacts), as protometrics.touchdowns counts them. Each: {"t", "side", "i" (its step of the
    trace), "toe_off_i", "toe_off_t" (the first step after that contact; None when the run ends first)}."""
    t = trace["t"]
    out = []
    for side in pm.SIDES:
        for a, b, cut_start, cut_end in pm.foot_contacts(trace, side):
            if cut_start or not (start_s <= float(t[a]) <= end_s):
                continue
            out.append({"t": float(t[a]), "side": side, "i": int(a), "toe_off_i": None if cut_end else int(b),
                        "toe_off_t": None if cut_end else float(t[b])})
    return sorted(out, key=lambda e: (e["t"], e["side"]))


def contact_mask(trace, side) -> np.ndarray:
    m = np.zeros(len(trace["t"]), dtype=bool)
    for a, b, _, _ in pm.foot_contacts(trace, side):
        m[a:b] = True
    return m


def _knee_deg(trace, side) -> np.ndarray:
    return np.degrees(trace["q"][:, trace["joints"].index(f"knee_{side}")])


def _strides(events) -> list:
    """(side, landing, the same foot's next landing, the other foot's landing between them or None) for every stride."""
    out = []
    for side in pm.SIDES:
        mine = [e for e in events if e["side"] == side]
        for e0, e1 in zip(mine, mine[1:]):
            contra = next((e for e in events if e["side"] != side and e0["i"] < e["i"] < e1["i"]), None)
            out.append((side, e0, e1, contra))
    return out


def knee_measures(trace, events) -> dict:
    """The five knee numbers of walk_kinematics.json, per stride of either leg and then the mean over the strides (flexion
    positive, degrees): at the landing; the largest in the first LOADING_PHASE of the stride; the smallest from that peak to
    the other foot's landing; at toe-off; the largest from toe-off to the next landing. Also the knee half way through the
    stance (landing to toe-off). A stride without the other foot's landing or its own toe-off inside it is skipped and counted."""
    keys = ("hs_deg", "loading_peak_deg", "stance_min_deg", "toe_off_deg", "swing_peak_deg", "mid_stance_deg")
    rows = {s: [] for s in pm.SIDES}
    skipped = 0
    for side, e0, e1, contra in _strides(events):
        i0, i1, toe = e0["i"], e1["i"], e0["toe_off_i"]
        if contra is None or toe is None or not (i0 < toe < i1):
            skipped += 1
            continue
        k = _knee_deg(trace, side)
        load_end = i0 + int(round(LOADING_PHASE * (i1 - i0)))
        i_peak = i0 + int(np.argmax(k[i0:load_end + 1]))
        rows[side].append((k[i0], k[i_peak], k[i_peak:max(contra["i"], i_peak) + 1].min(), k[toe], k[toe:i1].max(), k[(i0 + toe) // 2]))
    both = rows["right"] + rows["left"]

    def mean(rs):
        return {key: (float(np.mean([r[j] for r in rs])) if rs else None) for j, key in enumerate(keys)}
    return {**mean(both), "strides": len(both), "strides_skipped": skipped, "by_side": {s: {**mean(rows[s]), "strides": len(rows[s])} for s in pm.SIDES}}


def measure(trace, case, gates, section_from_m=None) -> dict:
    """Her walk over the gate's own speed window. SI units, angles in degrees."""
    a, b = proto.walk_section(case, section_from_m)
    t0, t1 = (None, None) if a is None else (pm._crossing(trace, a), pm._crossing(trace, b))
    if t0 is None or t1 is None or t1 <= t0:
        raise proto.ProtoError("the walk never covered the gate's speed window: no scorecard")
    t = trace["t"]
    win = (t >= t0) & (t <= t1)
    events = step_events(trace, t0, t1)
    if len(events) < 3:
        raise proto.ProtoError("fewer than three landings in the gate's speed window: no scorecard")
    speed = pm.mean_speed(trace, a, b, [0.0, math.inf])["value"]
    cadence = pm.cadence(trace, a, b)["value"]
    steps = len(events) - 1
    step_time = (events[-1]["t"] - events[0]["t"]) / steps
    length, width = [], []
    for e in events[1:]:
        d = trace["feet"][e["side"]]["centre_xy"][e["i"]] - trace["feet"][_other(e["side"])]["centre_xy"][e["i"]]
        length.append(float(d[0]))
        width.append(abs(float(d[1])))
    whole = slice(events[0]["i"], events[-1]["i"])
    both = contact_mask(trace, "right")[whole] & contact_mask(trace, "left")[whole]
    stand_s = float(case["command"]["stand_s"])
    standing = (t >= max(0.0, stand_s - STANDING_S) - 1e-12) & (t < stand_s - 1e-12)
    knees = {s: float(_knee_deg(trace, s)[standing].mean()) for s in pm.SIDES} if standing.any() else {s: None for s in pm.SIDES}
    pitch = np.degrees(trace["trunk_pitch"])
    strides = _strides(events)
    torque = {}
    for j in LEG_JOINTS:
        per = {}
        for s in pm.SIDES:
            tau = trace["tau"][win, trace["joints"].index(f"{j}_{s}")]
            per[s] = (float(np.max(np.abs(tau))), float(np.sqrt(np.mean(tau ** 2))))
        ps, rs = max(pm.SIDES, key=lambda s: per[s][0]), max(pm.SIDES, key=lambda s: per[s][1])
        col = np.abs(trace["tau"][:, trace["joints"].index(f"{j}_{ps}")])
        stride_peaks = [float(col[e0["i"]:e1["i"]].max()) for side, e0, e1, _ in strides if side == ps]      # is the peak one spike, or every stride?
        torque[j] = {"peak_nm": per[ps][0], "peak_side": ps, "rms_nm": per[rs][1], "rms_side": rs,
                     "stride_peak_median_nm": float(np.median(stride_peaks)) if stride_peaks else None}
    return {
        "window": {"from_m": float(a), "to_m": float(b), "start_s": float(t0), "end_s": float(t1)},
        "mean_speed_mps": speed, "cadence_spm": cadence, "touchdowns": len(events), "steps": steps, "step_time_s": step_time,
        "same_foot_twice": sum(1 for e0, e1 in zip(events, events[1:]) if e0["side"] == e1["side"]),
        "step_length_m": speed * step_time,
        "step_length_footprint_mean_m": float(np.mean(length)), "step_length_footprint_median_m": float(np.median(length)),
        "step_length_footprint_min_m": float(np.min(length)), "step_length_footprint_max_m": float(np.max(length)),
        "step_width_m": float(np.mean(width)), "step_width_median_m": float(np.median(width)),
        "double_support_frac": float(both.mean()),
        "standing_knee_deg": None if knees["right"] is None else 0.5 * (knees["right"] + knees["left"]), "standing_knee_by_side_deg": knees,
        "knee": knee_measures(trace, events),
        "pelvis_ptp_stride_m": float(np.mean([np.ptp(trace["pelvis_z"][e0["i"]:e1["i"] + 1]) for _, e0, e1, _ in strides])) if strides else None,
        "pelvis_ptp_step_m": float(np.mean([np.ptp(trace["pelvis_z"][e0["i"]:e1["i"] + 1]) for e0, e1 in zip(events, events[1:])])),
        "trunk": {"pitch_mean_deg": float(pitch[win].mean()), "pitch_range_deg": float(np.ptp(pitch[win])),
                  "pitch_swing_stride_deg": pm.trunk_pitch_swing(trace, a, b, math.inf)["value"],
                  "standing_pitch_deg": float(pitch[standing].mean()) if standing.any() else None},
        "torque": torque,
    }


# ------------------------------------------------------------------------------ inside or outside

def mark(value, lo, hi) -> dict:
    """{"mark": inside | outside | none, "outside_by"}: inside when lo <= value <= hi (both edges inside); outside_by is how far
    past the nearer edge (negative below the band); none when there is no value or no band."""
    if value is None or lo is None or hi is None:
        return {"mark": "none", "outside_by": 0.0}
    if value < lo:
        return {"mark": "outside", "outside_by": float(value - lo)}
    if value > hi:
        return {"mark": "outside", "outside_by": float(value - hi)}
    return {"mark": "inside", "outside_by": 0.0}


# ------------------------------------------------------------------------------ the references

def reference_files(gates) -> dict:
    """{name: repo-relative path}: the two files gates.yaml names, and the two of memos 131 and 134."""
    r = gates.get("references") or {}
    return {"walk_spatiotemporal": str(r.get("walk_reference", "sim/benchmarks/walk_spatiotemporal.json")).split()[0],
            "joint_torques": str(r.get("torque_reference", "sim/benchmarks/gait_extract.json")).split()[0],
            "walk_kinematics": KINEMATICS_FILE, "walk_static_knee": STATIC_KNEE_FILE}


def load_references(dirs, gates, root=REPO) -> dict:
    """{name: None when the file is in none of `dirs`, else {"data", "file", "path" (repo-relative, None outside the repo),
    "source" (the path, or the bare file name outside the repo), "sha256", "schema", "generated_by"}}. Each file is looked up by
    its name in the directories in order."""
    out = {}
    for name, rel in reference_files(gates).items():
        out[name] = None
        for d in dirs:
            p = Path(d) / Path(rel).name
            if not p.is_file():
                continue
            data = json.loads(p.read_text(encoding="utf-8"))
            try:
                path = p.resolve().relative_to(Path(root).resolve()).as_posix()
            except ValueError:
                path = None
            out[name] = {"data": data, "file": p.name, "path": path, "source": path or p.name, "sha256": pr.sha_lf(p),
                         "schema": data.get("schema"), "generated_by": data.get("generated_by")}
            break
    return out


def speed_key(gates, milestone) -> str:
    """The reference files' key of the milestone's commanded speed: 0.5 -> "0.5", 1.4 -> "1.4"."""
    return f"{float(gates['gates'][milestone]['command']['speed_mps']):g}"


def _get(data, *keys):
    for k in keys:
        if not isinstance(data, dict) or k not in data:
            return None
        data = data[k]
    return data


def _band(mean, sd, **meta) -> dict:
    return {"kind": "band", "mean": float(mean), "sd": float(sd), "lo": float(mean) - BAND_SD * float(sd), "hi": float(mean) + BAND_SD * float(sd),
            "p95": None, **meta}


def _piecewise_band(refs, name, speed, key) -> dict | None:
    """sensitivity.piecewise_linear.<speed>.<key> of a walk-spatiotemporal/1 or walk-kinematics/1 file as mean +/- 2 SD, or the
    file's line band (bands.<speed>.all.scaled.<key>) when it has no piecewise entry; None when it has neither."""
    ref = refs.get(name)
    if ref is None:
        return None
    line = _get(ref["data"], "bands", speed, "all", "scaled", key) or {}
    for path in (("sensitivity", "piecewise_linear", speed, key), ("bands", speed, "all", "scaled", key)):
        v = _get(ref["data"], *path)
        if isinstance(v, dict) and "mean" in v and "sd" in v:
            return _band(v["mean"], v["sd"], n=v.get("n", line.get("n")), source=ref["source"], key=".".join(path),
                         reading=f"mean +/- {BAND_SD:g} SD across subjects, Hof-scaled to her leg")
    return None


def spatiotemporal_band(refs, speed, key) -> dict | None:
    return _piecewise_band(refs, "walk_spatiotemporal", speed, key)


def kinematics_band(refs, speed, key) -> dict | None:
    return _piecewise_band(refs, "walk_kinematics", speed, key)


def above_standing_band(refs, speed, key) -> dict | None:
    """People's walking knee above each person's own standing knee: per subject subjects.<id>.scaled.<speed>.<key> of
    walk_kinematics.json minus subjects.<id>.standing.knee_flexion_r_deg of walk_static_knee.json (both the right knee),
    then mean +/- 2 SD (sample SD) across the subjects in both files. Derived here; neither file stores it at 0.5 m/s."""
    kin, static = refs.get("walk_kinematics"), refs.get("walk_static_knee")
    if kin is None or static is None:
        return None
    d = []
    for sid in sorted(set(kin["data"].get("subjects") or {}) & set(static["data"].get("subjects") or {})):
        walking = _get(kin["data"], "subjects", sid, "scaled", speed, key)
        standing = _get(static["data"], "subjects", sid, "standing", "knee_flexion_r_deg")
        if walking is not None and standing is not None:
            d.append(float(walking) - float(standing))
    if len(d) < 2:
        return None
    return _band(np.mean(d), np.std(d, ddof=1), n=len(d), source=f"{kin['source']} and {static['source']}",
                 key=f"subjects.<id>.scaled.{speed}.{key} minus subjects.<id>.standing.knee_flexion_r_deg",
                 reading=f"derived here per subject, then mean +/- {BAND_SD:g} SD across the subjects in both files")


def standing_band(refs) -> dict | None:
    static = refs.get("walk_static_knee")
    v = None if static is None else _get(static["data"], "summary", "standing", "knee_flexion_r_deg")
    if not isinstance(v, dict) or "mean" not in v or "sd" not in v:
        return None
    return _band(v["mean"], v["sd"], n=v.get("n"), median=v.get("median"), source=static["source"], key="summary.standing.knee_flexion_r_deg",
                 reading=f"people's right knee in their static trial by the dataset's knee zero, mean +/- {BAND_SD:g} SD across subjects")


def torque_ceiling(refs, speed, joint) -> dict | None:
    """The 95th percentile and the maximum of the per-stride peak torque at that treadmill speed, the larger of left and right."""
    ref = refs.get("joint_torques")
    if ref is None:
        return None
    cells = [_get(ref["data"], "results", speed, "rigid", "joints", f"{joint}_{s}", TORQUE_METHOD, "peak_torque_nm", "all") for s in pm.SIDES]
    if any(not isinstance(c, dict) or "p95" not in c or "max" not in c for c in cells):
        return None
    return {"kind": "ceiling", "mean": None, "sd": None, "lo": 0.0, "hi": max(float(c["max"]) for c in cells), "p95": max(float(c["p95"]) for c in cells),
            "n": _get(ref["data"], "results", speed, "rigid", "n_strides"), "source": ref["source"],
            "key": f"results.{speed}.rigid.joints.{joint}_<side>.{TORQUE_METHOD}.peak_torque_nm.all",
            "reading": "p95 and max, across every subject-stride at this treadmill speed, of the stride's peak |torque| on her model driven "
                       "through that person's retargeted walk; the larger of left and right"}


def _scaled(ref, factor) -> dict | None:
    if ref is None or factor == 1.0:
        return ref
    return {k: (v * factor if k in ("mean", "sd", "lo", "hi", "p95", "median") and v is not None else v) for k, v in ref.items()}


# ------------------------------------------------------------------------------ the rows

def _row(rid, group, label, unit, value, ref, missing, *, digits=1, gate=0, definition="", shown_with=None) -> dict:
    """One row. The value and the band are rounded as the file stores them before the mark is taken, so the stored numbers give
    the stored mark."""
    value = None if value is None else pr.rounded(float(value))
    ref = pr.rounded(ref) if ref else None
    m = mark(value, ref["lo"], ref["hi"]) if ref else mark(None, None, None)
    row = {"id": rid, "group": group, "label": label, "unit": unit, "digits": int(digits), "value": value, "reference": ref,
           "mark": m["mark"], "outside_by": m["outside_by"], "note": "" if ref else missing, "gate": int(gate), "definition": definition,
           "shown_with": shown_with}
    if ref and ref["kind"] == "ceiling" and ref.get("p95") is not None and value is not None:
        row["above_p95"] = int(value > ref["p95"])
    return row


def _missing(refs, names, speed) -> str:
    """Why a row has no band: a file is not on this branch, or the file has no entry at this speed."""
    names = [names] if isinstance(names, str) else list(names)
    if any(refs.get(n) is None for n in names):
        return NOT_ON_BRANCH
    return f"no {speed} m/s entry in {' or '.join(refs[n]['file'] for n in names)}"


def build_rows(her, refs, gates, milestone) -> list:
    """Every row of the scorecard, in figure order: her value, the human band at the commanded speed, inside or outside."""
    g = gates["gates"][milestone]
    speed = speed_key(gates, milestone)
    k, tr = her["knee"], her["trunk"]
    st = lambda key: spatiotemporal_band(refs, speed, key)        # noqa: E731
    miss_st = _missing(refs, "walk_spatiotemporal", speed)
    rows = [
        _row("cadence", "Step", "Steps per minute (cadence)" + (", gated at this milestone" if "cadence_spm" in g else ""), "steps/min",
             her["cadence_spm"], st("cadence_spm"), miss_st, gate="cadence_spm" in g,
             definition="protometrics.cadence over the window: 60 x (landings - 1) / (last landing - first landing)"),
        _row("step_length", "Step", "Step length (walking speed x time per step)", "m", her["step_length_m"], st("step_length_m"), miss_st, digits=3,
             definition="mean speed x mean time between landings, as the dataset measures it (belt speed x step time); the footprint "
                        "distances are in her.step_length_footprint_*"),
        _row("step_width", "Step", "Step width (sideways distance between the feet at landing)", "m", her["step_width_m"], st("step_width_m"), miss_st,
             digits=3, definition="mean over the landings of the distance across the start line between the two sole centres; the dataset "
                                  "measures heel marker to heel marker"),
        _row("double_support", "Step", "Share of the time with both feet on the ground", "%", 100.0 * her["double_support_frac"],
             _scaled(st("double_support_frac"), 100.0), miss_st,
             definition="steps with both feet in contact (protometrics.foot_contacts, the gates' rule) from the first to the last landing of the "
                        "window; the dataset counts both treadmill plates above its ingest's contact_force_n"),
        _row("trunk_pitch_mean", "Trunk", "Trunk lean forward, average over the walk", "deg", tr["pitch_mean_deg"], None, NO_REFERENCE,
             definition="mean pitch of the thorax's long axis from the vertical over the window, forward positive"),
        _row("trunk_pitch_range", "Trunk", "Trunk pitch, highest minus lowest over the walk", "deg", tr["pitch_range_deg"], None, NO_REFERENCE,
             definition="largest minus smallest thorax pitch over the window"),
    ]
    bound = g.get("trunk_pitch_peak_to_peak_deg")
    swing_ref = None if bound is None else {
        "kind": "ceiling", "mean": None, "sd": None, "lo": 0.0, "hi": float(bound), "p95": None, "n": None, "source": "sim/scenarios/proto/gates.yaml",
        "key": f"gates.{milestone}.trunk_pitch_peak_to_peak_deg", "reading": "the gate's sanity bound, not a human band"}
    rows.append(_row("trunk_pitch_swing", "Trunk", "Trunk pitch swing within one stride, the largest" + (", gated at this milestone" if bound is not None else ""),
                     "deg", tr["pitch_swing_stride_deg"], swing_ref, NO_REFERENCE, gate=bound is not None,
                     definition="protometrics.trunk_pitch_swing: the largest peak to peak within a stride of the window"))
    standing = her["standing_knee_deg"]
    rows.append(_row("knee_standing", "Knee and hips", "Knee bend while standing still, before the walk", "deg", standing, standing_band(refs),
                     _missing(refs, "walk_static_knee", speed),
                     definition=f"mean of both knees over the last {STANDING_S:g} s before the command starts; people: their static trial by the "
                                "dataset's knee zero"))
    for hk, key, label in KNEE_ROWS:
        v = k[f"{hk}_deg"]
        rows.append(_row(f"knee_{hk}", "Knee and hips", f"{label} (raw angle)", "deg", v, kinematics_band(refs, speed, key),
                         _missing(refs, "walk_kinematics", speed), definition=f"walk_kinematics.json {key}, per stride of either leg, then the mean"))
        rows.append(_row(f"knee_{hk}_above_standing", "Knee and hips", f"{label}, above the own standing knee", "deg",
                         None if v is None or standing is None else v - standing, above_standing_band(refs, speed, key),
                         _missing(refs, ("walk_kinematics", "walk_static_knee"), speed),
                         definition="the raw angle minus the standing knee: hers minus hers, each person's minus that person's"))
    rows.append(_row("pelvis_ptp", "Knee and hips", "Pelvis rise and fall within a stride (highest minus lowest)", "mm",
                     None if her["pelvis_ptp_stride_m"] is None else 1000.0 * her["pelvis_ptp_stride_m"],
                     _scaled(kinematics_band(refs, speed, "pelvis_ptp_m"), 1000.0), _missing(refs, "walk_kinematics", speed),
                     definition="peak to peak height of the pelvis origin per stride, the mean over the strides (walk_kinematics.json pelvis_ptp_m); "
                                "per step in her.pelvis_ptp_step_m"))
    miss_tq = _missing(refs, "joint_torques", speed)
    for j in LEG_JOINTS:
        rows.append(_row(f"torque_{j}", "Joint torques", f"{JOINT_LABELS[j]} ({j}): peak torque", "N m", her["torque"][j]["peak_nm"],
                         torque_ceiling(refs, speed, j), miss_tq, definition="largest |torque| over the window, the larger of the two sides"))
    for j in LEG_JOINTS:
        rows.append(_row(f"torque_rms_{j}", "Joint torques", f"{JOINT_LABELS[j]} ({j}): RMS torque", "N m", her["torque"][j]["rms_nm"], None, NO_REFERENCE,
                         definition="root mean square torque over the window, the larger of the two sides", shown_with=f"torque_{j}"))
    return rows


# ------------------------------------------------------------------------------ the result file

def build_result(milestone, seed, her, rows, refs, controller, inputs, *, outcome, gate_findings, numerics=None, dev=0) -> dict:
    gates = proto.load_gates()
    files = reference_files(gates)
    references = {}
    for name, rel in files.items():
        r = refs.get(name)
        references[name] = ({"file": Path(rel).name, "found": 0, "path": None, "sha256": None, "schema": None, "generated_by": None} if r is None else
                            {"file": r["file"], "found": 1, "path": r["path"], "sha256": r["sha256"], "schema": r["schema"], "generated_by": r["generated_by"]})
    return {"schema": SCHEMA, "generated_by": f"{GENERATED_BY} {milestone}", "dev": int(dev), "report_only": 1, "milestone": milestone, "seed": int(seed),
            "commanded_speed_mps": float(gates["gates"][milestone]["command"]["speed_mps"]), "speed_key": speed_key(gates, milestone),
            "controller": controller, "numerics": numerics, "outcome": outcome, "inputs": inputs, "references": references,
            "groups": list(GROUPS), "her": her, "rows": rows, "gate_findings": gate_findings,
            "without_reference": {note: [r["id"] for r in rows if r["note"] == note] for note in sorted({r["note"] for r in rows if r["note"]})},
            "band": f"mean +/- {BAND_SD:g} SD across subjects; inside when lo <= her value <= hi; a torque row is inside at or below the maximum"}


def run_walk(milestone, seed, gates) -> dict:
    """The milestone's published walk on one seed, as the gate runs it (protogate._job: proto.run_case, options.yaml's numerics)."""
    cases = [c for c in proto.gate_cases(gates, milestone) if c["kind"] == "walk"]
    if not cases:
        raise proto.ProtoError(f"gate '{milestone}' has no walk: the scorecard is for the walking gates")
    r = proto.run_case(cases[0], seed, proto.load_scenario(milestone), gates=gates)
    return {"trace": r["trace"], "case": cases[0], "section_from_m": r["sim"].section_from_m, "outcome": r["outcome"], "findings": r["findings"],
            "report": r["report"], "controller": r["controller"], "numerics": proto.numerics_of(r["setup"].derived.model)}


def _inputs(milestone, refs) -> dict:
    scn = proto.load_scenario(milestone)
    groups = pr.input_files(milestone, [scn["controller"]["name"]], REPO, scn)
    groups["harness"] = sorted(set(groups["harness"]) | {"sim/scripts/protoscore.py"})
    groups["references"] = sorted(r["path"] for r in refs.values() if r is not None and r["path"])
    return pr.input_hashes(REPO, groups)


def scorecard(milestone, seed=0, dev=False, out=None, reference_dirs=None, root=REPO, run=run_walk) -> tuple:
    """Run, measure, write. -> (result, the JSON's path, the figure's path). `root` is where the outputs go (the repo); `run` is
    injectable (the tests give a synthetic walk)."""
    gates = proto.load_gates()
    if milestone not in gates["gates"] or "command" not in gates["gates"][milestone]:
        raise proto.ProtoError(f"'{milestone}' is not a walking gate of gates.yaml")
    r = run(milestone, seed, gates)
    refs = load_references(reference_dirs if reference_dirs is not None else [REPO / "sim" / "benchmarks"], gates)
    her = measure(r["trace"], r["case"], gates, r["section_from_m"])
    rows = build_rows(her, refs, gates, milestone)
    kept = [{k: f[k] for k in ("metric", "value", "limit", "unit", "ok")} for f in r["findings"] + r["report"] if f["metric"] in ("mean_speed", "cadence", "trunk_pitch_swing")]
    result = build_result(milestone, seed, her, rows, refs, r["controller"], _inputs(milestone, refs), outcome=r["outcome"], gate_findings=kept,
                          numerics=r.get("numerics"), dev=int(bool(dev)))
    dev_dir = Path(root) / ".fy-cache" / "proto"
    json_path = (dev_dir if dev else Path(root) / "sim" / "benchmarks") / f"proto_scorecard_{milestone}.json"
    png_dir = Path(out) if out else (dev_dir if dev else Path(root) / "docs" / "memos" / "memo129-assets")
    pr.write(result, json_path)
    png = plot(pr.read(json_path), png_dir / f"scorecard_{milestone}.png")
    return result, json_path, png


# ------------------------------------------------------------------------------ the figure

def _num(v, digits) -> str:
    return "n/a" if v is None else f"{v:.{int(digits)}f}"


def row_text(row) -> tuple:
    """(her value, the band, the mark) as the figure and the command line print them."""
    d, u, ref = row["digits"], row["unit"], row["reference"]
    value = f"{_num(row['value'], d)} {u}"
    if ref is None:
        return value, row["note"], ""
    if ref["kind"] == "ceiling":
        band = (f"95th pct {_num(ref['p95'], d)}, max {_num(ref['hi'], d)}" if ref.get("p95") is not None else f"gate's bound {_num(ref['hi'], d)}")
    else:
        band = f"people {_num(ref['lo'], d)} to {_num(ref['hi'], d)}, mean {_num(ref['mean'], d)}"
    if row["mark"] == "outside":
        by = row["outside_by"]
        verdict = f"OUTSIDE by {'+' if by > 0 else '-'}{_num(abs(by), d)} {u}"
    else:
        verdict = "inside" + (", above 95th pct" if row.get("above_p95") else "")
    return value, band, verdict


def plot(result: dict, path) -> Path:
    """One page, 1600 px wide: a line per row with the human band as a bar, the human mean (torques: the 95th percentile) as a
    tick and her value as a marker, on the row's own scale (band rows: one band width either side of the band; torque rows:
    0 to 1.5 x the maximum). Inside is a blue dot, outside a red diamond; the words are printed too."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    ink, ink2, rule, bar = "#191919", "#666666", "#dddddd", "#d9d9d9"
    inside, outside = "#257de0", "#dc3c3d"       # categorical slot 1 and the status red (validated as a pair); the shape differs too
    rows = [r for r in result["rows"] if not r.get("shown_with")]
    extra = {r["shown_with"]: r for r in result["rows"] if r.get("shown_with")}
    her = result["her"]
    groups = [g for g in result["groups"] if any(r["group"] == g for r in rows)]
    people_standing = next(((r["reference"] or {}).get("median") for r in rows if r["id"] == "knee_standing"), None)
    sub = {"Step": "people: walk_spatiotemporal.json, at the commanded speed, scaled to her leg. Her footprints, sole centre to sole centre: median "
                   f"{_num(her.get('step_length_footprint_median_m'), 3)} m, {_num(her.get('step_length_footprint_min_m'), 3)} to "
                   f"{_num(her.get('step_length_footprint_max_m'), 3)} m",
           "Trunk": "no human trunk pitch is tracked in the repo",
           "Knee and hips": f"people: walk_kinematics.json and walk_static_knee.json. Her standing knee is {_num(her.get('standing_knee_deg'), 1)} deg"
                            + (f"; the dataset's knee zero reads people's standing knee as {_num(people_standing, 1)} deg (median)" if people_standing is not None else "")
                            + ", so each knee row is shown raw and above the own standing knee",
           "Joint torques": "bar: what her body needs to replay people's walking at this speed (gait_extract.json), 0 to the largest stride; "
                            "tick: 95th percentile of strides. Hollow square: her RMS torque (no human RMS is tracked)"}
    head_h, row_h, top, bottom = 1.75, 1.0, 2.9, 1.5
    total = top + bottom + len(groups) * head_h + len(rows) * row_h
    fig = plt.figure(figsize=(16.0, 0.36 * total), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(total, 0)
    ax.axis("off")
    x_label, s0, s1, x_val, x_band, x_mark = 0.012, 0.365, 0.585, 0.598, 0.677, 0.872

    def sx(n, lo, hi):                           # a normalised value on the strip
        return s0 + (s1 - s0) * (n - lo) / (hi - lo)

    w = her["window"]
    ax.text(x_label, 0.85, f"Her walk beside people's: {result['milestone']}, commanded {result['commanded_speed_mps']:g} m/s", fontsize=16, color=ink,
            weight="bold", va="center")
    ax.text(x_label, 1.75, f"Measured over {w['from_m']:g} m to {w['to_m']:g} m of the walk: {her['steps']} steps, mean speed {her['mean_speed_mps']:.3f} m/s. "
            f"Noise seed {result['seed']}, controller {result['controller'].get('name', '')} {result['controller'].get('version', '')}. "
            "Report only: nothing on this page is a gate unless its row says so.", fontsize=10, color=ink2, va="center")
    ax.text(x_label, 2.5, "Grey bar: the human band (mean +/- 2 SD across the dataset's subjects). Black tick: the human mean. Blue dot: her value, inside the band. "
            "Red diamond: outside it (a triangle when it is off the row's scale). Each row has its own scale.", fontsize=10, color=ink2, va="center")
    y = top
    for gname in groups:
        ax.plot([x_label, 0.988], [y + 1.45, y + 1.45], color=rule, lw=1.0)
        ax.text(x_label, y + 0.95, gname, fontsize=13, color=ink, weight="bold", va="center")
        ax.text(x_label + 0.012 + 0.0085 * len(gname), y + 0.98, sub.get(gname, ""), fontsize=8.5, color=ink2, va="center")
        y += head_h
        for r in (x for x in rows if x["group"] == gname):
            yc = y + 0.5
            value, band, verdict = row_text(r)
            ref = r["reference"]
            other = extra.get(r["id"])
            rms = "" if other is None else f"her RMS {_num(other['value'], other['digits'])}"
            ax.text(x_label + 0.008, yc, r["label"], fontsize=10.5, color=ink, va="center")
            ax.text(x_val, yc, value, fontsize=10.5, color=ink, weight="bold", va="center")
            if ref is None:
                ax.text(0.5 * (s0 + s1), yc, r["note"], fontsize=9.5, color=ink2, style="italic", va="center", ha="center")
                ax.text(x_band, yc, rms, fontsize=9.5, color=ink2, va="center")
            else:
                lo, hi = (-1.0, 2.0) if ref["kind"] == "band" else (0.0, 1.5)
                ax.plot([s0, s1], [yc, yc], color=rule, lw=0.8, zorder=1)
                ax.add_patch(FancyBboxPatch((sx(0.0, lo, hi), yc - 0.2), sx(1.0, lo, hi) - sx(0.0, lo, hi), 0.4, boxstyle="round,pad=0,rounding_size=0.004",
                                            mutation_aspect=40.0, fc=bar, ec="none", zorder=2))
                span = (ref["hi"] - ref["lo"]) or 1.0
                tick = ref["mean"] if ref["kind"] == "band" else ref.get("p95")
                if tick is not None:
                    xt = sx((tick - ref["lo"]) / span, lo, hi)
                    ax.plot([xt, xt], [yc - 0.3, yc + 0.3], color=ink, lw=1.6, zorder=3)
                if other is not None and other["value"] is not None:
                    ax.plot([sx(min(max((other["value"] - ref["lo"]) / span, lo), hi), lo, hi)], [yc], marker="s", ms=7, mfc="white", mec=ink2, mew=1.4,
                            ls="none", zorder=4)
                if r["value"] is not None:
                    n = (r["value"] - ref["lo"]) / span
                    is_in = r["mark"] == "inside"
                    shape = "o" if is_in else ("<" if n < lo else ">" if n > hi else "D")
                    ax.plot([sx(min(max(n, lo), hi), lo, hi)], [yc], marker=shape, ms={"o": 11, "D": 10}.get(shape, 13), mfc=inside if is_in else outside,
                            mec="white", mew=1.6, ls="none", zorder=5, clip_on=False)
                ax.text(x_band, yc, band + (f"; {rms}" if rms else ""), fontsize=9.5, color=ink2, va="center")
                ax.text(x_mark, yc, verdict, fontsize=10, color=ink if r["mark"] == "outside" else ink2, weight="bold" if r["mark"] == "outside" else "normal",
                        va="center")
            y += row_h
    missing = sorted(k for k, v in result["references"].items() if not v["found"])
    foot = ("Sources: " + "; ".join(f"{v['path'] or v['file']}" for v in result["references"].values() if v["found"])
            + (f". Not on this branch: {', '.join(result['references'][k]['file'] for k in missing)}" if missing else "") + ".")
    ax.text(x_label, total - 0.75, foot, fontsize=8.5, color=ink2, va="center")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)
    return path


# ------------------------------------------------------------------------------ command line

def main(argv=None) -> int:
    import sys
    ap = argparse.ArgumentParser(prog="fy proto scorecard", description=__doc__.strip().splitlines()[0])
    ap.add_argument("milestone", help="a walking gate of gates.yaml: walk-0p5, walk-1p4")
    ap.add_argument("--seed", type=int, default=0, help="the noise seed of the one run (default 0)")
    ap.add_argument("--dev", action="store_true", help="write the result and the figure under .fy-cache/proto/")
    ap.add_argument("--out", help="directory for the figure (default docs/memos/memo129-assets/, or .fy-cache/proto/ with --dev)")
    ap.add_argument("--reference-dir", default="sim/benchmarks",
                    help="where the human reference files are looked up first, by name (default sim/benchmarks, which is always looked in too)")
    a = ap.parse_args(argv)
    first = Path(a.reference_dir) if Path(a.reference_dir).is_absolute() else REPO / a.reference_dir
    dirs = [first] + ([REPO / "sim" / "benchmarks"] if first.resolve() != (REPO / "sim" / "benchmarks").resolve() else [])
    t0 = time.perf_counter()
    try:
        result, json_path, png = scorecard(a.milestone, seed=a.seed, dev=a.dev, out=a.out, reference_dirs=dirs)
    except (proto.ProtoError, proto.ModelHashError) as e:
        print(f"proto scorecard: {e}", file=sys.stderr)
        return 2
    her = result["her"]
    print(f"proto scorecard {a.milestone} seed {a.seed}: {result['outcome']}, {her['steps']} steps over {her['window']['from_m']:g} m to "
          f"{her['window']['to_m']:g} m, mean speed {her['mean_speed_mps']:.4f} m/s, in {time.perf_counter() - t0:.0f} s -> {_rel(json_path)}, {_rel(png)}")
    for r in result["rows"]:
        value, band, verdict = row_text(r)
        print(f"  {r['id']:<34} {value:>16}  {band:<44} {verdict}")
    return 0


def _rel(p) -> str:
    p = Path(p).resolve()
    try:
        return p.relative_to(REPO.resolve()).as_posix()
    except ValueError:
        return p.as_posix()


if __name__ == "__main__":
    import sys
    sys.exit(main())
