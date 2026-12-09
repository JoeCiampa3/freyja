"""analysis/hjc_ap.py (adr-0039 follow-on, memo 97): the hip joint centre's anterior-posterior (AP) and vertical position for a woman of
Freyja's stature, from Hara et al. 2016's raw CT data (data/hip/sources/hara2016.yaml), against the model's Dumas 2007 values.

adr-0039 D1 changed only the lateral coordinate and kept Dumas 2007 Table 1 (scaled by k) for AP and vertical. This puts a number with an
error bar beside those two. Report only: nothing in the model changes here (CLAUDE.md rule 3).

Frames. Hara's supplement gives the HJC from the mid-point of the two ASIS, with the pelvis's transverse plane containing the ASIS and PSIS,
x anterior (negative posterior), z up. Dumas 2007 Table 1 gives the HJC and the ASIS from the lumbosacral joint in the ISB pelvis frame,
x anterior, y up; its RASIS and MPSIS share y = -13 mm, so the ASIS-PSIS plane is its transverse plane too. The Dumas HJC from the ASIS
midpoint is therefore (HJC - RASIS) in x and y, times the pelvis factor k (ADR 0038, re-closed by adr-0040 D6). Both are tilt-independent.

Method, as analysis/hjc_lateral.py: the 60 skeletally mature women, the bilateral mean per subject, ordinary least squares on height,
Student's t with n - 2 degrees of freedom. Height is the predictor because Freyja's stature is a specification (1700 mm).

Pelvic depth is reported beside it as information: Hara's `pelvic_depth_mm` against Dumas's RASIS-to-MPSIS x distance times k. Hara's
paper (Table 1) defines pelvic depth as the distance from the ASIS midpoint to the PSIS midpoint, so the two are the same quantity (adr-0047).

`python analysis/hjc_ap.py` writes data/hip/hjc_ap.json and prints it.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
EXTRACT = "data/hip/sources/hara2016.yaml"
SNAPSHOT = "params/snapshot.csv"
OUT = "data/hip/hjc_ap.json"

DESIGN_STATURE_MM = 1700.0            # 'BSIP Reference'!B2, the stature target
DUMAS_PELVIS_LENGTH_MM = 107.0        # Dumas 2007 female pelvis length, unscaled; k = pelvis_length / this (ADR 0038 item 2)
MEMO95_LJC_THRESHOLD_MM = 20.0        # memo 95: an anatomical hip line that moves the LJC by more than this would change record 0040's conclusion


def _snapshot(path: Path) -> dict:
    with path.open(encoding="utf-8", newline="") as f:
        return {row[0]: row[1] for row in csv.reader(f) if row and not row[0].startswith("#")}


def _fit(h, y, col):
    n = len(y)
    X = np.column_stack([np.ones(n), h])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ b
    s = float(np.sqrt(resid @ resid / (n - 2)))
    x0 = np.array([1.0, DESIGN_STATURE_MM])
    lev = float(x0 @ np.linalg.inv(X.T @ X) @ x0)
    t = float(stats.t.ppf(0.975, n - 2))
    return {"n": n, "predictor": "height_mm", "response": col, "intercept_mm": float(b[0]), "slope_mm_per_mm": float(b[1]), "residual_sd_mm": s,
            "r": float(np.corrcoef(h, y)[0, 1]), "mean_mm": float(y.mean()), "sd_mm": float(y.std(ddof=1)),
            "at_design_stature_mm": float(x0 @ b), "mean_ci95_half_mm": t * s * np.sqrt(lev), "prediction_pi95_half_mm": t * s * np.sqrt(1.0 + lev)}


def compute(extract: dict, snapshot: dict | None = None) -> dict:
    snapshot = snapshot if snapshot is not None else _snapshot(ROOT / SNAPSHOT)
    by = {}
    for r in extract["rows"]:
        by.setdefault(r["key"], {})[r["side"]] = r
    keys = sorted(by)
    h = np.array([by[k]["R"]["height_mm"] for k in keys], float)
    mean = lambda col: np.array([(by[k]["R"][col] + by[k]["L"][col]) / 2.0 for k in keys], float)
    fits = {"ap": _fit(h, mean("hjc_x_mm"), "hjc_x_mm"), "vertical": _fit(h, mean("hjc_z_mm"), "hjc_z_mm"), "pelvic_depth": _fit(h, mean("pelvic_depth_mm"), "pelvic_depth_mm")}

    g = lambda key: float(snapshot[key]) * 1000.0
    k = g("pelvis_length") / DUMAS_PELVIS_LENGTH_MM
    dumas = {"ap_mm": (g("source_landmark_hjc_dumas_isb_x") - g("source_landmark_rasis_isb_x")) * k,
             "vertical_mm": (g("source_landmark_hjc_dumas_isb_y") - g("source_landmark_rasis_isb_y")) * k,
             "source": f"{SNAPSHOT}#source_landmark_hjc_dumas_isb_x/y, source_landmark_rasis_isb_x/y, pelvis_length"}
    # the model: its HJC from its pelvis origin (the LJC), and the ASIS from the LJC as Dumas scaled (the model has no ASIS of its own)
    model = {"ap_mm": g("thigh_right_pos_x") - g("source_landmark_rasis_isb_x") * k, "vertical_mm": g("thigh_right_pos_z") - g("source_landmark_rasis_isb_y") * k,
             "source": f"{SNAPSHOT}#thigh_right_pos_x/z, with the Dumas RASIS times k"}
    for c in (dumas, model):
        for ax in ("ap", "vertical"):
            f = fits[ax]
            c[f"{ax}_minus_regression_mm"] = c[f"{ax}_mm"] - f["at_design_stature_mm"]
            c[f"{ax}_z_residual_sd"] = c[f"{ax}_minus_regression_mm"] / f["residual_sd_mm"]
    depth = (g("source_landmark_rasis_isb_x") - g("source_landmark_mpsis_isb_x")) * k
    pd_ratio = mean("hjc_x_mm") / mean("pelvic_depth_mm")
    return {
        "k_pelvis": k,
        "fits": fits,
        "candidates": {"dumas_scaled": dumas, "model": model},
        # the hip line moves back by the AP difference if the HJC took Hara's AP and the LJC and ASIS stayed Dumas's: the LJC then sits this much further ahead of the hip line
        "ljc_shift_if_hara_ap_mm": dumas["ap_mm"] - fits["ap"]["at_design_stature_mm"],
        "pelvic_depth": {"dumas_scaled_asis_to_psis_mm": depth, "hara_at_design_stature_mm": fits["pelvic_depth"]["at_design_stature_mm"],
                         "hara_residual_sd_mm": fits["pelvic_depth"]["residual_sd_mm"],
                         "hara_hjc_ap_over_depth": {"mean": float(pd_ratio.mean()), "sd": float(pd_ratio.std(ddof=1))},
                         "dumas_hjc_ap_over_depth": dumas["ap_mm"] / depth,
                         "caveat": "same definition in both: Hara 2016 Table 1 defines pelvic depth as ASIS midpoint to PSIS midpoint (CT bone), Dumas's is RASIS to MPSIS; the difference is real (adr-0047)"},
    }


def render(res: dict) -> str:
    out = {"generated_by": "python analysis/hjc_ap.py; do not edit, rerun", "inputs": [EXTRACT, SNAPSHOT]}
    out.update(json.loads(json.dumps(res), parse_float=lambda v: round(float(v), 6)))
    return json.dumps(out, indent=1, sort_keys=True) + "\n"


def main() -> int:
    extract = yaml.safe_load((ROOT / EXTRACT).read_text(encoding="utf-8"))
    text = render(compute(extract))
    (ROOT / OUT).write_text(text, encoding="utf-8", newline="\n")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
