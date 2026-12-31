"""
Standing up from a chair and sitting down on it (memo 129v): the plan (sim/controllers/wbc_rise.py) and `fy proto chair`
(sim/scripts/protochair.py). The plan keeps both soles where they are, stays inside the joints' ranges, leaves the seat with her weight on
its way over her feet, and is refused for a seat too low for her hips. One simulation of sitting, standing up and sitting down again (the
slowest check, about 20 s). Report only: gates.yaml names no chair.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))
sys.path.insert(0, str(REPO / "sim" / "controllers"))

import proto  # noqa: E402
import protobodies as pb  # noqa: E402
import protochair as pc  # noqa: E402
import wbc_rise  # noqa: E402


@pytest.fixture(scope="module")
def scn():
    return pc.scenario()


@pytest.fixture(scope="module")
def plans(scn):
    """{seat height: (setup, chair block, path)} of the seats the runs use."""
    out = {}
    for seat in pc.SEATS_M:
        su, chair, _ = pc.seated(scn, seat, 0, noise=False)
        out[seat] = su, chair, wbc_rise.path(pc.robot(su), chair["stand_qpos"], chair, 0.02)
    return out


def test_the_chair_is_only_in_her_parameters_when_the_task_names_it(scn):
    assert "chair" in scn["params"] and "chair" not in proto.load_scenario("stand")["params"]


def test_the_step_from_0_to_1_starts_and_ends_at_rest():
    assert wbc_rise.quintic(0.0) == (0.0, 0.0, 0.0) and wbc_rise.quintic(1.0) == (1.0, 0.0, 0.0)
    assert wbc_rise.quintic(0.5)[0] == pytest.approx(0.5)


@pytest.mark.parametrize("seat", pc.SEATS_M)
def test_the_soles_stay_flat_where_they_are(plans, seat):
    su, _, T = plans[seat]
    r, first = pc.robot(su), None
    for q in T["q"][::5]:
        r.update(q, np.zeros(r.nv))
        now = np.array([np.r_[r.sole_frame(s)[0], r.sole_frame(s)[1][2, 2]] for s in proto.SIDES])
        first = now if first is None else first
        assert now == pytest.approx(first, abs=1e-6)          # sole centres, m, and how upright each sole's normal is


@pytest.mark.parametrize("seat", pc.SEATS_M)
def test_every_pose_is_inside_the_joints_ranges(plans, seat):
    su, chair, T = plans[seat]
    r = pc.robot(su)
    q = T["q"][:, r.act_qadr]
    assert (q >= r.act_range[:, 0] - math.radians(0.3)).all() and (q <= r.act_range[:, 1] + math.radians(0.3)).all()   # 0.3 deg: the standing pose's own angles
    hip = r.actuated.index("hip_fe_left")
    assert q[:, hip].max() <= r.act_range[hip, 1] - math.radians(chair["hip_margin_deg"]) + 1e-6


@pytest.mark.parametrize("seat", pc.SEATS_M)
def test_she_leaves_the_seat_with_her_weight_on_its_way_over_her_feet(plans, seat):
    """Leaving the seat her weight is still behind the ankles, but so fast that it would come to rest over her soles by itself."""
    su, chair, T = plans[seat]
    r = pc.robot(su)
    i = int(np.searchsorted(T["t"], T["off"]))
    x = (T["com"][:, :2] - T["foot"][:2]) @ T["f2"]
    v = (x[i + 1] - x[i - 1]) / (T["t"][i + 1] - T["t"][i - 1])
    r.update(T["q"][i], np.zeros(r.nv))
    assert x[i] < -0.05
    assert x[i] + v * math.sqrt(chair["com_height_m"] / r.g) == pytest.approx(T["com_over_m"], abs=0.01)


def test_a_low_seat_is_planned_with_her_weight_further_back_and_a_lower_one_refused(scn, plans):
    over = [plans[s][2]["com_over_m"] for s in sorted(pc.SEATS_M)]
    assert over == sorted(over) and plans[0.43][2]["com_over_m"] == pytest.approx(scn["params"]["chair"]["com_over_m"])
    with pytest.raises(ValueError, match="no way up"):
        pc.seated(scn, 0.33, 0, noise=False)


def test_the_seat_is_under_her_hips_and_holds_nothing_at_first(plans):
    import mujoco as mj
    su, chair, _ = plans[0.43]
    m = su.derived.model
    g = mj.mj_name2id(m, mj.mjtObj.mjOBJ_GEOM, pc.SEAT)
    top = m.geom_pos[g][2] + m.geom_size[g][2]
    assert top == pytest.approx(chair["seat_m"]) and m.geom_bodyid[g] == 0
    d = su.data
    mj.mj_forward(m, d)
    hip = d.xpos[mj.mj_name2id(m, mj.mjtObj.mjOBJ_BODY, "thigh_left")]
    assert m.geom_pos[g][0] + m.geom_size[g][0] == pytest.approx(hip[0], abs=2e-3)      # its front edge


@pytest.mark.parametrize("seat", pc.SEATS_M)
def test_the_way_up_has_no_kink(plans, seat):
    """Where the hips would stop short of what the plan asks, the path's speed jumps, and she jolted there (243 N m in the back instead
    of 133). From one 0.02 s step to the next no joint's acceleration changes by more than 6 rad/s2: with a kink it was over 20."""
    _, _, T = plans[seat]
    acc = np.diff(T["q"][:, 7:], n=2, axis=0) / 0.02 ** 2
    assert np.abs(np.diff(acc, axis=0)).max() < 6.0


