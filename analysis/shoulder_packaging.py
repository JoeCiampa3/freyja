"""analysis/shoulder_packaging.py (shoulder packaging brief): does a real actuator from catalog/actuators/ meet its gimbal axis's capability screen and fit its
room, through a transmission that also fits. Roll (axis 2) first, then pitch (axis 1), then yaw (axis 3). It closes adr-0025 D4(f), the placement check;
it selects nothing (brief decision 1: adr-0009's factors on the hinge demand through stated transmission proxies, a feasibility screen, not adr-0009's map).

The screen (adr-0009 D4, task class, used as a screen). Per candidate, per rated voltage of its entry (never extrapolated), per transmission:
  thermal         1.25 x the static hold at the actuator against T_cont;
  recurring peak  1.25 x the 95th percentile of the trial peaks at the actuator against T_rep = T_cont (adr-0009 D6: no T_rep is published);
  envelope        every (1.25 tau, omega) sample inside the boundary, torque no higher than T_rep;
  tail            every (tau, omega) sample inside the boundary up to T_mom (the datasheet peak);
  speed           every |omega| at the actuator below no_load_speed (speed takes no factor; its margin is the bus voltage, which has no record);
  life            unrated: no entry gives a life rating, so the row does not close (adr-0009 D6).
The boundary is the line through (0, no_load_speed) and (rated_torque, rated_speed), clipped at the row's torque limit [design, the brief: built from
cited points]; in the braking quadrants (tau omega < 0) it is the limit up to no_load_speed (adr-0009 D4). A row passes at u <= 1.
Cases: the inputs file's loaded row (180 deg/s, 1 kg) and unloaded row (221.8 deg/s, no payload, since adr-0025 Amendments 2026-12-26; 331.8 before),
every trial of each, from data/shoulder/demand.json's samples; its information pairs (360 / 540, 360 / 720) are screened the same way and decide nothing.

Transmissions. Power flows from the actuator in a motoring sample and from the joint in a braking one (adr-0009 D2(c)); the static hold is taken as
motoring, so conduit friction is paid on it (the brief). For a ratio N (actuator speed / joint speed), efficiency eta and conduit loss L = e^(mu sum theta):
  motoring  tau_act = tau_joint L / (N eta),   braking  tau_act = tau_joint eta / (N L),   omega_act = N omega_joint.
A Bowden chain has N = r_cap / r_drum and eta = the capstan's: G3's tau_act = tau_joint e^(mu sum theta) r_drum / (r_cap eta_cap).

Geometry. The thorax model body frame (x anterior, y left, z up, mm, origin at the CJC); the envelope SJC and memo 70's corridor nodes by address from
data/shoulder/room.json; shell t by address. The keep-out is adr-0025 D8(b)'s reservation held in this script only (brief decision 3): the joint ball and
the clavicle member (memo 72 T0a's on-state radius), rotated about P to delta theta_res in every direction perpendicular to the member, union the ball moved
60 mm along the member, as an exact signed distance (KeepOut). A fit (the oracle's terms, docs/schemas/envelope-oracle.md) has skin margin >= t (held by
the thorax region, no slab), every reserved component's margin >= 0 with reservations on (and trivially off), the keep-out's margin >= 0, and every part
placed before it clear.

Input hashes are address-level (brief decision 4, memo 73 finding 1): every value is read through INPUTS_DECL; the catalog entries' front matter, which no
address can name (a Markdown file), enters as `texts`, value by value. The envelope cache is recorded by sha256 and tied to the ledgers' inputs.

No arguments. Writes data/shoulder/packaging.json (generated, tracked, banner keys, no timestamp).
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))

import shoulder_fall_arc as fa  # noqa: E402
import shoulder_room as sr  # noqa: E402
from envelope import field, frames, ledger, occupancy, oracle, registry  # noqa: E402
from envelope.sheet import StopAndAsk  # noqa: E402
import parallel  # noqa: E402  (memo 114: the chest placements and the arm fits run in worker processes)
from thread import addr  # noqa: E402
from thread.inputs import Inputs  # noqa: E402

OUT = "data/shoulder/packaging.json"
INPUTS = "data/shoulder/inputs/packaging.yaml"
DEMAND = "data/shoulder/demand.json"
ROOM = "data/shoulder/room.json"
FALL_ARC = "data/shoulder/fall_arc.json"
FALL_ARC_INPUTS = "data/shoulder/inputs/fall_arc.yaml"
AXIS_SEARCH = "data/shoulder/axis_search.json"
ARM_LEDGER = "data/envelope/upper_arm_R.yaml"
THORAX_LEDGER = "data/envelope/thorax.yaml"
HAND_ARM = "thread/records/lc.fall-hand-arm.yaml"
YAW_INPUTS = "data/shoulder/inputs/yaw_concepts.yaml"     # the adr-0046 rule's one home (the shoulder rerun brief, Group A), read by address
CATALOG_DIR = "catalog/actuators"
PROVISIONAL = "provisional (adr-0046 D3)"                 # a frameless kit's thermal rows: the design's mounting is not the vendor's
AXES = (1, 2, 3)
AXIS_NAME = {1: "pitch", 2: "roll", 3: "yaw"}
STATIONS = [float(s) for s in range(0, 300, 10)]     # the arm ledger's 10 mm stations below its field top (the dip check and Y1 read them)

INPUT_KEYS = ["bus/nominal", "bus/minimum", "speed_rows/loaded", "speed_rows/unloaded", "speed_rows/information", "speed_rows/static_payload", "speed_rows/sensitivity_loaded",
              "speed_rows/sensitivity_unloaded", "factors/envelope", "factors/recurring_peak", "factors/tail", "factors/thermal", "stage/ratio", "stage/efficiency",
              "ratio_scan_step", "capstan/r_min", "capstan/efficiency", "bowden/mu", "cable/safety_factor", "cable/diameter", "cable/breaking_load", "cable/bend_ratio",
              "conduit/outer_diameter", "conduit/inner_diameter", "harness", "tube_wall", "bundle/enclosing_ratio", "keep_out/cap", "keep_out/axial_travel",
              "keep_out/c", "keep_out/inset", "keep_out/reference_dtheta", "search/directions", "search/verified_per_direction", "search/arm_step",
              "yaw/section", "yaw/dip"]
DEMAND_ADDRS = ["/D3/trials", "/D3/kinematics", "/samples/torque", "/samples/kinematics", "/samples/s", "/D1/least_angle_to_singular_line_deg"] + \
               [f"/D4/{a}/{k}" for a in AXES for k in ("static_Nm/design", "D1_peak_speed_rad_s")]
ROOM_ADDRS = ["/gates/G-B1/sjc_mm", "/ball/R_B_mm", "/m4/rows", "/axes/basis/m1/s_mm", "/axes/basis/m1/r_mm", "/axes/basis/u1/used",
              "/cache/thorax/sha256", "/cache/upper_arm_R/sha256"]
SECTION_COLS = (f"cheb_r_{ledger.INNER}_mm", "cheb_cx_mm", "cheb_cy_mm")
LEDGER_ADDRS = [f"{ARM_LEDGER}#/stations/joint_station_mm", f"{ARM_LEDGER}#/sheet_length_mm", f"{ARM_LEDGER}#/pinch_stations", f"{ARM_LEDGER}#/inputs_sha256_12",
                f"{THORAX_LEDGER}#/inputs_sha256_12"]

# The catalog values the script reads, per entry (front matter pointers). Hashed as texts: `catalog/actuators/<file>#<pointer>` -> the value.
CATALOG_READ = ("/id", "/category", "/frameless", "/manufacturer", "/model", "/ratings", "/mechanical/reduction_ratio", "/physical/mass_g",
                "/physical/outer_diameter_mm", "/physical/length_mm", "/physical/hollow_bore_mm", "/motor/km_nm_per_sqrt_w", "/motor/rotor_inertia_gcm2",
                "/suspect_fields", "/price_usd")
RATING_KEYS = ("rated_torque_nm", "rated_speed_rpm", "peak_torque_nm", "no_load_speed_rpm")

INPUTS_DECL = Inputs([f"{INPUTS}#/{k}/value" for k in INPUT_KEYS]
                     + [f"{DEMAND}#{p}" for p in DEMAND_ADDRS] + [f"{ROOM}#{p}" for p in ROOM_ADDRS]
                     + [f"{FALL_ARC}#/rows", f"{FALL_ARC}#/s_res_mm", f"{FALL_ARC_INPUTS}#/eta/value", f"{FALL_ARC_INPUTS}#/stroke_factor/value", f"{HAND_ARM}#/source/energy_j",
                        f"{AXIS_SEARCH}#/basins/1/spans/q1_span_deg", f"{AXIS_SEARCH}#/basins/1/spans/q2_span_deg", f"{sr.SHELL[0]}#{sr.SHELL[1]}"]
                     + [f"{YAW_INPUTS}#/gearless/{k}/value" for k in ("categories", "repeated_peak", "thermal_swing")]
                     + [f"{sr.ARM_SECTIONS}#/{s}/{c}" for s in STATIONS for c in SECTION_COLS] + LEDGER_ADDRS,
                     [sr.RESERVED, sr.ARM_CAD])

MM_PER_IN = 25.4


# ---- reading --------------------------------------------------------------------------------------------------------------------------------

def get(root, address):
    return INPUTS_DECL.get(root, address)


def inp(root, key):
    return get(root, f"{INPUTS}#/{key}/value")


def rules_of(root) -> dict:
    """adr-0046 as the yaw screen's inputs file states it (its one home): which catalog categories are gearless (D4), their T_rep (D1: T_mom, or T_cont to
    restore adr-0009 D6's default) and whether their swing cases enter the thermal row (D2: `pooled_rms_continuous`, anything else switches it off)."""
    rp = str(get(root, f"{YAW_INPUTS}#/gearless/repeated_peak/value"))
    if rp not in ("T_mom", "T_cont"):
        raise StopAndAsk(f"{YAW_INPUTS}#/gearless/repeated_peak is {rp!r}: T_mom or T_cont")
    return {"gearless": frozenset(str(c) for c in get(root, f"{YAW_INPUTS}#/gearless/categories/value")), "repeated_peak": rp,
            "thermal_swing": str(get(root, f"{YAW_INPUTS}#/gearless/thermal_swing/value")) == "pooled_rms_continuous"}


def is_gearless(e, rules) -> bool:
    """adr-0046 D4: read from the entry's category alone."""
    return e.get("category") in rules["gearless"]


def gearless_rule(e, rules):
    """What adr-0046 changes for one entry's rows: None for every element it does not cover (adr-0009 D6 unchanged)."""
    if not is_gearless(e, rules):
        return None
    return {"repeated_peak": rules["repeated_peak"], "thermal_swing": rules["thermal_swing"]}


def catalog_files(root) -> list:
    """Every actuator entry in catalog/actuators/ (the index and the schema are not entries)."""
    return sorted(p.relative_to(root).as_posix() for p in (Path(root) / CATALOG_DIR).glob("*.md") if not p.name.startswith("_"))


def front_matter(root, rel) -> dict:
    text = (Path(root) / rel).read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise StopAndAsk(f"{rel}: no YAML front matter")
    return yaml.safe_load(text.split("---", 2)[1])


