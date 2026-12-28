"""
Planted violations for the prototype's gate metrics (controller prototype brief 1, section 5): for every metric a short
hand-made trace that contains the fault, one that stops just short of it, and the clean trace both were made from. The
metric must flag the first and pass the other two. tests/test_protometrics.py runs them in `fy test`; gate M0
(`fy proto gate harness`) runs them again and records each verdict in sim/benchmarks/proto_harness.json.

The traces are synthetic: nothing here is simulated, so a fault is exactly the size written. `clean_stand` is a model
standing still with half its weight on each foot; `clean_walk` is an idealised walk (alternating stances with double
support, the pelvis advancing at a constant speed). Thresholds come from gates.yaml, passed in as `gates`: a planted
fault is sized from the threshold it is meant to cross (1.2 times it), its near miss at 0.8 times.
"""
from __future__ import annotations

import copy
import math

import numpy as np

import protometrics as pm

DT = 0.002
WEIGHT_N = 640.0
SOLE = (-0.062, 0.128, -0.05, 0.05)   # a sole rectangle in its own frame, the size of the model's foot box
JOINTS = ["hip_fe_right", "knee_right", "knee_left", "ankle_ie_left", "lsj_ax", "shoulder_fe_left", "elbow_right", "tj_fe", "wrist_left", "toe_right",
          "shoulder_aa_left", "shoulder_ier_left", "elbow_left", "shoulder_fe_right", "shoulder_aa_right", "shoulder_ier_right"]
RANGES = {"knee_right": (math.radians(-1.6), math.radians(141.9)), "hip_fe_right": (math.radians(-31.0), math.radians(133.8))}
OVER, UNDER = 1.2, 0.8


def _foot(n, y, fz):
    return {"fz": np.asarray(fz, dtype=float).copy(), "cop_sole": np.tile([0.03, 0.0], (n, 1)), "sole_rect": np.array(SOLE),
            "corner_z": np.zeros((n, 4)), "low_z": np.zeros(n), "centre_xy": np.tile([0.03, y], (n, 1)), "slip_vel_xy": np.zeros((n, 2)),
            "yaw": np.zeros(n), "roll": np.zeros(n)}


def _base(n):
    return {"t": np.arange(n) * DT, "weight_n": WEIGHT_N, "pelvis_z": np.full(n, 0.97), "pelvis_z0": 0.97, "trunk_cos_tilt": np.ones(n),
            "other_floor": np.zeros(n, dtype=bool), "com_xy": np.zeros((n, 2)), "com_vel_xy": np.zeros((n, 2)), "pelvis_xy": np.zeros((n, 2)),
            "pelvis_yaw": np.zeros(n), "trunk_pitch": np.zeros(n), "leg_leg": np.zeros(n, dtype=bool), "arm_body": np.zeros(n, dtype=bool),
            "joints": list(JOINTS), "q": np.zeros((n, len(JOINTS))), "qd": np.zeros((n, len(JOINTS))), "tau": np.zeros((n, len(JOINTS))),
            "joint_range": dict(RANGES)}


def clean_stand(duration_s=12.0) -> dict:
    n = int(round(duration_s / DT))
    tr = _base(n)
    tr["feet"] = {"right": _foot(n, -0.088, np.full(n, WEIGHT_N / 2)), "left": _foot(n, 0.088, np.full(n, WEIGHT_N / 2))}
    return tr


def clean_walk(speed=0.5, step_s=0.75, double_support=0.3, stand_s=1.0, steps=24) -> dict:
    """Stand, then `steps` steps: each foot's stance lasts step_s x (1 + double_support), the feet alternate every step_s, and
    the pelvis moves at `speed` from the end of the stand. The weight shifts linearly through each double support."""
    n = int(round((stand_s + (steps + 1) * step_s) / DT))
    tr = _base(n)
    t = tr["t"]
    walking = np.clip(t - stand_s, 0.0, None)
    tr["pelvis_xy"][:, 0] = speed * walking
    tr["com_xy"][:, 0] = speed * walking
    tr["com_vel_xy"][:, 0] = np.where(t >= stand_s, speed, 0.0)
    tr["trunk_pitch"] = math.radians(1.5) * np.sin(2 * math.pi * walking / step_s)
    ds = double_support * step_s
    share = {"right": np.full(n, 0.5), "left": np.full(n, 0.5)}
    for k in range(steps + 1):
        stance, swing = ("right", "left") if k % 2 == 0 else ("left", "right")
        a = stand_s + k * step_s
        ramp = np.clip((t - a) / ds, 0.0, 1.0)       # the weight arrives on the stance foot during the double support
        m = (t >= a) & (t < a + step_s)
        start = 0.5 if k == 0 else 0.0
        share[stance][m] = start + (1.0 - start) * ramp[m]
        share[swing][m] = 1.0 - share[stance][m]
    tr["feet"] = {}
    for side, y in (("right", -0.088), ("left", 0.088)):
        f = _foot(n, y, share[side] * WEIGHT_N)
        f["cop_sole"][f["fz"] == 0] = np.nan
        air = f["fz"] == 0
        f["corner_z"][air] = 0.03
        f["low_z"][air] = 0.03
        # each stance is planted one stride further on
        f["centre_xy"][:, 0] = 0.03 + speed * 2 * step_s * np.floor((walking + (step_s if side == "left" else 0.0)) / (2 * step_s))
        tr["feet"][side] = f
    return tr


