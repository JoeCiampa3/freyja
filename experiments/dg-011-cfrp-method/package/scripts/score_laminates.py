"""Score the laminate methods on the published NCAMP cases (S1 safe side, S2 not above 2).

r = measured mean failure stress / predicted failure stress. 'mean' uses mean inputs, 'design' the method's design values
(mean * (1 - k_B(n) * max(CV, floor))). Writes data/results/laminates.json. Entry point: python score_laminates.py
"""
from __future__ import annotations

import math

import cfrplib as c

CASES = c.load_cases()
D = CASES["design"]
HOLE_D = c.val(CASES["hole"]["d"])
HOLE_W = c.val(CASES["hole"]["w"])


def stat(spec, basis):
    """A strength from a {mean, cv, n} spec of entry ids, on the mean or the design basis."""
    mean = c.val(spec["mean"])
    if basis == "mean":
        return mean
    cv = c.val(spec["cv"]) if spec.get("cv") else D["cv_floor"]
    n = int(c.val(spec["n"])) if spec.get("n") else D["n_assumed"]
    n = D.get("n_override") or n          # score_coverage.py sets this to the plan's coupon count
    return c.design_value(mean, cv, n, D["cv_floor"], D["coverage"])


def test_spec(mat, test, layup):
    p, k = CASES["materials"][mat]["p"], CASES["layup_index"][layup]
    spec = {"mean": f"{p}.{test}{k}.rtd.mean", "cv": f"{p}.{test}{k}.rtd.cv"}
    nid = f"{p}.{test}{k}.rtd.n"
    spec["n"] = nid if c.has(nid) else None
    return spec


def measured_modulus(mat, test, layup):
    """Measured laminate modulus of the unnotched test in the same sense (tension or compression)."""
    p, k = CASES["materials"][mat]["p"], CASES["layup_index"][layup]
    sense = "T" if D.get("one_modulus") else test[-1]     # round 3: the draft's rule measures the tension modulus only
    return c.val(f"{p}.UN{sense}{k}-E.rtd.mean")


def laminate(mat, layup, sense):
    lam = CASES["materials"][mat]["lamina"]
    s = "t" if (sense == "T" or D.get("one_modulus")) else "c"
    return c.Laminate(c.expand(CASES["layups"][layup]), c.val(lam[f"E1{s}"]), c.val(lam[f"E2{s}"]), c.val(lam["G12"]),
                      c.val(lam[f"nu12{s}"]))


def ply_strengths(mat, basis, xt_key="Xt"):
    lam = CASES["materials"][mat]["lamina"]
    return {k: stat(lam[key], basis) for k, key in (("xt", xt_key), ("xc", "Xc"), ("yt", "Yt"), ("yc", "Yc"), ("s", "S"))}


# ---- unnotched predictions -------------------------------------------------------------------------------------------

def predict_fpf(mat, layup, sense, basis, rule):
    """L1: first ply failure. Laminate stress at which the first ply reaches the criterion."""
    L = laminate(mat, layup, sense)
    st = ply_strengths(mat, basis)
    sign = 1.0 if sense == "T" else -1.0
    f = c.tsai_wu_load_factor if rule == "tsai-wu" else c.max_stress_load_factor
    return min(f(sig, **st) for _, _, sig in L.ply_states(sign))


def predict_fibre(mat, layup, sense, basis, xt_key):
    """L2: fibre strain only. Fails when a ply's fibre-direction strain reaches the 0 deg lamina failure strain."""
    L = laminate(mat, layup, sense)
    lam = CASES["materials"][mat]["lamina"]
    st = ply_strengths(mat, basis, xt_key)
    eps_t, eps_c = st["xt"] / c.val(lam["E1t"]), st["xc"] / c.val(lam["E1c"])
    sign = 1.0 if sense == "T" else -1.0
    best = math.inf
    for _, e_ply, _ in L.ply_states(sign):
        e1 = e_ply[0]
        if abs(e1) < 1e-15:
            continue
        best = min(best, (eps_t if e1 > 0 else eps_c) / abs(e1))
    return best


def ref_strain(mat, ref, test, basis):
    """Failure strain of the reference laminate's own coupon: strength (mean or design) over its measured modulus."""
    return stat(test_spec(mat, test, ref), basis) / measured_modulus(mat, test, ref)


