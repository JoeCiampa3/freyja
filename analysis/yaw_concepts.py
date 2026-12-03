"""analysis/yaw_concepts.py (yaw concept brief, Group B with Amendment 1): yaw concepts in the humerus's coaxial room, a frameless motor with a
reducer in one of Group A's baseline boxes, screened against yaw's demand; and what each leaves the elbow drive, off axis, below it.

Requirement (brief, Group B; adr-0009 D4's task factors as a screen, labelled a screen). Per speed row, from data/shoulder/demand.json by address:
  T_out_pk   = 1.25 x the swing peak: the largest |tau| on axis 3 over the row's trials (/D3/trials; the same definition as /D4/3/swing_peak_1kg_Nm,
               which this script checks at 360 and 720 deg/s);
  T_out_cont = 1.25 x the static hold at 1 kg (/D4/3/static_Nm/design);
  omega_out  = the peak joint speed (/D4/3/D1_peak_speed_rad_s).
Rows: every row the inputs file names (rows/<name>: a speed and a payload), each read from demand.json at its own speed, never interpolated. Which rows
judge a pass is the inputs file's `basis` (arm speed source brief, Amendment 1: 180 deg/s with 1 kg and 331.8 deg/s unloaded); each of its
`information_bases` (memo 82's 180 / 540) is a second verdict reported beside it, deciding nothing.

Sensitivities (arm speed source brief, T6), each its own block, neither changing a basis verdict:
  S-D45  the longest coaxial Ø45 cylinder of Group A's baseline room, by yaw_room.boxes over data/shoulder/yaw_room.json's profile (by address), with the
         inputs file's motors (Parker K044, its published stacks) against every reducer that fits;
  S-H    the static hold carried by a brake or a self-locking stage [design, the brief]: the motor's static-hold continuous row is dropped (its continuous
         duty is then unchecked) and its peak rows kept; the reducer's hold is checked against its repeated-peak torque where published, else its
         rated torque (`reducer_hold` in place of `reducer_cont`). The brake is not sized: each concept reports its box's unused length.

Transmission (G-B1): T_m = T_out / (N eta_r), omega_m = N omega_out, N the reducer's absolute ratio, eta_r its cited efficiency or the brief's default
(0.7 strain wave, 0.85 planetary, source_needed). Screen rows, each u = demand / capability, passing at u <= 1:
  reducer peak   T_out_pk against the repeated-peak torque where published, else the rated torque (Joe, 2026-12-02);
  reducer cont   T_out_cont against the rated torque;
  reducer speed  omega_m against the maximum input speed where published, else the average input speed;
  motor cont     T_out_cont / (N eta_r) against the motor's rated torque (T_cont);
  motor peak     T_out_pk / (N eta_r) against T_rep = T_cont (adr-0009 D6: no entry publishes a repeated peak);
  motor speed    omega_m against the motor's speed limit: its published no-load speed at the highest rated voltage not above the 48 V bus
                 (never extrapolated), else min(the maximum mechanical speed, V_bus / (sqrt 2 K_e)) with K_e in Vrms/krpm lead to lead [derived].
A concept is a motor and a reducer row inside one baseline box of data/shoulder/yaw_room.json#/a2/baseline (Ø30 to Ø44, by address; Amendment 1),
split at a reducer length fraction f in {0.3, 0.4, 0.5}: the reducer's envelope diameter and the motor's outer diameter at most D, the reducer's
length at most f L, the motor's at most (1 - f) L. A motor is used at its published stack length only (no extrapolation, G-B3).

Candidates: every frameless entry of catalog/actuators/ (CubeMars RI and RO, and the web K032 stacks) and every row of catalog/reducers/, their values
read as `texts` value by value (Markdown front matter and YAML; G-B2). Per concept: mass, the reflected inertia N^2 (J_rotor + J_reducer input) at
the yaw joint against the arm's inertia about axis 3 (shoulder_demand.Arm from the snapshot, by address), the reducer's back-drive torque if cited,
and what it leaves the elbow: data/shoulder/yaw_elbow_room.json's row at the first start station at or below the concept's lower end.

No arguments. Writes data/shoulder/yaw_concepts.json (generated, tracked, banner keys, no timestamp).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))

import shoulder_demand as sd  # noqa: E402
import yaw_room as yr  # noqa: E402
from envelope.sheet import StopAndAsk  # noqa: E402
from thread import addr  # noqa: E402
from thread.inputs import Inputs  # noqa: E402

OUT = "data/shoulder/yaw_concepts.json"
INPUTS = "data/shoulder/inputs/yaw_concepts.yaml"
DEMAND = "data/shoulder/demand.json"
DEMAND_INPUTS = "data/shoulder/inputs/demand.yaml"
YAW_ROOM = "data/shoulder/yaw_room.json"
ELBOW_ROOM = "data/shoulder/yaw_elbow_room.json"
PACKAGING_INPUTS = "data/shoulder/inputs/packaging.yaml"
ACTUATORS = "catalog/actuators"
REDUCERS = "catalog/reducers"
AXIS = "3"
RPM = 30.0 / math.pi                                   # rpm per rad/s
SEGMENTS = ("upper_arm_right", "forearm_right", "hand_right")

ROW_NAMES = ("basis_loaded", "basis_unloaded", "info_unloaded_540", "info_loaded_360", "info_unloaded_221p8")   # the inputs file's rows, in the order they are built (the JSON sorts its keys)
INFO_BASES = ("memo82_180_540",)
INPUT_KEYS = ([f"rows/{n}" for n in ROW_NAMES] + ["basis"] + [f"information_bases/{n}" for n in INFO_BASES]
              + ["factors/peak", "factors/thermal", "fractions", "ratios", "eta_default/strain_wave", "eta_default/planetary", "boxes/diameter_from",
                 "boxes/diameter_to", "elbow_demand/static", "elbow_demand/s3", "elbow_demand/speed", "shaft/tau_over_sigma_y",
                 "sensitivity/d45_diameter", "sensitivity/d45_motors", "sensitivity/hold"])
MOTOR_READ = ("/id", "/manufacturer", "/model", "/variant", "/category", "/frameless", "/ratings", "/physical/mass_g", "/physical/outer_diameter_mm",
              "/physical/length_mm", "/motor/rotor_inertia_gcm2", "/motor/ke_v_per_krpm", "/extra/max_mechanical_speed_rpm", "/extra/stack_length_mm",
              "/extra/stall_torque_continuous_nm", "/suspect_fields")
REDUCER_READ = ("/id", "/manufacturer", "/model", "/type", "/outer_diameter_mm/value", "/envelope_diameter_mm/value", "/ratings")

INPUTS_DECL = Inputs(
    [f"{INPUTS}#/{k}/value" for k in INPUT_KEYS]
    + [f"{DEMAND}#/D3/trials", f"{DEMAND}#/D4/{AXIS}/static_Nm/design", f"{DEMAND}#/D4/{AXIS}/D1_peak_speed_rad_s", f"{DEMAND}#/D4/{AXIS}/swing_peak_1kg_Nm",
       f"{DEMAND_INPUTS}#/payloads/design/value", f"{DEMAND_INPUTS}#/elbow/flexion_max/value", "snapshot#/elbow_extension",
       f"{YAW_ROOM}#/a2/baseline", f"{YAW_ROOM}#/profile/s_mm", f"{YAW_ROOM}#/profile/r_box_mm", f"{YAW_ROOM}#/ends", f"{YAW_ROOM}#/values/joint_station_mm",
       f"{YAW_ROOM}#/values/yield_strength_MPa", f"{YAW_ROOM}#/values/pinch_station_mm", f"{YAW_ROOM}#/values/pinch_half_width_mm",
       f"{YAW_ROOM}#/values/station_step_mm",
       f"{ELBOW_ROOM}#/rows", f"{PACKAGING_INPUTS}#/bus/nominal/value"]
    + [f"snapshot#/{s}_{k}" for s in SEGMENTS for k in sd.SEG_KEYS], [])


def get(root, a):
    return INPUTS_DECL.get(root, a)


def inp(root, k):
    return get(root, f"{INPUTS}#/{k}/value")


def _r(x, n=4):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return None
    return round(float(x), n) + 0.0


# ---- the catalog, value by value --------------------------------------------------------------------------------------------------------------

def motor_files(root) -> list:
    out = []
    for p in sorted((Path(root) / ACTUATORS).glob("*.md")):
        if p.name.startswith("_"):
            continue
        fm = yaml.safe_load(p.read_text(encoding="utf-8").split("---", 2)[1])
        if fm.get("frameless") is True:
            out.append(p.relative_to(root).as_posix())
    return out


def reducer_files(root) -> list:
    return sorted(p.relative_to(root).as_posix() for p in (Path(root) / REDUCERS).glob("*.yaml"))


def _texts(root, rel, reads, front: bool) -> dict:
    text = (Path(root) / rel).read_text(encoding="utf-8")
    doc = yaml.safe_load(text.split("---", 2)[1] if front else text)
    out = {}
    for ptr in reads:
        ok, v = addr.pointer_get(doc, ptr)
        out[f"{rel}#{ptr}"] = v if ok else None
    return out


def catalog_texts(root) -> dict:
    out = {}
    for rel in motor_files(root):
        out.update(_texts(root, rel, MOTOR_READ, True))
    for rel in reducer_files(root):
        out.update(_texts(root, rel, REDUCER_READ, False))
    return out


def inputs_hash(root: Path = ROOT) -> str:
    return INPUTS_DECL.hash(root, catalog_texts(root))


TEXT_FILES = tuple(motor_files(ROOT) + reducer_files(ROOT))     # for tests that copy the declared files into a root


def v(cited):
    return None if cited is None else cited.get("value")


def motors(root, bus_v) -> list:
    out = []
    for rel in motor_files(root):
        t = {k.split("#", 1)[1]: x for k, x in _texts(root, rel, MOTOR_READ, True).items()}
        usable = [r for r in t["/ratings"] if r.get("voltage_v") is not None and r["voltage_v"] <= bus_v]
        if usable:
            r = max(usable, key=lambda r: r["voltage_v"])
            speed, speed_rule = r.get("no_load_speed_rpm"), f"published no-load speed at {r['voltage_v']} V"
        else:                                                    # rated above the bus only (the K032 at 340 V): derive the speed at the bus
            r = max(t["/ratings"], key=lambda r: r["voltage_v"])
            ke, mech = t["/motor/ke_v_per_krpm"], t["/extra/max_mechanical_speed_rpm"]
            speed = None if ke is None else 1000.0 * bus_v / (math.sqrt(2.0) * ke)
            if mech is not None and (speed is None or mech < speed):
                speed = float(mech)
            speed_rule = f"derived: min(max mechanical speed, {bus_v:g} V / (sqrt 2 K_e)), K_e {ke} Vrms/krpm lead to lead"
        out.append({"file": rel, "id": t["/id"], "name": f"{t['/manufacturer']} {t['/model']}" + (f" {t['/variant']}" if t["/variant"] else ""),
                    "category": t["/category"], "voltage_v": r["voltage_v"], "T_cont_nm": r.get("rated_torque_nm"), "T_peak_nm": r.get("peak_torque_nm"),
                    "speed_limit_rpm": speed, "speed_rule": speed_rule, "mass_g": t["/physical/mass_g"], "od_mm": t["/physical/outer_diameter_mm"],
                    "length_mm": t["/physical/length_mm"], "rotor_gcm2": t["/motor/rotor_inertia_gcm2"], "stack_mm": t["/extra/stack_length_mm"],
                    "T_stall_nm": t["/extra/stall_torque_continuous_nm"], "suspect_fields": list(t["/suspect_fields"] or [])})
    return out


def reducers(root, eta_default) -> list:
    out = []
    for rel in reducer_files(root):
        t = {k.split("#", 1)[1]: x for k, x in _texts(root, rel, REDUCER_READ, False).items()}
        env = t["/envelope_diameter_mm/value"]
        for i, row in enumerate(t["/ratings"]):
            eff = v(row["efficiency"])
            out.append({"file": rel, "id": t["/id"], "row": i, "name": f"{t['/manufacturer']} {t['/model']}", "type": t["/type"],
                        "ratio": v(row["ratio"]), "N": v(row["absolute_ratio"]), "stages": v(row["stages"]),
                        "rated_nm": v(row["rated_torque_nm"]), "rep_nm": v(row["repeated_peak_torque_nm"]), "mom_nm": v(row["momentary_peak_torque_nm"]),
                        "eta": eff if eff is not None else eta_default[t["/type"]], "eta_source": "cited" if eff is not None else "default, source_needed",
                        "max_in_rpm": v(row["max_input_speed_rpm"]), "avg_in_rpm": v(row["average_input_speed_rpm"]), "inertia_gcm2": v(row["input_inertia_gcm2"]),
                        "backdrive_nm": v(row["backdrive_torque_nm"]), "mass_g": v(row["mass_g"]), "length_mm": v(row["length_mm"]),
                        "od_mm": t["/outer_diameter_mm/value"], "envelope_mm": env if env is not None else t["/outer_diameter_mm/value"]})
    return out


# ---- demand ------------------------------------------------------------------------------------------------------------------------------------

def swing_peak(trials, omega, payload, axis=AXIS) -> float:
    return max(abs(float(t["peaks"][axis]["tau_Nm"])) for t in trials if float(t["omega_pk_deg_s"]) == float(omega) and t["payload"] == payload)


def demand(root) -> dict:
    trials = get(root, f"{DEMAND}#/D3/trials")
    summary = get(root, f"{DEMAND}#/D4/{AXIS}/swing_peak_1kg_Nm")
    for w, x in summary.items():                    # the definition check: the summary is the largest |tau| over the design-payload trials
        if abs(swing_peak(trials, float(w), "design") - float(x)) > 1e-9:
            raise StopAndAsk(f"{DEMAND}#/D4/{AXIS}/swing_peak_1kg_Nm/{w} is not the largest |tau| over its trials")
    static = float(get(root, f"{DEMAND}#/D4/{AXIS}/static_Nm/design"))
    speeds = get(root, f"{DEMAND}#/D4/{AXIS}/D1_peak_speed_rad_s")
    fp, ft = float(inp(root, "factors/peak")), float(inp(root, "factors/thermal"))
    basis = [str(n) for n in inp(root, "basis")]
    info = {k: [str(n) for n in inp(root, f"information_bases/{k}")] for k in INFO_BASES}
    for n in basis + [n for v in info.values() for n in v]:
        if n not in ROW_NAMES:
            raise StopAndAsk(f"{INPUTS}: the row set names {n!r}, which is not one of its rows {ROW_NAMES}")
    rows = {}
    for name in ROW_NAMES:
        spec = inp(root, f"rows/{name}")
        w, p = float(spec["omega_deg_s"]), spec["payload"]
        key = f"{w:g}"
        if key not in speeds:
            raise StopAndAsk(f"{DEMAND} holds no peak speed for yaw at {key} deg/s")
        sw = swing_peak(trials, w, p)
        rows[name] = {"omega_deg_s": w, "payload": p, "swing_peak_Nm": sw, "static_Nm": static, "omega_out_rad_s": float(speeds[key]),
                      "T_out_pk_Nm": fp * sw, "T_out_cont_Nm": ft * static, "basis": name in basis,
                      "addresses": {"swing_peak": f"{DEMAND}#/D3/trials (max |peaks/{AXIS}/tau_Nm| at {key} deg/s, payload {p})",
                                    "static": f"{DEMAND}#/D4/{AXIS}/static_Nm/design", "omega": f"{DEMAND}#/D4/{AXIS}/D1_peak_speed_rad_s/{key}"}}
    return {"rows": rows, "basis": basis, "information_bases": info, "factors": {"peak": fp, "thermal": ft},
            "summary_check": {k: float(x) for k, x in summary.items()}}


def arm_inertia_axis3(root) -> dict:
    """The arm's inertia about axis 3 (the humerus axis through the SJC), from shoulder_demand.Arm on the snapshot: at elbow 0 and its largest over the
    elbow range, unloaded and with the design payload."""
    seg = {s: {k: float(get(root, f"snapshot#/{s}_{k}")) for k in sd.SEG_KEYS} for s in SEGMENTS}
    arm = sd.Arm(seg)
    a3 = -arm.E / np.linalg.norm(arm.E)
    lo = -float(get(root, "snapshot#/elbow_extension"))
    hi = float(get(root, f"{DEMAND_INPUTS}#/elbow/flexion_max/value"))
    mp = float(get(root, f"{DEMAND_INPUTS}#/payloads/design/value"))
    out = {}
    for label, m in (("none", 0.0), ("design", mp)):
        vals = [(float(a3 @ arm.inertia_O(e, m) @ a3), float(e)) for e in np.arange(math.ceil(lo), hi + 1e-9, 1.0)]
        mx = max(vals)
        out[label] = {"payload_kg": m, "at_elbow_0_kgm2": _r(float(a3 @ arm.inertia_O(0.0, m) @ a3), 6), "max_kgm2": _r(mx[0], 6), "max_at_elbow_deg": mx[1]}
    return out


# ---- the screen --------------------------------------------------------------------------------------------------------------------------------

def transmit(T_out, w_out, N, eta):
    """G-B1: the motor's torque and speed through a reducer of ratio N and efficiency eta (motoring)."""
    return T_out / (N * eta), N * w_out


