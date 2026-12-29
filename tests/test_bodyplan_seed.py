"""The trunk seed and the committed board (body plans brief 1, T3's currency test and T4's gates G1 to G3). The only body plan tests that
read the real repo: bodyplan/, the trunk records and ledgers, and the model through the checks' loader.

G3's expected table is the brief's appendix, hand-computed from the rules at main ca212b1 (ledger inputs 6d12bde747a3): thorax 14.4257 l
and 17.095 kg, abdomen 4.0163 l and 2.665 kg, pelvis 5.1156 l and 9.49 kg. If the ledgers move, these numbers move with them, and the
first test below says so before the table is compared. Memo 113b's ledgers (14.3916, 4.0117, 5.1020 l) carry the appendix's claims over the
new usable volumes (on_live_ledgers, hand-checked on two rows below).

Memo 110 brings every segment into scope. The brief's appendix still holds for the plans that keep the brief's shoulder split
(pitch-roll-thorax): the two hip splits put the same parts in the pelvis, and the new splits touch no trunk segment. G2 becomes 288 plans.

Joe retired those 288 bare plans on 2026-12-23 (memo 148 decision 5) and set the catch-rig allowance to zero. The hand sums still check level 0's
arithmetic, so they are held against the seed as it was (`bare_seed`); the live board is checked as it is."""
import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bodyplan import com, level0, load, render, validate  # noqa: E402
from testkit.attest import json_differences  # noqa: E402

LEDGERS = {"thorax": (13.7606, 17.095), "abdomen": (3.9046, 2.665), "pelvis": (5.0346, 9.49)}      # memo 172c, see the end of the notes below
# Memo 113b (record 0048: the hip line 21 mm forward in the sculpt, the abdomen tilt 3.4 deg, k 1.051120): the trunk ledgers rebuilt, usable volume
# thorax 14.4257 -> 14.3916, abdomen 4.0163 -> 4.0117, pelvis 5.1156 -> 5.1020 l; masses unchanged. The claims (litres) do not move, so each fill is the
# appendix's claims over the new usable volume. Hand-checked on rows 1 and 4: thorax 73.854 % x 14.4257 - 1.11 = 9.5440 l / 14.3916 = 66.316 %;
# abdomen 59.756 % x 4.0163 + 0.01 = 2.4100 l / 4.0117 = 60.074 %; pelvis 65.686 % x 5.1156 = 3.3602 l / 5.1020 = 65.861 %; row 4: 79.964 % x 14.4257
# - 1.11 = 10.4254 l / 14.3916 = 72.441 %, 19.919 % x 4.0163 + 0.01 = 0.8100 l / 4.0117 = 20.191 %, 79.734 % x 5.1156 = 4.0789 l / 5.1020 = 79.947 %.
APPENDIX_LEDGERS = {"thorax": 14.4257, "abdomen": 4.0163, "pelvis": 5.1156}   # the usable volumes the brief's appendix was computed on (inputs 6d12bde747a3)


def on_live_ledgers(t, a, pv):
    """Fills on the appendix's ledgers -> the same claims over the live ledgers' usable volumes."""
    return tuple(x * APPENDIX_LEDGERS[s] / LEDGERS[s][0] for x, s in ((t, "thorax"), (a, "abdomen"), (pv, "pelvis")))

