"""
The characterization loads (docs/briefs/ariadne/upper-arm-characterization-brief.md, Group L: T8 to T10, gates G-L1 to G-L7, as amended by Amendments 2
and 3, and Amendment 4's T10a) on the real repository: tools/characterization/loads.py reads every value through tools/thread's address resolution
(the elbow's hinge axis from jnt.elbow's derived `hinge_axes`) and computes the static sweep, the swing rows and the fall cases at the shoulder and elbow frames.

    python -m pytest tests/test_characterization_loads.py
"""
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
for _p in (str(REPO / "tools"), str(REPO / "analysis")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from characterization import geometry, loads  # noqa: E402
from characterization.reader import CharacterizationError, Reader  # noqa: E402

ADR_0008 = {"design": 5.00, "nominal": 3.45, "none": 1.89}         # memo 172b: 1.8942 at k 1.050687, 1.8950 before; D2 and D7's static torques at forearm horizontal, N m, on the k of the abdomen tilt 3.4 (5.0042 / 3.4496 / 1.8950; memo 113b;
#                                                                   printed 5.00 / 3.45 / 1.89 at the old k; 5.02 / 3.46 / 1.90 at memo 96's k; 5.01 / 3.45 / 1.90 at the tilt 11.9, memo 104b)
G_L1_TOL = 0.005                                                   # the brief's G-L1 tolerance, N m
G_L2_SAMPLES = 2000                                                # the brief's G-L2 minimum
G_L2_REL = 0.005                                                   # G-L2: within 0.5% of the analytic maximum
INERTIA = {"none": 0.046, "nominal": 0.097, "design": 0.147}       # D3, kg m^2, on the k of the abdomen tilt 3.4 (0.04647 / 0.09672 / 0.14696; memo 113b; printed 0.046 / 0.097 / 0.147;
#                                                                   0.047 / 0.097 / 0.148 at memo 96's k; 0.047 / 0.097 / 0.147 at the tilt 11.9, memo 104b)
INERTIA_TOL = 0.0005                                               # G-L3
SWING = {"S1": (0.42, 2.3, 2.95), "S2": (0.33, 5.3, 1.47), "S3": (1.33, 6.3, 2.95)}   # D7: inertial N m (2 dp), with static (1 dp), peak speed rad/s (2 dp), on the k of the abdomen tilt 3.4
#   (S3 inertial 1.3328, memo 113b; printed S2 0.33 / 5.3, S3 1.33 / 6.3; S2 0.34 / 5.4, S3 1.34 / 6.4 at memo 96's k; S3 1.34 at the tilt 11.9, memo 104b)
TILT_KN, TILT_TOL_KN = 0.8, 0.05                                   # G-L4: adr-0045 D6(a)'s transverse force at 30 kN
CASES = ["lc.fall-hand-arm", "lc.fall-hand-arm-backward", "lc.fall-shoulder-lateral"]


@pytest.fixture(scope="module")
def run():
    rd = Reader(REPO)
    out = loads.loads(rd, "upper_arm")
    out["consumes"] = rd.consumes
    return out


def static_row(run, interface, payload):
    return next(r for r in run["load_cases"]["static"] if r["interface"] == interface and r["payload"] == payload)


# ---- the closed forms --------------------------------------------------------------------------------------------------------------------

def test_minimum_jerk_constants_are_computed_from_the_polynomial():
    c = loads.minimum_jerk_constants()
    assert round(c["peak_speed"], 3) == 1.875 and round(c["peak_accel"], 2) == 5.77
    assert math.isclose(c["peak_accel_tau"], (3 - math.sqrt(3)) / 6, rel_tol=1e-12)


def test_the_analytic_sphere_maximum_of_a_linear_map():
    A = np.array([[1.0, 2.0, 2.0], [0.0, 0.0, 0.0], [3.0, 0.0, 4.0]])
    comp, mag, dirs = loads.sphere_max(A)
    assert np.allclose(comp, [3.0, 0.0, 5.0]) and math.isclose(mag, np.linalg.svd(A, compute_uv=False)[0])
    assert np.allclose(dirs[2], [0.6, 0.0, 0.8])


def test_the_miss_distance_of_a_synthetic_straight_arm_is_zero_and_of_a_bent_one_is_the_triangle_height():
    E = np.array([0.0, -300.0, 0.0])
    assert loads.miss_distance(E, E + np.array([0.0, -300.0, 0.0])) < 1e-12
    W = E + 300.0 * np.array([math.sin(math.radians(-10.0)), -math.cos(math.radians(-10.0)), 0.0])
    # the distance from E to the line from the origin through W: |E x W| / |W|
    assert math.isclose(loads.miss_distance(E, W), abs(np.cross(E, W)[2]) / np.linalg.norm(W), rel_tol=1e-12)


HINGE_ADDR = "thread/derived/jnt.elbow.json#/hinge_axes/elbow_right"   # Amendment 4, T10a (Joe's ruling: the derived document's address)


def test_gt4_the_hinge_axis_is_read_by_address_and_the_model_is_not_read(run):
    """T10a: loads.py reads the elbow axis and its clinical factor through Reader, not from the model's XML; the provenance names the address."""
    h = run["report"]["hinge"]
    assert h["address"] == HINGE_ADDR and HINGE_ADDR in run["consumes"]
    assert "model" not in h and "model_sha256_12" not in h
    assert not [a for a in run["consumes"] if a.startswith("sim/models/")]   # (the polarity row geometry.rom reads for the sign's words stays)
    text = (REPO / "tools" / "characterization" / "loads.py").read_text(encoding="utf-8")
    assert "freyja.xml" not in text and "xml.etree" not in text and "ElementTree" not in text


def test_the_hinge_rotation_is_flexion_positive_by_the_polarity_file(run):
    rot = run["report"]["hinge"]
    assert rot["axis_cad"] == [0.0, 0.0, 1.0] and rot["clinical_factor"] in (1, -1)
    R = loads.rotation(np.array(rot["axis_cad"]) * rot["clinical_factor"], math.radians(10.0))
    assert (R @ np.array([0.0, -1.0, 0.0]))[0] > 0, "flexion moves the forearm anterior (checks/joint_polarity.yaml elbow_right)"


def test_the_hinge_poses_equal_the_models_through_joint_poses(run):
    """The XML read of the hinge against tools/envelope/joint_poses (mujoco): the forearm frame's rotation at 30 and 120 degrees."""
    pytest.importorskip("mujoco")
    from envelope import foreign, joint_poses
    model = foreign.load_model(REPO / "sim" / "models" / "freyja.xml")
    pol = foreign.load_polarity(REPO / "checks" / "joint_polarity.yaml")[0]
    T = joint_poses.relative_transforms(model, "upper_arm_right", "forearm_right", ["elbow_right"], [[30.0], [120.0]], pol)
    rot = run["report"]["hinge"]
    C = geometry.to_cad(np.eye(3))              # row i: the model's axis i in CAD, so a model vector v is C.T @ v in CAD
    for a, Tm in zip((30.0, 120.0), T):
        Rm = np.asarray(Tm)[:3, :3]
        R_ours = loads.rotation(np.array(rot["axis_cad"]) * rot["clinical_factor"], math.radians(a))
        assert np.allclose(C.T @ Rm @ C, R_ours, atol=1e-9), a


# ---- G-L1 and G-L2 -------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("payload", sorted(ADR_0008))
def test_gl1_the_hinge_torque_at_forearm_horizontal_reproduces_adr_0008(run, payload):
    v = run["report"]["G-L1"][payload]["hinge_torque_nm"]
    assert abs(v - ADR_0008[payload]) <= G_L1_TOL, (payload, v)


def test_gl2_a_fibonacci_sample_is_never_above_the_analytic_maximum_and_within_half_a_percent(run):
    g = run["report"]["G-L2"]
    assert g["samples"] >= G_L2_SAMPLES and g["above_analytic"] == 0
    assert g["worst_shortfall_rel"] <= G_L2_REL, g


def test_the_static_rows_cover_every_interface_and_payload_at_every_angle_of_the_travel(run):
    rows = run["load_cases"]["static"]
    assert {(r["interface"], r["payload"]) for r in rows} == {(i, p) for i in ("shoulder", "elbow") for p in ("design", "nominal", "none")}
    angles = rows[0]["angles_deg"]
    assert angles[0] == -4.7 and angles[-1] == 157.0 and all(b - a <= 1.0 + 1e-9 for a, b in zip(angles, angles[1:]))
    for r in rows:
        assert len(r["max_force_n"]) == len(r["max_moment_nm"]) == len(r["governing_direction"]) == len(angles)
        assert r["bsip_spread_pct"] == 3 and r["tilt_bound_deg"] > 0
        if r["payload"] == "none":
            assert "whole travel" in r["claim"]
        else:
            assert r["claim"].startswith("beyond the claim outside the loaded arc, whose bounds are unsourced")


def test_the_shoulder_carries_the_upper_arms_own_weight_and_the_elbow_does_not(run):
    s, e = static_row(run, "shoulder", "none"), static_row(run, "elbow", "none")
    assert s["max_force_mag_n"][0] > e["max_force_mag_n"][0]
    m = run["report"]["masses_kg"]
    assert math.isclose(e["max_force_mag_n"][0], round((m["forearm"] + m["hand"]) * run["report"]["g_m_s2"], 4), abs_tol=1e-4)


# ---- G-L3 ------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("payload", sorted(INERTIA))
def test_gl3_inertia_about_the_hinge(run, payload):
    assert abs(run["report"]["G-L3"]["inertia_kgm2"][payload] - INERTIA[payload]) <= INERTIA_TOL


@pytest.mark.parametrize("row", sorted(SWING))
def test_gl3_swing_rows_reproduce_adr_0008_to_its_printed_precision(run, row):
    g = run["report"]["G-L3"]["rows"][row]
    inertial, total, speed = SWING[row]
    assert round(g["inertial_nm"], 2) == inertial and round(g["with_static_nm"], 1) == total and round(g["peak_speed_rad_s"], 2) == speed


def test_the_inertial_rows_are_provisional_and_envelope_the_static_term(run):
    rows = run["load_cases"]["inertial"]
    assert {(r["row"], r["interface"]) for r in rows} == {(s, i) for s in ("S1", "S2", "S3") for i in ("shoulder", "elbow")}
    for r in rows:
        assert r["provisional"] is True and {"record": "adr-0008", "clause": "D3"} in r["basis"]
        assert r["start_angles_deg"] == [-4.7, 157.0 - r["amplitude_deg"]]
        st = static_row(run, r["interface"], {0.0: "none", 1.0: "design"}[r["payload_kg"]])
        for k in range(3):   # every grid angle is a stroke's start or end at rest, so the envelope holds the static maximum there
            assert r["max_moment_nm"][k] >= max(v[k] for v in st["max_moment_nm"]) - 1e-4
            assert r["max_force_n"][k] >= max(v[k] for v in st["max_force_n"]) - 1e-4


def test_the_vectorised_swing_samples_equal_the_one_at_a_time_wrench():
    L = loads.Loads(Reader(REPO), "upper_arm")
    th, w, al = np.array([-4.7, 33.0, 120.0]), np.array([0.0, 2.1, -1.3]), np.array([5.0, -9.0, 0.7])
    for interface in L.ifs:
        gF, gM, F, M, mag_F, mag_M = L.swing_samples(th, w, al, 1.0, interface)
        for n in range(3):
            AF, AM = L.gravity_maps(th[n], 1.0, interface)
            Fi, Mi = L.inertial_wrench(th[n], w[n], al[n], 1.0, interface)
            assert np.allclose(gF[n], np.linalg.norm(AF, axis=1)) and np.allclose(gM[n], np.linalg.norm(AM, axis=1))
            assert np.allclose(F[n], Fi, atol=1e-12) and np.allclose(M[n], Mi, atol=1e-12)
            assert math.isclose(mag_M[n], loads._mag_max(AM, Mi)[1], rel_tol=1e-12)
            u, v = loads._mag_max(AM, Mi)
            assert math.isclose(float(np.linalg.norm(AM @ u + Mi)), v, rel_tol=1e-9)


# ---- G-L4 to G-L6 --------------------------------------------------------------------------------------------------------------------------

def test_gl4_the_frame_tilt_gives_adr_0045s_transverse_force(run):
    assert abs(run["report"]["G-L4"]["tilt_transverse_kn"] - TILT_KN) <= TILT_TOL_KN


def test_gl4_the_hand_arm_moment_band_spans_the_elbows_bar_and_the_shoulder_moment_is_idealised_zero(run):
    f = {c["case"]: c for c in run["load_cases"]["fall"]}
    for case in ("lc.fall-hand-arm", "lc.fall-hand-arm-backward"):
        w = f[case]["wrenches"]
        band = w["elbow"]["moment_band_nm"]
        nominal = float(np.linalg.norm(w["elbow"]["moment_nm"]))
        assert band["low"] < nominal < band["high"] and "7" in band["over"]
        assert np.allclose(w["shoulder"]["moment_nm"], 0.0, atol=1e-6) and "idealised" in w["shoulder"]
        assert abs(float(np.linalg.norm(w["shoulder"]["force_n"])) - 30000.0) <= 1e-3   # the output rounds each component to 4 decimals
        assert any("adr-0025 D7(e)" in o["waits_on"] for o in f[case]["open"])


def test_gl5_the_cases_are_the_upper_arms_fall_cases_and_contacts_each_with_its_flag(run):
    f = run["load_cases"]["fall"]
    assert [c["case"] for c in f] == CASES
    for c in f:
        assert c["reaches_by"] == ["fall_contacts"] and c["flag"] == "structural" and c["basis"]


def test_gl5_removing_a_flag_from_the_inputs_fails_generation():
    rd = Reader(REPO)
    real = rd.build.resolve

    def resolve(a):
        if a == "data/characterization/inputs/upper_arm.yaml#/fall_flags/lc.fall-hand-arm-backward":
            return False, None
        return real(a)
    rd.build.resolve = resolve
    with pytest.raises(CharacterizationError, match="fall_flags/lc.fall-hand-arm-backward"):
        loads.loads(rd, "upper_arm")


def test_gl6_the_shoulder_lateral_row(run):
    c = next(x for x in run["load_cases"]["fall"] if x["case"] == "lc.fall-shoulder-lateral")
    assert c["energy_j"] == 540 and c["flag"] == "structural" and c["basis"] == [{"record": "adr-0025", "clause": "D7(g)"}]
    assert c["contact"]["station_mm"] == 40.0 and c["contact"]["skin_depth_mm"] == 39.98      # memo 172b (the joint 24 mm further in, the arm 5 mm thicker); 34.3 before the arm ledger rebuilt on the new k (memo 96); 33.78 at k 1.054395; 33.97 at memo 104b's 36 mm top; 34.0 at memo 106; 34.21 at k 1.051120 (memo 113b)
    assert c["contact"]["normal"] == [0.0, 0.0, -1.0], "the inward normal of a lateral skin point is medial, CAD -z"
    assert c["rating"]["value_n"] == 30000.0 and c["rating"]["basis"] == [{"record": "adr-0025", "clause": "D7(e)"}]
    w = c["wrenches"]
    assert np.allclose(w["shoulder"]["force_n"], [0.0, 0.0, -30000.0])
    P = np.array(c["contact"]["position"]["mm"]) / 1000.0
    assert np.allclose(w["shoulder"]["moment_nm"], np.cross(P, w["shoulder"]["force_n"]), atol=1e-6)
    assert np.allclose(w["elbow"]["force_n"], 0.0) and np.allclose(w["elbow"]["moment_nm"], 0.0)
    rep = run["report"]["G-L6"]
    assert rep["room_json_normal"] == "-y (right lateral)" and "near-pin" in rep["moment_label"] and rep["elbow"].startswith("zero")


def test_t7i_the_gamma_family_from_the_fall_arc_inputs_with_gamma_0_governing(run):
    fam = run["report"]["G-L6"]["gamma_family"]
    assert [r["gamma_deg"] for r in fam] == [-15.0, 0.0, 15.0, 30.0, 45.0]
    assert [r["gamma_deg"] for r in fam if r["governs"]] == [0.0]
    spec = importlib.util.spec_from_file_location("shoulder_fall_arc", REPO / "analysis" / "shoulder_fall_arc.py")
    fa = sys.modules.get("shoulder_fall_arc")
    if fa is None:
        fa = importlib.util.module_from_spec(spec)
        sys.modules["shoulder_fall_arc"] = fa
        spec.loader.exec_module(fa)
    import yaml
    inp = yaml.safe_load((REPO / fa.INPUTS).read_text(encoding="utf-8"))
    theirs = {d["deg"]: d["f"] for d in fa.directions(inp, 0.0) if d["family"] == "lateral"}
    c = next(x for x in run["load_cases"]["fall"] if x["case"] == "lc.fall-shoulder-lateral")
    P = np.array(c["contact"]["position"]["mm"]) / 1000.0
    for r in fam:
        assert np.allclose(r["direction_cad"], geometry.to_cad([theirs[r["gamma_deg"]]])[0], atol=1e-12)
        F = 30000.0 * np.array(r["direction_cad"])
        assert np.allclose(r["force_n"], F) and np.allclose(r["moment_nm"], np.cross(P, F), atol=1e-6)
        assert abs(r["moment_magnitude_nm"] - float(np.linalg.norm(np.cross(P, F)))) <= 5e-5   # the output rounds to 4 decimals


# ---- G-L7 and the reading --------------------------------------------------------------------------------------------------------------------

def test_gl7_the_loads_read_nothing_under_catalog(run):
    assert not [a for a in run["consumes"] if a.startswith("catalog/")]
    text = (REPO / "tools" / "characterization" / "loads.py").read_text(encoding="utf-8")
    assert "catalog/" not in text.replace("nothing under catalog/", "")


def test_the_loads_are_deterministic():
    a, b = loads.loads(Reader(REPO), "upper_arm"), loads.loads(Reader(REPO), "upper_arm")
    assert a == b


def test_the_governing_wrench_per_interface_and_component(run):
    gov = run["interfaces"]
    for name in ("shoulder", "elbow"):
        comps = {w["governs"] for w in gov[name]}
        assert comps == {"force_x", "force_y", "force_z", "moment_x", "moment_y", "moment_z", "force_magnitude", "moment_magnitude"}
    assert run["report"]["governing_without_falls"]["elbow"]["moment_z"]["case"].startswith("S3")
    sh = run["report"]["governing"]["shoulder"]["force_magnitude"]
    assert {sh["case"], *sh["tied_with"]} == set(CASES), "the three fall cases share the 30 kN rating at the shoulder: a tie, named"