def utilizations(m, g, row) -> dict:
    N, eta = g["N"], g["eta"]
    T_m_pk, w_m = transmit(row["T_out_pk_Nm"], row["omega_out_rad_s"], N, eta)
    T_m_cont, _ = transmit(row["T_out_cont_Nm"], row["omega_out_rad_s"], N, eta)
    cap_red = g["rep_nm"] if g["rep_nm"] is not None else g["rated_nm"]
    cap_speed = g["max_in_rpm"] if g["max_in_rpm"] is not None else g["avg_in_rpm"]
    u = {"reducer_peak": row["T_out_pk_Nm"] / cap_red, "reducer_cont": row["T_out_cont_Nm"] / g["rated_nm"], "reducer_speed": w_m * RPM / cap_speed,
         "motor_cont": T_m_cont / m["T_cont_nm"], "motor_peak": T_m_pk / m["T_cont_nm"],
         "motor_speed": (w_m * RPM / m["speed_limit_rpm"]) if m["speed_limit_rpm"] else math.inf}
    return {"u": u, "worst": max(u, key=u.get), "worst_u": max(u.values()), "T_m_pk_Nm": T_m_pk, "T_m_cont_Nm": T_m_cont, "omega_m_rpm": w_m * RPM}


def hold_utilizations(g, row, u) -> dict:
    """S-H: the static hold carried by a brake or a self-locking stage. The motor's continuous row (the static hold) is dropped and its peak rows kept;
    the reducer's hold is checked against its repeated-peak torque where published, else its rated torque (`reducer_hold` replaces `reducer_cont`)."""
    cap = g["rep_nm"] if g["rep_nm"] is not None else g["rated_nm"]
    out = {k: x for k, x in u.items() if k not in ("motor_cont", "reducer_cont")}
    out["reducer_hold"] = row["T_out_cont_Nm"] / cap
    return {"u": out, "worst": max(out, key=out.get), "worst_u": max(out.values())}


