"""The trunk seed and the committed board (body plans brief 1, T3's currency test and T4's gates G1 to G3). The only body plan tests that
read the real repo: bodyplan/, the trunk records and ledgers, and the model through the checks' loader.

G3's expected table is the brief's appendix, hand-computed from the rules at main ca212b1 (ledger inputs 6d12bde747a3): thorax 14.4257 l
and 17.095 kg, abdomen 4.0163 l and 2.665 kg, pelvis 5.1156 l and 9.49 kg. If the ledgers move, these numbers move with them, and the
first test below says so before the table is compared."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bodyplan import com, level0, load, render, validate  # noqa: E402
from testkit.attest import json_differences  # noqa: E402

LEDGERS = {"thorax": (14.4257, 17.095), "abdomen": (4.0163, 2.665), "pelvis": (5.1156, 9.49)}

# (spine modules, battery, compute) -> (thorax, abdomen, pelvis fill %, band): the brief's appendix
EXPECTED = {
    ("all-thorax", "abdomen", "carrier-thorax"): (73.854, 59.756, 65.686, "clear"),
    ("all-thorax", "abdomen", "devkit-thorax"): (79.030, 59.756, 65.686, "tight"),
    ("thorax-pair-pelvis-one", "abdomen", "carrier-thorax"): (68.873, 59.756, 79.734, "tight"),
    ("thorax-pair-pelvis-one", "abdomen", "devkit-thorax"): (74.048, 59.756, 79.734, "tight"),
    ("thorax-pair-pelvis-one", "thorax", "carrier-thorax"): (79.964, 19.919, 79.734, "tight"),
    ("all-thorax", "thorax", "carrier-thorax"): (84.946, 19.919, 65.686, "tight"),
    ("thorax-pair-pelvis-one", "thorax", "devkit-thorax"): (85.140, 19.919, 79.734, "over"),
    ("all-thorax", "thorax", "devkit-thorax"): (90.121, 19.919, 65.686, "over"),
}
ORDER = list(EXPECTED)          # ranks 1 to 8, then the four all-pelvis plans
TOL_PP = 0.01                   # G3: percentage points of fill (the brief's gate)


@pytest.fixture(scope="module")
def fresh():
    return level0.build_doc(load.load(ROOT), com.read_model(ROOT))


def key(p):
    s = p["splits"]
    return tuple(render.short(s[k]) for k in ("sys.spine-modules", "sys.battery", "sys.compute"))


def test_the_ledgers_are_the_ones_the_appendix_was_computed_on():
    for stem, (usable, sheet) in LEDGERS.items():
        led = load.read_ledger(ROOT, stem)
        assert (led.inner_volume_l["t5"], led.sheet_mass_kg) == (usable, sheet), (
            f"{stem}'s ledger moved: recompute the expected table by hand for two rows (the brief's appendix) before changing it")


def test_g1_the_seed_validates():
    assert [str(p) for p in validate.validate(load.load(ROOT))] == []


def test_g2_twelve_body_plans_in_the_expected_bands(fresh):
    assert fresh["counts"] == {"plans": 12, "clear": 1, "tight": 5, "over": 6, "blocked": 0}
    assert fresh["scope"] == ["seg.abdomen", "seg.pelvis", "seg.thorax"]


def test_g3_the_fills_match_the_appendix(fresh):
    plans = fresh["plans"]
    assert [key(p) for p in plans[:8]] == ORDER
    for p in plans[:8]:
        t, a, pv, b = EXPECTED[key(p)]
        g = p["segments"]
        got = (g["seg.thorax"]["fill_pct"], g["seg.abdomen"]["fill_pct"], g["seg.pelvis"]["fill_pct"])
        assert all(abs(x - y) <= TOL_PP for x, y in zip(got, (t, a, pv))), (key(p), got, (t, a, pv))
        assert p["band"] == b
    for p in plans[8:]:
        assert key(p)[0] == "all-pelvis" and p["band"] == "over"
        assert abs(p["segments"]["seg.pelvis"]["fill_pct"] - 117.604) <= TOL_PP
        assert 55.4 - TOL_PP <= p["segments"]["seg.thorax"]["fill_pct"] <= 71.7 + TOL_PP


def test_g3_the_appendix_masses(fresh):
    by = {key(p): p for p in fresh["plans"]}
    m = lambda k: tuple(by[k]["segments"][s]["mass_kg"] for s in ("seg.thorax", "seg.abdomen", "seg.pelvis"))
    assert m(("all-thorax", "thorax", "carrier-thorax")) == (18.16, 1.6, 6.45)
    assert m(("all-thorax", "abdomen", "carrier-thorax")) == (14.86, 4.9, 6.45)


def test_the_open_ports_are_the_shoulder_the_neck_and_the_hip(fresh):
    assert sorted((o["subject"], o["segment"]) for o in fresh["open_ports"]) == [
        ("jnt.cervicothoracic", "seg.head_neck"), ("jnt.hip", "seg.thigh"), ("jnt.shoulder", "seg.upper_arm")]


def test_the_model_is_read_and_the_centre_of_mass_shift_is_reported(fresh):
    assert fresh["notes"] == []
    assert all(isinstance(p["com_shift_mm"], dict) for p in fresh["plans"])


def test_the_committed_files_match_a_fresh_build(fresh):
    """T3's currency test: level0.json within float noise (tools/testkit/attest), the board byte for byte."""
    committed = json.loads((ROOT / level0.OUT_JSON).read_text(encoding="utf-8"))
    diffs = json_differences(committed, json.loads(level0.dumps(fresh)))
    assert not diffs, f"{level0.OUT_JSON} is stale: run `python tools/fy bodyplan build`; first differences: {diffs[:5]}"
    assert (ROOT / level0.OUT_MD).read_text(encoding="utf-8") == render.status_md(fresh), \
        f"{level0.OUT_MD} is stale: run `python tools/fy bodyplan build`"