def _col(tr, name):
    return tr["joints"].index(name)


def _span(tr, a_s, b_s):
    return (tr["t"] >= a_s) & (tr["t"] < b_s)


def _first_stance(tr, side, loaded_bw):
    """Mask of the loaded steps of the second complete contact episode of a foot."""
    eps = [e for e in pm.contact_episodes(tr["feet"][side]["fz"], pm.contact_n(tr)) if not (e[2] or e[3])]
    a, b = eps[1][0], eps[1][1]
    m = np.zeros(len(tr["t"]), dtype=bool)
    m[a:b] = tr["feet"][side]["fz"][a:b] > loaded_bw * tr["weight_n"]
    return m


# ------------------------------------------------------------------------------ the plants
# Each: (name, the finding's metric name, base trace maker, evaluate(trace, gates) -> findings, plant(trace, gates, scale)).
# `scale` is OVER for the violation and UNDER for the near miss; a plant with no magnitude ignores it only where noted.

ONSET_S = 6.0


def _ev_rules(*rules):
    return lambda tr, g: pm.apply_rules(tr, g, list(rules))


def _one(metric):
    """Of the arm rule's three findings only this one: a hinge fast enough for a motor axis is too fast for the arm as well."""
    return lambda tr, g: [f for f in pm.arm_limits(tr, g["common"]["arm_limits"]) if f["metric"] == metric]


def _p_fall_low(tr, g, k):
    tr["pelvis_z"][_span(tr, 3.0, 99)] = tr["pelvis_z0"] * g["common"]["fall"]["pelvis_height_fraction"] * (2.0 - k)   # below the line for k > 1


def _p_fall_tilt(tr, g, k):
    tr["trunk_cos_tilt"][_span(tr, 3.0, 99)] = math.cos(math.radians(g["common"]["fall"]["trunk_tilt_deg"] * k))


def _p_fall_floor(tr, g, k):
    if k > 1:   # a contact has no size: the near miss is the clean trace
        tr["other_floor"][_span(tr, 3.0, 3.002)] = True


def _p_torque(tr, g, k):
    tr["tau"][_span(tr, 3.0, 3.002), _col(tr, "ankle_ie_left")] = -g["common"]["torque_sanity_nm"]["ankle_ie"] * k


def _p_torque_trunk(tr, g, k):
    tr["tau"][_span(tr, 3.0, 3.002), _col(tr, "lsj_ax")] = g["common"]["torque_sanity_nm"]["lsj_ax"] * k


def _p_arm_speed(tr, g, k):
    tr["qd"][_span(tr, 3.0, 3.002), _col(tr, "elbow_left")] = -math.radians(g["common"]["arm_limits"]["speed_deg_per_s"]["empty"]) * k


def _p_arm_axis(column, metric, unit):
    """One hinge moved or loaded so that the motor axis nearest its limit is at k times it: the finding of a unit value gives the size."""
    def plant(tr, g, k):
        row = _span(tr, 3.0, 3.002)
        tr[column][row, _col(tr, "shoulder_aa_right")] = unit
        share = next(f for f in pm.arm_limits(tr, g["common"]["arm_limits"]) if f["metric"] == metric)["value"]
        tr[column][row, _col(tr, "shoulder_aa_right")] = unit * k / share
    return plant


def _p_passive(tr, g, k):
    if k > 1:   # any torque at all is the fault
        tr["tau"][_span(tr, 3.0, 3.002), _col(tr, "toe_right")] = 0.01


