"""
Gate metrics for the controller prototype (controller prototype brief 1, sections 3 and 5): pure functions from a
run's trace to the measured values a gate compares with sim/scenarios/proto/gates.yaml. No MuJoCo, no files, and
no threshold typed here: every limit is an argument, read by the caller from gates.yaml. The planted violations
of sim/scripts/protoplants.py prove that each one can fail (tests/test_protometrics.py, and gate M0).

Locked after M0 (brief section 4.3): a bug found later is fixed, said in the memo, and every passed gate is run again.

The trace (the harness fills it, one row per simulation step, n rows; SI units, radians):

    t                (n,)    time at the start of the step; uniform
    weight_n         float   body weight (total mass x g)
    pelvis_z         (n,)    height of the pelvis body origin
    pelvis_z0        float   that height at the start of the run, before the first step
    trunk_cos_tilt   (n,)    cosine of the angle between the thorax's long axis and the vertical
    other_floor      (n,)    bool: a geom that is neither foot box nor toe box touches the floor
    com_xy           (n, 2)  whole-body centre of mass, horizontal
    com_vel_xy       (n, 2)  its horizontal velocity
    pelvis_xy        (n, 2)  pelvis body origin, horizontal
    pelvis_yaw       (n,)    heading of the pelvis's forward axis, unwrapped
    trunk_pitch      (n,)    pitch of the thorax's long axis about the lateral axis, positive forward
    leg_leg          (n,)    bool: a geom of one leg or foot touches a geom of the other
    arm_body         (n,)    bool: an arm geom touches any other body's geom (reported, never a fail)
    joints           list    hinge names, in column order
    q, qd, tau       (n, nj) joint angle, speed and the torque the controller applied
    joint_range      dict    name -> (lower, upper), limited joints only
    hand_kg          dict    "right" and "left" -> the weight added at that hand, kg; absent when none is
    feet             dict    "right" and "left", each:
        fz           (n,)    normal force of the floor on the foot and toe boxes together
        cop_sole     (n, 2)  centre of pressure in the sole frame (x forward, y to the robot's left); nan when fz is 0
        sole_rect    (4,)    the foot box's sole in that frame: x_min, x_max, y_min, y_max
        corner_z     (n, 4)  height of the sole rectangle's four corners above the floor
        low_z        (n,)    height of the lowest point of the foot and toe boxes above the floor
        centre_xy    (n, 2)  the sole rectangle's centre, horizontal, world
        slip_vel_xy  (n, 2)  horizontal velocity of the foot's material point under the centre of pressure; 0 when fz is 0
        yaw          (n,)    heading of the foot's long axis, unwrapped
        roll         (n,)    sideways tilt: the angle of the foot's lateral axis from the horizontal

Every metric returns a finding: {"metric", "ok", "value", "limit", "unit", "at_s", "detail"}. `value` is the
measured worst case in the unit of the gates file; `ok` is the comparison of `value` with `limit` and nothing else.

Definitions chosen here where the gates file leaves room (each is in memo 129):
  - A foot is in contact while its normal force is above CONTACT_BW of body weight (5 %, Joe's decision of 2026-12-17,
    memo 129b; it was 1 N until then). A contact episode is a maximal run of such steps, where two runs separated by less
    than CONTACT_MERGE_S during which the force never fell below CONTACT_RELEASE_N are one episode (memo 129d);
    one cut by the start or the end of the run has no measurable length and is not judged as a scuff.
  - A foot has left the floor only once it has been off it for CONTACT_BLINK_S (2 ms, one controller step) or has risen more than
    CONTACT_BLINK_LIFT_M: a shorter and lower gap does not end a contact, and is not flight (Joe's decision of 2026-12-23, memo
    129j). The findings' detail says what was ignored and what the count is without this rule. A trace without low_z has no such gap.
  - Slip and yaw slip are accumulated over the steps of a contact episode on which the foot carries more than
    walking_rules.loaded_min_bw ("while planted", brief section 3): the slip is the largest distance the integrated
    slip velocity gets from where it started, the yaw slip the largest change of heading from the first loaded step.
  - "No flight" is read with the same loaded threshold: at every step at least one foot is loaded.
  - A step, for M2's count, is a contact episode that begins after the push begins.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import yaml

CONTACT_BW = 0.05        # of body weight. In contact above this: gates.yaml standing_rules.loaded_foot_min_bw's value (memo 129b,
                         # decision 1; 1 N until then, which counted the soft floor's leftover force after a lift as a touch).
CONTACT_RELEASE_N = 1.0  # N. A foot has let go of the floor once its force falls below this: memo 129's contact line.
CONTACT_MERGE_S = 0.02   # s. Two contacts of a foot closer together than this, with the force never below CONTACT_RELEASE_N between
                         # them, are one contact: the floor contact's time constant (MuJoCo's default solref, which the model
                         # uses). Memo 129d: the floor force ripples across the contact line for 0.25 to 2.5 ms at lift and landing.
GATES_FILE = Path(__file__).resolve().parents[1] / "scenarios" / "proto" / "gates.yaml"
_GAP = yaml.safe_load(GATES_FILE.read_text(encoding="utf-8"))["walking_rules"]["contact_gap"]
CONTACT_BLINK_S = _GAP["ignored_under_ms"] / 1000.0      # s. A foot off the floor for less than this has not left it (memo 129j, Joe's
                         # decision of 2026-12-23). The simulator loses a pressed toe's contact for one of its own steps (0.25 ms).
CONTACT_BLINK_LIFT_M = _GAP["unless_risen_mm"] / 1000.0  # m. ... unless its lowest point rose more than this: what a foot leaving at
                         # 0.05 m/s reaches in 2 ms. The builder's choice, kept by Joe (2026-12-24). The 1.4 m/s verdicts are the same
                         # for any limit from 0.015 mm to none at all: the highest such gap rose 0.013 mm (memo 129m, 3 seeds).
STANDING_SETTLE_S = 0.5  # s. gates.yaml standing_rules.cop_margin_mm: "after the first 0.5 s".
PRE_PUSH_S = 1.0         # s. "The position before the push" is the mean over this long before the push begins.
SIDES = ("right", "left")


def finding(metric, ok, value, limit, unit, at_s=None, detail="") -> dict:
    return {"metric": metric, "ok": bool(ok), "value": None if value is None else float(value), "limit": limit, "unit": unit,
            "at_s": None if at_s is None else float(at_s), "detail": detail}


def base_name(joint: str) -> str:
    """hip_fe_right -> hip_fe; lsj_fe -> lsj_fe."""
    for side in SIDES:
        if joint.endswith("_" + side):
            return joint[: -len(side) - 1]
    return joint


def _dt(trace) -> float:
    t = trace["t"]
    return float(t[1] - t[0]) if len(t) > 1 else 0.0


def _mask(trace, start_s=None, end_s=None):
    t = trace["t"]
    m = np.ones(len(t), dtype=bool)
    if start_s is not None:
        m &= t >= start_s - 1e-12
    if end_s is not None:
        m &= t <= end_s + 1e-12
    return m


def contact_n(trace) -> float:
    """The contact line of a trace in newtons: CONTACT_BW of its body weight."""
    return CONTACT_BW * float(trace["weight_n"])


def _blink_steps(trace) -> int:
    """The number of steps from which a gap counts: a gap of fewer is shorter than CONTACT_BLINK_S."""
    return int(math.ceil(CONTACT_BLINK_S / _dt(trace) - 1e-9))


def _risen(trace, side):
    """(n,) bool: the foot's lowest point is higher than CONTACT_BLINK_LIFT_M; None when the trace does not know it."""
    low = trace["feet"][side].get("low_z")
    return None if low is None else np.asarray(low) > CONTACT_BLINK_LIFT_M


