"""analysis/shoulder_demand.py (shoulder demand brief): gates G1 to G7, the conventions, and the units the measures are built from.

Everything here is offline and deterministic. G3 loads sim/models/freyja.xml read-only through mujoco. The output tests read the committed
data/shoulder/demand.json; G7 builds twice, compares the two byte for byte and the build with it within float noise."""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import testkit  # test economy brief 1, T12: rebuild_or_attest and all_only
import yaml
from testkit import attest  # json_differences, the float-noise comparison (memo 99b, F1)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
SPEC = importlib.util.spec_from_file_location("shoulder_demand", ROOT / "analysis" / "shoulder_demand.py")
sd = importlib.util.module_from_spec(SPEC)
sys.modules["shoulder_demand"] = sd
SPEC.loader.exec_module(sd)

OUT = ROOT / sd.OUT


@pytest.fixture(scope="module")
def ctx():
    return sd.Context.load(ROOT)


# ---- inputs ----------------------------------------------------------------------------------------------------------------------------------

def test_inputs_hold_no_value_an_address_holds():
    """Every value entry carries a source, and no value equals one the snapshot holds (masses, lengths, the ROM rows)."""
    doc = yaml.safe_load((ROOT / sd.INPUTS).read_text(encoding="utf-8"))
    held = {1.43, 0.845, 0.325, 0.2552, 0.2594, 67.1, 99.6, 4.7, 172.0, 57.3, 182.7}
    values = []

    def walk(o):
        if isinstance(o, dict):
            if "value" in o:
                assert o.get("source"), o
                values.extend(o["value"] if isinstance(o["value"], list) else [o["value"]])
            for x in o.values():
                walk(x)
        elif isinstance(o, list):
            for x in o:
                walk(x)
    walk(doc)
    assert not [v for v in values if isinstance(v, (int, float)) and any(abs(v - h) < 1e-9 for h in held)]


def test_the_addresses_resolve_and_the_segment_values_are_adr_0008s(ctx):
    a = ctx.arm
    assert (a.m_ua, a.m_fa, a.m_h) == (1.43, 0.845, 0.325)
    assert round(a.L_ua * 1000, 1) == 270.0 and round(a.L_fa * 1000, 1) == 259.5      # 270.0 since memo 172b (255.4); adr-0008 printed 255.2 / 259.4; 256.2 / 260.4 at memo 96's k; 255.8 / 260.0 at the abdomen tilt 11.9 (memo 104b); the abdomen tilt 3.4 (memo 113b)
    assert abs(-a.E[2] - a.L_ua) < 1e-12 and abs(-a.Hp[2] - a.L_fa) < 1e-12
    assert ctx.axial_deg == (-99.6, 67.1) and ctx.elbow_deg == (-4.7, 157.0)


# ---- G1 to G3 --------------------------------------------------------------------------------------------------------------------------------

def test_g1_elbow_static_torque_at_forearm_horizontal(ctx):
    g = sd.gate_g1(ctx)
    for k, ref in {"design": 5.00, "nominal": 3.45, "none": 1.89}.items():     # memo 172b: 1.8942 at k 1.050687, printed 1.89; adr-0008 printed 5.00 / 3.45 / 1.89 at the old k; 5.02 / 3.46 / 1.90 at memo 96's k; 5.01 / 3.45 / 1.90 at the abdomen tilt 11.9 (memo 104b); 5.0042 / 3.4496 / 1.8950 at 3.4 (memo 113b)
        assert abs(g["values"][k] - ref) <= 0.005, (k, g["values"][k])
    assert g["pass"]


def test_g2_closed_form(ctx):
    g = sd.gate_g2(ctx)
    assert abs(g["M_Nm"] - g["closed_form_Nm"]) <= 1e-9 and g["pass"]
    assert g["max_over_axial_Nm"] >= g["M_Nm"]


def test_g3_gravity_moment_equals_mujoco_inverse_dynamics(ctx):
    g = sd.gate_g3(ctx)
    assert len(g["cases"]) == 10
    assert g["max_abs_difference_Nm"] <= sd.G3_TOL and g["pass"]