def _p_locked(tr, g, k):
    tr["q"][_span(tr, 3.0, 99), _col(tr, "tj_fe")] = math.radians(g["common"]["joints"]["locked_max_deviation_deg"] * k)


def _p_locked_wrist(tr, g, k):
    tr["q"][:, _col(tr, "wrist_left")] = 0.3    # a locked joint may start anywhere: the limit is on the change
    tr["q"][_span(tr, 3.0, 99), _col(tr, "wrist_left")] = 0.3 - math.radians(g["common"]["joints"]["locked_max_deviation_deg"] * k)


def _p_range(tr, g, k):
    tr["q"][_span(tr, 3.0, 3.1), _col(tr, "knee_right")] = RANGES["knee_right"][0] - math.radians(g["common"]["joints"]["range_overshoot_deg"] * k)


def _p_leg_contact(tr, g, k):
    if k > 1:
        tr["leg_leg"][_span(tr, 3.0, 3.002)] = True


def _p_cop(tr, g, k):
    # the centre of pressure moves toward the toe edge: to within margin x (2 - k) of it, so inside the margin for k > 1
    tr["feet"]["left"]["cop_sole"][_span(tr, 3.0, 3.1), 0] = SOLE[1] - g["standing_rules"]["cop_margin_mm"] / 1000.0 * (2.0 - k)


def _p_cop_side(tr, g, k):
    tr["feet"]["right"]["cop_sole"][_span(tr, 3.0, 3.1), 1] = SOLE[2] + g["standing_rules"]["cop_margin_mm"] / 1000.0 * (2.0 - k)


def _p_cop_unloaded(tr, g, k):
    """Not a fault at any scale: a foot below the loaded share may have its centre of pressure anywhere."""
    m = _span(tr, 3.0, 3.1)
    w = tr["weight_n"] * g["standing_rules"]["loaded_foot_min_bw"]
    tr["feet"]["left"]["fz"][m] = 0.5 * w
    tr["feet"]["right"]["fz"][m] = tr["weight_n"] - 0.5 * w
    tr["feet"]["left"]["cop_sole"][m, 0] = SOLE[1]


def _p_lift(tr, g, k):
    tr["feet"]["right"]["corner_z"][_span(tr, 3.0, 3.2), 0] = g["standing_rules"]["no_step"]["sole_lift_mm"] / 1000.0 * k


def _p_move(tr, g, k):
    tr["feet"]["left"]["centre_xy"][_span(tr, 3.0, 99), 1] += g["standing_rules"]["no_step"]["sole_move_mm"] / 1000.0 * k


def _p_slip(tr, g, k):
    m = _first_stance(tr, "left", g["walking_rules"]["loaded_min_bw"])
    tr["feet"]["left"]["slip_vel_xy"][m, 0] = g["walking_rules"]["foot_slip_mm"] / 1000.0 * k / (m.sum() * DT)


def _p_slip_unloaded(tr, g, k):
    """Not a fault at any scale: the foot moves fast while it is in contact but below the loaded share (toe-off)."""
    f = tr["feet"]["left"]
    m = (f["fz"] > pm.contact_n(tr)) & (f["fz"] <= g["walking_rules"]["loaded_min_bw"] * tr["weight_n"])
    f["slip_vel_xy"][m, 0] = 1.0


def _p_twist(tr, g, k):
    m = _first_stance(tr, "right", g["walking_rules"]["loaded_min_bw"])
    tr["feet"]["right"]["yaw"][m] = np.linspace(0.0, math.radians(g["walking_rules"]["foot_yaw_slip_deg"] * k), int(m.sum()))


def _p_twist_between(tr, g, k):
    """Not a fault at any scale: the foot turns in the air and lands on a new heading (a turn)."""
    f = tr["feet"]["right"]
    eps = [e for e in pm.contact_episodes(f["fz"], pm.contact_n(tr)) if not (e[2] or e[3])]
    f["yaw"][eps[1][1]:] += math.radians(30.0)


def _p_tip(tr, g, k):
    m = _first_stance(tr, "left", g["walking_rules"]["loaded_min_bw"])
    tr["feet"]["left"]["roll"][m] = -math.radians(g["walking_rules"]["loaded_foot_roll_deg"] * k)