# (spine modules, battery, compute) -> (thorax, abdomen, pelvis fill %, band): the brief's appendix, moved by the frame allowances Joe chose
# (memo 109b, 2026-12-11: bone-sized ribs 7 mm under the skin): the thorax frame 1.5 -> 1.06 l takes 0.44 / 14.4257 = 3.0501 points off every
# thorax fill, the abdomen's lower ribs 0.04 l add 0.04 / 4.0163 = 0.9959 points to every abdomen fill (hand-checked on rows 1 and 5:
# 73.854 - 3.050 = 70.804, 19.919 + 0.996 = 20.915).
# Joe's card of 2026-12-12 (memo 109c): the breasts are the chest's fall stroke, so the chest stroke's 0.6 l leaves the thorax budget (its 0.4 kg
# mass claim stays, in the breast zone): a further 0.6 / 14.4257 = 4.1592 points off every thorax fill (row 1: 70.804 - 4.159 = 66.645).
# Joe's choice of 2026-12-12 (memo 112c): the ribcage fit re-anchored with T12/L1 45 mm higher; the frame 1.06 -> 0.99 l takes a further
# 0.07 / 14.4257 = 0.4852 points off every thorax fill and the lower ribs 0.04 -> 0.01 l take 0.03 / 4.0163 = 0.7470 off every abdomen fill
# (row 1: 66.645 - 0.485 = 66.160, 60.752 - 0.747 = 60.005).
# Joe's ruling on memo 113b (memo 113c): the frame 0.99 -> 0.98 l, to the cover's frame_l at the hip line 21 mm forward (0.9775 l), takes a further
# 0.01 / 14.4257 = 0.0693 points off every thorax fill on the appendix's ledger, 0.01 / 14.3916 = 0.0695 on the live one (row 1: 73.854 % x 14.4257
# - 1.12 = 9.5340 l / 14.3916 = 66.247 %, was 66.316).
# Memo 115 (Joe's choice of 2026-12-12, the spine into Harmonia): every spine split carries the column, the fitted vertebrae grown by the 10 mm route
# allowance inside the t5 shell (data/skeleton/spine_column.json#/zones/<zone>/harmonia_l): thorax 0.5435 + 0.3219 + 0.0609 = 0.9263 l (the T1 to L1
# bone the frame counts already taken off), abdomen 0.6201 l. On the appendix's ledgers that adds 0.9263 / 14.4257 = 6.4212 points to every thorax
# fill and 0.6201 / 4.0163 = 15.4396 to every abdomen fill (row 1: 73.854 - 7.7650 + 6.4212 = 72.510 % x 14.4257 / 14.3916 = 72.682 %;
# 59.756 + 0.2490 + 15.4396 = 75.4446 % x 4.0163 / 4.0117 = 75.531 %). The actuators keep the modules' sizes and places, so nothing else moves.
# Memo 172b (the new body, a woman's bones and the cover by region): usable thorax 14.3916 -> 13.7608, abdomen 4.0117 -> 3.8356, pelvis 5.1020 -> 4.7390 l;
# the frame 0.98 -> 0.79 l (the cover's frame_l, 0.7907); the column's block 0.5435 -> 0.5078, its junction 0.3219 -> 0.2722, its lumbar part 0.0609 -> 0.0564 in the thorax and
# 0.6201 -> 0.5612 l in the abdomen. Hand-checked on row 1: thorax 73.854 % x 14.4257 = 10.6539 l - 1.31 + 0.8364 = 10.1804 l / 13.7608 = 73.981 %;
# abdomen 59.756 % x 4.0163 = 2.4000 l + 0.01 + 0.5612 = 2.9712 l / 3.8356 = 77.463 %; pelvis 65.686 % x 5.1156 = 3.3602 l / 4.7390 = 70.906 %.
# Row 4: thorax 79.030 % x 14.4257 = 11.4006 l - 1.31 + 0.8364 = 10.9270 l / 13.7608 = 79.407 %.
# Memo 172c decision 1 (Joe: the pelvis's skin at 5 mm for now): usable abdomen 3.8356 -> 3.9046, pelvis 4.7390 -> 5.0346 l, thorax 13.7608 -> 13.7606; the column's lumbar part
# 0.5612 -> 0.5611 l. Row 1: abdomen 2.9711 l / 3.9046 = 76.092 %; pelvis 3.3602 l / 5.0346 = 66.742 %.
COLUMN_T, COLUMN_A = 0.5078 + 0.2722 + 0.0564, 0.5611
D_T, D_A = -(0.44 + 0.6 + 0.07 + 0.01 + 0.19 - COLUMN_T) / 14.4257 * 100, (0.01 + COLUMN_A) / 4.0163 * 100
FRAME_ROUNDING_L = 0.005        # the thorax frame allowance is written to 0.01 l: it is the cover's frame_l to within half of that
APPENDIX = {
    ("all-thorax", "abdomen", "carrier-thorax"): (73.854, 59.756, 65.686),
    ("thorax-pair-pelvis-one", "abdomen", "carrier-thorax"): (68.873, 59.756, 79.734),
    ("thorax-pair-pelvis-one", "abdomen", "devkit-thorax"): (74.048, 59.756, 79.734),
    ("all-thorax", "abdomen", "devkit-thorax"): (79.030, 59.756, 65.686),
    ("thorax-pair-pelvis-one", "thorax", "carrier-thorax"): (79.964, 19.919, 79.734),
    ("all-thorax", "thorax", "carrier-thorax"): (84.946, 19.919, 65.686),
    ("thorax-pair-pelvis-one", "thorax", "devkit-thorax"): (85.140, 19.919, 79.734),
    ("all-thorax", "thorax", "devkit-thorax"): (90.121, 19.919, 65.686),
}
ALL_PELVIS_THORAX = (66.535, 71.710, 55.443, 60.619)   # the four all-pelvis plans' thorax fills on main b53e159 (they were a 55.4 to 71.7 range)
BANDS = ["tight", "tight", "tight", "tight", "tight", "over", "over", "over"]     # memo 172c: a bend motor in the pelvis takes it to 81.02 % at 5 mm of skin (86.07 by region, memo 172b)
EXPECTED = {k: (*on_live_ledgers(t + D_T, a + D_A, pv), b) for (k, (t, a, pv)), b in zip(APPENDIX.items(), BANDS)}
# ranks 1 to 8 (then the four all-pelvis plans): by band, then worst-segment fill, as level 0 ranks. Memo 115: the abdomen's 75.531 % with the
# lumbar column makes every abdomen-battery plan tight by 0.53 points, and those lead on their worst fill (75.531) over the thorax-battery plans
# (78.807, 83.801, 83.995); the all-thorax, thorax-battery, devkit plan goes over at 88.989 %
# Memo 172b: the two all-thorax, abdomen-battery plans stay tight (77.463, 79.407); then the over ones by worst fill: 85.609, four at 86.07 (the pelvis), 91.034.
# Memo 172c: tight by worst fill 76.10, 79.41, then three at 81.02 (the pelvis); over 85.61, 85.81, 91.04 (the thorax).
ORDER = [("all-thorax", "abdomen", "carrier-thorax"), ("all-thorax", "abdomen", "devkit-thorax"), ("thorax-pair-pelvis-one", "thorax", "carrier-thorax"),
         ("thorax-pair-pelvis-one", "abdomen", "carrier-thorax"), ("thorax-pair-pelvis-one", "abdomen", "devkit-thorax"),
         ("all-thorax", "thorax", "carrier-thorax"), ("thorax-pair-pelvis-one", "thorax", "devkit-thorax"),
         ("all-thorax", "thorax", "devkit-thorax")]