def test_g3_detects_a_wrong_mass(ctx):
    bad = ctx.with_arm(ctx.arm.scaled_mass("hand", 1.01))
    g = sd.gate_g3(bad)
    assert not g["pass"] and g["max_abs_difference_Nm"] > 1e-3


# ---- G4 and the conventions ------------------------------------------------------------------------------------------------------------------

def test_g4_neutral_is_q_zero(ctx):
    gb = ctx.gimbal
    R = gb.fk(np.zeros((1, 3)))[0]
    assert np.abs(R - np.eye(3)).max() <= 1e-12
    assert np.abs(R @ np.array([0, 0, -1.0]) - np.array([0, 0, -1.0])).max() <= 1e-12
    fore = R @ sd.forearm_direction(90.0)
    assert np.abs(fore - np.array([1.0, 0, 0])).max() <= 1e-12


def test_g4_ik_fk_round_trip_on_random_orientations(ctx):
    rng = np.random.default_rng(1)
    q = rng.uniform(-math.pi, math.pi, (2000, 3))
    q[:, 1] = rng.uniform(-2.0, 0.7, 2000)
    R = ctx.gimbal.fk(q)
    q2 = ctx.gimbal.ik(R)
    assert np.abs(ctx.gimbal.fk(q2) - R).max() <= 1e-12


def test_g4_sigma_min_is_memo_66s_formula_and_axis_2_is_perpendicular(ctx):
    rng = np.random.default_rng(2)
    q = rng.uniform(-math.pi, math.pi, (500, 3))
    A = ctx.gimbal.axes(q)
    s = np.linalg.svd(A, compute_uv=False)[:, -1]
    c = np.einsum("i,ni->n", ctx.gimbal.u1, A[:, :, 2])
    assert np.abs(s - np.sqrt(1 - np.abs(c))).max() <= 1e-9
    assert np.abs(np.einsum("nij,nij->nj", A, A) - 1).max() <= 1e-12
    assert np.abs(np.einsum("ni,ni->n", A[:, :, 1], A[:, :, 0])).max() <= 1e-12
    assert np.abs(np.einsum("ni,ni->n", A[:, :, 1], A[:, :, 2])).max() <= 1e-12


def test_per_axis_gain_is_one_over_sine_and_axis_2_is_one(ctx):
    """Finding 1's identity: rows 1 and 3 of A^-1 have norm 1/sin(angle between a1 and a3), row 2 has norm 1."""
    rng = np.random.default_rng(3)
    q = rng.uniform(-math.pi, math.pi, (500, 3))
    A = ctx.gimbal.axes(q)
    g = sd.gains(A)
    c = np.einsum("i,ni->n", ctx.gimbal.u1, A[:, :, 2])
    ref = 1 / np.sqrt(1 - c ** 2)
    # relative: random poses come near the singular line, where the gain is large and an absolute 1e-9 is below float noise
    assert (np.abs(g[:, 0] - ref) / ref).max() <= 1e-9
    assert (np.abs(g[:, 2] - g[:, 0]) / ref).max() <= 1e-9
    assert np.abs(g[:, 1] - 1).max() <= 1e-12


def test_positive_q3_is_internal_rotation(ctx):
    q = np.array([[0.0, 0.0, math.radians(10)]])
    R = ctx.gimbal.fk(q)[0]
    assert (R @ np.array([1.0, 0, 0]))[1] > 0          # the anterior surface turns toward +y, the right arm's midline


def test_the_axial_zero_is_the_minimal_swing(ctx):
    for phi, theta in ((90, 70), (0, 90), (-90, 40), (45, 100)):
        R = sd.anatomical(np.array([phi]), np.array([theta]), np.array([0.0]))[0]
        d = sd.d_of(phi, theta)
        axis = np.cross([0, 0, -1.0], d)
        S = sd.rodrigues(axis / np.linalg.norm(axis), math.acos(-d[2]))
        assert np.abs(R - S).max() <= 1e-12


