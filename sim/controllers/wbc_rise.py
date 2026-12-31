"""
wbc_rise: standing up from a chair and sitting down on it (memo 129v). A part of the whole-body controller (wbc.py), which hands it
the robot's private model.

Motion. One list of poses over time, both soles flat where they stand, from sitting upright to standing; sitting down plays it backwards.
The trunk leans forward first, the hips still on the seat (lean_s), and she leaves the seat while her centre of mass, still
com_m behind (negative) the ankles, moves forward so fast that it comes to rest over com_over_m without anyone pushing: the capture
point is over the feet, not yet the weight. That is how people rise; with the weight itself over the feet first, her chest had to lean 80
degrees. Then the leg joints and the lower back go in a straight line to standing (rise_s), and the pelvis leans by what gives the
centre of mass its path.

She is told the seat's height (chair.seat_m) and does not feel what the seat carries. The seat carries her under the hip joints: she
sits on its front edge, and her thighs carry nothing.
"""
from __future__ import annotations

import math
import time

import numpy as np
from scipy.interpolate import CubicSpline

SIDES = ("right", "left")
PATH_DT = 0.01                      # the path is worked out every so many s, and a spline goes through it


def path(robot, stand_qpos, p, dt, seat_hip=None) -> dict:
    """The poses of course(), her weight as far forward as chair.com_over_m asks or, where her hips cannot bend that far (a low seat),
    further back in steps of 5 mm. ValueError when they bend too little even at chair.com_over_min_m: she stays as she is."""
    over, least = float(p["com_over_m"]), float(p["com_over_min_m"])
    while over >= least - 1e-9:
        T = course(robot, stand_qpos, dict(p, com_over_m=over), dt, seat_hip)
        if T["short_m"] == 0.0:             # not even 1 mm: where the hips stop short the path has a kink, and she jolted there (243 N m in the back)
            return T
        over -= 0.005
    raise ValueError(f"no way up from this seat: her weight stays {1e3 * T['short_m']:.1f} mm short of its course with the hips fully bent")