def contact_episodes(fz, threshold_n, release_n=None, merge_steps=0, risen=None, blink_steps=0) -> list:
    """[(first step, one past the last step, cut by the start, cut by the end)] of the runs with fz above the threshold.
    With release_n, two runs separated by fewer than merge_steps steps on which fz never fell below release_n are one run; with
    risen (n,), so are two runs separated by fewer than blink_steps steps on none of which the foot had risen."""
    fz = np.asarray(fz)
    on = fz > threshold_n
    n = len(on)
    edges = np.flatnonzero(np.diff(on.astype(np.int8)))
    starts = [0] if n and on[0] else []
    ends = []
    for e in edges:
        (starts if on[e + 1] else ends).append(int(e + 1))
    if n and on[-1]:
        ends.append(n)
    runs = []
    for a, b in zip(starts, ends):
        gap = slice(runs[-1][1], a) if runs else None
        if gap is not None and ((release_n is not None and a - gap.start < merge_steps and float(fz[gap].min()) >= release_n)
                                or (risen is not None and a - gap.start < blink_steps and not risen[gap].any())):
            runs[-1][1] = b
        else:
            runs.append([a, b])
    return [(a, b, a == 0, b == n) for a, b in runs]


def foot_contacts(trace, side, blinks=True) -> list:
    """The contact episodes of one foot as every rule reads them: above the contact line, brief dips that never let go of the
    floor merged (CONTACT_RELEASE_N, CONTACT_MERGE_S), and gaps too short and too low to have left it (CONTACT_BLINK_S,
    CONTACT_BLINK_LIFT_M; blinks False counts those as the strict rule did before memo 129j)."""
    steps = int(math.ceil(CONTACT_MERGE_S / _dt(trace) - 1e-9))
    return contact_episodes(trace["feet"][side]["fz"], contact_n(trace), CONTACT_RELEASE_N, steps,
                            _risen(trace, side) if blinks else None, _blink_steps(trace))


# ------------------------------------------------------------------------------ rules of every gate

def fall(trace, cfg) -> dict:
    """Pelvis below a fraction of its starting height, the trunk tilted past the limit, or anything but a foot on the floor."""
    t = trace["t"]
    low = trace["pelvis_z"] < cfg["pelvis_height_fraction"] * trace["pelvis_z0"]
    tilted = trace["trunk_cos_tilt"] < math.cos(math.radians(cfg["trunk_tilt_deg"]))
    other = np.asarray(trace["other_floor"], dtype=bool) if cfg.get("floor_contact_other_than_feet") else np.zeros(len(t), dtype=bool)
    bad = low | tilted | other
    if not bad.any():
        return finding("fall", True, 0, 0, "fell")
    i = int(np.argmax(bad))
    why = "pelvis low" if low[i] else "trunk tilted" if tilted[i] else "a body other than a foot on the floor"
    return finding("fall", False, 1, 0, "fell", t[i], why)


