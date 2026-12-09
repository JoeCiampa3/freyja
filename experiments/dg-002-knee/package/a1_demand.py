"""dg-002-knee A1: the knee's walking demand at the joint, on both bases, from the stride-limb trials. Writes out/a1_demand.json.

Run: python experiments/dg-002-knee/package/a1_demand.py
Statistics are adr-0009 D3's (per-trial peak with its 95th percentile and maximum; pooled time-weighted RMS), here at the joint before any map,
so they describe the demand and are not a row of D4. Extension moment = -tau (torque is positive toward flexion).
"""
from __future__ import annotations

import json

import numpy as np

import kneelib as k

OUT = k.HERE / "out"
BANDS = [(-5, 10), (10, 20), (20, 45), (45, 70), (70, 142)]  # degrees of flexion
# An independent measurement (sources.md): Lerner et al. 2013, peak knee extension moment in level walking, mean of 10 adults, N m/kg by speed.
LERNER = {0.75: 0.32, 1.25: 0.57, 1.50: 0.77}


def stats(tr: dict, basis: str) -> dict:
    tau, q, qd, T = tr["tau_a" if basis == "A" else "tau_d"], np.degrees(tr["q"]), tr["qd"], tr["T"]
    ext, flx = np.maximum(-tau, 0.0), np.maximum(tau, 0.0)
    i_ext = ext.argmax(axis=1)
    rowsel = np.arange(len(T))
    p = tau * qd
    out = {
        "extension_peak_p95_max": k.p95_max(ext.max(axis=1)),
        "extension_peak_mean_p50": [float(ext.max(axis=1).mean()), float(np.median(ext.max(axis=1)))],
        "extension_peak_subject_mean": float(np.mean([ext.max(axis=1)[tr["subject"] == sb].mean() for sb in sorted(set(tr["subject"]))])),
        "flexion_moment_peak_p95_max": k.p95_max(flx.max(axis=1)),
        "abs_peak_p95_max": k.p95_max(k.trial_peaks(tau)),
        "rms": k.pooled_rms(tau, T),
        "angle_at_extension_peak_deg_p5_p50_p95": [float(v) for v in np.percentile(q[rowsel, i_ext], [5, 50, 95])],
        "speed_at_extension_peak_abs_p50_p95": [float(v) for v in np.percentile(np.abs(qd[rowsel, i_ext]), [50, 95])],
        "positive_power_w_p95_max": k.p95_max(np.maximum(p, 0).max(axis=1)),
        "negative_power_w_p95_max": k.p95_max(np.maximum(-p, 0).max(axis=1)),
        "mean_abs_power_w": float(np.mean(np.abs(p))),
        "by_side_extension_p95_max": {s: k.p95_max(ext[tr["side"] == s].max(axis=1)) for s in ("right", "left")},
        "by_band": {},
    }
    for lo, hi in BANDS:
        m = (q >= lo) & (q < hi)
        if m.any():
            out["by_band"][f"{lo}..{hi}"] = {"share_of_time": float(m.mean()), "extension_max_p95_of_samples": float(np.percentile(ext[m], 95)),
                                             "extension_max": float(ext[m].max()), "flexion_moment_max": float(flx[m].max()),
                                             "speed_abs_p95": float(np.percentile(np.abs(qd[m]), 95)), "speed_abs_max": float(np.abs(qd[m]).max())}
    return out


