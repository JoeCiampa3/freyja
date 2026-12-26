"""
The simulated arm movements as demand cases of the shoulder's drive (memo 161): analysis/shoulder_arm_runs.py writes data/shoulder/arm_runs/*.json from the
controller's runs, drives/jnt.shoulder.yaml takes the two design rows as hinge-side cases, and analysis/shoulder_motor_class.py asks which motor passes.
The simulations themselves (about 40 minutes) are not repeated here.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "tools"), str(REPO / "sim" / "scripts")]

import shoulder_arm_runs as sar  # noqa: E402
import shoulder_motor_class as smc  # noqa: E402
import shoulder_packaging as sp  # noqa: E402


def committed(name):
    return json.loads((REPO / sar.OUT_DIR / f"{name}.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def element():
    return smc.gimbal_element()


def test_the_scripts_moves_are_the_controllers():
    import protoarms as pa
    assert sar.MOVES == tuple(pa.MOVES) and sar.HINGES == pa.JOINTS[:3] and sar.WALK_START_S == pa.WALK_START_S
    import protometrics as pm
    assert sar.HELD_S == pm.HELD_S


def test_the_held_mean_keeps_a_ramp_and_removes_a_single_step_jolt():
    x = np.linspace(0.0, 1.0, 201)[:, None]
    assert np.abs(sar.held_mean(x, 11) - x)[5:-5].max() < 1e-12
    jolt = np.zeros((201, 1))
    jolt[100] = 11.0
    assert sar.held_mean(jolt, 11).max() == pytest.approx(1.0)
    assert sar.resample(np.linspace(0, 2, 201), x, 5)[0] == pytest.approx([0, 0.25, 0.5, 0.75, 1.0])


@pytest.mark.parametrize("name", sar.CASES)
def test_a_committed_case_is_the_whole_set_and_no_run_fell(name):
    d, c = committed(name), sar.CASES[name]
    assert d["schema"] == "trials/1" and d["generated_by"] == "analysis/shoulder_arm_runs.py" and d["inputs"].startswith("sha256:")
    assert (d["speed_deg_s"], d["payload_kg"]) == (c["speed_deg_s"], c["kg"])
    assert len(d["trials"]) == len(d["peaks"]) == len(sar.MOVES) * (1 + c["moments"]) and len(d["s"]) == sar.SAMPLES
    if name != "unloaded_332":                                 # the given-up speed may fall (memo 129p section 3); the design rows may not
        assert all(p["outcome"] == "completed" and p["broken_rules"] == [] for p in d["peaks"])
    for p in d["peaks"]:                                       # the mean over 20 ms and the sampling do not lose the load a motor sees
        raw, kept = (np.array(p["hinge_torque_Nm"][k]) for k in ("raw", "kept"))
        assert (kept <= raw + 1e-3).all()


@pytest.mark.parametrize("name", ("loaded", "unloaded"))
def test_the_motor_axes_carry_the_same_power_and_turning_moment_as_the_models_hinges(element, name):
    """The transform is a change of coordinates: tau . omega and |M| are the same on both sets of axes, on every kept sample."""
    d = committed(name)
    kin = {k["id"]: k for k in d["kinematics"]}
    for t in d["trials"]:
        th, om, tau = (np.array(x) for x in (kin[t["kin"]]["theta"], kin[t["kin"]]["omega"], t["tau"]))
        out = element.map(th, om, tau)
        assert np.abs((tau * om).sum(0) - (out.tau * out.omega).sum(0)).max() < 1e-9
        H, A = element.hinge_matrix(th), element.gimbal_axes(out.theta)
        M = np.linalg.solve(np.swapaxes(H, 1, 2), tau.T[..., None])[..., 0]
        assert np.abs(np.einsum("nji,nj->ni", A, M) - out.tau.T).max() < 1e-9
        assert np.linalg.svd(A, compute_uv=False)[:, -1].min() > 0.3 and np.linalg.svd(H, compute_uv=False)[:, -1].min() > 1e-3


def test_the_drive_takes_the_two_design_rows_and_not_the_one_given_up():
    import yaml
    doc = yaml.safe_load((REPO / smc.DRIVE).read_text(encoding="utf-8"))
    src = {c["id"]: c["trials"].get("source") for c in doc["cases"]}
    assert src == {"loaded": None, "unloaded": None, "runs_loaded": f"{sar.OUT_DIR}/loaded.json", "runs_unloaded": f"{sar.OUT_DIR}/unloaded.json"}


# ---- the motor class ----------------------------------------------------------------------------------------------------------------------

def test_the_rotors_own_torque_is_its_inertia_times_the_joints_acceleration():
    t = np.linspace(0.0, 1.0, 1001)
    c = {"tau": np.zeros((1, 3, 1001)), "qdot": np.tile(3.0 * t, (1, 3, 1)), "s": t, "durations_s": np.array([2.0])}
    assert smc.hull(c, 1, 0.4).t_max == pytest.approx(0.4 * 3.0 / 2.0) and smc.hull(c, 1).t_max == 0.0


def test_the_trial_rule_moves_only_the_repeated_peak_rows():
    ctx = sp.Context(REPO)
    e = next(x for x in ctx.entries if x["id"] == "cubemars-ake60-8-kv80")
    cs = {"loaded": ctx.case(180.0, "design"), "unloaded": ctx.case(221.8, "none")}
    hold = ctx.dem.static[1]
    a, b = (smc.screen(ctx, e, 1, cs, hold, 0.9, rule) for rule in ("today", "peaks"))
    assert b["u"] < a["u"] and b["u"] >= a["u"] / smc.PEAKS_TRIAL - 1e-3


def test_the_slow_down_holds_every_motor_axis_and_leaves_the_other_strokes_alone():
    """adr-0025 Amendments, 2026-12-26 (5): a stroke that would turn pitch or twist faster than SLOW times its arm speed is run slower, whole."""
    ctx = sp.Context(REPO)
    for speed, payload in ((221.8, "none"), (180.0, "design")):
        full, slow = ctx.case(speed, payload), smc.slowed(ctx, speed, payload)
        k = slow["slowed_to"]
        assert np.degrees(np.abs(slow["qdot"]).max()) <= smc.SLOW * speed * (1 + 1e-9)
        assert (k < 1).sum() == 12 and k.min() == pytest.approx(0.772, abs=2e-3)
        assert {(ctx.dem.trials[i]["family"], ctx.dem.trials[i]["start_deg"] >= 65) for i, x in zip(full["trials"], k) if x < 1} == {("abduction", True)}
        kept = k == 1
        assert np.abs(slow["tau"][kept] - full["tau"][kept]).max() < 2e-3 and (slow["qdot"][kept] == full["qdot"][kept]).all()
        assert (np.abs(slow["tau"]).max((0, 2)) <= np.abs(full["tau"]).max((0, 2)) + 2e-3).all()


def test_no_simulated_movement_at_the_design_speeds_reaches_the_slow_down(element):
    for name in ("loaded", "unloaded"):
        c = smc.run_case(element, name)
        assert np.degrees(np.abs(c["qdot"]).max()) < smc.SLOW * sar.CASES[name]["speed_deg_s"]


def test_the_committed_class_table_is_the_scripts():
    d = json.loads((REPO / smc.OUT).read_text(encoding="utf-8"))
    assert d["inputs"] == f"sha256:{smc.inputs_hash()}"
    ctx = sp.Context(REPO)
    cs = {"loaded": ctx.case(180.0, "design"), "unloaded": ctx.case(221.8, "none")}
    e = next(x for x in ctx.entries if x["id"] == "cubemars-ake80-8-kv30")
    got = smc.screen(ctx, e, 1, cs, ctx.dem.static[1], 0.8)
    want = d["screens"]["pitch|221.8|design_strokes|0.80"]["motors"][e["id"]]
    assert got["u"] == pytest.approx(want["u"], abs=2e-3) and math.isclose(got["ratio"], want["ratio"], abs_tol=0.011)
