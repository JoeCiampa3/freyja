"""
wbc_step: the stepping machinery of the whole-body controller (sim/controllers/wbc.py, version 2): when to step, with which
foot, where to put it, the path it swings along, and the contact phases of a step. Pure numpy; no MuJoCo, no files. Written to
be reused by walking (M3): a walk will feed Stepper its own step requests and landing spots; the phases, the swing trajectory
and the placement limits stay.

The linear inverted pendulum (wbc_balance.py): the capture point xi = c + c' / w obeys xi' = w (xi - p), p the centre of
pressure. With p held, xi(T) = p + (xi(0) - p) e^(w T) (capture_point_after). A step is needed when the balance law cannot keep
xi inside the support area with the centre of pressure it is allowed: xi outside the feet's hull shrunk by the balance margin by
more than step_trigger_m. The landing spot is the capture point predicted at touchdown, with the stance foot's centre of pressure
held at the point of its (shrunk) sole nearest to xi, moved step_capture_offset_m further along and step_capture_lateral_m further
out (so xi lands inside the new sole, not on its edge), then clipped to the reach box in the stance foot's frame: step_reach_forward_m ahead,
step_reach_back_m behind, and between step_width_min_m and step_width_max_m to the swing foot's own side (the feet never land on
or across each other), and to at most step_reach_m from the stance sole's centre (the legs' reach, shortened along the stance
foot; a step wider than that circle keeps step_reach_side_m along it).

Phases (Stepper.state):
  stand   both feet in support; the balance law aims at the stand point between them. A step begins when xi is outside the
          hull by more than step_trigger_m and further out than at the last update, and a step is feasible (choose: a stance
          foot within step_stance_reach_m of xi and a landing spot clipped by at most step_capture_tolerance_m; of those, the swing foot whose landing spot needs the least clipping; within
          step_choice_tie_m, choose_swing's rule).
  unload  both feet in support, the swing foot's force ceiling ramped to zero over step_unload_s; the balance law works on the
          stance foot alone. The foot lifts at once when the floor carries less than step_liftoff_n of it (M2 session 2 pass 2:
          above the gate's 31.9 N contact line, so the line is crossed while the foot accelerates up, not while it creeps
          through it), at the latest at step_unload_max_s. A walking step (M3 pass 3) unloads for the walk's plan's time
          (wbc_walk.Walker.phases) and lifts when that time is up, whatever the floor carries.
  squaring after a capture step the trailing foot is brought beside the landed one once the landed foot holds the capture
          point with its sole shrunk by step_square_hold_margin_m, or once the squared stance contains the predicted capture
          point (contain_spot); its landing spot is the squared one moved only as far as that needs, and its touchdown leaves
          nothing pending. A later step that is not a squaring step goes to the nearest spot whose stance contains the predicted
          capture point step_contain_margin_m inside, when the reach box allows one, else to the capture spot.
  swing   the swing foot out of support (its floor forces are zero in the QP), tracking SwingTrajectory to the landing spot, which
          is predicted again every update until step_retarget_until of the swing. Touchdown is sensed: the swing foot's floor force
          above step_touchdown_n after step_touchdown_after of the swing. Then stand again, the landed foot's force ceiling ramped up
          over step_load_s, and no new step for step_min_double_support_s.
"""
from __future__ import annotations

import math

import numpy as np

SIDES = ("right", "left")
LEFT_SIGN = {"right": -1.0, "left": 1.0}


# ------------------------------------------------------------------------------ the capture point and the step placement

def capture_point_after(xi, cop, omega, T) -> np.ndarray:
    """The capture point after T seconds with the centre of pressure held at cop (linear inverted pendulum)."""
    xi, cop = np.asarray(xi, dtype=float), np.asarray(cop, dtype=float)
    return cop + (xi - cop) * math.exp(float(omega) * max(0.0, float(T)))


def capture_offset(v_local, params) -> np.ndarray:
    """The landing sole's centre relative to the predicted capture point (stance foot's frame), M2 pass 5: along the capture
    point's velocity at touchdown v_local, sized step_capture_lead_s x its speed (how far it runs on while the landed foot takes
    the load), at least step_capture_offset_m, cut back along that direction to the box step_capture_max_along_m (fore-aft) by
    step_capture_max_side_m (sideways), so that xi lands inside the new sole on the side it comes from, with the sole ahead of it
    on the side it is still moving toward."""
    v = np.asarray(v_local, dtype=float)[:2]
    sp = float(np.linalg.norm(v))
    if sp < 1e-9:
        return np.zeros(2)
    d = v / sp
    L = max(float(params["step_capture_offset_m"]), float(params["step_capture_lead_s"]) * sp)
    L = min(L, float(params["step_capture_max_along_m"]) / max(abs(d[0]), 1e-12),
            float(params["step_capture_max_side_m"]) / max(abs(d[1]), 1e-12))
    return L * d


def place_step(stance_xy, R2, swing, xi_target, params, xi_vel=None) -> np.ndarray:
    """The landing spot (the swing sole's centre, world xy) for a predicted capture point xi_target. R2: the stance foot's heading
    (2 x 2, columns forward and left). In the stance foot's frame the spot is xi_target moved further along, step_capture_offset_m
    ahead of it for a step ahead, step_capture_offset_back_m behind it for a step back (the capture point runs on further during a
    backward swing and the heel is short), and step_capture_lateral_m further out to the swing foot's own side,
    so that xi lands inside the new sole both ways; then clipped to the reach box (module docstring)."""
    c = np.asarray(stance_xy, dtype=float)[:2]
    R2 = np.asarray(R2, dtype=float)
    s = LEFT_SIGN[swing]
    local = R2.T @ (np.asarray(xi_target, dtype=float)[:2] - c)
    if xi_vel is not None and float(params.get("step_capture_lead_s", 0.0)) > 0.0:
        # M2 pass 5: along the capture point's motion (capture_offset)
        off = capture_offset(R2.T @ np.asarray(xi_vel, dtype=float)[:2], params)
        # ... but at least step_capture_lateral_min_m out to the swing foot's side: the capture point drifts out further than the
        # prediction late in the swing and while the landed foot takes the load (M2 pass 5, b04e5d18 held-5: a forward step with
        # 24 mm planned, xi 33 to 60 mm out of the landed sole's centre line 0.15 to 0.45 s after touchdown, fall)
        off[1] = s * max(s * off[1], float(params.get("step_capture_lateral_min_m", 0.0)))
        local = local + off
    else:
        if local[0] >= 0.0:
            local[0] += float(params["step_capture_offset_m"])
        else:
            local[0] -= float(params.get("step_capture_offset_back_m", params["step_capture_offset_m"]))
        local[1] += s * float(params["step_capture_lateral_m"])
    if local[0] > 0.0 and "step_width_min_ahead_m" in params:
        # memo 129m: ahead of the stance foot the least width falls evenly to step_width_min_ahead_m, reached step_width_ahead_at_m
        # ahead: at 0.15 m a step across her front landed 40 mm short of the capture point's side and she stood on the edge of her
        # two soles (7f091f53 held-2, a fall). Soles that still overlap lengthwise keep 20 mm between them
        w0, w1 = float(params["step_width_min_m"]), float(params["step_width_min_ahead_m"])
        u = min(1.0, float(local[0]) / float(params["step_width_ahead_at_m"]))
        params = dict(params, step_width_min_m=min(w0, w0 + u * (w1 - w0)))
    return c + R2 @ clip_reach(local, swing, params)


