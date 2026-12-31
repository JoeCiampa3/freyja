"""
Up and down stairs (memo 129v): the plan (sim/controllers/wbc_stairs.py) and `fy proto stairs` (sim/scripts/protostairs.py). The plan puts
each foot whole on its step going down, passes the steps with the foot in the air, keeps the hips within reach of both legs and the floor's
force inside the feet, and refuses stairs too high for her legs. One simulated flight each way (the slowest checks, about 30 s each).
Report only: gates.yaml names no stairs.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))
sys.path.insert(0, str(REPO / "sim" / "controllers"))

import proto  # noqa: E402
import protochair  # noqa: E402
import protostairs as ps  # noqa: E402
import wbc_stairs  # noqa: E402

ALL = [(f, w) for f in ps.FLIGHTS for w in ps.WAYS]


@pytest.fixture(scope="module")
def scn():
    return ps.scenario()


def block(scn, way) -> dict:
    p = scn["params"]["stairs"]
    return {**{k: v for k, v in p.items() if k not in ps.WAYS}, **p[way]}


def plan(scn, way, riser, tread):
    su = ps.setup(scn, way, riser, tread, 0, noise=False)
    r = protochair.robot(su)
    shape = wbc_stairs.Shape(r, su.data.qpos)
    feet = {s: r.body_pos(r.foot[s]) for s in wbc_stairs.SIDES}
    x = float(np.mean([feet[s][0] for s in feet]))
    st = {"x": x, "y": {s: float(feet[s][1]) for s in feet}, "rest": float(r.com()[0]) - x, "edge": ps.EDGE_M[way],
          "riser": riser if way == "up" else -riser, "tread": tread, "steps": ps.STEPS}
    return shape, st, wbc_stairs.course(shape, st, block(scn, way))


@pytest.fixture(scope="module")
def plans(scn):
    return {(f, w): plan(scn, w, *ps.FLIGHTS[f]) for f, w in ALL}


def level(st, x):
    return st["riser"] * np.clip(np.floor((x - st["edge"]) / st["tread"]) + 1, 0, st["steps"])


def test_the_stairs_are_only_in_her_parameters_when_the_task_names_them(scn):
    assert "stairs" in scn["params"] and "stairs" not in proto.load_scenario("stand")["params"]


@pytest.mark.parametrize("key", ALL)
def test_each_foot_takes_one_step_and_both_end_side_by_side(plans, key):
    _, st, T = plans[key]
    heights = [f["to"][1] for f in T["phases"]]
    assert heights == pytest.approx([st["riser"] * min(k, ps.STEPS) for k in range(1, ps.STEPS + 2)])
    assert T["foot"][-1, 0, :2] == pytest.approx(T["foot"][-1, 1, :2], abs=1e-6)


@pytest.mark.parametrize("key", ALL)
def test_the_soles_stand_on_their_steps(plans, key):
    """Going down the whole sole is on its step. Going up the ball is, and the toes end before the next riser; the heel may hang over."""
    shape, st, T = plans[key]
    for f in T["phases"]:
        x, z = f["to"]
        assert level(st, x + shape.ball) == pytest.approx(z) and level(st, x + shape.tip) == pytest.approx(z) or st["riser"] < 0
        if st["riser"] < 0:
            assert level(st, x + shape.heel) == pytest.approx(z) and level(st, x + 0.5 * shape.ball) == pytest.approx(z)
    top = T["phases"][-1]["to"]
    assert level(st, top[0] + shape.heel) == pytest.approx(top[1])          # at the end the whole sole is down, to stand there


@pytest.mark.parametrize("key", ALL)
def test_a_foot_in_the_air_passes_the_steps(plans, key):
    shape, st, T = plans[key]
    for f in T["phases"]:
        i = np.arange(int(round(f["ss"] / wbc_stairs.DT)), int(round(f["end"] / wbc_stairs.DT)))
        ax, az, ph = T["foot"][i, f["swing"]].T
        for u in np.linspace(shape.heel, shape.ball, 9):
            px, pz = ax + u * np.cos(ph) - shape.ankle * np.sin(ph), az - u * np.sin(ph) - shape.ankle * np.cos(ph)
            assert (pz - level(st, px)).min() > -0.006                     # 4 mm of play at the ends of a swing


@pytest.mark.parametrize("key", ALL)
def test_the_hips_stay_within_reach_of_the_standing_legs(plans, key):
    shape, _, T = plans[key]
    for a in (0, 1):
        on = T["load"][:, a]
        d = np.hypot(T["hip_x"] - T["foot"][:, a, 0], T["hip"] - T["foot"][:, a, 1])
        assert d[on].max() < shape.thigh + shape.shank


@pytest.mark.parametrize("key", ALL)
def test_the_floors_force_stays_inside_the_feet(plans, key):
    _, _, T = plans[key]
    assert (T["cop"][:, 0] >= T["lo"] - 1e-9).all() and (T["cop"][:, 0] <= T["hi"] + 1e-9).all()


def test_a_landing_foot_is_flat_before_the_other_leaves(plans):
    """Going down she lands on the ball. Her heel must be down in time: planned slower, it was still 4 mm up when she put her weight on it."""
    for f in ps.FLIGHTS:
        _, _, T = plans[f, "down"]
        for a, b in zip(T["phases"], T["phases"][1:]):
            assert abs(T["foot"][int(round(b["ss"] / wbc_stairs.DT)) - 5, a["swing"], 2]) < 1e-6


def test_stairs_too_high_for_her_are_refused(scn):
    with pytest.raises(ValueError, match="no way over these stairs"):
        plan(scn, "up", 0.6, 0.29)


def test_the_steps_are_floor_to_the_harness_and_carry_the_same_grip(scn):
    import mujoco as mj
    m = ps.setup(scn, "up", 0.17, 0.29, 0, noise=False).derived.model
    floor = next(g for g in range(m.ngeom) if m.geom_type[g] == mj.mjtGeom.mjGEOM_PLANE)
    steps = [g for g in range(m.ngeom) if (mj.mj_id2name(m, mj.mjtObj.mjOBJ_GEOM, g) or "").startswith(proto.STEP)]
    assert len(steps) == ps.STEPS
    assert [m.geom_pos[g][2] + m.geom_size[g][2] for g in steps] == pytest.approx([0.17, 0.34, 0.51, 0.68])
    for g in steps:
        assert m.geom_bodyid[g] == 0 and (m.geom_friction[g] == m.geom_friction[floor]).all() and (m.geom_solref[g] == m.geom_solref[floor]).all()


@pytest.fixture(scope="module", params=ps.WAYS)
def run(request):
    return ps.run_one("ordinary", request.param, 0)


def test_she_gets_there_and_stands(run):
    """Every rule is kept but one, a finding of memo 129v: a passive toe that springs straight may pass its soft stop for a moment."""
    assert run["outcome"] == "completed" and run["reached"] and run["refused"] is None
    assert set(run["broken_rules"]) <= {"joint_range"} and all(j.startswith("toe_") for j in run["past_stop"])


def test_her_feet_neither_hit_the_risers_nor_slide(run):
    assert run["riser_force_n"] <= ps.RISER_N and run["slide_mm"] <= 1000 * ps.SLIDE_M


def test_the_loads_are_there(run):
    q = run["loads"]
    assert {"knee", "hip_fe", "hip_aa", "ankle_pdflex", "lsj_fe"} <= set(q)
    assert 50.0 < q["knee"]["torque_held_20ms_nm"] <= q["knee"]["torque_peak_nm"] < 311.0        # 311: the harness' ceiling
    assert 1.0 < run["floor_force_peak_bw"] < 2.5 and math.isfinite(run["chest_lean_deg"])


def test_her_legs_give_no_more_than_in_the_fast_walk(run, scn):
    """Joe's limit for the forward hip while walking (138 N m, 2026-12-27) and the walk's other limits hold on stairs too."""
    most = scn["params"]["walk_torque_max_fast_nm"]
    assert most["hip_fe"] == 138
    for joint, limit in most.items():
        assert run["loads"][joint]["torque_peak_nm"] <= limit + 0.5, joint


@pytest.mark.parametrize("other", [{"hip_acc_max_mps2": 1.8}, {"hip_acc_max_mps2": 1.8, "knee_least_deg": 8.0}])
def test_the_heel_is_down_before_her_weight_comes(monkeypatch, other):
    """Two settings she fell with: with her weight on the ball of the landing foot first, the heel stayed 1.3 mm up, 0.3 mm too much to count
    as down, for the whole step; the floor pushed her back at the ball and she tipped over backwards."""
    def before():
        s = SCENARIO()
        s["params"]["stairs"]["down"].update(other)
        return s
    SCENARIO = ps.scenario
    monkeypatch.setattr(ps, "scenario", before)
    r = ps.run_one("ordinary", "down", 0)
    assert r["outcome"] == "completed" and r["broken_rules"] == []


@pytest.mark.parametrize("way, wrong_m", [("up", -0.005), ("up", 0.01), ("down", 0.005), ("down", -0.01)])
def test_steps_a_little_higher_or_lower_than_told_do_not_bring_her_down(monkeypatch, way, wrong_m):
    """She fell in all four: after four steps the floor was up to 40 mm from where she looked for it. Now each foot that carries her tells how
    high its step is."""
    told = ps.told
    monkeypatch.setattr(ps, "told", lambda w, r, t: {**told(w, r, t), "riser_m": told(w, r + wrong_m, t)["riser_m"]})
    r = ps.run_one("ordinary", way, 0)
    assert r["outcome"] == "completed" and "fall" not in r["broken_rules"] and "reached" not in r["broken_rules"]


def test_steep_stairs_up_stay_inside_her_joints_ranges():
    r = ps.run_one("steep", "up", 0)
    assert r["outcome"] == "completed" and r["broken_rules"] == []


def test_the_course_waits_for_her_weight_only_with_both_feet_down(scn, plans):
    """Going down: behind the course it waits, ahead of it it hurries, on one foot it does neither; going up never."""
    P = plans["ordinary", "down"][2]
    v = np.gradient(P["com"], wbc_stairs.DT, axis=0)
    path = {"com": P["com"], "v_com": v, "phases": P["phases"]}
    her = SimpleNamespace(path=path, p=block(scn, "down"), c=SimpleNamespace(rate_hz=1 / wbc_stairs.DT, robot=SimpleNamespace(g=9.81)))
    pace = lambda i, behind: wbc_stairs.Stairs.pace(her, i, P["com"][i] - [behind, 0.0], v[i])  # noqa: E731
    both, one = (int(round((P["phases"][2][k] + 0.1) / wbc_stairs.DT)) for k in ("ds", "ss"))
    assert pace(both, 0.0) == pytest.approx(1.0) and pace(both, 0.01) < 0.95 and pace(both, -0.01) > 1.05
    assert pace(both, 1.0) == her.p["pace_least"] and pace(both, -1.0) == her.p["pace_most"] and pace(one, 0.05) == 1.0
    her.p = block(scn, "up")
    assert pace(both, 0.05) == 1.0


def test_at_the_bottom_her_weight_stays_where_she_will_stand(plans):
    """The last single support of the way down took her weight to the ball of the foot, for a step that does not come."""
    P = plans["ordinary", "down"][2]
    before, last = P["phases"][-2:]
    at = lambda f: P["cop"][int(round(f["end"] / wbc_stairs.DT)) - 1, 0] - f["stance"][0]  # noqa: E731
    assert at(last) < at(before) - 0.04


def test_the_published_result_is_of_this_code():
    if not ps.RESULT.is_file():
        pytest.skip("no published stairs result yet")
    got = json.loads(ps.RESULT.read_text(encoding="utf-8"))
    assert got["schema"] == ps.SCHEMA and got["complete"] == 1 and got["inputs"] == ps.inputs()