def _p_scuff(tr, g, k):
    f = tr["feet"]["left"]
    eps = [e for e in pm.contact_episodes(f["fz"], pm.contact_n(tr)) if not (e[2] or e[3])]
    a = eps[1][1] + 20                                                                 # 40 ms into the swing that follows a stance
    steps = int(round(g["walking_rules"]["min_contact_episode_s"] * (2.0 - k) / DT))   # shorter than the limit for k > 1
    assert not (f["fz"][a - 5:a + steps + 5] > 0).any(), "the planted scuff must sit inside one swing"
    f["fz"][a:a + steps] = 2.0 * pm.contact_n(tr)
    f["cop_sole"][a:a + steps] = [0.1, 0.0]


def _p_chatter(tr, g, k):
    """A stance that loses contact for one step mid-way is two episodes; the fault is the short second one."""
    f = tr["feet"]["right"]
    eps = [e for e in pm.contact_episodes(f["fz"], pm.contact_n(tr)) if not (e[2] or e[3])]
    b = eps[1][1]
    steps = int(round(g["walking_rules"]["min_contact_episode_s"] * (2.0 - k) / DT))
    f["fz"][b - steps - 1] = 0.0


def _p_flight(tr, g, k):
    if k > 1:
        w = g["walking_rules"]["loaded_min_bw"] * tr["weight_n"]
        m = _span(tr, 5.0, 5.01)
        for side in pm.SIDES:
            tr["feet"][side]["fz"][m] = np.minimum(tr["feet"][side]["fz"][m], 0.5 * w)


def _p_quiet(tr, g, k):
    tr["com_xy"][_span(tr, 11.0, 11.1), 1] = g["gates"]["stand"]["quiet"]["com_excursion_mm"] / 1000.0 * k


def _ev_quiet(tr, g):
    q = g["gates"]["stand"]["quiet"]
    return [pm.quiet_excursion(tr, q["com_excursion_mm"]), pm.knee_bend(tr, q["knee_flexion_max_deg"])]


def _p_knee_bend(tr, g, k):
    tr["q"][_span(tr, 8.0, 99), _col(tr, "knee_left")] = math.radians(g["gates"]["stand"]["quiet"]["knee_flexion_max_deg"] * k)


def _ev_recover(tr, g):
    r = g["gates"]["stand"]["push"]["recover"]
    return pm.push_recovery(tr, ONSET_S, r["within_s"], r["com_within_mm"], r["com_speed_mps"])


def _p_recover_pos(tr, g, k):
    r = g["gates"]["stand"]["push"]["recover"]
    tr["com_xy"][_span(tr, ONSET_S + r["within_s"], 99), 0] = r["com_within_mm"] / 1000.0 * k


def _p_recover_speed(tr, g, k):
    r = g["gates"]["stand"]["push"]["recover"]
    tr["com_vel_xy"][_span(tr, ONSET_S + r["within_s"] + 0.5, ONSET_S + r["within_s"] + 0.6), 1] = -r["com_speed_mps"] * k


def _p_recover_early(tr, g, k):
    """Not a fault at any scale: a large excursion that is over before the recovery time."""
    r = g["gates"]["stand"]["push"]["recover"]
    m = _span(tr, ONSET_S, ONSET_S + r["within_s"] - 0.01)
    tr["com_xy"][m, 0] = 0.08
    tr["com_vel_xy"][m, 0] = 0.3


def _p_recover_short(tr, g, k):
    """A run that ends before the recovery time cannot pass (k > 1); the near miss is the full run."""
    if k > 1:
        r = g["gates"]["stand"]["push"]["recover"]
        _cut(tr, int(round((ONSET_S + r["within_s"] - 0.5) / DT)))


def _cut(tr, n):
    for key, v in list(tr.items()):
        if isinstance(v, np.ndarray) and v.shape[:1] == tr["t"].shape and key != "t":
            tr[key] = v[:n]
    for f in tr["feet"].values():
        for key, v in list(f.items()):
            if key != "sole_rect":
                f[key] = v[:n]
    tr["t"] = tr["t"][:n]


def _ev_rest(tr, g):
    a = g["gates"]["step"]["at_rest"]
    return pm.at_rest(tr, ONSET_S, a["within_s"], a["com_speed_mps"], a["both_feet_loaded_for_s"], g["walking_rules"]["loaded_min_bw"])


def _p_rest_speed(tr, g, k):
    a = g["gates"]["step"]["at_rest"]
    tr["com_vel_xy"][_span(tr, ONSET_S + a["within_s"] + 0.5, ONSET_S + a["within_s"] + 0.52), 0] = a["com_speed_mps"] * k


