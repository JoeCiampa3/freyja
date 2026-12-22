"""dg-012 leg: the hip at 1.4 m/s only (record 0050) through record 0010's turned chain, on the vendor chart and the two-point line, both torque bases.

Run from the repo root: python experiments/dg-012-component-list/package/scripts/leg_map_hip.py
Writes data/derived/leg_hip.json (margins the shortlists cite: the chart is not in margins.py) and data/trials/leg_hip_*.npz (unit-output torque and
speed, efficiency and rotor inertia already in, total over the units on the shaft).

Ratio rule, fixed before the rows were read: record 0010's own caution, the largest ratio that keeps the fastest 1.4 m/s sample at or below 0.90 of the
unit's zero-torque speed on the chart (hiplib.SPEED_MARGIN), rounded down to 0.05. The record's old ratios (set by the 1.6 m/s samples) are kept beside it.
Units ganged on one axis share equally. Envelope u = worst sample of 1.5 x torque against the boundary capped at T_rep = T_cont.
"""
import json
from dataclasses import replace

import numpy as np

from leg_hiplib import AK10V3, AKE90, BASES, ETA, PKG, SPEED_MARGIN, catalog, port, score, turned, walk

PHI = -27.0
RECORD_N = {1: 2.45, 2: 3.3314}
KEEP = ("u", "u_envelope", "u_recurring_peak", "u_tail_peak", "u_tail_boundary", "u_thermal", "share_over", "strides_over", "strides", "subjects_over",
        "second_worst", "p95_of_strides", "peak_p95", "peak_max", "rms", "speed_share")
DT = 1.1 / 100          # only so margins.py sees a time step; inertia is already in the torque