def test_g4_in_the_output():
    g = json.loads(OUT.read_text(encoding="utf-8"))["gates"]["G4"]
    assert g["round_trip_max"] <= 1e-12 and g["sigma_formula_max"] <= 1e-9 and g["neutral_max"] <= 1e-12
    assert abs(g["worst_rate_gain"] - g["memo66_rate_gain"]) <= 1e-3
    assert g["pass"]


# ---- G5 and G6 -------------------------------------------------------------------------------------------------------------------------------

def test_g5_minimum_jerk_constants_are_computed(ctx):
    k = sd.min_jerk_constants()
    assert abs(k["peak_velocity"] - 1.875) <= 1e-12
    assert abs(k["peak_acceleration"] - 10 / math.sqrt(3)) <= 1e-12
    g = sd.gate_g5(ctx)
    assert g["omega_difference"] <= 1e-9 and g["alpha_difference"] <= 1e-9 and g["pass"]


def test_g6_energy(ctx):
    g = sd.gate_g6(ctx)
    assert abs(g["work_J"] - g["delta_energy_J"]) <= 1e-6 and g["pass"]
    assert abs(g["delta_energy_J"]) > 0.1                           # a stroke that moves the centre of mass, so the check has teeth


def test_g6_fails_with_the_gravity_sign_flipped(ctx):
    g = sd.gate_g6(ctx, gravity_sign=-1.0)
    assert not g["pass"]


# ---- the output ------------------------------------------------------------------------------------------------------------------------------

def test_static_over_R_never_exceeds_the_sphere_bound():
    o = json.loads(OUT.read_text(encoding="utf-8"))
    for p, row in o["D2"]["payloads"].items():
        b = row["sphere_bound_M_Nm"]
        assert row["M"]["max_Nm"] <= b + 1e-9
        for j in ("1", "2", "3"):
            assert row["axes"][j]["max_Nm"] <= b + 1e-9


def test_the_output_records_no_path_of_this_machine():
    text = OUT.read_text(encoding="utf-8")
    assert str(ROOT).replace("\\", "/") not in text.replace("\\\\", "/")


def test_g7_the_committed_file_is_attested_or_a_fresh_build():
    testkit.rebuild_or_attest(OUT, lambda: sd.render(sd.build(ROOT)))  # test economy brief 1, T12


@testkit.all_only()
def test_g7_two_builds_are_byte_identical_and_match_the_committed_file_within_float_noise():
    """Two builds on one machine, byte for byte; the committed file, which may have been built on another platform, within float noise
    (CONVENTIONS section 7; memo 99 finding 1 and Joe's ruling F1): attest.json_differences, the bounds rebuild_or_attest uses."""
    a = sd.render(sd.build(ROOT))
    b = sd.render(sd.build(ROOT))
    assert a == b
    diffs = attest.json_differences(json.loads(OUT.read_text(encoding="utf-8")), json.loads(a))
    assert not diffs, diffs[:5]


def test_the_script_refuses_any_argument():
    import subprocess
    r = subprocess.run([sys.executable, str(ROOT / "analysis" / "shoulder_demand.py"), "--out", "x"], capture_output=True, cwd=ROOT)
    assert r.returncode == 2


def test_a_static_maximum_that_ties_within_float_noise_takes_the_first_pose():
    """memo 96c: |M| is constant over a family of poses, so its maximum is a tie that float noise broke differently on Windows and Linux (axial -95 / phi 34
    against -75 / 54, the value equal). Ties within attest's noise (1e-9 relative) go to the first pose in the search order on any platform."""
    flat = np.array([[1.0, 3.0 - 2e-15], [3.0, 2.0]])
    assert sd.first_max(flat) == 1                                  # flat index of 3 - 2e-15: within noise of 3.0, and first
    assert sd.first_max(np.array([[1.0, 2.9], [3.0, 2.0]])) == 2     # a real maximum still wins
    assert not sd.beats(3.0 + 1e-15, 3.0) and sd.beats(3.0 + 1e-6, 3.0)