def _p_rest_feet(tr, g, k):
    a = g["gates"]["step"]["at_rest"]
    w = g["walking_rules"]["loaded_min_bw"] * tr["weight_n"]
    tr["feet"]["left"]["fz"][_span(tr, ONSET_S + a["within_s"] + 0.5, ONSET_S + a["within_s"] + 0.52)] = w * (2.0 - k)   # below the loaded share for k > 1


def _ev_steps(tr, g):
    return [pm.step_count(tr, 2.0, g["gates"]["step"]["max_steps"])]


def _walk_steps(tr, g, k):
    """clean_walk is rebuilt with the number of steps after 2.0 s set by k: max_steps + 1 for the violation, max_steps for the near miss."""
    n = g["gates"]["step"]["max_steps"] + (1 if k > 1 else 0)
    new = clean_walk(steps=n + 2, stand_s=1.0, step_s=0.75)   # touchdowns at 1.75, 2.5, 3.25, ...: the first is before 2.0 s
    last = 1.0 + (n + 1) * 0.75
    _cut(new, int(round((last + 0.3) / DT)))
    tr.clear()
    tr.update(new)


def _ev_speed(tr, g):
    w = g["gates"]["walk-0p5"]
    return [pm.mean_speed(tr, 2.0, 8.0, w["mean_speed_mps"])]


def _p_speed_fast(tr, g, k):
    hi = g["gates"]["walk-0p5"]["mean_speed_mps"][1]
    tr["pelvis_xy"][:, 0] *= (hi + 0.02 * (k - 1.0) / 0.2) / 0.5   # 0.02 m/s above the band for k = OVER, 0.02 inside for UNDER


def _p_speed_slow(tr, g, k):
    lo = g["gates"]["walk-0p5"]["mean_speed_mps"][0]
    tr["pelvis_xy"][:, 0] *= (lo - 0.02 * (k - 1.0) / 0.2) / 0.5


def _p_speed_short(tr, g, k):
    if k > 1:
        tr["pelvis_xy"][:, 0] = np.minimum(tr["pelvis_xy"][:, 0], 7.5)   # she stops short of the section's end


def _ev_drift(tr, g):
    return [pm.lateral_deviation(tr, g["gates"]["walk-0p5"]["lateral_deviation_m"])]


def _p_drift(tr, g, k):
    tr["pelvis_xy"][:, 1] = -g["gates"]["walk-0p5"]["lateral_deviation_m"] * k * tr["t"] / tr["t"][-1]


def _ev_heading(tr, g):
    return [pm.final_heading(tr, g["gates"]["walk-0p5"]["final_heading_deg"])]


def _p_heading(tr, g, k):
    tr["pelvis_yaw"][:] = math.radians(g["gates"]["walk-0p5"]["final_heading_deg"] * k) * tr["t"] / tr["t"][-1]


def _ev_cadence(tr, g):
    return [pm.cadence(tr, 2.0, 8.0, g["gates"]["walk-1p4"]["cadence_spm"])]


def _walk_cadence(low):
    def plant(tr, g, k):
        lo, hi = g["gates"]["walk-1p4"]["cadence_spm"]
        spm = (lo - 3.0 * (k - 1.0) / 0.2) if low else (hi + 3.0 * (k - 1.0) / 0.2)    # 3 steps/min outside for OVER, 3 inside for UNDER
        step_s = 60.0 / spm
        new = clean_walk(speed=1.4, step_s=step_s, steps=int(9.0 / (1.4 * step_s)) + 3)
        tr.clear()
        tr.update(new)
    return plant


def _ev_pitch(tr, g):
    return [pm.trunk_pitch_swing(tr, 2.0, 8.0, g["gates"]["walk-1p4"]["trunk_pitch_peak_to_peak_deg"])]


def _p_pitch(tr, g, k):
    amp = math.radians(g["gates"]["walk-1p4"]["trunk_pitch_peak_to_peak_deg"] * k) / 2.0
    tr["trunk_pitch"] = amp * np.sin(2 * math.pi * np.clip(tr["t"] - 1.0, 0, None) / 0.75)


# M5, turning: traces of the pelvis only (its path and heading), on the clock below
CIRCLE_S = (2.0, 2.0 + 4.0 * math.pi)            # a full circle of 1 m radius at 0.5 m/s, after 2 s of standing
BACK_S = (12.0, 24.0, 34.0)                      # 2 to 12 s: 5 m out; the turn is asked for at 12 s, the way back runs 24 to 34 s