def rnd(x):
    if isinstance(x, dict): return {k: rnd(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [rnd(v) for v in x]
    if isinstance(x, (bool, str, int, type(None))): return x
    return round(float(x), 4)


def full(units, T, k, n, eta=ETA):
    """boundary -> basis -> rows, plus the worst of the two bases on the chart."""
    out = {bd: {b: {q: s[q] for q in KEEP} for b in BASES for s in [score(u, T[b], k, n, eta)]} for bd, u in units.items()}
    out["worst_of_bases"] = {bd: {q: max(out[bd][b][q] for b in BASES) for q in ("u", "u_envelope", "u_recurring_peak", "u_tail_boundary", "u_thermal", "strides_over", "share_over")} for bd in units}
    return out


def pick(u, T, k, margin=SPEED_MARGIN):
    return float(np.floor(20 * margin * u.w_free / np.abs(T["a_filtered"][0].qd[:, :, k]).max()) / 20)


def window(u, T, k, hi=9.0, eta=ETA):
    ns = np.round(np.arange(1.0, hi, 0.05), 2)
    ok = [float(n) for n in ns if all(score(u, T[b], k, n, eta)["u"] <= 1 for b in BASES)]
    return [min(ok), max(ok)] if ok else None


def save(name, T, k, n, unit, eta=ETA):
    for b, tag in (("dataset_direct_fe", "d"), ("a_filtered", "a"))[:1 if k == 2 else 2]:      # rotation torque is the same in both bases
        t, w = port(T[b][0], k, n, unit, eta)
        np.savez_compressed(PKG / f"data/trials/leg_{name}_walk_{tag}.npz", torque=t.astype(np.float32), speed=w.astype(np.float32), dt=DT)
    for c in T["a_filtered"][1:]:
        t, w = port(c, k, n, unit, eta)
        np.savez_compressed(PKG / f"data/trials/leg_{name}_{c.name}.npz", torque=t.astype(np.float32), speed=w.astype(np.float32))


def main():
    U = {b: catalog.load(AKE90, 48, b) for b in ("chart", "two_point")}
    U2 = {b: catalog.gang(u, 2) for b, u in U.items()}
    Y = {b: catalog.load(AK10V3, 48, b) for b in ("chart", "two_point")}
    T, T15 = {b: turned(b, PHI) for b in BASES}, {b: turned(b, 15.0) for b in BASES}
    out = dict(phi_deg=PHI, eta=ETA, speed_margin=SPEED_MARGIN, chart_zero_torque_rpm=U["chart"].w_free * 30 / np.pi, bases=list(BASES),
               strides=int(len(T["a_filtered"][0].dt)), governing_basis="dataset_direct_fe (sim/runs/ENVELOPE.md); the shortlist envelope row is the worse of the two")
    # demand about the mechanism's axes
    out["demand"] = {f"axis{k+1}": {b: dict(peak_p95=np.percentile(np.abs(T[b][0].tau[:, :, k]).max(1), 95), peak_max=np.abs(T[b][0].tau[:, :, k]).max(),
                     rms=np.sqrt((T[b][0].tau[:, :, k] ** 2).mean()), speed_max=np.abs(T[b][0].qd[:, :, k]).max()) for b in BASES} for k in range(3)}
    for k in (0, 1):
        a, n = f"axis{k+1}", pick(U["chart"], T, k)
        o = dict(n=n, design=full(U, T, k, n), window_chart=window(U["chart"], T, k), window_two_point=window(U["two_point"], T, k),
                 record_ratio=dict(n=RECORD_N[k + 1], **full(U, T, k, RECORD_N[k + 1])))
        sag = replace(U["chart"], curve=(U["chart"].curve[0], tuple(0.9 * w for w in U["chart"].curve[1])), w_noload=0.9 * U["chart"].w_noload)
        s39 = replace(U["chart"], curve=(U["chart"].curve[0], tuple(39 / 48 * w for w in U["chart"].curve[1])), w_noload=39 / 48 * U["chart"].w_noload)
        o["sensitivity_chart_worst_basis"] = {"cable efficiency 0.90": max(score(U["chart"], T[b], k, n, 0.90)["u"] for b in BASES),
            "bus at 43.2 V, speeds x 0.90": max(score(sag, T[b], k, n)["u"] for b in BASES),
            "bus at 39 V (13S empty), speeds x 0.81": max(score(s39, T[b], k, n)["u"] for b in BASES),
            "rotor inertia doubled": max(score(replace(U["chart"], inertia=2 * U["chart"].inertia), T[b], k, n)["u"] for b in BASES)}
        o["window_at_39V"] = window(s39, T, k)
        o["window_at_43V"] = window(sag, T, k)
        # held-out subjects: the ratio rule applied without one subject, that subject judged with it
        sub = np.array(T["a_filtered"][0].info["subject"]); held = {}
        for s in sorted(set(sub)):
            wmax = np.abs(T["a_filtered"][0].qd[sub != s][:, :, k]).max()
            ns = float(np.floor(20 * SPEED_MARGIN * U["chart"].w_free / wmax) / 20)
            uu = 0.0
            for b in BASES:
                c = T[b][0]; i = sub == s
                cc = replace(c, q=c.q[i], qd=c.qd[i], qdd=c.qdd[i], tau=c.tau[i], dt=c.dt[i], info=dict(c.info, subject=list(sub[i])))
                uu = max(uu, score(U["chart"], [cc], k, ns)["u_envelope"])
            held[s] = uu
        o["leave_one_subject_out"] = dict(rule="the ratio set without one subject, that subject scored at it: chart, both torque bases, envelope row at 48 V; 1e6 = a sample past the chart's top speed",
                                          folds=len(held), folds_that_fail=sum(v > 1 for v in held.values()), failing_subjects=[s for s, v in held.items() if v > 1], worst_u=max(held.values()),
                                          worst_u_of_the_folds_that_pass=max(v for v in held.values() if v <= 1))
        o["held_out_envelope"] = dict(max=max(held.values()), folds_over_1=sum(v > 1 for v in held.values()), folds=len(held))
        out[a] = o
        save(f"hip_{a}", T, k, n, U["chart"])
        # three-unit fallback at +15 deg: two units on axis 1, one on axis 2
        g = U2 if k == 0 else U
        n3 = pick(g["chart"], T15, k)
        out[a]["fallback_2plus1_turn15"] = dict(n=n3, units=2 if k == 0 else 1, **full(g, T15, k, n3), window_chart=window(g["chart"], T15, k))
        save(f"hip_{a}_t15", T15, k, n3, g["chart"])
    # what turn does at 1.4 m/s: worst of the bases at the margin ratio, chart
    scan = {}
    for phi in (-30, -27, -25, -20, -15, -10, -5, 0):
        TT = {b: turned(b, float(phi)) for b in BASES}
        scan[str(phi)] = {f"axis{k+1}": dict(n=pick(U["chart"], TT, k), **{b: score(U["chart"], TT[b], k, pick(U["chart"], TT, k))["u"] for b in BASES}) for k in (0, 1)}
    out["turn_scan_chart"] = scan
    # the rotation axis: a ratio stage per candidate. AKE90-8 at the ratios its stage can be bought or made at, AK10-9 V3 at its best
    rot = {"direct AKE90-8": (U, 1.0, 1.0), "ake90 cable 3.0": (U, 3.0, ETA), "ake90 PLE080 4:1": (U, 4.0, 0.97), "ake90 PLE080 3:1": (U, 3.0, 0.97), "ake90 spur 2:1": (U, 2.0, 0.97), "ak10-9 V3 cable 6.0": (Y, 6.0, ETA),
           "ak10-9 V3 PLE080 5:1": (Y, 5.0, 0.97), "ak10-9 V3 PLE080 7:1": (Y, 7.0, 0.97)}
    out["rotation"] = {k: dict(n=n, eta=e, **full(us, T, 2, n, e)) for k, (us, n, e) in rot.items()}
    out["rotation"]["window_ake90_chart"], out["rotation"]["window_ak10_chart"], out["rotation"]["window_ak10_two_point"] = window(U["chart"], T, 2), window(Y["chart"], T, 2), window(Y["two_point"], T, 2)
    for nm, key in (("hip_rot_cable3", "ake90 cable 3.0"), ("hip_rot_ple4", "ake90 PLE080 4:1"), ("hip_rot_ak10", "ak10-9 V3 cable 6.0")):
        us, n, e = rot[key]; save(nm, T, 2, n, us["chart"], e)
    # adr-0009 D4: the boundary at the minimum bus voltage is not known (0028), so the envelope row is run again at 43.2 V and 39 V on the chart
    slow = lambda us, v: replace(us["chart"], curve=(us["chart"].curve[0], tuple(v / 48 * w for w in us["chart"].curve[1])), w_noload=v / 48 * us["chart"].w_noload)
    menu = {"hip1.ake90-cable": (U, T, 0, out["axis1"]["n"], ETA), "hip1.2xake90-cable": (U2, T15, 0, out["axis1"]["fallback_2plus1_turn15"]["n"], ETA),
            "hip2.ake90-cable": (U, T, 1, out["axis2"]["n"], ETA), "hip2.ake90-cable-turn15": (U, T15, 1, out["axis2"]["fallback_2plus1_turn15"]["n"], ETA),
            "hiprot.ake90-cable3": (U, T, 2, 3.0, ETA), "hiprot.ake90-ple080": (U, T, 2, 4.0, 0.97), "hiprot.ak10v3-cable6": (Y, T, 2, 6.0, ETA)}
    out["voltage_sensitivity"] = {oid: dict({f"u_{str(v).replace('.', 'p')}v": min(9999.0, max(score(slow(us, v), TT[b], k, n, e)["u_envelope"] for b in BASES)) for v in (48, 43.2, 39)},
                                            rule="every speed on the vendor chart x V/48 at constant torque; worse of the two torque bases; 9999 = a sample past the chart's top speed") for oid, (us, TT, k, n, e) in menu.items()}
    (PKG / "data/derived/leg_hip.json").write_text(json.dumps(rnd(out), indent=1, sort_keys=True) + "\n")
    for a in ("axis1", "axis2"):
        o = out[a]
        print(a, "n", o["n"], "design", o["design"]["worst_of_bases"], "\n  D", rnd({q: o["design"]["chart"][BASES[0]][q] for q in ("u_envelope", "u_recurring_peak", "u_thermal")}), "windows", o["window_chart"], o["window_two_point"], o["window_at_43V"], o["window_at_39V"],
              "\n  record", o["record_ratio"]["worst_of_bases"]["chart"], rnd({b: o["record_ratio"]["chart"][b]["u_envelope"] for b in BASES}), "\n  sens", rnd(o["sensitivity_chart_worst_basis"]), rnd(o["held_out_envelope"]), "\n  t15", rnd(o["fallback_2plus1_turn15"]["worst_of_bases"]), o["fallback_2plus1_turn15"]["n"])
    print(json.dumps(rnd(scan))); print({k: rnd(v["worst_of_bases"]) if isinstance(v, dict) else v for k, v in out["rotation"].items()}); print(rnd(out["demand"]))


if __name__ == "__main__":
    main()
