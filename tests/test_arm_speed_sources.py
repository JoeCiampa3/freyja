"""analysis/arm_speed_sources.py (arm speed source brief, Group A, T2).

G-A3: R1 to R3 equal their closed forms from data/shoulder/sources/valevicius2019.yaml to 1e-9, and the memo's numbers; a mutated extract moves
them. Also: Rosenberg's minimum-jerk peak, the 103:1 concept's speed limit and the Cardan bound equal their closed forms."""
import copy
import importlib.util
import json
import math
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-9   # G-A3


def _load(name):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "analysis" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


asp = _load("arm_speed_sources")


@pytest.fixture(scope="module")
def doc():
    return yaml.safe_load((ROOT / asp.EXTRACT).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def built():
    return asp.build()


def closed_forms(rows):
    """The brief's definitions, written out again from the rows: no code shared with the script."""
    elev = [r for r in rows if r["joint"] == "shoulder" and r["dof"] in ("flexion/extension", "abduction/adduction") and r["statistic"] == "mean of peaks"]
    top = max(elev, key=lambda r: r["value"])
    sd = [r["value"] for r in rows if r["statistic"] == "SD" and (r["task"], r["joint"], r["dof"], r["phase"]) == (top["task"], top["joint"], top["dof"], top["phase"])]
    assert len(sd) == 1
    axial = max(r["value"] for r in rows if r["joint"] == "shoulder" and r["dof"] == "internal/external rotation" and r["statistic"] == "mean of peaks")
    return top["value"], top["value"] + 2 * sd[0], axial


def test_ga3_r1_to_r3_equal_their_closed_forms(doc, built):
    r1, r2, r3 = closed_forms(doc["rows"])
    c = built["candidates"]
    assert abs(c["R1"]["value"] - r1) <= TOL
    assert abs(c["R2"]["value"] - r2) <= TOL
    assert abs(c["R3"]["value"] - r3) <= TOL


def test_ga3_the_memos_numbers(built):
    c = built["candidates"]
    assert abs(c["R1"]["value"] - 221.8) <= TOL and (c["R1"]["task"], c["R1"]["phase"], c["R1"]["dof"]) == ("Cup Transfer Task", "Movement 3", "flexion/extension")
    assert abs(c["R2"]["value"] - (221.8 + 2 * 55.0)) <= TOL
    assert abs(c["R3"]["value"] - 178.7) <= TOL and (c["R3"]["task"], c["R3"]["phase"]) == ("Cup Transfer Task", "Movement 3")
    assert abs(c["R3"]["plus_2sd"] - (178.7 + 2 * 54.2)) <= TOL


@pytest.mark.parametrize("which, value", [("Pasta Box Task", 240.0), ("Cup Transfer Task", 230.0)])
def test_ga3_a_mutated_extract_moves_the_rows(doc, which, value):
    rows = copy.deepcopy(doc["rows"])
    target = next(r for r in rows if r["task"] == which and r["joint"] == "shoulder" and r["dof"] == "abduction/adduction"
                  and r["phase"] == "Movement 1" and r["statistic"] == "mean of peaks")
    target["value"] = value
    c = asp.candidates(rows)
    r1, r2, _ = closed_forms(rows)
    assert c["R1"]["value"] == value and abs(c["R2"]["value"] - r2) <= TOL and c["R1"]["dof"] == "abduction/adduction"
    target_ir = next(r for r in rows if r["task"] == which and r["dof"] == "internal/external rotation" and r["statistic"] == "mean of peaks")
    target_ir["value"] = 500.0
    assert asp.candidates(rows)["R3"]["value"] == 500.0


def test_rosenberg_and_its_minimum_jerk_peak(built):
    sourced = yaml.safe_load((ROOT / asp.DEMAND_INPUTS).read_text(encoding="utf-8"))["speed"]["sourced"]
    mean = next(s["value"] for s in sourced if s["id"] == "rosenberg2024_elevation_mean")
    assert built["rosenberg"]["mean"] == mean == 85.7
    assert abs(built["rosenberg"]["minjerk_peak"] - 1.875 * 85.7) <= TOL


def test_the_103_concepts_speed_limit_is_540_over_its_worst_speed_u(built):
    d = json.loads((ROOT / asp.YAW_CONCEPTS).read_text(encoding="utf-8"))
    c = [c for c in d["concepts"] if c["motor"] == "parker-k032100-7y" and c["reducer"] == "maxon-gp-32-hp" and c["ratio"] == 103
         and c["box"]["D_mm"] == 32.0]
    assert len(c) == 1
    assert (d["demand"]["rows"]["info_unloaded_540"]["omega_deg_s"], d["demand"]["rows"]["info_unloaded_540"]["payload"]) == (540.0, "none")
    u = c[0]["rows"]["info_unloaded_540"]["u"]
    k = built["concept_103"]
    assert k["row"] == "reducer_speed" and k["u_at_row"] == u["reducer_speed"] == max(u.values())
    assert abs(k["limit_deg_s"] - 540.0 / u["reducer_speed"]) <= TOL
    # the loaded basis row gives the same limit to the rounding of u (4 decimals): speed is linear in the row
    assert abs(180.0 / c[0]["rows"]["basis_loaded"]["u"]["reducer_speed"] - k["limit_deg_s"]) < 0.05


def test_the_cardan_bound_closed_form(doc, built):
    ctx = [c for c in doc["context"] if c["task"] == "Cup Transfer Task" and c["phase"] == "Movement 3"]
    peak = next(c["value"] for c in ctx if c["statistic"] == "mean of peak angle")
    rom = next(c["value"] for c in ctx if c["statistic"] == "mean of range of motion")
    beta = max(abs(peak), abs(peak - rom))
    assert beta == pytest.approx(28.4, abs=1e-12)
    assert abs(built["cardan_bound_R1"]["lower"] - math.cos(math.radians(beta)) * 221.8) <= TOL


def test_q3_demand_reads_demand_json(built):
    d = json.loads((ROOT / asp.DEMAND).read_text(encoding="utf-8"))["D4"]["3"]
    q = built["q3"]["180"]
    assert abs(q["worst_over_R"] - math.degrees(d["D1_peak_speed_rad_s"]["180"])) <= TOL
    assert abs(q["swing_trials"] - math.degrees(d["D3_swing_peak_speed_rad_s"]["180"]["value"])) <= TOL
    assert abs(q["gain"] - 2.282636664) < 1e-8


def test_degrees_turn_into_radians_through_the_one_shared_constant():
    """Heimdall audit 2, rank 12 (memo 116): the script's own DEG beside tools/cad/units.RAD_PER_DEG is gone."""
    from cad import units
    assert not hasattr(asp, "DEG") and asp.RAD_PER_DEG is units.RAD_PER_DEG
