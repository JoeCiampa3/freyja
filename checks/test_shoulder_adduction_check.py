"""check.sim.shoulder_adduction_map (advisory, decision 0043 D5) against synthetic run summaries, including its mutation tests, and against the
committed posture runs. It needs no model, no dataset and no envelope cache: it reads run summaries and data/shoulder/adduction_map.json."""
import json

import pytest

import checklib as cl
import sim_checks as sc

ID = "check.sim.shoulder_adduction_map"
SHA = "m" * 64
FREE0 = sc.shoulder_limits.load().free_limit(0.0)   # the table's free line with the arm hanging (the map's own value there is 0.02; the table is linear between its rows)


def joint(lo_used, hi_used, lo_lim, hi_lim):
    return {"torque_source": "inverse_dynamics", "torque_peak_nm": 1.0, "torque_rms_nm": 1.0, "speed_peak_rad_s": 1.0,
            "power_peak_w": 1.0, "rom_used_deg": [lo_used, hi_used], "rom_limit_deg": [lo_lim, hi_lim], "limit_hit_fraction": 0.0}


def run(scenario, stamp, fe=(0.0, 0.0), aa=(0.0, 0.0), left=None, sha=SHA):
    """A summary whose two arms used flexion `fe` and adduction `aa` (left arm: `left` = (fe, aa), or the same as the right)."""
    lfe, laa = left if left is not None else (fe, aa)
    return {"run_id": f"run.{stamp}-{scenario}", "scenario": {"name": scenario}, "model_sha256": sha,
            "joints": {"shoulder_fe_right": joint(*fe, -57.3, 172.0), "shoulder_aa_right": joint(*aa, -182.7, 47.1),
                       "shoulder_fe_left": joint(*lfe, -57.3, 172.0), "shoulder_aa_left": joint(*laa, -182.7, 47.1),
                       "knee_right": joint(0.0, 10.0, 0.0, 140.0)}}


def write(tmp_path, *summaries):
    for s in summaries:
        d = tmp_path / s["run_id"].removeprefix("run.")
        d.mkdir()
        (d / "summary.json").write_text(json.dumps(s), encoding="utf-8")


def result(tmp_path, monkeypatch, *summaries):
    monkeypatch.setattr(sc, "RUNS_DIR", tmp_path)
    write(tmp_path, *summaries)
    ctx = type("Ctx", (), {"model_sha256": SHA, "snapshot": {}})()
    (res,) = cl.call(cl.REGISTRY[ID], ctx)
    return res


@pytest.mark.check(ID, tier="advisory")
def test_it_is_advisory_and_its_tolerance_is_the_gate_the_map_s_table_is_held_to():
    assert cl.REGISTRY[ID].tier == cl.ADVISORY
    doc = json.loads(sc.shoulder_limits.MAP_FILE.read_text(encoding="utf-8"))
    assert sc.ADDUCTION_MAP_TOL_DEG == doc["table"]["gate_deg"] == 2.0


@pytest.mark.check(ID, tier="advisory")
def test_the_standing_arm_passes(tmp_path, monkeypatch):
    res = result(tmp_path, monkeypatch, run("stand_static", "20261201-0900"), run("hold_pose", "20261201-0901", fe=(0.02, 0.02), aa=(-0.001, -0.001)))
    assert res.status == cl.PASS, res.message
    assert res.measured["posture_runs"] == 2 and res.measured["arms_checked"] == 4
    assert res.measured["smallest_margin_deg"] == pytest.approx(FREE0, abs=0.01)
    assert abs(FREE0) < 0.5                                                      # the hanging arm is on the free line, within the table's accuracy (0043 D3)


@pytest.mark.check(ID, tier="advisory")
def test_mutation_a_hanging_arm_adducted_into_the_body_fails_and_is_named(tmp_path, monkeypatch):
    res = result(tmp_path, monkeypatch, run("stand_static", "20261201-0900", aa=(0.0, 5.0)))
    assert res.status == cl.FAIL
    assert "shoulder_aa_right" in res.message and "shoulder_aa_left" in res.message and "5.0" in res.message and "stand_static" in res.message
    assert res.measured["smallest_margin_deg"] == pytest.approx(FREE0 - 5.0, abs=0.01)


@pytest.mark.check(ID, tier="advisory")
def test_mutation_one_arm_alone_is_enough_and_only_it_is_named(tmp_path, monkeypatch):
    res = result(tmp_path, monkeypatch, run("hold_pose", "20261201-0900", left=((0.0, 0.0), (0.0, 12.0))))
    assert res.status == cl.FAIL and "shoulder_aa_left" in res.message and "shoulder_aa_right" not in res.message


@pytest.mark.check(ID, tier="advisory")
def test_the_tolerance_is_applied_on_the_far_side_of_the_free_line_only(tmp_path, monkeypatch):
    (tmp_path / "in").mkdir()
    (tmp_path / "out").mkdir()
    ok = result(tmp_path / "in", monkeypatch, run("stand_static", "20261201-0900", aa=(0.0, FREE0 + sc.ADDUCTION_MAP_TOL_DEG - 0.1)))
    bad = result(tmp_path / "out", monkeypatch, run("stand_static", "20261201-0900", aa=(0.0, FREE0 + sc.ADDUCTION_MAP_TOL_DEG + 0.1)))
    assert ok.status == cl.PASS and bad.status == cl.FAIL


