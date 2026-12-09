"""dg-004-ankle A1: the ankle's walking demand at the joint, both hinges, from the stride-limb trials. Writes out/a1_demand.json.

Run: python experiments/dg-004-ankle/package/a1_demand.py
Statistics are adr-0009 D3's (per-trial peak with its 95th percentile and maximum; pooled time-weighted RMS), here at the joint before any map,
so they describe the demand and are not a row of D4. Each speed is reported with both limbs pooled and per side; 0.5 m/s is the acceptance
speed and is flagged not for sizing (sim/runs/ENVELOPE.md).

Signs (the model's): pf torque positive toward dorsiflexion, so the plantarflexion moment is -tau and push-off is negative; ie positive toward
inversion. Plantar-dorsiflexion has bases A (A_filtered) and D (dataset-direct); inversion-eversion has A only, marked unverified in
ENVELOPE.md, so its numbers here are the bracket's starting point, not a sizing value.

Quantities that are not plain peaks:
    drive_power_1p5     per stride, the largest |1.5 tau| |omega| over the samples where tau omega > 0: the mechanical power the envelope row
                        (factor 1.5 on torque) asks of the drive at the joint, before any map
    work_pos / work_neg per stride, the integral of max(P, 0) dt and of max(-P, 0) dt, J (P = tau qd)
    ie ratio at pf peak |tau_ie| / |tau_pf| at the instant of the stride-limb's plantarflexion peak on A (the same method's samples). If both
                        moments came from one vertical force, the ratio is the lateral over the anterior offset of that force from the ankle;
                        the offsets themselves are not computable without the force, so only the ratio is reported
    heat split          the pooled mean square of pf torque split into its stance and swing sample contributions (stance flag of the export)
    concentration       the top 5 % of stride-limbs by pf peak on D at 1.6 m/s (and on A): how many subjects and the top subject's share
"""
from __future__ import annotations

import json
import math

import numpy as np

import anklelib as al

OUT = al.HERE / "out"
SPEEDS = ("0.5", "1.4", "1.6")
KEYS = ("q_pf", "qd_pf", "tau_pf_a", "tau_pf_d", "q_ie", "qd_ie", "tau_ie", "q_knee", "stance", "T", "subject", "side")


def pct(x, ps) -> list:
    return [float(v) for v in np.percentile(np.asarray(x, float), ps)]


def subset(tr: dict, mask) -> dict:
    out = {k: tr[k][mask] for k in KEYS}
    out["speed"], out["mass"] = tr["speed"], tr["mass"]
    return out


def work(p, T):
    dt = (np.asarray(T, float) / p.shape[-1])[:, None]
    return (np.maximum(p, 0.0) * dt).sum(axis=1), (np.maximum(-p, 0.0) * dt).sum(axis=1)


def pf_stats(tr: dict, basis: str) -> dict:
    tau, q, qd, T = al.tau_pf(tr, basis), np.degrees(tr["q_pf"]), tr["qd_pf"], tr["T"]
    pfm, dfm = np.maximum(-tau, 0.0), np.maximum(tau, 0.0)
    pk, dk = pfm.max(axis=1), dfm.max(axis=1)
    i = pfm.argmax(axis=1)
    r = np.arange(len(T))
    p = tau * qd
    wp, wn = work(p, T)
    drive = np.where(p > 0, 1.5 * np.abs(tau) * np.abs(qd), 0.0).max(axis=1)
    st = tr["stance"] > 0.5
    wts = np.repeat((np.asarray(T, float) / tau.shape[-1])[:, None], tau.shape[-1], axis=1)
    ms_st, ms_sw = (tau ** 2 * wts * st).sum() / wts.sum(), (tau ** 2 * wts * ~st).sum() / wts.sum()
    return {
        "plantarflexion_peak_p95_max": al.p95_max(pk),
        "plantarflexion_peak_mean": float(pk.mean()),
        "dorsiflexion_peak_p95_max": al.p95_max(dk),
        "abs_peak_p95_max": al.p95_max(al.trial_peaks(tau)),
        "abs_peak_is_plantarflexion_fraction": float((pk >= dk).mean()),
        "angle_at_pf_peak_deg_p5_p50_p95": pct(q[r, i], [5, 50, 95]),
        "speed_at_pf_peak_rad_s_p5_p50_p95": pct(qd[r, i], [5, 50, 95]),
        "rms": al.pooled_rms(tau, T),
        "positive_power_w_p95_max": al.p95_max(np.maximum(p, 0).max(axis=1)),
        "negative_power_w_p95_max": al.p95_max(np.maximum(-p, 0).max(axis=1)),
        "work_pos_j_mean": float(wp.mean()), "work_neg_j_mean": float(wn.mean()),
        "drive_power_1p5_w_p95_max": al.p95_max(drive),
        "heat": {"rms": math.sqrt(ms_st + ms_sw), "rms_stance_only": float(np.sqrt((tau ** 2 * wts * st).sum() / (wts * st).sum())),
                 "rms_swing_only": float(np.sqrt((tau ** 2 * wts * ~st).sum() / (wts * ~st).sum())),
                 "stance_time_share": float((wts * st).sum() / wts.sum()), "stance_share_of_mean_square": float(ms_st / (ms_st + ms_sw))},
    }


