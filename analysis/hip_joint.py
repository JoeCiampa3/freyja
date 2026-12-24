"""The hip joint's loads and the bearing, housing and ball they ask for (memo 153).

Writes data/hip/joint_loads.json. Takes no arguments. Reads data/hip/inputs/joint.yaml, data/hip/inputs/bearings.yaml and the 1.4 m/s
strides in data/hip/walk_1p4_hip.npz (17 subjects, 469 strides, both legs: 938 trials). It places no part and decides nothing.

What it does, in order:
1. The moment the hip passes, as a vector in the pelvis frame, from the three hinge torques and angles of each frame.
2. That moment and the thigh's angular velocity on three serial axes in a given order: axis 1 fixed in the pelvis, axis 3 fixed in the thigh,
   axis 2 square to both. The torque about an axis is its actuator's; the moment about the other two is what that axis's bearings carry.
3. The load on one bearing of a pair that straddles the joint centre at a span s: half the force across the joint, half the rope's pull on the
   axis's wheel, and the couple that carries the moment, all added as if they pointed the same way (an upper bound: the rope's direction is a
   layout choice nobody has made).
4. Per catalogue bearing, the shortest span that passes a set of checks, the housing wall, and the radius of the ball that holds both pairs.

Load cases. `walking` is measured gait at 1.4 m/s, retargeted (decisions/0050). `peak` puts every actuator at its torque ceiling at once
(decisions/0019 D1(a), decisions/0053). `stumble` adds decisions/0019 D1(c)'s ground force to that. Stairs, sit-to-stand and running are not
in it: the repo holds no torque curve for them. A fall's cap goes round the bearings by a bypass (decisions/0037 D5), so the script reports
the force at which that bypass must already carry.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
IN_JOINT = "data/hip/inputs/joint.yaml"
IN_BEARINGS = "data/hip/inputs/bearings.yaml"
OUT = "data/hip/joint_loads.json"
G = 9.80665
SPANS_MM = np.arange(30.0, 150.5, 0.5)                    # the search grid; a pair's own shortest span is added per bearing
EXPONENT = {"deep_groove": 3.0, "needle": 10.0 / 3.0, "crossed_roller": 10.0 / 3.0}   # ISO 281 life exponent, balls and rollers
DG_STATIC = (0.6, 0.5)                                    # ISO 76, radial ball bearing: P0 = max(Fr, 0.6 Fr + 0.5 Fa)
DG_DYNAMIC = (0.56, 1.6)                                  # ISO 281, deep groove: P = max(Fr, 0.56 Fr + Y Fa); Y runs 1.0 to 2.3 with Fa/C0, 1.6 taken (from memory)
RING_Y = (0.44, 0.45)                                     # THK catalogue B18: static and dynamic axial factors of a cross-roller ring (fetch-summary)
NAMES = {"flexion": ("flexion", "side", "rotation"), "rotation": ("rotation", "side", "flexion")}
RULE_SETS = {"walking_only": ("walk_static", "walk_life"),
             "rules_as_written": ("walk_static", "walk_life", "peak_ceiling", "stumble_high"),
             "with_the_motors_of_record_0010": ("walk_static", "walk_life", "peak_ceiling", "stumble_high", "peak_hardware")}


# ---- kinematics and the moment -----------------------------------------------------------------------------------------------------------------
def rot(axis, angle) -> np.ndarray:
    """Rotation matrices about one unit axis by an array of angles (rad): shape angle.shape + (3, 3)."""
    a = np.asarray(axis, float)
    th = np.asarray(angle, float)[..., None, None]
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(th) * k + (1 - np.cos(th)) * (k @ k)


def model_frame(q, axes0):
    """The model's three hinge axes in the pelvis frame at pose q (rows), and the thigh's rotation. The hinges nest in the order given."""
    q = np.asarray(q, float)
    ax = np.asarray(axes0, float)
    r1, r2, r3 = (rot(ax[i], q[..., i]) for i in range(3))
    e1 = np.broadcast_to(ax[0], q.shape)
    e2 = r1 @ ax[1]
    e3 = (r1 @ r2) @ ax[2]
    return np.stack([e1, e2, e3], axis=-2), r1 @ r2 @ r3


def moment(q, tau, axes0) -> np.ndarray:
    """The moment across the joint, in the pelvis frame: the vector whose component on each hinge axis is that hinge's torque."""
    e, _ = model_frame(q, axes0)
    return np.linalg.solve(e, np.asarray(tau, float)[..., None])[..., 0]


def omega(q, qd, axes0) -> np.ndarray:
    e, _ = model_frame(q, axes0)
    return np.einsum("...i,...ij->...j", np.asarray(qd, float), e)