def _circle() -> dict:
    tr = clean_stand(CIRCLE_S[1] + 2.0)
    a = 0.5 * (np.clip(tr["t"], *CIRCLE_S) - CIRCLE_S[0])
    tr["pelvis_xy"], tr["pelvis_yaw"] = np.column_stack([np.sin(a), 1.0 - np.cos(a)]), a
    return tr


def _out_and_back() -> dict:
    tr = clean_stand(BACK_S[2] + 2.0)
    t = tr["t"]
    tr["pelvis_xy"][:, 0] = 0.5 * (np.clip(t, 2.0, 12.0) - 2.0) - 0.5 * (np.clip(t, *BACK_S[1:]) - BACK_S[1])
    tr["pelvis_yaw"] = math.pi * np.clip((t - 12.0) / 6.0, 0.0, 1.0)
    return tr


def _ev_circle(tr, g):
    c = g["gates"]["turn"]["circle"]
    return [pm.circle_radius(tr, *CIRCLE_S, c["radius_m"]), pm.heading_change(tr, c["heading_change_deg"], 1)]


def _p_circle(small):
    def plant(tr, g, k):
        lo, hi = g["gates"]["turn"]["circle"]["radius_m"]
        tr["pelvis_xy"] *= 1.0 + ((lo if small else hi) - 1.0) * k
    return plant


def _p_circle_turn(short):
    def plant(tr, g, k):
        lo, hi = g["gates"]["turn"]["circle"]["heading_change_deg"]
        tr["pelvis_yaw"] = tr["pelvis_yaw"] * (1.0 + ((lo if short else hi) / 360.0 - 1.0) * k)
    return plant


def _ev_back(tr, g):
    b = g["gates"]["turn"]["out_and_back"]
    return [pm.leg_length(tr, BACK_S[0], b["leg_m"], b["final_position_m"]),
            pm.turn_time(tr, BACK_S[0], BACK_S[1], b["turn_deg"], b["final_heading_deg"], b["turn_within_s"]),
            pm.turn_drift(tr, BACK_S[0], BACK_S[1], b["turn_drift_m"]), pm.final_position(tr, b["final_position_m"])]


def _p_leg(tr, g, k):
    b = g["gates"]["turn"]["out_and_back"]
    tr["pelvis_xy"][:, 0] *= 1.0 - k * b["final_position_m"] / b["leg_m"]


def _p_turn_slow(tr, g, k):
    b = g["gates"]["turn"]["out_and_back"]
    reach = (b["turn_deg"] - b["final_heading_deg"]) / b["turn_deg"]              # the share of the turn at which it counts as done
    tr["pelvis_yaw"] = math.pi * np.clip((tr["t"] - BACK_S[0]) * reach / (k * b["turn_within_s"]), 0.0, 1.0)


def _p_turn_short(tr, g, k):
    b = g["gates"]["turn"]["out_and_back"]
    tr["pelvis_yaw"] *= 1.0 - k * b["final_heading_deg"] / b["turn_deg"]


def _p_turn_drift(tr, g, k):
    u = np.clip((tr["t"] - BACK_S[0]) / 6.0, 0.0, 1.0)
    tr["pelvis_xy"][:, 1] = k * g["gates"]["turn"]["out_and_back"]["turn_drift_m"] * np.sin(math.pi * u)


def _p_final_position(tr, g, k):
    u = np.clip((tr["t"] - BACK_S[1]) / 10.0, 0.0, 1.0)
    tr["pelvis_xy"][:, 1] = k * g["gates"]["turn"]["out_and_back"]["final_position_m"] * u


HOLD_S = (4.0, 10.0)                                                         # the pose is held in this window


def _ev_arms(tr, g):
    return [pm.arm_pose(tr, *HOLD_S, {"shoulder_fe_left": 90.0, "elbow_right": 0.0}, g["gates"]["turn"]["out_and_back"]["final_heading_deg"])]


def _arms_out():
    tr = clean_stand(HOLD_S[1] + 1.0)
    tr["q"][:, tr["joints"].index("shoulder_fe_left")] = 0.5 * math.pi * np.clip(tr["t"] / 2.0, 0.0, 1.0)
    return tr