def torque_sanity(trace, limits_nm) -> dict:
    """|torque| at or below the limit of the joint's kind at every step. value: the largest share of its limit any joint used."""
    worst, where = 0.0, (None, None)
    for j, name in enumerate(trace["joints"]):
        limit = limits_nm.get(base_name(name))
        if limit is None:
            continue
        a = np.abs(trace["tau"][:, j])
        i = int(np.argmax(a))
        if a[i] / limit > worst:
            worst, where = float(a[i] / limit), (name, i)
    name, i = where
    return finding("torque_sanity", worst <= 1.0, worst, 1.0, "of limit", None if i is None else trace["t"][i],
                   "" if name is None else f"{name} {abs(float(trace['tau'][i, trace['joints'].index(name)])):.1f} N m of {limits_nm[base_name(name)]}")


def _about(axis, angle) -> np.ndarray:
    """(n, 3, 3): rotations by angle (n,) about a unit axis."""
    x, y, z = axis
    K = np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])
    return np.eye(3) + np.sin(angle)[:, None, None] * K + (1.0 - np.cos(angle))[:, None, None] * (K @ K)


# the model's shoulder hinges, each about its axis in the frame the ones before it left (sim/models/freyja.xml); left: the mirror image
SHOULDER_HINGES = {"shoulder_fe": (0.0, -1.0, 0.0), "shoulder_aa": (1.0, 0.0, 0.0), "shoulder_ier": (0.0, 0.0, 1.0)}
MOTOR_AXES = ("pitch", "roll", "yaw")


def arm_limits(trace, spec) -> list:
    """What the arm is designed for, at every step (gates.yaml common.arm_limits), each value the largest share of its limit either arm
    used. arm_speed: the upper arm's angular speed in the thorax, and the elbow's. arm_axis_speed and arm_axis_torque: the shoulder's
    three motor axes, record 0025's gimbal: axis 1 fixed in the thorax, axis 2 square to it and the humerus, axis 3 along the humerus.
    With H the hinges' axes and A the motors' (columns) the humerus turns at H qd = A v, and tau = H^T m gives A^T m. The speed limit
    goes from the empty hand's to the loaded one's with trace["hand_kg"] (0 to 1 kg; absent: empty)."""
    t, joints = trace["t"], list(trace["joints"])
    u1 = np.asarray(spec["axis_1_right"], dtype=float)
    v = spec["speed_deg_per_s"]
    torque = np.array([float(spec["axis_torque_nm"][a]) for a in MOTOR_AXES])
    worst = {m: (0.0, None, "") for m in ("arm_speed", "arm_axis_speed", "arm_axis_torque")}

    def note(metric, values, limit, name, unit):
        i = int(np.argmax(values))
        if values[i] / limit > worst[metric][0]:
            worst[metric] = (float(values[i] / limit), t[i], f"{name} {values[i]:.1f} {unit} of {limit:.1f}")
    for side, sign in (("right", 1.0), ("left", -1.0)):
        cols = [joints.index(f"{n}_{side}") for n in SHOULDER_HINGES]
        kg = min(1.0, max(0.0, float((trace.get("hand_kg") or {}).get(side, 0.0))))
        top = float(v["empty"]) + (float(v["loaded"]) - float(v["empty"])) * kg
        # a turn's axis mirrors as -M_y does: x and z change sign
        e = [np.array(a) * (1.0, 1.0, 1.0) if side == "right" else np.array(a) * (-1.0, 1.0, -1.0) for a in SHOULDER_HINGES.values()]
        q, qd, tau = (np.asarray(trace[k], dtype=float)[:, cols] for k in ("q", "qd", "tau"))
        R1 = _about(e[0], q[:, 0])
        R2 = R1 @ _about(e[1], q[:, 1])
        H = np.stack([np.tile(e[0], (len(t), 1)), R1 @ e[1], R2 @ e[2]], axis=2)
        long = (R2 @ _about(e[2], q[:, 2]))[:, :, 2]
        a1 = np.tile(u1 * (sign, 1.0, sign), (len(t), 1))
        a2 = np.cross(a1, long)
        a2 /= np.maximum(np.linalg.norm(a2, axis=1), 1e-9)[:, None]
        A = np.stack([a1, a2, long], axis=2)
        w = np.einsum("nij,nj->ni", H, qd)
        speed = np.degrees(np.abs(np.einsum("nij,nj->ni", np.linalg.pinv(A), w)))
        m = np.einsum("nij,nj->ni", np.linalg.pinv(np.swapaxes(H, 1, 2)), tau)
        given = np.abs(np.einsum("nji,nj->ni", A, m))
        note("arm_speed", np.degrees(np.linalg.norm(w, axis=1)), top, f"upper_arm_{side}", "deg/s")
        note("arm_speed", np.degrees(np.abs(trace["qd"][:, joints.index(f"elbow_{side}")])), top, f"elbow_{side}", "deg/s")
        for j, axis in enumerate(MOTOR_AXES):
            note("arm_axis_speed", speed[:, j], float(spec["axis_speed_ratio"]) * top, f"{axis}_{side}", "deg/s")
            note("arm_axis_torque", given[:, j], torque[j], f"{axis}_{side}", "N m")
    return [finding(m, x <= 1.0, x, 1.0, "of limit", at, detail) for m, (x, at, detail) in worst.items()]


def passive_untouched(trace, passive) -> dict:
    """The controller applies no torque to a passive joint. value: the largest torque it applied to one."""
    worst, where = 0.0, ""
    for j, name in enumerate(trace["joints"]):
        if name in passive:
            a = float(np.max(np.abs(trace["tau"][:, j])))
            if a > worst:
                worst, where = a, name
    return finding("passive_untouched", worst == 0.0, worst, 0.0, "N m", detail=where)