def catalog_texts(root) -> dict:
    """The catalog values read, as `texts` for the inputs hash: {file#pointer: value}."""
    out = {}
    for rel in catalog_files(root):
        fm = front_matter(root, rel)
        for ptr in CATALOG_READ:
            ok, v = addr.pointer_get(fm, ptr)
            out[f"{rel}#{ptr}"] = v if ok else None
    return out


def inputs_hash(root: Path = ROOT) -> str:
    return INPUTS_DECL.hash(root, catalog_texts(root))


def entry(root, rel) -> dict:
    """One catalog entry as the screen reads it: only the CATALOG_READ values (so the hash covers every value used)."""
    t = {k.split("#", 1)[1]: v for k, v in catalog_texts_one(root, rel).items()}
    suspect = list(t["/suspect_fields"] or [])
    ratings = []
    for k, r in enumerate(t["/ratings"]):
        missing = [x for x in RATING_KEYS if r.get(x) is None]
        ratings.append({"voltage_v": r["voltage_v"], "index": k, "missing": missing, **{x: r.get(x) for x in RATING_KEYS}})
    used = {"ratings", "mechanical.reduction_ratio", "physical.mass_g", "physical.outer_diameter_mm", "physical.length_mm", "physical.hollow_bore_mm",
            "motor.km_nm_per_sqrt_w", "motor.rotor_inertia_gcm2"}
    return {"file": rel, "id": t["/id"], "category": t["/category"], "frameless": bool(t["/frameless"]), "name": f"{t['/manufacturer']} {t['/model']}",
            "ratio": t["/mechanical/reduction_ratio"], "mass_g": t["/physical/mass_g"], "od_mm": t["/physical/outer_diameter_mm"],
            "length_mm": t["/physical/length_mm"], "bore_mm": t["/physical/hollow_bore_mm"], "km": t["/motor/km_nm_per_sqrt_w"],
            "rotor_gcm2": t["/motor/rotor_inertia_gcm2"], "ratings": ratings, "suspect_fields": suspect, "price_usd": price(t["/price_usd"]),
            "suspect_read": sorted(f for f in suspect if f in used or any(f.startswith(u + ".") or f.startswith(u + "[") for u in used))}


def price(cited):
    """An entry's price_usd as the screen reads it (the shoulder rerun brief, T2 and T6): its value in USD, or None where it has none."""
    if not cited or cited.get("value") is None:
        return None
    if cited.get("currency") != "USD":
        raise StopAndAsk(f"a price_usd entry is in {cited.get('currency')!r}, not USD")
    return float(cited["value"])


def catalog_texts_one(root, rel) -> dict:
    fm = front_matter(root, rel)
    out = {}
    for ptr in CATALOG_READ:
        ok, v = addr.pointer_get(fm, ptr)
        out[f"{rel}#{ptr}"] = v if ok else None
    return out


# ---- demand ---------------------------------------------------------------------------------------------------------------------------------

class Demand:
    """The trials of data/shoulder/demand.json by (omega_pk deg/s, payload): per axis, signed (tau, q_dot) samples, (n_trials, n_samples)."""

    def __init__(self, root):
        self.trials = get(root, f"{DEMAND}#/D3/trials")
        self.torque = get(root, f"{DEMAND}#/samples/torque")
        self.kin = get(root, f"{DEMAND}#/samples/kinematics")
        self.kin_rows = get(root, f"{DEMAND}#/D3/kinematics")
        self.s = np.asarray(get(root, f"{DEMAND}#/samples/s"), float)
        self.static = {a: float(get(root, f"{DEMAND}#/D4/{a}/static_Nm/design")) for a in AXES}
        self.peak_speed = {a: {k: float(v) for k, v in get(root, f"{DEMAND}#/D4/{a}/D1_peak_speed_rad_s").items()} for a in AXES}
        self.least_angle = float(get(root, f"{DEMAND}#/D1/least_angle_to_singular_line_deg"))

    def swing_peak(self, axis, omega, payload) -> float:
        """The row's swing peak on one axis: the largest |tau| of its trials' own peaks (demand.json's D4 summary is this, at the rows it summarises)."""
        return max(abs(float(t["peaks"][str(axis)]["tau_Nm"])) for t in self.trials
                   if float(t["omega_pk_deg_s"]) == float(omega) and t["payload"] == payload)

    def speed(self, axis, omega) -> float:
        key = f"{float(omega):g}"
        if key not in self.peak_speed[axis]:
            raise StopAndAsk(f"{DEMAND} holds no peak speed for axis {axis} at {key} deg/s")
        return self.peak_speed[axis][key]

    def case(self, omega, payload):
        idx = [i for i, t in enumerate(self.trials) if float(t["omega_pk_deg_s"]) == float(omega) and t["payload"] == payload]
        if not idx:
            raise StopAndAsk(f"{DEMAND} has no trial at {omega} deg/s with payload {payload}")
        tau = np.array([self.torque[i] for i in idx], float)                      # (n, 3, s)
        qd = np.array([self.kin[self.trials[i]["kin"]] for i in idx], float)
        T = np.array([float(self.kin_rows[self.trials[i]["kin"]]["T_s"]) for i in idx])
        return {"omega": float(omega), "payload": payload, "trials": idx, "tau": tau, "qdot": qd, "durations_s": T, "s": self.s}


class Hull:
    """The samples of one case on one axis that can bind (the map to the actuator is monotone in |tau| and |omega|, the same for every motoring sample
    and for every braking one): the upper-right Pareto front of the motoring samples, and the braking samples' largest |tau| and |omega|; plus each
    trial's largest motoring and braking |tau| for the 95th percentile. Exact, not an approximation."""

    def __init__(self, tau, qd, s=None, durations=None):
        tau, qd = np.asarray(tau, float), np.asarray(qd, float)
        drive = tau * qd >= 0.0
        t, w = np.abs(tau), np.abs(qd)
        self.n = int(tau.size)
        # adr-0009 D3(c)'s pooled RMS, kept as each trial's integral of tau^2 over its motoring and its braking samples (trapezoid weights on the normalised
        # time s), so that the map (a different factor in each direction, D2(c)) is applied sample by sample before the RMS (D2(b)) at any ratio
        self.rms_ok = s is not None and durations is not None
        if self.rms_ok:
            s = np.asarray(s, float)
            ws = np.zeros(len(s))
            ws[:-1] += 0.5 * np.diff(s)
            ws[1:] += 0.5 * np.diff(s)
            self.sq_drive = (np.where(drive, tau, 0.0) ** 2) @ ws
            self.sq_brake = (np.where(~drive, tau, 0.0) ** 2) @ ws
            self.T = np.asarray(durations, float)
        self.trial_drive = np.where(drive, t, 0.0).max(axis=1)
        self.trial_brake = np.where(~drive, t, 0.0).max(axis=1)
        td, wd = t[drive], w[drive]
        order = np.lexsort((-td, -wd))                    # by omega descending, then tau descending
        front, best = [], -1.0
        for k in order:
            if td[k] > best:
                front.append((td[k], wd[k]))
                best = td[k]
        self.front = np.array(front, float).reshape(-1, 2)
        tb, wb = t[~drive], w[~drive]
        self.brake = (float(tb.max()) if tb.size else 0.0, float(wb.max()) if wb.size else 0.0)
        self.w_max = float(w.max())
        self.t_max = float(t.max())

    def pooled_rms(self, a_d, a_b) -> float:
        """The pooled RMS of the mapped torque at ratio 1 (divide by N): sqrt(sum_k T_k (a_d^2 int_drive tau^2 ds + a_b^2 int_brake tau^2 ds) / sum_k T_k)."""
        return math.sqrt(float(self.T @ (a_d ** 2 * self.sq_drive + a_b ** 2 * self.sq_brake)) / float(self.T.sum()))

    def trial_max_rms(self, a_d, a_b) -> float:
        """The largest single-trial RMS of the mapped torque at ratio 1 (information, adr-0046 D2)."""
        return float(np.sqrt(a_d ** 2 * self.sq_drive + a_b ** 2 * self.sq_brake).max())


# ---- transmissions ----------------------------------------------------------------------------------------------------------------------------

def to_actuator(tau_joint, omega_joint, N, eta, loss=1.0):
    """The joint-side (tau, omega) at the actuator's output through a chain of ratio N, efficiency eta and conduit loss factor `loss`: divided by the
    losses when the actuator drives (tau omega >= 0, the static hold included), multiplied when the joint drives (adr-0009 D2(c))."""
    tau_joint, omega_joint = np.asarray(tau_joint, float), np.asarray(omega_joint, float)
    drive = tau_joint * omega_joint >= 0.0
    tau = np.where(drive, tau_joint * loss / (N * eta), tau_joint * eta / (N * loss))
    return tau, omega_joint * N


def cable_chain(tau_joint, omega_joint, r_cap, r_drum, eta_cap, mu, bend_rad):
    """G3: the Bowden chain, motoring, by its tensions. The capstan's tension T_c = tau / r_cap; the cable enters the capstan at T_c / eta_cap; the conduit
    multiplies by e^(mu sum theta) (the capstan equation); the drum's torque is that tension times r_drum. Returns the actuator's (tau, omega) and the
    powers: joint, actuator, and the capstan's and the conduit's losses, each from its own tension."""
    T_c = tau_joint / r_cap
    T_in = T_c / eta_cap
    T_a = T_in * math.exp(mu * bend_rad)
    v = omega_joint * r_cap                                   # the cable's speed
    omega_act = v / r_drum
    tau_act = T_a * r_drum
    return {"tau_act": tau_act, "omega_act": omega_act, "tension_capstan": T_c, "tension_actuator": T_a,
            "P_joint": tau_joint * omega_joint, "P_act": tau_act * omega_act, "P_loss_capstan": (T_in - T_c) * v, "P_loss_conduit": (T_a - T_in) * v}


def chain_closed_form(tau_joint, omega_joint, r_cap, r_drum, eta_cap, mu, bend_rad):
    """G3's closed form: tau_act = tau_joint e^(mu sum theta) r_drum / (r_cap eta_cap), omega_act = omega_joint r_cap / r_drum."""
    return tau_joint * math.exp(mu * bend_rad) * r_drum / (r_cap * eta_cap), omega_joint * r_cap / r_drum


# ---- the screen -------------------------------------------------------------------------------------------------------------------------------

RPM = math.pi / 30.0


def boundary(rating, omega, limit, motoring=True):
    """The screen's boundary at |omega| (rad/s at the output): motoring, the line through (0, no_load) and (rated torque, rated speed) clipped at `limit`
    and zero beyond no_load; braking, `limit` up to no_load (adr-0009 D4)."""
    w = np.abs(np.asarray(omega, float))
    w0, ws, Tc = rating["no_load_speed_rpm"] * RPM, rating["rated_speed_rpm"] * RPM, rating["rated_torque_nm"]
    if motoring:
        line = Tc * (w0 - w) / (w0 - ws) if w0 > ws else np.full_like(w, np.inf)
        cap = np.minimum(limit, line)
    else:
        cap = np.full_like(w, float(limit))
    return np.where(w <= w0, np.maximum(cap, 0.0), 0.0)


