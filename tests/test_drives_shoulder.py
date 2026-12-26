"""
The shoulder's drive and its map (docs/briefs/ariadne/actuator-map-brief.md, T4): drives/jnt.shoulder.yaml and data/drives/jnt.shoulder.json.

- G1 on every shoulder sample of every mapped element (the map's own check, recomputed in a fresh build).
- G6: at the drive file's preload the roll pair's slack side stays taut over every recurring sample; a preload mutated below max |tau| / 2r fails.
- G7: per Bowden element and case, the bound variant's port torque is never below the nominal's where the actuator drives, nor above it where driven.
- G10: two builds are byte-identical (under `fy test --all`), and the committed map equals a fresh build (testkit.attest: byte for byte on one
  platform, within float noise across platforms; CONVENTIONS section 7).
- The brief's findings to report: no sample where the gimbal's A is singular to 1e-6.

    python -m pytest tests/test_drives_shoulder.py
"""
import copy
import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

from drives import cli, drivefile, mapper  # noqa: E402
from testkit import attest  # noqa: E402

JOINT = "jnt.shoulder"
G1_REL = 1e-9             # brief G1


@pytest.fixture(scope="module")
def drive():
    return drivefile.load(cli.drive_path(REPO, JOINT), root=REPO)


@pytest.fixture(scope="module")
def fresh(drive):
    return mapper.build(drive)


def test_the_shoulder_drive_file_is_valid(drive):
    assert drive.errors == [], drive.errors


def test_the_map_passes_its_schema(fresh):
    assert mapper.schema_errors(fresh) == []


def test_the_chain_is_the_briefs(fresh):
    chain = {e["id"]: (e["type"], e["actuator"]) for e in fresh["chain"]}
    assert chain == {"gimbal": ("gimbal", None), "pitch_bowden": ("bowden", "pitch"), "roll_pair": ("cable_pair", "roll"),
                     "roll_bowden": ("bowden", "roll"), "yaw_direct": ("direct", "yaw")}
    assert "provisional" in next(e for e in fresh["chain"] if e["id"] == "yaw_direct")
    assert {p: v["element"] for p, v in fresh["ports"].items()} == {"pitch": "pitch_bowden", "roll": "roll_bowden", "yaw": "yaw_direct"}


def test_the_cases_are_the_two_basis_rows_and_the_simulated_arm_movements_at_the_same_speeds(fresh):
    c, a = fresh["cases"], fresh["checks"]["adapter"]
    assert set(c) == {"loaded", "unloaded", "runs_loaded", "runs_unloaded"}
    assert a["loaded"]["speed_deg_s"] == 180.0 and a["loaded"]["payload"] == "design"
    assert a["unloaded"]["speed_deg_s"] == 221.8 and a["unloaded"]["payload"] == "none"                 # 331.8 before adr-0025 Amendments, 2026-12-26
    assert all(c[k]["entry"] == "coupling" and c[k]["n_trials"] == 94 for k in ("loaded", "unloaded"))
    assert all(c[k]["entry"] == "hinges" and c[k]["n_trials"] == 35 for k in ("runs_loaded", "runs_unloaded"))      # memo 161


def test_g1_on_every_shoulder_sample(fresh):
    assert fresh["checks"]["power_balance"]["max_relative"] <= G1_REL


def test_no_sample_where_the_gimbal_is_singular(fresh):
    for case in fresh["checks"]["gimbal"].values():
        assert case["gimbal_singular_samples"] == 0 and case["gimbal_sigma_min"] > 1e-6


def test_g6_the_roll_preload_keeps_both_sides_taut(fresh):
    p = fresh["checks"]["preload/roll_pair"]
    assert p["pass"] and p["least_slack_margin_N"] >= 0 and sorted(p["recurring_cases"]) == ["loaded", "runs_loaded", "runs_unloaded", "unloaded"]
    assert p["preload_N"] >= p["required_N"]


@pytest.mark.xfail(strict=True, reason="memo 106: the roll loop needs 284.0 N of preload against the 280 N set (memo 94b finding 1); remove when the roll preload is raised (spine-module CAD session) or the loop needs no more than it has; owner Joe; review by 2027-01-11 (memo 111)")
def test_g6_the_roll_loop_stays_taut_through_the_conduit_after_eta_cap(fresh):
    """memo 94b finding 1, Joe 2026-12-07: the preload covers the loop's own D5(a), the strand difference after eta_cap, on every recurring sample."""
    p = fresh["checks"]["preload_loop/roll_bowden"]
    assert p["pass"] and p["slack_samples"] == 0 and p["preload_N"] >= p["required_N"]
    assert p["preload_N"] == fresh["checks"]["preload/roll_pair"]["preload_N"]


def test_g6_a_preload_mutated_below_the_rule_fails(drive, fresh):
    doc = copy.deepcopy(drive.doc)
    need = fresh["checks"]["preload/roll_pair"]["required_N"]
    pair = next(e for a in doc["actuators"] for e in a["chain"] if e["id"] == "roll_pair")
    pair["params"]["preload"] = {"value": need * 0.99, "unit": "N", "source": ["mutation"]}
    d = drivefile.Drive(doc, drive.rel, REPO, drive.build)
    assert not mapper.build(d)["checks"]["preload/roll_pair"]["pass"]


@pytest.mark.parametrize("bowden", ["pitch_bowden", "roll_bowden"])
def test_g7_the_bound_variant_orders_against_the_nominal(fresh, bowden):
    for case in fresh["checks"][f"friction_variants/{bowden}"].values():
        assert case["order_violation_Nm"] == 0.0
        assert case["bound_minus_nominal_abs_tau_Nm"]["driving_max"] > 0


def test_g10_the_committed_map_equals_a_fresh_build():
    assert attest.rebuild_or_attest(cli.map_path(REPO, JOINT), lambda: cli.build_text(REPO, JOINT)) in ("attested", "built")


@attest.all_only()
def test_g10_two_builds_are_byte_identical():
    assert cli.build_text(REPO, JOINT) == cli.build_text(REPO, JOINT)


def test_the_committed_map_carries_its_banner_and_no_timestamp():
    text = cli.map_path(REPO, JOINT).read_text(encoding="utf-8")
    doc = json.loads(text)
    assert doc["generated_by"] == "tools/drives (fy drive map jnt.shoulder)" and doc["inputs"].startswith("sha256:")
    assert "\r" not in text and not any(k in text for k in ('"timestamp"', '"generated_at"', '"date"', '"time"'))
