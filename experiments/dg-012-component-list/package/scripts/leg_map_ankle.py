"""dg-012 leg: the ankle at 1.4 m/s only through record 0016's slider-crank. Writes data/derived/leg_ankle.json and data/trials/leg_ankle_*.npz.

Run from the repo root: python experiments/dg-012-component-list/package/scripts/leg_map_ankle.py
Kinematics copied from a7_slider.nut_kin and a4_lever.pin_shank (dg-004), with the reference geometries of out/a7_slider_ro60.json: three kits =
reference_D, four kits = reference_A (record 0016 D5: 5 mm lead, pin 36 mm behind). The ankle centre is taken from the envelope's published nodes
(kjc 472.71 less ajc 65.47 mm) because the envelope cache is not in the cloud; the ratios at five angles are checked against the earlier json.
Load sharing: n rotors on one shaft, equal shares. eta 0.90 (screw, est.). Life as in leg_map_knee.py.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "vendor/dg-004-ankle"))
import anklelib as k  # noqa: E402
k.CATALOG = PKG.parents[2] / "catalog/actuators"

AJC_Z, ETA, STRIDES = -(472.71 - 65.47), 0.90, 5e7
J_SCREW = math.pi / 32 * 7850 * 0.016 ** 4 * 0.200
SCREWS = {"Bosch Rexroth R150201063 16x5": (5, 14800), "Steinmeyer 1416 16x5, 3 circuits": (5, 10100), "Steinmeyer 1416 16x5, 4 circuits": (5, 12900), "HIWIN 16-5C1 (FSZ)": (5, 12356), "MISUMI BSST2005": (5, 6200),
          "MISUMI BSST2010": (10, 10600), "Steinmeyer 1416 20x5, 4 circuits": (5, 15500), "HIWIN 20-5K4 (FSC)": (5, 14612)}


def pin(p, pf):
    bx, bz = p[0], p[2]
    c, s = np.cos(pf), np.sin(pf)
    A = np.stack([bx * c - bz * s, np.full(np.shape(pf), p[1]), bx * s + bz * c + AJC_Z], -1)
    return A, np.stack([-bx * s - bz * c, np.zeros(np.shape(pf)), bx * c - bz * s], -1)


def kin(g, pf):
    A, dA = pin(g["pin"], np.asarray(pf, float))
    w = A - g["S0"]; b = (w * g["d"]).sum(-1)
    sq = np.sqrt(b * b - (w * w).sum(-1) + g["Lr"] ** 2)
    r = g["S0"] + (b - sq)[..., None] * g["d"] - A
    return (r * dA).sum(-1) / (-sq), np.arccos(np.clip(sq / g["Lr"], -1, 1))       # ds/dpf mm/rad, rod angle


def geometry(ref):
    from math import cos, radians, sin
    S0 = np.array(ref["body_centre_mm"], float); d = np.array(ref["axis_down"], float)
    rx, ry = (radians(v) for v in ref["body_tilt_deg"])
    u = np.array([sin(ry) * cos(rx), -sin(rx), cos(ry) * cos(rx)])       # a7's body z axis (Ry Rx); checked against the stored axis_down
    d = -u if np.abs(-u - d).max() < 2e-3 else d / np.linalg.norm(d)
    p = np.array(ref["pin_foot_mm"], float)
    g = dict(S0=S0, d=d, pin=p)
    g["Lr"] = float(np.linalg.norm(S0 + ref["nut_neutral_s_mm"] * d - pin(p, 0.0)[0]))
    return g


def tandem(m, n):
    return dict(m, T_cont=n * m["T_cont"], T_peak=n * m["T_peak"], J_output=n * m["J_output"], km=m["km"] * math.sqrt(n), mass_kg=n * m["mass_kg"])


def rnd(x):
    if isinstance(x, dict): return {a: rnd(b) for a, b in x.items()}
    if isinstance(x, list): return [rnd(v) for v in x]
    if isinstance(x, (bool, str, int, type(None))): return x
    return round(float(x), 4)


def main():
    src = json.loads((PKG / "vendor/dg-004-ankle/out/a7_slider_ro60.json").read_text())["bodies"]
    tr = k.load_trials("1.4")
    out = dict(strides=len(tr["T"]), eta=ETA, options={}, other={})
    for b in "DA":
        t = k.tau_pf(tr, b); pk = np.abs(t).max(1)
        out[f"demand_{b}"] = dict(peak_p95=np.percentile(pk, 95), peak_max=pk.max(), rms=k.pooled_rms(t, tr["T"]), power_max_w=(t * tr["qd_pf"]).max(), speed_max=np.abs(tr["qd_pf"]).max())
    ie = np.abs(tr["tau_ie"]).max(1); out["demand_inversion_A_unverified"] = dict(peak_p95=np.percentile(ie, 95), peak_max=ie.max())
    cases = [("ro60x3", "cubemars-ro60-kv115-lite", 3, src["ro60-kv115-lite|3"]["reference_D"]), ("ro60x4", "cubemars-ro60-kv115-lite", 4, src["ro60-kv115-lite|4"]["reference_A"])]
    for tag, eid, n, ref in cases:
        g = geometry(ref); L = ref["lead_mm"]; jac = lambda q: 2 * math.pi / L * kin(g, q)[0]
        o = dict(kits=n, lead_mm=L, rod_length_mm=g["Lr"], stroke_mm=ref["kin"]["stroke_mm"], rod_angle_deg=ref["kin"]["rod_angle_full_deg"])
        o["ratio_check"] = {a: dict(here=abs(float(jac(np.radians(float(a))))), earlier=v) for a, v in ref["N"].items()}
        assert all(abs(v["here"] - v["earlier"]) < 0.02 * v["earlier"] for v in o["ratio_check"].values()), o["ratio_check"]
        m = tandem(k.motor(eid), n)
        for b in "DA":
            p = k.map_1dof(tr, b, m, jac, ETA, J_SCREW); r = k.rows(p, m)
            np.savez_compressed(PKG / f"data/trials/leg_ankle_{tag}_walk_{b.lower()}.npz", torque=p["torque"].astype(np.float32), speed=p["omega"].astype(np.float32), dt=float(np.mean(tr["T"]) / 100))
            env = np.array([k.rows({x: (v[i:i + 1] if hasattr(v, "ndim") else v) for x, v in p.items()}, m)["envelope"] for i in range(len(tr["T"]))])
            ds_, ang = kin(g, tr["q_pf"]); F = k.tau_pf(tr, b) / (ds_ / 1000); w = p["omega"]
            Fm = k.cubic_mean(F, w, tr["T"]); revs = float((np.abs(w) * (tr["T"] / 100.0)[:, None]).sum(1).mean() / (2 * math.pi))
            sag = dict(m, w_noload=m["w_noload"] * 0.9, w_rated=m["w_rated"] * 0.9); e39 = dict(m, w_noload=m["w_noload"] * 39 / 48, w_rated=m["w_rated"] * 39 / 48)
            o[b] = dict({q: r[q] for q in ("envelope", "recurring_peak", "tail", "thermal", "worst_u")}, share_over=float((env > 1).mean()), strides_over=int((env > 1).sum()), worst_u_at_bus_0p9=k.rows(p, sag)["worst_u"], worst_u_at_39v=k.rows(p, e39)["worst_u"],
                        earlier_worst_u_1p4_1p6=ref[b]["worst_u"], nut_force_p95_n=np.percentile(np.abs(F).max(1), 95), nut_force_max_n=np.abs(F).max(), rod_force_max_n=(np.abs(F) / np.cos(ang)).max(), nut_side_force_max_n=(np.abs(F) * np.tan(ang)).max(),
                        life={nm: dict(cubic_mean_force_n=Fm, required_ca_n=(q := Fm * (STRIDES * revs * L / Ls / 1e6) ** (1 / 3)), u=q / Ca) for nm, (Ls, Ca) in SCREWS.items()})
        o["stand_static_screw_nm"] = 0.30 / (float(np.abs(jac(0.0))) * ETA)
        np.savez_compressed(PKG / f"data/trials/leg_ankle_{tag}_stand.npz", torque=np.array([[o["stand_static_screw_nm"]]]), speed=np.zeros((1, 1)))
        o["nut_force_at_motor_peak_n"] = m["T_peak"] * 2 * math.pi / (L / 1000)
        out["options"][tag] = o
    # one motor instead of a stack, on the four-kit geometry: does any catalogue kit do it at 1.4 m/s? (fit is the earlier goal's: calf circle 85 to 87 mm)
    g4 = geometry(cases[1][3]); trs = {e: k.motor(e) for e in k.catalog_ids() if not e.startswith("parker")}
    for e, m1 in trs.items():
        if not m1["gearless"] or None in (m1["T_cont"], m1["w_rated"], m1["w_noload"], m1["J_output"]) or m1["voltage_v"] != 48: continue
        for n in (1, 2, 3):
            m = tandem(m1, n)
            best = min((k.rows(k.map_1dof(tr, "D", m, lambda q, L=L: 2 * math.pi / L * kin(g4, q)[0], ETA, J_SCREW), m)["worst_u"], L) for L in (4.0, 5.0, 6.0, 8.0, 10.0))
            if best[0] <= 1.15: out["other"][f"{e} x{n}"] = dict(worst_u_D=best[0], lead=best[1], od_mm=m1["od_mm"], length_mm=m1["length_mm"], mass_kg=n * m1["mass_kg"])
    (PKG / "data/derived/leg_ankle.json").write_text(json.dumps(rnd(out), indent=1, sort_keys=True) + "\n")
    print(json.dumps(rnd(out)))


if __name__ == "__main__":
    main()