@pytest.mark.check(ID, tier="advisory")
def test_the_limit_depends_on_flexion(tmp_path, monkeypatch):
    amap = sc.shoulder_limits.load()
    at90 = amap.free_limit(90.0)
    assert at90 > 10.0                                                   # an arm held forward may cross the body (0043: 13.6 at 90 of flexion)
    (tmp_path / "in").mkdir()
    (tmp_path / "out").mkdir()
    ok = result(tmp_path / "in", monkeypatch, run("hold_pose", "20261201-0900", fe=(90.0, 90.0), aa=(at90 - 1.0, at90 - 1.0)))
    bad = result(tmp_path / "out", monkeypatch, run("hold_pose", "20261201-0900", fe=(90.0, 90.0), aa=(at90 + 5.0, at90 + 5.0)))
    assert ok.status == cl.PASS and bad.status == cl.FAIL


@pytest.mark.check(ID, tier="advisory")
def test_a_run_that_used_a_range_of_flexion_is_held_to_the_smallest_free_line_in_it(tmp_path, monkeypatch):
    amap = sc.shoulder_limits.load()
    res = result(tmp_path, monkeypatch, run("hold_pose", "20261201-0900", fe=(0.0, 90.0), aa=(0.0, 10.0)))
    assert res.status == cl.FAIL                                         # 10 is free at 90 of flexion and not anywhere near 0
    assert res.measured["smallest_margin_deg"] == pytest.approx(amap.free_margin(0.0, 90.0, 10.0), abs=0.01)


@pytest.mark.check(ID, tier="advisory")
def test_the_range_sweep_s_adduction_leg_is_reported_by_name_and_does_not_fail(tmp_path, monkeypatch):
    res = result(tmp_path, monkeypatch, run("stand_static", "20261201-0900"),
                 run("rom_sweep", "20261201-0902", fe=(-56.7, 170.3), aa=(-180.9, 46.63)))
    assert res.status == cl.PASS, res.message
    assert "rom_sweep" in res.message and "46.6" in res.message and "single-axis" in res.message
    assert res.measured["rom_sweep_adduction_leg_past_free_deg"] == pytest.approx(46.63 - FREE0, abs=0.01)


@pytest.mark.check(ID, tier="advisory")
def test_with_today_s_box_the_sweep_leg_is_not_past_the_line(tmp_path, monkeypatch):
    res = result(tmp_path, monkeypatch, run("stand_static", "20261201-0900"), run("rom_sweep", "20261201-0902", fe=(-56.7, 170.3), aa=(-180.9, 0.0)))
    assert res.status == cl.PASS and res.measured["rom_sweep_adduction_leg_past_free_deg"] == pytest.approx(-FREE0, abs=0.01)
    assert "reported, not failed" not in res.message


@pytest.mark.check(ID, tier="advisory")
def test_it_reads_the_newest_run_of_each_posture_scenario_for_this_model(tmp_path, monkeypatch):
    res = result(tmp_path, monkeypatch,
                 run("stand_static", "20261201-0900", aa=(0.0, 30.0)),                 # older, bad: superseded
                 run("stand_static", "20261202-0900"),                                   # newest for this model: good
                 run("stand_static", "20261203-0900", aa=(0.0, 30.0), sha="x" * 64))    # newer, bad, another model: not read
    assert res.status == cl.PASS, res.message
    assert res.measured["posture_runs"] == 1 and "20261202-0900" in res.message


@pytest.mark.check(ID, tier="advisory")
def test_it_skips_without_a_posture_run_for_this_model(tmp_path, monkeypatch):
    res = result(tmp_path, monkeypatch, run("rom_sweep", "20261201-0902"), run("stand_static", "20261203-0900", sha="x" * 64))
    assert res.status == cl.SKIP and "stand_static" in res.message


@pytest.mark.check(ID, tier="advisory")
def test_it_skips_without_the_map(tmp_path, monkeypatch):
    monkeypatch.setattr(sc.shoulder_limits, "MAP_FILE", tmp_path / "absent.json")
    res = result(tmp_path, monkeypatch, run("stand_static", "20261201-0900"))
    assert res.status == cl.SKIP and "adduction_map.json" in res.message


@pytest.mark.check(ID, tier="advisory")
def test_a_summary_without_shoulder_joints_is_not_counted(tmp_path, monkeypatch):
    s = run("stand_static", "20261201-0900")
    s["joints"] = {"knee_right": s["joints"]["knee_right"]}
    res = result(tmp_path, monkeypatch, s)
    assert res.status == cl.SKIP


@pytest.mark.check(ID, tier="advisory")
def test_the_committed_posture_runs_are_on_the_free_side():
    amap = sc.shoulder_limits.load()
    seen = 0
    for scenario in sc.POSTURE_SCENARIOS:
        mine = [s for s in sc.runrecord.load_summaries(sc.RUNS_DIR) if s["scenario"]["name"] == scenario]
        assert mine, scenario
        for side, fe_lo, fe_hi, aa_hi, margin in sc.adduction_margins(mine[-1], amap):
            seen += 1
            assert margin >= -sc.ADDUCTION_MAP_TOL_DEG, (mine[-1]["run_id"], side, margin)
            assert abs(margin - FREE0) < 0.1, (mine[-1]["run_id"], side, margin)   # the committed standing arm hangs at 0 adduction, on the line
    assert seen == 4