def mech_axes(q, axes0, first: str, turn_deg: float) -> np.ndarray:
    """The three axes of a serial joint at pose q (rows). `first` names the axis fixed in the pelvis: `flexion` (turned about the vertical by
    turn_deg; the thigh's long axis is then the third) or `rotation` (the vertical; the thigh's flexion axis is then the third)."""
    ax = np.asarray(axes0, float)
    _, r = model_frame(q, axes0)
    if first == "flexion":
        a1 = rot(ax[2], math.radians(turn_deg)) @ ax[0]
        a3 = r @ ax[2]
        a1 = np.broadcast_to(a1, a3.shape)
        a2 = np.cross(a3, a1)
    elif first == "rotation":
        a3 = r @ ax[0]
        a1 = np.broadcast_to(ax[2], a3.shape)
        a2 = np.cross(a1, a3)
    else:
        raise ValueError(f"unknown first axis {first!r}")
    a2 = a2 / np.linalg.norm(a2, axis=-1, keepdims=True)
    return np.stack([a1, a2, a3], axis=-2)


def on_axes(m, a) -> np.ndarray:
    return np.einsum("...j,...ij->...i", m, a)


def axis_speeds(w, a) -> np.ndarray:
    """The three axis rates whose sum along the axes is the angular velocity w."""
    return np.linalg.solve(np.swapaxes(a, -1, -2), np.asarray(w, float)[..., None])[..., 0]


def tilt(m, a) -> np.ndarray:
    """Per axis, the size of the moment square to it: what its bearings carry."""
    along = on_axes(m, a)
    return np.linalg.norm(m[..., None, :] - along[..., None] * a, axis=-1)


# ---- bearing, housing and ball formulas ---------------------------------------------------------------------------------------------------------
def pair_radial(force_n, cable_n, tilt_nm, span_mm, offset_mm=0.0, combine="sum"):
    """Radial load of one bearing of a pair at span_mm. `sum` adds the force share, the rope share and the couple as if they pointed one way
    (the upper bound); `rss` takes them at right angles to each other (a lower reading, for the sensitivity table only)."""
    couple = (tilt_nm + cable_n * offset_mm / 1000.0) / (span_mm / 1000.0)
    if combine == "rss":
        return np.sqrt((force_n / 2.0) ** 2 + (cable_n / 2.0) ** 2 + couple ** 2)
    return (force_n + cable_n) / 2.0 + couple


def static_equivalent(kind: str, fr, fa):
    if kind == "deep_groove":
        return np.maximum(fr, DG_STATIC[0] * fr + DG_STATIC[1] * fa)
    return fr  # a needle bearing takes no thrust: a washer of its own must


def dynamic_equivalent(kind: str, fr, fa):
    if kind == "deep_groove":
        return np.maximum(fr, DG_DYNAMIC[0] * fr + DG_DYNAMIC[1] * fa)
    return fr


def ring_equivalent(fr, fa, tilt_nm, dp_mm, y):
    """A cross-roller ring's equivalent radial load (THK): Fr + 2 M / dp + Y Fa."""
    return fr + 2.0 * tilt_nm / (dp_mm / 1000.0) + y * fa


def required_c(p_eq, revs, a1, kind: str):
    """The basic dynamic rating that gives `revs` turns at the reliability a1 stands for."""
    return p_eq * (revs / 1e6 / a1) ** (1.0 / EXPONENT[kind])


def eye_wall(p_static_n, p_fatigue_n, width_mm, alloy, kt, static_factor, fatigue_factor, knockdown, min_wall_mm) -> dict:
    """Radial wall of a housing eye round a bearing. Stress = Kt P / (2 wall width). Static: factor on yield at the governing load. Fatigue: a load
    cycling from zero to p_fatigue_n on the Goodman line with the factor on it."""
    static = kt * p_static_n * static_factor / (2.0 * width_mm * alloy["yield_mpa"])
    allow = (1.0 / fatigue_factor) / (1.0 / (2.0 * alloy["fatigue_mpa"] * knockdown) + 1.0 / (2.0 * alloy["uts_mpa"]))
    fatigue = kt * p_fatigue_n / (2.0 * width_mm * allow)
    return {"static_mm": static, "fatigue_mm": fatigue, "wall_mm": max(static, fatigue, min_wall_mm)}


def pin_stress(p_n, bore_mm, arm_mm, kt) -> float:
    """Peak bending stress (MPa) at the root of a round pin of the bearing's bore that carries p_n on an arm of arm_mm."""
    return kt * 32.0 * p_n * arm_mm / (math.pi * bore_mm ** 3)


