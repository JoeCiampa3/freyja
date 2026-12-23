"""Memo 147: cable life and bearings for the current (round 3) and the moved-in (memo 144, 12 mm pick) cable positions."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

GOAL = Path(__file__).resolve().parents[1]
SCRIPT = GOAL / "memo147" / "scripts" / "cable_life.py"
DATA = GOAL / "memo147" / "data" / "cable_life.json"


@pytest.fixture(scope="module")
def d():
    subprocess.run([sys.executable, str(SCRIPT)], check=True, capture_output=True)
    return json.loads(DATA.read_text(encoding="utf-8"))


def opt(d, name):
    return next(o for o in d["options"] if o["name"] == name)


def test_current_layout_reproduces_memo_137(d):
    o = opt(d, "current")
    assert o["sector_mm"]["back"] == pytest.approx(45.4, abs=0.05)
    assert o["sector_mm"]["front"] == pytest.approx(25.88, abs=0.05)
    assert o["rated_torque_nm"]["fe"] == pytest.approx(253, abs=1.0)
    assert o["rated_torque_nm"]["side"] == pytest.approx(179, abs=1.0)
    lf = o["life"]["front"]["sector"]["cases"]["extension"]
    assert lf["set_b_8x36_discard"]["cycles"] == pytest.approx(7550, rel=0.01)
    assert lf["set_a_8x19"]["cycles"] == pytest.approx(18000, rel=0.01)
    assert o["bearings"]["fe"]["tendons_alone"]["static_factor_6905"] == pytest.approx(1.42, abs=0.01)
    assert o["bearings"]["side"]["tendons_alone"]["static_factor_6905"] == pytest.approx(1.30, abs=0.01)


def test_moved_in_levers_keep_one_ratio(d):
    lay = d["layouts"]["moved_in"]
    for row in lay["levers"]:
        assert row["l_front"] / row["l_back"] == pytest.approx(0.49, abs=0.0005)
    assert lay["rho"] == 0.49


def test_sector_options(d):
    f, big = opt(d, "moved_in_follow"), opt(d, "moved_in_large_pair")
    assert f["sector_mm"]["back"] == pytest.approx(39.65, abs=0.01)
    assert f["sector_mm"]["front"] == pytest.approx(19.43, abs=0.01)
    assert big["sector_mm"]["back"] == pytest.approx(opt(d, "current")["sector_mm"]["back"])
    assert big["sector_mm"]["front"] == pytest.approx(0.49 * big["sector_mm"]["back"])
    # the same column and the same cable pulls, so only the sector changes the life on it
    for s in ("set_a_8x19", "set_b_8x36_discard"):
        a = f["life"]["front"]["sector"]["cases"]["extension"][s]["cycles"]
        b = big["life"]["front"]["sector"]["cases"]["extension"][s]["cycles"]
        assert b > a
    assert f["life"]["front"]["sector"]["cases"]["extension"]["tension_n"] == big["life"]["front"]["sector"]["cases"]["extension"]["tension_n"]
    # torque grows with the sector
    assert big["rated_torque_nm"]["fe"] / f["rated_torque_nm"]["fe"] == pytest.approx(big["sector_mm"]["back"] / f["sector_mm"]["back"])


def test_mouths_are_a_site_for_every_group(d):
    for o in d["options"]:
        for g in ("back", "front", "side"):
            m = o["life"][g]["mouth"]
            assert m["D_over_d"] == pytest.approx(25.0)
            assert o["life"][g]["limiting_site"] in ("sector", "mouth")


def test_every_life_number_says_its_basis(d):
    for o in d["options"]:
        for g in o["life"].values():
            for site in ("sector", "mouth"):
                assert g[site]["basis"] == "estimate"
    for p in d["published_points"]:
        assert p["basis"] == "published"
        assert p["tag"] == "fetch-summary"
    for e in d["ways_to_extend"]:
        assert e["basis"] in ("estimate", "published ratio applied outside its test load", "not scored")


def test_no_option_meets_the_count(d):
    # the finding the memo reports; if this flips, the memo's conclusion is wrong
    for o in d["options"]:
        assert not any(c[s]["meets_count"] for g in o["life"].values() for c in g["sector"]["cases"].values() for s in ("set_a_8x19", "set_b_8x36_discard"))
