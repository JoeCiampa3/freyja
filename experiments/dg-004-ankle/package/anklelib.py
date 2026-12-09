"""dg-004-ankle: the shared pieces of the package's scripts. Nothing here writes a file.

Self-contained on purpose: a referee gets this package directory plus the repo's catalog/ and tools/, so nothing is imported from
experiments/dg-002-knee. The statistics helpers (ddt, trial_peaks, p95_max, pooled_rms, cubic_mean), the catalog readers (front_matter, motor,
catalog_ids, rep_torque, torque_available), rows() and the one-hinge map (map_1dof = kneelib.map_to_port) are copied from
experiments/dg-002-knee/package/kneelib.py with the knee's channel names replaced by the ankle's; their arithmetic is unchanged. The two-hinge
map (map_2dof) and its worst-over-speeds are new here.

Trials: data/ankle_trials_<speed>.npy (see extract_ankle_trials.py; repacked from the hip goal's export, commit 38013596, read by hash). A
*trial* is one limb's ankle over one stride (a stride-limb), 100 frames at dt = T / 100; that is adr-0009 D1's unit as the gait data gives it.
Two bases for the plantar-dorsiflexion hinge (the load-basis question):
    A   method A_filtered's torque on Freyja's model (the envelope's gait rows);
    D   dataset-direct: the dataset's own inverse-dynamics moment per kg of the subject x Freyja's mass x the stride's leg-length ratio
        (sim/runs/ENVELOPE.md's dataset-direct column).
The inversion-eversion hinge has basis A only (ENVELOPE.md marks it unverified); map_2dof scales it by ie_scale for a bracket.
Signs (the model's): pf angle, speed and torque positive in dorsiflexion, so push-off is a negative moment; ie positive in inversion.

Rows: adr-0009 D3 and D4 as written, for a balance joint (envelope and recurring peak 1.5, tail 1.0, thermal 1.25), statistics after the map
(D2(b)), the candidate's own rotor inertia added per sample (D3), T_rep = T_cont for an entry with a gear stage and T_mom for a gearless entry
(D6, adr-0046 D1). The torque-speed boundary is built from the entry's cited points at 48 V (adr-0009 D6 allows a boundary from cited points;
the row is provisional until the minimum bus voltage exists, D4): motoring, the straight line through the no-load speed and the rated point,
capped at the row's torque limit; braking, the torque limit up to the no-load speed (D4, "where the entry cites no curve").
Two-hinge map: adr-0035 D1 (tau_hinge = J^T tau_act), both hinges' samples at the same instants (adr-0009 D2), each actuator's efficiency by
its own power-flow sign.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = HERE / "data"
CATALOG = ROOT / "catalog" / "actuators"

FACTOR = {"envelope": 1.5, "recurring_peak": 1.5, "tail": 1.0, "thermal": 1.25, "life": 1.0}  # adr-0009 D4, balance class (the ankle)
BUS_V = 48.0  # the entry's rated voltage until adr-0028 exists (adr-0009 D4, The boundary)
GEARLESS = ("frameless_inrunner", "frameless_outrunner")  # adr-0046 D4: the catalog category says so
SIZING_SPEEDS = ("1.4", "1.6")  # sim/runs/ENVELOPE.md: 0.5 m/s is the acceptance speed, not for sizing
ROWS = ("envelope", "recurring_peak", "tail", "thermal")
RPM = 2.0 * math.pi / 60.0
_CACHE: dict = {}


# ---------------------------------------------------------------------------------------------------------------- trials

def load_trials(speed: str, data=DATA) -> dict:
    """The stride-limbs at one speed, (n, 100) each: q_pf, qd_pf, tau_pf_a, tau_pf_d, q_ie, qd_ie, tau_ie, q_knee (rad, rad/s, N m), stance (0/1);
    T (s), subject, side per trial; speed, mass (Freyja's, kg)."""
    data = Path(data)
    meta = json.loads((data / "ankle_trials.json").read_text(encoding="utf-8"))
    if speed not in meta["speeds"]:
        raise ValueError(f"no strides at {speed} m/s")
    entry = meta["speeds"][speed]
    raw = np.load(data / entry["file"]).astype(float)
    ch = {c: raw[:, i, :] * meta["scales"][c] for i, c in enumerate(meta["channels"])}
    out = {"q_pf": np.radians(ch["pf_angle_deg"]), "qd_pf": ch["pf_speed_rad_s"], "tau_pf_a": ch["pf_tau_a_nm"], "tau_pf_d": ch["pf_tau_d_nm"],
           "q_ie": np.radians(ch["ie_angle_deg"]), "qd_ie": ch["ie_speed_rad_s"], "tau_ie": ch["ie_tau_a_nm"], "q_knee": np.radians(ch["knee_angle_deg"]),
           "stance": ch["stance"], "T": [r["duration_s"] for r in entry["rows"]], "subject": [r["subject"] for r in entry["rows"]],
           "side": [r["side"] for r in entry["rows"]]}
    res = {k: np.array(v) for k, v in out.items()}
    res["speed"], res["mass"] = speed, meta["freyja_mass_kg"]
    return res


def tau_pf(tr: dict, basis: str) -> np.ndarray:
    if basis not in ("A", "D"):
        raise ValueError(f"basis {basis!r}: 'A' or 'D'")
    return tr["tau_pf_a" if basis == "A" else "tau_pf_d"]


def ddt(x, T):
    """d/dt of a periodic stride signal sampled at 100 frames over T seconds, by central differences across the wrap. x (n, 100), T (n,)."""
    x = np.asarray(x, float)
    dt = (np.asarray(T, float) / x.shape[-1])[..., None]
    return (np.roll(x, -1, axis=-1) - np.roll(x, 1, axis=-1)) / (2.0 * dt)


def trial_peaks(x) -> np.ndarray:
    return np.abs(np.asarray(x, float)).max(axis=-1)


def p95_max(peaks) -> tuple:
    return float(np.percentile(peaks, 95)), float(np.max(peaks))


def pooled_rms(x, T) -> float:
    """adr-0009 D3(c): root mean square over all samples of all trials, time-weighted (each trial's frames last T / 100)."""
    x, T = np.asarray(x, float), np.asarray(T, float)
    w = np.repeat((T / x.shape[-1])[:, None], x.shape[-1], axis=1)
    return float(np.sqrt((x ** 2 * w).sum() / w.sum()))


def cubic_mean(x, omega, T, p=3.0) -> float:
    """adr-0009 D3(d): (sum |x|^p |omega| dt / sum |omega| dt)^(1/p)."""
    x, omega, T = np.asarray(x, float), np.asarray(omega, float), np.asarray(T, float)
    w = np.abs(omega) * (T / x.shape[-1])[:, None]
    return float(((np.abs(x) ** p * w).sum() / w.sum()) ** (1.0 / p))


# ---------------------------------------------------------------------------------------------------------------- catalog

def front_matter(path: Path) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", path.read_text(encoding="utf-8").replace("\r\n", "\n"), re.S)
    return yaml.safe_load(m.group(1))


def motor(entry_id: str, bus_v: float = BUS_V) -> dict:
    """One catalog entry's cited values at the bus voltage (the rating published at it, else the highest below it). Torques and speeds are at the
    entry's own output (the rotor for a frameless kit, the gearbox output for an integrated unit); the rotor inertia is the rotor's."""
    t = front_matter(CATALOG / f"{entry_id}.md")
    usable = [r for r in t["ratings"] if r.get("voltage_v") is not None and r["voltage_v"] <= bus_v]
    if not usable:
        raise ValueError(f"{entry_id}: no rating at or below {bus_v:g} V")
    r = max(usable, key=lambda r: r["voltage_v"])
    N = float(t["mechanical"].get("reduction_ratio") or 1.0)
    J = t["motor"].get("rotor_inertia_gcm2")
    ph = t["physical"]
    return {"id": entry_id, "category": t["category"], "gearless": t["category"] in GEARLESS, "voltage_v": r["voltage_v"],
            "T_cont": r.get("rated_torque_nm"), "T_peak": r.get("peak_torque_nm"),
            "w_rated": None if r.get("rated_speed_rpm") is None else r["rated_speed_rpm"] * RPM,
            "w_noload": None if r.get("no_load_speed_rpm") is None else r["no_load_speed_rpm"] * RPM,
            "N_internal": N, "J_rotor": None if J is None else J * 1e-7,  # g cm^2 -> kg m^2, at the rotor
            "J_output": None if J is None else J * 1e-7 * N * N,          # reflected to the entry's output
            "km": t["motor"].get("km_nm_per_sqrt_w"), "mass_kg": None if ph.get("mass_g") is None else ph["mass_g"] / 1000.0,
            "od_mm": ph.get("outer_diameter_mm"), "length_mm": ph.get("length_mm"),
            "price_usd": (t.get("price_usd") or {}).get("value")}


def catalog_ids() -> list:
    return sorted(p.stem for p in CATALOG.glob("*.md") if not p.name.startswith("_"))


def rep_torque(m: dict) -> float:
    """adr-0046 D1 for a gearless entry (T_rep = T_mom, the datasheet peak), adr-0009 D6 otherwise (T_rep = T_cont)."""
    return m["T_peak"] if m["gearless"] and m["T_peak"] is not None else m["T_cont"]


def torque_available(m: dict, omega, limit: float, motoring) -> np.ndarray:
    """The boundary at the entry's output: the torque available at speed omega, capped at `limit`. Motoring: the line through (no-load speed, 0) and
    (rated speed, rated torque). Braking: `limit` up to the no-load speed. Zero beyond the no-load speed."""
    w = np.abs(np.asarray(omega, float))
    w0, wr, Tr = m["w_noload"], m["w_rated"], m["T_cont"]
    line = Tr * (w0 - w) / (w0 - wr)
    avail = np.where(np.asarray(motoring, bool), np.minimum(limit, line), limit)
    return np.where(w < w0, np.maximum(avail, 0.0), 0.0)


# ---------------------------------------------------------------------------------------------------------------- the maps and the rows

def map_1dof(tr: dict, basis: str, m: dict, jac, eta: float, j_extra: float = 0.0) -> dict:
    """adr-0035 D1 for a one-DOF chain on the plantar-dorsiflexion hinge alone (kneelib.map_to_port): jac(q_pf) = d(theta_port)/d(theta_pf) at each
    sample (a constant for a fixed ratio); omega_port = J qd; the load at the port is tau / J divided by eta where the actuator drives the joint
    (tau qd >= 0, the static hold included) and multiplied by eta where the joint drives it (adr-0009 D2(c)). adr-0009 D3: the candidate's own
    inertia torque is added per sample: (J_output + j_extra) times the port's acceleration, where j_extra is the inertia of what turns with the
    port (a screw), at the port."""
    q, qd, tau, T = tr["q_pf"], tr["qd_pf"], tau_pf(tr, basis), tr["T"]
    J = jac(q) if callable(jac) else np.full(q.shape, float(jac))
    w = J * qd
    driving = tau * qd >= 0.0
    load = tau / J * np.where(driving, 1.0 / eta, eta)
    inertia = (m["J_output"] + j_extra) * ddt(w, T)
    return {"torque": load + inertia, "load": load, "inertia": inertia, "omega": w, "T": T, "J": J, "motoring": (load + inertia) * w >= 0.0}


def _pair(x) -> tuple:
    if np.ndim(x) == 0:
        return float(x), float(x)
    a, b = x
    return float(a), float(b)


def map_2dof(tr: dict, basis: str, ie_scale: float, motors, jac2, eta, j_extra=(0.0, 0.0)) -> list:
    """Two actuators serving both hinges (adr-0035 D1, both hinges' samples at the same instants, adr-0009 D2). jac2(q_pf, q_ie) returns J with shape
    (..., 2, 2), J[k, h] = d(actuator k coordinate)/d(hinge h angle), hinges ordered (pf, ie); or J is a constant 2 x 2. Per sample:
        actuator rates   w = J (qd_pf, qd_ie)
        ideal loads      f = J^-T (tau_pf, ie_scale tau_ie)        (tau_hinge = J^T tau_act)
        efficiency       f / eta where f w >= 0 (the actuator drives), f eta where f w < 0 (it is driven), per actuator by its own power flow
        inertia          (J_output_k + j_extra_k) d(w_k)/dt
    motors is a pair of motor() dicts (they may differ); eta and j_extra are a scalar or a pair. Returns two port dicts in rows()' format; each
    also carries `k` (the actuator's index) and `Jfull` (the 2 x 2 per sample)."""
    tpf, qd = tau_pf(tr, basis), np.stack([tr["qd_pf"], tr["qd_ie"]], axis=-1)            # (n, F, 2)
    tau = np.stack([tpf, ie_scale * tr["tau_ie"]], axis=-1)                                  # (n, F, 2)
    J = jac2(tr["q_pf"], tr["q_ie"]) if callable(jac2) else np.asarray(jac2, float)
    J = np.broadcast_to(np.asarray(J, float), tpf.shape + (2, 2))
    w = np.einsum("...kh,...h->...k", J, qd)
    f = np.linalg.solve(np.swapaxes(J, -1, -2), tau[..., None])[..., 0]                      # J^T f = tau
    etas, jx = _pair(eta), _pair(j_extra)
    T = tr["T"]
    out = []
    for k in range(2):
        drive = f[..., k] * w[..., k] >= 0.0
        load = f[..., k] * np.where(drive, 1.0 / etas[k], etas[k])
        inertia = (motors[k]["J_output"] + jx[k]) * ddt(w[..., k], T)
        out.append({"torque": load + inertia, "load": load, "inertia": inertia, "omega": w[..., k], "T": T, "J": J[..., k, 0], "Jfull": J,
                    "k": k, "motoring": (load + inertia) * w[..., k] >= 0.0})
    return out


def rows(port: dict, m: dict) -> dict:
    """The adr-0009 D4 rows that close at concept level, as utilizations u = n x demand / capability (pass at u <= 1)."""
    Tq, w, T = port["torque"], port["omega"], port["T"]
    T_rep, T_mom, T_cont = rep_torque(m), m["T_peak"], m["T_cont"]
    p95, mx = p95_max(trial_peaks(Tq))
    avail = torque_available(m, w, T_rep, port["motoring"])
    with np.errstate(divide="ignore"):
        u_env = np.where(avail > 0, FACTOR["envelope"] * np.abs(Tq) / avail, np.inf)
    k = np.unravel_index(int(np.argmax(u_env)), u_env.shape)
    avail_t = torque_available(m, w, T_mom, port["motoring"])
    with np.errstate(divide="ignore"):
        u_tail_env = np.where(avail_t > 0, np.abs(Tq) / avail_t, np.inf)
    rms = pooled_rms(Tq, T)
    out = {"envelope": float(u_env.max()), "recurring_peak": FACTOR["recurring_peak"] * p95 / T_rep, "tail": max(mx / T_mom, float(u_tail_env.max())),
           "thermal": FACTOR["thermal"] * rms / T_cont}
    out["worst_row"] = max(ROWS, key=lambda r: out[r])
    out["worst_u"] = out[out["worst_row"]]
    out["detail"] = {"peak_p95": p95, "peak_max": mx, "rms": rms, "T_rep": T_rep, "T_mom": T_mom, "T_cont": T_cont,
                     "env_sample": {"torque": float(Tq[k]), "omega": float(w[k]), "available": float(avail[k])},
                     "omega_max": float(np.abs(w).max()), "omega_noload": m["w_noload"],
                     "dissipation_w": None if not m["km"] else (rms / (m["km"] * m["N_internal"])) ** 2,
                     "inertia_share_of_peak_p95": float(np.percentile(trial_peaks(port["inertia"]), 95) / p95)}
    return out


# ---------------------------------------------------------------------------------------------------------------- worst over the sizing speeds

def _trials(sp: str) -> dict:
    if sp not in _CACHE:
        _CACHE[sp] = load_trials(sp)
    return _CACHE[sp]


def _combine(per_speed: dict) -> dict:
    """Row by row, the worse of the speeds' rows() results ({speed: rows}); the detail of every speed is kept."""
    out, at = {}, {}
    for r in ROWS:
        sp = max(per_speed, key=lambda s: per_speed[s][r])  # first speed wins a tie, as kneelib's strict '>'
        out[r], at[r] = per_speed[sp][r], sp
    out["at_speed"] = at
    out["worst_row"] = max(ROWS, key=lambda r: out[r])
    out["worst_u"] = out[out["worst_row"]]
    out["detail"] = {sp: v["detail"] for sp, v in per_speed.items()}
    return out


def worst_over_speeds_1dof(m: dict, basis: str, jac, eta: float, j_extra: float = 0.0, speeds=SIZING_SPEEDS) -> dict:
    """Each sizing speed is its own recurring case (adr-0009 D4: every row holds for every case); the result is the worse of them row by row."""
    return _combine({sp: rows(map_1dof(_trials(sp), basis, m, jac, eta, j_extra), m) for sp in speeds})


def worst_over_speeds_2dof(motors, basis: str, ie_scale: float, jac2, eta, j_extra=(0.0, 0.0), speeds=SIZING_SPEEDS) -> dict:
    """map_2dof at each sizing speed, then per actuator the worse of the speeds row by row; `worst_u` is the larger of the two actuators' worst."""
    per = [{}, {}]
    for sp in speeds:
        ports = map_2dof(_trials(sp), basis, ie_scale, motors, jac2, eta, j_extra)
        for k in range(2):
            per[k][sp] = rows(ports[k], motors[k])
    acts = [_combine(per[k]) for k in range(2)]
    kw = max(range(2), key=lambda k: acts[k]["worst_u"])
    return {"actuators": acts, "worst_actuator": kw, "worst_row": acts[kw]["worst_row"], "worst_u": acts[kw]["worst_u"],
            "at_speed": acts[kw]["at_speed"][acts[kw]["worst_row"]]}