def clip_reach(local, swing, params) -> np.ndarray:
    """A landing spot in the stance foot's frame (2,) clipped to the reach box (module docstring)."""
    s = LEFT_SIGN[swing]
    local = np.array(local, dtype=float)
    local[1] = s * min(max(s * local[1], float(params["step_width_min_m"])), float(params["step_width_max_m"]))
    local[0] = min(max(local[0], -float(params["step_reach_back_m"])), float(params["step_reach_forward_m"]))
    # the leg's reach: at most step_reach_m from the stance sole's centre, shortened along the stance foot (the width is kept). M2
    # pass 3: a 451 mm diagonal step left both legs straight and the QP without authority over the centre of mass. A wide step
    # keeps step_reach_side_m along the foot whatever its width (M3 session 2: stepping straight out she needs 0.55 m of width
    # and 35 mm along the foot; a forward step only 20 mm longer than the circle falls)
    reach = float(params.get("step_reach_m", math.inf))
    ahead = max(math.sqrt(max(0.0, reach * reach - local[1] * local[1])), float(params.get("step_reach_side_m", 0.0)))
    local[0] = min(max(local[0], -ahead), ahead)
    return local


def hull_depth(p, hull) -> tuple:
    """How far p lies inside a counter-clockwise convex polygon (negative outside): its least distance to an edge's line, and
    that edge's outward unit normal. -> (depth, normal (2,))."""
    p = np.asarray(p, dtype=float)[:2]
    best, nrm = math.inf, np.zeros(2)
    for i in range(len(hull)):
        a, b = np.asarray(hull[i], dtype=float), np.asarray(hull[(i + 1) % len(hull)], dtype=float)
        e = b - a
        L = float(np.linalg.norm(e))
        if L < 1e-12:
            continue
        d = float(e[0] * (p[1] - a[1]) - e[1] * (p[0] - a[0])) / L
        if d < best:
            best, nrm = d, np.array([e[1], -e[0]]) / L
    return best, nrm


def choose_swing(feet_xy: dict, R2, xi) -> str:
    """The foot to step with: the one on the capture point's side when xi is outside the feet sideways (step out, never across),
    otherwise the one further from xi (the other keeps the centre of pressure nearest to where it is needed)."""
    R2 = np.asarray(R2, dtype=float)
    xi = np.asarray(xi, dtype=float)[:2]
    y = {s: float((R2.T @ np.asarray(feet_xy[s], dtype=float)[:2])[1]) for s in SIDES}
    yx = float((R2.T @ xi)[1])
    if yx > y["left"]:
        return "left"
    if yx < y["right"]:
        return "right"
    d = {s: float(np.linalg.norm(xi - np.asarray(feet_xy[s], dtype=float)[:2])) for s in SIDES}
    return "right" if d["right"] > d["left"] else "left"


def toe_off(hip_xy, ankle_xy, fwd_xy, active, on_m, off_m, xi_ahead=math.inf, xi_min=0.0) -> bool:
    """Whether a support foot rolls on the ball of its sole (heel lifted, M2 session 2): its ankle at least on_m behind its own
    hip along the foot's forward direction fwd_xy (a trailing leg in a stagger or before push-off), and the capture point at
    least xi_min ahead of its front edge (xi_ahead: how far it is, along fwd_xy; its heel is not needed for support); once
    rolling, until it is less than off_m behind or the capture point is no longer ahead of the edge (hysteresis)."""
    f = np.asarray(fwd_xy, dtype=float)[:2]
    f = f / max(float(np.linalg.norm(f)), 1e-12)
    behind = float(np.dot(np.asarray(hip_xy, dtype=float)[:2] - np.asarray(ankle_xy, dtype=float)[:2], f))
    if active:
        return behind >= float(off_m) and float(xi_ahead) > 0.0
    return behind >= float(on_m) and float(xi_ahead) >= float(xi_min)


# ------------------------------------------------------------------------------ the swing trajectory

def _quintic(x0, v0, a0, x1, D, v1=0.0):
    """Coefficients (6, k) of the quintic from (x0, v0, a0) to (x1, v1, 0) over D seconds."""
    x0, v0, a0, x1, v1 = (np.asarray(a, dtype=float) for a in (x0, v0, a0, x1, v1))
    D = max(float(D), 1e-9)
    h = x1 - x0 - v0 * D - 0.5 * a0 * D * D
    # c3, c4, c5 from the three end conditions (position, velocity and acceleration at D)
    A = np.array([[D ** 3, D ** 4, D ** 5], [3 * D ** 2, 4 * D ** 3, 5 * D ** 4], [6 * D, 12 * D ** 2, 20 * D ** 3]])
    rhs = np.vstack([h, v1 - v0 - a0 * D, -a0])
    c345 = np.linalg.solve(A, rhs.reshape(3, -1))
    return np.vstack([x0.reshape(1, -1), v0.reshape(1, -1), 0.5 * a0.reshape(1, -1), c345])


def _eval(coef, t0, t1, t):
    """(x, v, a) of a quintic segment that starts at t0 and holds its end value after t1."""
    s = min(max(t, t0), t1) - t0
    c = coef
    x = c[0] + c[1] * s + c[2] * s ** 2 + c[3] * s ** 3 + c[4] * s ** 4 + c[5] * s ** 5
    if t >= t1:
        return x, np.zeros_like(x), np.zeros_like(x)
    v = c[1] + 2 * c[2] * s + 3 * c[3] * s ** 2 + 4 * c[4] * s ** 3 + 5 * c[5] * s ** 4
    a = 2 * c[2] + 6 * c[3] * s + 12 * c[4] * s ** 2 + 20 * c[5] * s ** 3
    return x, v, a


QUINTIC_PEAK_ACC = 10.0 / math.sqrt(3.0)   # a rest-to-rest quintic over distance d in time T peaks at this x d / T^2


def _smooth5(u) -> tuple:
    """The quintic ramp s(u) = 10 u^3 - 15 u^4 + 6 u^5 on [0, 1] (0 before, 1 after) and its first two derivatives in u."""
    u = float(u)
    if u <= 0.0:
        return 0.0, 0.0, 0.0
    if u >= 1.0:
        return 1.0, 0.0, 0.0
    return u ** 3 * (10.0 - 15.0 * u + 6.0 * u * u), 30.0 * u * u * (1.0 - u) ** 2, 60.0 * u * (1.0 - u) * (1.0 - 2.0 * u)


_CURVES = {}


def _knee_curve(params):
    """The human knee curve of the params (swing_knee_curve_phase, swing_knee_curve_deg), a monotone cubic (PCHIP) in the stride
    phase, cached."""
    key = (tuple(params["swing_knee_curve_phase"]), tuple(params["swing_knee_curve_deg"]))
    if key not in _CURVES:
        from scipy.interpolate import PchipInterpolator
        f = PchipInterpolator(np.asarray(key[0], dtype=float), np.radians(np.asarray(key[1], dtype=float)))
        _CURVES[key] = (f, f.derivative(), f.derivative(2), float(key[0][int(np.argmax(key[1]))]))
    return _CURVES[key]


def swing_knee_scale(step_m, params) -> float:
    """The swing knee profile's amplitude for a step of step_m (horizontal, lift-off to landing): its length over the human step
    the curve comes from (swing_knee_ref_step_m), at least swing_knee_scale_min and at most 1."""
    return min(1.0, max(float(params["swing_knee_scale_min"]), float(step_m) / float(params["swing_knee_ref_step_m"])))