TOL_PP = 0.01                   # G3: percentage points of fill (the brief's gate)


@pytest.fixture(scope="module")
def fresh():
    return level0.build_doc(load.load(ROOT), com.read_model(ROOT))


CATCH_RIG = {"volume_l": 0.05, "mass_kg": 0.1}      # as it was until 2026-12-23


@pytest.fixture(scope="module")
def bare_seed():
    """Level 0 of the seed before memo 148: what Joe retired put back, what memo 148 added left out, the catch-rig allowance as it was."""
    inp = copy.deepcopy(load.load(ROOT))
    items = [f.data for f in inp.fitouts.values()] + [sp for f in inp.split_sets.values() for sp in f.data["splits"]]
    back = {d["id"] for d in items if d["status"] == "retired"}
    assert len(back) == 9 + 18
    for d in items:
        if d["id"] != "fo.hand.bare-a":              # nothing mounts in the hand: both sets carry it
            d.pop("retired_because", None)
            d.update({"status": "proposed"} if d["id"] in back else {"status": "retired", "retired_because": "not in this seed"})
    next(t for t in inp.allowances.data["segments"]["seg.thorax"] if t["id"] == "catch-rig-hardpoint").update(CATCH_RIG)
    doc = level0.build_doc(inp, com.read_model(ROOT))
    assert doc["problems"] == []
    return doc