def pair_ball_radius(span_mm, width_mm, od_mm, wall_mm, end_mm) -> float:
    return math.hypot(span_mm / 2.0 + width_mm / 2.0 + end_mm, od_mm / 2.0 + wall_mm)


def wheel_shape(od_mm, width_mm, travel_deg) -> dict:
    r = od_mm / 2.0
    corner = math.hypot(r, width_mm / 2.0)
    disc = math.pi * r * r * width_mm / 1000.0
    return {"rim_corner_mm": corner, "disc_cm3": disc, "ball_cm3": 4.0 / 3.0 * math.pi * corner ** 3 / 1000.0, "sector_cm3": disc * travel_deg / 360.0}


def first_passing(spans, passes):
    """The first span that passes, or None. `passes` must be monotone: once true it stays true for every longer span (every check here is)."""
    spans = [float(s) for s in spans]
    if not spans or not passes(spans[-1]):
        return None
    lo, hi = 0, len(spans) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if passes(spans[mid]):
            hi = mid
        else:
            lo = mid + 1
    return spans[lo]


# ---- the run -----------------------------------------------------------------------------------------------------------------------------------
def _v(entry):
    return entry["value"]


def _stats(peaks) -> tuple:
    return float(np.percentile(peaks, 95)), float(np.max(peaks))


def load(root: Path):
    inp = yaml.safe_load((root / IN_JOINT).read_text(encoding="utf-8"))
    brg = yaml.safe_load((root / IN_BEARINGS).read_text(encoding="utf-8"))["bearings"]
    z = np.load(root / _v(inp["strides"]["file"]))
    n, f = z["q_rad"].shape[:2]
    flat = lambda x: np.swapaxes(np.asarray(x, np.float64), 1, 2).reshape((n * 2, f) + x.shape[3:])  # noqa: E731  (stride, frame, leg, ..) -> (trial, frame, ..)
    d = {"q": flat(z["q_rad"]), "qd": flat(z["qd_rad_s"]), "tau": flat(z["tau_nm"]), "tds": flat(z["tau_dataset_fe_nm_per_kg"]),
         "stance": flat(z["stance"]), "dt": np.repeat(z["duration_s"].astype(np.float64), 2) / f,
         "ratio": np.repeat(z["leg_length_ratio"].astype(np.float64), 2), "strides": int(n), "frames": int(f)}
    return inp, brg, d


def inputs_hash(root: Path, inp) -> str:
    h = hashlib.sha256()
    for rel in ("analysis/hip_joint.py", IN_JOINT, IN_BEARINGS, _v(inp["strides"]["file"])):
        data = (root / rel).read_bytes()
        if not rel.endswith(".npz"):
            data = data.replace(b"\r\n", b"\n")  # a text file hashes the same on either OS
        h.update(rel.encode() + b"\0" + data)
    return f"sha256:{h.hexdigest()[:12]}"


def demand(d, inp, order) -> dict:
    """Torque, speed and travel on each axis of an order, on both flexion bases, and the arrays the load step needs."""
    ax = np.asarray(_v(inp["body"]["model_axes"]), float)
    first, turn = _v(order["first"]), float(_v(order["turn_deg"]))
    a = mech_axes(d["q"], ax, first, turn)
    speed = axis_speeds(omega(d["q"], d["qd"], ax), a)
    out, keep = {}, {}
    for basis in ("a_filtered", "dataset_direct_fe"):
        tau = d["tau"].copy()
        if basis == "dataset_direct_fe":
            tau[..., 0] = d["tds"] * float(_v(inp["strides"]["mass_kg"])) * d["ratio"][:, None]
        m = moment(d["q"], tau, ax)
        t = on_axes(m, a)
        rows = {}
        for i, name in enumerate(NAMES[first]):
            tp95, tmax = _stats(np.max(np.abs(t[..., i]), axis=1))
            sp95, smax = _stats(np.max(np.abs(speed[..., i]), axis=1))
            travel = np.sum(np.abs(speed[..., i]), axis=1) * d["dt"]
            rows[name] = {"torque_p95_nm": tp95, "torque_max_nm": tmax, "torque_rms_nm": float(np.sqrt(np.mean(t[..., i] ** 2))),
                          "speed_p95_rad_s": sp95, "speed_max_rad_s": smax, "travel_deg_per_stride": float(np.degrees(np.mean(travel))),
                          "power_max_w": float(np.max(np.abs(t[..., i] * speed[..., i])))}
        out[basis] = rows
        keep[basis] = {"torque": t, "tilt": tilt(m, a)}
    keep["speed"] = speed
    return out, keep


