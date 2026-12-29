"""
wbc_walk: planned, cyclic stepping that follows the operator's speed command (M3 pass 1), for the whole-body controller
(sim/controllers/wbc.py). Pure numpy; no MuJoCo, no files. It drives wbc_step.Stepper (its phases, swing trajectory and reach
limits are reused) through Stepper.planner, and gives the balance law (wbc_balance.DCMBalance) a moving capture-point reference.

Every control step while walking:
  1. The reference path: the stand point and the feet's heading when the walk began plus the integral of the commanded
     velocity (forward, sideways, yaw rate) in that frame. Its line carries the feet: each footstep lands walk width / 2 to its
     own side of the line (the width is the stance's at the start).
  2. The timing from the human line at the commanded speed (step_timing: Freyja-scaled step length against speed,
     sim/benchmarks/walk_spatiotemporal.json, the mean of the 17 subjects' straight lines; held below walk_line_min_speed_mps).
     Step length = commanded speed x step time; double support = the line's share of the step time.
  3. The footstep plan: from the current stance foot the next walk_preview_steps footsteps, alternating sides, each step
     length further along the line (the reach box of the Stepper clips the next one).
  4. The capture-point reference by backward recursion (Englsberger, Ott and Albu-Schaeffer 2015) from the last planned
     footstep: the centre of pressure held at each foot's centre in its single support (the unload included) and moved
     linearly from one foot to the next in double support (the weight shift), the closed form of xi' = w (xi - p) on each
     piece (dcm_start). The reference is the value at now, its rate w (xi_ref - p_ref).
  5. The landing spot, every control step until the Stepper's retarget limit: the capture point predicted at touchdown from the
     measured one with the stance foot's centre of pressure at its centre, plus the plan's own offset there (the planned
     footstep less the planned capture point at the touchdown; for a plan of steady steps without double support that is
     b = L / (e^{wT} - 1) along the heading and W / (1 + e^{wT}) out, test_proto_walk.py). Khadiv et al. 2016.
     M3 pass 2 (walk_landing): that is the "consistent" law (published); "mixed" is pass 1's; "touchdown" puts the foot where the
     plan rebuilt at the touchdown starts at the predicted capture point. The plan's own offset holds only for a step of the
     planned length: after a step 0.18 m long the rebuilt plan wanted the capture point 4 mm behind the new foot where the old
     one had put it 45 mm behind, and the reference jumped 40 mm ahead of it at every touchdown (seed 0). The touchdown law walked
     0.417 to 0.422 m/s (consistent: 0.412 to 0.414) but fell at half the timestep on seed 1; it is kept selectable, not used.
     M3 pass 3: "along" (published) is the touchdown law along the heading and the consistent law sideways. The touchdown law
     fell through its sideways solve: the later footsteps stay on the path's line, so a sideways error of the capture point
     moves the foot about three times as far (stance width 0.15 -> 0.34 -> 0.40 m, the reach circle then cut the forward step).
     Along the heading the later footsteps move with the foot and the solve is well conditioned (1.2 to 1.5 times the error).
  5b. M3 pass 3, the plan's timing is the one she executes (phases): the double support is a weight shift (T_ds less
     walk_unload_s) and an unload (walk_unload_s, the centre of pressure already on the stance foot); the Stepper lifts a
     walking step's foot when the unload's time is up, whatever the foot carries, and its swing lasts the plan's single support
     (a toe-tip hold at lift-off comes out of the swing, wbc_step.Stepper.hold_swing). Before, the plan held an unload of
     0.12 s that the Stepper finished in 2 ms: steps 0.67 s long against the plan's 0.76 s and 0.28 m against 0.38 m.
     The weight shift starts where the trailing foot carries its load, walk_trail_cop_share of the sole's front half-length
     ahead of its centre (_trail; the foot rolls on its toe), and the plan after a touchdown (_after_touchdown) is the one
     the landing law solved for (start_after_touchdown), built from the feet's sole centres: the reference no longer jumps at
     lift-off, and at touchdown only by the error of the predicted capture point.
  5c. M3 pass 5, the capture point predicted at the touchdown (landing). Sideways it is still item 5's pendulum on the stance
     foot's centre. Along the heading that prediction was at its worst where the landing spot is frozen (a1ebee7, seed 0, 18
     steps: +59 mm at 0.5 m/s, the foot landed 96 mm ahead of the capture point for the law's 65 and 29 ms late), for two reasons
     that cancel at 0.3 m/s (+10 mm) and not at 0.5. (a) The swing leg's angular momentum about the centre of mass comes back
     through the floor when the leg brakes (-82 mm of capture point from the freeze to the touchdown at 0.5 m/s, -53 at 0.3): the
     present capture point is taken with walk_spin_share of what the body's angular momentum adds to it
     (wbc_balance.angular_momentum_shift, given by the controller as `spin`). (b) The stance foot's centre of pressure does not
     stay at its centre: the balance law moves it against the capture point's error (+26 mm at 0.5 m/s, +44 at 0.3). So the
     prediction is the plan's own capture point at the touchdown plus the present error against the reference carried there by
     the law's closed loop (law_carried_error: decaying at dcm_gain_per_s while the law's centre of pressure is inside the sole
     less dcm_cop_margin_m, a pendulum's about the sole's limit beyond). A catch step's prediction is untouched
     (wbc_step.Stepper.predict_target).
  5d. M3 session 2, the push-off (walk_pushoff; pushoff, tip_s, _shift). The plan's timing stays the human line's; what changes is
     what the trailing foot does in the double support: it rolls on its ball from the touchdown on while its knee follows the
     human curve (wbc.py _push_knee), its ball unloads and lifts walk_tip_s before the double support ends, and until then its
     toe's tip still presses the floor. The Stepper therefore begins the unload walk_tip_s earlier and swings walk_tip_s longer.
     The weight shift runs through both, and when the ball lifts walk_tip_share of it is still to come: what the tip can give.
  6. Start: the first plan begins with a weight shift (walk_start_shift_s) from the stand point to the first stance foot.
     Stop: when the command is zero at a step's decision, one more step lands beside the stance foot on the line, the plan
     ends between the feet, and at its touchdown the walk hands back to the standing controller.

Faster than 0.7 m/s (M4). Each part is off without its own parameter, and the scenario's walk_overrides ({parameter: value}) holds
what the whole controller uses while she walks only (wbc.Controller.act); standing and the catch steps never see it.
  a. walk_command_lag_s: she walks that long behind the command, so that the plan knows the speeds ahead (v_in).
  b. walk_miss_gain, walk_miss_max_m: the landing's prediction is corrected by what the last ones missed (learn).
  c. walk_boost_gain, walk_boost_aim, walk_boost_max: the planned steps lengthen while she is slower than a steady command (learn).
  d. walk_late_gain: the foot's path is shortened by how late the last landings came (wbc_step.Stepper._learn_late).
  e. walk_reach_m, walk_width_min_m: a walking step's own reach box.
  f. walk_touchdown_from_swing: the touchdown rule's guard counts from the swing proper, not from the ball's lift.
  g. walk_force_lean_w: the floor's push is shared between the feet along the legs (wbc.Controller._leg_lines).
  h. walk_roll_from, walk_roll_to: late in the single support the planned centre of pressure moves from the sole's centre to its
     ball, and the stance foot's heel lets go (_hold, rolls) after its back edge came forward over walk_roll_ramp_s (heel_release).
  i. walk_swing_clear_m: the height planned for a swing foot is that of its lowest point (wbc.Controller._low_path).
  j. walk_side_gain, walk_side_max_m: as b, sideways, and for how far a swing pulls her inward (learn).
  k. walk_line_gain: a capture point beside the line puts the next foot a share further off, which turns her back to it.
  l. walk_slow_lag_s: while she slows down her steps stay as quick as they were and get shorter (phases).
  m. walk_carry_gain_per_s: how fast a landing expects a speed error to fade within the step (landing). The balance law's own gain
     was too hopeful: at 1.4 m/s an error of 10 mm at one touchdown was 22 mm more than predicted at the next, and her speed swung
     between 1.3 and 1.6 m/s with growing swings until she fell (memo 129j).
  n. walk_knee_extend_share, walk_knee_horizon_s, walk_tip_holds_roll: the landed knee straightens gradually, the landing knee gets
     more room to stop, and the ankle holds a leaving foot's roll (wbc.Controller).
  o. walk_torque_max_nm, walk_torque_max_fast_nm: the most torque each leg joint may give while she walks (wbc.Controller._torque_ceiling),
     what people's walking needs. The solver then spreads a landing's braking over the joints and the next 100 ms.
  p. walk_trail_fast_bw, walk_trail_fast_from, walk_trail_fast_to, walk_trail_free_bw: the rear foot pushes less in the double support
     while she is faster than asked (wbc.Controller._trail_cap).
  q. walk_tip_hold_kp_per_s2, walk_tip_hold_depth_m: a leaving toe's tip is kept at a small depth until it lets go (_tip_hold_acc).
  walk_roll_min_mps, walk_roll_full_mps: h, j, k, m, p, b's correction, n's knee and every <parameter>_fast grow in linearly between
  these two speeds (roll_share, by_speed), so that the walk of gate M3 stays what it was.

With a zero command the walker never starts and nothing in the controller changes.
"""
from __future__ import annotations