def key(p):
    s = p["splits"]
    return tuple(render.short(s[k]) for k in ("sys.spine", "sys.battery", "sys.compute"))


def brief_shoulder(plans):
    """The plans that keep the brief's shoulder split, in rank order, first per trunk key (memo 110)."""
    seen, out = set(), []
    for p in plans:
        if p["splits"]["jnt.shoulder"] == "sp.shoulder.pitch-roll-thorax" and key(p) not in seen:
            seen.add(key(p))
            out.append(p)
    return out


SCOPE = ["seg.abdomen", "seg.foot", "seg.forearm", "seg.hand", "seg.head_neck", "seg.pelvis", "seg.shank", "seg.thigh", "seg.thorax",
         "seg.upper_arm"]
SHELL = 5.0     # policy clearance, mm


def cyl_l(d, length):
    """A cylinder grown by the 5 mm clearance on every face, litres (the brief's rule, computed here independently of level0)."""
    import math
    return math.pi * ((d + 2 * SHELL) / 2) ** 2 * (length + 2 * SHELL) / 1e6


def test_the_ledgers_are_the_ones_the_appendix_was_computed_on():
    for stem, (usable, sheet) in LEDGERS.items():
        led = load.read_ledger(ROOT, stem)
        assert (led.inner_volume_l["cover"], led.sheet_mass_kg) == (usable, sheet), (
            f"{stem}'s ledger moved: recompute the expected table by hand for two rows (the brief's appendix) before changing it")


def test_g1_the_seed_validates():
    assert [str(p) for p in validate.validate(load.load(ROOT))] == []


def test_g2_the_body_plans_and_their_bands(bare_seed, fresh):
    """Memo 110: 12 trunk plans x 3 shoulder x 2 hip x 2 knee x 2 ankle splits (elbow and neck have one each) = 288, retired by Joe (memo 148). The
    mounted parts: 6 spine x 3 battery x 2 neck x 2 ankle x 2 elbow = 144, twice since memo 158b gave the hip a second mounted split, and four times that since memo 171 (2 brake x 2 converter splits; the switch box has one). The 24 that joined the bare chest to the mounted legs went with that chest."""
    assert bare_seed["counts"] == {"plans": 288, "clear": 0, "tight": 72, "over": 216, "blocked": 0}   # memo 172c: the pelvis at 5 mm (24 tight with the cover by region, 88 at memo 115)
    assert fresh["counts"] == {"plans": 1152, "clear": 0, "tight": 0, "over": 1152, "blocked": 0}
    assert fresh["scope"] == bare_seed["scope"] == SCOPE


def test_what_joe_retired_is_in_no_plan_and_the_catch_rig_takes_nothing(fresh):
    inp = load.load(ROOT)
    items = [f.data for f in inp.fitouts.values()] + [sp for f in inp.split_sets.values() for sp in f.data["splits"]]
    gone = {d["id"] for d in items if d["status"] == "retired"}
    used = {v for p in fresh["plans"] for v in (*p["fitouts"].values(), *p["splits"].values())}
    assert not gone & used
    assert all("Joe, 2026-12-23" in d["retired_because"] for d in items if d["id"] in gone)
    assert not any(d["id"].startswith("sp.spine.split-") for d in items if d["id"] in gone)      # Joe keeps a bend motor at the top of the spine open
    rig = next(t for t in inp.allowances.data["segments"]["seg.thorax"] if t["id"] == "catch-rig-hardpoint")
    assert (rig["volume_l"], rig["mass_kg"]) == (0.0, 0.0)