def screen_rows(rating, hulls, static, Ns, eta, loss, factors, gearless=None) -> dict:
    """Every row's utilization at one rating over an array of ratios Ns (vectorised; each row is evaluated on its own). `hulls`: {case: Hull} on this axis;
    `static`: the hold at the joint (N m), taken as motoring. A sample beyond no_load_speed lies outside the boundary: the envelope and tail rows are
    infinite there (written null), and the speed row carries the shortfall.
    `gearless` (adr-0046, None for every other element): its `repeated_peak` T_mom makes T_rep the datasheet peak in the recurring-peak and envelope rows
    (D1), and its `thermal_swing` adds the row `thermal_swing`: the thermal factor times the largest pooled RMS of the mapped swing torque over the cases,
    against T_cont (D2; adr-0009 D3(c), D5(a)). The static hold keeps its own row, `thermal`."""
    Ns = np.atleast_1d(np.asarray(Ns, float))
    Tc, Tp = float(rating["rated_torque_nm"]), float(rating["peak_torque_nm"])
    Tr = Tp if gearless is not None and gearless["repeated_peak"] == "T_mom" else Tc
    w0 = rating["no_load_speed_rpm"] * RPM
    a_d, a_b = loss / eta, eta / loss                      # times 1 / N: motoring and braking
    u = {"thermal": factors["thermal"] * static * a_d / Ns / Tc}
    env, tail, peak, spd = (np.zeros_like(Ns) for _ in range(4))
    for h in hulls.values():
        spd = np.maximum(spd, h.w_max * Ns / w0)
        if len(h.front):
            t = h.front[None, :, 0] * a_d / Ns[:, None]
            w = h.front[None, :, 1] * Ns[:, None]
            ok = w <= w0
            capE = np.maximum(boundary(rating, w, Tr), 1e-300)
            capT = np.maximum(boundary(rating, w, Tp), 1e-300)
            env = np.maximum(env, np.where(ok, factors["envelope"] * t / capE, np.inf).max(axis=1))     # beyond no-load: outside the boundary
            tail = np.maximum(tail, np.where(ok, factors["tail"] * t / capT, np.inf).max(axis=1))
        tb, wb = h.brake[0] * a_b / Ns, h.brake[1] * Ns
        okb = wb <= w0
        env = np.maximum(env, np.where(okb, factors["envelope"] * tb / Tr, np.inf))
        tail = np.maximum(tail, np.where(okb, factors["tail"] * tb / Tp, np.inf))
        p95 = float(np.percentile(np.maximum(h.trial_drive * a_d, h.trial_brake * a_b), 95))     # every trial's peak scales as 1 / N
        peak = np.maximum(peak, factors["recurring_peak"] * p95 / Ns / Tr)
    u.update({"recurring_peak": peak, "envelope": env, "tail": tail, "speed": spd})
    if gearless is not None and gearless["thermal_swing"]:
        if not all(h.rms_ok for h in hulls.values()):
            raise StopAndAsk("adr-0046 D2: a gearless element's thermal row needs every case's samples and durations")
        rms = max(h.pooled_rms(a_d, a_b) for h in hulls.values())                 # the governing case: the largest RMS (adr-0009 D5(a)), never averaged
        u["thermal_swing"] = factors["thermal"] * rms / Ns / Tc
    return u


ROWS = ("thermal", "recurring_peak", "envelope", "tail", "speed", "thermal_swing")     # in tie order; thermal_swing only on gearless rows (adr-0046)


def thermal_info(hulls, N, eta, loss, factors, rating) -> dict:
    """adr-0046 D2's information beside a gearless element's thermal row, per case at one ratio: the pooled and the largest single-trial RMS of the mapped
    torque (N m at the actuator) and their utilizations (the single-trial one is not a check: the shoulder rerun brief, Amendment 1)."""
    a_d, a_b = loss / eta, eta / loss
    Tc = float(rating["rated_torque_nm"])
    out = {}
    for name, h in hulls.items():
        p, m = h.pooled_rms(a_d, a_b) / N, h.trial_max_rms(a_d, a_b) / N
        out[name] = {"pooled_rms_Nm": _r(p, 6), "trial_max_rms_Nm": _r(m, 6), "u_pooled": _r(factors["thermal"] * p / Tc),
                     "u_trial_max_information": _r(factors["thermal"] * m / Tc)}
    return out


def screen_one(rating, hulls, static, N, eta, loss, factors, gearless=None) -> dict:
    """The rows at one rating and one ratio, with the worst row and the verdict."""
    u = {k: float(v[0]) for k, v in screen_rows(rating, hulls, static, [N], eta, loss, factors, gearless).items()}
    worst = max((k for k in ROWS if k in u), key=lambda k: u[k])
    return {"u": u, "worst_row": worst, "worst_u": u[worst], "pass": bool(u[worst] <= 1.0)}


def rated(entry_) -> list:
    return [r for r in entry_["ratings"] if not r["missing"]]


def scan(entry_, hulls, static, Ns, eta, loss, factors, gearless=None) -> dict | None:
    """The best (least worst-row utilization) over the entry's complete ratings and the ratios Ns, with the passing range of N at that rating."""
    best = None
    Ns = np.atleast_1d(np.asarray(Ns, float))
    for r in rated(entry_):
        u = screen_rows(r, hulls, static, Ns, eta, loss, factors, gearless)
        names = [k for k in ROWS if k in u]
        worst = np.max(np.vstack([u[k] for k in names]), axis=0)
        k = int(np.argmin(worst))
        passing = Ns[worst <= 1.0]
        uk = {x: float(u[x][k]) for x in names}
        wr = max(names, key=lambda x: uk[x])
        cand = {"voltage_v": r["voltage_v"], "N": float(Ns[k]), "u": uk, "worst_row": wr, "worst_u": uk[wr], "pass": bool(uk[wr] <= 1.0),
                "N_pass": [float(passing.min()), float(passing.max())] if len(passing) else None}
        if gearless is not None and gearless["thermal_swing"]:
            cand["thermal_info"] = thermal_info(hulls, float(Ns[k]), eta, loss, factors, r)
        if best is None or cand["worst_u"] < best["worst_u"]:
            best = cand
    return best


def ratio_grid(lo, hi, step):
    if hi < lo - 1e-12:
        return np.array([lo])
    n = int(math.floor((hi - lo) / step + 1e-9))
    return np.round(lo + step * np.arange(n + 1), 10)


# ---- geometry -------------------------------------------------------------------------------------------------------------------------------

def angle(u, v) -> float:
    u, v = np.asarray(u, float), np.asarray(v, float)
    return math.degrees(math.acos(max(-1.0, min(1.0, float(u @ v) / (np.linalg.norm(u) * np.linalg.norm(v))))))


class KeepOut:
    """adr-0025 D8(b)'s swept reservation, exact signed distance (positive outside). The member: the capsule P to P + L d, radius r_c, for every d within
    the cone of half-angle dtheta about u_c, a solid spherical sector dilated by r_c. The ball: radius R_B about every P + L d of that cone's cap. The
    axial channel: the ball along the segment SJC to SJC - axial u_c (the member, telescoping, stays inside its rest capsule)."""

    def __init__(self, P, sjc, R_B, r_c, dtheta_rad, axial_mm):
        self.P, self.sjc = np.asarray(P, float), np.asarray(sjc, float)
        r0 = self.sjc - self.P
        self.L = float(np.linalg.norm(r0))
        self.uc = r0 / self.L
        self.R_B, self.r_c, self.dth, self.axial = float(R_B), float(r_c), float(dtheta_rad), float(axial_mm)

    def parts(self, X):
        X = np.atleast_2d(np.asarray(X, float))
        v = X - self.P
        d = np.linalg.norm(v, axis=1)
        cosang = np.where(d > 1e-12, (v @ self.uc) / np.maximum(d, 1e-300), 1.0)
        ang = np.arccos(np.clip(cosang, -1.0, 1.0))
        inside = ang <= self.dth
        rel = ang - self.dth
        t = d * np.cos(rel)
        seg = np.where(t <= 0.0, d, np.where(t >= self.L, np.sqrt(np.maximum(d * d + self.L * self.L - 2 * d * self.L * np.cos(rel), 0.0)), d * np.abs(np.sin(rel))))
        d_sector = np.where(inside, np.maximum(d - self.L, 0.0), seg)
        d_cap = np.where(inside, np.abs(d - self.L), np.sqrt(np.maximum(d * d + self.L * self.L - 2 * d * self.L * np.cos(rel), 0.0)))
        a, b = self.sjc, self.sjc - self.axial * self.uc
        d_ax = fa._seg_dist_points(X, a, b)
        return {"member": d_sector - self.r_c, "ball": d_cap - self.R_B, "axial": d_ax - self.R_B}

    def sdf(self, X):
        p = self.parts(X)
        return np.minimum(np.minimum(p["member"], p["ball"]), p["axial"])


class Cylinder:
    """A placed cylinder (radius r, length L, axis u, centre c): oracle surface samples and the analytic signed distance."""

    def __init__(self, name, centre, u, r, L):
        self.name, self.c, self.r, self.L = name, np.asarray(centre, float), float(r), float(L)
        self.u = np.asarray(u, float) / np.linalg.norm(u)
        self.R = sr.frame_about(self.u)
        self.shape = {"type": "cylinder", "radius": self.r, "length": self.L}
        self.samples = sr.placed(self.shape, self.c, self.u)

    def sdf(self, X):
        q = (np.atleast_2d(X) - self.c) @ self.R
        rho = np.hypot(q[:, 0], q[:, 1])
        d1, d2 = rho - self.r, np.abs(q[:, 2]) - self.L / 2
        return np.minimum(np.maximum(d1, d2), 0.0) + np.hypot(np.maximum(d1, 0.0), np.maximum(d2, 0.0))


class Capsule:
    def __init__(self, name, a, b, r):
        self.name, self.a, self.b, self.r = name, np.asarray(a, float), np.asarray(b, float), float(r)
        v = self.b - self.a
        L = float(np.linalg.norm(v))
        self.samples = sr.placed({"type": "capsule", "radius": self.r, "length": L}, 0.5 * (self.a + self.b), v / L)

    def sdf(self, X):
        return fa._seg_dist_points(np.atleast_2d(X), self.a, self.b) - self.r


def two_sided(shape, other, clearance=0.0) -> float:
    """The oracle's component margin between two solids with samples and signed distances: the smaller of each one's distance at the other's samples."""
    return float(min(other.sdf(shape.samples).min(), shape.sdf(other.samples).min())) - clearance


class Region:
    """`field.Segment.in_region` with the region grid cast once (the method recasts the whole grid on every call, memo 71 finding 9): the same
    trilinear interpolation and threshold; a test pins the two equal."""

    def __init__(self, seg: field.Segment):
        self.seg = seg
        self.f = seg.region.astype(np.float32)

    def __call__(self, points) -> np.ndarray:
        seg = self.seg
        g = np.clip((np.atleast_2d(points) - seg.o) / seg.h - 0.5, 0, np.array(seg.sd.shape) - 1)
        return ndimage.map_coordinates(self.f, g.T, order=1, mode="nearest") >= 0.49


