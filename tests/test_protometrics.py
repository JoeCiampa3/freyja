"""
Controller prototype brief 1, section 5: the gate metrics against planted violations. For every metric a hand-made trace
with the fault in it must fail, the same trace stopping just short of the fault must pass, and so must the clean trace.
No MuJoCo, no simulation. The thresholds come from the pinned sim/scenarios/proto/gates.yaml.
"""
import copy
import hashlib
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import protometrics as pm  # noqa: E402
import protoplants as pp  # noqa: E402

GATES_FILE = REPO / "sim" / "scenarios" / "proto" / "gates.yaml"
GATES_SHA256 = "8e5defeeba00460d2e97599494de9fa1eb82b6d3a7019d0de06dc71e01616702"   # brief section 4.1: only Joe changes the file
# (10f795fef094... as dispatched; 489cd157612a... after Joe asked for stand.quiet.knee_flexion_max_deg, 2026-12-17;
# ae0687efb072... after Joe's yes to walking_rules.contact_gap, 2026-12-24; 8e5defeeba00... after Joe's yes to common.arm_limits
# and the elbow's 8.5 N m, 2026-12-27)
GATES = yaml.safe_load(GATES_FILE.read_text(encoding="utf-8"))


def test_the_gates_file_is_the_one_joe_approved():
    assert hashlib.sha256(GATES_FILE.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == GATES_SHA256


def test_the_gates_file_names_the_committed_model():
    model = hashlib.sha256((REPO / "sim" / "models" / "freyja.xml").read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    assert model.startswith(GATES["model_sha256_prefix"])


# ------------------------------------------------------------------------------ the planted violations

@pytest.mark.parametrize("plant", pp.PLANTS, ids=[p[0] for p in pp.PLANTS])
def test_planted_violation_is_caught_and_its_near_miss_is_not(plant):
    r = pp.run_plant(plant, GATES)
    assert r["clean_ok"], "the clean trace must pass"
    assert r["near_miss_ok"], "the trace that stops short of the fault must pass"
    assert not r["violation_ok"], "the planted fault must fail"


@pytest.mark.parametrize("plant", pp.NOT_FAULTS, ids=[p[0] for p in pp.NOT_FAULTS])
def test_what_is_not_a_fault_passes(plant):
    assert pp.run_not_fault(plant, GATES)["passed"]


def test_every_metric_the_brief_lists_has_a_plant():
    # brief section 5: fall, slip, twist, tip, scuff, flight, centre of pressure, torque, locked joint, self contact, cadence, speed, drift
    listed = {"fall", "foot_slip", "foot_yaw_slip", "loaded_foot_roll", "scuff", "flight", "cop_margin", "torque_sanity", "locked_joints",
              "leg_self_contact", "cadence", "mean_speed", "lateral_deviation"}
    assert listed <= {p[1] for p in pp.PLANTS}


def test_every_failing_metric_a_rule_set_can_return_has_a_plant():
    planted = {p[1] for p in pp.PLANTS}
    for rules in (["fall", "joints", "torque_sanity", "arm_limits", "leg_self_contact", "standing_rules"], ["walking_rules"]):
        for f in pm.apply_rules(pp.clean_walk(), GATES, rules):
            assert f["metric"] in planted or f["metric"] == "arm_body_contact", f["metric"]


def test_the_clean_traces_pass_every_rule_of_their_gates():
    stand = pm.apply_rules(pp.clean_stand(), GATES, ["fall", "joints", "torque_sanity", "arm_limits", "leg_self_contact", "standing_rules"])
    walk = pm.apply_rules(pp.clean_walk(), GATES, ["fall", "joints", "torque_sanity", "arm_limits", "leg_self_contact", "walking_rules"])
    assert all(f["ok"] for f in stand + walk), [f for f in stand + walk if not f["ok"]]


def test_a_walk_fails_the_standing_rules_and_a_fall_is_dated():
    walk = {f["metric"]: f for f in pm.apply_rules(pp.clean_walk(), GATES, ["standing_rules"])}
    assert not walk["sole_lift"]["ok"] and not walk["sole_move"]["ok"]
    tr = pp.clean_stand()
    tr["other_floor"][1500:] = True
    f = pm.fall(tr, GATES["common"]["fall"])
    assert not f["ok"] and f["at_s"] == pytest.approx(3.0) and "floor" in f["detail"]


def test_run_all_reports_every_plant_and_one_miss_spoils_it(monkeypatch):
    r = pp.run_all(GATES)
    assert r["all_caught"] and len(r["plants"]) == len(pp.PLANTS) and len(r["not_faults"]) == len(pp.NOT_FAULTS)
    monkeypatch.setattr(pm, "flight", lambda trace, bw: pm.finding("flight", True, 0, 0, "steps"))   # a metric with no teeth
    r = pp.run_all(GATES)
    assert not r["all_caught"]
    assert [p["name"] for p in r["plants"] if not p["caught"]] == ["flight: neither foot loaded"]


METRIC_FUNCTIONS = ["fall", "torque_sanity", "arm_limits", "passive_untouched", "locked_joints", "joint_range", "leg_self_contact", "cop_margin", "no_step",
                    "foot_slip", "foot_yaw_slip", "loaded_foot_roll", "scuff", "flight", "quiet_excursion", "push_recovery", "at_rest",
                    "step_count", "mean_speed", "lateral_deviation", "final_heading", "cadence", "trunk_pitch_swing", "knee_bend",
                    "circle_radius", "heading_change", "leg_length", "turn_time", "turn_drift", "final_position", "arm_pose"]


@pytest.mark.parametrize("name", METRIC_FUNCTIONS)
def test_a_metric_that_always_passes_is_noticed(name, monkeypatch):
    """The mutation test of the plants themselves: each metric in turn is made toothless, and the plants must say so."""
    real = getattr(pm, name)

    def toothless(*args, **kw):
        out = real(*args, **kw)
        for f in (out if isinstance(out, list) else [out]):
            f["ok"] = True
        return out
    monkeypatch.setattr(pm, name, toothless)
    r = pp.run_all(GATES)
    assert not r["all_caught"], f"no plant noticed that {name} cannot fail"


def test_a_metric_that_always_fails_is_noticed(monkeypatch):
    real = pm.foot_slip

    def jumpy(*args, **kw):
        return {**real(*args, **kw), "ok": False}
    monkeypatch.setattr(pm, "foot_slip", jumpy)
    assert not pp.run_all(GATES)["all_caught"]


def test_the_metric_list_above_is_every_metric_in_the_module():
    import inspect
    helpers = {"finding", "base_name", "contact_episodes", "contact_n", "foot_contacts", "touchdowns", "apply_rules", "joint_loads", "arm_body_contact"}
    public = {n for n, f in inspect.getmembers(pm, inspect.isfunction) if not n.startswith("_") and f.__module__ == pm.__name__}
    assert public - helpers == set(METRIC_FUNCTIONS)


# ------------------------------------------------------------------------------ definitions, against hand-computed numbers

def test_knee_bend_is_the_largest_knee_flexion_after_the_settle():
    """Joe, 2026-12-17: no crouch at quiet stand (gates.yaml stand.quiet.knee_flexion_max_deg). value: the largest flexion of
    either knee, in degrees, from 5 s to the end of the run (the stance may ramp in before that)."""
    tr = pp.clean_stand()
    r, l = tr["joints"].index("knee_right"), tr["joints"].index("knee_left")
    tr["q"][:, r] = math.radians(3.0)
    tr["q"][tr["t"] < 5.0, l] = math.radians(30.0)       # bent before 5 s: not judged
    tr["q"][tr["t"] >= 5.0, l] = math.radians(4.0)
    f = pm.knee_bend(tr, 5.0)
    assert f["ok"] and f["value"] == pytest.approx(4.0) and f["detail"] == "knee_left" and f["unit"] == "deg"
    tr["q"][-1, r] = math.radians(6.0)
    f = pm.knee_bend(tr, 5.0)
    assert not f["ok"] and f["value"] == pytest.approx(6.0) and f["detail"] == "knee_right"


def test_contact_episodes_and_their_cut_flags():
    fz = np.array([5, 5, 0, 0, 5, 5, 5, 0, 0.5, 0, 5], dtype=float)
    assert pm.contact_episodes(fz, 1.0) == [(0, 2, True, False), (4, 7, False, False), (10, 11, False, True)]
    assert pm.contact_episodes(np.zeros(4), 1.0) == []
    assert pm.contact_episodes(np.full(3, 9.0), 1.0) == [(0, 3, True, True)]


def test_a_foot_is_in_contact_above_five_percent_of_body_weight():
    """Joe's decision of 2026-12-17 (memo 129b, decision 1): the contact line is 5 % of body weight, not 1 N. The soft floor's
    leftover force after a clean lift (about 1.3 N for 1.5 ms) is then not a contact, and so neither a scuff nor a step."""
    tr = pp.clean_walk()
    w = tr["weight_n"]
    assert pm.CONTACT_BW == 0.05 and pm.contact_n(tr) == pytest.approx(0.05 * w)
    f = tr["feet"]["left"]
    eps = [e for e in pm.contact_episodes(f["fz"], pm.contact_n(tr)) if not (e[2] or e[3])]
    a = eps[1][1] + 20                                # 40 ms into a swing
    assert not (f["fz"][a - 5:a + 15] > 0).any()
    before = (pm.scuff(tr, 0.1)["ok"], len(pm.touchdowns(tr)))
    f["fz"][a:a + 6] = 0.04 * w                       # a 12 ms touch below the line: not a contact
    assert (pm.scuff(tr, 0.1)["ok"], len(pm.touchdowns(tr))) == before
    f["fz"][a:a + 6] = 0.06 * w                       # the same touch above the line: a scuff and one more touchdown
    assert not pm.scuff(tr, 0.1)["ok"] and len(pm.touchdowns(tr)) == before[1] + 1


def test_a_brief_dip_under_the_line_that_never_lets_go_of_the_floor_is_one_contact():
    """Memo 129d (2026-12-19; Joe delegated the millisecond-scale contact numbers on 2026-12-17). Measured on the 18 failing runs
    of M2 pass 8: 25 of 34 gaps between a foot's contacts lasted 0.25 to 2.5 ms with the floor force at 14 to 31 N, just under
    the 31.9 N line: the soft floor's force ripples across the line while the sole is still in the floor. Each one counted as a
    scuff and as a step. A foot that leaves the floor (force to zero, 9 gaps) or stays off for a swing is a different thing and
    is still judged. Rule: two contacts of a foot separated by less than CONTACT_MERGE_S (the floor contact's time constant,
    MuJoCo's default 0.02 s, which the model uses) during which the force never fell below CONTACT_RELEASE_N (1 N, the contact
    line of memo 129) are one contact."""
    assert pm.CONTACT_RELEASE_N == 1.0 and pm.CONTACT_MERGE_S == 0.02
    tr = pp.clean_walk()
    w = tr["weight_n"]
    f = tr["feet"]["left"]
    eps = [e for e in pm.contact_episodes(f["fz"], pm.contact_n(tr)) if not (e[2] or e[3])]
    b = eps[1][1]                                     # the end of a stance: dips are planted 16 ms before it (DT is 2 ms)
    clean = (pm.scuff(tr, 0.1)["ok"], len(pm.touchdowns(tr)), len(list(pm._stances(tr, "left", 0.2))))
    assert clean[0]
    keep = f["fz"].copy()

    f["fz"][b - 8:b - 5] = 0.04 * w                   # 6 ms at 25.6 N, then a 10 ms tail above the line: the ripple
    assert (pm.scuff(tr, 0.1)["ok"], len(pm.touchdowns(tr)), len(list(pm._stances(tr, "left", 0.2)))) == clean

    f["fz"][:] = keep
    f["fz"][b - 8:b - 5] = 0.0                        # the same gap with the foot off the floor: chatter, a scuff and a touchdown
    assert not pm.scuff(tr, 0.1)["ok"] and len(pm.touchdowns(tr)) == clean[1] + 1

    f["fz"][:] = keep
    f["fz"][b - 8:b - 5] = [0.04 * w, 0.5, 0.04 * w]  # one sample under 1 N inside the gap: it let go
    assert not pm.scuff(tr, 0.1)["ok"] and len(pm.touchdowns(tr)) == clean[1] + 1

    f["fz"][:] = keep
    f["fz"][b - 15:b - 5] = 0.04 * w                  # 20 ms under the line, not shorter than the time constant: two contacts
    assert not pm.scuff(tr, 0.1)["ok"] and len(pm.touchdowns(tr)) == clean[1] + 1

    f["fz"][:] = keep
    f["fz"][b - 14:b - 5] = 0.04 * w                  # 18 ms: one contact
    assert (pm.scuff(tr, 0.1)["ok"], len(pm.touchdowns(tr))) == clean[:2]


def test_merged_contact_episodes_keep_their_cut_flags_and_the_raw_ones_are_unchanged():
    fz = np.array([5, 5, 2, 5, 5, 0, 5, 2, 2, 2, 5], dtype=float)
    assert pm.contact_episodes(fz, 4.0) == [(0, 2, True, False), (3, 5, False, False), (6, 7, False, False), (10, 11, False, True)]
    # gaps of 1 step (force 2), 1 step (force 0) and 3 steps (force 2); merge gaps shorter than 3 steps that stay at or above 1
    assert pm.contact_episodes(fz, 4.0, release_n=1.0, merge_steps=3) == [(0, 5, True, False), (6, 7, False, False), (10, 11, False, True)]
    assert pm.contact_episodes(fz, 4.0, release_n=1.0, merge_steps=4) == [(0, 5, True, False), (6, 11, False, True)]


def test_base_name_strips_the_side_only():
    assert pm.base_name("hip_fe_right") == "hip_fe" and pm.base_name("ankle_ie_left") == "ankle_ie" and pm.base_name("lsj_fe") == "lsj_fe"


def test_torque_value_is_the_share_of_the_limit_and_names_the_joint():
    tr = pp.clean_stand(1.0)
    tr["tau"][10, tr["joints"].index("knee_right")] = -158.5     # half of the knee's 317
    tr["tau"][20, tr["joints"].index("elbow_right")] = 6.375     # three quarters of the elbow's 8.5
    f = pm.torque_sanity(tr, GATES["common"]["torque_sanity_nm"])
    assert f["ok"] and f["value"] == pytest.approx(0.75) and "elbow_right" in f["detail"] and f["at_s"] == pytest.approx(0.04)


def test_torque_at_exactly_the_limit_passes():
    tr = pp.clean_stand(1.0)
    tr["tau"][10, tr["joints"].index("lsj_ax")] = 34.0
    assert pm.torque_sanity(tr, GATES["common"]["torque_sanity_nm"])["ok"]


def test_cop_margin_is_the_distance_to_the_nearest_edge_in_mm_and_skips_the_settle_time():
    tr = pp.clean_stand(2.0)
    tr["feet"]["left"]["cop_sole"][:] = [pp.SOLE[1] - 0.012, 0.0]        # 12 mm inside the toe edge
    assert pm.cop_margin(tr, 5, 0.05)["value"] == pytest.approx(12.0)
    tr["feet"]["right"]["cop_sole"][:100] = [pp.SOLE[1] + 0.02, 0.0]     # outside, but only during the first 0.2 s
    assert pm.cop_margin(tr, 5, 0.05)["value"] == pytest.approx(12.0)
    tr["feet"]["right"]["cop_sole"][300] = [0.0, pp.SOLE[3] + 0.004]     # 4 mm outside the inner edge at 0.6 s
    f = pm.cop_margin(tr, 5, 0.05)
    assert not f["ok"] and f["value"] == pytest.approx(-4.0) and f["detail"] == "right" and f["at_s"] == pytest.approx(0.6)


def test_a_loaded_foot_without_a_centre_of_pressure_fails():
    tr = pp.clean_stand(2.0)
    tr["feet"]["left"]["cop_sole"][400] = np.nan
    assert not pm.cop_margin(tr, 5, 0.05)["ok"]


def test_slip_is_the_excursion_from_the_start_of_the_stance_not_the_path():
    tr = pp.clean_walk()
    m = pp._first_stance(tr, "left", 0.2)
    idx = np.flatnonzero(m)
    half = len(idx) // 2
    v = tr["feet"]["left"]["slip_vel_xy"]
    v[idx[:half], 1] = 0.006 / (half * pp.DT)        # 6 mm out ...
    v[idx[half:2 * half], 1] = -0.006 / (half * pp.DT)   # ... and 6 mm back
    f = pm.foot_slip(tr, 10, 0.2)
    assert f["ok"] and f["value"] == pytest.approx(6.0, abs=0.05) and "path 12.0 mm" in f["detail"]


def test_slip_does_not_carry_from_one_stance_to_the_next():
    tr = pp.clean_walk()
    for side in pm.SIDES:
        f = tr["feet"][side]
        loaded = f["fz"] > 0.2 * tr["weight_n"]
        for a, b, _, _ in pm.contact_episodes(f["fz"], pm.contact_n(tr)):
            n = loaded[a:b].sum()
            f["slip_vel_xy"][a:b][loaded[a:b], 0] = 0.007 / (n * pp.DT)   # every stance slides 7 mm the same way
    f = pm.foot_slip(tr, 10, 0.2)
    assert f["ok"] and f["value"] == pytest.approx(7.0, abs=0.05)


def test_cadence_and_speed_of_the_clean_walk_are_what_it_was_built_with():
    tr = pp.clean_walk(speed=0.5, step_s=0.75, steps=28)
    assert pm.cadence(tr, 2.0, 8.0)["value"] == pytest.approx(80.0)
    assert pm.cadence(tr, 2.0, 8.0)["ok"]                                       # report only without a band
    assert pm.mean_speed(tr, 2.0, 8.0, [0.45, 0.55])["value"] == pytest.approx(0.5)
    assert [s for _, s in pm.touchdowns(tr)][:4] == ["left", "right", "left", "right"]


def test_step_count_ignores_the_stance_that_was_already_down():
    tr = pp.clean_stand()
    assert pm.step_count(tr, 2.0, 3)["value"] == 0


def test_scuff_ignores_an_episode_cut_by_the_end_of_the_run():
    tr = pp.clean_stand(2.0)
    f = tr["feet"]["left"]
    f["fz"][500:] = 0.0
    f["fz"][-10:] = 50.0       # 20 ms of contact, but the run ends in it
    assert pm.scuff(tr, 0.1)["ok"]
    f["fz"][-10:] = 0.0
    f["fz"][700:710] = 50.0    # the same 20 ms inside the run
    assert not pm.scuff(tr, 0.1)["ok"] and pm.scuff(tr, 0.1)["value"] == pytest.approx(0.02)


def test_quiet_excursion_is_measured_from_the_mean_of_5_to_10_s_and_ignores_the_first_5_s():
    tr = pp.clean_stand(12.0)
    tr["com_xy"][:, 0] = 0.004
    tr["com_xy"][tr["t"] < 4.0, 0] = 0.05           # she walks her weight forward first: allowed
    tr["com_xy"][5600, 1] = 0.003
    f = pm.quiet_excursion(tr, 10)
    assert f["ok"] and f["value"] == pytest.approx(3.0, abs=0.01)


def test_recovery_reference_is_the_position_before_the_push():
    tr = pp.clean_stand(12.0)
    tr["com_xy"][:, 0] = 0.03                         # she stands 30 mm forward throughout: that is home, not an error
    f = pm.push_recovery(tr, 6.0, 3, 20, 0.02)
    assert all(x["ok"] for x in f) and f[0]["value"] == pytest.approx(0.0, abs=1e-9)


def test_joint_loads_are_peak_rms_speed_and_positive_power():
    tr = pp.clean_stand(0.01)
    j = tr["joints"].index("knee_right")
    tr["tau"][:, j] = [3.0, -4.0, 0.0, 0.0, 0.0]
    tr["qd"][:, j] = [2.0, 1.0, -5.0, 0.0, 0.0]
    loads = pm.joint_loads(tr)["knee_right"]
    assert loads["torque_peak_nm"] == 4.0 and loads["speed_peak_rad_s"] == 5.0 and loads["power_positive_peak_w"] == 6.0
    assert loads["torque_rms_nm"] == pytest.approx(math.sqrt(25 / 5))
    assert loads["torque_held_20ms_nm"] == 0.0


def test_the_held_torque_leaves_a_jolt_out_and_keeps_a_plateau():
    tau = np.zeros((400, 2))
    tau[50:60, 0], tau[200:300, 0], tau[250, 0] = 90.0, -20.0, -35.0        # a jolt; a plateau with a jolt in it
    tau[10:87, 1] = 7.0                                                     # 77 steps: too short for 80
    assert list(pm._held_torque(tau, 80)) == [20.0, 0.0]
    assert list(pm._held_torque(tau, 77)) == [20.0, 7.0] and list(pm._held_torque(tau, 1)) == [90.0, 7.0]
    brute = np.array([[np.abs(tau[i:i + 37, j]).min() for i in range(364)] for j in range(2)]).max(axis=1)
    assert np.array_equal(pm._held_torque(tau, 37), brute)
    assert list(pm._held_torque(tau, 9999)) == [0.0, 0.0]


def test_apply_rules_refuses_a_rule_it_does_not_know():
    with pytest.raises(ValueError):
        pm.apply_rules(pp.clean_stand(1.0), GATES, ["standing_rules for the holds"])


def test_final_heading_and_drift_are_changes_from_the_start():
    tr = pp.clean_walk()
    tr["pelvis_yaw"][:] = math.radians(40.0)
    tr["pelvis_xy"][:, 1] = 1.0
    assert pm.final_heading(tr, 10)["value"] == pytest.approx(0.0) and pm.lateral_deviation(tr, 0.2)["value"] == pytest.approx(0.0)
    tr["pelvis_yaw"][-1] = math.radians(40.0 + 180.0 + 4.0)
    assert pm.final_heading(tr, 10, target_deg=180.0)["value"] == pytest.approx(4.0)


def _fine_walk(step_s=0.00025):
    """clean_walk sampled at the simulator's own step (its feet only), so that a gap can be shorter than 2 ms."""
    tr = pp.clean_walk()
    k = int(round(pp.DT / step_s))
    n = len(tr["t"]) * k
    tr["t"] = np.arange(n) * step_s
    for f in tr["feet"].values():
        for key, v in f.items():
            if key != "sole_rect":
                f[key] = np.repeat(v, k, axis=0)
    return tr


def test_a_foot_is_off_the_floor_only_after_2_ms_or_a_tenth_of_a_millimetre():
    """Memo 129j (Joe's decision of 2026-12-23: "ignore gaps under 2 ms", one step of the 500 Hz controller). Walking at 1.4 m/s
    the simulator lost the pressed toe's contact for exactly one of its own steps (0.25 ms; 0.125 at half the step) in every stride,
    the toe's lowest edge at most 0.025 mm up. The height limit is what a foot leaving at 0.05 m/s has reached in those 2 ms."""
    gap = GATES["walking_rules"]["contact_gap"]       # the gates file says what is tested (audit 6), and the code reads it there
    assert gap == {"ignored_under_ms": 2, "unless_risen_mm": 0.1}
    assert pm.CONTACT_BLINK_S == gap["ignored_under_ms"] / 1000.0 == 0.002
    assert pm.CONTACT_BLINK_LIFT_M == gap["unless_risen_mm"] / 1000.0 == 0.0001
    tr = _fine_walk()
    f = tr["feet"]["left"]
    eps = [e for e in pm.contact_episodes(f["fz"], pm.contact_n(tr)) if not (e[2] or e[3])]
    b = eps[1][1] - 60                                # 15 ms before the end of a stance
    keep, low = f["fz"].copy(), f["low_z"].copy()
    clean = (len(pm.touchdowns(tr)), len(pm.foot_contacts(tr, "left")))
    assert pm.scuff(tr, 0.1)["ok"] and pm.scuff(tr, 0.1)["detail"] in pm.SIDES

    def judged(steps, lift_m):
        f["fz"][:], f["low_z"][:] = keep, low
        f["fz"][b:b + steps] = 0.0
        f["low_z"][b:b + steps] = lift_m
        s = pm.scuff(tr, 0.1)
        return s, (len(pm.touchdowns(tr)), len(pm.foot_contacts(tr, "left")))

    s, n = judged(1, 0.000025)
    assert s["ok"] and n == clean and "1 gap under 2 ms ignored" in s["detail"] and "without that 1 contact under 0.1 s" in s["detail"]
    s, n = judged(7, 0.0001)                          # 1.75 ms, at the height limit
    assert s["ok"] and n == clean
    for steps, lift in ((8, 0.0), (1, 0.00011), (40, 0.0)):       # 2 ms; one step but higher; long and never lifted
        s, n = judged(steps, lift)
        assert not s["ok"] and n[1] == clean[1] + 1, (steps, lift)
    del f["low_z"]                                    # a trace that does not know the foot's height is judged strictly
    f["fz"][:] = keep
    f["fz"][b] = 0.0
    assert not pm.scuff(tr, 0.1)["ok"]


def test_flight_ignores_the_same_blink_and_nothing_longer_or_higher():
    tr = _fine_walk()
    r, l = tr["feet"]["right"], tr["feet"]["left"]
    k = int(np.argmax((l["fz"] == 0) & (tr["t"] > 5.0))) + 400     # the right foot stands alone
    assert r["fz"][k - 5:k + 40].min() > 0.9 * tr["weight_n"] and l["fz"][k - 5:k + 40].max() == 0.0
    keep = r["fz"].copy()

    def judged(steps, force, lift_m):
        r["fz"][:] = keep
        r["low_z"][:] = 0.0
        r["fz"][k:k + steps] = force * tr["weight_n"]
        r["low_z"][k:k + steps] = lift_m
        return pm.flight(tr, 0.2)

    assert pm.flight(tr, 0.2)["ok"] and pm.flight(tr, 0.2)["detail"] == ""
    f = judged(7, 0.1, -0.0005)
    assert f["ok"] and f["value"] == 0 and "7 steps in 1 gap under 2 ms ignored" in f["detail"]
    f = judged(8, 0.1, 0.0)
    assert not f["ok"] and f["value"] == 8
    f = judged(2, 0.0, 0.0002)
    assert not f["ok"] and f["value"] == 2