def predict_tested(mat, layup, sense, basis, ref):
    """L3: tested laminate strain. The reference laminate's coupon strain times the target laminate's theory modulus.

    Under one-direction load the governing fibre direction is the load direction, so the check reduces to this product.
    """
    test = "UNT" if sense == "T" else "UNC"
    return ref_strain(mat, ref, test, basis) * laminate(mat, layup, sense).ex


# ---- hole rules ------------------------------------------------------------------------------------------------------

def notch_full_kt(mat, layup, sense, basis, ref):
    L = laminate(mat, layup, sense)
    return predict_tested(mat, layup, sense, basis, ref) / (L.kt_inf() * c.finite_width_factor(HOLE_D, HOLE_W))


def fitted_d0(mat, sense, ref):
    """d0 from the reference laminate's own open-hole and unnotched means."""
    un, oh = ("UNT", "OHT") if sense == "T" else ("UNC", "OHC")
    ratio = c.val(test_spec(mat, oh, ref)["mean"]) / c.val(test_spec(mat, un, ref)["mean"])
    return c.fit_d0(HOLE_D, HOLE_W, laminate(mat, ref, sense).kt_inf(), ratio)


def notch_point_stress(mat, layup, sense, basis, ref, d0):
    L = laminate(mat, layup, sense)
    return predict_tested(mat, layup, sense, basis, ref) * c.point_stress_ratio(HOLE_D, HOLE_W, d0, L.kt_inf())


def notch_open_hole_value(mat, layup, sense, basis, ref):
    """The reference laminate's open-hole failure strain (gross) used as the allowable strain for a hole of the tested size."""
    test = "OHT" if sense == "T" else "OHC"
    return ref_strain(mat, ref, test, basis) * laminate(mat, layup, sense).ex