def verdict(res: dict, names) -> dict:
    """A concept's verdict at a row set: it passes when every row of every named row passes; its worst row and the speed row it falls on."""
    at = max(names, key=lambda n: res[n]["worst_u"])
    return {"pass": bool(all(res[n]["worst_u"] <= 1.0 for n in names)), "worst_u": _r(res[at]["worst_u"]), "worst_row": res[at]["worst"], "at": at}


def boxes(root, d_lo, d_hi) -> list:
    out = []
    for b in get(root, f"{YAW_ROOM}#/a2/baseline"):
        if d_lo - 1e-9 <= b["D_mm"] <= d_hi + 1e-9 and b["overall"]["s_mm"]:
            out.append({"D_mm": b["D_mm"], "L_mm": b["overall"]["length_mm"], "s_mm": b["overall"]["s_mm"], "below_sjc_mm": b["overall"]["below_sjc_mm"]})
    return out


def elbow_left(rows, lower_end_below_sjc):
    """The B-E1 row at the first start station at or below a lower end, and its largest-volume cylinder."""
    row = next((r for r in rows if r["s0_below_sjc_mm"] >= lower_end_below_sjc - 1e-9), None)
    if row is None:
        return None
    best = max(row["cylinders"], key=lambda c: c["D_mm"] ** 2 * c["length_mm"])
    return {"s0_below_sjc_mm": row["s0_below_sjc_mm"], "free_volume_l": row["free_volume_l"],
            "best_cylinder": {k: best.get(k) for k in ("D_mm", "length_mm", "below_sjc_mm", "offset_mm")},
            "cylinders_D_length_mm": {f"{c['D_mm']:g}": c["length_mm"] for c in row["cylinders"]}}


