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
  6. Start: the first plan begins with a weight shift (walk_start_shift_s) from the stand point to the first stance foot.
     Stop: when the command is zero at a step's decision, one more step lands beside the stance foot on the line, the plan
     ends between the feet, and at its touchdown the walk hands back to the standing controller.

With a zero command the walker never starts and nothing in the controller changes.
"""
from __future__ import annotations

import math

import numpy as np

SIDES = ("right", "left")
LEFT_SIGN = {"right": -1.0, "left": 1.0}


def _other(side):
    return "left" if side == "right" else "right"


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
    xi = np.asarray(xi_end, dtype=float)[:2].copy()
    for a, b, D in reversed(list(segs)):
        a, b, D = np.asarray(a, dtype=float)[:2], np.asarray(b, dtype=float)[:2], float(D)
        if D <= 1e-9:
            continue
        drift = (b - a) / (w * D)
        xi = a + drift + (xi - b - drift) * math.exp(-w * D)
    return xi


class Walker:
    """The walk's planner (module docstring). Stepper.planner points here; the Stepper asks step_due() in its stand phase,
    landing() for a step's spot and swing_s() for its duration, and tells touched() at each touchdown."""

    def __init__(self, params, rate_hz, clip_reach):
        self.p = params
        self.dt = 1.0 / float(rate_hz)
        self.clip_reach = clip_reach
        self.active = False
        self.path = None                # (x, y, yaw) of the reference path
        self.start = None               # the stand point when the walk began (2,)
        self.t_start = None
        self.width = None               # the stance's width at the start (sole centres, across the heading)
        self.steps_taken = 0
        self.closing = False            # the step under way (or due) is the last one, beside the stance foot
        self.v = 0.0
        self.delta0 = None              # the opening shift's offset of the measured capture point from the plan's (reference)
        self.last = {}

    # -------------------------------------------------------------- the path and the plan's frame
    def _frame(self):
        x, y, yaw = self.path
        f = np.array([math.cos(yaw), math.sin(yaw)])
        return np.array([x, y]), f, np.array([-f[1], f[0]])

    def first_stance(self):
        return _other(str(self.p["walk_first_swing"]))

    def update(self, t, command, stepper, sole, stand_xy):
        """Once per control step, before the Stepper's update. sole: {side: (centre (3,), rotation (3, 3))}; stand_xy: the
        standing controller's stand point."""
        cmd = tuple(float(c) for c in (command if command is not None else (0.0, 0.0, 0.0)))
        v = cmd[0]
        if not self.active:
            if v > 0.0 and stepper.state == "stand":
                fwd = np.mean([np.asarray(sole[s][1])[:2, 0] for s in SIDES], axis=0)
                yaw = math.atan2(fwd[1], fwd[0])
                self.start = np.asarray(stand_xy, dtype=float)[:2].copy()
                self.path = (float(self.start[0]), float(self.start[1]), yaw)
                left = np.array([-math.sin(yaw), math.cos(yaw)])
                self.width = abs(float(np.dot(np.asarray(sole["left"][0])[:2] - np.asarray(sole["right"][0])[:2], left)))
                self.active, self.t_start, self.steps_taken, self.closing = True, float(t), 0, False
                self.delta0 = None
            else:
                return
        self.v = max(0.0, v)
        x, y, yaw = self.path
        c, s = math.cos(yaw), math.sin(yaw)
        self.path = (x + (v * c - cmd[1] * s) * self.dt, y + (v * s + cmd[1] * c) * self.dt, yaw + cmd[2] * self.dt)
        if self.steps_taken == 0 and self.v <= 0.0 and stepper.state == "stand":
            self.active = False                        # the command went back to zero during the weight shift

    # -------------------------------------------------------------- footsteps
    def _footstep(self, after_xy, side, L):
        """The footstep of `side` L further along the line than the point after_xy, walk width / 2 to its side of the line."""
        P, f, n = self._frame()
        u = float(np.dot(np.asarray(after_xy, dtype=float)[:2] - P, f)) + L
        return P + u * f + LEFT_SIGN[side] * 0.5 * self.width * n

    @staticmethod
    def _along(a, b, D, rem):
        """The point of a shift from a to b over D seconds with rem seconds left (where the centre of pressure is now)."""
        a, b = np.asarray(a, dtype=float)[:2], np.asarray(b, dtype=float)[:2]
        u = 1.0 if D <= 1e-9 else min(1.0, max(0.0, 1.0 - rem / D))
        return a + u * (b - a)

    def _unload_s(self, stepper):
        return stepper.unload_s(self.steps_taken > 0)

    def swing_s(self):
        return step_timing(self.v, self.p)[2]

    def _plan(self, t, stepper, centres):
        """-> (segments [(from, to, D)], the capture point's end value, the next footstep (2,), the index of the segment that
        ends at the next touchdown). centres: {side: the centre of pressure's point of each foot (2,)}. The double support's
        weight shift: the centre of pressure moved linearly from the trailing foot to the landed one over T_r (the line's double
        support less the unload), then held on the landed foot through the unload and the swing."""
        T, T_ds, T_ss = step_timing(self.v, self.p)
        L = self.v * T
        T_u = self._unload_s(stepper)
        T_r = max(T_ds - T_u, float(self.p["walk_shift_min_s"]))
        SS = T_u + T_ss
        n_prev = int(self.p["walk_preview_steps"])
        segs = []
        if stepper.state in ("unload", "swing"):
            stance, swing = stepper.stance(), stepper.swing
            rem = stepper._remaining_s(t)
            r0 = centres[stance]
            segs.append((r0, r0, rem))
            nxt = self._footstep(r0, swing, 0.0 if self.closing else L)
            side = swing
            more = 0 if self.closing else (1 if self.v <= 0.0 else n_prev - 1)
        elif self.steps_taken == 0:
            stance = self.first_stance()
            r0 = centres[stance]
            D = float(self.p["walk_start_shift_s"])
            rem = max(0.0, D - (t - self.t_start))
            segs += [(self._along(self.start, r0, D, rem), r0, rem), (r0, r0, SS)]
            side = _other(stance)
            nxt = self._footstep(r0, side, L)
            more = n_prev - 1
        else:
            stance = stepper.landed
            trail = _other(stance)
            r0 = centres[stance]
            rem = max(0.0, T_r - (t - stepper.t_touchdown))
            segs += [(self._along(centres[trail], r0, T_r, rem), r0, rem), (r0, r0, SS)]
            side = trail
            nxt = self._footstep(r0, side, 0.0 if self.v <= 0.0 else L)
            more = 0 if self.v <= 0.0 else n_prev - 1
        i_td = len(segs) - 1
        feet = [r0, nxt]
        for _ in range(more):
            side = _other(side)
            feet.append(self._footstep(feet[-1], side, 0.0 if (self.v <= 0.0) else L))
        for k in range(1, len(feet)):
            segs.append((feet[k - 1], feet[k], T_r))
            if k < len(feet) - 1:
                segs.append((feet[k], feet[k], SS))
        stopping = self.closing or self.v <= 0.0
        if stopping:
            end = 0.5 * (feet[-2] + feet[-1])
            segs.append((feet[-1], end, T_r))
        else:
            end = feet[-1]
        return segs, end, nxt, i_td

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
        self.last = {"xi_ref": xi, "xi_ref_vel": vel, "p_ref": p_now, "next": nxt}
        return xi, vel

    def _ref_after_touchdown(self, stepper, r0, spot, w) -> np.ndarray:
        """The capture point's reference that _plan gives at the touchdown of the swing foot on `spot` (2,), the stance foot's
        centre of pressure point r0 (2,) then the trailing one: the weight shift from r0 to the spot over T_r, the spot held through
        its single support, and walk_preview_steps more footsteps along the line (as _plan builds it in the stand phase)."""
        T, T_ds, T_ss = step_timing(self.v, self.p)
        L = self.v * T
        T_u = self._unload_s(stepper)
        T_r = max(T_ds - T_u, float(self.p["walk_shift_min_s"]))
        SS = T_u + T_ss
        spot = np.asarray(spot, dtype=float)[:2]
        segs = [(r0, spot, T_r), (spot, spot, SS)]
        feet = [spot]
        side = stepper.swing
        for _ in range(int(self.p["walk_preview_steps"])):
            side = _other(side)
            feet.append(self._footstep(feet[-1], side, L))
        for k in range(1, len(feet)):
            segs.append((feet[k - 1], feet[k], T_r))
            if k < len(feet) - 1:
                segs.append((feet[k], feet[k], SS))
        return dcm_start(segs, feet[-1], w)

    def landing(self, t, stepper, xi, w, centres, stance_R2) -> np.ndarray:
        """The swing foot's landing spot (sole centre, world xy): module docstring, item 5, clipped to the Stepper's reach box."""
        segs, end, nxt, i_td = self._plan(t, stepper, centres)
        xi_td_plan = dcm_start(segs[i_td + 1:], end, w)
        stance = stepper.stance()
        r0 = np.asarray(centres[stance], dtype=float)[:2]
        T_rem = sum(float(s[2]) for s in segs[:i_td + 1])
        xi_td = r0 + (np.asarray(xi, dtype=float)[:2] - r0) * math.exp(w * T_rem)
        law = str(self.p.get("walk_landing", "mixed"))
        if self.closing or self.v <= 0.0 or law == "consistent":
            # the last step: the plan's own offset (its capture point ends between the feet side by side)
            spot = xi_td + (nxt - xi_td_plan)
        elif law == "touchdown":
            # the spot at which the plan rebuilt at the touchdown (from the landed foot, wbc_walk._plan) starts at the predicted
            # capture point: the reference does not jump at the touchdown. That plan's capture point is affine in the spot (the
            # footsteps after it follow it along the line, and keep their own side of the line), so two probes per axis solve it
            _, f, n = self._frame()
            f0 = self._ref_after_touchdown(stepper, r0, nxt, w)
            J = np.column_stack([(self._ref_after_touchdown(stepper, r0, nxt + 0.1 * e, w) - f0) / 0.1 for e in (f, n)])
            d = np.linalg.solve(J, xi_td - f0)
            spot = nxt + d[0] * f + d[1] * n
        else:
            # along the line, the offset of steady walking (the brief's): the foot b = L / (e^{wT} - 1) behind the capture point, T
            # the step time (a plan without the double-support ramp has exactly this offset, test_proto_walk.py). Sideways, the
            # plan's own offset. DEVIATIONS, measured on the published walk: the plan's offset both ways (its ramp puts the capture
            # point 43 mm behind the new foot at touchdown at 0.5 m/s) gave 0.17 m steps and 0.26 m/s on all 3 seeds (0.29 m/s at
            # seed 0 with walk_w_com_xy 100 and the slower fold); the brief's sideways offset W / (1 + e^{wT}) (15 mm against the
            # plan's 46 mm) fell sideways within 6 steps on all 3 seeds
            T = step_timing(self.v, self.p)[0]
            E = math.exp(w * T)
            _, f, n = self._frame()
            spot = xi_td - (self.v * T / (E - 1.0)) * f + float(np.dot(nxt - xi_td_plan, n)) * n
        local = stance_R2.T @ (spot - r0)
        spot = r0 + stance_R2 @ self.clip_reach(local, stepper.swing, self.p)
        self.last.update({"xi_td": xi_td, "xi_td_plan": xi_td_plan, "landing": spot})
        return spot

    # -------------------------------------------------------------- the Stepper's questions
    def step_due(self, t, stepper):
        """In the stand phase while walking: the side to step with now, or None."""
        T, T_ds, T_ss = step_timing(self.v, self.p)
        if self.steps_taken == 0:
            if self.v > 0.0 and t - self.t_start >= float(self.p["walk_start_shift_s"]) - 1e-9:
                return str(self.p["walk_first_swing"])
            return None
        T_r = max(T_ds - self._unload_s(stepper), float(self.p["walk_shift_min_s"]))
        if t - stepper.t_touchdown >= T_r - 1e-9:
            if self.v <= 0.0:
                self.closing = True
            return _other(stepper.landed)
        return None

    def touched(self, t, stepper):
        self.steps_taken += 1
        if self.closing:
            self.active = False
            self.closing = False
