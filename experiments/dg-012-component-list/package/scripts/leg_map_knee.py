"""dg-012 leg: the knee at 1.4 m/s only through each option's chain. Writes data/derived/leg_knee.json and data/trials/leg_knee_*.npz.

Run from the repo root: python experiments/dg-012-component-list/package/scripts/leg_map_knee.py
Screw-crank kinematics copied from a4_lever.py (dg-002): ds/dtheta = a |P| sin(theta + theta0 - gamma) / s. `ri85` = record 0014 D6 (reference_D).
eta 0.90 (screw, est.) and the 16 mm screw's inertia as there; stage 0.90 for the AKE90-8 rod (a2_screen's eta_stage). Bases: D = dataset-direct (sizes,
record 0003 and ENVELOPE.md), A = A_filtered. Stand-in rows: stairs 102.6 N m over 40 to 90 deg, sit-to-stand 64.9 N m over 85 to 100 deg, at zero speed.
Life: L10 = (Ca / Fm)^3 x 1e6 rev (ISO 3408-5's standard form), Fm the cubic mean load weighted by revolutions, 5e7 strides (adr-0019).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "vendor/dg-002-knee"))
import kneelib as k  # noqa: E402
k.CATALOG = PKG.parents[2] / "catalog/actuators"

GEO = dict(a=30.0, theta0=125.0, px=10.0, h=200.0)
# the second: a 5 mm lead, so that a stock 16x5 nut serves, with the crank lengthened to 36 mm (the longest a4_lever admitted; its lug keeps 46 mm)
SCREW_CRANKS = {"ri85": (GEO, 4.0), "ri85l5": (dict(a=36.0, theta0=125.0, px=10.0, h=200.0), 5.0)}
LEAD, ETA, ETA_ROD, ROD_N = 4.0, 0.90, 0.90, 2.45     # 2.45, not the record's 2.5: 2.5 runs past the chart's zero-torque speed
J_SCREW = math.pi / 32 * 7850 * 0.016 ** 4 * 0.200
STAIRS, STS, STRIDES = 1.58 * 64.935, 1.00 * 64.935, 5e7
# dynamic / static ratings, N (sources/leg-sources.md): two Steinmeyer 16 mm nuts and stock 20 mm ones
SCREWS = {"Bosch Rexroth R150201063 16x5": (5, 14800, 16100), "Steinmeyer 1416 16x4, 3 circuits": (4, 8900, 11400), "Steinmeyer 1416 16x4, 4 circuits": (4, 11400, 15200), "Steinmeyer 1416 16x5, 4 circuits": (5, 12900, 16000),
          "HIWIN 16-5C1 (FSZ)": (5, 12356, 26576), "MISUMI BSST2005": (5, 6200, 14700), "Steinmeyer 1416 20x5, 4 circuits": (5, 15500, 22300), "HIWIN 20-5K4 (FSC)": (5, 14612, 35696)}


def ds(theta, a, theta0, px, h):
    a, P = a / 1000, np.array([px, -h]) / 1000
    t0, gam, d = math.radians(theta0), math.atan2(P[1], P[0]), float(np.hypot(*P))
    b = np.asarray(theta, float) + t0
    return a * d * np.sin(b - gam) / np.hypot(a * np.cos(b) - P[0], a * np.sin(b) - P[1])


def life(F, w, T, rated):
    Fm = k.cubic_mean(F, w, T)
    revs = float((np.abs(w) * (T / 100.0)[:, None]).sum(1).mean() / (2 * math.pi))
    need = Fm * (STRIDES * revs / 1e6) ** (1 / 3)
    return dict(cubic_mean_force_n=Fm, revs_per_stride=revs, required_ca_n=need, u=need / rated)


def rnd(x):
    if isinstance(x, dict): return {a: rnd(b) for a, b in x.items()}
    if isinstance(x, list): return [rnd(v) for v in x]
    if isinstance(x, (bool, str, int, type(None))): return x
    return round(float(x), 4)


def main():
    tr = k.load_trials("1.4")
    out = dict(strides=len(tr["T"]), eta=ETA)
    for b, key in (("D", "tau_d"), ("A", "tau_a")):
        pk = np.abs(tr[key]).max(1)
        out[f"demand_{b}"] = dict(peak_p95=np.percentile(pk, 95), peak_max=pk.max(), rms=k.pooled_rms(tr[key], tr["T"]), speed_max=np.abs(tr["qd"]).max(), flexion_max_deg=np.degrees(tr["q"]).max())
    m = k.motor("cubemars-ri85-ph-kv85-welded")
    out["options"] = {}

    def save(tag, port):
        np.savez_compressed(PKG / f"data/trials/leg_knee_{tag}.npz", torque=port["torque"].astype(np.float32), speed=port["omega"].astype(np.float32), dt=float(np.mean(tr["T"]) / 100))

    def rows_file(name, vals):
        np.savez_compressed(PKG / f"data/trials/leg_knee_{name}.npz", torque=np.array(vals, float)[:, None], speed=np.zeros((len(vals), 1)))

    for tag, (geo, lead) in SCREW_CRANKS.items():
        jac = lambda q: 2 * math.pi / (lead / 1000) * ds(q, **geo)
        N = lambda lo, hi: float(np.abs(jac(np.radians(np.arange(lo, hi + 1)))).min())
        o = dict(geometry=geo, lead_mm=lead, ratio_min_max_walk=[N(0, 78), float(np.abs(jac(np.radians(np.arange(0, 142)))).max())],
                 stroke_mm=float(np.ptp([np.hypot(geo["a"] * np.cos(x) - geo["px"], geo["a"] * np.sin(x) + geo["h"]) for x in np.radians(np.arange(0, 142)) + math.radians(geo["theta0"])])))
        for b in "DA":
            p = k.map_to_port(tr, b, m, jac, ETA, J_SCREW); save(f"{tag}_walk_{b.lower()}", p)
            r = k.rows(p, m); sag = dict(m, w_noload=m["w_noload"] * 0.9, w_rated=m["w_rated"] * 0.9); e39 = dict(m, w_noload=m["w_noload"] * 39 / 48, w_rated=m["w_rated"] * 39 / 48)
            F = tr["tau_a" if b == "A" else "tau_d"] / ds(tr["q"], **geo)
            env = np.array([k.rows({x: (v[i:i + 1] if hasattr(v, "ndim") else v) for x, v in p.items()}, m)["envelope"] for i in range(len(tr["T"]))])
            o[b] = dict({q: r[q] for q in ("envelope", "recurring_peak", "tail", "thermal", "worst_u")}, share_over=float((env > 1).mean()), strides_over=int((env > 1).sum()),
                        worst_u_at_bus_0p9=k.rows(p, sag)["worst_u"], worst_u_at_39v=k.rows(p, e39)["worst_u"], speed_share=np.abs(p["omega"]).max() / m["w_noload"],
                        nut_force_p95_n=np.percentile(np.abs(F).max(1), 95), nut_force_max_n=np.abs(F).max(),
                        life={nm: life(F, 2 * math.pi / (L / 1000) * ds(tr["q"], **geo) * tr["qd"], tr["T"], Ca) for nm, (L, Ca, _) in SCREWS.items() if L == lead})
        for nm, tq, lo, hi in (("stairs", STAIRS, 40, 90), ("sit_to_stand", STS, 85, 100)):
            o[nm] = dict(joint_nm=tq, screw_nm=tq / (N(lo, hi) * ETA), nut_force_n=tq / np.abs(ds(np.radians(np.arange(lo, hi + 1)), **geo)).min())
        rows_file(f"{tag}_stairs", [o["stairs"]["screw_nm"]]); rows_file(f"{tag}_sts", [o["sit_to_stand"]["screw_nm"]])
        o["nut_force_at_motor_peak_n"] = m["T_peak"] * 2 * math.pi / (lead / 1000)
        o["joint_torque_at_motor_peak_nm"] = m["T_peak"] * float(np.abs(jac(np.radians(np.arange(0, 141)))).max())
        out["options"][tag] = o
    # the AKE90-8 with a rod: constant ROD_N at 0.90, no ratio change with angle; two-point line here, the chart row from the vendored hip reader
    m2 = k.motor("cubemars-ake90-8-kv35"); o = {}
    from leg_hiplib import catalog, rows as hrows
    U = catalog.load("cubemars-ake90-8-kv35", 48, "chart")
    for b in "DA":
        best = min(((k.rows(k.map_to_port(tr, b, m2, float(n), ETA_ROD), m2)["worst_u"], float(n)) for n in np.arange(1.5, 5, 0.05)))
        p = k.map_to_port(tr, b, m2, ROD_N, ETA_ROD); save(f"ake90_walk_{b.lower()}", p); r = k.rows(p, m2)
        c = hrows.unit_rows(U, p["torque"], p["omega"], tr["T"] / 100)
        o[b] = dict({q: r[q] for q in ("envelope", "recurring_peak", "tail", "thermal", "worst_u")}, chart_envelope=c["u_envelope"], chart_share_over=c["envelope_trials_outside_fraction"], best_worst_u=best[0], best_ratio=best[1])
        cb = min((c["u_envelope"], n, c["envelope_trials_outside_fraction"]) for n in np.round(np.arange(1.6, 2.6, 0.05), 2)
                 for p in [k.map_to_port(tr, b, m2, float(n), ETA_ROD)] for c in [hrows.unit_rows(U, p["torque"], p["omega"], tr["T"] / 100)])
        o[b].update(chart_best_envelope=cb[0], chart_best_ratio=cb[1], chart_best_share_over=cb[2])
    rows_file("ake90_stairs", [STAIRS / (ROD_N * ETA_ROD)]); rows_file("ake90_sts", [STS / (ROD_N * ETA_ROD)])
    o["stairs_u"] = 1.5 * STAIRS / (ROD_N * ETA_ROD) / m2["T_cont"]
    out["options"]["ake90_rod"] = o
    jac = lambda q, L: 2 * math.pi / (L / 1000) * ds(q, **GEO)
    n4090 = float(np.abs(jac(np.radians(np.arange(40, 91)), LEAD)).min())
    # is another catalogue kit clearly better at 1.4 m/s? the same crank, leads 4 and 5
    out["other_kits_worst_u_D"] = {}
    # and with stairs and sit-to-stand in the thermal row (adr-0009 D5(a): every case is continuous), at either crank; no torque or outline is dropped here
    n85 = {}
    def ratio_min(geo, lead, lo, hi): return n85.setdefault((geo["a"], lead, lo), 2 * math.pi / (lead / 1000) * float(np.abs(ds(np.radians(np.arange(lo, hi + 1)), **geo)).min()))
    room = json.loads((PKG / "vendor/dg-002-knee/out/a4_lever.json").read_text())["motors"]
    full = {}
    for e in k.catalog_ids():
        try: mm = k.motor(e)
        except ValueError: continue
        if not mm["gearless"] or None in (mm["T_cont"], mm["w_rated"], mm["w_noload"], mm["J_output"]) or mm["voltage_v"] != 48 : continue
        best = min((max(k.rows(k.map_to_port(tr, "D", mm, lambda q, L=L: jac(q, L), ETA, J_SCREW), mm)["worst_u"], 1.5 * STAIRS / (n4090 * LEAD / L * ETA) / mm["T_peak"]), L) for L in (4.0, 5.0, 6.0, 8.0, 10.0))
        for units in (1, 2):         # one kit, or two of the same kit on the screw's shaft sharing the torque equally (both rotors accelerate)
            mu = dict(mm, T_cont=units * mm["T_cont"], T_peak=units * mm["T_peak"], J_output=units * mm["J_output"], J_rotor=units * mm["J_rotor"])
            r2 = []
            for geo, _ in SCREW_CRANKS.values():
                for L in (4.0, 5.0, 6.0, 8.0, 10.0):
                    w = k.rows(k.map_to_port(tr, "D", mu, lambda q: 2 * math.pi / (L / 1000) * ds(q, **geo), ETA, J_SCREW), mu)
                    st, ss = STAIRS / (ratio_min(geo, L, 40, 90) * ETA), STS / (ratio_min(geo, L, 85, 100) * ETA)
                    q = dict(walk=w["worst_u"], stairs_peak=1.5 * st / mu["T_peak"], stairs_thermal=1.25 * st / mu["T_cont"], sit_to_stand_thermal=1.25 * ss / mu["T_cont"])
                    r2.append((max(q.values()), geo["a"], L, q))
            w = min(r2, key=lambda x: x[0]); a4 = room.get(e, {}) if units == 1 else {}
            full[e + (" x2" if units == 2 else "")] = dict(units=units, worst_u=w[0], crank_mm=w[1], lead_mm=w[2], rows=w[3], od_mm=mm["od_mm"], length_mm=units * mm["length_mm"], mass_kg=units * mm["mass_kg"], t_cont=mm["T_cont"], t_peak=mm["T_peak"],
                       housed_mm=a4.get("housed_mm"), best_housed_margin_mm=a4.get("best_housed_margin_mm"), needs_margin_mm=5.0)
        if best[0] < 1.3: out["other_kits_worst_u_D"][e] = dict(worst_u_with_stairs=best[0], lead=best[1], mass_kg=mm["mass_kg"], od_mm=mm["od_mm"], length_mm=mm["length_mm"])
    ok = sorted((e for e in full if full[e]["worst_u"] <= 1), key=lambda e: full[e]["od_mm"]); near = sorted((e for e in full if full[e]["units"] == 1), key=lambda e: full[e]["worst_u"])
    out["larger_motor_screen"] = dict(rule="48 V frameless kits of the catalog, dataset-basis walk rows, stairs as recurring peak, stairs and sit-to-stand in the thermal row at their peaks; cranks 30 and 36 mm, leads 4 to 10 mm; "
        "room = dg-002's a4_lever.json, the housed motor's best clearance to the thigh's inner outline, which needs 5 mm for the shell", closes_all_rows_one_kit=[e for e in ok if full[e]["units"] == 1], closes_all_rows_two_kits=[e for e in ok if full[e]["units"] == 2], nearest_single_kits=near[:3], kits=full)
    (PKG / "data/derived/leg_knee.json").write_text(json.dumps(rnd(out), indent=1, sort_keys=True) + "\n")
    for e in near[:3] + ok: print(e, rnd(full[e]))
    print("closes all rows:", ok)


if __name__ == "__main__":
    main()