def swing_knee_profile(tau, T_pre, T_swing, k_base, scale, params) -> tuple:
    """The swing knee's flexion target (M2 session 3 pass 5) tau seconds after lift-off (negative during the pre-swing): the human
    curve's flexion over the straightest stance knee (memo 131, swing_knee_curve_*) times `scale`, added to k_base (rad, the knee
    when the unload began). The curve's pre-swing (swing_knee_heel_lift_phase to swing_knee_toe_off_phase) is mapped onto the
    T_pre seconds before lift-off, its swing (toe-off to heel strike, phase 1) onto the T_swing seconds after; held outside. After
    the curve's peak the target never goes below swing_knee_land_deg (the landing knee). -> (angle, rate, acceleration) in rad,
    rad/s and rad/s^2."""
    f, df, ddf, ph_pk = _knee_curve(params)
    hl, to = float(params["swing_knee_heel_lift_phase"]), float(params["swing_knee_toe_off_phase"])
    tau = float(tau)
    if tau < 0.0:
        rate = (to - hl) / max(float(T_pre), 1e-6)
    else:
        rate = (1.0 - to) / max(float(T_swing), 1e-6)
    ph = to + tau * rate
    if ph < hl or ph > 1.0:
        ph, rate = min(max(ph, hl), 1.0), 0.0
    a = float(scale)
    k, dk, ddk = float(k_base) + a * float(f(ph)), a * float(df(ph)) * rate, a * float(ddf(ph)) * rate * rate
    land = math.radians(float(params["swing_knee_land_deg"]))
    if ph >= ph_pk and k < land:
        return land, 0.0, 0.0
    return k, dk, ddk


def swing_fold_knee(tau, k0, params) -> tuple:
    """The catch step's knee fold (M2 session 3 pass 8, pre-swing off): tau seconds after lift-off, a quintic from the knee's angle
    at lift-off k0 (rad) to swing_fold_knee_deg over swing_fold_s, then held; a knee already further bent is held where it is. A
    straight leg cannot raise its foot (the knee's vertical Jacobian at the sole is about zero), so the knee leads and the foot
    rises with it. -> (angle, rate, acceleration) in rad, rad/s and rad/s^2."""
    k0 = float(k0)
    kf = max(math.radians(float(params["swing_fold_knee_deg"])), k0)
    Tf = float(params["swing_fold_s"])
    s, ds, dds = _smooth5(float(tau) / Tf)
    return k0 + (kf - k0) * s, (kf - k0) * ds / Tf, (kf - k0) * dds / (Tf * Tf)


def swing_knee_weight_share(phase, params) -> float:
    """The share of w_swing_knee the swing knee's task has at `phase` of the swing: 1 until swing_knee_release_from, falling
    smoothly to 0 at swing_knee_release_share. Released, the knee is the swing foot task's for the landing."""
    a, b = float(params["swing_knee_release_from"]), float(params["swing_knee_release_share"])
    return 1.0 - _smooth5((float(phase) - a) / max(b - a, 1e-9))[0]


def swing_duration(distance_m, params) -> float:
    """The swing's duration: step_swing_s, or longer when the horizontal path (rest to rest, over the share of the swing between
    step_horizontal_start_share and step_horizontal_share) would otherwise accelerate the foot faster than step_swing_acc_mps2
    (0: no such bound). The swing leg is about a sixth of her mass, so its acceleration reacts on the body at about a sixth."""
    T = float(params["step_swing_s"])
    a = float(params.get("step_swing_acc_mps2", 0.0))
    share = float(params["step_horizontal_share"]) - float(params["step_horizontal_start_share"])
    if a > 0.0 and share > 0.0:
        T = max(T, math.sqrt(QUINTIC_PEAK_ACC * max(float(distance_m), 0.0) / a) / share)
    return T


class SwingTrajectory:
    """The swing sole centre's path, time from lift-off. Vertical: up to clearance_m above the higher of the two ends by half the
    swing, starting upward at lift_acc_mps2 (the foot leaves the floor at once), then down to the end height at the swing's end,
    at rest (quintics). Horizontal: held until horizontal_start_share of the swing (a leg that pushes forward while its foot is
    still on the floor pushes the floor instead), then rest to rest (quintic) until horizontal_share. After the swing it keeps
    descending at touchdown_speed_mps until the floor is felt. retarget(t, xy) moves the horizontal end and keeps position,
    velocity and acceleration continuous at t."""

    def __init__(self, p0, p1, *, duration_s, clearance_m, horizontal_share, horizontal_start_share=0.0, lift_acc_mps2=0.0,
                 touchdown_speed_mps=0.1):
        self.p0, self.p1 = np.asarray(p0, dtype=float).copy(), np.asarray(p1, dtype=float).copy()
        self.T = float(duration_s)
        self.Th = float(horizontal_share) * self.T
        self.Ts = float(horizontal_start_share) * self.T
        self.v_td = float(touchdown_speed_mps)
        self.h = (self.Ts, self.Th, _quintic(self.p0[:2], np.zeros(2), np.zeros(2), self.p1[:2], self.Th - self.Ts))
        apex = max(self.p0[2], self.p1[2]) + float(clearance_m)
        self.up = _quintic([self.p0[2]], [0.0], [float(lift_acc_mps2)], [apex], self.T / 2)
        self.down = _quintic([apex], [0.0], [0.0], [self.p1[2]], self.T / 2)
        self.land = None               # (start, quintic): the vertical after restart(), to the end height at the swing's end

    def sample(self, t) -> tuple:
        """(position (3,), velocity (3,), acceleration (3,)) at t seconds after lift-off."""
        t = float(t)
        t0, t1, c = self.h
        xy, vxy, axy = _eval(c, t0, t1, t)
        if t < t0:
            vxy, axy = np.zeros(2), np.zeros(2)
        if self.land is not None and self.land[0] <= t <= self.T:
            z, vz, az = _eval(self.land[1], self.land[0], self.T + 1e-9, t)
        elif t < self.T / 2:
            z, vz, az = _eval(self.up, 0.0, self.T / 2, t)
        elif t <= self.T:
            z, vz, az = _eval(self.down, self.T / 2, self.T, t)
        else:
            z, vz, az = np.array([self.p1[2] - self.v_td * (t - self.T)]), np.array([-self.v_td]), np.zeros(1)
        return np.concatenate([xy, z]), np.concatenate([vxy, vz]), np.concatenate([axy, az])

    def retarget(self, t, xy):
        """A new horizontal end; no effect once the horizontal motion has ended."""
        t = float(t)
        if t >= self.Th:
            return
        xy = np.asarray(xy, dtype=float)[:2]
        if t < self.Ts:
            self.h = (self.Ts, self.Th, _quintic(self.p0[:2], np.zeros(2), np.zeros(2), xy, self.Th - self.Ts))
        else:
            x, v, a = _eval(self.h[2], self.h[0], self.h[1], t)
            self.h = (t, self.Th, _quintic(x, v, a, xy, self.Th - t))
        self.p1[:2] = xy

    def restart(self, t, pos, vel):
        """M2 session 3 pass 8 (the catch step's hand-over from the knee's fold to this trajectory): start again from the foot's
        measured position pos (3,) and velocity vel (3,) at t. Horizontally to the same landing spot by the same end of the
        horizontal motion (held where it is until horizontal_start_share when t is before it); vertically one quintic to the end
        height at the swing's end, arriving at touchdown_speed_mps downward (the speed kept after the end), so the foot meets the
        floor on time instead of creeping to it from rest."""
        t = float(t)
        pos, vel = np.asarray(pos, dtype=float), np.asarray(vel, dtype=float)
        if t < self.Ts:
            self.p0[:2] = pos[:2]
            self.h = (self.Ts, self.Th, _quintic(pos[:2], np.zeros(2), np.zeros(2), self.p1[:2], self.Th - self.Ts))
        elif t < self.Th:
            self.h = (t, self.Th, _quintic(pos[:2], vel[:2], np.zeros(2), self.p1[:2], self.Th - t))
        if t < self.T:
            self.land = (t, _quintic([pos[2]], [vel[2]], [0.0], [self.p1[2]], self.T - t, [-self.v_td]))

    @property
    def target(self) -> np.ndarray:
        return self.p1.copy()


