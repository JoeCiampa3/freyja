"""Design value as a share of the mean, by coupon count and scatter (scorer S3d), and the coupon plan's loads (S4).

Writes data/results/basis.json and data/results/coupon_plan.json. Entry point: python basis_table.py
"""
from __future__ import annotations

import cfrplib as c

CASES = c.load_cases()
D = CASES["design"]
P = CASES["coupon_plan"]


def main():
    counts = [3, 5, 6, 8, 10, 12, 15, 18, 30]
    cvs = [0.05, 0.10, 0.15]
    table = {}
    for cov in (0.90, 0.95, 0.99):
        table[str(cov)] = {str(n): {"k": c.k_factor(n, cov), **{f"cv{int(cv * 100)}": 1.0 - c.k_factor(n, cov) * max(cv, D["cv_floor"])
                                                              for cv in cvs}} for n in counts}
    # scatter actually printed for the published laminates and forged strips
    ent = c.load_entries()
    lam_cv = sorted(c.val(k) for k in ent if (".UN" in k or ".OH" in k) and k.endswith(".rtd.cv") and "-E." not in k and "ncamp-im7" in k
                    and "UNT0" not in k and "UNC0" not in k)
    forged_cv = sorted(c.val(k) for k in ent if k.startswith("feraboli-2009-notched.") and k.endswith(".cv") and ".modulus" not in k)
    c.write_result("basis.json", {"cv_floor": D["cv_floor"], "table": table,
                                  "published_laminate_cv": {"n": len(lam_cv), "min": lam_cv[0], "median": lam_cv[len(lam_cv) // 2], "max": lam_cv[-1]},
                                  "published_forged_cv": {"n": len(forged_cv), "min": forged_cv[0], "median": forged_cv[len(forged_cv) // 2],
                                                          "max": forged_cv[-1]},
                                  "starved_line": 0.5})
    # coupon loads: the strongest published laminate of each kind stands in for an upper bound on Joe's laminate
    area = P["strip_width_mm"] * P["laminate_thickness_mm"]
    kn = lambda mpa, a: mpa * a / 1000.0
    worst = {t: max(c.val(f"{CASES['materials'][m]['p']}.{t}1.rtd.mean") for m in CASES["materials"]) for t in ("UNT", "UNC", "OHT", "OHC")}
    hard = {t: max(c.val(f"{CASES['materials'][m]['p']}.{t}3.rtd.mean") for m in CASES["materials"]) for t in ("UNT", "UNC")}
    farea = P["forged_thickness_mm"] * P["forged_width_mm"]
    f_t, f_c = c.val("feraboli-2009-notched.UNT.C.mean"), c.val("feraboli-2009-notched.UNC.P.mean")
    types_laminate = ["tension", "compression", "open-hole tension", "open-hole compression", "short beam"]
    types_forged = ["tension", "compression", "open-hole tension", "open-hole compression"]
    plan = {"n_per_type": P["n_per_type"], "panels": P["panels"],
            "laminate": {"types": types_laminate, "coupons": len(types_laminate) * P["n_per_type"],
                         "strip_mm": [P["strip_width_mm"], P["laminate_thickness_mm"]],
                         "load_kN_quasi_isotropic_upper": {t: kn(v, area) for t, v in worst.items()},
                         "load_kN_hard_upper": {t: kn(v, area) for t, v in hard.items()}},
            "forged": {"types": types_forged, "coupons": len(types_forged) * P["n_per_type"],
                       "strip_mm": [P["forged_width_mm"], P["forged_thickness_mm"]],
                       "load_kN_upper": {"tension": kn(f_t, farea), "compression": kn(f_c, farea)}},
            "small_strip": {"strip_mm": [P["small_strip_width_mm"], P["small_strip_thickness_mm"]],
                            "load_kN_quasi_isotropic_upper": {t: kn(v, P["small_strip_width_mm"] * P["small_strip_thickness_mm"]) for t, v in worst.items()},
                            "load_kN_hard_upper": {t: kn(v, P["small_strip_width_mm"] * P["small_strip_thickness_mm"]) for t, v in hard.items()}},
            "optional": ["in-plane shear (+-45 tension) where a laminate lacks +-45 plies", "pin bearing where a bolt bears on the laminate",
                         "curved-beam (corner opening) where a shell has a loaded corner"],
            "share_of_mean_at_plan": {f"cv{int(cv * 100)}": 1.0 - c.k_factor(P["n_per_type"], D["coverage"]) * max(cv, D["cv_floor"]) for cv in cvs},
            "share_of_mean_at_plan_cov95": {f"cv{int(cv * 100)}": 1.0 - c.k_factor(P["n_per_type"], 0.95) * max(cv, D["cv_floor"]) for cv in cvs},
            "share_of_mean_at_plan_cov99": {f"cv{int(cv * 100)}": 1.0 - c.k_factor(P["n_per_type"], 0.99) * max(cv, D["cv_floor"]) for cv in cvs}}
    # which coupons each load-frame size can break: the largest load of each group against the frame
    small = P["small_strip_width_mm"] * P["small_strip_thickness_mm"]
    groups = {"quasi-isotropic, standard strip": max(kn(v, area) for v in worst.values()),
              "hard laminate, standard strip": max(kn(v, area) for v in hard.values()),
              "hard laminate, small strip": max(kn(v, small) for v in hard.values()),
              "forged strip": max(kn(f_t, farea), kn(f_c, farea))}
    plan["frames"] = {f"{int(f)} kN": {g: {"load_kN": v, "fits": v <= f} for g, v in groups.items()} for f in P["frame_kN"]}
    plan["forged_thickness_limit_mm"] = {f"{int(f)} kN": f * 1000.0 / (max(f_t, f_c) * P["forged_width_mm"]) for f in P["frame_kN"]}
    plan["laminate"]["load_kN_hole_series_unnotched"] = kn(c.val(CASES["hole_size"]["unnotched"] + ".mean"), area)
    c.write_result("coupon_plan.json", plan)
    for cov, t in table.items():
        print(cov, {n: (round(v["k"], 3), round(v["cv10"], 2), round(v["cv15"], 2)) for n, v in t.items()})
    print("published cv laminate", lam_cv[0], lam_cv[len(lam_cv) // 2], lam_cv[-1], "forged", forged_cv[0], forged_cv[len(forged_cv) // 2], forged_cv[-1])
    print({k: ({a: round(b, 1) for a, b in v.items()} if isinstance(v, dict) and all(isinstance(x, float) for x in v.values()) else v)
           for k, v in plan["laminate"].items()})
    print(plan["forged"]["load_kN_upper"], plan["share_of_mean_at_plan"], plan["share_of_mean_at_plan_cov95"], plan["share_of_mean_at_plan_cov99"])


if __name__ == "__main__":
    main()