def screen(root, motors_, reducers_, boxes_, fractions, rows, I_arm, elbow_rows, info_bases=None) -> list:
    info_bases = info_bases or {}
    basis_names = [n for n in rows if rows[n]["basis"]]
    out = []
    for bx in boxes_:
        D, L = bx["D_mm"], bx["L_mm"]
        for f in fractions:
            for g in reducers_:
                if g["envelope_mm"] > D + 1e-9 or g["length_mm"] > f * L + 1e-9:
                    continue
                for m in motors_:
                    if m["od_mm"] is None or m["length_mm"] is None or m["T_cont_nm"] is None:
                        continue
                    if m["od_mm"] > D + 1e-9 or m["length_mm"] > (1.0 - f) * L + 1e-9:
                        continue
                    res = {name: utilizations(m, g, row) for name, row in rows.items()}
                    held = {name: hold_utilizations(g, rows[name], r["u"]) for name, r in res.items()}
                    worst = verdict(res, basis_names)
                    length = m["length_mm"] + g["length_mm"]
                    J = (m["rotor_gcm2"] or 0.0) + (g["inertia_gcm2"] or 0.0)
                    refl = g["N"] ** 2 * J * 1e-7
                    out.append({"box": {"D_mm": D, "L_mm": L, "below_sjc_mm": bx["below_sjc_mm"]}, "fraction": f, "motor": m["id"], "reducer": g["id"],
                                "reducer_row": g["row"], "ratio": g["ratio"], "N": g["N"], "eta": g["eta"], "eta_source": g["eta_source"],
                                "length_mm": _r(length, 2), "lower_end_below_sjc_mm": _r(bx["below_sjc_mm"][0] + length, 2),
                                "mass_g": _r((m["mass_g"] or 0.0) + (g["mass_g"] or 0.0), 1),
                                "reflected_inertia_kgm2": _r(refl, 6), "reflected_over_arm_max": _r(refl / I_arm["design"]["max_kgm2"], 4),
                                "backdrive_nm": g["backdrive_nm"],
                                "rows": {n: {"u": {k: _r(x) for k, x in r["u"].items()}, "worst": r["worst"], "worst_u": _r(r["worst_u"]),
                                             "T_m_pk_Nm": _r(r["T_m_pk_Nm"], 5), "T_m_cont_Nm": _r(r["T_m_cont_Nm"], 5), "omega_m_rpm": _r(r["omega_m_rpm"], 1)}
                                         for n, r in res.items()},
                                "basis_worst_u": worst["worst_u"], "basis_worst_row": worst["worst_row"], "basis_worst_at": worst["at"],
                                "pass": worst["pass"],
                                "information": {k: verdict(res, names) for k, names in info_bases.items()},
                                "unused_length_mm": _r(L - length, 2),
                                "S_H": {"rows": {n: {"u": {k: _r(x) for k, x in h["u"].items()}, "worst": h["worst"], "worst_u": _r(h["worst_u"])}
                                                 for n, h in held.items()},
                                        "basis": verdict(held, basis_names),
                                        "information": {k: verdict(held, names) for k, names in info_bases.items()}},
                                "elbow_left": elbow_left(elbow_rows, bx["below_sjc_mm"][0] + length),
                                "elbow_left_at_box_end": elbow_left(elbow_rows, bx["below_sjc_mm"][1])})
    out.sort(key=lambda c: (c["box"]["D_mm"], c["basis_worst_u"], c["motor"], c["reducer"], c["reducer_row"], c["fraction"]))
    return out


