"""Score the hole rules on a hole size the coupon did not have (round 2, after Athena's review 1).

One quasi-isotropic laminate, hole diameters 3.2 to 50.8 mm, strip width 5 x diameter. The method's coupons are the unnotched strip
and the strip with the 6.35 mm hole; the other four sizes are predicted. r = measured mean gross failure stress / predicted.

Rules:
  nominal     the draft's first rule: the coupon's open-hole gross value, whatever the hole size (strain read away from the hole)
  stand-off   the plain value, with the stress read d0 in from the hole edge; d0 is fitted from the two coupons (point-stress rule)
  combined    nominal for holes up to the coupon's diameter, stand-off for larger ones (the draft's D6c after round 1)
  peak        the plain value against the full peak at the hole edge
  open-hole value at the modelled edge / at x mm: the wrong read review 1 found possible in the first draft (allowable that already
              contains the hole, compared with a strain that also contains it)
Writes data/results/hole_size.json. Entry point: python score_hole_size.py
"""
from __future__ import annotations

import cfrplib as c

CASES = c.load_cases()
D = CASES["design"]
H = CASES["hole_size"]
PLAN_N = CASES["coupon_plan"]["n_per_type"]


def value(base, basis, coverage, n_override):
    mean = c.val(base + ".mean")
    if basis == "mean":
        return mean
    n = n_override or int(c.val(base + ".n"))
    return c.design_value(mean, c.val(base + ".cv"), n, D["cv_floor"], coverage)


def field_ratio(d, w, x, kt):
    """Stress x in from the hole edge over the gross stress (the inverse of the point-stress strength ratio at distance x)."""
    if x <= 0.0:
        return kt * c.finite_width_factor(d, w)
    return 1.0 / c.point_stress_ratio(d, w, x, kt)


def score(basis, coverage=None, n_override=None):
    kt = H["kt_inf"]
    un, oh = value(H["unnotched"], basis, coverage, n_override), value(H["coupon"], basis, coverage, n_override)
    dc, wc = c.val(H["coupon"] + ".d"), c.val(H["coupon"] + ".w")
    d0 = c.fit_d0(dc, wc, kt, c.val(H["coupon"] + ".mean") / c.val(H["unnotched"] + ".mean"))   # fitted on means, always
    rows = []
    for base in H["others"]:
        d, w, meas = c.val(base + ".d"), c.val(base + ".w"), c.val(base + ".mean")
        standoff = un * c.point_stress_ratio(d, w, d0, kt)
        r = {"nominal": meas / oh, "stand-off": meas / standoff, "combined": meas / (oh if d <= dc else standoff),
             "peak": meas / (un / (kt * c.finite_width_factor(d, w)))}
        rows.append({"id": base, "hole_mm": d, "width_mm": w, "measured_MPa": meas, "r": r})
    return {"d0_mm": d0, "coupon_hole_mm": dc, "cases": rows,
            "range": {k: [min(x["r"][k] for x in rows), max(x["r"][k] for x in rows)] for k in rows[0]["r"]},
            "below_1": {k: sum(1 for x in rows if x["r"][k] < 1.0) for k in rows[0]["r"]},
            "above_2": {k: sum(1 for x in rows if x["r"][k] > 2.0) for k in rows[0]["r"]}}


def wrong_read(coverage):
    """The first draft's possible misreading, on the coupon's own hole: open-hole design value against the strain x in from the edge."""
    kt = H["kt_inf"]
    oh_mean, oh = c.val(H["coupon"] + ".mean"), value(H["coupon"], "design", coverage, None)
    dc, wc = c.val(H["coupon"] + ".d"), c.val(H["coupon"] + ".w")
    return {f"{x:g} mm": oh_mean / oh * field_ratio(dc, wc, x, kt) for x in H["read_offsets_mm"]}


def main():
    out = {"mean": score("mean"), "design": {}, "open_hole_value_read_in_the_hole_field": {}}
    for cov in D["coverages"]:
        out["design"][f"{cov:.2f}"] = {"published counts": score("design", cov, None), f"plan count ({PLAN_N})": score("design", cov, PLAN_N)}
        out["open_hole_value_read_in_the_hole_field"][f"{cov:.2f}"] = wrong_read(cov)
    c.write_result("hole_size.json", out)
    m = out["mean"]
    print("d0 fitted from the 6.35 mm coupon:", round(m["d0_mm"], 3), "mm")
    for row in m["cases"]:
        print(f"  hole {row['hole_mm']:6.3f}  measured {row['measured_MPa']:.0f}  " + "  ".join(f"{k} {v:.2f}" for k, v in row["r"].items()))
    for cov, modes in out["design"].items():
        for mode, s in modes.items():
            print(f"design {cov} {mode}: " + "  ".join(f"{k} {v[0]:.2f}-{v[1]:.2f} (<1: {s['below_1'][k]}, >2: {s['above_2'][k]})" for k, v in s["range"].items()))
    print("wrong read:", {cov: {k: round(v, 2) for k, v in d.items()} for cov, d in out["open_hole_value_read_in_the_hole_field"].items()})


if __name__ == "__main__":
    main()