def locked_joints(trace, locked, max_deviation_deg) -> dict:
    """Each locked joint within the limit of its angle at the first step. Joints the harness removed from the model are absent from
    the trace and cannot move; the result file says which way they were locked."""
    worst, where, at = 0.0, "", None
    for j, name in enumerate(trace["joints"]):
        if name in locked:
            dev = np.abs(np.degrees(trace["q"][:, j] - trace["q"][0, j]))
            i = int(np.argmax(dev))
            if dev[i] > worst:
                worst, where, at = float(dev[i]), name, trace["t"][i]
    return finding("locked_joints", worst <= max_deviation_deg, worst, max_deviation_deg, "deg", at, where)


def joint_range(trace, overshoot_deg) -> dict:
    """No limited joint beyond its range by more than the overshoot."""
    worst, where, at = 0.0, "", None
    for j, name in enumerate(trace["joints"]):
        if name in trace["joint_range"]:
            lo, hi = trace["joint_range"][name]
            q = trace["q"][:, j]
            over = np.degrees(np.maximum(np.maximum(lo - q, q - hi), 0.0))
            i = int(np.argmax(over))
            if over[i] > worst:
                worst, where, at = float(over[i]), name, trace["t"][i]
    return finding("joint_range", worst <= overshoot_deg, worst, overshoot_deg, "deg", at, where)


def leg_self_contact(trace) -> dict:
    hit = np.asarray(trace["leg_leg"], dtype=bool)
    n = int(hit.sum())
    return finding("leg_self_contact", n == 0, n, 0, "steps", trace["t"][int(np.argmax(hit))] if n else None)


def arm_body_contact(trace) -> dict:
    """Reported only: `ok` is always True."""
    return finding("arm_body_contact", True, int(np.asarray(trace["arm_body"], dtype=bool).sum()), None, "steps")


# ------------------------------------------------------------------------------ standing rules

def cop_margin(trace, margin_mm, loaded_min_bw) -> dict:
    """Each loaded foot's centre of pressure inside its sole rectangle shrunk by the margin, after the first STANDING_SETTLE_S.
    value: the smallest distance from a loaded foot's centre of pressure to the edge of its sole (negative outside)."""
    worst, at, where = math.inf, None, ""
    late = _mask(trace, STANDING_SETTLE_S)
    for side in SIDES:
        f = trace["feet"][side]
        use = late & (f["fz"] >= loaded_min_bw * trace["weight_n"])
        if not use.any():
            continue
        x0, x1, y0, y1 = f["sole_rect"]
        c = f["cop_sole"][use]
        inside = np.minimum(np.minimum(c[:, 0] - x0, x1 - c[:, 0]), np.minimum(c[:, 1] - y0, y1 - c[:, 1])) * 1000.0
        inside = np.where(np.isfinite(inside), inside, -math.inf)  # a loaded foot with no centre of pressure is a broken trace: fail
        i = int(np.argmin(inside))
        if inside[i] < worst:
            worst, at, where = float(inside[i]), trace["t"][use][i], side
    if at is None:
        return finding("cop_margin", False, None, margin_mm, "mm", detail="no loaded foot after the settle time")
    return finding("cop_margin", worst >= margin_mm, worst, margin_mm, "mm", at, where)


def no_step(trace, sole_lift_mm, sole_move_mm) -> list:
    """No foot lifts (no sole corner higher than the lift limit) or moves (no sole centre further than the move limit from where
    it started)."""
    lift, lift_at, lift_side = 0.0, None, ""
    move, move_at, move_side = 0.0, None, ""
    for side in SIDES:
        f = trace["feet"][side]
        z = f["corner_z"].max(axis=1) * 1000.0
        i = int(np.argmax(z))
        if z[i] > lift:
            lift, lift_at, lift_side = float(z[i]), trace["t"][i], side
        d = np.linalg.norm(f["centre_xy"] - f["centre_xy"][0], axis=1) * 1000.0
        i = int(np.argmax(d))
        if d[i] > move:
            move, move_at, move_side = float(d[i]), trace["t"][i], side
    return [finding("sole_lift", lift <= sole_lift_mm, lift, sole_lift_mm, "mm", lift_at, lift_side),
            finding("sole_move", move <= sole_move_mm, move, sole_move_mm, "mm", move_at, move_side)]


# ------------------------------------------------------------------------------ walking rules

def _stances(trace, side, loaded_min_bw):
    """(episode, mask of its loaded steps) for each contact episode of a foot that has a loaded step."""
    f = trace["feet"][side]
    loaded = f["fz"] > loaded_min_bw * trace["weight_n"]
    for a, b, cut_start, cut_end in foot_contacts(trace, side):
        m = np.zeros(len(loaded), dtype=bool)
        m[a:b] = loaded[a:b]
        if m.any():
            yield (a, b), m


def foot_slip(trace, slip_mm, loaded_min_bw) -> dict:
    """Per stance, the largest distance the sole point under the centre of pressure has slid from where the stance began.
    The detail carries the path length of the worst stance (report only)."""
    dt = _dt(trace)
    worst, at, where, path = 0.0, None, "", 0.0
    for side in SIDES:
        v = trace["feet"][side]["slip_vel_xy"]
        for _, m in _stances(trace, side, loaded_min_bw):
            travel = np.cumsum(np.where(m[:, None], v, 0.0), axis=0) * dt
            d = np.linalg.norm(travel, axis=1) * 1000.0
            i = int(np.argmax(d))
            if d[i] > worst:
                worst, at, where = float(d[i]), trace["t"][i], side
                path = float(np.sum(np.linalg.norm(v[m], axis=1)) * dt * 1000.0)
    return finding("foot_slip", worst <= slip_mm, worst, slip_mm, "mm", at, f"{where} path {path:.1f} mm" if where else "")