def axis_loads(d, inp, order, kept) -> list:
    """Per axis: the walking time series of force, rope pull and tilting moment, and the one-off cases as fixed numbers."""
    first = _v(order["first"])
    names = NAMES[first]
    bw = float(_v(inp["strides"]["mass_kg"])) * G
    f_in = inp["forces"]
    force = bw * (d["stance"] * _v(f_in["walk_hip_force_bw"]) + (1 - d["stance"]) * _v(f_in["swing_hip_force_bw"]))
    share = float(_v(f_in["walk_axial_share_horizontal"]))
    along_leg = 2 if first == "flexion" else 0
    drv = inp["drive"]
    radius = [float(_v(drv["wheel_od_mm"])[nm]) / 2000.0 for nm in names]
    t = kept["a_filtered"]["torque"]
    t_walk = [float(np.max(np.abs(t[..., i]))) for i in range(3)]
    ceil = [float(_v(inp["rules"]["ceiling_factor"])) * x for x in t_walk]
    hard = [float(_v(drv["motor_peak_nm"])) * (2000.0 * radius[i]) / float(_v(drv["drum_od_mm"])) for i in range(3)]
    stumble = [float(x) for x in _v(f_in["stumble_force_bw"])]
    rows = []
    for i, name in enumerate(names):
        slack = float(_v(drv["slack_side_fraction"])) * t_walk[i] / radius[i]
        rope = np.abs(t[..., i]) / radius[i] + 2.0 * slack
        radial = force * (share if i == along_leg else 1.0)
        axial = force * (1.0 if i == along_leg else share)
        others = [j for j in range(3) if j != i]

        def event(torques, force_bw):
            f = force_bw * bw
            return {"tilt_nm": math.hypot(torques[others[0]], torques[others[1]]), "rope_n": torques[i] / radius[i] + 2.0 * slack,
                    "radial_n": f * (share if i == along_leg else 1.0), "axial_n": f * (1.0 if i == along_leg else share)}

        rows.append({"name": name, "along_leg": i == along_leg, "wheel_radius_m": radius[i], "slack_n": slack,
                     "walk": {"radial": radial, "axial": axial, "rope": rope, "tilt": kept["a_filtered"]["tilt"][..., i]},
                     "torque_walk_max_nm": t_walk[i], "torque_ceiling_nm": ceil[i], "torque_hardware_nm": hard[i],
                     "events": {"peak_ceiling": event(ceil, 1.0), "peak_hardware": event(hard, 1.0),
                                "stumble_low": event(ceil, stumble[0]), "stumble_high": event(ceil, stumble[1])},
                     "travel_rev_per_stride": float(np.mean(np.sum(np.abs(kept["speed"][..., i]), axis=1) * d["dt"]) / (2 * math.pi))})
    return rows


def _load_summary(row) -> dict:
    w = row["walk"]
    p95 = lambda x: float(np.percentile(np.max(x, axis=1), 95))  # noqa: E731
    return {"wheel_radius_mm": row["wheel_radius_m"] * 1000.0, "carries_the_weight_along_its_axis": row["along_leg"],
            "walking": {"tilt_p95_nm": p95(w["tilt"]), "tilt_max_nm": float(np.max(w["tilt"])), "rope_p95_n": p95(w["rope"]), "rope_max_n": float(np.max(w["rope"])),
                        "rope_slack_side_n": row["slack_n"], "force_radial_max_n": float(np.max(w["radial"])), "force_axial_max_n": float(np.max(w["axial"])),
                        "turns_per_stride": row["travel_rev_per_stride"]},
            "torque_walk_max_nm": row["torque_walk_max_nm"], "torque_ceiling_nm": row["torque_ceiling_nm"], "torque_hardware_nm": row["torque_hardware_nm"],
            "events": row["events"]}


def _pair_checks(row, b, span, inp) -> dict:
    """Every check of one bearing of a pair at one span: name -> (load N, capacity N, load over capacity). Kept per row, bearing and span: a row
    belongs to one set of inputs, and the nesting search asks for the same spans many times."""
    kept = row.setdefault("_checks_kept", {})
    key = (b["id"], float(span))
    if key not in kept:
        kept[key] = _pair_checks_fresh(row, b, span, inp)
    return kept[key]