def requirement(rows, boxes_, fractions, ratios, eta_default) -> list:
    """The motor a reducer of ratio N would need, per box and split: torque (continuous and peak, at the basis), speed, and the torque per unit active
    length the motor's (1 - f) L must deliver as its continuous rating (T_rep = T_cont)."""
    basis = [r for r in rows.values() if r["basis"]]
    T_pk = max(r["T_out_pk_Nm"] for r in basis)
    T_cont = basis[0]["T_out_cont_Nm"]
    w = max(r["omega_out_rad_s"] for r in basis)
    out = []
    for bx in boxes_:
        for f in fractions:
            Lm = (1.0 - f) * bx["L_mm"]
            for N in ratios:
                for kind, eta in eta_default.items():
                    tm_pk, wm = transmit(T_pk, w, N, eta)
                    tm_c, _ = transmit(T_cont, w, N, eta)
                    need = max(tm_pk, tm_c)
                    out.append({"D_mm": bx["D_mm"], "L_mm": bx["L_mm"], "fraction": f, "motor_length_mm": _r(Lm, 2), "reducer_length_mm": _r(f * bx["L_mm"], 2),
                                "N": N, "eta_kind": kind, "eta": eta, "T_m_cont_Nm": _r(tm_c, 5), "T_m_pk_Nm": _r(tm_pk, 5), "omega_m_rpm": _r(wm * RPM, 1),
                                "T_cont_needed_Nm": _r(need, 5), "per_active_length_Nm_per_m": _r(need / (Lm / 1000.0), 3)})
    return out