def course(robot, stand_qpos, p, dt, seat_hip=None) -> dict:
    """The poses every dt s. robot: wbc_model.Robot; stand_qpos: the standing pose with the feet where they are. p: the chair block.
    seat_hip: where the middle of her hip joints is on the seat (3,); without it, over shanks leaning shank_deg forward.
    -> {"t" (m,), "off" (when she leaves the seat, s), "q" (m, nq), "com" (m, 3), "lean" (m,), ...}."""
    r = robot
    zero = np.zeros(r.nv)
    at = {name: int(a) for name, a in zip(r.hinge_names, r.hinge_qadr)}
    r.update(stand_qpos, zero)
    q1 = np.array(stand_qpos, dtype=float)
    foot = np.mean([r.body_pos(r.foot[s]) for s in SIDES], axis=0)
    fwd = np.mean([r.sole_frame(s)[1][:, 0] for s in SIDES], axis=0)
    yaw = math.atan2(fwd[1], fwd[0])
    f2 = np.array([math.cos(yaw), math.sin(yaw)])
    com1 = float((r.com() - foot)[:2] @ f2)
    floor = float(np.mean([r.sole_frame(s)[0][2] for s in SIDES]))
    hip, knee, ankle = (np.mean([r.body_pos(r.body[f"{b}_{s}"]) for s in SIDES], axis=0) for b in ("thigh", "shank", "foot"))
    L1, L2 = float(np.linalg.norm(hip - knee)), float(np.linalg.norm(knee - ankle))
    tilt = lambda v: math.atan2(float(v[:2] @ f2), float(v[2]))  # noqa: E731   forward lean of a link, from straight up
    a1, k1, h1 = (float(q1[at[f"{j}_left"]]) for j in ("ankle_pdflex", "knee", "hip_fe"))
    b1 = float(q1[at["lsj_fe"]])
    shank1, thigh1 = tilt(knee - ankle), tilt(hip - knee)
    shank0 = math.radians(float(p["shank_deg"]))
    if seat_hip is None:
        z = (floor + float(p["seat_m"]) + float(p["hip_over_seat_m"]) - ankle[2] - L2 * math.cos(shank0)) / L1
        thigh0 = -math.acos(max(-1.0, min(1.0, z)))
    else:
        d = np.asarray(seat_hip, dtype=float) - ankle               # the two links between ankle and hip, the knee in front
        X, Z = float(d[:2] @ f2), float(d[2])
        L = min(math.hypot(X, Z), L1 + L2 - 1e-6)
        shank0 = math.atan2(X, Z) + math.acos(max(-1.0, min(1.0, (L2 * L2 + L * L - L1 * L1) / (2 * L2 * L))))
        thigh0 = math.atan2(X - L2 * math.sin(shank0), Z - L2 * math.cos(shank0))
    root, short = 3, [0.0]                                      # short: by how much the centre of mass misses its course, m

    def pose(shank, thigh, lean, back, arm=0.0):
        """The robot with these link leans (forward positive), its ankles where they are."""
        q = q1.copy()
        for s in SIDES:
            q[at[f"ankle_pdflex_{s}"]] = a1 + (shank - shank1)
            q[at[f"knee_{s}"]] = k1 + (shank - shank1) - (thigh - thigh1)
            q[at[f"hip_fe_{s}"]] = h1 + lean - (thigh - thigh1)
            q[at[f"shoulder_fe_{s}"]] = float(q1[at[f"shoulder_fe_{s}"]]) + arm * arm0
            q[at[f"elbow_{s}"]] = float(q1[at[f"elbow_{s}"]]) + arm * elbow0
        q[at["lsj_fe"]] = b1 + back
        ax = np.array([-math.sin(yaw), math.cos(yaw), 0.0])
        dq = np.array([math.cos(lean / 2), *(math.sin(lean / 2) * ax)])
        w0, v0 = q1[root], q1[root + 1:root + 4]
        q[root:root + 4] = [dq[0] * w0 - dq[1:] @ v0, *(dq[0] * v0 + w0 * dq[1:] + np.cross(dq[1:], v0))]
        r.update(q, zero)
        q[:3] += foot - np.mean([r.body_pos(r.foot[s]) for s in SIDES], axis=0)
        r.update(q, zero)
        return q

    def lean_for(shank, thigh, back, arm, want):
        """The least forward lean of the pelvis that brings the centre of mass to `want` ahead of the ankles, no further than the hips bend."""
        lo, hi = -0.6, hip_max - h1 + (thigh - thigh1)
        g = lambda x: float((pose(shank, thigh, x, back, arm), r.com())[1][:2] @ f2 - foot[:2] @ f2) - want  # noqa: E731
        if g(hi) < 0:
            short[0] = max(short[0], -g(hi))
            return hi
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if g(mid) < 0 else (lo, mid)
        return 0.5 * (lo + hi)

    hip_max = min(float(r.act_range[r.actuated.index(f"hip_fe_{s}")][1]) for s in SIDES) - math.radians(float(p["hip_margin_deg"]))
    rad = lambda k: math.radians(float(p[k]))  # noqa: E731
    back0, arm0, elbow0, x0, px = rad("back_deg"), rad("arms_deg"), rad("elbows_deg"), float(p["com_m"]), float(p["com_over_m"])
    TA, TB = float(p["lean_s"]), float(p["rise_s"])
    pose(shank0, thigh0, rad("sit_lean_deg"), 0.0, 1.0)
    xs = float((r.com() - foot)[:2] @ f2)                      # sitting upright
    w = math.sqrt(r.g / float(p["com_height_m"]))
    v0, a0 = w * (px - x0), w * w * (x0 - px)
    # the lean: a quintic from rest to x0 with that speed and acceleration
    M = np.array([[1, 1, 1], [3, 4, 5], [6, 12, 20]], dtype=float)
    c3, c4, c5 = np.linalg.solve(M, [x0 - xs, v0 * TA, a0 * TA * TA])
    ts = np.arange(int(round((TA + TB) / dt)) + 1) * dt
    qs, coms, leans = [], [], []
    for t in ts:
        if t < TA:
            x = t / TA
            g = quintic(x)[0]
            leg, back, arm, want = 0.0, g * back0, 1.0, xs + c3 * x ** 3 + c4 * x ** 4 + c5 * x ** 5
        else:
            x = (t - TA) / TB
            # off the seat with leg_start (the second derivative at the start): the hips must rise while the weight comes forward
            leg = quintic(x)[0] + 0.5 * float(p["leg_start"]) * x * x * (1.0 - x) ** 3
            back, arm = (1.0 - leg) * back0, 1.0 - leg       # the arms, held over her thighs while she sits, come down as she rises
            want = px + (x0 - px) * math.exp(-w * (t - TA)) * (1.0 - leg) + leg * (com1 - px)
        a = (shank0 + leg * (shank1 - shank0), thigh0 + leg * (thigh1 - thigh0))
        lean = lean_for(*a, back, arm, want)
        qs.append(pose(*a, lean, back, arm)), coms.append(r.com()), leans.append(lean)
    return {"t": ts, "off": TA, "q": np.array(qs), "com": np.array(coms), "lean": np.array(leans), "floor": floor, "foot": foot,
            "f2": f2, "yaw": yaw, "short_m": short[0], "com_over_m": px}