def foot_yaw_slip(trace, yaw_deg, loaded_min_bw) -> dict:
    """Per stance, the largest change of a loaded foot's heading from its first loaded step."""
    worst, at, where = 0.0, None, ""
    for side in SIDES:
        yaw = trace["feet"][side]["yaw"]
        for _, m in _stances(trace, side, loaded_min_bw):
            idx = np.flatnonzero(m)
            d = np.abs(np.degrees(yaw[idx] - yaw[idx[0]]))
            i = int(np.argmax(d))
            if d[i] > worst:
                worst, at, where = float(d[i]), trace["t"][idx[i]], side
    return finding("foot_yaw_slip", worst <= yaw_deg, worst, yaw_deg, "deg", at, where)


def loaded_foot_roll(trace, roll_deg, loaded_min_bw) -> dict:
    """The sideways tilt of a foot while it carries more than loaded_min_bw of body weight."""
    worst, at, where = 0.0, None, ""
    for side in SIDES:
        f = trace["feet"][side]
        idx = np.flatnonzero(f["fz"] > loaded_min_bw * trace["weight_n"])
        if idx.size:
            r = np.abs(np.degrees(f["roll"][idx]))
            i = int(np.argmax(r))
            if r[i] > worst:
                worst, at, where = float(r[i]), trace["t"][idx[i]], side
    return finding("loaded_foot_roll", worst <= roll_deg, worst, roll_deg, "deg", at, where)


def _count(n, thing) -> str:
    return f"{n} {thing}" + ("" if n == 1 else "s")


def scuff(trace, min_episode_s) -> dict:
    """No foot contact shorter than the limit. value: the shortest contact episode that both begins and ends inside the run."""
    dt = _dt(trace)
    worst, at, where, ignored, strict = math.inf, None, "", 0, 0
    for side in SIDES:
        contacts, raw = foot_contacts(trace, side), foot_contacts(trace, side, blinks=False)
        ignored += len(raw) - len(contacts)
        strict += sum((b - a) * dt < min_episode_s - 1e-12 for a, b, cut_start, cut_end in raw if not (cut_start or cut_end))
        for a, b, cut_start, cut_end in contacts:
            if not (cut_start or cut_end) and (b - a) * dt < worst:
                worst, at, where = (b - a) * dt, trace["t"][a], side
    if ignored:
        where += (f"; {_count(ignored, 'gap')} under {CONTACT_BLINK_S * 1000:g} ms ignored, "
                  f"without that {_count(strict, 'contact')} under {min_episode_s:g} s")
    if at is None:
        return finding("scuff", True, None, min_episode_s, "s", detail="no complete contact episode" + where)
    return finding("scuff", worst >= min_episode_s - 1e-12, worst, min_episode_s, "s", at, where)


def flight(trace, loaded_min_bw) -> dict:
    """At least one foot loaded at every step. value: the number of steps with neither foot loaded, without the gaps shorter than
    CONTACT_BLINK_S during which one of the feet never rose more than CONTACT_BLINK_LIFT_M."""
    w = loaded_min_bw * trace["weight_n"]
    none = (trace["feet"]["right"]["fz"] <= w) & (trace["feet"]["left"]["fz"] <= w)
    risen, gaps, steps = [_risen(trace, s) for s in SIDES], 0, 0
    for a, b, _, _ in contact_episodes(none, 0.5):
        if b - a < _blink_steps(trace) and any(up is not None and not up[a:b].any() for up in risen):
            none[a:b] = False
            gaps, steps = gaps + 1, steps + b - a
    n = int(none.sum())
    detail = f"{_count(steps, 'step')} in {_count(gaps, 'gap')} under {CONTACT_BLINK_S * 1000:g} ms ignored" if gaps else ""
    return finding("flight", n == 0, n, 0, "steps", trace["t"][int(np.argmax(none))] if n else None, detail)


# ------------------------------------------------------------------------------ standing gates (M1, M2)

def quiet_excursion(trace, limit_mm, reference_s=(5.0, 10.0), to_s=None) -> dict:
    """The largest horizontal distance of the centre of mass from its mean over the reference window, from the start of that
    window to to_s (None: the end of the run)."""
    ref = _mask(trace, *reference_s)
    if not ref.any():
        return finding("com_excursion", False, None, limit_mm, "mm", detail="the run ends before the reference window")
    mean = trace["com_xy"][ref].mean(axis=0)
    use = _mask(trace, reference_s[0], to_s)
    d = np.linalg.norm(trace["com_xy"][use] - mean, axis=1) * 1000.0
    i = int(np.argmax(d))
    return finding("com_excursion", d[i] <= limit_mm, d[i], limit_mm, "mm", trace["t"][use][i])


def arm_pose(trace, from_s, to_s, target_deg, tol_deg) -> dict:
    """M6: the largest difference between the arm joints that were commanded and their angles ({joint: deg}) from from_s to to_s."""
    m = _mask(trace, from_s, to_s)
    if not m.any() or trace["t"][-1] < to_s - 1.5 * _dt(trace):
        return finding("arm_pose", False, None, tol_deg, "deg", detail="the run ended before the pose was over")
    cols = [trace["joints"].index(n) for n in target_deg]
    e = np.abs(np.degrees(trace["q"][m][:, cols]) - np.array(list(target_deg.values()), dtype=float))
    i, j = np.unravel_index(int(np.argmax(e)), e.shape)
    return finding("arm_pose", e[i, j] <= tol_deg, e[i, j], tol_deg, "deg", trace["t"][m][i], list(target_deg)[j])