def _pair_checks_fresh(row, b, span, inp) -> dict:
    rules, kind = inp["rules"], b["kind"]
    off = float(_v(inp["drive"]["wheel_offset_mm"]))
    how = _v(inp["drive"]["combine"])
    w = row["walk"]
    fr = pair_radial(w["radial"], w["rope"], w["tilt"], span, off, how)
    p0 = float(np.max(static_equivalent(kind, fr, w["axial"])))
    p = EXPONENT[kind]
    peq = float(np.mean(dynamic_equivalent(kind, fr, w["axial"]) ** p) ** (1.0 / p))
    revs = row["travel_rev_per_stride"] * float(_v(rules["strides_life"]))
    out = {"walk_static": (p0, b["C0_n"] / float(_v(rules["s0_walk"]))),
           "walk_life": (required_c(peq, revs, float(_v(rules["a1_reliability"])), kind), float(b["C_n"]))}
    for name, e in row["events"].items():
        fre = pair_radial(e["radial_n"], e["rope_n"], e["tilt_nm"], span, off, how)
        out[name] = (float(static_equivalent(kind, fre, e["axial_n"])), b["C0_n"] / float(_v(rules["s0_event"])))
    out["_fatigue_load_n"] = float(np.percentile(np.max(fr, axis=1), 95))
    out["_walk_max_radial_n"] = float(np.max(fr))
    out["_event_radial_n"] = {name: float(pair_radial(e["radial_n"], e["rope_n"], e["tilt_nm"], span, off, how)) for name, e in row["events"].items()}
    return out


def _ring_checks(row, b, inp) -> dict:
    rules, kind = inp["rules"], b["kind"]
    off = float(_v(inp["drive"]["wheel_offset_mm"]))
    w = row["walk"]
    fr = w["radial"] + w["rope"]
    tl = w["tilt"] + w["rope"] * off / 1000.0
    p0 = float(np.max(ring_equivalent(fr, w["axial"], tl, b["dp_mm"], RING_Y[0])))
    p = EXPONENT[kind]
    peq = float(np.mean(ring_equivalent(fr, w["axial"], tl, b["dp_mm"], RING_Y[1]) ** p) ** (1.0 / p))
    revs = row["travel_rev_per_stride"] * float(_v(rules["strides_life"]))
    out = {"walk_static": (p0, b["C0_n"] / float(_v(rules["s0_walk"]))),
           "walk_life": (required_c(peq, revs, float(_v(rules["a1_reliability"])), kind), float(b["C_n"]))}
    for name, e in row["events"].items():
        fre = e["radial_n"] + e["rope_n"]
        out[name] = (float(ring_equivalent(fre, e["axial_n"], e["tilt_nm"] + e["rope_n"] * off / 1000.0, b["dp_mm"], RING_Y[0])), b["C0_n"] / float(_v(rules["s0_event"])))
    out["_fatigue_load_n"] = float(np.percentile(np.max(fr, axis=1), 95))
    out["_walk_max_radial_n"] = float(np.max(fr))
    out["_event_radial_n"] = {name: float(e["radial_n"] + e["rope_n"]) for name, e in row["events"].items()}
    return out


def _static_load(checks, names) -> float:
    """The largest radial load on the bearing among the rule set's cases, unfactored: what its housing and pin are checked at."""
    return max([checks["_walk_max_radial_n"]] + [checks["_event_radial_n"][n] for n in names if n in checks["_event_radial_n"]])


def _pin(checks, names, b, inp) -> dict:
    hs, steel = inp["housing"], inp["housing"]["pin_steel"]
    arm = b["B_mm"] / 2.0 + float(_v(hs["hub_clear_mm"]))
    stress = pin_stress(_static_load(checks, names), float(b["d_mm"]), arm, float(steel["kt_shoulder"]))
    return {"stress_mpa": stress, "allowed_mpa": steel["yield_mpa"] / float(_v(inp["rules"]["static_factor_structure"]))}


def _walls(checks, names, b, inp) -> dict:
    hs, rules = inp["housing"], inp["rules"]
    p_static = _static_load(checks, names)
    out = {}
    for alloy, props in hs["alloys"].items():
        out[alloy] = eye_wall(p_static, checks["_fatigue_load_n"], float(b["B_mm"]), props, float(_v(hs["kt_eye"])), float(_v(rules["static_factor_structure"])),
                              float(_v(rules["fatigue_factor_structure"])), float(_v(hs["fatigue_knockdown"])), float(_v(hs["min_wall_mm"])))
    return out


def nest_span_floor(od_mm, width_mm, inner_wall_mm, clear_mm) -> float:
    """Where two axes cross, the outer axis's bearings must stand outside the inner axis's housings: their inner faces at least one
    housing radius plus a clearance from the centre."""
    return od_mm + width_mm + 2.0 * (inner_wall_mm + clear_mm)


