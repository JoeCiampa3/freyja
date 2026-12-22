"""Spine model brief 1, T3: the V1 column, in Python (tools/skeleton/spine_machine.py, round 3's solver imported read-only) and in the page
(round 3's own JS port, build_spring_model.SOLVER_JS, on spine_model.json's solver inputs). Gate G3: per-level angles equal round 3's within
0.05 deg at the 2D page's cases and five more totals per axis, for each of round 3's spring sets (no springs, the brief's machine; and the
stock springs that fit, balanced units, round 2's ring: memo 130, Joe's decision 2); twist only at T8/9."""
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


def _cases(B, DATA, preset="off"):
    """The 2D page's own cases for a spring set (check_cases, drive-driven, no preload or travel change) and five totals per axis,
    unloaded."""
    out = [c for c in B.check_cases(DATA) if c["preset"] == preset and not c["x0"] and c["preload"] is None and c["travel_scale"] is None]
    sums = {"fe": (sum(DATA["human"]["ranges_deg"]["flex"]), sum(DATA["human"]["ranges_deg"]["ext"])), "lat": (sum(DATA["human"]["ranges_deg"]["lb"]),) * 2}
    for ax, tots in TOTALS.items():
        a = "lat" if ax == "lb" else "fe"
        for t in tots:
            frac = t / (sums[a][0] if t >= 0 else sums[a][1])
            out.append({"id": f"{ax} {t:g}", "preset": preset, "axis": a, "frac": frac, "M": [0.0] * 9, "load": f"unloaded {t:g}", "x0": False,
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


def test_the_spring_sets_are_round_3s_presets_on_the_lead_less_the_formula():
    """Memo 130, Joe's decision 2: round 3's spring presets as machine columns. 'formula' is a sizing tool with a free T_full, not a set."""
    _, B, _, _ = sm.r3_import(ROOT)
    assert smc.SETS == ("off", "stock", "couple", "ring") and smc.DEFAULT_SET == "off"
    assert set(smc.SETS) == set(B.PRESET_ORDER) - {"formula"}


@pytest.mark.parametrize("springs", smc.SETS)
def test_g3_python_matches_round_3s_case_runner_within_0_05_deg(r3, springs):
    S, B, DATA = r3
    worst, cases = 0.0, _cases(B, DATA, springs)
    assert len(cases) >= 11
    for c in cases:
        ref = B.py_case(DATA, c)
        ax = "lb" if c["axis"] == "lat" else "fe"
        got = smc.solve(ax, _total_deg(S, B, DATA, c), c["M"], ROOT, springs=springs)
        d = np.max(np.abs(np.array(got["angles_deg"]) - np.array(ref["th_deg"])))
        worst = max(worst, d)
        assert d <= G3_DEG, (springs, c["load"], d)
        assert got["reachable"] == ref["reachable"], (springs, c["load"])
    assert worst <= G3_DEG


def test_the_spine_models_solver_inputs_are_round_3s_page_arrays(model, r3):
    S, B, DATA = r3
    sol = model["machine"]["solver"]
    assert sol["names"] == DATA["names"] == sm.PIVOTS
    assert sol["order"] == list(smc.SETS) and sol["default"] == smc.DEFAULT_SET and set(sol["sets"]) == set(smc.SETS)
    for k in smc.SETS:
        st, got = DATA["presets"][k], sol["sets"][k]
        assert got["levers"] == st["levers"] and got["ring"] == st["ring"]
        assert got["label"] == DATA["preset_info"]["labels"][k]
        for ax in ("fe", "lat"):
            page = dict(DATA["axes"][st["levers"]][ax])
            if st["ring"]:   # the page's buildColumns: the ring's joint stiffness on the lever set's arrays
                page.update(DATA["ring_kj"][ax])
            for key, v in page.items():
                if key == "names":
                    assert got["axes"][ax][key] == v
                else:
                    assert np.allclose(got["axes"][ax][key], v, atol=1e-9), (k, ax, key)
            assert got["axes"][ax]["T0"] == [float(st["pre"][g]) for g in B.PRE_ORDER[ax]]
        want = B.state_to_set(st, DATA["lever_sets"])
        assert json.dumps(got["spring_set"], sort_keys=True) == json.dumps(json.loads(json.dumps(want)), sort_keys=True), k
    assert all(not e["units"] for e in DATA["presets"]["off"]["levels"].values())


HARNESS = r"""
const fs = require('fs');
const S = require(process.argv[2]);
const sol = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const cases = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
const out = [];
const set = sol.sets[process.argv[5]];
const units = S.unitsFromSet(set.spring_set, sol.names);   // the preset's spring set, as the page builds it
for (const c of cases) {
  const b = set.axes[c.axis];
  const d = Object.assign({}, b, { names: sol.names, locked: null });
  const col = new S.SpringColumn(d, units[c.axis]);
  const q = col.xForTotalSafe(c.M, c.total_rad);
  out.push({ th: q.r.th, reachable: q.reachable, reach: q.reach });
}
process.stdout.write(JSON.stringify(out));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
@pytest.mark.parametrize("springs", smc.SETS)
def test_g3_the_pages_js_port_on_the_models_inputs_matches_round_3_within_0_05_deg(model, r3, tmp_path, springs):
    S, B, DATA = r3
    cases = _cases(B, DATA, springs)
    (tmp_path / "solver.js").write_text(smc.solver_js(ROOT), encoding="utf-8")
    (tmp_path / "h.js").write_text(HARNESS, encoding="utf-8")
    (tmp_path / "sol.json").write_text(json.dumps(model["machine"]["solver"]), encoding="utf-8")
    js_in = [{"axis": c["axis"], "M": c["M"], "total_rad": math.radians(_total_deg(S, B, DATA, c))} for c in cases]
    (tmp_path / "c.json").write_text(json.dumps(js_in), encoding="utf-8")
    p = subprocess.run(["node", str(tmp_path / "h.js"), str(tmp_path / "solver.js"), str(tmp_path / "sol.json"), str(tmp_path / "c.json"),
                        springs],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    js = json.loads(p.stdout)
    for c, j in zip(cases, js):
        ref = B.py_case(DATA, c)
        d = np.max(np.abs(np.degrees(j["th"]) - np.array(ref["th_deg"])))
        assert d <= G3_DEG, (springs, c["load"], d)
        assert j["reachable"] == ref["reachable"], (springs, c["load"])


def test_machine_angles_take_the_spring_set_and_refuse_an_unknown_one(model):
    off, _ = smc.machine_angles(model, {"fe": 20.0})
    stock, info = smc.machine_angles(model, {"fe": 20.0}, springs="stock")
    assert sum(stock[L]["fe"] for L in sm.PIVOTS) == pytest.approx(20.0, abs=1e-6) and info["fe"]["reachable"]
    assert max(abs(off[L]["fe"] - stock[L]["fe"]) for L in sm.PIVOTS) > 0.1
    with pytest.raises(ValueError, match="no spring set"):
        smc.machine_angles(model, {"fe": 20.0}, springs="formula")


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
