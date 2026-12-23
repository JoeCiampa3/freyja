"""Every count and extreme the claims quote, gathered from the result files into data/results/claims_numbers.json.

Entry point: python claims_numbers.py (after the four scoring scripts).
"""
from __future__ import annotations

import json

import cfrplib as c


def load(name):
    return json.loads((c.RESULTS / name).read_text(encoding="utf-8"))


def stats(rs):
    rs = sorted(rs)
    n = len(rs)
    med = rs[n // 2] if n % 2 else 0.5 * (rs[n // 2 - 1] + rs[n // 2])
    out = {"n": n, "min": rs[0], "median": med, "max": rs[-1], "below_1": sum(1 for r in rs if r < 1.0), "above_2": sum(1 for r in rs if r > 2.0)}
    if rs[0] < 1.0:
        out["predicts_too_much_by_up_to"] = 1.0 / rs[0] - 1.0      # r = 0.77 means the rule predicts 30 % more than was measured
    return out


def main():
    lam = load("laminates.json")
    out = {"laminates": {}, "forged": {}}
    un = [r for r in lam["cases"] if r["test"].startswith("UN")]
    oh = [r for r in lam["cases"] if r["test"].startswith("OH")]

    def col(rows, key, skip_calibration=True):
        name = key.split("|")[0]
        return [r["r"][key] for r in rows if not (skip_calibration and r["calibration"].get(name))]

    for basis in ("mean", "design"):
        L = out["laminates"]
        L[f"first ply tsai-wu, unnotched|{basis}"] = stats(col(un, f"L1 tsai-wu first ply|{basis}"))
        L[f"first ply max-stress, unnotched|{basis}"] = stats(col(un, f"L1 max-stress first ply|{basis}"))
        L[f"fibre strain 0 deg coupon, unnotched|{basis}"] = stats(col(un, f"L2 fibre strain, 0 deg coupon|{basis}"))
        L[f"fibre strain cross-ply coupon, unnotched|{basis}"] = stats(col(un, f"L2 fibre strain, cross-ply coupon|{basis}"))
        own = col(un, f"L3 tested strain, ref own|{basis}", False) + col(oh, f"N-c open-hole strain, ref own|{basis}", False)
        L[f"own coupons, all 24|{basis}"] = stats(own)
        hard = col(un, f"L3 tested strain, ref hard|{basis}") + col(oh, f"N-c open-hole strain, ref hard|{basis}")
        L[f"hardest laminate stands in, 16|{basis}"] = stats(hard)
        soft = [r["r"][f"L3 tested strain, ref qi|{basis}"] for r in un if r["layup"] == "hard"] + \
               [r["r"][f"N-c open-hole strain, ref qi|{basis}"] for r in oh if r["layup"] == "hard"]
        L[f"quasi-isotropic values used for the hard laminate, 8|{basis}"] = stats(soft)
        qi_soft = [r["r"][f"L3 tested strain, ref qi|{basis}"] for r in un if r["layup"] == "soft"] + \
                  [r["r"][f"N-c open-hole strain, ref qi|{basis}"] for r in oh if r["layup"] == "soft"]
        L[f"quasi-isotropic values used for the soft laminate, 8|{basis}"] = stats(qi_soft)
        L[f"hole, full peak stress, own unnotched value|{basis}"] = stats(col(oh, f"N-a full Kt, ref own|{basis}"))
        L[f"hole, point stress, distance carried from the quasi-isotropic laminate|{basis}"] = stats(
            col(oh, f"N-b point stress, ref own, d0 from qi|{basis}"))
        L[f"hole, point stress, distance carried from the other material|{basis}"] = stats(
            col(oh, f"N-b point stress, ref own, d0 from other material qi|{basis}"))
    # fibre strain rule, only the material that has a one-direction strip value (round 2: the other material's "0 deg" rows
    # are copies of its cross-ply rows, see cases.yaml one_direction_strip)
    cases = c.load_cases()
    strip = [m for m, v in cases["materials"].items() if v["one_direction_strip"]]
    for basis in ("mean", "design"):
        out["laminates"][f"fibre strain, one-direction strip, materials that have one|{basis}"] = stats(
            [r["r"][f"L2 fibre strain, 0 deg coupon|{basis}"] for r in un if r["material"] in strip])
        out["laminates"][f"fibre strain, cross-ply-backed value, all materials|{basis}"] = stats(
            [r["r"][f"L2 fibre strain, cross-ply coupon|{basis}"] for r in un])
    out["laminates"]["materials_with_one_direction_strip"] = strip
    one_mod = load("coverage.json")
    out["one_modulus"] = {"average_values": one_mod["tension_modulus_for_every_check_average_values"],
                          "design_90": one_mod["tension_modulus_for_every_check"]["0.90"],
                          "predicts_too_much": {
                              "quasi-isotropic for hard, average": 1.0 / one_mod["tension_modulus_for_every_check_average_values"][
                                  "quasi-isotropic values used for the hard laminate, 8"]["min"] - 1.0,
                              "quasi-isotropic for hard, design 90": 1.0 / one_mod["tension_modulus_for_every_check"]["0.90"][
                                  "quasi-isotropic values used for the hard laminate, 8"]["min"] - 1.0}}
    out["usability"] = cases["usability"]
    fat = load("fatigue.json")
    out["fatigue"] = {"g2": fat["g2"], "g1_failures": fat["failures"], "g1_failures_above_2": fat["g1_failures_above_2"],
                      "point_classes": fat["failure_classes"], "slope_needed": fat["slope_needed"],
                      "largest_cycles_in_any_point": fat["largest_cycles_in_any_point"]}
    cov = load("coverage.json")["scores"]
    out["working_strain_above_first_ply_by_up_to"] = {f"{k} {mode}": 1.0 / rows["first ply over working stress, 12"]["min"] - 1.0
                                                      for k, modes in cov.items() for mode, rows in modes.items()}
    fp_cases = sorted(x["first_ply_over_working"] for x in lam["first_ply_over_working"]["cases"] if x["first_ply_over_working"] < 1.0)
    out["working_strain_above_first_ply_cases_at_scorer_coverage"] = [1.0 / x - 1.0 for x in fp_cases]
    hs = load("hole_size.json")["mean"]
    out["hole_size"] = {"d0_mm": hs["d0_mm"],
                        "nominal_predicts_too_much_bigger_holes": sorted(1.0 / r["r"]["nominal"] - 1.0 for r in hs["cases"] if r["hole_mm"] > hs["coupon_hole_mm"]),
                        "d0_stress_form_mm": hs["d0_stress_form_mm"],
                        "stand_off_bigger_holes_r": sorted(r["r"]["stand-off"] for r in hs["cases"] if r["hole_mm"] > hs["coupon_hole_mm"]),
                        "stand_off_smaller_hole_r": [r["r"]["stand-off"] for r in hs["cases"] if r["hole_mm"] < hs["coupon_hole_mm"]],
                        "stand_off_predicts_too_much_smaller_hole": [1.0 / r["r"]["stand-off"] - 1.0 for r in hs["cases"] if r["hole_mm"] < hs["coupon_hole_mm"]],
                        "combined_mean_range": hs["range"]["combined"]}
    d0 = [v for v in lam["d0_mm"].values() if v]
    out["laminates"]["d0_mm"] = {"n": len(d0), "min": min(d0), "max": max(d0)}
    m = [x["theory_over_measured"] for x in lam["moduli"]]
    out["laminates"]["theory_over_measured_modulus"] = {"n": len(m), "min": min(m), "max": max(m)}
    fp = lam["first_ply_over_working"]
    out["laminates"]["first_ply_over_working"] = {"n": len(fp["cases"]), "min": fp["min"], "max": fp["max"], "below_1": fp["below_1"]}

    forged = load("forged.json")

    def fcol(prefix, basis, hole=None, sense=None):
        rs = []
        for r in forged["cases"]:
            key = f"{prefix}|{basis}"
            if key not in r["r"] or r["calibration"].get(prefix):
                continue
            if hole is not None and bool(r["hole_mm"]) != hole:
                continue
            if sense and r["test"][-1] != sense:
                continue
            rs.append(r["r"][key])
        return rs

    for basis in ("mean", "design"):
        F = out["forged"]
        F[f"full peak stress, holes|{basis}"] = stats(fcol("F0 full Kt", basis, True))
        F[f"plain coupon net section, holes, tension|{basis}"] = stats(fcol("F1 net section", basis, True, "T"))
        F[f"plain coupon net section, holes, compression|{basis}"] = stats(fcol("F1 net section", basis, True, "C"))
        F[f"plain coupon, other strips without a hole|{basis}"] = stats(fcol("F1 net section", basis, False))
        F[f"plain and notched coupon, all predictive cases|{basis}"] = stats(fcol("F1n net section, notched coupon", basis))
        F[f"point stress, distance from the notched coupon, holes|{basis}"] = stats(fcol("F2n point stress, d0 from the notched coupon", basis, True))
    # where the notched coupon changes the answer (round 3 review): cases whose F1n score differs from the plain-coupon F1 score
    pred = [r for r in forged["cases"] if not r["calibration"].get("F1n net section, notched coupon")]
    binds = [r for r in pred if abs(r["r"]["F1n net section, notched coupon|mean"] - r["r"]["F1 net section|mean"]) > 1e-9]
    out["forged"]["notched_coupon_binds"] = {"tension": sum(1 for r in binds if r["test"][-1] == "T"),
                                             "compression": sum(1 for r in binds if r["test"][-1] == "C"),
                                             "predictive_tension": sum(1 for r in pred if r["test"][-1] == "T"),
                                             "predictive_compression": sum(1 for r in pred if r["test"][-1] == "C")}
    for basis in ("mean", "design"):
        for sense, name in (("T", "tension"), ("C", "compression")):
            out["forged"][f"plain and notched coupon, {name} cases|{basis}"] = stats(
                [r["r"][f"F1n net section, notched coupon|{basis}"] for r in pred if r["test"][-1] == sense])
    out["forged"]["cases_total"] = len(forged["cases"])
    out["forged"]["reference_tension_MPa"] = c.val("feraboli-2009-notched.UNT.A.mean")
    out["forged"]["reference_compression_MPa"] = c.val("feraboli-2009-notched.UNC.O.mean")
    out["forged"]["narrow_over_reference_compression"] = c.val("feraboli-2009-notched.UNC.S.mean") / c.val("feraboli-2009-notched.UNC.O.mean")
    for k in ("strength_cv", "flexure_over_tension_hexmc_datasheet", "thin_cv", "home_made_tension_MPa", "home_made_over_feraboli",
              "d0_fitted_mm", "d0_paper_tension_mm"):
        out["forged"][k] = forged[k]
    tg = sorted(k for k in c.load_entries() if k.startswith("west-105.tg-onset."))      # every hardener entry read
    out["resin"] = {"entries": tg, "tg_onset_F": [c.val(k) for k in tg], "margin_F": c.val("compositesworld-env.mol-margin")}
    out["resin"]["tg_onset_C"] = [(f - 32) / 1.8 for f in out["resin"]["tg_onset_F"]]
    out["resin"]["limit_C"] = [t - out["resin"]["margin_F"] / 1.8 for t in out["resin"]["tg_onset_C"]]
    out["wet_layup_over_autoclave"] = {k.split("wet-over-autoclave.")[1]: c.val(k) for k in c.load_entries() if "wet-over-autoclave" in k}
    out["void_knockdown_per_percent"] = c.val("summerscales-mats347.ilss-per-void")
    ent = c.load_entries()
    tot = len(ent)
    out["sources"] = {"entries": tot, "confirmed_twice": sum(1 for e in ent.values() if e["confirmed_twice"])}
    c.write_result("claims_numbers.json", out)
    for sect in ("laminates", "forged"):
        for k, v in out[sect].items():
            if isinstance(v, dict) and "above_2" in v:
                print(f"{k:85s} n={v['n']:2d} {v['min']:.2f} {v['median']:.2f} {v['max']:.2f} below1={v['below_1']} above2={v['above_2']}")
            else:
                print(k, v)
    print(out["resin"], out["wet_layup_over_autoclave"], out["sources"])


if __name__ == "__main__":
    main()
