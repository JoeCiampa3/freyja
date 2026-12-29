"""analysis/cage_cover.py (memo 109): the rule that moves the ribcage wall nearer the skin, on synthetic rays, and the committed output's
link to the fit it starts from. The geometry run itself needs the gitignored fitted meshes, so no test runs it."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

import cage_cover as cc  # noqa: E402

AXILLA = 1294.0
DEG = np.array([0.0, 30.0, 90.0, 150.0, 180.0, -90.0])
R_HULL = np.full(6, 100.0)
R_SKIN = np.full(6, 135.0)
FAR = np.full(6, np.inf)


def moved(cover, y=1150.0, r_hull=R_HULL, r_skin=R_SKIN, r_girdle=FAR, r_spine=None, r_inner=None):
    return cc.moved_radius(r_hull, r_skin, DEG, y, cover, AXILLA, r_girdle, r_spine, r_inner)


def test_a_cover_puts_the_wall_that_far_under_the_skin():
    # skin 135, cover 10: wall at 125
    assert moved(10.0).tolist() == [125.0] * 6


def test_the_wall_stops_at_the_inner_skin():
    inner = np.array([128.0, 128.0, 124.0, 128.0, 126.0, 95.0])
    assert moved(7.0, r_inner=inner).tolist() == [128.0, 128.0, 124.0, 128.0, 126.0, 100.0]


def test_a_cover_deeper_than_the_fit_moves_nothing():
    assert moved(40.0).tolist() == [100.0] * 6


def test_the_breasts_hold_their_rays_only_at_breast_height():
    at = moved(10.0, y=1250.0)
    assert at.tolist() == [125.0, 100.0, 125.0, 125.0, 125.0, 125.0]      # 30 deg is in 10 to 80 deg
    assert moved(10.0, y=1310.0)[1] == 125.0


def test_above_the_axilla_the_shoulder_sectors_hold():
    assert moved(10.0, y=1310.0).tolist() == [125.0, 125.0, 100.0, 125.0, 125.0, 100.0]


def test_a_girdle_bone_stops_the_wall_short_and_a_vertebra_at_the_bone():
    g = np.array([np.inf, np.inf, 118.0, np.inf, np.inf, np.inf])
    v = np.array([np.inf, np.inf, np.inf, np.inf, 110.0, np.inf])
    out = moved(10.0, r_girdle=g, r_spine=v)
    assert out[2] == 118.0 - cc.GIRDLE_GAP_MM and out[4] == 110.0


def test_the_wall_never_moves_inward():
    g = np.array([np.inf, np.inf, 90.0, np.inf, np.inf, np.inf])
    assert moved(10.0, r_girdle=g)[2] == 100.0


def test_a_missed_ray_keeps_the_fitted_wall():
    rs = R_SKIN.copy()
    rs[0] = np.nan
    assert moved(10.0, r_skin=rs)[0] == 100.0


def test_the_published_profile_by_region():
    p = cc.PROFILE
    assert cc.cover_at(np.array([0.0, 45.0, 46.0, 120.0, 121.0, -170.0]), p).tolist() == [
        p["front_mm"], p["front_mm"], p["side_mm"], p["side_mm"], p["back_mm"], p["back_mm"]]


def test_the_committed_output_starts_from_the_committed_fit():
    cover = json.loads((ROOT / cc.OUT_JSON).read_text(encoding="utf-8"))
    fit = json.loads((ROOT / cc.FIT_JSON).read_text(encoding="utf-8"))
    base = fit["fits"][cover["rule"]]["volumes"]["thorax"]
    assert cover["ribcage_fit_inputs"] == fit["inputs"]
    for t in cc.FRAMES_MM:
        f = cover["cover"]["fitted"]["volumes"][f"t{t}"]
        assert f["cavity_l"] == base[f"cavity_t{t}_l"] and f["outside_cage_l"] == base["outside_cage_l"]
    for k, v in cover["cover"].items():           # room moves between the zones; the thorax does not grow
        for t in cc.FRAMES_MM:
            x = v["volumes"][f"t{t}"]
            assert x["cage_enclosure_l"] + x["outside_cage_l"] == pytest.approx(base["cage_enclosure_l"] + base["outside_cage_l"], abs=2e-4)


# ---- memo 109b: the outer band's regions (Joe, 2026-12-11: keep the shoulder, breast, back and rib-cover distinction)

@pytest.mark.parametrize("y, deg, want", [
    (1250.0, 30.0, "breast"), (1250.0, -60.0, "breast"), (1310.0, 30.0, "rib_cover"),      # the breast rows end at 1300
    (1310.0, 90.0, "shoulder"), (1310.0, -120.0, "shoulder"), (1250.0, 90.0, "rib_cover"),  # above the axilla only
    (1250.0, 170.0, "back"), (1220.0, 170.0, "rib_cover"),                                  # back from the scapula's lowest point
    (1310.0, 140.0, "back"), (1150.0, 0.0, "rib_cover"),
])
def test_the_outer_band_regions(y, deg, want):
    assert cc.region_of(y, np.array([deg]), AXILLA, 1233.0)[0] == want


def test_every_cover_splits_its_outer_band_into_the_four_regions_exactly():
    cover = json.loads((ROOT / cc.OUT_JSON).read_text(encoding="utf-8"))
    assert "7" in cover["cover"]
    for k, v in cover["cover"].items():
        r = v["regions_l"]
        assert sorted(r) == sorted(cc.REGIONS)
        assert sum(r.values()) == pytest.approx(v["volumes"]["t0"]["outside_cage_l"], abs=2e-4), k
