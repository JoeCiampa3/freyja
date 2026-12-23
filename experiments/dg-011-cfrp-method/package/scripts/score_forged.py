"""Score the forged-carbon rules on Feraboli et al. 2009 (chopped prepreg chips, compression moulded).

r = measured mean / predicted, on mean and on design inputs. Writes data/results/forged.json. Entry point: python score_forged.py

Rules, each predicting the gross-section failure stress of a strip with a hole from coupons without (and, for F1n, with) a hole:
  F0  metal habit: unnotched strength over the full isotropic Kt (3) with the finite-width factor
  F1  net section: unnotched strength times (1 - d/w)
  F1n net section with a notched coupon: the allowable is the smaller of the unnotched strength and the net-section strength of
      the coupon with the largest hole-over-width tested; prediction = allowable times (1 - d/w)
  F2  point stress with the paper's own d0 (tension only; the paper gives no compression d0)
"""
from __future__ import annotations

import math
import re

import cfrplib as c

CASES = c.load_cases()
D = CASES["design"]
F = CASES["forged"]
SRC = F["source"]


def fam(test, letter):
    base = f"{SRC}.{test}.{letter}"
    cond = c._E[base + ".mean"]["condition"] if c._E else None
    return base, cond


def strength(test, letter, basis):
    base = f"{SRC}.{test}.{letter}"
    mean = c.val(base + ".mean")
    if basis == "mean":
        return mean
    n = D.get("n_override") or int(c.val(base + ".n"))     # score_coverage.py sets the override to the plan's coupon count
    return c.design_value(mean, c.val(base + ".cv"), n, D["cv_floor"], D["coverage"])


def geometry(test, letter):
    cond = c.load_entries()[f"{SRC}.{test}.{letter}.mean"]["condition"]
    t = float(re.search(r"thickness ([\d.]+) mm", cond).group(1))
    w = float(re.search(r"width ([\d.]+) mm", cond).group(1))
    m = re.search(r"hole ([\d.]+) mm", cond)
    d = float(m.group(1)) if m else 0.0
    if letter in F["geometry"]:
        g = F["geometry"][letter]
        if abs(g["d"] - d) > 0.11 or abs(g["w"] - w) > 0.01:   # the paper prints 12.6 and 12.7 for the same hole
            raise ValueError(f"family {letter}: cases.yaml {g} against the entry's condition d={d} w={w}")
    return t, w, d