def stack_lines(motors_) -> list:
    """[derived, vendor points]: for each family with two or more published stacks, the line through them (segments between points), reported only."""
    fam = {}
    for m in motors_:
        if m["stack_mm"] is not None:
            fam.setdefault((m["name"].split(" ")[0], m["od_mm"]), []).append(m)
    out = []
    for (vendor, od), ms in sorted(fam.items()):
        if len(ms) < 2:
            continue
        pts = sorted((m["stack_mm"], m["T_cont_nm"], m["T_stall_nm"], m["id"]) for m in ms)
        segs = [{"from_stack_mm": a[0], "to_stack_mm": b[0], "rated_Nm_per_mm": _r((b[1] - a[1]) / (b[0] - a[0]), 6),
                 "stall_Nm_per_mm": _r((b[2] - a[2]) / (b[0] - a[0]), 6) if a[2] is not None and b[2] is not None else None} for a, b in zip(pts, pts[1:])]
        out.append({"family": vendor, "od_mm": od, "label": "[derived, vendor points]; not used by the screen (no stack is extrapolated)",
                    "points": [{"id": p[3], "stack_mm": p[0], "rated_Nm": p[1], "stall_Nm": p[2]} for p in pts], "segments": segs})
    return out


def output_path(root, rows, boxes_) -> dict:
    """The shaft from a box's top to the yaw stage, at the basis T_out_pk: a solid shaft's diameter at tau = sigma_y x tau_over_sigma_y [source needed],
    and the narrowest box radius it passes. Group A's boxes all begin at the stage's lower face; a box below the pinch zone begins lower."""
    sig = float(get(root, f"{YAW_ROOM}#/values/yield_strength_MPa"))
    k = float(inp(root, "shaft/tau_over_sigma_y"))
    tau = sig * k
    T = max(r["T_out_pk_Nm"] for r in rows.values() if r["basis"])
    d = (16.0 * T * 1000.0 / (math.pi * tau)) ** (1.0 / 3.0)
    s = get(root, f"{YAW_ROOM}#/profile/s_mm")
    rb = get(root, f"{YAW_ROOM}#/profile/r_box_mm")
    ends = get(root, f"{YAW_ROOM}#/ends")
    jst = float(get(root, f"{YAW_ROOM}#/values/joint_station_mm"))
    stage = float(ends["stage_lower_face_s_mm"])
    p, hw = float(get(root, f"{YAW_ROOM}#/values/pinch_station_mm")), float(get(root, f"{YAW_ROOM}#/values/pinch_half_width_mm"))
    starts = sorted({b["s_mm"][0] for b in boxes_})
    below = p + hw
    path = [(x, r) for x, r in zip(s, rb) if stage - 1e-9 <= x <= below + 1e-9]
    rmin = min(path, key=lambda t: t[1])
    return {"tau_MPa": _r(tau, 2), "tau_rule": f"sigma_y {sig:g} MPa x {k:.6f} (von Mises; source_needed, Joe 2026-12-02)", "T_out_pk_Nm": _r(T, 4),
            "solid_shaft_d_mm": _r(d, 2), "boxes_start_at_stage": all(abs(x - stage) < 1e-6 for x in starts),
            "below_pinch": {"from_s_mm": below, "to_s_mm": stage, "narrowest_r_box_mm": rmin[1], "at_s_mm": rmin[0], "below_sjc_mm": _r(rmin[0] - jst, 2),
                            "fits": bool(d / 2.0 <= rmin[1])}}


def concept_key(c) -> dict:
    return {"box_D_mm": c["box"]["D_mm"], "fraction": c["fraction"], "motor": c["motor"], "reducer": c["reducer"], "reducer_row": c["reducer_row"],
            "ratio": c["ratio"]}


def shortfalls(rows_u: dict, names) -> dict:
    """Every failing row (u > 1) at the named speed rows, as u - 1 in per cent."""
    return {n: {k: _r(100.0 * (x - 1.0), 1) for k, x in rows_u[n]["u"].items() if x is not None and x > 1.0} for n in names}


