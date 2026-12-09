"""dg-004-ankle A2: checks of a2_screen.py's machinery and of the json it wrote. Run: python -m pytest experiments/dg-004-ankle/tests/test_a2_screen.py -q

The json checks read out/a2_screen.json (run a2_screen.py first); the machinery checks recompute one or two entries directly."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

PKG = Path(__file__).resolve().parents[1] / "package"
sys.path.insert(0, str(PKG))

import a2_screen as s  # noqa: E402
import anklelib as al  # noqa: E402

JSON = PKG / "out" / "a2_screen.json"
needs_json = pytest.mark.skipif(not JSON.exists(), reason="run a2_screen.py first")
KIT, GEARED = "cubemars-ri70-kv95", "cubemars-ak80-64-kv80"


def _res():
    return json.loads(JSON.read_text(encoding="utf-8"))


def _scored(res):
    return {i: e for i, e in res["entries"].items() if "skipped" not in e}


@pytest.mark.parametrize("eid", [KIT, GEARED])
def test_pair_at_ie0_is_the_single_on_half_torque_when_the_ie_hinge_stands_still(eid):
    """ie_scale 0: J^T f = (tau_pf, 0) gives f_1 = f_2 = tau_pf / (2N); with qd_ie = 0 the rates are N qd_pf, so each actuator is the single
    actuator on half the torque at the same N, row by row, and the best N and u agree."""
    m = al.motor(eid)
    still = s.trials(zero_ie=True)
    half = s.trials(half=True, zero_ie=True)
    u = s.unit_ports(still, "A", 0.0, 0.26)
    for N in (0.7, 6.3, 41.0):
        p, q = s.pair(m, u, N), s.single(m, half, "A", N, s.ETA_STAGE)
        for k in range(2):
            for r in al.ROWS:
                assert p["actuators"][k][r] == pytest.approx(q[r], rel=1e-9, abs=1e-12)
    bp = s.best_ratio(lambda N: s.pair(m, u, N), s.PAIR_RATIOS)
    bq = s.best_ratio(lambda N: s.single(m, half, "A", N, s.ETA_STAGE), s.PAIR_RATIOS)
    assert bp["r"]["worst_u"] == pytest.approx(bq["r"]["worst_u"], rel=1e-9)
    assert bp["N"] == pytest.approx(bq["N"], rel=1e-9)


def test_scaled_pair_matches_anklelib_map_2dof():
    """pair() scales one N = 1 map; anklelib.worst_over_speeds_2dof maps at N directly (geared entry: the inertia torque is not negligible)."""
    m = al.motor(GEARED)
    for basis, ie, k, N in (("D", 0.5, 0.4, 7.3), ("A", 1.0, 0.26, 0.9)):
        mine = s.pair(m, s.unit_ports(s.trials(), basis, ie, k), N)
        ref = al.worst_over_speeds_2dof((m, m), basis, ie, N * np.array([[1.0, k], [1.0, -k]]), s.ETA_STAGE)
        assert mine["worst_actuator"] == ref["worst_actuator"] and mine["worst_row"] == ref["worst_row"]
        for a, b in zip(mine["actuators"], ref["actuators"]):
            for r in al.ROWS:
                assert a[r] == pytest.approx(b[r], rel=1e-7)  # rounding: the solve at N vs at 1 then / N differs by ~3e-9 relative


def test_single_matches_anklelib_worst_over_speeds_1dof():
    m = al.motor(KIT)
    mine, ref = s.single(m, s.trials(), "D", 23.0, 0.9), al.worst_over_speeds_1dof(m, "D", 23.0, 0.9)
    for r in al.ROWS:
        assert mine[r] == pytest.approx(ref[r], rel=1e-12)


@needs_json
def test_skips_are_the_entries_without_ratings():
    res = _res()
    sk = sorted(i for i, e in res["entries"].items() if "skipped" in e)
    assert sk == ["cubemars-aka60-6-kv80"] + [f"parker-k0{d}{t}-7y" for d in ("32", "44") for t in ("050", "100", "200")]


@needs_json
def test_ideal_not_worse_than_real():
    """Lossless is not worse than eta 0.9 at the optimum. Not an identity at a fixed N: a braking sample's load is multiplied by eta (smaller);
    it holds here because the binding samples are motoring (checked over every entry and basis)."""
    for i, e in _scored(_res()).items():
        for b in ("A", "D"):
            assert e["single"][b]["ideal"]["u"] <= e["single"][b]["real"]["u"] * (1 + 1e-3), (i, b)


@needs_json
def test_link_bound_ordering():
    """Guaranteed by construction: cvt <= link <= fixed_env (one N for all bins is one of the link's choices). link vs u_ideal's envelope row is
    not an identity (that row carries the inertia torque and the refined N); it is reported, and checked here loosely (1 %)."""
    for i, e in _scored(_res()).items():
        for b in ("A", "D"):
            r = e["single"][b]
            assert r["cvt"] <= r["link"] * (1 + 1e-3) and r["link"] <= r["fixed_env"] * (1 + 1e-3), (i, b)
            assert r["link"] <= r["ideal"]["rows"]["envelope"] * 1.01, (i, b)


@needs_json
def test_best_ratio_inside_the_grid_for_passing_results():
    res = _scored(_res())
    for i, e in res.items():
        for b in ("A", "D"):
            r = e["single"][b]["real"]
            if r["u"] <= 1.0:
                assert not r["at_grid_edge"], (i, b)
            for key, p in e["pair"][b].items():
                if p["u"] <= 1.0:
                    assert not p["at_grid_edge"], (i, b, key)


@needs_json
def test_json_is_portable():
    text = JSON.read_text(encoding="utf-8")
    assert "/home/" not in text and ":\\\\" not in text and "Infinity" not in text and "NaN" not in text