import math

import numpy as np

SIDES = ("right", "left")
LEFT_SIGN = {"right": -1.0, "left": 1.0}


def _other(side):
    return "left" if side == "right" else "right"


def _xy(p) -> tuple:
    return float(p[0]), float(p[1])


def step_timing(v, params, g=9.81) -> tuple:
    """(step time, double support, single support), s, at forward speed v (m/s): the human line (module docstring, item 2)."""
    L = float(params["walk_leg_m"])
    a, b = (float(x) for x in params["walk_step_line"])
    c, d = (float(x) for x in params["walk_double_support_line"])
    ve = max(abs(float(v)), float(params["walk_line_min_speed_mps"]))
    vh = ve / math.sqrt(g * L)
    T = L * (a + b * vh) / ve
    ds = (c + d * vh) * T
    return T, ds, T - ds


def dcm_start(segs, xi_end, w) -> np.ndarray:
    """The capture point at the start of a run of centre-of-pressure pieces [(from (2,), to (2,), duration s)] (the centre of
    pressure moving linearly from `from` to `to`) that ends at xi_end: backward through each piece's closed form,
    xi(t) = p(t) + (to - from) / (w D) + C e^{w t}."""
    x, y = float(xi_end[0]), float(xi_end[1])
    for a, b, D in reversed(segs):
        if D <= 1e-9:
            continue
        ax, ay, bx, by = float(a[0]), float(a[1]), float(b[0]), float(b[1])
        wD, fade = w * D, math.exp(-w * D)
        dx, dy = (bx - ax) / wD, (by - ay) / wD
        x, y = ax + dx + (x - bx - dx) * fade, ay + dy + (y - by - dy) * fade
    return np.array([x, y])


def law_carried_error(e, w, T, k, lim) -> float:
    """The capture point's error against its reference (m, along one axis) after T seconds of the balance law's own closed loop
    (M3 pass 5), from the error e now. The reference moves by the plan about the plan's centre of pressure p_ref
    (xi_ref' = w (xi_ref - p_ref)); the law asks the centre of pressure p_ref + (1 + k / w) e (wbc_balance.DCMBalance with the
    reference's rate fed forward), and the sole gives it within lim of p_ref. So e' = -k e while |e| <= lim / (1 + k / w) (the
    law's gain k), and e' = w (e -+ lim) on the limit: an error under lim falls to lim / (1 + k / w) and decays from there; one
    over lim runs away from the limit as a pendulum's."""
    e, w, T, k, lim = float(e), float(w), max(0.0, float(T)), float(k), max(0.0, float(lim))
    sat = lim / (1.0 + k / w)                  # the error at which the law's centre of pressure reaches the sole's limit
    if abs(e) > sat:
        s = math.copysign(lim, e)
        t_sat = math.inf if abs(e) >= lim else math.log((lim - sat) / (lim - abs(e))) / w     # when it comes off the limit
        if T <= t_sat:
            return s + (e - s) * math.exp(w * T)
        e, T = math.copysign(sat, e), T - t_sat
    return e * math.exp(-k * T)


class Trace:
    """The path's last n points, (step length, x, y, heading, turn rate) each, one per control step."""

    def __init__(self, n):
        self.n = max(int(n), 1)
        self.mem = np.zeros((2 * self.n, 5))
        self.clear()

    def clear(self):
        self.a = self.b = 0                         # the points are mem[a:b]
        self.count = 0                              # points so far; the last one with a turn, and with a turn on the spot
        self.turn = self.spot = -self.n

    def append(self, row):
        if self.b == len(self.mem):
            self.mem[:self.b - self.a] = self.mem[self.a:self.b].copy()
            self.a, self.b = 0, self.b - self.a
        self.mem[self.b] = row
        self.b += 1
        self.a = max(self.a, self.b - self.n)
        self.count += 1
        if row[4] != 0.0:
            self.turn = self.count
            if row[0] == 0.0:
                self.spot = self.count

    def __len__(self):
        return self.b - self.a

    def rows(self) -> np.ndarray:
        return self.mem[self.a:self.b]

    def turned(self) -> bool:
        return self.count - self.turn < self.n and self.turn > 0

    def turned_on_the_spot(self) -> bool:
        return self.count - self.spot < self.n and self.spot > 0