class Thorax:
    """The thorax field in the model frame, the reserved modules, the keep-out and parts placed so far: margins, and the free distance on the cache grid."""

    def __init__(self, T: field.Segment, off, t, modules, keep_out: KeepOut):
        self.T, self.body, self.t, self.modules, self.ko = T, sr.Body(sr.THORAX, T, off), float(t), modules, keep_out
        self.off = np.asarray(off, float)
        self.placed = []                       # (name, solid, kind) of parts placed before; kind "actuator" or "conduit"
        self._free = {}
        self.region = Region(T)

    def add(self, name, solid, kind):
        self.placed.append((name, solid, kind))

    def held(self, P):
        return self.region(self.body.local(P)) & self.body.in_slab(P)

    def skin(self, P):
        held = self.held(P)
        return np.where(held, self.body.sd(P) - self.t, -np.inf), held

    def margins(self, solid, on: bool, keep_out: bool = True, exclude=None, conduit: bool = False) -> dict:
        """Every margin of one solid: skin (least sd - t over its samples held by the region; -inf where a sample is not held), each module (on), the
        keep-out (one-sided at the solid's samples: exact for a convex solid outside it), and each part placed before. A conduit is not checked against
        conduits placed before: they meet at P by construction and are the corridor's bundle (its own bookkeeping)."""
        P = solid.samples if exclude is None else solid.samples[~exclude(solid.samples)]
        e, held = self.skin(P)
        k = int(np.argmin(e))
        out = {"skin": {"margin_mm": float(e[k]) if np.isfinite(e[k]) else None, "unheld_samples": int((~held).sum()),
                        "point_mm": [round(float(x), 2) for x in P[k]],
                        "slab_overrun": bool((~self.body.in_slab(P)).any()), "cut": bool(((~held) & self.body.in_slab(P)).any())}}
        if on:
            for mid, f, clr in self.modules:
                d = f(P) - clr
                out[mid] = {"margin_mm": float(d.min())}
        if keep_out:
            kp = self.ko.parts(P)
            out["keep_out"] = {"margin_mm": float(self.ko.sdf(P).min()), "binding_part": min(kp, key=lambda n: float(kp[n].min()))}
        for name, s, kind in self.placed:
            if conduit and kind == "conduit":
                continue
            out[name] = {"margin_mm": two_sided(solid, s)}
        return out

    def grid(self):
        """The cache's voxel centres in the model frame, (nx, ny, nz, 3) as three axes."""
        T = self.T
        return [T.o[i] + T.h * (np.arange(T.sd.shape[i]) + 0.5) - self.off[i] for i in range(3)]

    def free(self, on: bool, keep_out: bool = True) -> np.ndarray:
        """The free distance on the grid: min(skin sd - t where held, each module's distance less clearance, the keep-out, each part placed). A point the
        region does not hold is -1e3. Cached per (state, keep-out, parts placed)."""
        k = (on, keep_out, len(self.placed))
        if k not in self._free:
            self._free[k] = self._free_grid(on, keep_out)
        return self._free[k]

    def _free_grid(self, on: bool, keep_out: bool) -> np.ndarray:
        T = self.T
        gx, gy, gz = self.grid()
        X, Y, Z = np.meshgrid(gx, gy, gz, indexing="ij")
        P = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
        z_local = P[:, 2] + self.off[2]
        held = T.region.ravel().astype(bool) & (z_local <= T.z_top) & (z_local >= T.z_top - T.length)
        F = np.where(held, T.sd.ravel() - self.t, -1e3)
        if on:
            for _, f, clr in self.modules:
                F = np.minimum(F, f(P) - clr)
        if keep_out:
            F = np.minimum(F, self.ko.sdf(P))
        for _, s, _kind in self.placed:
            F = np.minimum(F, s.sdf(P))
        return F.reshape(T.sd.shape)

    def to_index(self, P):
        T = self.T
        return ((np.atleast_2d(P) + self.off - T.o) / T.h - 0.5).T


def fibonacci_hemisphere(n):
    g = math.pi * (3.0 - math.sqrt(5.0))
    out = []
    for i in range(n):
        z = (i + 0.5) / n
        r = math.sqrt(1.0 - z * z)
        out.append([r * math.cos(g * i), r * math.sin(g * i), z])
    return np.array(out)


