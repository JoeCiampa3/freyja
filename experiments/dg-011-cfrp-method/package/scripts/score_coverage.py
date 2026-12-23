"""Rerun every design-value score at the coverage the draft amendment prescribes (round 2, after Athena's review 1).

The proposal fixed the scorer at 90 % coverage (B-basis). The draft uses adr-0019's reliability classes: 95 % and 99 %.
Each coverage is scored twice: with the specimen counts the sources printed, and with the plan's own count (n_per_type).
Mean-value scores do not depend on coverage and are not repeated here. Writes data/results/coverage.json.
Entry point: python score_coverage.py
"""
from __future__ import annotations

import cfrplib as c
import score_forged
import score_laminates

CASES = c.load_cases()


def stats(rs):
    rs = sorted(rs)
    n = len(rs)
    med = rs[n // 2] if n % 2 else 0.5 * (rs[n // 2 - 1] + rs[n // 2])
    return {"n": n, "min": rs[0], "median": med, "max": rs[-1], "below_1": sum(1 for r in rs if r < 1.0), "above_2": sum(1 for r in rs if r > 2.0)}


def one(coverage, n_override, one_modulus=False):
    saved = [(mod.D.get("coverage"), mod.D.get("n_override")) for mod in (score_laminates, score_forged)]
    try:
        for mod in (score_laminates, score_forged):
            mod.D["coverage"] = coverage
            if n_override:
                mod.D["n_override"] = n_override
            if one_modulus:
                mod.D["one_modulus"] = True
        lam, forged = score_laminates.compute(), score_forged.compute()
    finally:
        for mod, (cov, n) in zip((score_laminates, score_forged), saved):
            mod.D["coverage"] = cov
            mod.D.pop("n_override", None)
            mod.D.pop("one_modulus", None)
            if n:
                mod.D["n_override"] = n
    un = [r for r in lam["cases"] if r["test"].startswith("UN")]
    oh = [r for r in lam["cases"] if r["test"].startswith("OH")]

    def col(rows, name):
        return [r["r"][f"{name}|design"] for r in rows if not r["calibration"].get(name)]

    own = [r["r"]["L3 tested strain, ref own|design"] for r in un] + [r["r"]["N-c open-hole strain, ref own|design"] for r in oh]
    out = {
        "own coupons, 24": stats(own),
        "hardest laminate stands in, 16": stats(col(un, "L3 tested strain, ref hard") + col(oh, "N-c open-hole strain, ref hard")),
        "quasi-isotropic values used for the hard laminate, 8": stats(
            [r["r"]["L3 tested strain, ref qi|design"] for r in un if r["layup"] == "hard"] +
            [r["r"]["N-c open-hole strain, ref qi|design"] for r in oh if r["layup"] == "hard"]),
        "first ply tsai-wu, unnotched, 12": stats(col(un, "L1 tsai-wu first ply")),
        "first ply max-stress, unnotched, 12": stats(col(un, "L1 max-stress first ply")),
        "fibre strain cross-ply-backed value, unnotched, 12": stats(col(un, "L2 fibre strain, cross-ply coupon")),
        "hole, point stress, distance carried from the quasi-isotropic laminate, 8": stats(col(oh, "N-b point stress, ref own, d0 from qi")),
        "forged, plain coupon net section, compression holes, 6": stats(
            [r["r"]["F1 net section|design"] for r in forged["cases"] if r["hole_mm"] and r["test"][-1] == "C"]),
        "fibre strain 0 deg coupon, unnotched, 12": stats(col(un, "L2 fibre strain, 0 deg coupon")),
        "hole, full peak stress, own unnotched value, 12": stats(col(oh, "N-a full Kt, ref own")),
        "forged, plain and notched coupon, 21": stats([r["r"]["F1n net section, notched coupon|design"] for r in forged["cases"]
                                                       if not r["calibration"].get("F1n net section, notched coupon")]),
        "forged, full peak stress, holes, 14": stats([r["r"]["F0 full Kt|design"] for r in forged["cases"] if r["hole_mm"]]),
        "first ply over working stress, 12": {"min": lam["first_ply_over_working"]["min"], "max": lam["first_ply_over_working"]["max"],
                                              "below_1": len(lam["first_ply_over_working"]["below_1"])},
    }
    return out


def one_modulus_means():
    """The two transfers on average values with the tension modulus for every check (coverage does not enter)."""
    score_laminates.D["one_modulus"] = True
    try:
        lam = score_laminates.compute()
    finally:
        score_laminates.D.pop("one_modulus", None)
    un = [r for r in lam["cases"] if r["test"].startswith("UN")]
    oh = [r for r in lam["cases"] if r["test"].startswith("OH")]
    hard = [r["r"]["L3 tested strain, ref hard|mean"] for r in un if r["layup"] != "hard"] + \
           [r["r"]["N-c open-hole strain, ref hard|mean"] for r in oh if r["layup"] != "hard"]
    qi = [r["r"]["L3 tested strain, ref qi|mean"] for r in un if r["layup"] == "hard"] + \
         [r["r"]["N-c open-hole strain, ref qi|mean"] for r in oh if r["layup"] == "hard"]
    return {"hardest laminate stands in, 16": stats(hard), "quasi-isotropic values used for the hard laminate, 8": stats(qi)}


def main():
    plan_n = CASES["coupon_plan"]["n_per_type"]
    out = {"plan_n": plan_n, "scores": {}}
    for cov in CASES["design"]["coverages"]:
        out["scores"][f"{cov:.2f}"] = {"published counts": one(cov, None), f"plan count ({plan_n})": one(cov, plan_n)}
        # the draft's rule as a coupon plan can feed it: the tension modulus for every check, compression included
        keys = ("own coupons, 24", "hardest laminate stands in, 16", "quasi-isotropic values used for the hard laminate, 8")
        full, full_n = one(cov, None, one_modulus=True), one(cov, plan_n, one_modulus=True)
        out.setdefault("tension_modulus_for_every_check", {})[f"{cov:.2f}"] = {k: full[k] for k in keys}
        out.setdefault("tension_modulus_for_every_check_plan_count", {})[f"{cov:.2f}"] = {k: full_n[k] for k in keys}
    out["tension_modulus_for_every_check_average_values"] = one_modulus_means()
    c.write_result("coverage.json", out)
    for cov, rows in out["tension_modulus_for_every_check"].items():
        print(f"== tension modulus everywhere, coverage {cov}:", {k: (round(v["min"], 2), round(v["max"], 2), v["below_1"], v["above_2"]) for k, v in rows.items()})
    for cov, modes in out["scores"].items():
        for mode, rows in modes.items():
            print(f"== coverage {cov}, {mode}")
            for k, v in rows.items():
                if "n" in v:
                    print(f"  {k:52s} {v['min']:.2f} {v['median']:.2f} {v['max']:.2f} below1={v['below_1']} above2={v['above_2']}")
                else:
                    print(f"  {k:52s} {v['min']:.2f} {v['max']:.2f} below1={v['below_1']}")


if __name__ == "__main__":
    main()