def ie_stats(tr: dict) -> dict:
    tau, q, qd, T = tr["tau_ie"], np.degrees(tr["q_ie"]), tr["qd_ie"], tr["T"]
    r = np.arange(len(T))
    j = np.abs(tau).argmax(axis=1)
    sgn = tau[r, j]
    i_pf = np.maximum(-tr["tau_pf_a"], 0.0).argmax(axis=1)
    at_pf = np.abs(tau[r, i_pf])
    ratio = at_pf / np.abs(tr["tau_pf_a"][r, i_pf])
    st = tr["stance"] > 0.5
    p = tau * qd
    return {
        "abs_peak_p95_max": al.p95_max(al.trial_peaks(tau)),
        "peak_sign_fraction": {"inversion": float((sgn > 0).mean()), "eversion": float((sgn < 0).mean())},
        "abs_at_pf_peak_p50_p95_max": pct(at_pf, [50, 95]) + [float(at_pf.max())],
        "ratio_to_pf_at_pf_peak_p50_p95": pct(ratio, [50, 95]),
        "corr_with_pf_stance": {"A": float(np.corrcoef(tau[st], tr["tau_pf_a"][st])[0, 1]), "D": float(np.corrcoef(tau[st], tr["tau_pf_d"][st])[0, 1])},
        "angle_deg_min_p1_p99_max": [float(q.min())] + pct(q, [1, 99]) + [float(q.max())],
        "speed_peak_p95_max": al.p95_max(al.trial_peaks(qd)),
        "rms": al.pooled_rms(tau, T),
        "positive_power_w_p95_max": al.p95_max(np.maximum(p, 0).max(axis=1)),
    }


def group(tr: dict) -> dict:
    q = np.degrees(tr["q_pf"])
    g = {"stride_limbs": int(len(tr["T"])), "subjects": int(len(set(tr["subject"]))),
         "pf_angle_deg_min_p1_p99_max": [float(q.min())] + pct(q, [1, 99]) + [float(q.max())],
         "pf_speed_peak_p95_max": al.p95_max(al.trial_peaks(tr["qd_pf"])),
         "A": pf_stats(tr, "A"), "D": pf_stats(tr, "D"), "ie": ie_stats(tr)}
    g["A_over_D"] = {k: [g["A"][k][n] / g["D"][k][n] for n in (0, 1)] for k in ("plantarflexion_peak_p95_max", "dorsiflexion_peak_p95_max")}
    return g


def concentration(tr: dict, basis: str, share: float = 0.05) -> dict:
    pk = np.maximum(-al.tau_pf(tr, basis), 0.0).max(axis=1)
    n = int(math.ceil(share * len(pk)))
    top = np.argsort(-pk, kind="stable")[:n]
    subj = tr["subject"][top]
    names, counts = np.unique(subj, return_counts=True)
    o = np.lexsort((names, -counts))
    return {"n_top": n, "threshold_nm": float(pk[top].min()), "subjects": int(len(names)), "subjects_total": int(len(set(tr["subject"]))),
            "top_subject": str(names[o[0]]), "top_subject_share": float(counts[o[0]] / n),
            "by_subject": {str(names[i]): int(counts[i]) for i in o}}