def cross_arm(load_n, span_mm, other_span_mm, d_mm, width_mm, hub_clear_mm, kt) -> tuple:
    """One arm of the cross between the joint centre and its bearing: (the thickest it can be, mm, its bending stress at the centre, MPa).
    The other axis's bearings stand either side of it, so it can fill the room between their inner faces less a clearance each side."""
    thick = other_span_mm - width_mm - 2.0 * hub_clear_mm
    if thick < d_mm:
        return thick, math.inf  # no shoulder for its own bearing to sit against
    return thick, pin_stress(load_n, thick, span_mm / 2.0, kt)


def _axis_entry(row, b, names, inp, span_floor=0.0) -> dict:
    """One axis's bearings (a pair, or one ring) under a rule set: the shortest passing span not under span_floor, the checks, walls and corner."""
    hs = inp["housing"]
    end = float(_v(hs["end_cover_mm"]))
    if b["kind"] == "crossed_roller":
        chk = _ring_checks(row, b, inp)
        ok = all(chk[n][0] <= chk[n][1] for n in names)
        span = None
    else:
        s_min = max(span_floor, b["d_mm"] + b["B_mm"] + 2.0 * float(_v(hs["hub_clear_mm"])))
        if _v(inp["drive"]["wheel_between_bearings"]):  # the wheel sits between the two bearings, so they stand at least its width apart
            s_min = max(s_min, float(_v(inp["drive"]["wheel_width_mm"])) + b["B_mm"] + 2.0 * float(_v(hs["hub_clear_mm"])))
        spans = SPANS_MM[SPANS_MM >= s_min]

        def passes(s):
            c = _pair_checks(row, b, s, inp)
            pin = _pin(c, names, b, inp)
            return all(c[n][0] <= c[n][1] for n in names) and pin["stress_mpa"] <= pin["allowed_mpa"]

        span = first_passing(spans, passes) if len(spans) else None  # no span left to try when the floor is past the longest
        ok = span is not None
        chk = _pair_checks(row, b, span if ok else float(SPANS_MM[-1]), inp)
    use = {n: chk[n][0] / chk[n][1] for n in names}
    if b["kind"] != "crossed_roller":
        pin = _pin(chk, names, b, inp)
        use["pin_bending"] = pin["stress_mpa"] / pin["allowed_mpa"]
    gov = max(use, key=use.get)
    entry = {"passes": bool(ok), "span_mm": span, "governing_check": gov, "load_over_capacity": use[gov], "checks": {n: {"load_n": chk[n][0], "capacity_n": chk[n][1]} for n in names},
             "static_radial_load_n": _static_load(chk, names), "walk_p95_radial_load_n": chk["_fatigue_load_n"], "walk_max_radial_load_n": chk["_walk_max_radial_n"],
             "thrust_needs_its_own_bearing_n": (float(np.max(row["walk"]["axial"])) if b["kind"] == "needle" else 0.0)}
    if ok:
        entry["housing"] = {}
        for alloy, w in _walls(chk, names, b, inp).items():
            if b["kind"] == "crossed_roller":  # layout guess: the ring sits beside the other axis's ring, its near face one housing radius off the centre
                radius = math.hypot(b["D_mm"] / 2.0 + w["wall_mm"] + b["B_mm"] + end, b["D_mm"] / 2.0 + w["wall_mm"])
            else:
                radius = pair_ball_radius(span, b["B_mm"], b["D_mm"], w["wall_mm"], end)
            entry["housing"][alloy] = dict(w, corner_radius_mm=radius)
    return entry


INNER_SPAN_STEP_MM = 2.0  # the inner pair is tried at its own shortest span and wider, in these steps
INNER_SPAN_EXTRA_MM = 40.0


