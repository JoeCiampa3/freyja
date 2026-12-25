"""The slot map (memo 158): tools/placement/slots.py on a made-up tube, whose answers are known, and the committed map."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from placement_fixture import tube  # noqa: E402

from placement import bodies as bd, rules as rl, runs, slots  # noqa: E402

MOTOR = {"name": "m", "diameter": 60.0, "length": 34.0}            # with its plate 40 mm long and 66 mm across


def ask(sp, axis, region="any", statics=(), motor=MOTOR):
    room = slots.Room(sp, region, list(statics))
    return slots.scan(room, motor, slots.DIRECTIONS[axis], room.soft)


def test_an_upright_motor_in_a_tube_has_the_tubes_spare_radius():
    """A 60 mm tube less its 5 mm shell and the plate's 33 mm radius leaves 22 mm, anywhere along its middle that keeps clear of the ends."""
    r = ask(tube(60, 200), "upright")
    assert r["best_mm"] == pytest.approx(22.0, abs=1.0) and r["places"] > 0
    assert abs(r["best_at"][0]) < 1.5 and abs(r["best_at"][1]) < 1.5
    assert r["box_mm"][2][0] >= -200 + 17 - 6 and r["box_mm"][2][1] <= -17 + 6


def test_a_motor_lying_down_has_less_and_a_long_one_none():
    """Across the tube the plate's corner is the furthest point: the half diagonal of 40 x 66 mm is 38.6 mm, less than the 55 mm open."""
    sp = tube(60, 200)
    r = ask(sp, "across")
    assert 0 < r["best_mm"] < 22 and r["best_mm"] == pytest.approx(55 - 38.6, abs=2.5)
    long = {"name": "long", "diameter": 60.0, "length": 104.0}
    assert ask(sp, "across", motor=long)["best_mm"] < 0 < ask(sp, "upright", motor=long)["best_mm"]
    assert ask(sp, "across", motor=long)["places"] == 0


def test_a_room_kept_free_pushes_the_motor_away_from_it():
    """A 60 mm ball at the top end of a 100 mm tube: a 5 mm gap to it leaves the lower half only."""
    sp = tube(60, 100)
    ball = bd.Body("ball", "ball", [({"type": "capsule", "radius": 40.0, "length": 0.0}, [0.0, 0.0, 0.0])], 0.0, free="none")
    without, with_ball = ask(sp, "upright"), ask(sp, "upright", statics=[ball])
    assert with_ball["places"] < without["places"] and with_ball["best_mm"] < without["best_mm"]
    assert with_ball["box_mm"][2][1] <= -45 - 17 + 6


def test_a_holder_out_of_reach_leaves_no_place():
    sp = tube(60, 200)
    bar = {"type": "box", "half": [10.0, 200.0, 200.0], "at": [70.0, 0.0, -100.0], "name": "bar"}         # its near face is the plane x = 60
    sp.regions = {"near": {"base": "any", "hold": [bar], "reach_mm": 10.0}, "far": {"base": "any", "hold": [bar], "reach_mm": 1.0}}
    near = ask(sp, "upright", "near")                                   # 27 mm from the bar when centred, so it stands 17 mm to the side
    assert near["best_mm"] == pytest.approx(22 - 17, abs=1.5) and near["best_at"][0] > 10
    far = ask(sp, "upright", "far")                                      # 1 mm of reach: against the wall it is 5 mm from the bar, so skin and reach each give 2 mm
    assert far["places"] == 0 and far["best_mm"] == pytest.approx(-2.0, abs=1.0)


def test_a_motor_in_line_with_a_bone_wears_its_casing_and_no_plate():
    shapes, grip = slots.unit(MOTOR, 4.0)
    assert len(shapes) == 1 and shapes[0][0]["diameter"] == 68 and shapes[0][0]["length"] == 42 and grip == []
    sp = tube(60, 200)
    line = {"type": "capsule", "radius": 0.001, "length": 200.0, "at": [40.0, 0.0, -100.0], "name": "bone line"}
    sp.regions = {"in line": {"base": "any", "hold": [line], "reach_mm": 30.0, "casing_mm": 4.0}}
    r = ask(sp, "upright", "in line")                                   # its centre, not its side, comes to 30 mm from the line: 10 mm off the middle
    assert r["best_mm"] == pytest.approx(55 - 34 - 10, abs=1.0) and r["best_at"][0] == pytest.approx(10.0, abs=1.5)