def test_g3_the_fills_match_the_appendix(bare_seed):
    plans = brief_shoulder(bare_seed["plans"])
    assert [key(p) for p in plans[:8]] == ORDER
    for p in plans[:8]:
        t, a, pv, b = EXPECTED[key(p)]
        g = p["segments"]
        got = (g["seg.thorax"]["fill_pct"], g["seg.abdomen"]["fill_pct"], g["seg.pelvis"]["fill_pct"])
        assert all(abs(x - y) <= TOL_PP for x, y in zip(got, (t, a, pv))), (key(p), got, (t, a, pv))
        assert p["band"] == b
    for p in plans[8:]:
        assert key(p)[0] == "all-pelvis" and p["band"] == "over"
        assert abs(p["segments"]["seg.pelvis"]["fill_pct"] - on_live_ledgers(0, 0, 117.604)[2]) <= TOL_PP          # 119.496 on the memo 172c ledgers (126.950 by region)
        assert any(abs(p["segments"]["seg.thorax"]["fill_pct"] - on_live_ledgers(t + D_T, 0, 0)[0]) <= TOL_PP for t in ALL_PELVIS_THORAX)


def test_g3_the_appendix_masses(bare_seed):
    by = {key(p): p for p in brief_shoulder(bare_seed["plans"])}
    m = lambda k: tuple(by[k]["segments"][s]["mass_kg"] for s in ("seg.thorax", "seg.abdomen", "seg.pelvis"))
    assert m(("all-thorax", "thorax", "carrier-thorax")) == (18.18, 1.82, 6.45)      # lower ribs 0.15 -> 0.05 (memo 109b) -> 0.02 kg (112c); memo 172b: column 0.02 / 0.20 kg
    assert m(("all-thorax", "abdomen", "carrier-thorax")) == (14.88, 5.12, 6.45)


def test_no_open_ports_once_every_segment_has_a_fit_out(fresh):
    assert fresh["open_ports"] == []


def test_memo110_new_segments_match_hand_sums(bare_seed):
    """Memo 110's hand rows, from the split files' sizes and the 5 mm clearance, computed here without level0."""
    reach = bare_seed["reach"]
    ua = {s: reach["jnt.shoulder"][s]["segments"]["seg.upper_arm"]["fill_max_pct"] for s in reach["jnt.shoulder"]}
    elbow = cyl_l(44, 71)
    hand = {"sp.shoulder.pitch-roll-thorax": 0.02 + 0.5 * cyl_l(98, 38.5) + cyl_l(38, 94) + elbow,
            "sp.shoulder.chest-bowden": 0.02 + cyl_l(38, 94) + elbow, "sp.shoulder.chest-bowden-yaw-chest": 0.02 + elbow}
    for sid, vol in hand.items():
        assert abs(ua[sid] - vol / 1.1246 * 100) <= TOL_PP, (sid, ua[sid])       # the upper arm's usable 0.8346 -> 1.1246 l (memo 172b)
    # the thorax: what the memo 86 split adds over the brief's (two AK10-9 and two AKE90-8 in place of one and a half AK80-9 pairs)
    cb = reach["jnt.shoulder"]["sp.shoulder.chest-bowden"]["segments"]["seg.thorax"]["adds_pct"]
    pr = reach["jnt.shoulder"]["sp.shoulder.pitch-roll-thorax"]["segments"]["seg.thorax"]["adds_pct"]
    delta = 2 * cyl_l(98, 61.7) + 2 * cyl_l(107.5, 43.5) - 3 * cyl_l(98, 38.5)
    assert abs((cb - pr) - delta / LEDGERS["thorax"][0] * 100) <= TOL_PP          # 14.4257 before memo 113b
    shank = {sid: c["segments"]["seg.shank"]["fill_max_pct"] for sid, c in reach["jnt.ankle"].items()}
    assert abs(shank["sp.ankle.ro60-stack-4"] - (0.02 + cyl_l(80.5, 96) + 0.12) / 1.9396 * 100) <= TOL_PP     # the shank's usable 1.9402 -> 1.9401 l (memo 172b) -> 1.9396 (memo 172c)
    assert abs(shank["sp.ankle.ro60-stack-3"] - (0.02 + cyl_l(80.5, 77) + 0.12) / 1.9396 * 100) <= TOL_PP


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