def main() -> None:
    res = {"schema": "dg-002-knee-a1/1", "speeds": {}}
    for sp in ("0.5", "1.4", "1.6"):
        tr = k.load_trials(sp)
        q, qd = np.degrees(tr["q"]), tr["qd"]
        res["speeds"][sp] = {
            "stride_limbs": int(len(tr["T"])), "subjects": int(len(set(tr["subject"]))), "mean_stride_s": float(tr["T"].mean()),
            "flexion_deg_min_p95max_max": [float(q.min()), float(np.percentile(q.max(axis=1), 95)), float(q.max())],
            "speed_peak_p95_max": k.p95_max(k.trial_peaks(qd)),
            "accel_peak_p95_max": k.p95_max(k.trial_peaks(k.ddt(qd, tr["T"]))),
            "A": stats(tr, "A"), "D": stats(tr, "D")}
        s = res["speeds"][sp]
        s["A_over_D_extension_p95"] = s["A"]["extension_peak_p95_max"][0] / s["D"]["extension_peak_p95_max"][0]
        # the tail: how many trials carry basis A's excess above basis D's maximum, and from how many subjects
        extA = np.maximum(-tr["tau_a"], 0).max(axis=1)
        over = extA > s["D"]["extension_peak_p95_max"][1]
        s["A_trials_above_D_max"] = {"count": int(over.sum()), "share": float(over.mean()), "subjects": sorted(set(tr["subject"][over]))}
        top = np.argsort(extA)[-5:][::-1]
        s["A_top5_extension"] = [{"nm": float(extA[i]), "subject": str(tr["subject"][i]), "side": str(tr["side"][i])} for i in top]
    lit = LERNER[1.25] + (LERNER[1.50] - LERNER[1.25]) * (1.4 - 1.25) / 0.25      # linear between the two cited speeds
    s14 = res["speeds"]["1.4"]
    mass = float(k.load_trials("1.4")["mass"])
    res["independent_check_1p4"] = {"literature_nm_per_kg": lit, "literature_nm_at_freyja_mass": lit * mass,
                                    "A_subject_mean_nm": s14["A"]["extension_peak_subject_mean"], "D_subject_mean_nm": s14["D"]["extension_peak_subject_mean"]}
    c = res["independent_check_1p4"]
    c["A_over_literature"], c["D_over_literature"] = c["A_subject_mean_nm"] / c["literature_nm_at_freyja_mass"], c["D_subject_mean_nm"] / c["literature_nm_at_freyja_mass"]
    OUT.mkdir(exist_ok=True)
    (OUT / "a1_demand.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for sp, s in res["speeds"].items():
        print(f"{sp} m/s: {s['stride_limbs']} stride-limbs, {s['subjects']} subjects, flexion {s['flexion_deg_min_p95max_max'][0]:.1f}.."
              f"{s['flexion_deg_min_p95max_max'][2]:.1f} deg, speed p95/max {s['speed_peak_p95_max'][0]:.2f}/{s['speed_peak_p95_max'][1]:.2f} rad/s, "
              f"accel p95/max {s['accel_peak_p95_max'][0]:.0f}/{s['accel_peak_p95_max'][1]:.0f} rad/s2")
        for b in ("A", "D"):
            t = s[b]
            print(f"   {b}: ext p95/max {t['extension_peak_p95_max'][0]:.1f}/{t['extension_peak_p95_max'][1]:.1f}  flex-moment "
                  f"{t['flexion_moment_peak_p95_max'][0]:.1f}/{t['flexion_moment_peak_p95_max'][1]:.1f}  rms {t['rms']:.1f}  angle at ext peak "
                  f"p5/p50/p95 {t['angle_at_extension_peak_deg_p5_p50_p95'][0]:.0f}/{t['angle_at_extension_peak_deg_p5_p50_p95'][1]:.0f}/"
                  f"{t['angle_at_extension_peak_deg_p5_p50_p95'][2]:.0f} deg  P+ {t['positive_power_w_p95_max'][0]:.0f}/"
                  f"{t['positive_power_w_p95_max'][1]:.0f} W  P- {t['negative_power_w_p95_max'][0]:.0f}/{t['negative_power_w_p95_max'][1]:.0f} W")
        print(f"   A/D ext p95 ratio {s['A_over_D_extension_p95']:.2f}; A trials above D's max: {s['A_trials_above_D_max']['count']} "
              f"({100 * s['A_trials_above_D_max']['share']:.1f} %), subjects {len(s['A_trials_above_D_max']['subjects'])}; top5 A "
              + ", ".join(f"{r['nm']:.0f} {r['subject']}{r['side'][0]}" for r in s["A_top5_extension"]))
        print(f"   extension peak mean/median: A {s['A']['extension_peak_mean_p50'][0]:.1f}/{s['A']['extension_peak_mean_p50'][1]:.1f}  "
              f"D {s['D']['extension_peak_mean_p50'][0]:.1f}/{s['D']['extension_peak_mean_p50'][1]:.1f}; mean of subject means: A "
              f"{s['A']['extension_peak_subject_mean']:.1f}  D {s['D']['extension_peak_subject_mean']:.1f}")
        for band, v in s["A"]["by_band"].items():
            d = s["D"]["by_band"][band]
            print(f"      {band:>8} deg: time {100 * v['share_of_time']:4.1f} %  ext max A {v['extension_max']:6.1f} D {d['extension_max']:6.1f}  "
                  f"flex-moment max A {v['flexion_moment_max']:5.1f} D {d['flexion_moment_max']:5.1f}  |speed| p95/max {v['speed_abs_p95']:.2f}/"
                  f"{v['speed_abs_max']:.2f}")

    c = res["independent_check_1p4"]
    print(f"independent check at 1.4 m/s: literature mean {c['literature_nm_per_kg']:.2f} N m/kg = {c['literature_nm_at_freyja_mass']:.1f} N m at Freyja's mass; "
          f"mean of subject means here: A {c['A_subject_mean_nm']:.1f} ({c['A_over_literature']:.2f} x), D {c['D_subject_mean_nm']:.1f} ({c['D_over_literature']:.2f} x)")


if __name__ == "__main__":
    main()