def per_box_summary(concepts, bxs, pick, names, rows_of=lambda c: c["rows"]) -> dict:
    """Per box: how many concepts are screened and pass at a verdict (pick(c) -> {pass, worst_u, ...}), the best passing one, and the three closest
    failures with every failing row at the verdict's speed rows."""
    out = {}
    for bx in bxs:
        cs = sorted((c for c in concepts if c["box"]["D_mm"] == bx["D_mm"]),
                    key=lambda c: (pick(c)["worst_u"], c["motor"], c["reducer"], c["reducer_row"], c["fraction"]))
        passing = [c for c in cs if pick(c)["pass"]]
        fails = [c for c in cs if not pick(c)["pass"]][:3]
        out[f"{bx['D_mm']:g}"] = {
            "box": bx, "concepts_screened": len(cs), "passing": len(passing),
            "best": ({**concept_key(passing[0]), "verdict": pick(passing[0]), "length_mm": passing[0]["length_mm"], "mass_g": passing[0]["mass_g"],
                      "unused_length_mm": passing[0]["unused_length_mm"]} if passing else None),
            "closest_failures": [{"motor": c["motor"], "reducer": c["reducer"], "ratio": c["ratio"], "fraction": c["fraction"], "worst_u": pick(c)["worst_u"],
                                  "worst_row": pick(c)["worst_row"], "at": pick(c)["at"], "length_mm": c["length_mm"], "mass_g": c["mass_g"],
                                  "unused_length_mm": c["unused_length_mm"], "shortfalls_pct": shortfalls(rows_of(c), names)} for c in fails]}
    return out


def d45_box(root, D: float) -> dict:
    """S-D45's box: yaw_room's own box function over the committed baseline profile (the stations from the yaw stage's lower face to the elbow zone at
    Group A's step, data/shoulder/yaw_room.json by address), as Group A builds its baseline boxes."""
    s = [float(x) for x in get(root, f"{YAW_ROOM}#/profile/s_mm")]
    rb = get(root, f"{YAW_ROOM}#/profile/r_box_mm")
    ends = get(root, f"{YAW_ROOM}#/ends")
    jst = float(get(root, f"{YAW_ROOM}#/values/joint_station_mm"))
    step = float(get(root, f"{YAW_ROOM}#/values/station_step_mm"))
    pz = (float(get(root, f"{YAW_ROOM}#/values/pinch_station_mm")), float(get(root, f"{YAW_ROOM}#/values/pinch_half_width_mm")))
    prof = dict(zip(s, rb))
    s_bl = yr.samples(float(ends["stage_lower_face_s_mm"]), float(ends["elbow_zone_upper_face_s_mm"]), step)
    missing = [x for x in s_bl if x not in prof]
    if missing:
        raise StopAndAsk(f"{YAW_ROOM}#/profile lacks the baseline stations {missing[:3]}")
    b = yr.boxes(s_bl, [prof[x] for x in s_bl], [float(D)], pz)[0]
    for z in ("overall", "above", "through", "below"):
        if b[z]["s_mm"]:
            b[z]["below_sjc_mm"] = [_r(x - jst, 3) for x in b[z]["s_mm"]]
    margin = min(prof[x] for x in s_bl if b["overall"]["s_mm"] and b["overall"]["s_mm"][0] - 1e-9 <= x <= b["overall"]["s_mm"][1] + 1e-9) - D / 2.0 \
        if b["overall"]["s_mm"] else None
    return {**b, "least_radial_margin_mm": _r(margin, 3), "stations": len(s_bl)}