# ---- body plans brief 1b: the thorax's zones. G2 (memo 108's hand sums to 0.1 %) was met on the memo 109 zones at f38d578: inside 82.457 %
# if every unzoned tenant went there = 6.0597 / 7.3489. Memo 109b moved the zones to Joe's choice of 2026-12-11 (bone-sized ribs 7 mm under
# the skin, the outer band split into shoulder, breast, back and rib cover); the hand sums below are on those zones.

LEADER = {"inside-cage": {"compute": 0.726, "cooling": 0.6, "spine-actuator": 2.1559, "spine-drivetrain": 0.5, "harness": 0.15, "comms-imu": 0.05},
          "shoulder": {"pitch-unit": 0.4443, "fall-sweep": 0.6}, "breast": {"breast-padding": 0.8, "chest-fall-zone": 0.0}, "back": {"catch-rig-hardpoint": 0.05},
          "rib-cover": {}}
UNZONED = {"neck-unit": 0.9892, "roll-unit": 0.8886, "back-fall-zone": 0.6,   # Joe has placed none of them yet
           "spine-column-block": 0.5078, "spine-column-junction": 0.2722, "spine-column-lumbar": 0.0564}   # memos 115, 172b: no zone named (listed for Joe)
TOL_ZONE_PCT = 0.1                                          # the brief's G2 tolerance, percent of the hand sum


def test_the_zones_read_joes_cover_and_rib_size_and_split_the_whole_cage_room():
    cover = json.loads((ROOT / "data" / "skeleton" / "cage_cover.json").read_text(encoding="utf-8"))["cover"]["7"]
    z = level0.build_doc(load.load(ROOT), None)["zones"]["seg.thorax"]
    assert z["params"] == {"cover": 7, "frame_mm": 0} and z["walls"] == ["frame"]
    u = {k: v["usable_l"] for k, v in z["zones"].items()}
    assert u["inside-cage"] == cover["volumes"]["t0"]["cavity_l"]
    assert sum(u.values()) - u["inside-cage"] == pytest.approx(cover["volumes"]["t0"]["outside_cage_l"], abs=2e-4)
    assert z["zones"]["breast"]["banded"] is False


def test_the_thorax_frame_allowance_is_the_covers_frame_volume():
    """The allowance cites data/skeleton/cage_cover.json#/cover/7/volumes/t0/frame_l: it follows the cover when the cage is refit (memo 113c)."""
    frame_l = json.loads((ROOT / "data" / "skeleton" / "cage_cover.json").read_text(encoding="utf-8"))["cover"]["7"]["volumes"]["t0"]["frame_l"]
    frame = next(t for t in load.load(ROOT).allowances.data["segments"]["seg.thorax"] if t["id"] == "frame")
    assert "cage_cover.json#/cover/7/volumes/t0/frame_l" in frame["source"]
    assert abs(frame["volume_l"] - frame_l) <= FRAME_ROUNDING_L, (frame["volume_l"], frame_l)


def test_g2_the_leaders_zone_fills_equal_the_hand_sums(bare_seed):
    s = bare_seed["plans"][0]["segments"]["seg.thorax"]
    z = bare_seed["zones"]["seg.thorax"]["zones"]
    close = lambda got, want: abs(got - want) <= TOL_ZONE_PCT / 100 * max(want, 1e-9)
    unz = sum(UNZONED.values())
    assert close(s["unzoned_l"], unz)
    for zid, tenants in LEADER.items():
        want = 100 * sum(tenants.values()) / z[zid]["usable_l"]
        assert close(s["zones"][zid]["fill_pct"], want), (zid, s["zones"][zid]["fill_pct"], want)
        assert close(s["zones"][zid]["fill_if_unzoned_pct"], want + 100 * unz / z[zid]["usable_l"]), zid
    assert bare_seed["plans"][0]["band"] == "tight"              # the abdomen at 77.463 % with the lumbar column (memos 115, 172b)


def test_the_zones_change_no_band_on_the_seed(fresh):
    """Every plan's band is still its worst segment's: no zone of the seed is worse than the thorax as a whole."""
    for p in fresh["plans"]:
        assert p["band"] == max((s["band"] for s in p["segments"].values()), key=level0.BANDS.index)