class Walker:
    """The walk's planner (module docstring). Stepper.planner points here; the Stepper asks step_due() in its stand phase,
    landing() for a step's spot and swing_s() for its duration, and tells touched() at each touchdown."""

    def __init__(self, params, rate_hz, clip_reach):
        self.p = params
        self.dt = 1.0 / float(rate_hz)
        self.clip_reach = clip_reach
        # M4: a walking step's reach box (clip_reach): the catch step's with walk_reach_m (0.45 m cut every step from 0.8 m/s on) and
        # walk_width_min_m (0.15 m is the walk's own mean width, so every narrower step a sideways correction asked for was cut)
        reach = float(params.get("walk_reach_m", params["step_reach_m"]))
        self.reach_p = dict(params, step_reach_m=reach, step_reach_forward_m=max(reach, float(params["step_reach_forward_m"])),
                            step_width_min_m=float(params.get("walk_width_min_m", params["step_width_min_m"])))
        self.active = False
        self.path = None                # (x, y, yaw) of the reference path
        self.start = None               # the stand point when the walk began (2,)
        self.t_start = None
        self.width = None               # the stance's width at the start (sole centres, across the heading)
        self.steps_taken = 0
        # learn(): what the landings' predictions miss (m), walk_miss_start_m before the first; the last raw prediction
        self.miss, self.td_raw = float(params.get("walk_miss_start_m", 0.0)), None
        self.past, self.brisk = [], 0.0              # the commands of the last walk_slow_lag_s and the fastest of them
        self.miss_side, self.pull, self.td_first = 0.0, 0.0, None    # and outward; how far a swing pulls her inward; its first one
        self.boost, self.last_td = 0.0, None         # learn(): the planned steps' extra length (a share); (t, capture point, speed)
        self.closing = False            # the step under way (or due) is the last one, beside the stance foot
        self.v = 0.0
        # M4: the speeds asked for in the last walk_command_lag_s, oldest first: she walks that much behind the command, so that the
        # plan knows the speeds ahead (v_in). Planned at the present speed while the command rose at 0.5 m/s2, each step came short
        self.buf = [0.0] * int(round(float(params.get("walk_command_lag_s", 0.0)) * float(rate_hz)))
        self.buf_w, self.wz = [0.0] * len(self.buf), 0.0       # M5: the turn rates asked for in the same time, and the present one
        self.track, self.bend = None, 0.0
        self.gone = Trace(int(round(float(params.get("walk_track_past_s", 3.0)) / self.dt)))
        self._phases = {}               # phases(), by the speed
        self._track_of, self._cols = None, None              # _columns
        self.spin, self.first = False, None      # M5: she turns on the spot; the side her first step is taken with, if not walk_first_swing
        self.delta0 = None              # the opening shift's offset of the measured capture point from the plan's (reference)
        self.trail_c = None             # the trailing foot's sole centre (2,) in the last double support (the plan's weight shift)
        self.ball_m = 0.0               # the sole's front edge ahead of its centre (the controller sets it from the model)
        self.roll_step = None           # (a swing's start, _roll_due then): whether that step's stance foot rolls is settled once
        self.last = {}

    # -------------------------------------------------------------- the path and the plan's frame
    def _frame(self):
        x, y, yaw = self.path
        f = np.array([math.cos(yaw), math.sin(yaw)])
        return np.array([x, y]), f, np.array([-f[1], f[0]])

    def first_stance(self):
        return _other(self.first or str(self.p["walk_first_swing"]))

    def update(self, t, command, stepper, sole, stand_xy):
        """Once per control step, before the Stepper's update. sole: {side: (centre (3,), rotation (3, 3))}; stand_xy: the
        standing controller's stand point."""
        cmd = tuple(float(c) for c in (command if command is not None else (0.0, 0.0, 0.0)))
        v = cmd[0]
        self.buf.append(max(0.0, v))
        v = self.buf.pop(0)
        self.buf_w.append(cmd[2])
        wz = self.buf_w.pop(0)
        self.wz = wz
        soon = v if not self.buf else self.v_soon()
        soon_w = wz if not self.buf_w else self._w_in(float(self.p["walk_start_shift_s"]))
        if not self.active:
            if (soon > 0.0 or soon_w != 0.0) and stepper.state == "stand":
                fwd = np.mean([np.asarray(sole[s][1])[:2, 0] for s in SIDES], axis=0)
                yaw = math.atan2(fwd[1], fwd[0])
                self.start = np.asarray(stand_xy, dtype=float)[:2].copy()
                self.path = (float(self.start[0]), float(self.start[1]), yaw)
                left = np.array([-math.sin(yaw), math.cos(yaw)])
                self.width = abs(float(np.dot(np.asarray(sole["left"][0])[:2] - np.asarray(sole["right"][0])[:2], left)))
                self.active, self.t_start, self.steps_taken, self.closing = True, float(t), 0, False
                self.delta0, self.track = None, None
                self.gone.clear()
                # a turn on the spot starts with the foot on its inside: the other one would have to cross it
                self.first = None if soon > 0.0 else ("left" if soon_w > 0.0 else "right")
            else:
                return
        self.v = v
        lag = int(round(float(self.p.get("walk_slow_lag_s", 0.0)) / self.dt))
        if lag > 0:
            self.past = (self.past + [v])[-lag - 1:]
            self.brisk = max(self.past)
        x, y, yaw = self.path
        c, s = math.cos(yaw), math.sin(yaw)
        self.path = (x + (v * c - cmd[1] * s) * self.dt, y + (v * s + cmd[1] * c) * self.dt, yaw + wz * self.dt)
        self._lay_track()
        self.spin = self.track is not None and v <= 0.0 and not any(self.buf) and (
            wz != 0.0 or any(self.buf_w) or self.gone.turned_on_the_spot())
        if self.steps_taken == 0 and max(self.v, soon) <= 0.0 and wz == soon_w == 0.0 and stepper.state == "stand":
            self.active = False                        # the command went back to zero during the weight shift

    # -------------------------------------------------------------- footsteps
    def stopping(self) -> bool:
        """Whether nothing is asked for any more: neither speed nor a turn."""
        return self.v <= 0.0 and self.wz == 0.0

    def _w_in(self, tau) -> float:
        """The turn rate she will be asked for tau seconds from now (v_in's twin)."""
        i = int(round(float(tau) / self.dt)) - 1
        return self.wz if i < 0 or not self.buf_w else float(self.buf_w[min(i, len(self.buf_w) - 1)])

    def yaw_in(self, tau) -> float:
        """The path's heading tau seconds from now, going on at the last turn rate known past the commands on their way."""
        n = len(self.buf_w)
        i = int(round(float(tau) / self.dt)) - 1
        if i < 0 or self.track is None or n == 0:
            return self.path[2]
        return float(self.track[len(self.gone) + min(i, n - 1), 3]) + max(i - n + 1, 0) * self.dt * float(self.buf_w[-1])

    def spot_yaw(self, tau) -> float:
        """Turning on the spot: the heading of a foot that lands tau seconds from now, the path's half a step later, so that her
        trunk turns past it while she stands on it."""
        return self.yaw_in(tau + 0.5 * sum(self.phases()))

    def _footstep(self, after_xy, side, L, tau=0.0):
        """The footstep of `side` L further along the line than the point after_xy, walk width / 2 to its side of the line; on
        the spot, the one for a landing tau seconds from now."""
        L = L * (1.0 + (0.0 if self.slowing() else self.boost))
        x, y, yaw = self.path
        if self.spin:
            a = self.spot_yaw(tau)
            # wider while she turns: her feet stand up to 30 deg apart, and at the walk's width their tips touched
            wide = self.width if self.yaw_in(tau) == self.yaw_in(1e3) else max(self.width, float(self.p["walk_spot_width_m"]))
            out = LEFT_SIGN[side] * 0.5 * wide
            return np.array([x - out * math.sin(a), y + out * math.cos(a)])
        out = LEFT_SIGN[side] * 0.5 * self.width
        if self.track is None:
            c, s = math.cos(yaw), math.sin(yaw)
            u = (float(after_xy[0]) - x) * c + (float(after_xy[1]) - y) * s + L
            return np.array([x + u * c - out * s, y + u * s + out * c])
        (x, y), yaw = self._pose(self._nearest(after_xy) + L)       # M5: the line is a curve
        return np.array([x - out * math.sin(yaw), y + out * math.cos(yaw)])

    # -------------------------------------------------------------- M5: a path that turns
    def _lay_track(self):
        """The path as a curve, (n, 4): length (m, 0 at the present point), x, y, heading; the last walk_track_past_s behind and as
        far ahead as the commands on their way tell. None while no turn is asked for in all of it."""
        x, y, yaw = self.path
        self.gone.append((self.v * self.dt, x, y, yaw, self.wz))
        if self.wz == 0.0 and not any(self.buf_w) and not self.gone.turned():
            self.track = None
            return
        back = self.gone.rows()
        sb = np.cumsum(back[:, 0]) - back[:, 0].sum()
        v, w = np.array(self.buf), np.array(self.buf_w)
        th = yaw + np.cumsum(w) * self.dt
        fx, fy = x + np.cumsum(v * np.cos(th)) * self.dt, y + np.cumsum(v * np.sin(th)) * self.dt
        self.track = np.vstack([np.column_stack([sb, back[:, 1:4]]), np.column_stack([np.cumsum(v) * self.dt, fx, fy, th])])
        self.bend = (float(w[-1] / v[-1]) if len(v) and v[-1] > 0.05 else 0.0)        # the curvature it goes on with

    def _nearest(self, xy) -> float:
        """The length along the track of its point nearest to xy (2,); past its ends, along its tangent or on its last
        circle."""
        T, (U, X, Y) = self.track, self._columns()
        qx, qy = float(xy[0]), float(xy[1])
        i = int(((X - qx) ** 2 + (Y - qy) ** 2).argmin())
        u, x, y, a = T[i].tolist()
        if i == len(T) - 1 and abs(self.bend) > 1e-6:                      # beyond it, on the circle it goes on with
            k = self.bend
            way = 1.0 if k > 0.0 else -1.0
            dx, dy = (qx - (x - math.sin(a) / k)) * way, (qy - (y + math.cos(a) / k)) * way
            on = (math.atan2(dx, -dy) - a + math.pi) % (2.0 * math.pi) - math.pi
            return u + on / k
        return u + (qx - x) * math.cos(a) + (qy - y) * math.sin(a)

    def _columns(self) -> tuple:
        """The track's length, x and y, each in one piece of memory (searched some 40 times per control step on a curve)."""
        if self._track_of is not self.track:
            self._track_of, self._cols = self.track, tuple(self.track[:, k].copy() for k in range(3))
        return self._cols

    def _pose(self, u) -> tuple:
        """((x, y), heading) of the track u m from the present point."""
        T, U = self.track, self._columns()[0]
        if u <= U[0]:
            u0, x, y, a = T[0].tolist()
            return (x + (u - u0) * math.cos(a), y + (u - u0) * math.sin(a)), a
        if u >= U[-1]:
            u1, x, y, a = T[-1].tolist()
            d, k = u - u1, self.bend
            m = a + 0.5 * k * d
            c = d if abs(k * d) < 1e-6 else 2.0 * math.sin(0.5 * k * d) / k
            return (x + c * math.cos(m), y + c * math.sin(m)), a + k * d
        i = int(U.searchsorted(u, side="right"))
        (u0, x0, y0, a0), (u1, x1, y1, a1) = T[i - 1].tolist(), T[min(i, len(T) - 1)].tolist()
        r = 0.0 if u1 <= u0 else (u - u0) / (u1 - u0)
        return (x0 + r * (x1 - x0), y0 + r * (y1 - y0)), a0 + r * (a1 - a0)

    def heading_at(self, xy) -> float:
        """The path's heading (rad) at its point nearest to xy (2,)."""
        return self.path[2] if self.track is None or self.spin else self._pose(self._nearest(xy))[1]

    def landing_yaw(self, xy) -> float:
        """The heading (rad) of a foot that lands at xy: the path's there. In the last steps out of a curve the one she will stop with,
        as far as walk_stop_turn_deg allows and as the speed she is heading for falls from walk_stop_turn_mps to nothing."""
        yaw, most = self.heading_at(xy), math.radians(float(self.p.get("walk_stop_turn_deg", 0.0)))
        if most <= 0.0 or self.track is None or self.spin or not self.buf:
            return yaw
        share = min(max(1.0 - self.buf[-1] / float(self.p["walk_stop_turn_mps"]), 0.0), 1.0)
        return yaw + share * min(max(float(self.track[-1, 3]) - yaw, -most), most)

    def _axes(self, xy) -> tuple:
        """(forward, left) of the path at its point nearest to xy (2,)."""
        c, s = self._way(xy)
        return np.array([c, s]), np.array([-s, c])

    def _way(self, xy) -> tuple:
        """The path's direction at its point nearest to xy: (cosine, sine)."""
        a = self.path[2] if self.track is None else self.heading_at(xy)
        return math.cos(a), math.sin(a)

    @staticmethod
    def _along(a, b, D, rem):
        """The point of a shift from a to b over D seconds with rem seconds left (where the centre of pressure is now)."""
        u = 1.0 if D <= 1e-9 else min(1.0, max(0.0, 1.0 - rem / D))
        return a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1])

    def v_soon(self) -> float:
        """The speed asked for once a weight shift that began now were over (the walk starts by it)."""
        return self.v_in(float(self.p["walk_start_shift_s"]))

    def slowing(self) -> bool:
        """Whether the command is falling, or about to within a weight shift."""
        return self.brisk > self.v or self.v_soon() < self.v

    def v_in(self, tau) -> float:
        """The speed she will be asked for tau seconds from now, as far as the commands on their way tell."""
        if not self.buf:
            return self.v
        i = int(round(float(tau) / self.dt)) - 1
        return self.v if i < 0 else float(self.buf[min(i, len(self.buf) - 1)])

    def phases(self, v=None) -> tuple:
        """(weight shift, unload, swing), s: the durations of a walking step's phases at the commanded speed, the one source of the
        walk's timing (M3 pass 3). The plan is built from them and the Stepper executes them (Stepper.unload_s and _swing_time ask
        here; a walking step lifts when its unload's time is over, wbc_step.Stepper.update). The double support of the human line
        is the weight shift plus the unload (walk_unload_s, the last part of it: the leaving foot's force ceiling falls to zero
        while the centre of pressure is already planned on the stance foot); the swing is the line's single support."""
        # item l: while she slows down her steps stay as quick as they were walk_slow_lag_s ago and get shorter
        vt = max(self.v if v is None else v, self.brisk)
        out = self._phases.get(vt)                 # asked for some 75 times per control step, nearly always for the same speed
        if out is None:
            T, T_ds, T_ss = step_timing(vt, self.p)
            T_u = min(max(0.0, float(self.p["walk_unload_s"])), max(0.0, T_ds - float(self.p["walk_shift_min_s"])))
            if len(self._phases) > 1000:
                self._phases.clear()
            out = self._phases[vt] = (T_ds - T_u, T_u, T_ss)
        return out

    def pushoff(self) -> bool:
        """Whether the step due or under way ends its double support with a push-off (item 5d): walk_pushoff, from the walk's step
        walk_pushoff_from on (counted from 0; never the first, which lifts a flat foot)."""
        return bool(self.p["walk_pushoff"]) and not self.spin and self.steps_taken >= max(1, int(self.p["walk_pushoff_from"]))

    def tip_s(self, v=None) -> float:
        """The part of the double support, at its end, in which a pushing-off foot is on its toe's tip only (s): walk_tip_s, never
        so long that the weight shift before it is shorter than walk_shift_min_s; 0 without a push-off."""
        if not self.pushoff():
            return 0.0
        return min(max(0.0, float(self.p["walk_tip_s"])), max(0.0, self.phases(v)[0] - float(self.p["walk_shift_min_s"])))

    def unload_s(self):
        return self.phases()[1]

    def swing_s(self):
        """The Stepper's swing, s: the plan's single support, and the tip roll before it (the Stepper lifts the ball then)."""
        return self.phases()[2] + self.tip_s()

    def _shift(self, a, b, rem, v=None) -> list:
        """The plan's pieces of a weight shift from a (the trailing foot's ball) to b (the landed foot's centre) with rem seconds
        of it left. One piece, linear; with a tip roll two: the first ends when the ball lifts with walk_tip_share of the way still
        to go, the second takes the rest while the toe's tip still presses."""
        T_r, T_u, _ = self.phases(v)
        a, b = _xy(a), _xy(b)
        tip = self.tip_s(v)
        if tip <= 0.0:
            return [(self._along(a, b, T_r, rem), b, rem)]
        T1 = T_r - tip + T_u                               # the touchdown to the ball's lift
        k = self.by_speed("walk_tip_share")
        mid = (b[0] + k * (a[0] - b[0]), b[1] + k * (a[1] - b[1]))
        gone = T_r - rem
        if gone >= T1:
            return [(self._along(mid, b, T_r - T1, rem), b, rem)]
        return [(self._along(a, mid, T1, T1 - gone), mid, T1 - gone), (mid, b, T_r - T1)]

    def roll_s(self, v=None) -> tuple:
        """(from, to), s before a step's touchdown: when the stance foot's centre of pressure leaves its centre and when it is on its
        ball, where the heel lets go (item h): walk_roll_from and walk_roll_to of the single support; (0, 0) below walk_roll_min_mps."""
        v = self.v if v is None else v
        a, b = float(self.p.get("walk_roll_from", 1.0)), float(self.p.get("walk_roll_to", 1.0))
        if b >= 1.0 or v < float(self.p.get("walk_roll_min_mps", 0.0)) or v <= 0.0:
            return 0.0, 0.0
        T_ss = self.phases(v)[2]
        return (1.0 - min(a, b)) * T_ss, (1.0 - b) * T_ss

    def heading(self) -> np.ndarray:
        """The walking direction, a unit vector (2,)."""
        return self._frame()[1]

    def roll_share(self, v=None) -> float:
        """How much of the way to the ball the plan's centre of pressure goes: none at walk_roll_min_mps, all from walk_roll_full_mps."""
        a, b = float(self.p.get("walk_roll_min_mps", 0.0)), float(self.p.get("walk_roll_full_mps", 0.0))
        return min(max(((self.v if v is None else v) - a) / max(b - a, 1e-9), 0.0), 1.0)

    def settled(self) -> bool:
        """Whether she walks at a speed, past her first two steps and before the closing one: the steps the learned changes are for."""
        return self.active and self.v > 0.0 and not self.closing and self.steps_taken >= 2

    def by_speed(self, slow, fast=None, default=None) -> float:
        """A parameter that changes with speed as roll_share does: from the value of `slow` to that of `fast` (slow + "_fast" when
        not given); the slow one at every speed when the parameter set has no fast one, and default when it has neither."""
        a = float(self.p[slow] if default is None else self.p.get(slow, default))
        return a + (float(self.p.get(fast or slow + "_fast", a)) - a) * self.roll_share()

    def _roll_due(self, t, stepper) -> float:
        """How long before the touchdown the stance foot of the swing under way is on its ball (s), 0 for a step without a roll. Each
        step's is settled once, walk_roll_ramp_s before its heel would let go. Read anew each time, it ended when she slowed down
        past the speed from which a foot rolls: 12 ms before a touchdown the heel was ordered back to the floor, the planned load
        fell from 841 to 339 N in one control step, and for 2 ms neither foot carried a fifth of her weight (memo 129m)."""
        if stepper.state != "swing" or self.closing or not self.pushoff():
            return 0.0
        if self.roll_step is not None and self.roll_step[0] == stepper.t_phase:
            return self.roll_step[1]
        to = self.roll_s()[1] if self.roll_share() > 0.5 else 0.0
        due = (1.0 - min(float(self.p.get("walk_roll_to", 1.0)), 1.0)) * self.phases()[2]
        if stepper._remaining_s(t) <= due + float(self.p.get("walk_roll_ramp_s", 0.0)):
            self.roll_step = (stepper.t_phase, to)
        return to

    def rolls(self, t, stepper) -> bool:
        """Whether the stance foot of the swing under way is on its ball by now (item h)."""
        to = self._roll_due(t, stepper)
        return to > 0.0 and stepper._remaining_s(t) <= to

    def heel_release(self, t, stepper) -> float:
        """How far the stance foot's back edge has come forward, 0 to 1, over the walk_roll_ramp_s before its heel lets go (item h).
        Without it the centre of pressure jumped 110 mm from the heel to the ball when the heel let go, and for 1 to 3 ms neither
        foot carried 5 % of her weight."""
        ramp, to = float(self.p.get("walk_roll_ramp_s", 0.0)), self._roll_due(t, stepper)
        return 0.0 if ramp <= 0.0 or to <= 0.0 else min(max(1.0 - (stepper._remaining_s(t) - to) / ramp, 0.0), 1.0)

    def _hold(self, c, D, v=None, roll=True) -> list:
        """The plan's pieces of the D seconds left on one foot (sole centre c) before a touchdown: at its centre, then (item h) to
        its ball and there until the touchdown."""
        c = _xy(c)
        D1, D2 = self.roll_s(v)
        if not roll or D1 <= 0.0:
            return [(c, c, D)]
        d, (fx, fy) = self.roll_share(v) * float(self.p["walk_trail_cop_share"]) * float(self.ball_m), self._way(c)
        ball = (c[0] + d * fx, c[1] + d * fy)
        out = []
        if D > D1:
            out.append((c, c, D - D1))
        if D > D2:
            out.append((self._along(c, ball, D1 - D2, min(D, D1) - D2), ball, min(D, D1) - D2))
        out.append((ball, ball, min(D, D2)))
        return out

    def _trail(self, trail_xy, lead_xy) -> tuple:
        """Where a double support's weight shift starts on the trailing foot (sole centre trail_xy): walk_trail_cop_share of the way
        from its sole centre to its front edge (ball_m ahead of the centre along the path's heading), never ahead of the leading
        foot's centre. M3 pass 3, measured at cf844e9 (seed 0, 28 steps): from 40 ms after the touchdown the trailing foot rolls on
        its ball and its own centre of pressure is 86 to 101 mm ahead of its sole centre (the front edge: 95)."""
        fx, fy = self._way(trail_xy)
        a, b = _xy(trail_xy), _xy(lead_xy)
        d = min(max((b[0] - a[0]) * fx + (b[1] - a[1]) * fy, 0.0), float(self.p["walk_trail_cop_share"]) * float(self.ball_m))
        return a[0] + d * fx, a[1] + d * fy

    def _ahead(self, segs, r0, nxt, side, more, stopping) -> tuple:
        """_plan's tail: after the pieces `segs` that end at the touchdown of `side` on nxt (the stance foot r0), `more` footsteps
        further along the line, each with its double support's weight shift (from the trailing foot's ball, _trail) and its single
        support (the unload and the swing: the foot's centre); a stopping plan ends between its last two feet."""
        i_td = len(segs) - 1
        feet = [np.asarray(r0, dtype=float)[:2], np.asarray(nxt, dtype=float)[:2]]
        tau = sum(float(q[2]) for q in segs)               # now to the touchdown on nxt
        vs = []
        for _ in range(more):
            side, v = _other(side), self.v_in(tau)
            T = sum(self.phases(v))
            tau += T
            vs.append(v)
            feet.append(self._footstep(feet[-1], side, 0.0 if (self.v <= 0.0) else self.v_in(tau) * T, tau))
        vs.append(self.v_in(tau))
        for k in range(1, len(feet)):
            T_r, T_u, T_ss = self.phases(vs[k - 1])
            segs.extend(self._shift(self._trail(feet[k - 1], feet[k]), feet[k], T_r, vs[k - 1]))
            if k < len(feet) - 1:
                segs.extend(self._hold(feet[k], T_u + T_ss, vs[k - 1]))
        T_r = self.phases()[0]
        if stopping:
            end = 0.5 * (np.asarray(feet[-2]) + np.asarray(feet[-1]))
            segs.append((feet[-1], end, T_r))
        else:
            end = feet[-1]
        return segs, end, feet[1], i_td

    def _after_touchdown(self, lead, side, trail, rem) -> tuple:
        """The plan from a touchdown on (_plan's return): `side` has landed with its sole centre on lead (2,), the other foot's
        sole centre is trail (2,), and rem seconds of the weight shift are left. The weight shift from the trailing foot's ball
        (_trail) to the landed foot's centre, the landed foot held through the unload and the swing, then the footsteps ahead. One
        computation for the plan after a touchdown (_plan) and for the landing spot before it (start_after_touchdown)."""
        T_r, T_u, T_ss = self.phases()
        L = self.v_in(rem + T_u + T_ss) * (T_r + T_u + T_ss)
        lead = np.asarray(lead, dtype=float)[:2]
        stop = self.stopping()
        segs = self._shift(self._trail(trail, lead), lead, rem) + self._hold(lead, T_u + T_ss)
        nxt = self._footstep(lead, _other(side), 0.0 if stop else L, rem + T_u + T_ss)
        return self._ahead(segs, lead, nxt, _other(side), 0 if stop else int(self.p["walk_preview_steps"]) - 1, stop)

    def start_after_touchdown(self, side, spot, trail, w) -> np.ndarray:
        """The capture point's reference at the touchdown of `side` on spot (2,), the other foot's sole centre trail (2,): where
        the plan rebuilt at that touchdown (_after_touchdown, its whole weight shift left) starts."""
        segs, end, _, _ = self._after_touchdown(spot, side, trail, self.phases()[0])
        return dcm_start(segs, end, w)

    def _plan(self, t, stepper, centres):
        """-> (segments [(from, to, D)], the capture point's end value, the next footstep (2,), the index of the segment that
        ends at the next touchdown). centres: {side: each foot's sole centre (2,)}. The double support's weight shift: the centre of
        pressure moved linearly from the trailing foot's ball (_trail) to the landed foot's centre over the shift's time (phases),
        then held on the landed foot through the unload and the swing. The time left in the present phase is the Stepper's
        (its touchdown time, or its unload's and swing's own clocks)."""
        T_r, T_u, T_ss = self.phases()
        L = self.v * (T_r + T_u + T_ss)
        n_prev = int(self.p["walk_preview_steps"])
        if stepper.state in ("unload", "swing"):
            stance, swing = stepper.stance(), stepper.swing
            if self.pushoff() and stepper.landed == stance and t - stepper.t_touchdown < T_r:
                # item 5d: the pushing-off foot unloads and rolls over its toe's tip inside the weight shift, from where it stood
                trail = self.trail_c if self.trail_c is not None else centres[swing]
                return self._after_touchdown(centres[stance], stance, trail, T_r - (t - stepper.t_touchdown))
            r0 = centres[stance]
            L = self.v_in(stepper._remaining_s(t)) * (T_r + T_u + T_ss)
            nxt = self._footstep(r0, swing, 0.0 if self.closing else L, stepper._remaining_s(t))
            more = 0 if self.closing else (1 if self.stopping() else n_prev - 1)
            return self._ahead(self._hold(r0, stepper._remaining_s(t), roll=self.pushoff() and not self.closing), r0, nxt, swing, more, self.closing or self.stopping())
        if self.steps_taken == 0:
            stance = self.first_stance()
            r0 = centres[stance]
            D = float(self.p["walk_start_shift_s"])
            rem = max(0.0, D - (t - self.t_start))
            segs = [(self._along(self.start, r0, D, rem), r0, rem), (r0, r0, T_u + T_ss)]
            side = _other(stance)
            L = self.v_in(rem + T_u + T_ss) * (T_r + T_u + T_ss)
            return self._ahead(segs, r0, self._footstep(r0, side, L, rem + T_u + T_ss), side, n_prev - 1, self.closing or self.stopping())
        stance = stepper.landed
        self.trail_c = np.asarray(centres[_other(stance)], dtype=float)[:2].copy()
        return self._after_touchdown(centres[stance], stance, centres[_other(stance)], max(0.0, T_r - (t - stepper.t_touchdown)))

    def reference(self, t, stepper, centres, w, xi_meas=None) -> tuple:
        """(the capture point's reference (2,), its rate (2,)) now. During the opening weight shift the recursion's value is
        reached from the measured capture point at the walk's start (xi_meas at the first call) along a quintic over
        walk_start_shift_s: the recursion's own start lies 0.6 of the way to the stance foot, and the law (dcm_gain_per_s 1.5)
        took that jump back too slowly (lateral error 30 mm at lift-off, 11 times that predicted at touchdown)."""
        segs, end, nxt, i_td = self._plan(t, stepper, centres)
        xi = dcm_start(segs, end, w)
        p_now = np.asarray(segs[0][0], dtype=float)[:2]
        vel = w * (xi - p_now)
        if self.steps_taken == 0 and stepper.state == "stand":
            if self.delta0 is None:
                self.delta0 = (np.asarray(xi_meas, dtype=float)[:2] if xi_meas is not None else xi) - xi
            Ts = float(self.p["walk_start_shift_s"])
            u = (t - self.t_start) / Ts
            s, ds = (0.0, 0.0) if u <= 0.0 else (1.0, 0.0) if u >= 1.0 else (u ** 3 * (10 - 15 * u + 6 * u * u), 30 * u * u * (1 - u) ** 2)
            xi = xi + (1.0 - s) * self.delta0
            vel = vel - (ds / Ts) * self.delta0
        self.last = {"xi_ref": xi, "xi_ref_vel": vel, "p_ref": p_now, "next": nxt,
                     "next_yaw": self.spot_yaw(sum(float(q[2]) for q in segs[:i_td + 1])) if self.spin else self.landing_yaw(nxt)}
        return xi, vel

    def learn(self, t, xi, side):
        """M4, at a walking step's touchdown with the capture point xi. (a) walk_miss_gain of what the landing's prediction missed
        along the heading goes into the next predictions (miss, held to walk_miss_max_m): at 1.1 m/s they ran 45 mm ahead of her,
        each foot landed that much too far forward and she walked 14 % slow. (b) At a steady command walk_boost_gain of what the
        last step was slower than it lengthens the planned steps (boost, a share, held to -0.1 .. walk_boost_max)."""
        f, n = self._axes(xi)
        x = float(np.dot(np.asarray(xi, dtype=float)[:2], f))
        # one landing at 1.4 m/s says little about the next (on a floor with bumps they scatter by more than they miss): from
        # walk_roll_full_mps on she learns at walk_miss_gain_fast, except while she slows down, when what she learned at speed must go
        g = self.by_speed("walk_miss_gain", default=0.0)
        if self.slowing() or self.stopping():
            g = float(self.p.get("walk_miss_gain", 0.0))
        if g > 0.0 and self.td_raw is not None:
            cap = float(self.p["walk_miss_max_m"])
            self.miss = min(max(self.miss + g * (x - float(np.dot(self.td_raw, f)) - self.miss), -cap), cap)
        g, out = float(self.p.get("walk_side_gain", 0.0)), LEFT_SIGN[side] * n
        if g > 0.0 and self.td_raw is not None and self.td_first is not None:
            cap = float(self.p["walk_side_max_m"])
            y = float(np.dot(np.asarray(xi, dtype=float)[:2], out))
            self.miss_side = min(max(self.miss_side + g * (y - float(np.dot(self.td_raw, out)) - self.miss_side), -cap), cap)
            self.pull = min(max(self.pull + g * (float(np.dot(self.td_first[1], out)) - y - self.pull), -2.0 * cap), 2.0 * cap)
        g = float(self.p.get("walk_boost_gain", 0.0))
        old, self.last_td = self.last_td, (float(t), x, self.v, np.asarray(xi, dtype=float)[:2].copy())
        if g > 0.0 and old is not None and self.v > 0.0 and old[2] == self.v == self.v_soon():
            gone = x - old[1] if self.track is None else float(np.dot(np.asarray(xi, dtype=float)[:2] - old[3], f))
            got = gone / max(float(t) - old[0], 1e-3)
            aim = self.by_speed("walk_boost_aim", default=1.0)
            self.boost = min(max(self.boost + g * (aim - got / self.v), -0.1), self.by_speed("walk_boost_max"))

    def landing(self, t, stepper, xi, w, centres, stance_R2, spin=None) -> np.ndarray:
        """The swing foot's landing spot (sole centre, world xy): module docstring, items 5 and 5c, clipped to the Stepper's reach
        box. spin: what the body's angular momentum adds to the capture point (2,), or None (nothing)."""
        segs, end, nxt, i_td = self._plan(t, stepper, centres)
        xi_td_plan = dcm_start(segs[i_td + 1:], end, w)
        stance = stepper.stance()
        r0 = np.asarray(centres[stance], dtype=float)[:2]
        T_rem = sum(float(s[2]) for s in segs[:i_td + 1])
        xi = np.asarray(xi, dtype=float)[:2]
        xi_td = r0 + (xi - r0) * math.exp(w * T_rem)
        # M3 pass 5 (item 5c): along the heading the pendulum's value is replaced by the plan's own capture point at the touchdown
        # plus the present error against the reference as the balance law will leave it. The reference now is the plan's value
        # at the touchdown run back to now (the stance foot's centre holds the plan's centre of pressure until then)
        f, n = self._axes(nxt)
        now = xi if spin is None else xi + float(self.p["walk_spin_share"]) * np.asarray(spin, dtype=float)[:2]
        xi_ref = dcm_start(segs[:i_td + 1], xi_td_plan, w)
        e_td = law_carried_error(float(np.dot(now - xi_ref, f)), w, T_rem, self.by_speed("dcm_gain_per_s", "walk_carry_gain_per_s"),
                                 float(self.ball_m) - float(self.p["dcm_cop_margin_m"]))
        xi_td = xi_td + (float(np.dot(xi_td_plan - xi_td, f)) + e_td) * f
        if self.track is not None and spin is not None:
            # on a curve sideways too: her trunk and swinging leg roll and give it back after the touchdown
            xi_td = xi_td + float(self.p.get("walk_turn_spin_share", 0.0)) * math.exp(w * T_rem) * float(np.dot(np.asarray(spin)[:2], n)) * n
        self.td_raw = xi_td.copy()
        if stepper.state == "swing" and (self.td_first is None or self.td_first[0] != stepper.t_lift):
            self.td_first = (stepper.t_lift, xi_td.copy(), w)
        out = LEFT_SIGN[stepper.swing] * n
        xi_td = xi_td + self.roll_share() * (self.miss * f + self.miss_side * out)
        law = str(self.p.get("walk_landing", "mixed"))
        if self.closing or self.v <= 0.0 or law == "consistent":
            # the last step: the plan's own offset (its capture point ends between the feet side by side)
            spot = xi_td + (nxt - xi_td_plan)
        elif law == "touchdown":
            # the spot at which the plan rebuilt at the touchdown (from the landed foot, wbc_walk._plan) starts at the predicted
            # capture point: the reference does not jump at the touchdown. That plan's capture point is affine in the spot (the
            # footsteps after it follow it along the line, and keep their own side of the line), so two probes per axis solve it
            f0 = self.start_after_touchdown(stepper.swing, nxt, r0, w)
            J = np.column_stack([(self.start_after_touchdown(stepper.swing, nxt + 0.1 * e, r0, w) - f0) / 0.1 for e in (f, n)])
            d = np.linalg.solve(J, xi_td - f0)
            spot = nxt + d[0] * f + d[1] * n
        elif law == "along":
            # M3 pass 3: the touchdown law along the heading only, the plan's own offset sideways. Along the heading the footsteps
            # after the spot follow it, and only the trailing foot's share of the rebuilt plan's start stays behind (0.19 to 0.32
            # for a weight shift of 0.14 to 0.26 s): the spot moves 1.2 to 1.5 times the capture point's error and the next plan
            # is the nominal one again. Sideways the later footsteps keep to the line and the first foot's share of the start is
            # about 0.3, so the same solve moved the foot about 3 times the error: pass 2's fall at half the timestep (seed 1:
            # stance widths 0.15, 0.34, 0.40 m in three steps, the reach circle then cut the step to 0.21 m). The start is
            # piecewise linear in the spot (_trail's clip), so a few Newton steps on the measured slope: the first from a probe
            # 1 mm on, the later ones from the last two spots (each try is a whole plan, the walk's dearest computation)
            spot = xi_td + (nxt - xi_td_plan)
            spot = spot + float(np.dot(nxt - spot, f)) * f
            miss = lambda s: float(np.dot(self.start_after_touchdown(stepper.swing, s, r0, w) - xi_td, f))  # noqa: E731
            g0, slope = miss(spot), None
            for _ in range(8):
                if abs(g0) < 1e-10:
                    break
                if slope is None:
                    slope = (miss(spot + 1e-3 * f) - g0) / 1e-3
                d = -g0 / max(slope, 0.1)
                spot, was = spot + d * f, g0
                g0 = miss(spot)
                slope = (g0 - was) / d if abs(d) > 1e-7 else slope
        else:
            # along the line, the offset of steady walking (the brief's): the foot b = L / (e^{wT} - 1) behind the capture point, T
            # the step time (a plan without the double-support ramp has exactly this offset, test_proto_walk.py). Sideways, the
            # plan's own offset. DEVIATIONS, measured on the published walk: the plan's offset both ways (its ramp puts the capture
            # point 43 mm behind the new foot at touchdown at 0.5 m/s) gave 0.17 m steps and 0.26 m/s on all 3 seeds (0.29 m/s at
            # seed 0 with walk_w_com_xy 100 and the slower fold); the brief's sideways offset W / (1 + e^{wT}) (15 mm against the
            # plan's 46 mm) fell sideways within 6 steps on all 3 seeds
            T = step_timing(self.v, self.p)[0]
            E = math.exp(w * T)
            spot = xi_td - (self.v * T / (E - 1.0)) * f + float(np.dot(nxt - xi_td_plan, n)) * n
        g = float(self.p.get("walk_line_gain", 0.0))
        if g > 0.0:
            # item k: a capture point off the plan's line sideways puts the foot a share further off, which turns her back to it
            spot = spot + self.roll_share() * g * float(np.dot(xi_td - xi_td_plan, n)) * n
        if self.pull != 0.0 and not self.closing:
            # item j: a step that will be pulled inward by `pull` starts that much further out, shared as the pendulum shares it
            spot = spot + self.roll_share() * self.pull / (1.0 + math.exp(w * sum(self.phases()))) * out
        if self.track is not None:
            # M5: on a curve the reach box lies along the way from the stance foot to the landing, not along the stance foot: 22 deg
            # apart it cut the outer foot's steps for lack of width
            m = 0.5 * (self.heading_at(r0) + (self.spot_yaw(T_rem) if self.spin else self.heading_at(nxt)))
            stance_R2 = np.array([[math.cos(m), -math.sin(m)], [math.sin(m), math.cos(m)]])
        if stepper.state == "swing" and not self.closing:
            spot = spot + float(stepper.change[0]) * f + float(stepper.change[1]) * out     # the learned changes (wbc_learn)
        local = stance_R2.T @ (spot - r0)
        spot = r0 + stance_R2 @ self.clip_reach(local, stepper.swing, self.reach_p)
        self.last.update({"xi_td": xi_td, "xi_td_plan": xi_td_plan, "landing": spot})
        return spot

    # -------------------------------------------------------------- the Stepper's questions
    def step_due(self, t, stepper):
        """In the stand phase while walking: the side to step with now, or None."""
        if self.steps_taken == 0:
            if not self.stopping() and t - self.t_start >= float(self.p["walk_start_shift_s"]) - 1e-9:
                return _other(self.first_stance())
            return None
        if t - stepper.t_touchdown >= self.phases()[0] - self.tip_s() - 1e-9:
            if self.stopping():
                self.closing = True
            return _other(stepper.landed)
        return None

    def touched(self, t, stepper):
        self.steps_taken += 1
        if self.closing:
            self.active = False
            self.closing = False
