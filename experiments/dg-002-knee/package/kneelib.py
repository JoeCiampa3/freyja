"""dg-002-knee: the shared pieces of the package's scripts. Nothing here writes a file.

Trials: data/knee_trials_<speed>.npy (see emit_knee_trials.py; emitted on the PC, where the raw dataset is). A *trial* is one limb's knee over one stride (a stride-limb), 100 frames at
dt = T / 100; that is adr-0009 D1's unit as the gait data gives it. Two bases (the load-basis question):
    A   method A_filtered's torque on Freyja's model (the envelope's gait rows);
    D   dataset-direct: the dataset's own inverse-dynamics moment per kg of the subject x Freyja's mass x the stride's leg-length ratio
        (sim/runs/ENVELOPE.md's dataset-direct column; knee_gain.limb_series's tauD).
Signs: angle positive in flexion; torque positive toward increasing flexion (a stance extension moment is negative); speed positive in flexion.

Rows: adr-0009 D3 and D4 as written, for a balance joint (envelope and recurring peak 1.5, tail 1.0, thermal 1.25), statistics after the map
(D2(b)), the candidate's own rotor inertia added per sample (D3), T_rep = T_cont for an entry with a gear stage and T_mom for a gearless
entry (D6, adr-0046 D1). The torque-speed boundary is built from the entry's cited points at 48 V (adr-0009 D6 allows a boundary from cited
points; the row is provisional until the minimum bus voltage exists, D4): motoring, the straight line through the no-load speed and the rated
point, capped at the row's torque limit; braking, the torque limit up to the no-load speed (D4, "where the entry cites no curve").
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

FACTOR = {"envelope": 1.5, "recurring_peak": 1.5, "tail": 1.0, "thermal": 1.25, "life": 1.0}  # adr-0009 D4, balance class (the knee)
BUS_V = 48.0  # the entry's rated voltage until adr-0028 exists (adr-0009 D4, The boundary)
GEARLESS = ("frameless_inrunner", "frameless_outrunner")  # adr-0046 D4: the catalog category says so
SIZING_SPEEDS = ("1.4", "1.6")  # sim/runs/ENVELOPE.md: 0.5 m/s is the acceptance speed, not for sizing
RPM = 2.0 * math.pi / 60.0


# ---------------------------------------------------------------------------------------------------------------- trials

def load_trials(speed: str, data=DATA) -> dict:
    """The stride-limbs at one speed: q (rad), qd (rad/s), tau_a and tau_d (N m), fz (N), (n, 100) each; T (s), subject, side per trial."""
    meta = json.loads((data / "knee_trials.json").read_text(encoding="utf-8"))
    if speed not in meta["speeds"]:
        raise ValueError(f"no strides at {speed} m/s")
    entry = meta["speeds"][speed]
    raw = np.load(data / entry["file"]).astype(float)
    ch = {c: raw[:, i, :] * meta["scales"][c] for i, c in enumerate(meta["channels"])}
    mass = meta["freyja_mass_kg"]
    out = {"q": np.radians(ch["angle_deg"]), "qd": ch["speed_rad_s"], "tau_a": ch["tau_a_nm"], "tau_d": ch["tau_d_nm"], "fz": ch["fz_a_n"],
           "T": [r["duration_s"] for r in entry["rows"]], "subject": [r["subject"] for r in entry["rows"]],
           "side": [r["side"] for r in entry["rows"]]}
    res = {k: np.array(v) for k, v in out.items()}
    res["speed"], res["mass"] = speed, mass
    return res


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


# ---------------------------------------------------------------------------------------------------------------- the map and the rows

def map_to_port(tr: dict, basis: str, m: dict, jac, eta: float, j_extra: float = 0.0) -> dict:
    """adr-0035 D1 for a one-DOF chain: jac(q) = d(theta_port)/d(theta_knee) at each sample (a constant for a fixed ratio); omega_port = J qd;
    the load at the port is tau / J divided by eta where the actuator drives the joint (tau qd >= 0, the static hold included) and multiplied by
    eta where the joint drives it (adr-0009 D2(c)). adr-0009 D3: the candidate's own inertia torque is added per sample: (J_output + j_extra)
    times the port's acceleration, where j_extra is the inertia of what turns with the port (a screw), at the port."""
    q, qd, tau, T = tr["q"], tr["qd"], tr["tau_a" if basis == "A" else "tau_d"], tr["T"]
    J = jac(q) if callable(jac) else np.full(q.shape, float(jac))
    w = J * qd
    driving = tau * qd >= 0.0
    load = tau / J * np.where(driving, 1.0 / eta, eta)
    inertia = (m["J_output"] + j_extra) * ddt(w, T)
    return {"torque": load + inertia, "load": load, "inertia": inertia, "omega": w, "T": T, "J": J, "motoring": (load + inertia) * w >= 0.0}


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
    out["worst_row"] = max(("envelope", "recurring_peak", "tail", "thermal"), key=lambda r: out[r])
    out["worst_u"] = out[out["worst_row"]]
    out["detail"] = {"peak_p95": p95, "peak_max": mx, "rms": rms, "T_rep": T_rep, "T_mom": T_mom, "T_cont": T_cont,
                     "env_sample": {"torque": float(Tq[k]), "omega": float(w[k]), "available": float(avail[k])},
                     "omega_max": float(np.abs(w).max()), "omega_noload": m["w_noload"],
                     "dissipation_w": None if not m["km"] else (rms / (m["km"] * m["N_internal"])) ** 2,
                     "inertia_share_of_peak_p95": float(np.percentile(trial_peaks(port["inertia"]), 95) / p95)}
    return out


def worst_over_speeds(m: dict, basis: str, jac, eta: float, j_extra: float = 0.0, speeds=SIZING_SPEEDS, cache={}) -> dict:
    """Each sizing speed is its own recurring case (adr-0009 D4: every row holds for every case); the result is the worse of them row by row."""
    best = None
    for sp in speeds:
        if sp not in cache:
            cache[sp] = load_trials(sp)
        r = rows(map_to_port(cache[sp], basis, m, jac, eta, j_extra), m)
        r["speed"] = sp
        if best is None:
            best = {k: (v, sp) for k, v in r.items() if k in ("envelope", "recurring_peak", "tail", "thermal")}
            det = {sp: r["detail"]}
        else:
            det[sp] = r["detail"]
            for k in best:
                if r[k] > best[k][0]:
                    best[k] = (r[k], sp)
    out = {k: v[0] for k, v in best.items()}
    out["at_speed"] = {k: v[1] for k, v in best.items()}
    out["worst_row"] = max(best, key=lambda k: best[k][0])
    out["worst_u"] = out[out["worst_row"]]
    out["detail"] = det
    return out