def main() -> None:
    res = {"schema": "dg-004-ankle-a1/1", "speeds": {}}
    for sp in SPEEDS:
        tr = al.load_trials(sp)
        side = np.asarray(tr["side"])
        s = {"for_sizing": sp in al.SIZING_SPEEDS, "mean_stride_s": float(np.mean(tr["T"])), "pooled": group(tr),
             "by_side": {sd: group(subset(tr, side == sd)) for sd in ("right", "left")}}
        if sp == "1.6":
            s["top5pct_concentration"] = {"D": concentration(tr, "D"), "A": concentration(tr, "A")}
        res["speeds"][sp] = s
    OUT.mkdir(exist_ok=True)
    (OUT / "a1_demand.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")

    f2 = lambda v: f"{v[0]:.1f}/{v[1]:.1f}"  # noqa: E731
    for sp, s in res["speeds"].items():
        g = s["pooled"]
        flag = "" if s["for_sizing"] else "  (acceptance speed, NOT for sizing)"
        print(f"{sp} m/s{flag}: {g['stride_limbs']} stride-limbs, {g['subjects']} subjects, mean stride {s['mean_stride_s']:.3f} s; pf angle min/p1/p99/max "
              + "/".join(f"{v:.1f}" for v in g["pf_angle_deg_min_p1_p99_max"]) + f" deg; pf |speed| p95/max {g['pf_speed_peak_p95_max'][0]:.2f}/{g['pf_speed_peak_p95_max'][1]:.2f} rad/s")
        for b in ("A", "D"):
            t = g[b]
            print(f"   {b}: PF peak p95/max {f2(t['plantarflexion_peak_p95_max'])} (mean {t['plantarflexion_peak_mean']:.1f})  DF peak {f2(t['dorsiflexion_peak_p95_max'])}  "
                  f"|peak| is PF {100 * t['abs_peak_is_plantarflexion_fraction']:.1f} %  rms {t['rms']:.1f}  P+ {t['positive_power_w_p95_max'][0]:.0f}/"
                  f"{t['positive_power_w_p95_max'][1]:.0f} W  P- {t['negative_power_w_p95_max'][0]:.0f}/{t['negative_power_w_p95_max'][1]:.0f} W  "
                  f"W+/W- {t['work_pos_j_mean']:.1f}/{t['work_neg_j_mean']:.1f} J  1.5tau*w {t['drive_power_1p5_w_p95_max'][0]:.0f}/{t['drive_power_1p5_w_p95_max'][1]:.0f} W")
            print(f"      at PF peak: angle p5/p50/p95 " + "/".join(f"{v:.1f}" for v in t["angle_at_pf_peak_deg_p5_p50_p95"]) + " deg, speed "
                  + "/".join(f"{v:.2f}" for v in t["speed_at_pf_peak_rad_s_p5_p50_p95"]) + " rad/s;  heat: rms stance-only/swing-only "
                  f"{t['heat']['rms_stance_only']:.1f}/{t['heat']['rms_swing_only']:.1f}, stance {100 * t['heat']['stance_time_share']:.1f} % of time carries "
                  f"{100 * t['heat']['stance_share_of_mean_square']:.1f} % of the mean square")
        print(f"   A/D: PF peak p95 {g['A_over_D']['plantarflexion_peak_p95_max'][0]:.3f}, max {g['A_over_D']['plantarflexion_peak_p95_max'][1]:.3f}; "
              f"DF peak p95 {g['A_over_D']['dorsiflexion_peak_p95_max'][0]:.3f}, max {g['A_over_D']['dorsiflexion_peak_p95_max'][1]:.3f}")
        e = g["ie"]
        print(f"   ie (A, unverified): |peak| p95/max {f2(e['abs_peak_p95_max'])}, at peak inversion {100 * e['peak_sign_fraction']['inversion']:.1f} % / eversion "
              f"{100 * e['peak_sign_fraction']['eversion']:.1f} %; |tau_ie| at PF peak p50/p95/max " + "/".join(f"{v:.1f}" for v in e["abs_at_pf_peak_p50_p95_max"])
              + f"; ratio to PF p50/p95 {e['ratio_to_pf_at_pf_peak_p50_p95'][0]:.3f}/{e['ratio_to_pf_at_pf_peak_p50_p95'][1]:.3f}; r(ie, pf) stance A "
              f"{e['corr_with_pf_stance']['A']:+.3f} D {e['corr_with_pf_stance']['D']:+.3f}")
        print(f"      angle min/p1/p99/max " + "/".join(f"{v:.1f}" for v in e["angle_deg_min_p1_p99_max"]) + f" deg; |speed| p95/max {e['speed_peak_p95_max'][0]:.2f}/"
              f"{e['speed_peak_p95_max'][1]:.2f} rad/s; rms {e['rms']:.1f}; P+ p95/max {e['positive_power_w_p95_max'][0]:.0f}/{e['positive_power_w_p95_max'][1]:.0f} W")
        for sd, h in s["by_side"].items():
            print(f"   {sd:>5}: PF peak A {f2(h['A']['plantarflexion_peak_p95_max'])}  D {f2(h['D']['plantarflexion_peak_p95_max'])}  DF peak A "
                  f"{f2(h['A']['dorsiflexion_peak_p95_max'])}  D {f2(h['D']['dorsiflexion_peak_p95_max'])}  ie |peak| {f2(h['ie']['abs_peak_p95_max'])}  "
                  f"rms A/D {h['A']['rms']:.1f}/{h['D']['rms']:.1f}")
        if "top5pct_concentration" in s:
            for b, c in s["top5pct_concentration"].items():
                print(f"   top 5 % by PF peak on {b}: {c['n_top']} stride-limbs >= {c['threshold_nm']:.1f} N m from {c['subjects']} of {c['subjects_total']} subjects; "
                      f"top subject {c['top_subject']} {100 * c['top_subject_share']:.0f} %")


if __name__ == "__main__":
    main()