def search(th: Thorax, F, r, L, dirs, per_dir, extra=None, chunk=4096):
    """The pre-screen: for every voxel centre with F >= r and every axis direction, the least F along the cylinder's core (2 mm steps, linear
    interpolation) less r; a capsule of radius r on that core contains the cylinder. `extra(points)` subtracts a further allowance (P2's sweep bound).
    Returns the best `per_dir` (centre, u, pre-screen margin) per direction, best first overall. Exact pruning: the least over three of the core's
    samples (its centre and ends) bounds the full least from above, so centres are evaluated in that bound's order and the search stops once the
    bound falls below the per_dir-th best full value."""
    gx, gy, gz = th.grid()
    idx = np.argwhere(F >= r)
    if not len(idx):
        return []
    C = np.column_stack([gx[idx[:, 0]], gy[idx[:, 1]], gz[idx[:, 2]]])
    ts = np.linspace(-L / 2, L / 2, max(2, int(math.ceil(L / th.T.h)) + 1))
    probe = [0, len(ts) // 2, len(ts) - 1]
    F32 = F.astype(np.float32)

    def value(Q):
        v = ndimage.map_coordinates(F32, th.to_index(Q), order=1, mode="constant", cval=-1e3).astype(float)
        return v - extra(Q) if extra is not None else v

    out = []
    for u in dirs:
        ub = np.full(len(C), np.inf)
        for k in probe:
            ub = np.minimum(ub, value(C + ts[k] * u))
        order = np.argsort(-ub, kind="stable")
        best = []                                  # (m, index)
        for start in range(0, len(order), chunk):
            sel = order[start:start + chunk]
            if len(best) >= per_dir and ub[sel[0]] - r < best[-1][0]:
                break
            m = ub[sel].copy()
            for tt in ts:
                m = np.minimum(m, value(C[sel] + tt * u))
            best += [(float(x) - r, int(i)) for x, i in zip(m, sel)]
            best.sort(key=lambda x: (-x[0], x[1]))
            best = best[:per_dir]
        out += [(C[i], u, m) for m, i in best]
    out.sort(key=lambda x: -x[2])
    return out


def least(ms: dict):
    """The binding margin of a margins dict: (name, margin); the skin's demand is t, already subtracted; an unheld sample binds as -inf."""
    best = None
    for name, m in ms.items():
        v = m["margin_mm"]
        v = -math.inf if v is None else v
        if m.get("unheld_samples"):
            v = -math.inf
        if best is None or v < best[1]:
            best = (name, v)
    return best


# ---- the build ----------------------------------------------------------------------------------------------------------------------------------

def _r(x, n=4):
    if x is None:
        return None
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return round(float(x), n) + 0.0


class Context:
    """Everything the screen reads (no cache)."""

    def __init__(self, root):
        root = Path(root)
        self.root = root
        self.dem = Demand(root)
        f = {k: float(inp(root, f"factors/{k}")) for k in ("envelope", "recurring_peak", "tail", "thermal")}
        self.factors = f
        lw, lp = inp(root, "speed_rows/loaded")
        uw, up = inp(root, "speed_rows/unloaded")
        self.rows = {"loaded": (float(lw), lp), "unloaded": (float(uw), up)}
        self.info_rows = [{"loaded": (float(a), lp), "unloaded": (float(b), up)} for a, b in inp(root, "speed_rows/information")]
        self.stage_ratio = [float(v) for v in inp(root, "stage/ratio")]
        self.stage_eta = float(inp(root, "stage/efficiency"))
        self.step = float(inp(root, "ratio_scan_step"))
        self.cap_rmin = float(inp(root, "capstan/r_min"))
        self.cap_eta = float(inp(root, "capstan/efficiency"))
        self.bend_ratio = float(inp(root, "cable/bend_ratio"))
        self.mu = [float(v) for v in inp(root, "bowden/mu")]
        self.sens_L = [float(v) for v in inp(root, "speed_rows/sensitivity_loaded")]
        self.sens_U = [float(v) for v in inp(root, "speed_rows/sensitivity_unloaded")]
        self.entries = [entry(root, rel) for rel in catalog_files(root)]
        self.rules = rules_of(root)
        self._cases = {}

    def gearless(self, e):
        return gearless_rule(e, self.rules)

    def case(self, omega, payload):
        k = (float(omega), payload)
        if k not in self._cases:
            self._cases[k] = self.dem.case(*k)
        return self._cases[k]

    def hulls(self, axis, rows=None) -> dict:
        rows = rows or self.rows
        out = {}
        for name, (w, p) in rows.items():
            c = self.case(w, p)
            out[name] = Hull(c["tau"][:, axis - 1, :], c["qdot"][:, axis - 1, :], c["s"], c["durations_s"])
        return out


def cable_for(root, tension_n):
    """The thinnest sourced cable whose breaking load is at least the safety factor times the tension."""
    d = [float(x) for x in inp(root, "cable/diameter")]
    mbs = [float(x) * 1000.0 for x in inp(root, "cable/breaking_load")]
    sf = float(inp(root, "cable/safety_factor"))
    for di, bi in zip(d, mbs):
        if bi >= sf * tension_n:
            return {"diameter_mm": di, "breaking_load_N": bi, "utilization": _r(sf * tension_n / bi)}
    return {"diameter_mm": None, "breaking_load_N": None, "shortfall": f"no sourced cable: {sf:g} x {tension_n:.0f} N exceeds the largest row's {mbs[-1]:.0f} N"}


def conduit_for(root, cable):
    """The sourced conduit's outer diameter when the cable is thinner than its bore, else None (no sourced conduit)."""
    od = float(inp(root, "conduit/outer_diameter")) * MM_PER_IN
    bore = float(inp(root, "conduit/inner_diameter")) * MM_PER_IN
    if cable.get("diameter_mm") is None:
        return None
    return _r(od, 3) if cable["diameter_mm"] < bore else None


def bowden_geometry(ctx, axis, r_cap, mu, bend, rows=None) -> dict:
    """The cable a Bowden chain needs (its largest tension, at the actuator's end of the conduit, motoring: the largest |tau| of the cases or the hold, over
    r_cap, times e^(mu sum theta), over the capstan's efficiency) and the bend bound it puts on the capstan and the drum: r >= (D/d) d / 2."""
    hulls = ctx.hulls(axis, rows)
    tau_max = max(max(h.t_max for h in hulls.values()), ctx.dem.static[axis])
    T_act = tau_max / (r_cap / 1000.0) * math.exp(mu * math.radians(bend)) / ctx.cap_eta
    cab = cable_for(ctx.root, T_act)
    out = {"tension_actuator_max_N": _r(T_act, 1), "cable": cab}
    if cab["diameter_mm"] is None:
        return {**out, "ok": False, "reason": "no sourced cable"}
    r_bend = ctx.bend_ratio * cab["diameter_mm"] / 2.0
    out.update({"r_bend_min_mm": _r(r_bend, 3), "conduit_od_mm": conduit_for(ctx.root, cab)})
    if r_cap < r_bend - 1e-9:
        return {**out, "ok": False, "reason": f"the capstan's {r_cap:.2f} mm is below the cable's bend bound {r_bend:.2f} mm"}
    return {**out, "ok": True, "reason": None}


def chains(ctx: Context, e, option, axis, r_cap=None, mu=0.0, bend=0.0, rows=None):
    """(N grid, eta, loss, Bowden geometry or None) per transmission kind. A Bowden chain's N = r_cap / r_drum runs from the drum at the actuator's own
    radius (its room) to the drum at the cable's bend bound, and no further than the speed rows allow."""
    if option == "direct":
        return np.array([1.0]), 1.0, 1.0, None
    if option == "stage":
        return ratio_grid(ctx.stage_ratio[0], ctx.stage_ratio[1], ctx.step), ctx.stage_eta, 1.0, None
    if option == "bowden":
        g = bowden_geometry(ctx, axis, r_cap, mu, bend, rows)
        n_lo = r_cap / (e["od_mm"] / 2.0)
        w_max = max(h.w_max for h in ctx.hulls(axis, rows).values())
        w0 = max(r["no_load_speed_rpm"] for r in rated(e)) * RPM if rated(e) else 0.0
        n_hi = w0 / w_max if w_max > 0 else n_lo
        if g.get("r_bend_min_mm"):
            n_geo = r_cap / g["r_bend_min_mm"]
            if n_lo > n_geo + 1e-9:
                g = {**g, "ok": False, "reason": (g["reason"] + "; " if g["reason"] else "") + f"the actuator's radius {e['od_mm'] / 2:.1f} mm is below the drum's bend bound"}
            n_hi = min(n_hi, n_geo)
        g = {**g, "N_range": [_r(n_lo), _r(n_hi)]}
        return ratio_grid(n_lo, n_hi, ctx.step), ctx.cap_eta, math.exp(mu * math.radians(bend)), g
    raise ValueError(option)


def screen_table(ctx, axis, option, r_cap=None, mu=0.0, bend=0.0, rows=None) -> list:
    out = []
    hulls = ctx.hulls(axis, rows)
    for e in ctx.entries:
        if not rated(e):
            out.append({"id": e["id"], "screened": False, "reason": "no rating with every value the screen needs"})
            continue
        Ns, eta, loss, geo = chains(ctx, e, option, axis, r_cap, mu, bend, rows)
        gl = ctx.gearless(e)
        b = scan(e, hulls, ctx.dem.static[axis], Ns, eta, loss, ctx.factors, gl)
        ok_geo = geo is None or geo["ok"]
        row = {"id": e["id"], "screened": True, "voltage_v": b["voltage_v"], "N": _r(b["N"]), "u": {k: _r(v) for k, v in b["u"].items()},
               "worst_row": b["worst_row"], "worst_u": _r(b["worst_u"]), "screen_pass": b["pass"], "pass": bool(b["pass"] and ok_geo),
               "N_pass": [_r(x) for x in b["N_pass"]] if b["N_pass"] else None,
               "mass_g": e["mass_g"], "od_mm": e["od_mm"], "length_mm": e["length_mm"], "category": e["category"], "price_usd": e["price_usd"]}
        if gl is not None:                                       # adr-0046: only the rows it covers carry its keys, so every other row is as before
            row["adr_0046"] = {"T_rep": gl["repeated_peak"], "thermal_swing": gl["thermal_swing"]}
            if gl["thermal_swing"]:
                row["thermal_status"] = PROVISIONAL
                row["thermal_info"] = b["thermal_info"]
        if geo is not None:
            row["geometry"] = geo
            row["r_drum_mm"] = _r(r_cap / b["N"], 3)
            if b["N_pass"]:
                row["r_drum_pass_mm"] = [_r(r_cap / b["N_pass"][1], 3), _r(r_cap / b["N_pass"][0], 3)]
        # copper loss of the static hold at the actuator (adr-0009 D3(e)), K_m referred to the output by the entry's ratio
        tau_hold = ctx.dem.static[axis] * loss / (b["N"] * eta)
        km_out = e["km"] * e["ratio"] if e["km"] and e["ratio"] else None
        row["hold_at_actuator_Nm"] = _r(tau_hold)
        row["hold_copper_loss_W"] = _r((tau_hold / km_out) ** 2, 2) if km_out else None
        out.append(row)
    out.sort(key=lambda r: (not r.get("screened", False), not r.get("pass", False), r.get("worst_u") if r.get("worst_u") is not None else math.inf, r["id"]))
    return out


def speed_sensitivity(ctx, axis, option, e_id, r_cap=None, mu=0.0, bend=0.0) -> list:
    """Checkpoint 5: the candidate's worst row at each (loaded, unloaded) pair of the rows demand.json holds, the unloaded row never below the loaded."""
    e = next(x for x in ctx.entries if x["id"] == e_id)
    out = []
    for wl in ctx.sens_L:
        for wu in ctx.sens_U:
            if wu < wl:
                continue
            rows = {"loaded": (wl, ctx.rows["loaded"][1]), "unloaded": (wu, ctx.rows["unloaded"][1])}
            Ns, eta, loss, geo = chains(ctx, e, option, axis, r_cap, mu, bend, rows)
            b = scan(e, ctx.hulls(axis, rows), ctx.dem.static[axis], Ns, eta, loss, ctx.factors, ctx.gearless(e))
            ok_geo = geo is None or geo["ok"]
            row = {"loaded_deg_s": wl, "unloaded_deg_s": wu, "worst_row": b["worst_row"], "worst_u": _r(b["worst_u"]), "pass": bool(b["pass"] and ok_geo), "N": _r(b["N"])}
            if geo is not None:
                row.update({"geometry_ok": ok_geo, "cable_mm": geo["cable"]["diameter_mm"]})
            out.append(row)
    return out


def rare_sensitivity(ctx, axis, option, e_id, r_cap=None, mu=0.0, bend=0.0) -> dict:
    """If the swing rows were rare (adr-0009 D5(c); adr-0025 states no recurrence class): only the thermal, tail and speed rows apply."""
    e = next(x for x in ctx.entries if x["id"] == e_id)
    Ns, eta, loss, geo = chains(ctx, e, option, axis, r_cap, mu, bend)
    hulls = ctx.hulls(axis)
    best = None
    for r in rated(e):
        u = screen_rows(r, hulls, ctx.dem.static[axis], Ns, eta, loss, ctx.factors)
        w = np.max(np.vstack([u["thermal"], u["tail"], u["speed"]]), axis=0)
        k = int(np.argmin(w))
        if best is None or w[k] < best[0]:
            best = (float(w[k]), r["voltage_v"], float(Ns[k]))
    ok_geo = geo is None or geo["ok"]
    return {"worst_u": _r(best[0]), "voltage_v": best[1], "N": _r(best[2]), "pass": bool(best[0] <= 1.0 and ok_geo), "geometry_ok": ok_geo}


def bundle_radius(root, diameters) -> float:
    ratios = [float(v) for v in inp(root, "bundle/enclosing_ratio")]
    n = len(diameters)
    if n > len(ratios):
        raise StopAndAsk(f"{n} circles in the corridor; the inputs give ratios for at most {len(ratios)}")
    return ratios[n - 1] * max(diameters) / 2.0


def bowden_fixed(root, dem) -> dict:
    """The Bowden chains' fixed geometry: the largest capstan radius (memo 70's disc in ball B) and the fixed part of each axis's bend (the corridor to
    axis 1, plus 90 deg into axis 1's capstan plane for pitch, plus the bend into axis 3's plane for yaw)."""
    R_B = float(get(root, f"{ROOM}#/ball/R_B_mm"))
    sjc = np.asarray(get(root, f"{ROOM}#/gates/G-B1/sjc_mm"), float)
    u1 = np.asarray(get(root, f"{ROOM}#/axes/basis/u1/used"), float)
    c = float(inp(root, "keep_out/c"))
    m4 = get(root, f"{ROOM}#/m4/rows")
    node = np.asarray(next(r for r in m4 if float(r["c_mm"]) == c)["node_mm"], float)
    bend_corridor = angle(sjc - node, u1)
    return {"R_B": R_B, "r_cap_max_mm": sr.ball_disc_radius(R_B, 0.0), "sjc": sjc, "u1": u1, "node": node, "bend_corridor_to_axis1_deg": bend_corridor,
            "bend_fixed_deg": {2: bend_corridor, 1: bend_corridor + 90.0, 3: bend_corridor + (90.0 - dem.least_angle)}}


OPTIONS = {1: ["direct", "stage", "bowden"], 2: ["bowden"], 3: ["direct", "stage", "bowden"]}


def screen_tables(ctx, r_cap_max, fixed, rows=None) -> dict:
    """Every axis, every transmission kind, every catalog entry, at one pair of speed rows (the basis when `rows` is None). The Bowden rows at the fixed
    part of their bend and at both capstan radii, each mu."""
    tables = {}
    for a in AXES:
        for opt in OPTIONS[a]:
            if opt != "bowden":
                tables[f"{a}|{opt}"] = screen_table(ctx, a, opt, rows=rows)
                continue
            for rc in (ctx.cap_rmin, r_cap_max):
                for mu in [0.0] + ctx.mu:
                    tables[f"{a}|bowden|r_cap={rc:.2f}|mu={mu:.2f}|bend={fixed[a]:.2f}"] = screen_table(ctx, a, opt, rc, mu, fixed[a], rows=rows)
    return tables


def demand_block(ctx, a, rows) -> dict:
    """One axis's demand at a pair of speed rows: the static hold, each row's swing peak (from its trials' own peaks) and the largest |tau| of the kept
    samples, the row's peak speed by address and the kept samples' largest speed, the trial counts."""
    dem, h = ctx.dem, ctx.hulls(a, rows)
    out = {"axis": AXIS_NAME[a], "static_Nm": dem.static[a], "rows": {k: list(v) for k, v in rows.items()},
           "addresses": {"static": f"{DEMAND}#/D4/{a}/static_Nm/design", "swing_peak": f"{DEMAND}#/D3/trials (the largest |peaks/{a}/tau_Nm| of the row's trials)"}}
    for k, (w, p) in rows.items():
        out[f"swing_peak_{k}_Nm"] = dem.swing_peak(a, w, p)
        out[f"swing_peak_{k}_from_samples_Nm"] = _r(h[k].t_max)
        out.setdefault("peak_speed_rad_s", {})[k] = dem.speed(a, w)
        out["addresses"][f"peak_speed_{k}"] = f"{DEMAND}#/D4/{a}/D1_peak_speed_rad_s/{float(w):g}"
        out.setdefault("sample_speed_max_rad_s", {})[k] = _r(h[k].w_max)
        out.setdefault("trials", {})[k] = len(ctx.case(w, p)["trials"])
    return out


INFO_KEYS = ("id", "screened", "reason", "voltage_v", "N", "u", "worst_row", "worst_u", "screen_pass", "pass", "adr_0046")


def compact(row) -> dict:
    """An information row's verdict and utilizations, without the geometry and the entry's values the basis table already carries."""
    return {k: row[k] for k in INFO_KEYS if k in row}


def build_screen(root: Path = ROOT) -> dict:
    """The screen alone (no cache): every axis, every transmission kind, every catalog entry, at the basis rows and, as information, at each information
    pair. The Bowden rows at the fixed part of their bend and at both capstan radii."""
    ctx = Context(root)
    geo = bowden_fixed(root, ctx.dem)
    r_cap_max, fixed = geo["r_cap_max_mm"], geo["bend_fixed_deg"]
    demand = {str(a): demand_block(ctx, a, ctx.rows) for a in AXES}
    tables = screen_tables(ctx, r_cap_max, fixed)
    info = {"pairs": [[r["loaded"][0], r["unloaded"][0]] for r in ctx.info_rows],
            "note": "information rows (the shoulder rerun brief, T4): each pair screened on its own as the basis is; they decide nothing", "screens": {}}
    for rows in ctx.info_rows:
        name = f"{rows['loaded'][0]:g}/{rows['unloaded'][0]:g}"
        tabs = screen_tables(ctx, r_cap_max, fixed, rows)
        info["screens"][name] = {"demand": {str(a): demand_block(ctx, a, rows) for a in AXES},
                                 "screen": {k: [compact(r) for r in v] for k, v in tabs.items()}}
    cat = [{"id": e["id"], "file": e["file"], "category": e["category"], "name": e["name"], "ratio": e["ratio"], "mass_g": e["mass_g"], "od_mm": e["od_mm"],
            "length_mm": e["length_mm"], "bore_mm": e["bore_mm"], "km_nm_per_sqrt_w": e["km"], "rotor_inertia_gcm2": e["rotor_gcm2"],
            "ratings": [{k: r[k] for k in ("voltage_v", "missing", *RATING_KEYS)} for r in e["ratings"]],
            "suspect_fields": e["suspect_fields"], "suspect_read": e["suspect_read"], "price_usd": e["price_usd"]} for e in ctx.entries]
    return {"ctx": ctx, "demand": demand, "tables": tables, "information_rows": info, "catalog": cat, "r_cap_max_mm": r_cap_max, "bend_fixed_deg": fixed,
            "bend_corridor_to_axis1_deg": geo["bend_corridor_to_axis1_deg"], "sjc": geo["sjc"], "u1": geo["u1"], "node": geo["node"], "R_B": geo["R_B"]}


# ---- keep-out and G5 ---------------------------------------------------------------------------------------------------------------------------

def keep_out_from(root, s):
    """The keep-out at the inputs' c and inset: P from memo 70's node, r_c the on-state capsule (memo 72 T0a), delta theta_res from adr-0025 D7(c)'s rule
    on the fall arc's levers (the shortest of the forward and backward families)."""
    c, i = float(inp(root, "keep_out/c")), float(inp(root, "keep_out/inset"))
    m4 = get(root, f"{ROOM}#/m4/rows")
    row = next(r for r in m4 if float(r["c_mm"]) == c)
    P = np.asarray(row["node_mm"], float) + np.array([-i, 0.0, 0.0])
    r_c = float(row["on"]["capsule_radius_mm"])
    rows = get(root, f"{FALL_ARC}#/rows")
    levers = [float(r["lever_mm"]) for r in rows if r["family"] in ("forward", "backward") and float(r["c_mm"]) == c and float(r["i_mm"]) == i]
    l_min = min(levers)
    E = float(get(root, f"{HAND_ARM}#/source/energy_j"))
    eta = float(get(root, f"{FALL_ARC_INPUTS}#/eta/value"))
    fac = float(get(root, f"{FALL_ARC_INPUTS}#/stroke_factor/value"))
    F = float(inp(root, "keep_out/cap")) * 1000.0
    T_cap = F * l_min / 1000.0
    dth = fac * E / (eta * T_cap)
    axial = float(inp(root, "keep_out/axial_travel"))
    ko = KeepOut(P, s["sjc"], s["R_B"], r_c, dth, axial)
    info = {"c_mm": c, "inset_mm": i, "P_mm": [_r(v) for v in P], "r_c_mm": r_c, "lever_min_mm": l_min, "T_cap_Nm": _r(T_cap, 2), "energy_J": E, "eta": eta,
            "stroke_factor": fac, "dtheta_res_deg": _r(math.degrees(dth)), "reference_dtheta_deg": float(inp(root, "keep_out/reference_dtheta")),
            "axial_mm": axial, "member_length_mm": _r(ko.L), "composition": "union of the rotation sweep and the axial channel (Joe, 2026-11-29)"}
    info["dtheta_matches_reference"] = bool(abs(math.degrees(dth) - info["reference_dtheta_deg"]) <= 0.05)
    return ko, info


def g5(root, s, ko: KeepOut) -> dict:
    """G5: memo 71's paths recomputed by memo 71's functions (rotation_path, axial_member_path, axial_shared_path, run, module_items) with the moving set
    reduced to the joint ball, reservations on, at c = 25, i = 0, against data/shoulder/fall_arc.json: forward 90 and lateral 0."""
    rows = get(root, f"{FALL_ARC}#/rows")
    module_set = fa.module_items(Path(root) / sr.RESERVED)
    s_res = get(root, f"{FALL_ARC}#/s_res_mm")
    out = []
    for fam, deg, param in (("forward", 90.0, "phi"), ("lateral", 0.0, "gamma")):
        row = next(r for r in rows if r["family"] == fam and float(r["deg"]) == deg and float(r["c_mm"]) == 25.0 and float(r["i_mm"]) == 0.0 and r["state"] == "on")
        f = np.asarray(row["f"], float)
        f = f / np.linalg.norm(f)
        P = ko.P
        lim = float(s_res["hand_arm" if fam == "forward" else "shoulder_lateral"]["10"])     # the 10 kN s_res the paths ran to (memo 71): their run limit
        ball = [fa.Part("ball", ko.sjc, ko.sjc, ko.R_B)]
        rest = ball + [fa.Part("capsule", P, ko.sjc, ko.r_c)]
        for name in ("R", "A-A", "A-B"):
            ref = row["paths"][name]
            if "s_avail_mm" not in ref:
                continue
            if name == "R":
                path = fa.rotation_path(P, ko.sjc, f, rest, lim, 0.25)
                path = fa._ball_only(path)
                items = module_set
            elif name == "A-A":
                path = fa._ball_only(fa.axial_member_path(P, ko.sjc, f, rest, lim, 0.5, ko.r_c))
                items = module_set + fa.left_items(rest)[:1]
            else:
                path = fa._ball_only(fa.axial_shared_path(P, ko.sjc, f, rest, lim, 0.5))
                items = module_set + fa.left_items(rest)[:1]
            res = fa.run(path, items, 0.1)
            got = float(res["s_avail_mm"])
            want = (ref.get("diagnostic_ball_only") or {}).get("s_avail_mm", ref["s_avail_mm"])
            out.append({"family": fam, "deg": deg, "path": name, "s_avail_mm": _r(got), "fall_arc_ball_only_mm": want, "difference_mm": _r(abs(got - want)),
                        "reference": "diagnostic_ball_only" if ref.get("diagnostic_ball_only") else "s_avail_mm (the ball binds, or the run limit)"})
    return {"rows": out, "tolerance_mm": 0.1, "pass": all(r["difference_mm"] <= 0.1 for r in out),
            "run_limit_note": f"the paths run to the zone's 10 kN s_res, as memo 71's ({FALL_ARC}#/s_res_mm)"}


# ---- fits ---------------------------------------------------------------------------------------------------------------------------------------

def place_chest(th: Thorax, e, dirs, per_dir, P, sjc, conduit_r, extra=None):
    """The best placement of one actuator cylinder in the thorax (reservations on and off), by the least margin of the actuator and its conduit capsule
    to P; and the feasible placement with the least bend at P. None when nothing is feasible."""
    r, L = e["od_mm"] / 2.0, float(e["length_mm"])
    out = {}
    for state in ("on", "off"):
        F = th.free(state == "on")
        cands = search(th, F, r, L, dirs, per_dir, extra)
        verified = []
        for c, u, pre in cands:
            cyl = Cylinder(e["id"], c, u, r, L)
            ms = th.margins(cyl, state == "on")
            if extra is not None:
                ms["sweep_bound"] = {"margin_mm": float(least(ms)[1] - extra(cyl.samples).max()) if np.isfinite(least(ms)[1]) else None}
            cond = Capsule("conduit", c, P, conduit_r) if conduit_r else None
            cm = None
            if cond is not None:
                cm = th.margins(cond, state == "on", keep_out=False, exclude=lambda X, cyl=cyl: cyl.sdf(X) < 0.0, conduit=True)
            b = least(ms)
            bc = least(cm) if cm else ("none", math.inf)
            fit = min(b[1], bc[1])
            bend = angle(P - c, sjc - P)
            verified.append({"centre_mm": [_r(v, 2) for v in c], "axis": [_r(v) for v in u], "prescreen_mm": _r(pre, 2), "fit_margin_mm": _r(fit, 3),
                             "binds": b[0] if b[1] <= bc[1] else f"conduit: {bc[0]}", "actuator_margin_mm": _r(b[1], 3), "conduit_margin_mm": _r(bc[1], 3),
                             "skin_mm": _r(ms["skin"]["margin_mm"], 3), "keep_out_mm": _r(ms.get("keep_out", {}).get("margin_mm"), 3),
                             "bend_at_P_deg": _r(bend, 2), "distance_to_P_mm": _r(float(np.linalg.norm(P - c)), 1),
                             "_solid": cyl, "_conduit": cond, "_fit": fit})
        feas = [v for v in verified if v["_fit"] >= 0.0]
        best = max(verified, key=lambda v: v["_fit"]) if verified else None
        least_bend = min(feas, key=lambda v: v["bend_at_P_deg"]) if feas else None
        out[state] = {"prescreen_candidates": len(cands), "verified": len(verified), "feasible": len(feas),
                      "best": _strip(best), "least_bend_feasible": _strip(least_bend), "_best": best, "_least_bend": least_bend}
    return out


def _strip(v):
    return None if v is None else {k: x for k, x in v.items() if not k.startswith("_")}


def arm_fit(A: field.Segment, region, t, e, member, d_top):
    """A coaxial cylinder in the upper arm (its own frame: origin at the SJC, z up, the humerus axis along z), top d_top below the SJC: skin margin
    (held by the arm region, sd - t) and the margin to part.arm.upper_member (reported beside, not netted)."""
    r, L = e["od_mm"] / 2.0, float(e["length_mm"])
    c = np.array([0.0, 0.0, -(d_top + L / 2)])
    cyl = Cylinder(e["id"], c, [0, 0, 1], r, L)
    P = cyl.samples
    held = region(P) & (P[:, 2] <= A.z_top) & (P[:, 2] >= A.z_top - A.length)
    e_skin = A.signed_distance(P) - t
    mid, f, clr = member
    mm = float(min((f(P) - clr).min(), cyl.sdf(member_samples(member)).min()))
    k = int(np.argmin(e_skin))
    return {"d_top_mm": d_top, "skin_margin_mm": _r(e_skin[k], 3), "unheld_samples": int((~held).sum()),
            "fits_skin": bool(e_skin[k] >= 0.0 and held.all()), "member_margin_mm": _r(mm, 3), "binding_point_mm": [_r(v, 2) for v in P[k]]}


_MEMBER_SAMPLES = {}


def member_samples(member):
    return _MEMBER_SAMPLES[member[0]]


# ---- the worker units (memo 114): tools/parallel runs them in worker processes; each worker rebuilds here, from the files the build read, what
# does not pickle (the reserved modules' and the member's signed distances), and takes the rest from the build ------------------------------------

_UNIT = {}


def upper_member(root):
    """part.arm.upper_member as arm_fit takes it, (id, signed distance, clearance), its samples kept in _MEMBER_SAMPLES."""
    reg_A = registry.load_generated(Path(root) / sr.ARM_CAD)
    comp = reg_A.placed()[0]
    body = occupancy.Body(comp, reg_A)
    Qm, fm = body.placed(reg_A.poses(comp)[0])
    _MEMBER_SAMPLES[comp.id] = Qm
    return (comp.id, fm, float(comp.clearance_mm))


def _chest_init(root: str, state: dict):
    """A worker's thorax as the build's stands before one axis: the parts placed so far and the two free grids the build computed for them."""
    T = field.Segment.load(Path(root) / "data" / "envelope" / "cache" / f"{sr.THORAX}.npz").equivalent(state["t"])
    _, modules = sr.reserved_modules(root)
    th = Thorax(T, state["off_T"], state["t"], modules, state["ko"])
    for name, solid, kind in state["placed"]:
        th.add(name, solid, kind)
    n = len(th.placed)
    th._free = {(True, True, n): state["F_on"], (False, True, n): state["F_off"]}
    _UNIT.clear()
    _UNIT.update(state, th=th)


def _chest_unit(unit):
    e, od = unit
    c = _UNIT
    return place_chest(c["th"], e, c["dirs"], c["per_dir"], c["P"], c["sjc"], od)


def _arm_init(root: str, t: float):
    A = field.Segment.load(Path(root) / "data" / "envelope" / "cache" / f"{sr.ARM}.npz").equivalent(t)
    _UNIT.clear()
    _UNIT.update(A=A, region=Region(A), t=t, member=upper_member(root))


def _arm_unit(unit):
    e, d_top = unit
    c = _UNIT
    return arm_fit(c["A"], c["region"], c["t"], e, c["member"], d_top)


def dip_check(root, A: field.Segment, region, t, joint_station) -> list:
    """adr-0025 D4(f)'s dip: at stations around it, the largest 1 mm disc about the ledger's own Chebyshev centre (its cheb_cx, cheb_cy), by bisection on the
    oracle's samples (held by the arm region, sd >= t), and what fails just above it: skin (held, sd < t) or a region cut (sd >= t, not held)."""
    out = []
    for s in (100.0, 110.0, 120.0, 130.0, 140.0):
        cx = float(get(root, f"{sr.ARM_SECTIONS}#/{s}/cheb_cx_mm"))
        cy = float(get(root, f"{sr.ARM_SECTIONS}#/{s}/cheb_cy_mm"))
        r_led = float(get(root, f"{sr.ARM_SECTIONS}#/{s}/cheb_r_{ledger.INNER}_mm"))
        z = A.z_top - s
        c = np.array([cx, cy, z])

        def pts(r):
            return sr.placed(sr.disc(r), c, [0, 0, 1])

        def ok(r):
            P = pts(r)
            held = region(P)
            return bool((held & (A.signed_distance(P) >= t)).all())
        r = sr.bisect(ok, sr.R_BRACKET_MM)
        P = pts(r + sr.BISECT_TOL_MM)
        held = region(P)
        sd = A.signed_distance(P)
        skin = int((held & (sd < t)).sum())
        cut_m = (~held) & (sd >= t)
        cut = int(cut_m.sum())
        both = int(((~held) & (sd < t)).sum())
        cut_at = [[_r(v, 2) for v in q] for q in P[cut_m][:4]]
        out.append({"station_mm": s, "below_sjc_mm": _r(s - joint_station, 2), "ledger_cheb_r_t5_mm": r_led, "ledger_centre_mm": [cx, cy],
                    "oracle_r_mm": _r(r, 2), "failing_above": {"skin": skin, "region_cut": cut, "outside_both": both}, "region_cut_points_mm": cut_at,
                    "binds": "skin" if skin >= cut else "region cut"})
    return out


def corridor(root, rows_m4, conduit_od, n_conduits) -> list:
    """The corridor's load against memo 70's M4 capsule (every c, both states): the bundle's enclosing radius (equal-circle bound at the largest
    diameter) inside the tube's bore."""
    wall = float(inp(root, "tube_wall"))
    harness = float(inp(root, "harness"))
    out = []
    for n in n_conduits:
        diam = [conduit_od] * n + [harness]
        R = bundle_radius(root, diam)
        for r in rows_m4:
            for st in ("off", "on"):
                cap = float(r[st]["capsule_radius_mm"])
                out.append({"conduits": n, "c_mm": float(r["c_mm"]), "state": st, "capsule_radius_mm": cap, "bundle_radius_mm": _r(R, 3),
                            "tube_wall_mm": wall, "residual_mm": _r(cap - wall - R, 3), "pass": bool(cap - wall - R >= 0.0)})
    return out


def build(root: Path = ROOT, fits: bool = True) -> dict:
    root = Path(root)
    s = build_screen(root)
    ctx = s.pop("ctx")
    t = float(get(root, f"{sr.SHELL[0]}#{sr.SHELL[1]}"))
    ko, ko_info = keep_out_from(root, s)
    rows_m4 = get(root, f"{ROOM}#/m4/rows")
    out = {"schema": "shoulder-packaging/1", "generated_by": "analysis/shoulder_packaging.py", "inputs": f"sha256:{inputs_hash(root)}", "arguments": {},
           "frame": "thorax model body frame: x anterior, y left, z up, mm, origin at the CJC; the upper arm's own frame for Y1 and Y2 (origin at the SJC, z up)",
           "inputs_file": INPUTS, "shell_t_mm": t, "bus_v": inp(root, "bus/nominal"), "speed_rows": {k: list(v) for k, v in ctx.rows.items()},
           "factors": ctx.factors, "demand": s["demand"], "catalog": s["catalog"], "screen": s["tables"], "information_rows": s["information_rows"],
           "capstan": {"r_min_mm": ctx.cap_rmin, "r_max_mm": _r(s["r_cap_max_mm"], 3), "rule": "memo 70's 1 mm disc at the SJC inside ball B (Joe, 2026-11-29)"},
           "bend": {"corridor_to_axis1_deg": _r(s["bend_corridor_to_axis1_deg"], 3), "fixed_part_deg": {AXIS_NAME[a]: _r(v, 3) for a, v in s["bend_fixed_deg"].items()},
                    "yaw_extra_deg": _r(90.0 - ctx.dem.least_angle, 3), "least_angle_to_singular_line_deg": ctx.dem.least_angle},
           "keep_out": ko_info}
    q1 = float(get(root, f"{AXIS_SEARCH}#/basins/1/spans/q1_span_deg"))
    q2 = float(get(root, f"{AXIS_SEARCH}#/basins/1/spans/q2_span_deg"))
    out["spans_deg"] = {"q1": q1, "q2": q2}
    if not fits:
        return out
    out["gates"] = {"G5": g5(root, s, ko)}

    # the cache
    led = {n: get(root, f"data/envelope/{n}.yaml#/inputs_sha256_12") for n in (sr.THORAX, sr.ARM)}
    segs, cache = {}, {}
    for n in (sr.THORAX, sr.ARM):
        p = root / "data" / "envelope" / "cache" / f"{n}.npz"
        b = p.read_bytes()
        cache[n] = {"path": f"data/envelope/cache/{n}.npz", "sha256": hashlib.sha256(b).hexdigest()}
        if cache[n]["sha256"] != get(root, f"{ROOM}#/cache/{n}/sha256"):
            raise StopAndAsk(f"the {n} cache is not the one {ROOM} was built from")
        segs[n] = field.Segment.load(p).equivalent(t)
        if segs[n].meta.get("inputs_sha256_12") != led[n]:
            raise StopAndAsk(f"{n}: the cache's inputs {segs[n].meta.get('inputs_sha256_12')} are not the ledger's {led[n]}")
    out["cache"] = cache
    T, A = segs[sr.THORAX], segs[sr.ARM]
    off_T = np.asarray(frames.segment_offset_mm(sr.THORAX, T.meta), float)
    _, modules = sr.reserved_modules(root)
    th = Thorax(T, off_T, t, modules, ko)
    dirs = fibonacci_hemisphere(int(inp(root, "search/directions")))
    per_dir = int(inp(root, "search/verified_per_direction"))
    P, sjc = ko.P, s["sjc"]

    # ---- the chest: R1 (roll), then P3 (pitch), then Y3 (yaw), each by Bowden; each placed actuator and its conduits join the fixed set ----
    fits_out, placed_cache = {}, {}
    r_caps = (ctx.cap_rmin, s["r_cap_max_mm"])
    mu_lo, mu_hi = min(ctx.mu), max(ctx.mu)
    for a in (2, 1, 3):
        bend0 = s["bend_fixed_deg"][a]
        key = f"{a}|bowden|r_cap={r_caps[1]:.2f}|mu={mu_lo:.2f}|bend={bend0:.2f}"
        passing = [r["id"] for r in s["tables"][key] if r.get("pass")]
        rows_axis, pls = [], {}
        # the conduit pair's capsule, from the cable at the worst mu and the largest bend the path can have (180 deg at P): an upper bound on its size
        g_worst = bowden_geometry(ctx, a, r_caps[1], mu_hi, bend0 + 180.0)
        od = g_worst.get("conduit_od_mm")
        entries = {e_id: next(x for x in ctx.entries if x["id"] == e_id) for e_id in passing}
        # identical cylinders and conduits place identically: searched once. The searches of one axis are independent (each sees the parts placed
        # before this axis), so they run in worker processes and come back in this order (memo 114)
        gkeys = {e_id: (e["od_mm"], e["length_mm"], od, len(th.placed)) for e_id, e in entries.items()}
        todo = list(dict.fromkeys(k for k in gkeys.values() if k not in placed_cache))
        if todo:
            first = {k: next(e for e_id, e in entries.items() if gkeys[e_id] == k) for k in todo}
            state = {"off_T": off_T, "t": t, "ko": ko, "placed": list(th.placed), "F_on": th.free(True), "F_off": th.free(False), "dirs": dirs,
                     "per_dir": per_dir, "P": P, "sjc": sjc}
            placed_cache.update(zip(todo, parallel.ordered_map(_chest_unit, [(first[k], od) for k in todo], init=_chest_init,
                                                               initargs=(str(root), state))))
        for e_id in passing:
            e = entries[e_id]
            pl = placed_cache[gkeys[e_id]]
            pls[e_id] = pl
            row = {"id": e_id, "mass_g": e["mass_g"], "price_usd": e["price_usd"], "od_mm": e["od_mm"], "length_mm": e["length_mm"], "conduit_cable_worst": g_worst, "conduit_od_mm": od,
                   "conduit_pair_radius_mm": od, "placement": {st: {k: v for k, v in pl[st].items() if not k.startswith("_")} for st in pl}}
            # the screen again at the placement's own bend, both mu rows and both capstan radii, with the chain's tensions
            for st in ("on", "off"):
                for which in ("_best", "_least_bend"):
                    v = pl[st][which]
                    if v is None:
                        continue
                    bend = bend0 + v["bend_at_P_deg"]
                    rs = {}
                    for rc in r_caps:
                        for mu in ctx.mu:
                            tab = screen_table_one(ctx, a, e_id, rc, mu, bend)
                            L_ = math.exp(mu * math.radians(bend))
                            T_c = {"loaded_peak": ctx.dem.swing_peak(a, *ctx.rows["loaded"]), "static": ctx.dem.static[a],
                                   "unloaded_peak": ctx.hulls(a)["unloaded"].t_max}
                            T_c = {k: x / (rc / 1000.0) for k, x in T_c.items()}
                            N_ = tab["N"]
                            rs[f"r_cap={rc:.2f}|mu={mu:.2f}"] = {
                                **tab, "bend_deg": _r(bend, 2), "loss_factor": _r(L_),
                                "tension_capstan_N": {k: _r(x, 1) for k, x in T_c.items()},
                                "tension_actuator_N": {k: _r(x * L_ / ctx.cap_eta, 1) for k, x in T_c.items()},
                                "static_hold_at_actuator_Nm": _r(ctx.dem.static[a] * L_ / (N_ * ctx.cap_eta)),
                                "static_friction_share_Nm": _r(ctx.dem.static[a] * (L_ - 1.0) / (N_ * ctx.cap_eta)),
                                "peak_friction_share_Nm": _r(ctx.hulls(a)["loaded"].t_max * (L_ - 1.0) / (N_ * ctx.cap_eta))}
                    row.setdefault("rescreen", {}).setdefault(st, {})[which.strip("_")] = rs
            rows_axis.append(row)
        chosen = None
        for row in rows_axis:                                     # passing is in screen order (least worst row first): the first that fits, reservations on
            b = row["placement"]["on"]["best"]
            if b and b["fit_margin_mm"] is not None and b["fit_margin_mm"] >= 0.0:
                chosen = row
                break
        fits_out[AXIS_NAME[a]] = {"screen_key": key, "screen_passing": passing, "candidates": rows_axis, "placed": chosen["id"] if chosen else None,
                                  "placed_with_reservations": "on" if chosen else None}
        if chosen is not None:
            v = pls[chosen["id"]]["on"]["_best"]
            th.add(f"{AXIS_NAME[a]} actuator {chosen['id']}", v["_solid"], "actuator")
            if v["_conduit"] is not None:
                th.add(f"{AXIS_NAME[a]} conduits", v["_conduit"], "conduit")
    out["chest"] = fits_out

    # ---- Y3: what crossing axes 1 and 2 costs, over R ----
    od_y = (fits_out["yaw"]["candidates"][0]["conduit_od_mm"] if fits_out["yaw"]["candidates"] else None) or float(inp(root, "conduit/outer_diameter")) * MM_PER_IN
    r3 = s["r_cap_max_mm"]
    r_bore = bundle_radius(root, [od_y] * 4)                     # the roll pair and the yaw pair in the pitch bore, about axis 1
    out["yaw_crossing"] = {
        "bend_worst_over_R_deg": {"corridor_to_axis1": _r(s["bend_corridor_to_axis1_deg"], 3), "axis1_to_capstan_plane_of_axis3": _r(90.0 - ctx.dem.least_angle, 3),
                                  "note": "90 deg less the least angle between u1 and the humerus over R (demand.json#/D1/least_angle_to_singular_line_deg); the bend at P adds per placement"},
        "coupling_bound": {
            "conduits_to_the_humeral_stage": {"dl_mm": 0.0, "note": "conduit ends fixed on the thorax and on the humeral stage: an ideal (incompressible, inextensible) conduit's shape does not change the inner cable's length relative to it; what remains is conduit compression under tension and the pose-dependent friction, neither bounded here"},
            "bare_cable_from_the_pitch_stage": {
                "q1": {"offset_mm": _r(r_bore, 3), "span_deg": q1, "dl_mm": _r(r_bore * math.radians(q1), 2), "dq3_deg": _r(math.degrees(r_bore * math.radians(q1) / r3), 2),
                       "rule": "a cable at most the bore bundle's radius from axis 1 (four conduits, equal-circle bound) changes length by at most offset x span"},
                "q2": {"offset_mm": _r(r3, 3), "span_deg": q2, "dl_mm": _r(r3 * math.radians(q2), 2), "dq3_deg": _r(q2, 2),
                       "rule": "a cable leaving the yaw capstan tangentially is at most r_cap from the SJC, through which axis 2 passes: up to r_cap x span, one degree of yaw per degree of q2"}}},
    }

    # ---- shortfalls: the speed rows lowered (adr-0025 D4(e)) and the swing rows taken as rare, for each option's three best candidates ----
    sens = {}
    governing = [(1, "direct", None, 0.0, 0.0, "1|direct"), (1, "stage", None, 0.0, 0.0, "1|stage"), (3, "direct", None, 0.0, 0.0, "3|direct"),
                 (3, "stage", None, 0.0, 0.0, "3|stage")]
    for a in AXES:
        b0 = s["bend_fixed_deg"][a]
        governing.append((a, "bowden", r_caps[1], mu_lo, b0, f"{a}|bowden|r_cap={r_caps[1]:.2f}|mu={mu_lo:.2f}|bend={b0:.2f}"))
    for a, opt, rc, mu, bend, key in governing:
        top = [r["id"] for r in s["tables"][key] if r.get("screened")][:3]
        sens[key] = [{"id": e_id, "speed_rows": speed_sensitivity(ctx, a, opt, e_id, rc, mu, bend), "swing_rare": rare_sensitivity(ctx, a, opt, e_id, rc, mu, bend)}
                     for e_id in top]
    out["sensitivity"] = sens

    # ---- pitch P1 (coaxial at the joint) ----
    s_mm = get(root, f"{ROOM}#/axes/basis/m1/s_mm")
    r_mm = get(root, f"{ROOM}#/axes/basis/m1/r_mm")
    p1 = []
    for row in s["tables"]["1|direct"]:
        e = next(x for x in ctx.entries if x["id"] == row["id"])
        if not e["od_mm"] or not e["length_mm"]:
            continue
        rw = {}
        for combo in ("S_on", "S_off", "N_on"):
            R, win = sr.window_budget([float(x) for x in s_mm], [float(x) for x in r_mm[combo]], float(e["length_mm"]))
            rw[combo] = {"R_w_mm": _r(R, 2), "margin_mm": _r(R - e["od_mm"] / 2.0, 2), "window_s_mm": win}
        p1.append({"id": e["id"], "screen_pass": row.get("pass"), "radius_mm": e["od_mm"] / 2.0, "length_mm": e["length_mm"], "bore_mm": e["bore_mm"], **rw})
    out["pitch_P1"] = p1

    # ---- yaw Y1 / Y2 (coaxial in the upper arm) ----
    joint_station = float(get(root, f"{ARM_LEDGER}#/stations/joint_station_mm"))
    sheet_len = float(get(root, f"{ARM_LEDGER}#/sheet_length_mm"))
    upper_member(root)            # read here as well as in the workers: an attestation keys only what the building process itself read (memo 114)
    sec = [float(v) for v in inp(root, "yaw/section")]
    regA = Region(A)
    step = float(inp(root, "search/arm_step"))
    yaw = {}
    # every arm fit is independent: all of them run in worker processes, in this order, and the loop below reads them back (memo 114)
    fit_units = []
    for opt in ("direct", "stage"):
        for row in s["tables"][f"3|{opt}"]:
            if row.get("pass"):
                e = next(x for x in ctx.entries if x["id"] == row["id"])
                fit_units += [(e, sec[0])] + [(e, float(d)) for d in np.arange(0.0, sheet_len - float(e["length_mm"]) + 1e-9, step)]
    fits_done = iter(parallel.ordered_map(_arm_unit, fit_units, init=_arm_init, initargs=(str(root), t), chunksize=16))
    for opt in ("direct", "stage"):
        rows = []
        for row in s["tables"][f"3|{opt}"]:
            if not row.get("pass"):
                continue
            e = next(x for x in ctx.entries if x["id"] == row["id"])
            at45 = next(fits_done)
            best = None
            for d in np.arange(0.0, sheet_len - float(e["length_mm"]) + 1e-9, step):
                f_ = next(fits_done)
                if best is None or f_["skin_margin_mm"] > best["skin_margin_mm"]:
                    best = f_
            free = lambda f_: _r(sheet_len - (f_["d_top_mm"] + float(e["length_mm"])), 2)
            rows.append({"id": e["id"], "N": row["N"], "mass_g": e["mass_g"], "od_mm": e["od_mm"], "length_mm": e["length_mm"],
                         "at_section_top": {**at45, "free_above_elbow_centre_mm": free(at45)},
                         "best_position": None if best is None else {**best, "free_above_elbow_centre_mm": free(best)}})
        yaw["Y1_direct" if opt == "direct" else "Y2_stage"] = rows
    out["yaw_arm"] = yaw
    out["yaw_arm_note"] = ("skin margin is the oracle's (held by the arm region, sd - t, t = 5); the member margin is to part.arm.upper_member (a 30 mm tube on the "
                           "axis from the SJC to the elbow), reported beside it; the free length runs to the elbow joint centre, the elbow's mechanism being unplaced (adr-0045 D1)")
    out["dip"] = {"ledger_pinch_stations": get(root, f"{ARM_LEDGER}#/pinch_stations"), "joint_station_mm": joint_station, "stations": dip_check(root, A, regA, t, joint_station)}

    # ---- corridor bookkeeping ----
    od = float(inp(root, "conduit/outer_diameter")) * MM_PER_IN
    out["corridor"] = corridor(root, rows_m4, od, (2, 4, 6))
    return out


def screen_table_one(ctx, axis, e_id, r_cap, mu, bend) -> dict:
    e = next(x for x in ctx.entries if x["id"] == e_id)
    Ns, eta, loss, geo = chains(ctx, e, "bowden", axis, r_cap, mu, bend)
    b = scan(e, ctx.hulls(axis), ctx.dem.static[axis], Ns, eta, loss, ctx.factors, ctx.gearless(e))
    return {"voltage_v": b["voltage_v"], "N": _r(b["N"]), "r_drum_mm": _r(r_cap / b["N"], 3), "u": {k: _r(v) for k, v in b["u"].items()},
            "worst_row": b["worst_row"], "worst_u": _r(b["worst_u"]), "screen_pass": b["pass"], "pass": bool(b["pass"] and geo["ok"]), "geometry": geo,
            "r_drum_pass_mm": [_r(r_cap / b["N_pass"][1], 3), _r(r_cap / b["N_pass"][0], 3)] if b["N_pass"] else None,
            "hold_at_actuator_Nm": _r(ctx.dem.static[axis] * loss / (b["N"] * eta))}


def _default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def render(result: dict) -> str:
    return json.dumps(result, indent=1, sort_keys=True, default=_default) + "\n"


def main(argv) -> int:
    if argv:
        print("analysis/shoulder_packaging.py takes no arguments", file=sys.stderr)
        return 2
    result = build(ROOT)
    with open(ROOT / OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(result))
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    from testkit import attest  # test economy brief 1, T12: the run attests what it wrote, for the rebuild test
    sys.exit(attest.cli(main, __file__))
