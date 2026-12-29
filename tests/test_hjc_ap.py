"""analysis/hjc_ap.py (adr-0039 follow-on, memo 97): the hip joint centre's anterior-posterior and vertical position from Hara et al. 2016's raw
CT data, against the model's Dumas 2007 values in the same ASIS-midpoint frame.

The fits' closed form equals numpy's least squares on the bilateral means; the Dumas candidate is the snapshot's source landmarks moved to the
ASIS midpoint and scaled by k; the committed data/hip/hjc_ap.json is what the generator writes; a mutated extract moves the result."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "analysis" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


ap = _load("hjc_ap")
EXTRACT = yaml.safe_load((ROOT / ap.EXTRACT).read_text(encoding="utf-8"))


def _bilateral(col):
    by = {}
    for r in EXTRACT["rows"]:
        by.setdefault(r["key"], {})[r["side"]] = r
    h = np.array([v["R"]["height_mm"] for v in by.values()], float)
    return h, np.array([(v["R"][col] + v["L"][col]) / 2 for v in by.values()], float)


@pytest.mark.parametrize("axis,col", [("ap", "hjc_x_mm"), ("vertical", "hjc_z_mm")])
def test_each_fit_is_ordinary_least_squares_on_the_bilateral_mean(axis, col):
    res = ap.compute(EXTRACT)["fits"][axis]
    h, y = _bilateral(col)
    b, *_ = np.linalg.lstsq(np.column_stack([np.ones_like(h), h]), y, rcond=None)
    assert res["n"] == 60 and res["response"] == col
    assert res["intercept_mm"] == pytest.approx(b[0], abs=1e-9) and res["slope_mm_per_mm"] == pytest.approx(b[1], abs=1e-12)
    assert res["at_design_stature_mm"] == pytest.approx(b[0] + b[1] * 1700.0, abs=1e-9)


def test_the_dumas_candidate_is_the_source_landmark_from_the_asis_midpoint_times_k():
    res = ap.compute(EXTRACT)
    k = res["k_pelvis"]
    assert k == pytest.approx(1.05069, abs=5e-5)                                         # adr-0040 D6, re-closed at the abdomen tilt 3.4 (record 0048 D3; memo 113b); 1.05274 at 11.9 (memo 104b); 1.05439 before
    d = res["candidates"]["dumas_scaled"]
    assert d["ap_mm"] == pytest.approx((54 - 87) * k, abs=1e-9)                            # Dumas 2007 Table 1: HJC x 54, RASIS x 87 (ISB, mm)
    assert d["vertical_mm"] == pytest.approx((-93 + 13) * k, abs=1e-9)                     # HJC y -93, RASIS y -13: the ASIS-PSIS plane is Dumas's transverse plane, as Hara's is
    assert res["candidates"]["model"]["ap_mm"] == pytest.approx(res["fits"]["ap"]["at_design_stature_mm"], abs=0.01)   # the model carries Hara's AP at 1700 mm, -48.26 (adr-0047 D1; was the Dumas -34.795 of adr-0039 D1, -13.465)
    assert res["candidates"]["model"]["vertical_mm"] == pytest.approx(d["vertical_mm"], abs=0.01)                       # and still the Dumas vertical (adr-0039 D1; adr-0047 moves only the AP)


def test_the_numbers_memo_97_quotes():
    res = ap.compute(EXTRACT)
    f, d = res["fits"], res["candidates"]["dumas_scaled"]
    assert round(f["ap"]["at_design_stature_mm"], 1) == -48.3 and round(f["ap"]["residual_sd_mm"], 2) == 5.60
    assert round(f["vertical"]["at_design_stature_mm"], 1) == -80.1 and round(f["vertical"]["residual_sd_mm"], 2) == 5.23
    assert round(d["ap_minus_regression_mm"], 1) == 13.6 and round(d["ap_z_residual_sd"], 2) == 2.43     # 2.42 at k 1.051120; 13.5 / 2.41 at k 1.052736 (memo 104b); 2.40 at k 1.05439; 13.573 / 2.423 at k 1.051120 (memo 113b)
    assert round(d["vertical_minus_regression_mm"], 1) == -3.9                            # -4.202 at k 1.05439; -80 k = -84.219 at k 1.052736 (memo 104b): -4.070; -84.090 at k 1.051120 (memo 113b): -3.940
    assert round(res["ljc_shift_if_hara_ap_mm"], 1) == 13.6 < ap.MEMO95_LJC_THRESHOLD_MM     # 13.5 at k 1.052736 (memo 104b); 13.573 at k 1.051120 (memo 113b)


def test_the_pelvic_depth_comparison_is_reported_with_its_definition_caveat():
    res = ap.compute(EXTRACT)["pelvic_depth"]
    assert res["dumas_scaled_asis_to_psis_mm"] == pytest.approx((87 + 108) * ap.compute(EXTRACT)["k_pelvis"], abs=1e-9)
    assert round(res["hara_at_design_stature_mm"], 1) == 147.5
    assert "definition" in res["caveat"]


def test_a_mutated_extract_moves_the_result():
    bad = copy.deepcopy(EXTRACT)
    bad["rows"][0]["hjc_x_mm"] += 10.0
    assert ap.compute(bad)["fits"]["ap"]["at_design_stature_mm"] != ap.compute(EXTRACT)["fits"]["ap"]["at_design_stature_mm"]


def test_the_committed_result_is_what_the_generator_writes():
    committed = json.loads((ROOT / ap.OUT).read_text(encoding="utf-8"))
    assert committed == json.loads(ap.render(ap.compute(EXTRACT)))