def knee_bend(trace, limit_deg, from_s=5.0) -> dict:
    """No crouch at quiet stand (gates.yaml stand.quiet.knee_flexion_max_deg, Joe 2026-12-17): the largest flexion of either
    knee, in degrees, from from_s (the stance may ramp in before it) to the end of the run."""
    use = _mask(trace, from_s)
    if not use.any():
        return finding("knee_bend", False, None, limit_deg, "deg", detail="the run ends before the knees are judged")
    worst, at, where = -math.inf, None, ""
    for side in SIDES:
        q = np.degrees(trace["q"][use, trace["joints"].index(f"knee_{side}")])
        i = int(np.argmax(q))
        if q[i] > worst:
            worst, at, where = float(q[i]), trace["t"][use][i], f"knee_{side}"
    return finding("knee_bend", worst <= limit_deg, worst, limit_deg, "deg", at, where)


def push_recovery(trace, onset_s, within_s, com_within_mm, com_speed_mps) -> list:
    """From within_s after the push begins to the end of the run: the centre of mass within com_within_mm of where it was before
    the push (its mean over the PRE_PUSH_S before), and slower than com_speed_mps. The run must last beyond that instant."""
    pre = _mask(trace, onset_s - PRE_PUSH_S, onset_s) & (trace["t"] < onset_s - 1e-12)
    late = _mask(trace, onset_s + within_s)
    if not pre.any() or not late.any():
        why = "the run has no step before the push" if not pre.any() else "the run ends before the recovery time"
        return [finding("recover_position", False, None, com_within_mm, "mm", detail=why),
                finding("recover_speed", False, None, com_speed_mps, "m/s", detail=why)]
    home = trace["com_xy"][pre].mean(axis=0)
    d = np.linalg.norm(trace["com_xy"][late] - home, axis=1) * 1000.0
    v = np.linalg.norm(trace["com_vel_xy"][late], axis=1)
    i, k = int(np.argmax(d)), int(np.argmax(v))
    return [finding("recover_position", d[i] <= com_within_mm, d[i], com_within_mm, "mm", trace["t"][late][i]),
            finding("recover_speed", v[k] <= com_speed_mps, v[k], com_speed_mps, "m/s", trace["t"][late][k])]


def at_rest(trace, onset_s, within_s, com_speed_mps, both_feet_loaded_for_s, loaded_min_bw) -> list:
    """M2: from within_s after the push begins, for both_feet_loaded_for_s: the centre of mass slower than the limit and both feet
    loaded at every step. The run must cover that whole window."""
    t0, t1 = onset_s + within_s, onset_s + within_s + both_feet_loaded_for_s
    use = _mask(trace, t0, t1)
    if not use.any() or trace["t"][-1] + _dt(trace) < t1 - 1e-9:
        why = "the run ends before the rest window does"
        return [finding("rest_speed", False, None, com_speed_mps, "m/s", detail=why), finding("rest_both_feet", False, None, 0, "steps", detail=why)]
    v = np.linalg.norm(trace["com_vel_xy"][use], axis=1)
    k = int(np.argmax(v))
    w = loaded_min_bw * trace["weight_n"]
    off = (trace["feet"]["right"]["fz"][use] <= w) | (trace["feet"]["left"]["fz"][use] <= w)
    n = int(off.sum())
    return [finding("rest_speed", v[k] <= com_speed_mps, v[k], com_speed_mps, "m/s", trace["t"][use][k]),
            finding("rest_both_feet", n == 0, n, 0, "steps", trace["t"][use][int(np.argmax(off))] if n else None)]


def touchdowns(trace, after_s=None) -> list:
    """[(time, side)] of the start of every contact episode that begins inside the run (after after_s if given), in time order."""
    out = []
    for side in SIDES:
        for a, b, cut_start, cut_end in foot_contacts(trace, side):
            if not cut_start and (after_s is None or trace["t"][a] > after_s + 1e-12):
                out.append((float(trace["t"][a]), side))
    return sorted(out)


def step_count(trace, onset_s, max_steps) -> dict:
    """M2: the number of steps taken after the push begins."""
    n = len(touchdowns(trace, onset_s))
    return finding("steps", n <= max_steps, n, max_steps, "steps")


# ------------------------------------------------------------------------------ walking gates (M3 on)

def _crossing(trace, x_m):
    """Time at which the pelvis first reaches x_m along the start line (linear interpolation between steps), or None."""
    x = trace["pelvis_xy"][:, 0]
    hit = np.flatnonzero(x >= x_m)
    if not hit.size:
        return None
    i = int(hit[0])
    if i == 0:
        return float(trace["t"][0])
    f = (x_m - x[i - 1]) / (x[i] - x[i - 1])
    return float(trace["t"][i - 1] + f * (trace["t"][i] - trace["t"][i - 1]))


