"""
`ballscrew_lever` (docs/briefs/ariadne/actuator-map-brief.md, T5; adr-0035 D2, D8; brief decision 2), on synthetic fixtures only: no elbow value.

Fixture geometry [design, fixture]: a lever of arm a = 40 mm about the hinge, at theta0 = 20 deg from the frame's +x at hinge zero; the screw's
trunnion pivot at P = (80, -95) mm from the hinge (gamma = -49.9 deg, so theta + theta0 - gamma stays inside 9.9 to 169.9 deg
over the grid, clear of both dead centres); the nut pinned at the lever's tip; lead L = 2 mm; screw efficiency 0.9. The screw length is
s(theta) = |a u(theta + theta0) - P| and the screw angle phi = 2 pi (s(theta) - s(0)) / L.

- G5: the ratio d phi / d theta at each fixture angle equals the closed form (2 pi / L) a |P| sin(theta + theta0 - gamma) / s (gamma the angle of P)
  to 1e-12 relative; the analytic Jacobian agrees with a central difference (step 1e-6 rad) to 1e-7 relative; nut force times L / (2 pi) equals the
  ideal screw torque.
- G2: h round-trips over the fixture grid to 1e-12 rad.
- G1 and G9.

    python -m pytest tests/test_drives_ballscrew.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

from drives import drivefile, elements  # noqa: E402,F401

FIX = {"arm": 40.0, "pivot": [80.0, -95.0], "theta0": 20.0, "lead": 2.0, "screw_efficiency": 0.9}   # [design, fixture], mm, deg
GRID = np.radians(np.arange(-60.0, 100.0 + 1e-9, 0.5))     # mine: the fixture's hinge range, 0.5 deg
FD_STEP = 1e-6            # brief G5: central difference step, rad (stated)
G5_RATIO_REL = 1e-12      # brief G5
G5_JAC_REL = 1e-7         # brief G5
G2_TOL = 1e-12            # brief G2, rad
G1_REL = 1e-9             # brief G1


def screw(**kw):
    return elements.make({"id": "s", "type": "ballscrew_lever", "params": {}}, {**FIX, **kw})


def closed_form_ratio(theta):
    a, (px, py), L = FIX["arm"] / 1000, np.array(FIX["pivot"]) / 1000, FIX["lead"] / 1000
    b = theta + math.radians(FIX["theta0"])
    tip = np.stack([a * np.cos(b), a * np.sin(b)])
    s = np.hypot(tip[0] - px, tip[1] - py)
    gamma = math.atan2(py, px)
    return 2 * math.pi / L * a * math.hypot(px, py) * np.sin(b - gamma) / s


def test_g5_the_ratio_equals_the_closed_form():
    J = screw().jacobian(GRID[None])[:, 0, 0]
    cf = closed_form_ratio(GRID)
    assert np.max(np.abs(J - cf) / np.abs(cf)) <= G5_RATIO_REL


def test_g5_the_analytic_jacobian_agrees_with_a_central_difference():
    el = screw()
    fd = (el.h(GRID[None] + FD_STEP) - el.h(GRID[None] - FD_STEP))[0] / (2 * FD_STEP)
    J = el.jacobian(GRID[None])[:, 0, 0]
    assert np.max(np.abs(fd - J) / np.abs(J)) <= G5_JAC_REL


def test_g5_nut_force_times_lead_over_two_pi_is_the_screw_torque():
    el = screw(screw_efficiency=1.0)
    rng = np.random.default_rng(3)
    tau = rng.uniform(-20, 20, (1, GRID.size))
    out = el.map(GRID[None], np.ones((1, GRID.size)), tau)
    F = out.extras["nut_force_N"][0]
    assert np.max(np.abs(F * FIX["lead"] / 1000 / (2 * math.pi) - out.tau[0]) / np.abs(out.tau[0])) <= 1e-12


def test_g2_h_round_trips_over_the_fixture_grid():
    el = screw()
    assert np.abs(el.inverse(el.h(GRID[None])) - GRID[None]).max() <= G2_TOL


def test_the_fixture_grid_stays_on_one_side_of_the_dead_centres():
    """The ratio keeps one sign over the grid (no toggle point inside it), so h is invertible there."""
    J = screw().jacobian(GRID[None])[:, 0, 0]
    assert (J > 0).all() or (J < 0).all()


@pytest.mark.parametrize("eta", [1.0, 0.9])
def test_g1_the_ballscrew_closes_the_power_balance(eta):
    el = screw(screw_efficiency=eta)
    rng = np.random.default_rng(4)
    om, ta = rng.uniform(-5, 5, (1, GRID.size)), rng.uniform(-20, 20, (1, GRID.size))
    out = el.map(GRID[None], om, ta)
    p_in, p_out = (ta * om)[0], (out.tau * out.omega)[0]
    exp = np.where(p_in >= 0, p_in / eta, p_in * eta)
    assert np.max(np.abs(p_out - exp) / np.maximum(np.abs(exp), 1e-12)) <= G1_REL


@pytest.mark.parametrize("mutation", ["sign", "transpose"])
def test_g9_a_mutated_ballscrew_fails_g1(mutation):
    el = screw()
    el.mutation = mutation
    rng = np.random.default_rng(4)
    om, ta = rng.uniform(-5, 5, (1, GRID.size)), rng.uniform(-20, 20, (1, GRID.size))
    out = el.map(GRID[None], om, ta)
    p_in, p_out = (ta * om)[0], (out.tau * out.omega)[0]
    exp = np.where(p_in >= 0, p_in / 0.9, p_in * 0.9)
    assert np.max(np.abs(p_out - exp) / np.maximum(np.abs(exp), 1e-12)) > 1e-3