def compute():
    rows, moduli, d0s = [], [], {}
    for mat in CASES["materials"]:
        for sense in ("T", "C"):
            for ref in ("qi", "hard"):
                d0s[f"{mat}.{sense}.{ref}"] = fitted_d0(mat, sense, ref)
    for mat in CASES["materials"]:
        for layup in CASES["layups"]:
            for sense in ("T", "C"):
                L = laminate(mat, layup, sense)
                e_meas = measured_modulus(mat, "UN" + sense, layup)
                moduli.append({"material": mat, "layup": layup, "sense": sense, "ex_theory_MPa": L.ex, "ex_measured_MPa": e_meas,
                               "theory_over_measured": L.ex / e_meas, "kt_inf": L.kt_inf()})
                # unnotched
                un = "UN" + sense
                meas = c.val(test_spec(mat, un, layup)["mean"])
                preds = {}
                for basis in ("mean", "design"):
                    preds[f"L1 tsai-wu first ply|{basis}"] = predict_fpf(mat, layup, sense, basis, "tsai-wu")
                    preds[f"L1 max-stress first ply|{basis}"] = predict_fpf(mat, layup, sense, basis, "max-stress")
                    preds[f"L2 fibre strain, 0 deg coupon|{basis}"] = predict_fibre(mat, layup, sense, basis, "Xt")
                    preds[f"L2 fibre strain, cross-ply coupon|{basis}"] = predict_fibre(mat, layup, sense, basis, "Xtx")
                    for ref in ("qi", "hard", layup):
                        tag = "own" if ref == layup and ref not in ("qi", "hard") else ref
                        preds[f"L3 tested strain, ref {tag}|{basis}"] = predict_tested(mat, layup, sense, basis, ref)
                    preds[f"L3 tested strain, ref own|{basis}"] = predict_tested(mat, layup, sense, basis, layup)
                rows.append({"material": mat, "layup": layup, "test": un, "measured_MPa": meas,
                             "r": {k: meas / v for k, v in preds.items()},
                             "calibration": {f"L3 tested strain, ref {layup}": True, "L3 tested strain, ref own": True}})
                # open hole
                oh = "OH" + sense
                meas = c.val(test_spec(mat, oh, layup)["mean"])
                other = [m for m in CASES["materials"] if m != mat][0]
                preds = {}
                for basis in ("mean", "design"):
                    for ref in ("qi", "hard", "own"):
                        r_ = layup if ref == "own" else ref
                        preds[f"N-a full Kt, ref {ref}|{basis}"] = notch_full_kt(mat, layup, sense, basis, r_)
                        preds[f"N-c open-hole strain, ref {ref}|{basis}"] = notch_open_hole_value(mat, layup, sense, basis, r_)
                    for ref in ("qi", "hard"):
                        preds[f"N-b point stress, ref {ref}, d0 same ref|{basis}"] = notch_point_stress(
                            mat, layup, sense, basis, ref, d0s[f"{mat}.{sense}.{ref}"])
                    preds[f"N-b point stress, ref own, d0 from qi|{basis}"] = notch_point_stress(
                        mat, layup, sense, basis, layup, d0s[f"{mat}.{sense}.qi"])
                    preds[f"N-b point stress, ref own, d0 from other material qi|{basis}"] = notch_point_stress(
                        mat, layup, sense, basis, layup, d0s[f"{other}.{sense}.qi"])
                rows.append({"material": mat, "layup": layup, "test": oh, "measured_MPa": meas,
                             "r": {k: meas / v for k, v in preds.items()},
                             "calibration": {f"N-b point stress, ref {layup}, d0 same ref": True,
                                             f"N-c open-hole strain, ref {layup}": True, "N-c open-hole strain, ref own": True,
                                             **({"N-b point stress, ref own, d0 from qi": True} if layup == "qi" else {})}})
    # summary per method and basis: predictive cases only
    summary = {}
    for row in rows:
        for key, r in row["r"].items():
            name, basis = key.split("|")
            if row["calibration"].get(name):
                continue
            kind = "unnotched" if row["test"].startswith("UN") else "open hole"
            s = summary.setdefault(f"{name}|{basis}|{kind}", {"n": 0, "min": math.inf, "max": 0.0, "below_1": [], "above_2": [], "rs": []})
            s["n"] += 1
            s["rs"].append(r)
            s["min"], s["max"] = min(s["min"], r), max(s["max"], r)
            label = f"{row['material']} {row['test']} {row['layup']}"
            if r < 1.0:
                s["below_1"].append(f"{label} {r:.2f}")
            if r > 2.0:
                s["above_2"].append(f"{label} {r:.2f}")
    for s in summary.values():
        rs = sorted(s.pop("rs"))
        s["median"] = rs[len(rs) // 2] if len(rs) % 2 else 0.5 * (rs[len(rs) // 2 - 1] + rs[len(rs) // 2])
        s["S1"] = not s["below_1"]
        s["S2"] = not s["above_2"]
    # the factor-2 working stress of the recommended rule against the textbook first ply failure on mean inputs (unnotched cases)
    onset = []
    for row in rows:
        if not row["test"].startswith("UN"):
            continue
        first_ply = row["measured_MPa"] / row["r"]["L1 tsai-wu first ply|mean"]
        working = row["measured_MPa"] / row["r"]["L3 tested strain, ref own|design"] / 2.0
        onset.append({"material": row["material"], "layup": row["layup"], "test": row["test"], "first_ply_over_working": first_ply / working})
    out = {"hole_mm": HOLE_D, "width_mm": HOLE_W, "design": dict(D), "d0_mm": d0s, "moduli": moduli, "cases": rows, "summary": summary,
           "first_ply_over_working": {"cases": onset, "min": min(o["first_ply_over_working"] for o in onset),
                                      "max": max(o["first_ply_over_working"] for o in onset),
                                      "below_1": [f"{o['material']} {o['test']} {o['layup']} {o['first_ply_over_working']:.2f}" for o in onset
                                                  if o["first_ply_over_working"] < 1.0]}}
    return out


def main():
    out = compute()
    rows, summary, d0s, moduli = out["cases"], out["summary"], out["d0_mm"], out["moduli"]
    c.write_result("laminates.json", out)
    print(f"{len(rows)} cases")
    for key in sorted(summary):
        s = summary[key]
        print(f"{key:75s} n={s['n']:2d} min={s['min']:.2f} med={s['median']:.2f} max={s['max']:.2f} S1={'pass' if s['S1'] else 'FAIL'} "
              f"S2={'pass' if s['S2'] else 'FAIL'}")
    print("first ply over working stress:", round(out["first_ply_over_working"]["min"], 2), round(out["first_ply_over_working"]["max"], 2),
          out["first_ply_over_working"]["below_1"])
    print("d0 (mm):", {k: (round(v, 2) if v else None) for k, v in d0s.items()})
    print("theory/measured modulus:", [round(m["theory_over_measured"], 3) for m in moduli])


if __name__ == "__main__":
    main()