def build(root: Path = ROOT) -> dict:
    root = Path(root)
    bus = float(get(root, f"{PACKAGING_INPUTS}#/bus/nominal/value"))
    eta_default = {"strain_wave": float(inp(root, "eta_default/strain_wave")), "planetary": float(inp(root, "eta_default/planetary"))}
    dem = demand(root)
    rows = dem["rows"]
    basis_names, info = dem["basis"], dem["information_bases"]
    ms, gs = motors(root, bus), reducers(root, eta_default)
    bxs = boxes(root, float(inp(root, "boxes/diameter_from")), float(inp(root, "boxes/diameter_to")))
    fractions = [float(x) for x in inp(root, "fractions")]
    ratios = [float(x) for x in inp(root, "ratios")]
    I_arm = arm_inertia_axis3(root)
    elbow_rows = get(root, f"{ELBOW_ROOM}#/rows")
    concepts = screen(root, ms, gs, bxs, fractions, rows, I_arm, elbow_rows, info)
    basis_pick = lambda c: {"pass": c["pass"], "worst_u": c["basis_worst_u"], "worst_row": c["basis_worst_row"], "at": c["basis_worst_at"]}  # noqa: E731
    per_box = per_box_summary(concepts, bxs, basis_pick, basis_names)
    information = {k: {"rows": names, "passing": [concept_key(c) for c in concepts if c["information"][k]["pass"]],
                       "per_box": per_box_summary(concepts, bxs, lambda c, k=k: c["information"][k], names)} for k, names in info.items()}

    # ---- S-H: the static hold on a brake (every concept of the basis screen, re-judged) ----
    sh_rows = lambda c: c["S_H"]["rows"]  # noqa: E731
    s_h = {"rule": "the static hold is carried by a brake or a self-locking stage [design, the arm speed source brief, T6]: motor_cont dropped (the motor's "
                   "continuous duty is unchecked until a duty cycle exists, adr-0009's recurrence class), the peak rows kept; the reducer's hold against its "
                   "repeated-peak torque where published, else its rated torque (reducer_hold). The brake is not sized: unused_length_mm is the box's length "
                   "less the concept's",
           "passing": [concept_key(c) for c in concepts if c["S_H"]["basis"]["pass"]],
           "pass_that_failed_at_the_basis": [concept_key(c) for c in concepts if c["S_H"]["basis"]["pass"] and not c["pass"]],
           "per_box": per_box_summary(concepts, bxs, lambda c: c["S_H"]["basis"], basis_names, sh_rows),
           "information": {k: {"passing": [concept_key(c) for c in concepts if c["S_H"]["information"][k]["pass"]],
                               "per_box": per_box_summary(concepts, bxs, lambda c, k=k: c["S_H"]["information"][k], names, sh_rows)}
                           for k, names in info.items()}}

    # ---- S-D45: a Ø45 box with the inputs file's motors (Parker K044) ----
    D45 = float(inp(root, "sensitivity/d45_diameter"))
    ids45 = [str(x) for x in inp(root, "sensitivity/d45_motors")]
    m45 = [m for m in ms if m["id"] in ids45]
    if sorted(m["id"] for m in m45) != sorted(ids45):
        raise StopAndAsk(f"{INPUTS}#/sensitivity/d45_motors names an entry that catalog/actuators/ does not hold as a frameless motor")
    b45 = d45_box(root, D45)
    bx45 = [{"D_mm": D45, "L_mm": b45["overall"]["length_mm"], "s_mm": b45["overall"]["s_mm"], "below_sjc_mm": b45["overall"]["below_sjc_mm"]}] \
        if b45["overall"]["s_mm"] else []
    c45 = screen(root, m45, gs, bx45, fractions, rows, I_arm, elbow_rows, info)
    s_d45 = {"box": b45, "box_rule": "yaw_room.boxes over data/shoulder/yaw_room.json#/profile at the baseline stations (yaw stage lower face to the elbow zone, "
                                     "the profile's step), as Group A's a2 baseline",
             "motors": ids45, "reducers_that_fit": sorted({(g["id"], g["envelope_mm"]) for g in gs if g["envelope_mm"] <= D45 + 1e-9}),
             "concepts": c45, "passing": [concept_key(c) for c in c45 if c["pass"]],
             "per_box": per_box_summary(c45, bx45, basis_pick, basis_names),
             "information": {k: {"passing": [concept_key(c) for c in c45 if c["information"][k]["pass"]],
                                 "per_box": per_box_summary(c45, bx45, lambda c, k=k: c["information"][k], names)} for k, names in info.items()},
             "with_S_H": {"passing": [concept_key(c) for c in c45 if c["S_H"]["basis"]["pass"]],
                          "per_box": per_box_summary(c45, bx45, lambda c: c["S_H"]["basis"], basis_names, sh_rows)}}
    excluded = {"motors": [{"id": m["id"], "od_mm": m["od_mm"], "length_mm": m["length_mm"],
                            "fits_a_box": any(m["od_mm"] <= b["D_mm"] and m["length_mm"] <= 0.7 * b["L_mm"] for b in bxs)} for m in ms],
                "reducers": sorted({(g["id"], g["envelope_mm"]) for g in gs if not any(g["envelope_mm"] <= b["D_mm"] for b in bxs)})}
    return {
        "schema": "yaw-concepts/2", "generated_by": "analysis/yaw_concepts.py", "inputs": f"sha256:{inputs_hash(root)}", "arguments": {},
        "inputs_file": INPUTS, "bus_v": bus, "eta_default": eta_default, "fractions": fractions, "ratios": ratios,
        "demand": dem, "arm_inertia_axis3": I_arm,
        "elbow_demand": {"static_Nm": inp(root, "elbow_demand/static"), "s3_Nm": inp(root, "elbow_demand/s3"), "speed_rad_s": inp(root, "elbow_demand/speed")},
        "boxes": bxs,
        "candidates": {"motors": ms, "reducers": gs, "excluded": excluded},
        "requirement": requirement(rows, bxs, fractions, ratios, eta_default),
        "stack_lines": stack_lines(ms),
        "concepts": concepts, "passing": [c for c in concepts if c["pass"]], "per_box": per_box,
        "information": information, "S_H": s_h, "S_D45": s_d45,
        "output_path": output_path(root, rows, bxs),
        "rules": {"screen": "adr-0009 D4's task factors as a screen; reducer torque against the repeated peak where published, else the rated torque (Joe, 2026-12-02); motor T_rep = T_cont (adr-0009 D6)",
                  "fit": "reducer envelope and motor O.D. at most the box's D; reducer length at most f L, motor length at most (1 - f) L; lengths add with no allowance for a coupling or bearing",
                  "basis": "a concept passes when every row passes at every row of the inputs file's basis (arm speed source brief, Amendment 1: 180 deg/s with "
                           "1 kg and 331.8 deg/s unloaded); every other row, and each information basis (memo 82's 180 / 540), is information only",
                  "elbow_left": "data/shoulder/yaw_elbow_room.json's row at the first start station at or below the concept's (or its box's) lower end; its largest-volume cylinder"},
    }


def _default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, tuple):
        return list(o)
    raise TypeError(type(o))


def render(result: dict) -> str:
    return json.dumps(result, indent=1, sort_keys=True, default=_default) + "\n"


def main(argv) -> int:
    if argv:
        print("analysis/yaw_concepts.py takes no arguments", file=sys.stderr)
        return 2
    result = build(ROOT)
    with open(ROOT / OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(result))
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