def mean_speed(trace, from_m, to_m, band_mps) -> dict:
    """Distance over time between the pelvis first reaching from_m and first reaching to_m along the start line."""
    t0, t1 = _crossing(trace, from_m), _crossing(trace, to_m)
    if t0 is None or t1 is None or t1 <= t0:
        return finding("mean_speed", False, None, list(band_mps), "m/s", detail=f"the pelvis never reached {to_m if t0 is not None else from_m} m")
    v = (to_m - from_m) / (t1 - t0)
    return finding("mean_speed", band_mps[0] <= v <= band_mps[1], v, list(band_mps), "m/s", t1)


def lateral_deviation(trace, limit_m) -> dict:
    """The pelvis's largest sideways distance from the start line (the line through its starting point along its starting heading,
    which the harness makes the world x axis)."""
    y = np.abs(trace["pelvis_xy"][:, 1] - trace["pelvis_xy"][0, 1])
    i = int(np.argmax(y))
    return finding("lateral_deviation", y[i] <= limit_m, y[i], limit_m, "m", trace["t"][i])


def final_heading(trace, limit_deg, target_deg=0.0) -> dict:
    """The pelvis's heading at the last step, as a change from its heading at the first, against the target change."""
    h = math.degrees(float(trace["pelvis_yaw"][-1] - trace["pelvis_yaw"][0])) - target_deg
    return finding("final_heading", abs(h) <= limit_deg, abs(h), limit_deg, "deg", trace["t"][-1])


def circle_radius(trace, from_s, to_s, band_m) -> dict:
    """M5: the radius of the circle that fits the pelvis's path from from_s to to_s best (least squares of x2 + y2 = 2ax + 2by + c)."""
    m = _mask(trace, from_s, to_s)
    p = trace["pelvis_xy"][m]
    if len(p) < 3:
        return finding("circle_radius", False, None, list(band_m), "m", detail="the run ended before the circle")
    o = p.mean(axis=0)
    x, y = (p - o).T
    (a, b, c), _, rank, _ = np.linalg.lstsq(np.column_stack([2 * x, 2 * y, np.ones(len(x))]), x * x + y * y, rcond=None)
    if rank < 3:
        return finding("circle_radius", False, None, list(band_m), "m", detail="the pelvis did not go round")
    r = math.sqrt(max(c + a * a + b * b, 0.0))
    off = float(np.max(np.abs(np.hypot(x - a, y - b) - r)))
    return finding("circle_radius", band_m[0] <= r <= band_m[1], r, list(band_m), "m", detail=f"the path is at most {1000 * off:.0f} mm off that circle")


def heading_change(trace, band_deg, sign) -> dict:
    """M5: how far the pelvis's heading turned over the whole run, positive the way that was asked for (sign: 1 left, -1 right)."""
    h = sign * math.degrees(float(trace["pelvis_yaw"][-1] - trace["pelvis_yaw"][0]))
    return finding("heading_change", band_deg[0] <= h <= band_deg[1], h, list(band_deg), "deg", trace["t"][-1])


def leg_length(trace, at_s, leg_m, tol_m) -> dict:
    """M5: how far along the start line the pelvis is at at_s, when the turn is asked for: the leg, within tol_m."""
    i = int(np.searchsorted(trace["t"], at_s))
    if i >= len(trace["t"]):
        return finding("leg_length", False, None, [leg_m - tol_m, leg_m + tol_m], "m", detail="the run ended before the turn")
    x = float(trace["pelvis_xy"][i, 0] - trace["pelvis_xy"][0, 0])
    return finding("leg_length", abs(x - leg_m) <= tol_m, x, [leg_m - tol_m, leg_m + tol_m], "m", trace["t"][i])


def turn_time(trace, from_s, to_s, turn_deg, tol_deg, within_s) -> dict:
    """M5: the time from the turn's command (from_s) until the pelvis's heading is within tol_deg of turn_deg (signed, from its
    heading at from_s) and stays there until to_s, when she is asked to walk on."""
    m = np.flatnonzero(_mask(trace, from_s, to_s))
    if not m.size or trace["t"][-1] < to_s - 1.5 * _dt(trace):
        return finding("turn_time", False, None, within_s, "s", detail="the run ended before the turn was over")
    off = np.abs(np.degrees(trace["pelvis_yaw"][m] - trace["pelvis_yaw"][m[0]]) - turn_deg) > tol_deg
    if off[-1]:
        return finding("turn_time", False, None, within_s, "s", detail=f"never within {tol_deg:g} deg of {turn_deg:g} deg for good")
    i = int(np.flatnonzero(off)[-1]) + 1 if off.any() else 0
    v = float(trace["t"][m[i]] - from_s)
    return finding("turn_time", v <= within_s, v, within_s, "s", trace["t"][m[i]])


def turn_drift(trace, from_s, to_s, limit_m) -> dict:
    """M5: the pelvis's largest horizontal distance, from from_s to to_s, from where it was at from_s."""
    m = _mask(trace, from_s, to_s)
    if not m.any():
        return finding("turn_drift", False, None, limit_m, "m", detail="the run ended before the turn")
    p = trace["pelvis_xy"][m]
    d = np.hypot(*(p - p[0]).T)
    i = int(np.argmax(d))
    return finding("turn_drift", d[i] <= limit_m, d[i], limit_m, "m", trace["t"][m][i])


def final_position(trace, limit_m) -> dict:
    """M5: the pelvis's horizontal distance at the last step from where it was at the first."""
    d = float(np.hypot(*(trace["pelvis_xy"][-1] - trace["pelvis_xy"][0])))
    return finding("final_position", d <= limit_m, d, limit_m, "m", trace["t"][-1])