def compute():
    rows, fitted = [], {}
    for sense, un, oh, coupon, ref in (("T", "UNT", "OHT", F["coupon_tension"], F["notch_reference_tension"]),
                                       ("C", "UNC", "OHC", F["coupon_compression"], F["notch_reference_compression"])):
        _, wr, dr = geometry(oh, ref)
        d0_fit = c.fit_d0(dr, wr, 3.0, c.val(f"{SRC}.{oh}.{ref}.mean") / c.val(f"{SRC}.{un}.{coupon}.mean"))
        fitted[sense] = d0_fit
        for letter in F["open_hole_tension" if sense == "T" else "open_hole_compression"]:
            t, w, d = geometry(oh, letter)
            meas = c.val(f"{SRC}.{oh}.{letter}.mean")
            r = {}
            for basis in ("mean", "design"):
                s0 = strength(un, coupon, basis)
                net_ref = strength(oh, ref, basis) / (1.0 - dr / wr)
                r[f"F0 full Kt|{basis}"] = meas / (s0 / (3.0 * c.finite_width_factor(d, w)))
                r[f"F1 net section|{basis}"] = meas / (s0 * (1.0 - d / w))
                r[f"F1n net section, notched coupon|{basis}"] = meas / (min(s0, net_ref) * (1.0 - d / w))
                if d0_fit:
                    r[f"F2n point stress, d0 from the notched coupon|{basis}"] = meas / (s0 * c.point_stress_ratio(d, w, d0_fit, 3.0))
                if sense == "T":
                    d0 = c.val(f"{SRC}.point-stress-d0")
                    r[f"F2 point stress, paper d0|{basis}"] = meas / (s0 * c.point_stress_ratio(d, w, d0, 3.0))
            rows.append({"test": oh, "family": letter, "thickness_mm": t, "width_mm": w, "hole_mm": d, "measured_MPa": meas, "r": r,
                         "calibration": {"F1n net section, notched coupon": letter == ref,
                                         "F2n point stress, d0 from the notched coupon": letter == ref}})
        # unnotched strips of other thickness and width, predicted from the one coupon family
        for letter in F["unnotched_tension" if sense == "T" else "unnotched_compression"]:
            if letter == coupon:
                continue
            t, w, _ = geometry(un, letter)
            meas = c.val(f"{SRC}.{un}.{letter}.mean")
            r = {}
            for basis in ("mean", "design"):
                s0 = strength(un, coupon, basis)
                net_ref = strength(oh, ref, basis) / (1.0 - dr / wr)
                r[f"F1 net section|{basis}"] = meas / s0
                r[f"F1n net section, notched coupon|{basis}"] = meas / min(s0, net_ref)
            rows.append({"test": un, "family": letter, "thickness_mm": t, "width_mm": w, "hole_mm": 0.0, "measured_MPa": meas, "r": r,
                         "calibration": {}})
    summary = {}
    for row in rows:
        for key, r in row["r"].items():
            name, basis = key.split("|")
            if row["calibration"].get(name):
                continue
            kind = "hole" if row["hole_mm"] else "no hole, other thickness or width"
            s = summary.setdefault(f"{name}|{basis}|{row['test'][-1]}|{kind}", {"n": 0, "min": math.inf, "max": 0.0, "below_1": [], "above_2": []})
            s["n"] += 1
            s["min"], s["max"] = min(s["min"], r), max(s["max"], r)
            label = f"{row['test']} {row['family']} t{row['thickness_mm']} w{row['width_mm']} d{row['hole_mm']}"
            if r < 1.0:
                s["below_1"].append(f"{label} {r:.2f}")
            if r > 2.0:
                s["above_2"].append(f"{label} {r:.2f}")
    for s in summary.values():
        s["S1"], s["S2"] = not s["below_1"], not s["above_2"]
    # scatter and the flexure trap
    cvs = [c.val(k) for k in c.load_entries() if k.startswith(SRC + ".") and k.endswith(".cv") and ".modulus" not in k]
    flex_over_tension = c.val("hexcel-hexmci-m77.flexure") / c.val("hexcel-hexmci-m77.tension")
    out = {"cases": rows, "summary": summary, "d0_fitted_mm": fitted, "d0_paper_tension_mm": c.val(f"{SRC}.point-stress-d0"),
           "strength_cv": {"n_families": len(cvs), "min": min(cvs), "max": max(cvs), "median": sorted(cvs)[len(cvs) // 2]},
           "flexure_over_tension_hexmc_datasheet": flex_over_tension,
           "thin_over_reference_tension": c.val(f"{SRC}.UNT.D.mean") / c.val(f"{SRC}.UNT.A.mean"),
           "thin_cv": c.val(f"{SRC}.UNT.D.cv"),
           "home_made_tension_MPa": c.val("easycomposites-forged.tension"),
           "home_made_over_feraboli": c.val("easycomposites-forged.tension") / c.val(f"{SRC}.UNT.A.mean")}
    return out


def main():
    out = compute()
    summary = out["summary"]
    c.write_result("forged.json", out)
    for key in sorted(summary):
        s = summary[key]
        print(f"{key:70s} n={s['n']:2d} min={s['min']:.2f} max={s['max']:.2f} S1={'pass' if s['S1'] else 'FAIL'} S2={'pass' if s['S2'] else 'FAIL'}"
              f" {s['below_1'] if s['below_1'] else ''}")
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in out.items() if k not in ("cases", "summary")})


if __name__ == "__main__":
    main()
