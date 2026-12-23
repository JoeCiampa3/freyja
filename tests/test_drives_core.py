"""
The actuator map's core (docs/briefs/ariadne/actuator-map-brief.md, T1; adr-0035 D1, D2, D3, D7, D8): the element formulation, the type registry,
`direct` and `fixed_ratio`, the drive file's loader and schemas, and the map writer's determinism, on synthetic fixtures.

Gates here: G1 (power balance) and G9 (mutations) for `direct` and `fixed_ratio`, G4 (identity), and G10's scaffolding (two renders of one map are
byte-identical). The shoulder's own G10 is in tests/test_drives_shoulder.py.

    python -m pytest tests/test_drives_core.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

from drives import drivefile, elements, mapper  # noqa: E402

FIX = REPO / "tests" / "fixtures" / "drives"
RNG_SEED = 7               # mine: the fixture states' seed
N = 257                    # mine: samples per fixture trial
G1_REL = 1e-9              # brief G1: relative power balance
G1_ABS = 1e-12             # mine: the floor where both powers are numerically zero (W)


def states(n_dof=1, n=N, seed=RNG_SEED):
    """Random signed (theta, omega, tau) samples, all four quadrants, plus exact zeros of speed (a static hold) and torque."""
    rng = np.random.default_rng(seed)
    th = rng.uniform(-2.0, 2.0, (n_dof, n))
    om = rng.uniform(-10.0, 10.0, (n_dof, n))
    ta = rng.uniform(-30.0, 30.0, (n_dof, n))
    om[:, :5] = 0.0
    ta[:, 5:9] = 0.0
    return th, om, ta


def power_residual(el, th, om, ta, variant="nominal"):
    """max over samples of |P_out - P_expected| / max(|P_in|, floor), with P_expected by adr-0035 D1's rule for this element's eta."""
    out = el.map(th, om, ta, variant=variant)
    p_in = np.einsum("is,is->s", ta, om)
    p_out = np.einsum("is,is->s", out.tau, out.omega)
    eta = el.efficiency(th, variant)
    drive = p_in >= 0.0
    expected = np.where(drive, p_in / eta, p_in * eta)
    scale = np.maximum(np.abs(expected), G1_ABS)
    return float(np.max(np.abs(p_out - expected) / scale))


# ---- the registry ---------------------------------------------------------------------------------------------------------------------------

def test_registry_holds_the_admitted_types_of_t1():
    for t in ("direct", "fixed_ratio"):
        assert t in elements.REGISTRY, t
    assert "differential" not in elements.REGISTRY      # brief decision 3: waits for the hip


def test_an_unknown_type_is_refused():
    with pytest.raises(elements.DriveError, match="no_such"):
        elements.make({"id": "x", "type": "no_such", "params": {}}, {})


# ---- G4 identity -----------------------------------------------------------------------------------------------------------------------------

def test_g4_direct_passes_samples_through_unchanged():
    el = elements.make({"id": "d", "type": "direct", "params": {}}, {})
    th, om, ta = states()
    out = el.map(th, om, ta)
    assert np.array_equal(out.theta, th) and np.array_equal(out.omega, om) and np.array_equal(out.tau, ta)


# ---- G1 power balance ------------------------------------------------------------------------------------------------------------------------

def fixed(ratio=3.7, eta=1.0):
    return elements.make({"id": "f", "type": "fixed_ratio", "params": {}}, {"ratio": ratio, "efficiency": eta})


@pytest.mark.parametrize("eta", [1.0, 0.83])
def test_g1_fixed_ratio_closes_the_power_balance(eta):
    th, om, ta = states()
    assert power_residual(fixed(eta=eta), th, om, ta) <= G1_REL


def test_g1_direct_closes_the_power_balance():
    th, om, ta = states()
    assert power_residual(elements.make({"id": "d", "type": "direct", "params": {}}, {}), th, om, ta) <= G1_REL


def test_fixed_ratio_kinematics_and_the_power_flow_rule():
    """omega_out = N omega_in; torque divided by N, then by eta where the output drives (P >= 0, the hold included), times eta where driven."""
    el = fixed(ratio=4.0, eta=0.8)
    th = np.array([[0.5, 0.5, 0.5]])
    om = np.array([[1.0, -1.0, 0.0]])
    ta = np.array([[8.0, 8.0, 8.0]])
    out = el.map(th, om, ta)
    assert np.allclose(out.theta, 2.0) and np.allclose(out.omega, [[4.0, -4.0, 0.0]])
    assert np.allclose(out.tau, [[8.0 / 4.0 / 0.8, 8.0 / 4.0 * 0.8, 8.0 / 4.0 / 0.8]])


# ---- G9 mutations ----------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mutation", ["sign", "transpose"])
def test_g9_a_mutated_fixed_ratio_fails_g1(mutation):
    th, om, ta = states()
    el = fixed()
    el.mutation = mutation
    assert power_residual(el, th, om, ta) > 1e-3


def test_g9_a_sign_flipped_direct_fails_g4_and_g1():
    th, om, ta = states()
    el = elements.make({"id": "d", "type": "direct", "params": {}}, {})
    el.mutation = "sign"
    assert not np.array_equal(el.map(th, om, ta).tau, ta)
    assert power_residual(el, th, om, ta) > 1e-3


def test_g9_the_transposed_identity_is_vacuous_and_said_so():
    """J = 1 is its own transpose and inverse: the mutation cannot be told apart, which the type records rather than hides."""
    assert elements.REGISTRY["direct"].vacuous_mutations == ("transpose",)


# ---- parameters ------------------------------------------------------------------------------------------------------------------------------

def test_a_parameter_is_a_value_with_unit_and_source_or_an_address():
    ok = {"value": 2.0, "unit": "1", "source": ["[design, fixture]"]}
    assert drivefile.param_errors("p", ok) == []
    assert drivefile.param_errors("p", {"address": "snapshot#/x", "unit": "m"}) == []
    assert drivefile.param_errors("p", {"value": 2.0, "unit": "1"})          # no source
    assert drivefile.param_errors("p", {"value": 2.0, "address": "snapshot#/x", "unit": "1", "source": ["s"]})   # both forms


# ---- the drive file: schema, loader, validity (adr-0035 D7(a), D8) ---------------------------------------------------------------------------

def test_the_fixture_drive_file_is_valid():
    d = drivefile.load(FIX / "fixture.yaml", root=REPO)
    assert d.errors == [], d.errors
    assert [e["id"] for e in d.doc["actuators"][0]["chain"]] == ["belt", "out"]


def test_the_drive_schema_refuses_a_missing_port():
    doc = yaml.safe_load((FIX / "fixture.yaml").read_text(encoding="utf-8"))
    del doc["actuators"][0]["port"]
    errs = drivefile.schema_errors(doc)
    assert errs and any("port" in e for e in errs)


def test_an_unadmitted_type_makes_the_file_invalid():
    doc = yaml.safe_load((FIX / "fixture.yaml").read_text(encoding="utf-8"))
    doc["actuators"][0]["chain"][0]["type"] = "differential"
    d = drivefile.Drive(doc, "fixture.yaml", REPO)
    assert any("differential" in e for e in d.errors)


def test_an_address_that_does_not_resolve_makes_the_file_invalid():
    doc = yaml.safe_load((FIX / "fixture.yaml").read_text(encoding="utf-8"))
    doc["actuators"][0]["chain"][0]["params"]["ratio"] = {"address": "snapshot#/no_such_key", "unit": "1"}
    d = drivefile.Drive(doc, "fixture.yaml", REPO)
    assert any("no_such_key" in e for e in d.errors)


# ---- the map: format and G10's scaffolding ---------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def fixture_map():
    d = drivefile.load(FIX / "fixture.yaml", root=REPO)
    return mapper.build(d)


def test_the_fixture_map_passes_the_map_schema(fixture_map):
    assert mapper.schema_errors(fixture_map) == []


def test_the_map_keeps_every_elements_output_and_the_ratio_and_eta_ranges(fixture_map):
    case = fixture_map["cases"]["fixture"]
    assert set(case["trials"][0]["tau"]) == {"hinges", "in", "belt", "out"}
    assert set(case["kinematics"][0]["omega"]) == {"hinges", "in", "belt", "out"}
    belt = fixture_map["summary"]["belt"]
    assert belt["ratio_range"] == [2.5, 2.5] and belt["eta_range"]["nominal"] == [0.9, 0.9]
    assert fixture_map["ports"]["drive"]["element"] == "out"


def test_g1_on_every_fixture_sample_of_the_map(fixture_map):
    assert fixture_map["checks"]["power_balance"]["max_relative"] <= G1_REL


@pytest.mark.parametrize("worst, written", [(0.0, 0.0), (1.25e-12, 1e-11), (4.4e-12, 1e-11), (1e-11, 1e-11), (3e-10, 1e-09), (0.02, 0.1)])
def test_the_power_balance_residual_is_written_as_its_decade_so_a_windows_and_a_linux_build_agree(worst, written):
    """memo 111: the worst residual is floating-point noise (1.25e-12 on Windows, 4.4e-12 on Linux for jnt.shoulder), so the file carries the
    power of ten at or above it, which both platforms reach, and G1 compares that bound."""
    assert mapper.decade(worst) == written


def test_g10_scaffolding_two_renders_are_byte_identical_and_carry_no_timestamp(fixture_map):
    d = drivefile.load(FIX / "fixture.yaml", root=REPO)
    a, b = mapper.render(fixture_map), mapper.render(mapper.build(d))
    assert a == b
    doc = json.loads(a)
    assert doc["schema"] == "drive-map/1" and doc["generated_by"].startswith("tools/drives") and doc["inputs"].startswith("sha256:")
    assert "\r" not in a and a.endswith("\n")