def cadence(trace, from_m, to_m, band_spm=None) -> dict:
    """Steps a minute over a section of the walk: the touchdowns between the pelvis reaching from_m and reaching to_m, as
    60 x (touchdowns - 1) / (last - first). Report only when no band is given."""
    t0, t1 = _crossing(trace, from_m), _crossing(trace, to_m)
    times = [t for t, _ in touchdowns(trace)] if t0 is not None and t1 is not None else []
    times = [t for t in times if t0 <= t <= t1]
    if len(times) < 3:
        return finding("cadence", band_spm is None, None, None if band_spm is None else list(band_spm), "steps/min", detail="fewer than three touchdowns in the section")
    c = 60.0 * (len(times) - 1) / (times[-1] - times[0])
    return finding("cadence", band_spm is None or band_spm[0] <= c <= band_spm[1], c, None if band_spm is None else list(band_spm), "steps/min")


def trunk_pitch_swing(trace, from_m, to_m, limit_deg) -> dict:
    """The largest peak-to-peak trunk pitch within one stride (touchdown to the same foot's next touchdown) over a section."""
    t0, t1 = _crossing(trace, from_m), _crossing(trace, to_m)
    worst, at = None, None
    if t0 is not None and t1 is not None:
        for side in SIDES:
            times = [t for t, s in touchdowns(trace) if s == side and t0 <= t <= t1]
            for a, b in zip(times, times[1:]):
                m = _mask(trace, a, b)
                p2p = float(np.degrees(trace["trunk_pitch"][m].max() - trace["trunk_pitch"][m].min()))
                if worst is None or p2p > worst:
                    worst, at = p2p, a
    if worst is None:
        return finding("trunk_pitch_swing", False, None, limit_deg, "deg", detail="no complete stride in the section")
    return finding("trunk_pitch_swing", worst <= limit_deg, worst, limit_deg, "deg", at)


# ------------------------------------------------------------------------------ the named rule sets of gates.yaml

def apply_rules(trace, gates: dict, rules: list) -> list:
    """The findings of a gate's `rules` list (gates.yaml), in order. `joints` is the three joint rules together."""
    c, s, w = gates["common"], gates["standing_rules"], gates["walking_rules"]
    out = []
    for rule in rules:
        if rule == "fall":
            out.append(fall(trace, c["fall"]))
        elif rule == "joints":
            j = c["joints"]
            out += [locked_joints(trace, _sided(j["locked"]), j["locked_max_deviation_deg"]), passive_untouched(trace, _sided(j["passive"])),
                    joint_range(trace, j["range_overshoot_deg"])]
        elif rule == "torque_sanity":
            out.append(torque_sanity(trace, c["torque_sanity_nm"]))
        elif rule == "arm_limits":
            out += arm_limits(trace, c["arm_limits"])
        elif rule == "leg_self_contact":
            out += [leg_self_contact(trace), arm_body_contact(trace)]
        elif rule == "standing_rules":
            out.append(cop_margin(trace, s["cop_margin_mm"], s["loaded_foot_min_bw"]))
            out += no_step(trace, s["no_step"]["sole_lift_mm"], s["no_step"]["sole_move_mm"])
        elif rule == "walking_rules":
            out += [foot_slip(trace, w["foot_slip_mm"], w["loaded_min_bw"]), foot_yaw_slip(trace, w["foot_yaw_slip_deg"], w["loaded_min_bw"]),
                    loaded_foot_roll(trace, w["loaded_foot_roll_deg"], w["loaded_min_bw"]), scuff(trace, w["min_contact_episode_s"])]
            if w.get("no_flight"):
                out.append(flight(trace, w["loaded_min_bw"]))
        else:
            raise ValueError(f"unknown rule '{rule}'")
    return out


def _sided(names) -> set:
    """gates.yaml names a joint kind (tj_fe) or a sided joint (wrist_right); a kind also covers its two sided hinges."""
    out = set()
    for n in names:
        out |= {n, f"{n}_right", f"{n}_left"}
    return out


HELD_S = 0.02                       # joint_loads: a torque counts as held once it lasted this long (ten control steps)


def _held_torque(tau, steps) -> np.ndarray:
    """(n_joints,): the largest |torque| each joint gave without a break for `steps` steps: the maximum over the trace of the least
    |torque| in a window that long (of the whole trace, when it is shorter)."""
    low, done = np.abs(np.asarray(tau, dtype=float)), 1
    steps = min(max(int(steps), 1), len(low))
    while done < steps:                                     # windows of `done` steps joined pairwise into longer ones
        k = min(done, steps - done)
        low, done = np.minimum(low[:-k], low[k:]), done + k
    return low.max(axis=0)


def joint_loads(trace) -> dict:
    """Per joint: peak and RMS torque, the largest torque held for HELD_S, peak speed and peak positive power over the trace (brief
    section 5, Loads). The held torque is there because a motor is not sized by a jolt of one control step (memo 129l section 5)."""
    out, held = {}, _held_torque(trace["tau"], round(HELD_S / _dt(trace)))
    for j, name in enumerate(trace["joints"]):
        tau, qd = trace["tau"][:, j], trace["qd"][:, j]
        out[name] = {"torque_peak_nm": float(np.max(np.abs(tau))), "torque_rms_nm": float(np.sqrt(np.mean(tau ** 2))),
                     "torque_held_20ms_nm": float(held[j]), "speed_peak_rad_s": float(np.max(np.abs(qd))), "power_positive_peak_w": float(max(0.0, np.max(tau * qd)))}
    return out