@pytest.fixture(scope="module")
def run():
    return pc.run_one(0.43, 0)


def test_she_stands_up_and_sits_down_again(run):
    assert run["outcome"] == "completed" and run["broken_rules"] == []
    assert run["stand_up"]["seconds"] < 2.5 and run["sit_down"]["seconds"] < 2.5
    assert run["stand_up"]["reached"] and run["sit_down"]["reached"]


def test_she_lands_softly_and_leaves_her_feet_where_they_are(run):
    assert 0.0 < run["seat_landing_speed_mps"] < 0.25
    assert run["seat_force_peak_n"] < 1.2 * run["weight_n"]
    for w in ("stand_up", "sit_down"):
        assert run[w]["sole_move_mm"] < 10.0 and run[w]["sole_lift_mm"] < 5.0       # gates.yaml no_step


def test_her_feet_and_the_seat_carry_her_weight(run):
    """The floor and the seat together: a part of the chair the loads leave out would show here."""
    assert run["resting_on_seat_n"] + run["resting_on_feet_n"] == pytest.approx(run["weight_n"], rel=0.01)


def test_the_loads_are_there_for_both_ways(run):
    for way in ("stand_up", "sit_down"):
        loads = run[way]["loads"]
        assert {"knee", "hip_fe", "ankle_pdflex", "lsj_fe"} <= set(loads)
        assert 30.0 < loads["knee"]["torque_held_20ms_nm"] <= loads["knee"]["torque_peak_nm"] < 138.0


def test_her_feet_do_not_slide_away_on_a_slippery_floor(monkeypatch):
    """Body 12's floor (friction 0.51): sitting down, her feet get light, and with the full 0.6 counted on they slid 15 cm and pulled her off
    the seat."""
    body, scenario, make = pb.Body(12, ("friction",)), pc.scenario, proto.make_driver
    monkeypatch.setattr(pc, "scenario", lambda: body.scenario(scenario()))
    monkeypatch.setattr(proto, "make_driver", lambda *a, **k: body(a[1], make(*a, **k)))
    r = pc.run_one(0.43, 12)
    assert body.drawn["friction"] < 0.52 and r["outcome"] == "completed" and r["broken_rules"] == []


def test_the_published_result_is_of_this_code():
    path = pc.RESULT
    if not path.is_file():
        pytest.skip("no published chair result yet")
    got = json.loads(path.read_text(encoding="utf-8"))
    assert got["schema"] == pc.SCHEMA and got["complete"] == 1 and got["inputs"] == pc.inputs()