def _p_arm_sags(tr, g, k):
    held = (tr["t"] > 6.0) & (tr["t"] < 6.5)
    tr["q"][held, tr["joints"].index("shoulder_fe_left")] -= math.radians(k * g["gates"]["turn"]["out_and_back"]["final_heading_deg"])


def _walk_long(**kw):
    return lambda: clean_walk(steps=28, **kw)   # 0.5 m/s for 21.75 s: the pelvis passes 8 m


def _stand():
    return clean_stand()


def _walk():
    return clean_walk()


PLANTS = [
    ("fall: pelvis low", "fall", _stand, _ev_rules("fall"), _p_fall_low),
    ("fall: trunk tilted", "fall", _stand, _ev_rules("fall"), _p_fall_tilt),
    ("fall: a hand on the floor", "fall", _stand, _ev_rules("fall"), _p_fall_floor),
    ("torque: ankle roll over its ceiling for one step", "torque_sanity", _stand, _ev_rules("torque_sanity"), _p_torque),
    ("torque: lumbosacral twist over its ceiling", "torque_sanity", _stand, _ev_rules("torque_sanity"), _p_torque_trunk),
    ("arm: the elbow over the arm's design speed for one step", "arm_speed", _stand, _ev_rules("arm_limits"), _p_arm_speed),
    ("arm: a shoulder motor axis over its speed", "arm_axis_speed", _stand, _one("arm_axis_speed"), _p_arm_axis("qd", "arm_axis_speed", 1.0)),
    ("arm: a shoulder motor axis over its torque", "arm_axis_torque", _stand, _ev_rules("arm_limits"), _p_arm_axis("tau", "arm_axis_torque", 1.0)),
    ("passive joint: torque on a toe", "passive_untouched", _stand, _ev_rules("joints"), _p_passive),
    ("locked joint: thoracic flexion moves", "locked_joints", _stand, _ev_rules("joints"), _p_locked),
    ("locked joint: a wrist moves from a non-zero start", "locked_joints", _stand, _ev_rules("joints"), _p_locked_wrist),
    ("joint range: knee past its stop", "joint_range", _stand, _ev_rules("joints"), _p_range),
    ("self contact: the legs touch for one step", "leg_self_contact", _stand, _ev_rules("leg_self_contact"), _p_leg_contact),
    ("centre of pressure: at the toe edge", "cop_margin", _stand, _ev_rules("standing_rules"), _p_cop),
    ("centre of pressure: at the outer edge", "cop_margin", _stand, _ev_rules("standing_rules"), _p_cop_side),
    ("no step: a heel corner lifts", "sole_lift", _stand, _ev_rules("standing_rules"), _p_lift),
    ("no step: a foot shuffles sideways", "sole_move", _stand, _ev_rules("standing_rules"), _p_move),
    ("slip: a planted foot slides", "foot_slip", _walk, _ev_rules("walking_rules"), _p_slip),
    ("twist: a planted foot turns", "foot_yaw_slip", _walk, _ev_rules("walking_rules"), _p_twist),
    ("tip: a loaded foot rolls onto its edge", "loaded_foot_roll", _walk, _ev_rules("walking_rules"), _p_tip),
    ("scuff: the swing foot brushes the floor", "scuff", _walk, _ev_rules("walking_rules"), _p_scuff),
    ("scuff: a stance chatters before lift-off", "scuff", _walk, _ev_rules("walking_rules"), _p_chatter),
    ("flight: neither foot loaded", "flight", _walk, _ev_rules("walking_rules"), _p_flight),
    ("quiet standing: the centre of mass wanders", "com_excursion", _stand, _ev_quiet, _p_quiet),
    ("quiet standing: she crouches", "knee_bend", _stand, _ev_quiet, _p_knee_bend),
    ("recovery: not back in place", "recover_position", _stand, _ev_recover, _p_recover_pos),
    ("recovery: still moving", "recover_speed", _stand, _ev_recover, _p_recover_speed),
    ("recovery: the run ends early", "recover_position", _stand, _ev_recover, _p_recover_short),
    ("rest: still moving", "rest_speed", _stand, _ev_rest, _p_rest_speed),
    ("rest: a foot unloaded", "rest_both_feet", _stand, _ev_rest, _p_rest_feet),
    ("steps: one too many", "steps", _walk, _ev_steps, _walk_steps),
    ("speed: too fast", "mean_speed", _walk_long(), _ev_speed, _p_speed_fast),
    ("speed: too slow", "mean_speed", _walk_long(), _ev_speed, _p_speed_slow),
    ("speed: stops short", "mean_speed", _walk_long(), _ev_speed, _p_speed_short),
    ("drift: off the line", "lateral_deviation", _walk, _ev_drift, _p_drift),
    ("heading: turned at the end", "final_heading", _walk, _ev_heading, _p_heading),
    ("cadence: too slow", "cadence", _walk, _ev_cadence, _walk_cadence(True)),
    ("cadence: too fast", "cadence", _walk, _ev_cadence, _walk_cadence(False)),
    ("trunk pitch: swings too far", "trunk_pitch_swing", _walk_long(), _ev_pitch, _p_pitch),
    ("circle: too small", "circle_radius", _circle, _ev_circle, _p_circle(True)),
    ("circle: too large", "circle_radius", _circle, _ev_circle, _p_circle(False)),
    ("circle: not all the way round", "heading_change", _circle, _ev_circle, _p_circle_turn(True)),
    ("circle: too far round", "heading_change", _circle, _ev_circle, _p_circle_turn(False)),
    ("out and back: the leg is too short", "leg_length", _out_and_back, _ev_back, _p_leg),
    ("out and back: the turn takes too long", "turn_time", _out_and_back, _ev_back, _p_turn_slow),
    ("out and back: the turn stops short", "turn_time", _out_and_back, _ev_back, _p_turn_short),
    ("out and back: she wanders off while turning", "turn_drift", _out_and_back, _ev_back, _p_turn_drift),
    ("out and back: ends away from the start", "final_position", _out_and_back, _ev_back, _p_final_position),
    ("carrying: an arm sags off its pose", "arm_pose", _arms_out, _ev_arms, _p_arm_sags),
]

