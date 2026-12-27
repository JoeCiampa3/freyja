"""The shoulder bearings' loads (memo 165): analysis/shoulder_joint_force.py's force across the joint and analysis/shoulder_joint_loads.py's split of force and
moment on the motor axes. The simulations are not repeated here."""
import copy
import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "tools"), str(REPO / "sim" / "scripts")]

import shoulder_joint_force as sf  # noqa: E402
import shoulder_joint_loads as sl  # noqa: E402


@pytest.fixture(scope="module")
def committed():
    return json.loads((REPO / sl.OUT).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ctx():
    return sl.sd.Context.load(REPO)


def test_the_committed_loads_are_current(committed):
    """Moves the axes, the arm's masses, the speeds or the runs and this names them: rerun analysis/shoulder_joint_loads.py."""
    assert sl.stale(committed) == [] and committed["inputs"] == sl.digest(committed["read"])


def test_a_turned_pitch_axis_is_named_as_stale(committed):
    doc = copy.deepcopy(committed)
    doc["read"]["pitch_axis_u1"][0] += 1e-6
    doc["read"]["files"][sl.FORCE] = "0"
    assert sl.stale(doc) == [sl.FORCE, "pitch_axis_u1"]


def test_the_force_file_was_made_from_the_committed_runs():
    d = json.loads((REPO / sl.FORCE).read_text(encoding="utf-8"))
    assert {k: v for k, v in d["read"].items() if k.endswith(".json")} == {k: v for k, v in sf.inputs().items() if k.endswith(".json")}
    for rows in d["cases"].values():
        assert len(rows) == 35 and all(r["outcome"] == "completed" and r["moment_check_Nm"] <= sf.MOMENT_TOL and r["torque_check_Nm"] <= sf.TORQUE_TOL for r in rows)


def test_split_and_offset_on_a_hand_case():
    """10 N straight up and 5 N m about x, on axes z, x, y; a bearing 100 mm up a sideways axis sees 1 N m of the weight more or less."""
    F, M = np.array([[0.0, 0.0, 10.0]]), np.array([[5.0, 0.0, 0.0]])
    A = np.array([[[0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [1.0, 0.0, 0.0]]])
    out = sl.split(F, M, A)
    assert out["pitch"][0] == pytest.approx([0, 10, 5]) and out["roll"][0] == pytest.approx([10, 0, 0]) and out["twist"][0] == pytest.approx([10, 0, 5])
    assert sl.split(F, M, A, 100.0)["twist"][0][2] == pytest.approx(4.0) and sl.split(F, M, A, -100.0)["twist"][0][2] == pytest.approx(6.0)
    assert sl.split(F, M, A, 100.0)["pitch"][0][2] == pytest.approx(5.0)


def test_the_stroke_force_is_the_arms_mass_times_its_centres_acceleration(ctx):
    st = sl.sd.Stroke(ctx, "abduction", 30.0, 90.0, 180.0)
    F, _ = sl.stroke_loads(st, 0.0, 1.0)
    m = ctx.arm.mass(1.0)
    x = st.R @ ctx.arm.first_moment(0.0, 1.0) / m
    a = np.gradient(np.gradient(x, st.t, axis=0), st.t, axis=0)
    assert np.abs(F - m * (a - ctx.gravity))[5:-5].max() < 0.05


def test_the_hold_is_the_demand_scripts_and_no_axis_choice_beats_any_axis(committed):
    demand = json.loads((REPO / "data/shoulder/demand.json").read_text(encoding="utf-8"))
    assert committed["cases"]["hold_1kg"]["any_axis"]["moment_max_Nm"] == pytest.approx(demand["D2"]["payloads"]["design"]["M"]["max_Nm"], abs=2e-3)
    for case in committed["cases"].values():
        for n in sl.AXES:
            assert case[n]["moment_max_Nm"] <= case["any_axis"]["moment_max_Nm"] + 1e-3 and case[n]["radial_max_N"] <= case["any_axis"]["force_max_N"] + 1e-3