# ------------------------------------------------------------------------------ the contact phases

def _heading2(R3) -> np.ndarray:
    """The 2 x 2 heading (forward, left) of a foot's rotation matrix, from its forward axis on the floor."""
    f = np.asarray(R3, dtype=float)[:2, 0].copy()
    f /= max(np.linalg.norm(f), 1e-12)
    return np.array([[f[0], -f[1]], [f[1], f[0]]])


class Stepper:
    """The contact-phase machine (module docstring). update() is called once per control step with what the controller senses
    and knows; support(), force_ceiling() and the swing fields say what the QP does with each foot."""

    def __init__(self, params, hull_of, clip_to):
        """hull_of(points (n, 2)) -> convex hull; clip_to(p, hull) -> nearest point of the hull (wbc_balance's)."""
        p = params
        self.p = p
        self.enabled = bool(p.get("step_enabled", False))
        self._shared = None                     # shared_hull
        self.hull_of, self.clip_to = hull_of, clip_to
        self.state = "stand"
        self.swing = None              # the side stepping, in unload and swing
        self.traj = None
        self.T_swing = float(p.get("step_swing_s", 0.0))   # the current swing's planned duration (swing_duration)
        self.late = 0.0                # M4: how late the walk's landings have come, s (_learn_late)
        self.last_late = 0.0           # how late the walk's last landing came, s
        self.tune = None               # the learned changes (wbc_learn): tune(side) -> (ahead m, outward m, swing share), asked at each lift-off ...
        self.change = np.zeros(3)      # ... and what it said for the swing under way
        self.t_phase = 0.0             # when the current phase began (a swing: its clock, held while the toe's tip holds)
        self.t_lift = 0.0              # the current swing's lift-off
        self.t_unload = -math.inf      # the current (or last) unload's start
        self.t_touchdown = -math.inf
        self.landed = None
        self.steps = 0
        self.events = []               # [(t, what, side)]: unload, lift, touchdown
        self.xi_td = None              # the last predicted capture point at touchdown
        self.out_prev = math.inf       # how far outside the hull the capture point was at the last update (none yet: not moving out)
        self.cop_prev = math.inf       # how far outside the min-share hull the capture point was at the last update
        self.share = float(p.get("support_min_share", 0.0))
        self.nominal = None            # {swing side: its sole centre in the other foot's frame (2,)} at the start: "under the hip"
        self.held = False              # the current step only puts the foot back (the stance foot holds the capture point)
        self.square_pending = None     # after a capture step: the landed foot, until the trailing foot steps (M2 pass 5)
        self.squaring = False          # the current step brings the trailing foot beside the landed one (M2 session 2 pass 2)
        self.half = None               # {side: the sole's half sizes (2,)} (set_nominal)
        self.sole_centre = None        # {side: the true sole centre (3,)}, set by the controller each update (_start)
        self.rolling = {}              # {side: whether the foot rolls on its ball}, set by the controller each update
        self.T_unload = float(p.get("step_unload_s", 0.0))   # the current unload's duration (begin_unload)
        # M3 pass 1: the walk's planner (wbc_walk.Walker), set by the controller. While it is active it decides when to step and
        # with which foot (step_due), where to land (landing) and how long the swing takes (swing_s); inactive, nothing changes
        self.planner = None
        # M3 pass 5: what the body's angular momentum adds to the capture point (2,) (wbc_balance.angular_momentum_shift), set
        # by the controller each update while she walks, else None. Only a walking step's landing reads it (predict_target)
        self.spin = None

    def walking(self) -> bool:
        return self.planner is not None and bool(self.planner.active)

    # -------------------------------------------------------------- what the QP does with each foot
    def support(self) -> dict:
        return {s: not (self.state == "swing" and s == self.swing) for s in SIDES}

    def stance(self):
        return None if self.swing is None else ("left" if self.swing == "right" else "right")

    def force_ceiling(self, t) -> dict:
        """The share of the QP's normal-force ceiling each foot may use: the swing foot's falls to zero while it unloads, a landed
        foot's rises from step_load_floor to 1 over step_load_s."""
        out = {s: 1.0 for s in SIDES}
        if self.state == "unload":
            T = self.T_unload
            out[self.swing] = max(0.0, 1.0 - (t - self.t_phase) / T) if T > 0 else 0.0
        elif self.landed is not None:
            T, lo = float(self.p["step_load_s"]), float(self.p["step_load_floor"])
            if T > 0 and t - self.t_touchdown < T:
                out[self.landed] = lo + (1.0 - lo) * (t - self.t_touchdown) / T
        return out

    def balance_feet(self) -> tuple:
        """The feet the balance law may put the centre of pressure on."""
        return SIDES if self.state == "stand" else (self.stance(),)

    def min_load_share(self) -> dict:
        """The share of her weight each foot must carry in the QP's plan: support_min_share for both feet in double support (a
        support foot is loaded or in the air, never in between), none while one foot unloads or swings."""
        return {s: (self.share if self.state == "stand" else 0.0) for s in SIDES}

    def contact_shrink(self, t) -> dict:
        """Per foot, the factor its contact points are drawn toward its ankle's projection by: an unloading foot's equals its force
        ceiling, so that its centre of pressure (and the floor's moment about its ankle) goes to zero with its load."""
        out = {s: 1.0 for s in SIDES}
        if self.state == "unload":
            out[self.swing] = self.force_ceiling(t)[self.swing]
        return out

    def balance_hull(self, feet, margin_m) -> np.ndarray:
        """The polygon the balance law clips the centre of pressure to: in double support the min-share hull (both feet keep
        support_min_share), else the stance foot's sole; each sole shrunk by margin_m."""
        if self.state == "stand" and self.share > 0.0:
            return self.shared_hull(feet, margin_m)
        return self.hull_of(feet_points(feet, self.balance_feet(), margin_m))

    def shared_hull(self, feet, margin_m) -> np.ndarray:
        """min_share_hull of these feet, kept for the next question about the same ones (the balance law asks again)."""
        if self._shared is None or self._shared[0] is not feet or self._shared[1] != (margin_m, self.share):
            self._shared = (feet, (margin_m, self.share), min_share_hull(feet, margin_m, self.share, self.hull_of))
        return self._shared[2]

    def aim_goal(self, feet, stand_xy) -> np.ndarray:
        """Where the standing aim goes (M2 pass 5): the landed foot's sole centre while a squaring step is pending after a capture
        step (the weight shifts onto it until it holds the capture point alone), else the stand point stand_xy."""
        if self.square_pending is not None:
            return np.asarray(feet[self.square_pending][0], dtype=float)[:2].copy()
        return np.asarray(stand_xy, dtype=float)[:2].copy()

    def set_nominal(self, feet):
        """Remember the stance at the start: each foot's sole centre in the other foot's frame (where a foot that only has to get
        out of the way and back is put down again)."""
        self.nominal = {}
        self.half = {s: np.asarray(feet[s][2], dtype=float).copy() for s in SIDES}
        for s in SIDES:
            st = "left" if s == "right" else "right"
            self.nominal[s] = _heading2(feet[st][1]).T @ (np.asarray(feet[s][0], dtype=float)[:2] - np.asarray(feet[st][0], dtype=float)[:2])

    def light_foot(self, cop, feet):
        """The foot a centre of pressure leaves light: the share of the load on each foot when cop lies between the two sole
        centres, split by its projection on the line between them. -> (side, its share)."""
        cr, cl = (np.asarray(feet[s][0], dtype=float)[:2] for s in SIDES)
        d = cl - cr
        x = min(1.0, max(0.0, float(np.dot(np.asarray(cop, dtype=float)[:2] - cr, d) / max(float(np.dot(d, d)), 1e-12))))
        return ("right", 1.0 - x) if x >= 0.5 else ("left", x)

    # -------------------------------------------------------------- the phases
    def _remaining_s(self, t) -> float:
        T_u, T_s = self.T_unload, float(self.p["step_swing_s"])
        if self.walking():
            T_s = max(T_s, float(self.planner.swing_s()))
        if self.state == "unload":
            return max(0.0, T_u - (t - self.t_phase)) + T_s
        return max(0.0, self.T_swing - (t - self.t_phase))

    def predict_target(self, t, xi, omega, feet, margin_m, swing=None) -> np.ndarray:
        """The landing spot for a swing of `swing` (default: the current one): the capture point predicted at touchdown with the
        other foot's centre of pressure held at the point of its shrunk sole nearest to xi, placed and clipped (place_step)."""
        swing = swing or self.swing
        st = "left" if swing == "right" else "right"
        c, R = feet[st][0], feet[st][1]
        if self.walking() and swing == self.swing:
            # M3 pass 1: a walking step lands where the walk's plan puts it, adjusted from the measured capture point.
            # M3 pass 3: the plan is given the true sole centres (a rolling foot's `feet` entry is its toe strip)
            centres = {s: self._centre(s, feet)[:2] for s in SIDES}
            self.held = False
            # M3 pass 5: with the body's angular momentum (spin), which a catch step's prediction below never reads
            return self.planner.landing(t, self, xi, omega, centres, _heading2(R), spin=self.spin)
        hull = self.hull_of(feet_points(feet, (st,), margin_m))
        cop = self.clip_to(np.asarray(xi, dtype=float)[:2], hull)
        T = self._remaining_s(t) if self.state in ("unload", "swing") else self.unload_s() + float(self.p["step_swing_s"])
        xi_td = capture_point_after(xi[:2], cop, omega, T)
        mine = swing == self.swing
        if mine:
            self.xi_td = xi_td
        # M2 session 2 pass 2: a squaring step lands beside the landed foot, moved only as far as the new stance needs to contain
        # the predicted capture point (contain_spot); it stays a squaring step whatever the capture point does meanwhile
        if mine and self.squaring:
            self.held = True
            return self.contain_spot(st, swing, xi_td, feet, margin_m)[0]
        # the stance foot holds the capture point by itself: put the foot back where it stood
        if self.holds(st, xi, omega, feet, margin_m):
            if mine:
                self.held = True
            return np.asarray(c, dtype=float)[:2] + _heading2(R) @ self.nominal[swing]
        if self.steps > 0 and self.nominal is not None:
            # M2 session 2 pass 2: a step after the first goes to the spot nearest the squared one whose stance contains the
            # predicted capture point, when the reach box allows one (push-180-1p00: a second capture step 0.12 m behind the
            # capture point left a diagonal stance that a third step could not mend); it finishes the recovery (no squaring after)
            spot, ok = self.contain_spot(st, swing, xi_td, feet, margin_m)
            if ok:
                if mine:
                    self.held = True
                return spot
        if mine:
            self.held = False
        return place_step(c[:2], _heading2(R), swing, xi_td, self.p, xi_vel=float(omega) * (xi_td - cop))

    def contain_spot(self, stance, swing, xi_target, feet, margin_m, start=None) -> tuple:
        """The landing spot of `swing` nearest `start` (stance foot's frame; default the squared one, beside `stance` at the
        stance remembered at the start) whose two-foot stance contains xi_target at least step_contain_margin_m inside the
        two soles' hull, each sole shrunk by margin_m: from `start` the foot is moved out across
        the hull edge nearest xi_target by what is missing, a few times, then clipped to the reach box. -> (spot (2,), whether
        it contains xi_target so)."""
        p = self.p
        need = float(p.get("step_contain_margin_m", 0.0))
        c, R = np.asarray(feet[stance][0], dtype=float)[:2], np.asarray(feet[stance][1], dtype=float)
        R2 = _heading2(R)
        half = self.half[swing] if self.half is not None else np.asarray(feet[swing][2], dtype=float)
        local = np.array(self.nominal[swing] if start is None else start, dtype=float)

        def depth(loc):
            two = {stance: feet[stance], swing: (np.array([*(c + R2 @ loc), 0.0]), R, half)}
            return hull_depth(xi_target, self.hull_of(feet_points(two, SIDES, margin_m)))

        first, out = float(local[1]), 1.0 if swing == "left" else -1.0
        d, n = depth(local)
        for _ in range(8):
            if d >= need - 1e-9:
                break
            trial = local + (need - d) * (R2.T @ n)
            trial[1] = out * max(out * trial[1], out * first)          # never closer to the stance foot than it began
            d2, n2 = depth(trial)
            if d2 - d < 0.25 * (need - d):           # the nearest edge is (mostly) the stance foot's own: moving this foot does not help
                break
            local, d, n = trial, d2, n2
        local = clip_reach(local, swing, p)
        return c + R2 @ local, depth(local)[0] >= need - 1e-6

    def holds(self, stance, xi, omega, feet, margin_m, shrink_m=None) -> bool:
        """Whether `stance` alone holds the capture point: the balance law aimed at its sole centre asks for a centre of pressure
        inside its sole shrunk by margin_m (or shrink_m when given) (xi + (k / w)(xi - centre), k = dcm_gain_per_s), so xi
        returns to it at the law's own rate. Needs the stance remembered at the start (set_nominal), where the other foot is put
        back."""
        if self.nominal is None:
            return False
        x2 = np.asarray(xi, dtype=float)[:2]
        c = np.asarray(feet[stance][0], dtype=float)[:2]
        want = x2 + (float(self.p["dcm_gain_per_s"]) / float(omega)) * (x2 - c)
        hull = self.hull_of(feet_points(feet, (stance,), margin_m if shrink_m is None else shrink_m))
        return float(np.linalg.norm(want - self.clip_to(want, hull))) <= 1e-12

    def choose(self, t, xi, omega, feet, margin_m, exclude=None):
        """The foot to step with, or None. A candidate is feasible when its stance foot can take her weight (xi within
        step_stance_reach_m of that foot's shrunk sole) and its landing spot needs at most step_capture_tolerance_m of clipping
        (a step that cannot reach the capture point, such as one that would have to cross the other foot, does not help). Of the
        feasible ones, the one whose landing spot needs the least clipping to
        reach where place_step would put it unclipped; within step_choice_tie_m of each other, choose_swing's rule. exclude: a
        foot that may not step (one that has just landed)."""
        err = self.landing_errors(xi, omega, feet, margin_m, tuple(s for s in SIDES if s != exclude))
        if not err:
            return None
        if len(err) == 1:
            return next(iter(err))
        if abs(err["right"] - err["left"]) > float(self.p["step_choice_tie_m"]):
            return min(err, key=err.get)
        fwd = _heading2(feet["right"][1] + feet["left"][1])
        return choose_swing({s: feet[s][0][:2] for s in SIDES}, fwd, xi)

    def landing_errors(self, xi, omega, feet, margin_m, sides=SIDES) -> dict:
        """{swing side: how far the reach box clips its landing spot} for each feasible capture step (choose's rule)."""
        # memo 129m: which foot may step is judged as before, without step_width_min_ahead_m: that only moves the landing of the foot
        # chosen, and counted here it made a foot a candidate that would have to cross the other
        p = {k: v for k, v in self.p.items() if k != "step_width_min_ahead_m"}
        T = self.unload_s() + float(p["step_swing_s"])
        xi2 = np.asarray(xi, dtype=float)[:2]
        err = {}
        for s in sides:
            st = "left" if s == "right" else "right"
            hull = self.hull_of(feet_points(feet, (st,), margin_m))
            cop = self.clip_to(xi2, hull)
            if float(np.linalg.norm(xi2 - cop)) > float(p["step_stance_reach_m"]):
                continue
            xi_td = capture_point_after(xi2, cop, omega, T)
            c, R2 = feet[st][0][:2], _heading2(feet[st][1])
            free = dict(p, step_width_min_m=-np.inf, step_width_max_m=np.inf, step_reach_back_m=np.inf, step_reach_forward_m=np.inf)
            vel = float(omega) * (xi_td - cop)
            want = place_step(c, R2, s, xi_td, free, xi_vel=vel)
            e = float(np.linalg.norm(place_step(c, R2, s, xi_td, p, xi_vel=vel) - want))
            if e <= float(p["step_capture_tolerance_m"]):
                # M2 session 2 pass 4: feasible as before (a foot that would have to cross the other is clipped past the tolerance),
                # but ranked with the sideways minimum at 0: the clip out to step_width_min_m only widens the stance, and counted as
                # landing error it chose the far foot for a 323 to 347 mm wide step (186429e5 held-1 seed 0)
                near = dict(p, step_width_min_m=0.0)
                err[s] = float(np.linalg.norm(place_step(c, R2, s, xi_td, near, xi_vel=vel) - want))
        return err

    def _centre(self, side, feet) -> np.ndarray:
        """A foot's true sole centre (sole_centre when the controller gave it; feet may stand a rolling foot's ball for its sole)."""
        if self.sole_centre is not None and side in self.sole_centre:
            return np.asarray(self.sole_centre[side], dtype=float)
        return np.asarray(feet[side][0], dtype=float)

    def _start(self, feet) -> np.ndarray:
        """The swing foot's sole centre at lift-off: the controller's true one (sole_centre) when it gave it, since the feet it
        passes may stand a rolling foot's ball for its sole (M2 session 2)."""
        if self.sole_centre is not None and self.swing in self.sole_centre:
            return np.asarray(self.sole_centre[self.swing], dtype=float)
        return np.asarray(feet[self.swing][0], dtype=float)

    def begin_unload(self, t, side, squaring=False):
        self.square_pending = None
        self.squaring = bool(squaring)
        self.state, self.swing, self.t_phase, self.traj = "unload", side, float(t), None
        self.t_unload = float(t)
        # M2 session 2: a foot rolling on its ball unloads over step_toe_unload_s (its heel is brought down meanwhile, wbc.py).
        # M2 session 3 pass 5: with step_preswing every foot unloads in a pre-swing of its own duration (unload_s)
        self.T_unload = self.unload_s(self.rolling.get(side, False))
        self.events.append((float(t), "unload", side))

    @property
    def preswing(self) -> bool:
        """Whether an unload is a pre-swing (M2 session 3 pass 5): the heel rises and the foot rolls over its ball and toe."""
        # a walking step has its own, in the plan's timing (M3 session 2, wbc_walk.Walker.pushoff)
        return bool(self.p.get("step_preswing", False)) and not self.walking()

    def unload_s(self, rolling=False) -> float:
        """An unload's duration: with step_preswing, step_preswing_share of the swing's planned step_swing_s (memo 131, 0.5 m/s: heel
        lift to toe-off over toe-off to heel strike); else step_toe_unload_s for a foot rolling on its ball, step_unload_s for a flat
        one."""
        p = self.p
        if self.preswing:
            return float(p["step_preswing_share"]) * float(p["step_swing_s"])
        if self.walking():
            # M3 pass 3: a walking step's unload is the walk's plan's (wbc_walk.Walker.phases), on its ball or flat
            return float(self.planner.unload_s())
        return float(p["step_toe_unload_s"]) if rolling else float(p["step_unload_s"])

    def begin_swing(self, t, side, start, target_xy, floor_z):
        """Lift the foot: a swing from its sole centre `start` (3,) to target_xy at floor_z minus step_touchdown_depth_m."""
        p = self.p
        self.change = np.zeros(3)
        if self.tune is not None and self.walking() and self.planner.settled():
            self.change = np.asarray(self.tune(side), dtype=float)
        end = np.array([target_xy[0], target_xy[1], float(floor_z) - float(p["step_touchdown_depth_m"])])
        self.T_swing = self._swing_time(np.linalg.norm(end[:2] - np.asarray(start, dtype=float)[:2]))
        self.traj = SwingTrajectory(np.asarray(start, dtype=float), end, duration_s=self._traj_time(),
                                    clearance_m=float(p["step_clearance_m"]), horizontal_share=self._horizontal_share(),
                                    horizontal_start_share=self._horizontal_start_share(),
                                    lift_acc_mps2=float(p["step_lift_acc_mps2"]), touchdown_speed_mps=float(p["step_touchdown_speed_mps"]))
        self.state, self.swing, self.t_phase = "swing", side, float(t)
        self.t_lift = float(t)
        self.events.append((float(t), "lift", side))

    def hold_swing(self, t, start):
        """M2 session 2 pass 7: the lifted foot's bent toe still presses its tip on the floor (wbc.py's tip state): the swing proper
        has not begun. Its clock (t_phase) is held at t and its trajectory starts again from the sole's present centre `start` to
        the same landing spot; the lift-off time (t_lift, the touchdown rule's) is kept."""
        if self.state != "swing" or self.traj is None:
            return
        end = self.traj.target
        p = self.p
        self.T_swing = self._swing_time(np.linalg.norm(end[:2] - np.asarray(start, dtype=float)[:2]))
        if self.walking():
            # M3 pass 3: a walking step still lands when the plan's single support ends: the time the tip held is taken out of the
            # swing (never below a catch step's), not added to the step (measured with the whole swing after the hold: touchdowns
            # 0.48 to 0.61 s after lift-off against the plan's 0.503, cadence 71 /min against 79, seed 0)
            self.T_swing = max(self.T_swing - (float(t) - self.t_lift), float(p["step_swing_s"]))
        self.traj = SwingTrajectory(np.asarray(start, dtype=float), end, duration_s=self._traj_time(),
                                    clearance_m=float(p["step_clearance_m"]), horizontal_share=self._horizontal_share(),
                                    horizontal_start_share=self._horizontal_start_share(),
                                    lift_acc_mps2=float(p["step_lift_acc_mps2"]), touchdown_speed_mps=float(p["step_touchdown_speed_mps"]))
        self.t_phase = float(t)

    def _horizontal_start_share(self) -> float:
        """The share of the swing before the foot's horizontal motion begins: step_horizontal_start_share, a walking step's
        walk_swing_horizontal_start_share."""
        return float(self.p["walk_swing_horizontal_start_share" if self.walking() else "step_horizontal_start_share"])

    def _horizontal_share(self) -> float:
        """The share of the swing at which the foot's horizontal motion ends: step_horizontal_share, a walking step's
        walk_swing_horizontal_share (M3 pass 4: what the bent toe's hold takes out of a walking swing, 110 to 126 ms of 0.5 s,
        is taken from the horizontal motion, and the swing leg's reaction to that motion drives the capture point)."""
        return float(self.p["walk_swing_horizontal_share"] if self.walking() else self.p["step_horizontal_share"])

    def _swing_time(self, distance_m) -> float:
        """swing_duration, and while walking at least the walk's single support (M3 pass 1)."""
        T = swing_duration(distance_m, self.p)
        return max(T, float(self.planner.swing_s())) * (1.0 + float(self.change[2])) if self.walking() else T

    def _traj_time(self) -> float:
        """The foot path's duration: the swing's, less how late the walk's last landings came (_learn_late)."""
        return self.T_swing - (self.late if self.walking() else 0.0)

    def _learn_late(self, t):
        """M4: at a walking step's touchdown, walk_late_gain of its lateness against the planned swing is taken off the next foot
        paths (held to -0.06 .. 0.08 s). The foot trails its path down and met the floor 20 to 50 ms late at 0.9 m/s and faster,
        and the capture point runs from the stance foot by a seventh in 40 ms."""
        self.last_late = float(t) - self.t_phase - self.T_swing
        g = float(self.p.get("walk_late_gain", 0.0))
        if g > 0.0:
            self.late = min(max(self.late + g * self.last_late, -0.06), 0.08)

    def touchdown(self, t):
        if self.walking():
            self._learn_late(t)
        self.events.append((float(t), "touchdown", self.swing))
        self.landed, self.t_touchdown = self.swing, float(t)
        if self.walking():
            # M3 pass 1: a walking step is no capture step (nothing to square); the walk's last step hands back to standing as
            # after one step (the reactive stepping keeps step_max - 1 steps for what follows)
            self.square_pending, self.squaring = None, False
            self.state, self.swing, self.traj = "stand", None, None
            self.steps += 1
            self.planner.touched(t, self)
            if not self.planner.active:
                self.steps = 1
                self.out_prev = self.cop_prev = math.inf
            return
        # a capture step (not a put-back): the recovery finishes on the landed foot and the trailing foot is brought beside it
        # (a squaring step never is one, whatever the capture point did during its swing: M2 session 2 pass 2)
        capture = not self.held and not self.squaring
        self.square_pending = self.swing if (capture and bool(self.p.get("step_square_after_capture", False))) else None
        self.squaring = False
        self.state, self.swing, self.traj = "stand", None, None
        self.steps += 1
        if self.steps >= int(self.p["step_max"]):
            # M2 session 2: no step may follow, so no squaring step is pending (the aim goes back to the stand point)
            self.square_pending = None

    def needs_step(self, xi, feet, margin_m) -> float:
        """How far xi lies outside the feet's hull shrunk by margin_m (0 inside)."""
        hull = self.hull_of(feet_points(feet, SIDES, margin_m))
        q = self.clip_to(np.asarray(xi, dtype=float)[:2], hull)
        return float(np.linalg.norm(np.asarray(xi, dtype=float)[:2] - q))

    def update(self, t, xi, omega, feet, fz, floor_z, margin_m, com_speed=0.0, com_xy=None):
        """One control step. feet: {side: (sole centre (3,), rotation (3, 3), half sizes (2,))}; fz: {side: sensed normal force, N};
        com_speed: the centre of mass's horizontal speed, m/s; com_xy: its horizontal position (2,), m (None: unknown)."""
        p = self.p
        t = float(t)
        if self.state == "stand":
            if not self.enabled:
                return
            if self.walking():
                # M3 pass 1: the walk's plan says when to step and with which foot
                side = self.planner.step_due(t, self)
                if side is not None:
                    self.begin_unload(t, side)
                    if self.T_unload <= 0.0:
                        self.begin_swing(t, self.swing, self._start(feet), self.predict_target(t, xi, omega, feet, margin_m), floor_z)
                return
            out, prev = self.needs_step(xi, feet, margin_m), self.out_prev
            self.out_prev = out
            # the capture point past the min-share hull: no centre of pressure that leaves both feet loaded brings it back
            share_out, share_prev = 0.0, self.cop_prev
            if self.share > 0.0:
                hull = self.shared_hull(feet, margin_m)
                x2 = np.asarray(xi, dtype=float)[:2]
                share_out = float(np.linalg.norm(x2 - self.clip_to(x2, hull)))
            self.cop_prev = share_out
            if self.steps >= int(p["step_max"]):
                return
            # a foot that has just landed is not lifted again for step_min_double_support_s (its contact episode lasts at least
            # that); the other foot not for step_other_foot_after_s (the landed foot first takes the load)
            since = t - self.t_touchdown
            if since < float(p.get("step_other_foot_after_s", p["step_min_double_support_s"])):
                return
            banned = self.landed if since < float(p["step_min_double_support_s"]) else None
            side, squaring = None, False
            if self.square_pending is not None:
                # M2 session 2: after a long forward step no squaring: she stays in a split stance (the trailing foot would have
                # to be lifted off its ball with the weight over the front foot, which failed every way tried). Pass 2: after a
                # long backward step the trailing foot is the front one, flat: it squares up (push-180-1p00)
                landed = self.square_pending
                other = "left" if landed == "right" else "right"
                off = _heading2(feet[landed][1]).T @ (np.asarray(self._centre(other, feet))[:2] - np.asarray(feet[landed][0])[:2])
                if -float(off[0]) > float(p["step_square_max_fore_aft_m"]):
                    self.square_pending = None
            if self.square_pending is not None:
                # M2 pass 5: after a capture step the weight goes onto the landed foot and the trailing foot is brought beside it.
                # M2 session 2 pass 2: only when the landed foot holds the capture point with its sole shrunk by
                # step_square_hold_margin_m (at least the single-support contact inset; push-045-1p00 seed 0 squared with the law's
                # centre of pressure 8 mm inside the 25 mm margin and the capture point ran out of the landed sole), or when the
                # squared stance (contain_spot) contains the capture point predicted at the squaring step's touchdown. Not
                # waiting for the centre of mass to slow (DEVIATION from the direction, measured: waiting for 0.15 m/s on the
                # landed foot of a wide diagonal stance lowered the hips, the landed knee bent from 13 to 33 degrees and the
                # capture point crept out of the min-share hull; 4 of the 12 full-shove runs passed against 6 without the wait)
                landed = self.square_pending
                other = "left" if landed == "right" else "right"
                xi_sq = capture_point_after(np.asarray(xi, dtype=float)[:2], self.clip_to(
                    np.asarray(xi, dtype=float)[:2], self.hull_of(feet_points(feet, (landed,), margin_m))), omega,
                    self.unload_s() + float(p["step_swing_s"]))
                # M2 session 3 pass 10: not by the second route while the centre of mass decelerates behind the landed foot (it and
                # the capture point both behind the landed sole's centre along that foot's forward axis): the swing knee's fold puts
                # the stance foot's centre of pressure at its toe for about 50 ms after lift-off, which drives such a capture point
                # further back (186429e5 held-1: the plan's centre of pressure 60 to 100 mm ahead of the predicted one, the capture
                # point ran back behind both feet). The capture point alone, along the step or the foot's axis, also stopped the
                # squaring after a long step back, where the centre of mass is still ahead of the landed foot and moving onto it
                # (push-180-1p00, all three seeds fell)
                cl = np.asarray(feet[landed][0], dtype=float)[:2]
                fl = _heading2(feet[landed][1])[:, 0]
                behind = (com_xy is not None and float(np.dot(np.asarray(xi, dtype=float)[:2] - cl, fl)) < 0.0
                          and float(np.dot(np.asarray(com_xy, dtype=float)[:2] - cl, fl)) < 0.0)
                if (self.holds(landed, xi, omega, feet, margin_m, float(p["step_square_hold_margin_m"]))
                        or (not behind and self.contain_spot(landed, other, xi_sq, feet, margin_m)[1])):
                    side, squaring = other, True
                elif share_out <= 0.0 and float(com_speed) <= float(p.get("step_square_speed_mps", math.inf)):
                    # M2 session 2 pass 2: neither, with her slow and the capture point inside the min-share hull: the squaring is
                    # given up and she stands in the stance she has (push-180-0p70: the capture point stayed 0.10 m ahead of the
                    # landed rear foot, the law's aim on that foot was never reached and its knee bent to 26 degrees)
                    self.square_pending = None
            if side is None and out > float(p["step_trigger_m"]) and out > prev:
                side = self.choose(t, xi, omega, feet, margin_m, banned)
            if side is None and share_out > float(p["step_share_trigger_m"]) and share_out > share_prev:
                # both feet loaded cannot bring the capture point back: if the loaded foot holds it alone, lift the light one and
                # put it back; otherwise a capture step (choose's rule)
                light, _ = self.light_foot(xi, feet)
                heavy = "left" if light == "right" else "right"
                # after a step, neither while the centre of mass still moves fast: the stance foot alone cannot stop that motion,
                # and the min-share hull's capture candidate is then the light foot clipped to the inside of the loaded one (M2
                # pass 4, push-045-1p00: lifted 56 ms after the touchdown at 0.5 m/s, the capture point ran out over the edge)
                settled = self.steps == 0 or float(com_speed) <= float(p.get("step_square_speed_mps", math.inf))
                if self.square_pending is not None:
                    # M2 pass 5, item 3: the landed foot does not hold it alone: a second capture step by the trailing foot, if
                    # one reaches without crossing (choose), else none
                    side = self.choose(t, xi, omega, feet, margin_m, self.square_pending)
                elif not settled:
                    side = None
                elif light != banned and self.holds(heavy, xi, omega, feet, margin_m):
                    side = light
                elif self.steps > 0:
                    # M2 session 2 pass 2: after a step only the light foot may answer this trigger (af99bfd7 held-3: the front
                    # foot of a split stance, carrying 0.7 of her weight, was lifted and she stood on the rear one, 0.16 m behind
                    # the capture point)
                    side = None if light == banned else self.choose(t, xi, omega, feet, margin_m, heavy)
                else:
                    side = self.choose(t, xi, omega, feet, margin_m, banned)
            if side is not None:                                       # outside, moving further out, and a step can help
                self.begin_unload(t, side, squaring)
                if float(p["step_unload_s"]) <= 0.0:
                    self.begin_swing(t, self.swing, self._start(feet), self.predict_target(t, xi, omega, feet, margin_m), floor_z)
            return
        if self.state == "unload":
            # lift as soon as the floor has let go of the foot (left resting there unloaded it touches again for a millisecond, a
            # contact episode under 0.1 s), and not before: a foot lifted at the unload time while the floor still carried it
            # touched again for 2 to 3 ms (M2 pass 4, push-000-1p00); at the latest at step_unload_max_s
            cap = float(p.get("step_unload_max_s", p["step_unload_s"])) + (self.T_unload - float(p["step_unload_s"]))
            if self.preswing:
                # M2 session 3 pass 5: a pre-swing ends at its time: the toe, bent by the heel's rise, presses its box on the floor
                # through its spring (60 to 200 N sensed) until the foot rises and the toe straightens about its tip (wbc.py)
                lift = t - self.t_phase >= self.T_unload - 1e-9
            elif self.walking():
                # M3 pass 3: a walking step lifts when the plan's double support ends (its unload's time), neither held nor
                # released early by the floor's force: the catch step's rule below released it after 2 ms of a planned 120 ms
                # (cf844e9, seed 0: the foot carried 151 to 188 N at the unload's start and the plan dropped it in one control
                # step), and the reference jumped 21 mm ahead at that moment
                lift = t - self.t_phase >= self.T_unload - 1e-9
            else:
                lift = t - self.t_phase >= cap - 1e-12 or fz[self.swing] < float(p["step_liftoff_n"])
            if lift:
                self.begin_swing(t, self.swing, self._start(feet), self.predict_target(t, xi, omega, feet, margin_m), floor_z)
            return
        tau = t - self.t_phase
        T = self.T_swing
        # the touchdown rule counts from the lift-off (pass 7: the swing's clock t_phase is held while the toe's tip still holds);
        # M4: with walk_touchdown_from_swing a walking step's from the swing proper: at 1.4 m/s its share of the short swing was
        # over 20 ms after the tip had left, and a toe brushing the floor there ended the step 233 ms early (seed 0)
        since = self.t_phase if self.walking() and p.get("walk_touchdown_from_swing", False) else self.t_lift
        if t - since >= float(p["step_touchdown_after"]) * T and fz[self.swing] > float(p["step_touchdown_n"]):
            if self.walking():
                self.planner.learn(t, xi, self.swing)
            self.touchdown(t)
            return
        if tau < float(p["step_retarget_until"]) * T:
            self.traj.retarget(tau, self.predict_target(t, xi, omega, feet, margin_m))


