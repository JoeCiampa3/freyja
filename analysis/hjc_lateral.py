"""analysis/hjc_lateral.py (adr-0039): the hip joint centre's lateral offset from the midplane for a woman of Freyja's stature, from
Hara et al. 2016's raw CT data (data/hip/sources/hara2016.yaml), and where each candidate value sits in that population.

Method. The 60 skeletally mature women (16 to 40 years), the bilateral mean of hjc_y per subject (the paper's Table 1 convention), ordinary
least squares on height. Height is the predictor because Freyja's stature is a specification (1700 mm, no input error); the supplement reports
height predicted as well as leg length did. The 95% intervals use Student's t with n - 2 degrees of freedom: the confidence interval of the
conditional mean (the design value for a representative woman) and the prediction interval (one woman: the inter-individual spread).

Candidates, each read from where it lives, never retyped from a memo:
  sheet_dumas_scaled     Dumas 2007 Table 1's 88 mm (the snapshot's source landmark) times the pelvis factor: the model's value before adr-0039
  model                  the model's value, |thigh_right_pos_y| in the snapshot (87.8 mm since adr-0039)
  mesh_section_centroid  the right-half section centroid at the HJC plane, once called the "mesh HJC" (adr-0039 D3; data/envelope/hip_registration.json)
  harrington_on_dumas    Harrington 2007's single-variable ML equation, 0.33 PW + 7.3 mm, on the sheet's inter-ASIS width (Dumas LASIS x 2 x k)
For each: its distance from the regression at 1700 mm in residual standard deviations. Harrington's mean bias on these 60 women is reported
beside it, as information.

`python analysis/hjc_lateral.py` writes data/hip/hjc_lateral.json and prints it.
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
HIP_REPORT = "data/envelope/hip_registration.json"
OUT = "data/hip/hjc_lateral.json"

DESIGN_STATURE_MM = 1700.0            # 'BSIP Reference'!B2, the stature target (also snapshot-free: a specification, not a measurement)
DUMAS_PELVIS_LENGTH_MM = 107.0        # Dumas 2007 female pelvis length, unscaled; the pelvis factor k is pelvis_length / this (ADR 0038 item 2)
HARRINGTON_ML = (0.33, 7.3)           # Harrington et al. 2007, single-variable ML equation: z = 0.33 PW + 7.3 mm (as the sheet's Joint Definitions row types it)


def _snapshot(path: Path) -> dict:
    with path.open(encoding="utf-8", newline="") as f:
        return {row[0]: row[1] for row in csv.reader(f) if row and not row[0].startswith("#")}


def _bilateral(rows):
    by = {}
    for r in rows:
        by.setdefault(r["key"], {})[r["side"]] = r
    keys = sorted(by)
    return keys, {k: by[k] for k in keys}


def compute(extract: dict, snapshot: dict | None = None, hip_report: dict | None = None) -> dict:
    snapshot = snapshot if snapshot is not None else _snapshot(ROOT / SNAPSHOT)
    hip_report = hip_report if hip_report is not None else json.loads((ROOT / HIP_REPORT).read_text(encoding="utf-8"))
    keys, by = _bilateral(extract["rows"])
    h = np.array([by[k]["R"]["height_mm"] for k in keys], float)
    y = np.array([(by[k]["R"]["hjc_y_mm"] + by[k]["L"]["hjc_y_mm"]) / 2.0 for k in keys], float)
    ia = np.array([by[k]["R"]["inter_asis_mm"] for k in keys], float)
    n = len(y)
    X = np.column_stack([np.ones(n), h])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ b
    s = float(np.sqrt(resid @ resid / (n - 2)))
    xtx_inv = np.linalg.inv(X.T @ X)
    x0 = np.array([1.0, DESIGN_STATURE_MM])
    lev = float(x0 @ xtx_inv @ x0)
    t = float(stats.t.ppf(0.975, n - 2))
    y0 = float(x0 @ b)

    k = float(snapshot["pelvis_length"]) * 1000.0 / DUMAS_PELVIS_LENGTH_MM
    pw = 2.0 * abs(float(snapshot["source_landmark_lasis_isb_z"])) * 1000.0 * k
    harrington_bias = float(np.mean(HARRINGTON_ML[0] * ia + HARRINGTON_ML[1] - y))
    cand = {
        "sheet_dumas_scaled": {"value_mm": abs(float(snapshot["source_landmark_hjc_dumas_isb_z"])) * 1000.0 * k,
                               "source": f"{SNAPSHOT}#source_landmark_hjc_dumas_isb_z, pelvis_length"},
        "model": {"value_mm": abs(float(snapshot["thigh_right_pos_y"])) * 1000.0, "source": f"{SNAPSHOT}#thigh_right_pos_y"},
        "mesh_section_centroid": {"value_mm": float(hip_report["hip_section_centroid_from_midline_mm"]),
                                  "source": f"{HIP_REPORT}#/hip_section_centroid_from_midline_mm"},
        "harrington_on_dumas": {"value_mm": HARRINGTON_ML[0] * pw + HARRINGTON_ML[1], "pw_mm": pw,
                                "source": f"{SNAPSHOT}#source_landmark_lasis_isb_z, pelvis_length"},
    }
    for c in cand.values():
        c["minus_regression_mm"] = c["value_mm"] - y0
        c["z_residual_sd"] = (c["value_mm"] - y0) / s
    return {
        "fit": {"n": n, "predictor": "height_mm", "response": "bilateral mean hjc_y_mm", "intercept_mm": float(b[0]),
                "slope_mm_per_mm": float(b[1]), "residual_sd_mm": s, "r": float(np.corrcoef(h, y)[0, 1]), "t975": t,
                "height_range_mm": [float(h.min()), float(h.max())], "height_mean_mm": float(h.mean()), "hjc_y_mean_mm": float(y.mean()),
                "left_minus_right_sd_mm": float(np.std([by[kk]["L"]["hjc_y_mm"] - by[kk]["R"]["hjc_y_mm"] for kk in keys], ddof=1))},
        "at_design_stature": {"stature_mm": DESIGN_STATURE_MM, "hjc_lateral_mm": y0, "inter_hjc_mm": 2.0 * y0,
                              "mean_ci95_half_mm": t * s * np.sqrt(lev), "prediction_pi95_half_mm": t * s * np.sqrt(1.0 + lev),
                              "per_50mm_height_bias_mm": float(b[1]) * 50.0},
        "candidates": cand,
        "harrington_ml_bias_on_these_women_mm": harrington_bias,
    }


def render(res: dict) -> str:
    out = {"generated_by": "python analysis/hjc_lateral.py; do not edit, rerun", "inputs": [EXTRACT, SNAPSHOT, HIP_REPORT]}
    out.update(json.loads(json.dumps(res), parse_float=lambda v: round(float(v), 6)))
    return json.dumps(out, indent=1, sort_keys=True) + "\n"


def main() -> int:
    extract = yaml.safe_load((ROOT / EXTRACT).read_text(encoding="utf-8"))
    text = render(compute(extract))
    (ROOT / OUT).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / OUT).write_text(text, encoding="utf-8", newline="\n")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
