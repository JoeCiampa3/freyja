"""analysis/hjc_lateral.py (adr-0039): the hip joint centre's lateral offset from Hara et al. 2016's raw CT data.

The extract (data/hip/sources/hara2016.yaml) reproduces the paper's own Table 1 group means, so a typing error shows; the fit's closed form
equals numpy's least squares; the committed data/hip/hjc_lateral.json is what the generator writes; a mutated extract moves the result."""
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


hl = _load("hjc_lateral")
EXTRACT = yaml.safe_load((ROOT / hl.EXTRACT).read_text(encoding="utf-8"))


def test_the_extract_is_the_sixty_skeletally_mature_women_both_sides():
    rows = EXTRACT["rows"]
    assert len(rows) == 120
    keys = {r["key"] for r in rows}
    assert len(keys) == 60
    assert {(r["key"], r["side"]) for r in rows} == {(k, s) for k in keys for s in ("R", "L")}
    assert sorted(sum(1 for k in keys if k // 1000 == g) for g in (2, 3)) == [30, 30]
    assert all(r["age_group"] == r["key"] // 1000 for r in rows)


@pytest.mark.parametrize("group, table1", [
    # Hara 2016 Supplementary Table 1 (PDF page 2), rows F2 and F3: mean height (cm), HJC x, y, z, IA, TPW, PD, LL (mm), bilateral means
    (2, {"height_cm": 163, "hjc_x_mm": -46, "hjc_y_mm": 83, "hjc_z_mm": -78, "inter_asis_mm": 211, "total_pelvic_width_mm": 255,
         "pelvic_depth_mm": 142, "leg_length_mm": 847}),
    (3, {"hjc_x_mm": -45, "hjc_y_mm": 87, "hjc_z_mm": -76, "inter_asis_mm": 224, "total_pelvic_width_mm": 270,
         "pelvic_depth_mm": 143, "leg_length_mm": 845}),
])
def test_the_extract_reproduces_the_papers_table_1_group_means(group, table1):
    rows = [r for r in EXTRACT["rows"] if r["age_group"] == group]
    for col, want in table1.items():
        if col == "height_cm":
            got = np.mean([r["height_mm"] for r in rows if r["side"] == "R"]) / 10.0
        else:
            got = np.mean([r[col] for r in rows])
        assert abs(got - want) <= 0.5 + 1e-9, (group, col, got, want)


def test_the_adult_womens_height_differs_from_table_1_by_more_than_rounding():
    # A finding, pinned rather than tolerated: the 30 adult women's heights in the data set average 1628.3 mm, Table 1 prints 162 cm. Every
    # other F3 column matches to rounding, and the heights are whole centimetres, so it is not an extraction error (adr-0039, Context).
    h = [r["height_mm"] for r in EXTRACT["rows"] if r["age_group"] == 3 and r["side"] == "R"]
    assert np.mean(h) == pytest.approx(1628.333333, abs=1e-5)


def test_the_fit_is_ordinary_least_squares_on_the_bilateral_mean():
    res = hl.compute(EXTRACT)
    by = {}
    for r in EXTRACT["rows"]:
        by.setdefault(r["key"], {})[r["side"]] = r
    h = np.array([v["R"]["height_mm"] for v in by.values()], float)
    y = np.array([(v["R"]["hjc_y_mm"] + v["L"]["hjc_y_mm"]) / 2 for v in by.values()], float)
    b, *_ = np.linalg.lstsq(np.column_stack([np.ones_like(h), h]), y, rcond=None)
    assert res["fit"]["intercept_mm"] == pytest.approx(b[0], abs=1e-9)
    assert res["fit"]["slope_mm_per_mm"] == pytest.approx(b[1], abs=1e-12)
    assert res["fit"]["n"] == 60
    assert res["at_design_stature"]["stature_mm"] == hl.DESIGN_STATURE_MM == 1700.0
    assert res["at_design_stature"]["hjc_lateral_mm"] == pytest.approx(b[0] + b[1] * 1700.0, abs=1e-9)


def test_the_result_and_its_intervals_are_the_numbers_adr_0039_quotes():
    res = hl.compute(EXTRACT)["at_design_stature"]
    assert round(res["hjc_lateral_mm"], 1) == 87.8
    assert round(res["mean_ci95_half_mm"], 1) == 1.4
    assert round(res["prediction_pi95_half_mm"], 1) == 7.5
    sheet = hl.compute(EXTRACT)["candidates"]
    assert round(sheet["sheet_dumas_scaled"]["z_residual_sd"], 2) == 1.26     # k 1.050687 (memo 172b); 1.27: Dumas 88 mm x k 1.051120 (memo 113b); 1.31 at k 1.052736 (memo 104b); 1.35 at k 1.05439 (adr-0040 D6); adr-0039 quotes 1.26 at k 1.0504
    assert round(sheet["mesh_section_centroid"]["z_residual_sd"], 2) == -3.21
    assert round(sheet["model"]["value_mm"], 1) == 87.8                     # the sheet carries adr-0039's value


def test_a_mutated_extract_moves_the_result():
    bad = copy.deepcopy(EXTRACT)
    bad["rows"][0]["hjc_y_mm"] += 10.0
    assert hl.compute(bad)["at_design_stature"]["hjc_lateral_mm"] != hl.compute(EXTRACT)["at_design_stature"]["hjc_lateral_mm"]


def test_the_committed_result_is_what_the_generator_writes():
    committed = json.loads((ROOT / hl.OUT).read_text(encoding="utf-8"))
    assert committed == json.loads(hl.render(hl.compute(EXTRACT)))