# ---- the repo's own -----------------------------------------------------------------------------------------------------------------------

def _doc():
    return json.loads((ROOT / slots.OUT_JSON).read_text(encoding="utf-8"))


def test_every_motor_of_a_live_body_plan_is_on_the_list():
    rules = rl.load(ROOT)
    have = {(m["diameter"], m["length"]) for m in slots.load(ROOT)["motors"]}
    used = {(t["shape"]["diameter"], t["shape"]["length"]) for c in runs.all_contents(ROOT, rules) for t in c.tenants if t["id"].endswith(("-motor", "-drive")) and "diameter" in t["shape"]}
    assert used and used <= have


def test_the_committed_map_is_current():
    """Its inputs hash needs no envelope cache."""
    rules, spec, d = rl.load(ROOT), slots.load(ROOT), _doc()
    contents = runs.all_contents(ROOT, rules)
    assert d["inputs"] == {s: slots.inputs(ROOT, s, rules, contents, spec) for s in spec["rooms"]}
    assert len(d["rows"]) == len(spec["motors"]) * sum(len(r) for r in spec["rooms"].values())
    assert (ROOT / slots.OUT_MD).read_text(encoding="utf-8") == slots.render(d)


def test_no_placed_motor_beats_its_slot():
    """A motor in a run has its drum and tool room as well, so its best place alone is a ceiling the map must not be below. The map tries 13 directions
    and the run any, so a run may gain what turning in between is worth: the page calls anything within UNSURE_MM undecided for that reason."""
    d, best = _doc(), {}
    for r in d["rows"]:
        if r["best_mm"] is not None:
            best.setdefault((r["segment"], r["motor"]), []).append(r["best_mm"])
    size = {(m["diameter"], m["length"]): m["name"] for m in d["motors"]}
    casing = 2 * 4.0
    size.update({(m["diameter"] + casing, m["length"] + casing): m["name"] for m in d["motors"]})
    l1 = json.loads((ROOT / "bodyplan/derived/level1.json").read_text(encoding="utf-8"))
    seen = {}
    for c in l1["contents"]:
        run = json.loads((ROOT / runs.RUN_DIR / f"{c['run']}.json").read_text(encoding="utf-8"))
        alone = {a["part"]: a["best_mm"] for a in run["room_alone"]}
        for p in run["parts"]:
            name = size.get((p["shapes"][0].get("diameter"), p["shapes"][0].get("length")))
            if name and (c["segment"], name) in best:
                seen[c["segment"], name] = max(seen.get((c["segment"], name), -99.0), alone[p["part"]] - max(best[c["segment"], name]))
    assert len(seen) >= 9 and max(seen.values()) <= slots.UNSURE_MM, seen


def test_nothing_thin_hides_inside_a_motor():
    """A 4 mm disc in the middle of the tube, crosswise to an upright motor that would swallow it: the motor has to stand clear of it instead."""
    sp = tube(60, 80)
    disc = bd.Body("disc", "disc", [({"type": "cylinder", "diameter": 10.0, "length": 4.0}, [0.0, 0.0, 0.0])], 0.0, free="none", t=np.array([0.0, 0.0, -40.0]))
    motor = {"name": "deep", "diameter": 90.0, "length": 64.0}
    assert ask(sp, "upright", motor=motor)["places"] > 0
    assert ask(sp, "upright", statics=[disc], motor=motor)["places"] == 0


def test_two_segments_read_as_one_have_no_wall_between_them():
    """Two 60 mm tubes 60 mm long, one on the other: a motor 100 mm long fits neither and fits both together."""
    low, high = tube(60, 60), tube(60, 60)
    low.seg.meta, high.seg.meta = {"origin_xyz": [0, 0, 0]}, {"origin_xyz": [0, 0, 60.0]}
    low.regions = {"r": {"base": "any", "hold": ["lower rim"], "reach_mm": 200.0}}
    high.regions = {"r": {"base": "any"}}
    both = slots.Joined(low, "r", high, "r")
    long = {"name": "long", "diameter": 60.0, "length": 90.0}
    assert ask(low, "upright", motor=long)["places"] == 0
    r = slots.scan(slots.Room(both, slots.NEXT, []), long, slots.DIRECTIONS["upright"], both.soft(None, 5.0))
    assert r["places"] > 0 and r["best_mm"] == pytest.approx(22.0, abs=1.0) and r["best_at"][2] == pytest.approx(-3.0, abs=15.0)
