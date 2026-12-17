"""Spine model brief 1, T3: the V1 column with no springs, in Python (tools/skeleton/spine_machine.py, round 3's solver imported read-only)
and in the page (round 3's own JS port, build_spring_model.SOLVER_JS, on spine_model.json's solver inputs). Gate G3: per-level angles equal
round 3's within 0.05 deg at the 2D page's no-springs cases and five more totals per axis; twist only at T8/9."""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from skeleton import spine_machine as smc  # noqa: E402
from skeleton import spine_model as sm  # noqa: E402

G3_DEG = 0.05            # the brief's gate
TOTALS = {"fe": [-15.0, 10.0, 20.0, 40.0, 60.0], "lb": [-30.0, -15.0, 5.0, 15.0, 30.0]}   # [design] five per axis; 60 is past the reach


@pytest.fixture(scope="module")
def model():
    return sm.load(ROOT)


@pytest.fixture(scope="module")
def r3():
    """Round 3's page data and its own Python case runner (fresh analysis per case, through the page's preset state)."""
    S, B, _, _ = sm.r3_import(ROOT)
    return S, B, B.page_data()


def _cases(B, DATA):
    """The 2D page's own no-springs cases (check_cases, preset 'off', drive-driven ones) and five totals per axis, unloaded."""
    out = [c for c in B.check_cases(DATA) if c["preset"] == "off" and not c["x0"]]
    sums = {"fe": (sum(DATA["human"]["ranges_deg"]["flex"]), sum(DATA["human"]["ranges_deg"]["ext"])), "lat": (sum(DATA["human"]["ranges_deg"]["lb"]),) * 2}
    for ax, tots in TOTALS.items():
        a = "lat" if ax == "lb" else "fe"
        for t in tots:
            frac = t / (sums[a][0] if t >= 0 else sums[a][1])
            out.append({"id": f"{ax} {t:g}", "preset": "off", "axis": a, "frac": frac, "M": [0.0] * 9, "load": f"unloaded {t:g}", "x0": False,
                        "lock": False, "preload": None, "travel_scale": None})
    return out


def _total_deg(S, B, DATA, c):
    S_, B_ = S, B
    rng = DATA["human"]["ranges_deg"]
    s = sum(rng["lb"]) if c["axis"] == "lat" else (sum(rng["flex"]) if c["frac"] >= 0 else sum(rng["ext"]))
    tot = c["frac"] * s
    if abs(c["frac"]) >= 1:
        tot -= math.copysign(math.degrees(1e-7), c["frac"])
    return tot


def test_g3_python_matches_round_3s_case_runner_within_0_05_deg(r3):
    S, B, DATA = r3
    worst = 0.0
    for c in _cases(B, DATA):
        ref = B.py_case(DATA, c)
        ax = "lb" if c["axis"] == "lat" else "fe"
        got = smc.solve(ax, _total_deg(S, B, DATA, c), c["M"], ROOT)
        d = np.max(np.abs(np.array(got["angles_deg"]) - np.array(ref["th_deg"])))
        worst = max(worst, d)
        assert d <= G3_DEG, (c["load"], d)
        assert got["reachable"] == ref["reachable"]
    assert worst <= G3_DEG


def test_the_spine_models_solver_inputs_are_round_3s_page_arrays(model, r3):
    S, B, DATA = r3
    sol = model["machine"]["solver"]
    assert sol["names"] == DATA["names"] == sm.PIVOTS
    for ax in ("fe", "lat"):
        page = DATA["axes"]["detail"][ax]
        for k, v in page.items():
            if k == "names":
                assert sol["axes"][ax][k] == v
            else:
                assert np.allclose(sol["axes"][ax][k], v, atol=1e-9), (ax, k)
        st = DATA["presets"]["off"]
        assert sol["axes"][ax]["T0"] == [float(st["pre"][g]) for g in B.PRE_ORDER[ax]]
    assert DATA["presets"]["off"]["levers"] == "detail" and all(not e["units"] for e in DATA["presets"]["off"]["levels"].values())