def quintic(x) -> tuple:
    """(s, s', s'') of the step from 0 to 1 with no speed or acceleration at its ends."""
    x = min(1.0, max(0.0, float(x)))
    return x ** 3 * (10 - 15 * x + 6 * x * x), 30 * x * x * (1 - x) ** 2, 60 * x * (1 - x) * (1 - 2 * x)


class Rise:
    """She stands up from a chair or sits down on it. ctrl: the wbc.Controller whose robot, gains and limits it uses."""

    def __init__(self, ctrl, qp_class, rotvec, foot_level_acc):
        self.c, self.p = ctrl, dict(ctrl.p["chair"])
        self.rotvec, self.level = rotvec, foot_level_acc
        r, p = ctrl.robot, ctrl.p
        self.qp = qp_class(r.nv, 12, 3, r.act_dofs, ctrl.tau_max, mu=p["friction_mu"], fz_min=p["fz_min_n"], fz_max=p["fz_max_n"],
                           force_scale=r.mass * r.g / 8, reg_qdd=p["reg_qdd"], reg_f=p["reg_force"], osqp_settings=dict(p.get("osqp", {})),
                           passive_dofs=r.passive_dofs, n_extra=ctrl.arm_limits.n_rows if ctrl.arm_limits is not None else 0, dual=ctrl.qp.dual)
        self.path, self.last, self.failures, self.refused, self.refused_word = None, {}, 0, None, None
        self.settle = int(round(float(self.p["settle_s"]) * ctrl.rate_hz))
        self.active = self.sitting = bool(self.p.get("starts_seated", False))       # active: she sits, rises or sits down (else she stands)
        self.t_move = self.hip = self.stand = None
        self.trunk = np.array([not n.startswith(("hip_", "knee_", "ankle_", "toe_")) for n in r.hinge_names])
        self.sum_q, self.sum_p = np.zeros(len(r.hinge_names)), np.zeros(3)

    def plan(self, qpos):
        """The path between the standing pose her feet belong to and the seat: where she sits on it, when she does. Seated at the first
        observation, the standing controller gets its references from that pose, as if she had started there."""
        c, r = self.c, self.c.robot
        zero, hip = np.zeros(r.nv), None
        r.update(qpos, zero)
        ankles = lambda: np.mean([r.body_pos(r.foot[s]) for s in SIDES], axis=0)  # noqa: E731
        foot = ankles()
        if self.sitting:
            hip = np.mean([r.body_pos(r.body[f"thigh_{s}"]) for s in SIDES], axis=0)
        if self.stand is None:
            self.stand = np.array(self.p["stand_qpos"] if self.sitting else qpos, dtype=float)
        q = self.stand if self.sitting else np.array(qpos, dtype=float)
        q = q.copy()

        def seat_feet():
            r.update(q, zero)
            q[:3] += foot - ankles()
            r.update(q, zero)

        if c.ref is None:
            seat_feet()
            c._references()
        q[r.hinge_qadr] = c.ref["q"] + c.ref["stance"]["dq"]
        seat_feet()
        T = path(r, q, self.p, PATH_DT, hip)
        self.path = T
        fine = np.arange(int(round(T["t"][-1] * c.rate_hz)) + 1) / c.rate_hz
        x = {"q": T["q"], "com": T["com"], "lean": T["lean"]}
        fit = {k: CubicSpline(T["t"], v, axis=0, bc_type="clamped") for k, v in x.items()}
        for k in x:
            T[k] = fit[k](fine)
        self.v = {k: f(fine, 1) if k != "q" else f(fine, 1)[:, r.hinge_qadr] for k, f in fit.items()}
        self.a = {k: f(fine, 2) if k != "q" else f(fine, 2)[:, r.hinge_qadr] for k, f in fit.items()}
        T["t"] = fine

    def wanted(self, t, chair):
        """The operator's word ("sit" or "stand", None: stay): she starts to move once she is at rest at the other end."""
        if chair != self.refused_word:
            self.refused_word = None                            # another word: a refused one may be tried again
        if self.t_move is not None or chair not in ("sit", "stand") or (chair == "sit") == self.sitting or self.refused_word:
            return
        self.t_move, self.active = t, True

    def clock(self, t) -> tuple:
        """(row of the path, +1 rising, -1 sitting down, 0 at rest). Ends a motion that is over."""
        n = len(self.path["t"]) - 1
        if self.t_move is not None:
            k = int(round((t - self.t_move) * self.c.rate_hz))
            if k <= n:
                return (k, 1) if self.sitting else (n - k, -1)
            if k <= n + self.settle or not self.sitting:
                if not self.sitting:
                    self.t_move, self.sitting = None, True
                    return 0, 0
                return n, 0
            self.t_move, self.sitting, self.active = None, False, False
            return n, 0
        return (0, 0) if self.sitting else (n, 0)

    def turn(self, obs):
        """This control step's torques while she sits, rises or sits down; None while she stands: the standing law's turn. It stands on
        after a rise as if it had always stood (no stance ramp)."""
        c, t = self.c, float(obs["t"])
        if self.active or (c.stepper.state == "stand" and not c.stepper.walking()):
            self.wanted(t, obs.get("chair"))
        if self.active:
            return self.act(t, obs)
        if self.path is not None:
            c.t0 = t - 1e3
        return None

    def act(self, t, obs) -> np.ndarray:
        """The torques of the actuated joints while she sits, rises or sits down."""
        c, r, p, me = self.c, self.c.robot, self.c.p, self.p
        start = time.perf_counter()
        ahead = c._state_ahead(obs["qpos"], obs["qvel"])
        if self.path is None:
            self.plan(ahead[0])
        elif self.t_move == t:
            try:
                self.plan(ahead[0])
            except ValueError as e:                             # she stays where she is and says why
                self.refused, self.refused_word, self.t_move, self.active = str(e), obs.get("chair"), None, self.sitting
                if not self.active:
                    return None
        r.update(*ahead)
        qd = r.qvel
        row, way = self.clock(t)
        T, V, A = self.path, self.v, self.a
        q_ref, seated = T["q"][row], T["t"][row] < T["off"]
        frames = {s: r.sole_frame(s) for s in SIDES}
        tasks = []
        # every joint along the path. On the seat the errors are summed up as well: what it pushes on besides the hips is not in the
        # plan, and without the sum she slumped 17 deg back on it
        own = ~np.isin(r.hinge_dofs, r.passive_dofs)
        S = np.zeros((int(own.sum()), r.nv))
        S[np.arange(len(S)), r.hinge_dofs[own]] = 1.0
        e_q = q_ref[r.hinge_qadr] - r.qpos[r.hinge_qadr]
        e_p = self.rotvec(_matrix(q_ref[3:7]) @ r.body_rot(r.root).T)
        if seated:
            self.sum_q, self.sum_p = self.sum_q + float(me["seat_ki"]) * e_q / c.rate_hz, self.sum_p + float(me["seat_ki"]) * e_p / c.rate_hz
        else:
            fade = math.exp(-10.0 / c.rate_hz)                  # forgotten within 0.1 s of leaving the seat
            self.sum_q, self.sum_p = fade * self.sum_q, fade * self.sum_p
        a = way * way * A["q"][row] + float(me["joint_kp"]) * e_q + float(me["joint_kd"]) * (way * V["q"][row] - qd[r.hinge_dofs])
        a[self.trunk] += self.sum_q[self.trunk]
        tasks.append((S, a[own], float(me["w_joints"])))
        # the pelvis along the path
        _, jr = r.jac_point(r.root, r.body_pos(r.root))
        ax = np.array([-T["f2"][1], T["f2"][0], 0.0])
        tasks.append((jr, way * way * A["lean"][row] * ax + float(p["pelvis_kp"]) * e_p + self.sum_p
                      + float(p["pelvis_kd"]) * (way * V["lean"][row] * ax - jr @ qd), float(me["w_pelvis"])))
        # the soles stay where they are, flat
        Jc, sup, foot_eq = np.zeros((36, r.nv)), np.zeros(12, dtype=bool), []
        for i, s in enumerate(SIDES):
            pts = c._contact_points(s, False, 1.0)
            for k in range(4):
                Jc[3 * (4 * i + k):3 * (4 * i + k) + 3] = r.jac_point(r.foot[s], pts[k])[0]
            sup[4 * i:4 * i + 4] = True
            centre, Rf = frames[s]
            J6 = np.vstack(r.jac_point(r.foot[s], centre))
            drift = np.vstack(r.jacdot_point(r.foot[s], centre)) @ qd
            level = np.concatenate([np.zeros(3), self.level(Rf, float(p["foot_level_kp_per_s2"]))])
            foot_eq.append((J6, level - drift - float(p["foot_kd_per_s"]) * (J6 @ qd)))
        foot_eq.append(None)
        # the seat carries her under both hip joints, as a third foot would
        most = np.full(3, np.inf)
        hips = [r.body_pos(r.body[f"thigh_{s}"]) for s in SIDES]
        for k, h in enumerate(hips):
            Jc[3 * (8 + k):3 * (8 + k) + 3] = r.jac_point(r.root, h - np.array([0.0, 0.0, float(me["hip_over_seat_m"])]))[0]
        com, Jcom = r.com(), r.jac_com()
        if seated:
            sup[8:10] = True
            # it gives her up over seat_unload_s before she leaves it, and takes her as slowly
            left = (T["off"] - T["t"][row]) / float(me["seat_unload_s"])
            if left < 1.0:
                most[2] = max(1.0, r.mass * r.g * left)
            mid = np.mean(hips, axis=0)
            # held where she sits, not where she meant to: the seat's friction does not let her slide the last millimetres, and a
            # plan that kept asking for them leaned on forces she never got
            give = float(me["seat_settle_per_s"]) / c.rate_hz if way <= 0 else 0.0
            self.hip = mid if self.hip is None else self.hip + (mid - self.hip) * np.array([give, give, 1.0])
            Jh, _ = r.jac_point(r.root, mid)
            jd, _ = r.jacdot_point(r.root, mid)
            # exactly, as the soles: asked softly, the plan let her sink into the seat
            foot_eq[2] = (np.vstack([Jh, np.zeros((3, r.nv))]),
                          np.concatenate([float(me["seat_kp"]) * (self.hip - mid) - float(me["seat_kd"]) * (Jh @ qd) - jd @ qd, np.zeros(3)]))
        else:
            # her weight along the path; where the floor can push is the solver's to keep (its contact points). The standing law's own
            # clip of the centre of pressure knows neither the trunk's swing nor her rising, and held her back at the heels
            self.hip, k, vcom = None, float(me["com_omega_per_s"]), Jcom @ qd
            tasks.append((Jcom[:2], way * way * A["com"][row][:2] + k * k * (T["com"][row][:2] - com[:2])
                          + 2.0 * k * (way * V["com"][row][:2] - vcom[:2]), float(me["w_com"])))
        mu = np.ones(12)
        mu[:8], mu[8:] = float(me["feet_mu_share"]), float(me["seat_mu_share"])
        res = self.qp.solve(r.M, r.h, Jc, tasks, foot_eq, sup, qdd_bounds=c._range_bounds(None), passive_acc=c._passive_acc(), mu_scale=mu,
                            foot_max_load=most, fz_min_scale=np.r_[np.ones(8), np.zeros(4)], reg_t=np.full(12, float(me["friction_reg"])),
                            extra=c.arm_limits.rows(c.hand_kg) if c.arm_limits is not None else None)
        c.planned = [*c.planned, np.array(res["qdd"], dtype=float)][-c.n_ahead:] if c.n_ahead else []
        self.failures += not res["ok"]
        self.last = {"row": row, "way": way, "seated": seated, "res": res, "com": com, "com_ref": T["com"][row]}
        c.calls += 1
        c.act_s.append(time.perf_counter() - start)
        return np.clip(res["tau"][r.act_dofs], -c.tau_max, c.tau_max)


def _matrix(quat) -> np.ndarray:
    w, x, y, z = quat / np.linalg.norm(quat)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