def _crossing(rows, crossing, axes, b, names, inp) -> dict:
    """Per alloy, the smallest ball over the ways to nest the two crossing pairs: one axis's pair inside, the other's pushed out until it clears
    the inner housings. A wider inner pair carries less, so its walls thin and the outer pair can come in; both orders and inner spans up to
    INNER_SPAN_EXTRA_MM past the shortest are tried. The ball is the farther corner of the two pairs."""
    hs = inp["housing"]
    clear = float(_v(hs["crossing_clear_mm"]))
    by_name = {r["name"]: r for r in rows}
    out = {}
    for alloy in hs["alloys"]:
        best = None
        for inner, outer in (crossing, crossing[::-1]):
            if not axes[inner]["passes"]:
                continue
            for extra in np.arange(0.0, INNER_SPAN_EXTRA_MM + 1e-9, INNER_SPAN_STEP_MM):
                e_in = axes[inner] if extra == 0.0 else _axis_entry(by_name[inner], b, names, inp, span_floor=axes[inner]["span_mm"] + extra)
                if not e_in["passes"]:
                    break
                w_in = e_in["housing"][alloy]
                if best is not None and w_in["corner_radius_mm"] >= best["ball_radius_mm"]:
                    continue  # this inner pair alone is already past the best ball
                e_out = _axis_entry(by_name[outer], b, names, inp, span_floor=nest_span_floor(b["D_mm"], b["B_mm"], w_in["wall_mm"], clear))
                if not e_out["passes"]:
                    continue
                w_out = e_out["housing"][alloy]
                arms = [cross_arm(e["static_radial_load_n"], e["span_mm"], o["span_mm"], float(b["d_mm"]), float(b["B_mm"]), float(_v(hs["hub_clear_mm"])), float(hs["pin_steel"]["kt_shoulder"]))
                        for e, o in ((e_in, e_out), (e_out, e_in))]
                if max(a[1] for a in arms) > hs["pin_steel"]["yield_mpa"] / float(_v(inp["rules"]["static_factor_structure"])):
                    continue  # the cross between the bearings is too thin
                cand = {"inner_axis": inner, "outer_axis": outer, "inner_span_mm": e_in["span_mm"], "outer_span_mm": e_out["span_mm"], "inner_wall_mm": w_in["wall_mm"],
                        "outer_wall_mm": w_out["wall_mm"], "inner_static_radial_load_n": e_in["static_radial_load_n"], "outer_static_radial_load_n": e_out["static_radial_load_n"],
                        "thinnest_cross_arm_mm": min(a[0] for a in arms), "cross_arm_stress_mpa": max(a[1] for a in arms),
                        "ball_radius_mm": max(w_in["corner_radius_mm"], w_out["corner_radius_mm"])}
                if best is None or cand["ball_radius_mm"] < best["ball_radius_mm"]:
                    best = cand
        if best:
            out[alloy] = best
    return out


def size(rows, first, b, names, inp) -> dict:
    """One catalogue bearing on every axis under one rule set. `axes` sizes each axis alone, at its own shortest span. `crossing` then nests the two
    pairs that cross at the joint centre so their housings clear each other, and gives the ball that holds both (the axis that runs along the leg
    has its bearings outside the ball: above it or down the thigh). A cross-roller ring keeps the layout guess of `_axis_entry`."""
    hs = inp["housing"]
    axes = {row["name"]: _axis_entry(row, b, names, inp) for row in rows}
    crossing = [r["name"] for r in rows if not r["along_leg"]]
    out = {"bearing": b["id"], "kind": b["kind"], "axes": axes, "passes_on_the_two_crossing_axes": all(axes[n]["passes"] for n in crossing)}
    if not out["passes_on_the_two_crossing_axes"]:
        return out
    if b["kind"] == "crossed_roller":
        out["ball_radius_mm"] = {alloy: max(axes[n]["housing"][alloy]["corner_radius_mm"] for n in crossing) for alloy in hs["alloys"]}
    else:
        out["crossing"] = _crossing(rows, crossing, axes, b, names, inp)
        out["ball_radius_mm"] = {alloy: c["ball_radius_mm"] for alloy, c in out["crossing"].items()}
        out["ball_radius_if_housings_could_overlap_mm"] = {alloy: max(axes[n]["housing"][alloy]["corner_radius_mm"] for n in crossing) for alloy in hs["alloys"]}
    out["bypass_must_carry_above_kn"] = (1.0 if b["kind"] == "crossed_roller" else 2.0) * b["C0_n"] / 1000.0  # the pair with no moment on it
    return out


VARIANTS = (  # one input moved at a time: (name, path into the inputs, new value)
    ("baseline", None, None),
    ("hip force in walking 2.0 body weights, not 1.2", ("forces", "walk_hip_force_bw"), 2.0),
    ("torque ceiling 3 x walking, not 4", ("rules", "ceiling_factor"), 3.0),
    ("torque ceiling 2 x walking, not 4", ("rules", "ceiling_factor"), 2.0),
    ("stumble force 3 body weights, not 5", ("forces", "stumble_force_bw"), [3.0, 3.0]),
    ("loads at right angles, not all one way", ("drive", "combine"), "rss"),
    ("wheel hung 20 mm off the middle of its pair", ("drive", "wheel_offset_mm"), 20.0),
    ("wheel hung outside its pair, 65 mm off the middle", ("drive", "wheel_offset_mm"), 65.0),
    ("slack rope held at 0.3 of the walking peak, not 0.1", ("drive", "slack_side_fraction"), 0.3),
    ("eye stress concentration 2.5, not 3", ("housing", "kt_eye"), 2.5),
    ("eye stress concentration 3.5, not 3", ("housing", "kt_eye"), 3.5),
    ("static factor 1 on the walking peak, not 2", ("rules", "s0_walk"), 1.0),
    ("end cover 5 mm, not 3", ("housing", "end_cover_mm"), 5.0),
    ("gap where the housings cross 3 mm, not 1.5", ("housing", "crossing_clear_mm"), 3.0),
    ("bearings far enough apart to take the 35 mm wheel between them", ("drive", "wheel_between_bearings"), True),
)
SENSITIVITY_ORDER, SENSITIVITY_KIND = "turned", "needle"   # the order of record 0010 and the bearing kind that gives the smallest ball in every baseline case