HARNESS = r"""
const fs = require('fs');
const S = require(process.argv[2]);
const sol = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const cases = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
const out = [];
const units = S.unitsFromSet({ ring: false, levels: {} }, sol.names);   // no springs: the 'off' preset's empty set, as the page builds it
for (const c of cases) {
  const b = sol.axes[c.axis];
  const d = Object.assign({}, b, { names: sol.names, locked: null });
  const col = new S.SpringColumn(d, units[c.axis]);
  const q = col.xForTotalSafe(c.M, c.total_rad);
  out.push({ th: q.r.th, reachable: q.reachable, reach: q.reach });
}
process.stdout.write(JSON.stringify(out));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
def test_g3_the_pages_js_port_on_the_models_inputs_matches_round_3_within_0_05_deg(model, r3, tmp_path):
    S, B, DATA = r3
    cases = _cases(B, DATA)
    (tmp_path / "solver.js").write_text(smc.solver_js(ROOT), encoding="utf-8")
    (tmp_path / "h.js").write_text(HARNESS, encoding="utf-8")
    (tmp_path / "sol.json").write_text(json.dumps(model["machine"]["solver"]), encoding="utf-8")
    js_in = [{"axis": c["axis"], "M": c["M"], "total_rad": math.radians(_total_deg(S, B, DATA, c))} for c in cases]
    (tmp_path / "c.json").write_text(json.dumps(js_in), encoding="utf-8")
    p = subprocess.run(["node", str(tmp_path / "h.js"), str(tmp_path / "solver.js"), str(tmp_path / "sol.json"), str(tmp_path / "c.json")],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    js = json.loads(p.stdout)
    for c, j in zip(cases, js):
        ref = B.py_case(DATA, c)
        d = np.max(np.abs(np.degrees(j["th"]) - np.array(ref["th_deg"])))
        assert d <= G3_DEG, (c["load"], d)
        assert j["reachable"] == ref["reachable"]


def test_g3_twist_goes_only_to_t8_9_and_the_pivots_take_none(model):
    ang, info = smc.machine_angles(model, {"ar": 20.0})
    for L in sm.LEVELS:
        assert ang[L]["ar"] == (20.0 if L == "T8/9" else 0.0)
    for L in sm.LEVELS[:7]:
        assert ang[L] == {"fe": 0.0, "lb": 0.0, "ar": 0.0}


def test_a_twist_past_the_joints_range_is_refused_not_clipped(model):
    smc.machine_angles(model, {"ar": -30.9})
    with pytest.raises(sm.RangeRefused, match="refused, not clipped"):
        smc.machine_angles(model, {"ar": 31.0})


def test_forward_60_is_past_the_reach_and_is_shown_at_its_reach(model):
    r = smc.solve("fe", 60.0, None, ROOT)
    assert r["reachable"] is False and r["reach_deg"] == pytest.approx(model["machine"]["stop_sums_deg"]["flex"], abs=1e-3)
    assert sum(r["angles_deg"]) == pytest.approx(r["reach_deg"] - math.degrees(1e-4), abs=1e-6)


def test_with_no_springs_the_commanded_upright_is_not_straight(model):
    """A finding pinned (memo 130): at a total of 0 the solver puts levels on their stops in opposite directions."""
    for ax in ("fe", "lb"):
        r = smc.solve(ax, 0.0, None, ROOT)
        assert sum(r["angles_deg"]) == pytest.approx(0.0, abs=1e-6)
        assert max(abs(a) for a in r["angles_deg"]) > 1.0


def test_the_served_solver_is_round_3s_source_text():
    js = smc.solver_js(ROOT)
    assert js.startswith("// ===== column solver: a line-for-line port of springlib.SpringColumn")
    assert "class SpringColumn" in js and "xForTotalSafe" in js and "X_LIMIT = 20.0 * Math.pow(2, 13)" in js