# Things that look like a fault and are not: the metric must pass them at both scales.
NOT_FAULTS = [
    ("centre of pressure of an unloaded foot at the edge", "cop_margin", _stand, _ev_rules("standing_rules"), _p_cop_unloaded),
    ("a foot moving at toe-off, below the loaded share", "foot_slip", _walk, _ev_rules("walking_rules"), _p_slip_unloaded),
    ("a foot turned in the air between stances", "foot_yaw_slip", _walk, _ev_rules("walking_rules"), _p_twist_between),
    ("a large excursion that is over before the recovery time", "recover_position", _stand, _ev_recover, _p_recover_early),
]

# Plants that rebuild the walk: clean_walk's own cadence (80 steps/min) is outside M4's band and it takes more steps than M2 allows,
# so for those the "clean" trace is the near miss.
CLEAN_IS_NEAR_MISS = {"cadence: too slow", "cadence: too fast", "steps: one too many"}


def _one(findings, metric):
    hits = [f for f in findings if f["metric"] == metric]
    if len(hits) != 1:
        raise AssertionError(f"expected one '{metric}' finding, got {len(hits)}")
    return hits[0]


def run_plant(plant, gates) -> dict:
    """-> {"name", "metric", "clean_ok", "near_miss_ok", "violation_ok", "caught"}: caught when the clean trace and the near miss
    pass and the violation fails."""
    name, metric, base, evaluate, mutate = plant
    out = {"name": name, "metric": metric}
    for label, scale in (("clean", None), ("near_miss", UNDER), ("violation", OVER)):
        tr = copy.deepcopy(base())
        if scale is not None:
            mutate(tr, gates, scale)
        if scale is None and name in CLEAN_IS_NEAR_MISS:
            mutate(tr, gates, UNDER)
        out[f"{label}_ok"] = _one(evaluate(tr, gates), metric)["ok"]
    out["caught"] = bool(out["clean_ok"] and out["near_miss_ok"] and not out["violation_ok"])
    return out


def run_not_fault(plant, gates) -> dict:
    name, metric, base, evaluate, mutate = plant
    oks = []
    for scale in (UNDER, OVER):
        tr = copy.deepcopy(base())
        mutate(tr, gates, scale)
        oks.append(_one(evaluate(tr, gates), metric)["ok"])
    return {"name": name, "metric": metric, "passed": bool(all(oks))}


def run_all(gates) -> dict:
    plants = [run_plant(p, gates) for p in PLANTS]
    harmless = [run_not_fault(p, gates) for p in NOT_FAULTS]
    return {"plants": plants, "not_faults": harmless, "all_caught": bool(all(p["caught"] for p in plants) and all(h["passed"] for h in harmless))}