def smallest_ball(sized: list) -> dict:
    """Among sized bearings, the smallest ball per alloy and which bearing gives it."""
    out = {}
    for r in sized:
        for alloy, radius in r.get("ball_radius_mm", {}).items():
            if alloy not in out or radius < out[alloy]["radius_mm"]:
                out[alloy] = {"radius_mm": radius, "bearing": r["bearing"]}
    return out


def sensitivity(inp, brgs, d) -> list:
    import copy
    rows = []
    for name, path, value in VARIANTS:
        v = copy.deepcopy(inp)
        if path:
            v[path[0]][path[1]]["value"] = value
        order = v["orders"][SENSITIVITY_ORDER]
        _, kept = demand(d, v, order)
        loads = axis_loads(d, v, order, kept)
        pick = [b for b in brgs if b["kind"] == SENSITIVITY_KIND]
        rows.append({"change": name, **{rs: smallest_ball([size(loads, _v(order["first"]), b, names, v) for b in pick]) for rs, names in RULE_SETS.items()}})
    return rows


def series(root: Path, order_key: str) -> dict:
    """The walking torque and speed on each axis of one order, per trial and frame, for the figures."""
    inp, _, d = load(root)
    order = inp["orders"][order_key]
    _, kept = demand(d, inp, order)
    return {"names": NAMES[_v(order["first"])], "torque": kept["a_filtered"]["torque"], "torque_direct": kept["dataset_direct_fe"]["torque"], "speed": kept["speed"]}


def run(root: Path) -> dict:
    inp, brgs, d = load(root)
    res = {"schema": "hip-joint-loads/1", "generated_by": "analysis/hip_joint.py", "inputs": inputs_hash(root, inp),
           "strides": {"speed_mps": 1.4, "strides": d["strides"], "trials": int(d["q"].shape[0]), "frames": d["frames"], "body_weight_n": float(_v(inp["strides"]["mass_kg"])) * G},
           "demand": {}, "bearing_loads": {}, "sizing": {}}
    for key, order in inp["orders"].items():
        dem, kept = demand(d, inp, order)
        rows = axis_loads(d, inp, order, kept)
        res["demand"][key] = dem
        res["bearing_loads"][key] = {r["name"]: _load_summary(r) for r in rows}
        res["sizing"][key] = {rs: [size(rows, _v(order["first"]), b, names, inp) for b in brgs] for rs, names in RULE_SETS.items()}
        res.setdefault("smallest_ball", {})[key] = {rs: smallest_ball(res["sizing"][key][rs]) for rs in RULE_SETS}
    res["sensitivity"] = {"order": SENSITIVITY_ORDER, "bearing_kind": SENSITIVITY_KIND, "rows": sensitivity(inp, brgs, d)}
    drv = inp["drive"]
    res["wheels"] = {nm: wheel_shape(float(od), float(_v(drv["wheel_width_mm"])), float(_v(inp["body"]["travel_deg"])[nm])) for nm, od in _v(drv["wheel_od_mm"]).items()}
    res["ball_today_mm"] = {"harmonia": _v(inp["ball"]["harmonia_radius_mm"]), "december_fit": _v(inp["ball"]["december_radius_mm"])}
    fall = inp["forces"]
    res["fall"] = {"caps_kn": _v(fall["fall_caps_kn"]), "interface_kn": [c * float(_v(fall["fall_interface_factor"])) for c in _v(fall["fall_caps_kn"])]}
    return res


def _round(x):
    if isinstance(x, float):
        return float(f"{x:.6g}")
    if isinstance(x, dict):
        return {k: _round(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_round(v) for v in x]
    return x


def dumps(res: dict) -> str:
    return json.dumps(_round(res), indent=1, sort_keys=True) + "\n"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv:
        print("hip_joint.py takes no arguments", file=sys.stderr)
        return 2
    res = run(ROOT)
    (ROOT / OUT).write_text(dumps(res), encoding="utf-8", newline="\n")
    print(f"wrote {OUT}: {res['strides']['trials']} trials, {len(res['sizing'])} axis orders, {len(RULE_SETS)} rule sets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