def min_share_hull(feet: dict, margin_m, share, hull_of) -> np.ndarray:
    """The centres of pressure two support feet can give with each carrying at least `share` of the total, each foot's own centre
    of pressure inside its sole shrunk by margin_m: {x p_R + (1 - x) p_L : x in [share, 1 - share]}, the convex hull of the
    corner combinations (1 - s) a_i + s b_j and s a_i + (1 - s) b_j (a Minkowski combination of convex sets)."""
    a, b = (feet_points(feet, (s,), margin_m) for s in SIDES)
    s = float(share)
    return hull_of(np.concatenate([((1.0 - x) * a[:, None] + x * b).reshape(-1, 2) for x in (s, 1.0 - s)]))


def feet_points(feet: dict, sides, margin_m) -> np.ndarray:
    """(4 k, 2) corners of the named feet's soles, each shrunk by margin_m. feet: {side: (sole centre (3,), rotation (3, 3),
    half sizes (2,))}."""
    out = []
    for s in sides:
        c, R, half = feet[s][0], feet[s][1], feet[s][2]
        hx, hy = float(half[0]) - margin_m, float(half[1]) - margin_m
        local = np.array([[-hx, -hy, 0.0], [hx, -hy, 0.0], [hx, hy, 0.0], [-hx, hy, 0.0]])
        out.append((np.asarray(c) + local @ np.asarray(R).T)[:, :2])
    return np.vstack(out)
