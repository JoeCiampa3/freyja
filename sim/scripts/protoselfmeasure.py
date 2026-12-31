"""
Self-measuring, the stage before any learning (approved by Joe on 2026-12-25): she stands, finds how far her tilt and leg sensors are off,
how strong each leg motor and her lower back really are and what her segments weigh, and corrects for all of it (sensors and weights since
memo 129s, the lower back since memo 129v). Then the bodies of protobodies.py run again. `fy proto selfmeasure`. Report
only, never a gate.

The routine (Routine), once per body and before any task, on the level floor she starts on. A first look: she stands and crouches once.
Then, corrected by what the look found, she moves her weight slowly to the left, right, front and back in a deep crouch and upright, and
bows her trunk (plan), about 33 s. If a weak body has to take a step, its measuring ends there; she straightens up, stands again and goes on, with what
is known by then, after the place that made her step (MAX_ROUNDS at most). It reads the joint sensors, the tilt sensor, the torques she
asked for, and four vertical load cells under the corners of each sole. The load cells are NEW: the controller's own observation has the
whole foot force, but not where it acts. Each cell has a gain error of its own (CELL_GAIN).

Two things follow from that, solved for together (solve), because the errors of one pass for the other:

  - The tilt sensor. The floor is level, so both soles nearly are; her leg angles then give the pelvis's tilt. Nearly: a sole sinks in a
    little under its heavier edge, up to 0.7 deg, in proportion to what its cells carry there (memo 129s), and how much is solved for too.
    And at rest her centre of mass is over the centre of pressure.
  - The motors. Each leg joint's real torque follows from what the floor pushes up with and from the leg's own weight:
        share_j x asked_j + offset_j = (M a + h - J^T f)_j        for every joint j at every place
    A forward hip carries little in standing, so she bows up to 10 deg to load it. The same bows load the lower back.

The joint sensors, the masses, the load cells' gains and the sideways forces the cells do not feel are all a little unknown too, so they
are unknowns of the same least squares, with PRIORS for how large each may be. Hip twist carries almost nothing in standing, so it stays
near its prior. The lower back's sideways and twist motors and the arms are not measured and stay as they are.

What is corrected (Measured, between the controller and her body): the tilt and joint readings are turned back; each measured joint is asked for
1 / share as much, which is right for a motor that gives a constant share of what it is asked for and still has the torque to give more;
and the controller starts with a model of her that weighs what was measured. No one mass or leg sensor is known well, but together they
put her centre of mass within 0.3 mm of where it is; without them it was 2 to 3 mm off sideways even with the true tilt (memo 129s).
During the measuring itself only tilt and shares are corrected. The controller and its limits stay as they are.

    fy proto selfmeasure [--only a,b | --without a,b] [--scale S] [--bodies 0-99] [--tasks a,b] [--jobs N] [--dev]
    fy proto selfmeasure --record TASK --body N [--view side|front] [--out DIR]

Writes sim/benchmarks/proto_bodies_<set>-self-measured.json: proto-bodies/1 as `fy proto bodies` writes it, and per body what was measured
and the routine's rounds, and over all bodies how far the measured shares are from the true ones. Measurements and finished runs are
kept in .fy-cache/proto/bodies/ under the hash of the inputs. No timestamps or absolute paths.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import NamedTuple

import numpy as np

import proto
import protobodies as pb
import protoresult as pr

LEGS = ("hip_fe", "hip_aa", "hip_ier", "knee", "ankle_pdflex", "ankle_ie")
BACK = "lsj_fe"                        # the lower back, bending forward: the light pelvis sits between its torque and the hips' (memo 129v)
CELL_GAIN = 0.01                       # each load cell's reading is off by up to this share (catalogue/foot.yaml: 0.5 to 1 % of full scale)
CROUCH_DEG = (3.0, 35.0)               # the depths; the first is how she stands in every task
# where her weight goes (m: forward, left of where she stands) and how far the trunk bows forward (deg); the bow is what loads the hips
PLACES = {"middle": (0.0, 0.0, 0.0), "left": (0.0, 0.055, 0.0), "right": (0.0, -0.055, 0.0), "front": (0.04, 0.0, 0.0), "back": (-0.03, 0.0, 0.0)}
BOW = (0.0, 0.0, 5.0)
# upright only, her weight held 2 cm back: standing asks 5 N m of a forward hip, these about 17, the fast walk 138. At 15 deg three of four
# weak practice bodies had to step
BOWS = [(-0.02, 0.0, 10.0), (-0.02, 0.04, 10.0), (-0.02, -0.04, 10.0)]
BOW_RATE_DEG_S, CROUCH_RATE_DEG_S = 5.0, 15.0
LOOK_S = (1.0, 2.5)                    # the first stand is measured between these: a weak body is soon forced to step
MOVE_S, HOLD_S = 1.4, 0.6              # then per place the least time to get there, and the time measured in
# her balance law has no memory: with masses and motors that differ from what she believes, a bow of 10 deg carried her weight 3 to 7 cm
# forward of where she wanted it, over the toes, and she had to step. The place aimed at is moved against what is left, at this rate, in
# the bows only: in the deep crouch practice body 1005 fell of it
TRIM_PER_S = 2.0
MAX_ROUNDS = 4                         # the look and up to three routines
# one-sigma sizes of what is not known beforehand: shares around 1, a constant offset per joint, the forces the cells do not feel, the fit
# (offset_nm and torque_nm were 2 and 0.3 while the sensors' and masses' errors had to pass through them; one value tried)
ITERATIONS = 2
STEADY_N = 3.0                            # a reading whose load cells add up to this much more or less than usual was taken in a jolt
STOP_NM = 100.0                           # a joint that rests on its end stop (a straight knee): the stop carries any part of its torque
PRIORS = {"share": 0.1, "offset_nm": 0.3, "side_n": 40.0, "twist_nm": 5.0, "balance_n": 1.0, "torque_nm": 0.1, "cell_gain": CELL_GAIN / 2,
          # how far off the tilt, a joint sensor and a segment's mass may be; then how exactly the floor is level under a sole,
          # her weight is known and her centre of mass is over the centre of pressure
          "tilt_deg": 0.4, "joint_deg": 0.15, "mass": 0.12, "level_deg": 0.05, "weight": 0.0005, "centre_m": 0.001,
          # how far a sole tips per N that its outer cells carry more than the inner ones and its front cells more than the back ones, and
          # per N on the whole foot (its neutral point is not the middle). Measured on 19 practice bodies: 0.0034, 0.0018 and 0.0002
          "tip_side_deg_n": 0.005, "tip_ahead_deg_n": 0.003, "tip_load_deg_n": 0.0003}


class Found(NamedTuple):
    """What the routine finds: the tilt sensor's error (rad about the pelvis's x and y axes), {measured joint: the share of the torque
    asked for that it gives}, {measured joint: its sensor's error, rad}, {segment: how much heavier it is than her model says, relative}."""
    tilt: np.ndarray
    shares: dict
    sensors: dict
    masses: dict


def measured(joint: str) -> bool:
    """Whether the routine measures this actuated joint's strength and sensor."""
    return joint == BACK or joint.rsplit("_", 1)[0] in LEGS


def plan() -> list:
    """[(knee deg, (forward m, left m, bow deg))], every place of the routine in order: the deep crouch first, because it loads the knees,
    then upright, last the bows. No bow in the deep crouch: five of six weak bodies stepped or fell in it, and leaving it out moved no share
    by more than 0.002."""
    up, deep = CROUCH_DEG
    return [(d, x) for d in (deep, up) for x in PLACES.values()] + [(up, x) for x in (BOW, *BOWS)]


def places(todo) -> list:
    """[(start of the move, start of the hold, end, knee deg, (forward m, left m, bow deg))] of a round: the first stand, then `todo`."""
    still = PLACES["middle"]
    out, t, was = [(0.0, *LOOK_S, CROUCH_DEG[0], still)], LOOK_S[1], (CROUCH_DEG[0], 0.0)
    for deg, to in todo:
        hold = t + max(MOVE_S, abs(deg - was[0]) / CROUCH_RATE_DEG_S + 0.5, abs(to[2] - was[1]) / BOW_RATE_DEG_S + 0.5)
        out.append((t, hold, hold + HOLD_S, deg, to))
        t, was = hold + HOLD_S, (deg, to[2])
    return out


# ------------------------------------------------------------------------------ the load cells

class Cells:
    """A driver whose observation also has "cells": {side: the four vertical loads (N) at the sole box's corners, in the order
    (-x -y), (+x -y), (+x +y), (-x +y)}, the smallest four that carry the floor's vertical force and its two moments there."""

    def __init__(self, inner, model, gain: dict):
        import mujoco as mj
        self.inner, self.mj, self.gain = inner, mj, gain
        self.sole = {s: proto.sole_geom(model, s) for s in proto.SIDES}
        body = {s: {mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, f"{b}_{s}") for b in ("foot", "toe")} for s in proto.SIDES}
        self.side = {g: s for s in proto.SIDES for g in range(model.ngeom) if int(model.geom_bodyid[g]) in body[s]}
        hx, hy, _ = model.geom_size[self.sole["left"]]
        self.at = np.array([[-hx, -hy], [hx, -hy], [hx, hy], [-hx, hy]])
        self.split = np.linalg.pinv(np.vstack((np.ones(4), self.at.T)))
        self.model = model

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def read(self, data) -> dict:
        w = {s: np.zeros(3) for s in proto.SIDES}                  # force along the sole's normal, and its first moments (N, N m)
        f6 = np.zeros(6)
        for i in range(data.ncon):
            g1, g2 = (int(g) for g in data.contact.geom[i])
            if (g1 in self.side) == (g2 in self.side):
                continue
            s = self.side.get(g1) or self.side.get(g2)
            self.mj.mj_contactForce(self.model, data, i, f6)
            R = data.geom_xmat[self.sole[s]].reshape(3, 3)
            at = R.T @ (data.contact.pos[i] - data.geom_xpos[self.sole[s]])
            w[s] += f6[0] * np.array([1.0, at[0], at[1]])
        return {s: self.split @ w[s] * self.gain[s] for s in proto.SIDES}

    def before(self, k, model, data, obs):
        self.inner.before(k, model, data, lambda: {**obs(), "cells": self.read(data)})


def cell_gain(body: int, scale=1.0) -> dict:
    return {s: np.array([1.0 + scale * CELL_GAIN * (2 * pb.unit(body, "cells", f"{s}:{i}") - 1) for i in range(4)]) for s in proto.SIDES}


# ------------------------------------------------------------------------------ the routine

class Routine:
    """A proto/1 controller: the scenario's own (wbc) with its standing place, knees and trunk moved along places(). `fix` is what acts
    on it, the module itself or a Corrected around it. Keeps in `log` one row per call of the holds: the place, time, qpos, cells, the
    torques asked for, qvel."""
    CONTRACT = proto.CONTRACT

    def __init__(self, module, todo):
        self.module, self.fix, self.VERSION, self.log, self.places = module, module, module.VERSION, [], places(todo)
        self.knee, self.stances = CROUCH_DEG[0], None

    def reset(self, model, params):
        self.log.clear()
        self.knee, self.stances = CROUCH_DEG[0], None
        return self.module.reset(model, params)

    def _crouch(self, c, deg):
        """The knees' angle in the stance from now on (wbc.Controller._references does the same once, at the start)."""
        self.knee = deg
        c.knee_pref = math.radians(deg)
        bal = self.module.wbc_balance
        for s in proto.SIDES:
            c.reach[s] = bal.leg_length(c.ref["legs"][s]["thigh"], c.ref["legs"][s]["shank"], c.knee_pref)
        r = c.robot
        c.ref["hip_z"] = min(bal.hip_height_cap([r.body_pos(r.body[f"thigh_{s}"])[:2]], [r.body_pos(r.foot[s])], c.reach[s]) for s in proto.SIDES)
        i = min(int(np.searchsorted(self.depths, deg, side="right")) - 1, len(self.depths) - 2)
        a, b = self.stances[i], self.stances[i + 1]
        w = (deg - self.depths[i]) / (self.depths[i + 1] - self.depths[i])
        c.ref["stance"] = {k: (1 - w) * a[k] + w * b[k] for k in ("dq", "dz")}

    def act(self, obs):
        c, t = self.module.controller(), float(obs["t"])
        u = np.asarray(self.fix.act(obs), dtype=float)
        if self.stances is None:
            self.depths = np.linspace(CROUCH_DEG[0], CROUCH_DEG[-1], 9)
            c.p = dict(c.p)
            self.stances = []
            for deg in self.depths:
                c.p["stand_knee_deg"] = float(deg)
                self.stances.append(c._stance_offsets(c.ref["q"]))
            self.bow, self.upright = 0.0, {b: R.copy() for b, R in c.ref["R"].items()}
            self.home, self.trim = c.ref["com"][:2].copy(), np.zeros(2)
            fwd = np.mean([c.robot.sole_frame(s)[1][:2, 0] for s in proto.SIDES], axis=0)
            self.fwd = fwd / np.linalg.norm(fwd)
        n = next((k for k, x in enumerate(self.places) if t < x[2]), len(self.places) - 1)
        start, hold, end, deg, (ahead, left, bow) = self.places[n]
        moved = c.stepper.steps > 0 or c.stepper.state != "stand"
        if moved:                                   # a foot has moved: the round is over, she straightens up where she now stands
            deg, bow = CROUCH_DEG[0], 0.0
        if t >= start:
            step = CROUCH_RATE_DEG_S / c.rate_hz
            if abs(deg - self.knee) > 1e-9:
                self._crouch(c, self.knee + max(-step, min(step, deg - self.knee)))
            step = BOW_RATE_DEG_S / c.rate_hz
            if abs(bow - self.bow) > 1e-9:
                self.bow += max(-step, min(step, bow - self.bow))
                turn = self.module.rotmat(math.radians(self.bow) * np.array([-self.fwd[1], self.fwd[0], 0.0]))
                for b, R in self.upright.items():
                    c.ref["R"][b] = turn @ R
            if not moved:
                want = self.home + ahead * self.fwd + left * np.array([-self.fwd[1], self.fwd[0]])
                if bow:
                    self.trim += TRIM_PER_S / c.rate_hz * (want - c.robot.com()[:2])
                c.ref["com"][:2] = want + self.trim
        if hold <= t < end and not moved:
            self.log.append((n, t, np.array(obs["qpos"], dtype=float), np.array([obs["cells"][s] for s in proto.SIDES]), u.copy(),
                             np.array(obs["qvel"], dtype=float)))
        return u


def means(log, bin_s=0.1) -> list:
    """[(place, qpos, cells (2, 4), torques asked, accelerations)]: the holds' rows averaged over bin_s; the accelerations from the
    speeds at a bin's ends (she still settles a little in a hold, and 1 N of sideways push is 0.9 N m at a hip)."""
    out, rows = {}, []
    for n, t, q, c, u, v in log:
        out.setdefault((n, int(t / bin_s)), []).append((q, c, u, v, t))
    for (n, _), x in sorted(out.items()):
        if len(x) > 1:
            rows.append((n, *(np.mean([r[i] for r in x], axis=0) for i in range(3)), (x[-1][3] - x[0][3]) / (x[-1][4] - x[0][4])))
    return rows


# ------------------------------------------------------------------------------ what follows from it

def _turned(q, root, d):
    """qpos with the pelvis turned back by the tilt sensor's error d (rad, about the pelvis's own x and y axes)."""
    a = float(np.hypot(*d))
    q = q.copy()
    quat = q[root + 3:root + 7] / np.linalg.norm(q[root + 3:root + 7])
    q[root + 3:root + 7] = proto._quat_mul(quat, tilt_quat(-np.asarray(d))) if a > 0.0 else quat
    return q


def tilt_quat(d) -> np.ndarray:
    a = float(np.hypot(*d))
    return np.array([1.0, 0.0, 0.0, 0.0]) if a == 0.0 else np.array(proto._quat_axis_angle([d[0] / a, d[1] / a, 0.0], a))


def _floor(robot, cells) -> dict:
    """{side: (force along the sole's normal (N), where it acts (world))} for the robot's present state."""
    at = {}
    for i, s in enumerate(proto.SIDES):
        c, R = robot.sole_frame(s)
        hx, hy = robot.sole_half(s)[:2]
        xy = np.array([[-hx, -hy], [hx, -hy], [hx, hy], [-hx, hy]])
        n = float(cells[i].sum())
        at[s] = (n, c + R @ np.array([*(cells[i] @ xy / max(n, 1e-9)), 0.0]))
    return at


def _known(robot, x, q, cells, acc, legs, dof) -> tuple:
    """In the posture qpos `q` seen with the tilt sensor off by x[:2] and the leg sensors by x[2:] (rad): (each measured joint's torque without
    the floor's sideways forces (N m), the soles' slope (rad, 4) and her centre of mass from the centre of pressure (m, 2); the floor;
    what pushes her at that acceleration)."""
    q = _turned(q, proto._root_qposadr(robot.m), x[:2])
    q[legs] -= x[2:]
    robot.update(q, np.zeros(robot.nv))
    f, push = _floor(robot, cells), robot.M @ acc
    tau = robot.h + push
    for s, (n, at) in f.items():
        tau = tau - n * robot.jac_point(robot.foot[s], at)[0][2]
    com, total = robot.com(), sum(n for n, _ in f.values())
    height = com[2] - np.mean([at[2] for _, at in f.values()])
    cop = sum(n * at for n, at in f.values())[:2] / total + height / 9.81 * (robot.jac_com() @ acc)[:2]
    return np.concatenate((tau[dof], *(robot.sole_frame(s)[1][:2, 2] for s in proto.SIDES), com[:2] - cop)), f, push


def solve(robot, rows) -> Found:
    """`robot` is her own model as it was built, not one that weighs what was measured.

    One least-squares problem for everything the routine can be wrong about, each unknown with its PRIORS size: the shares, an offset per
    joint, the load cells' gains, the tilt, the leg sensors, the segments' masses, how far a sole tips under its load, and per place each foot's two sideways forces and twist.
    Solved one after the other (posture first, then strength; memo 129o) a leg sensor 0.1 deg off passed for a hip 2 % weak: a foot's
    320 N then act 1.5 mm beside where they seem to. Linearised at the answer so far, ITERATIONS times.
    A straight knee rests on its end stop, which carries part of its torque unseen: 0.7 N m there passed for a hip 11 % weak."""
    m, P = robot.m, PRIORS
    weighed = np.array([np.sum(r[2]) for r in rows])
    rows = [r for r, w in zip(rows, weighed) if abs(w - np.median(weighed)) < STEADY_N]
    names = [n for n in robot.actuated if measured(n)]
    col = [robot.actuated.index(n) for n in names]
    dof = robot.act_dofs[col]
    legs = [int(m.jnt_qposadr[m.dof_jntid[d]]) for d in dof]
    heavy = [b for b in range(1, m.nbody) if m.body_mass[b] > 0.0]
    mass = np.array([m.body_mass[b] for b in heavy])
    low, high = m.jnt_range[m.dof_jntid[dof]].T
    near = math.radians(pb.JOINT_DEG)
    by_place = {}
    for n, *r in rows:
        by_place.setdefault(n, []).append(r)
    held = [tuple(np.mean([r[i] for r in x], axis=0) for i in range(4)) for x in by_place.values()]
    n = len(names)
    sizes = {"share": n, "offset": n, "cell": 8, "sensor": 2 + n, "mass": len(heavy), "tip": 3}
    at, k = {}, 0
    for name, count in sizes.items():
        at[name] = slice(k, k + count)
        k += count
    prior = np.concatenate(([P["share"]] * n, [P["offset_nm"]] * n, [P["cell_gain"]] * 8, np.radians([P["tilt_deg"]] * 2 + [P["joint_deg"]] * n),
                            [P["mass"]] * len(heavy), np.radians([P["tip_ahead_deg_n"], P["tip_side_deg_n"], P["tip_load_deg_n"]])))
    size = k + 6 * len(held)
    level = np.array([math.radians(P["level_deg"])] * 4 + [P["centre_m"]] * 2)
    x = np.zeros(2 + n)
    for _ in range(ITERATIONS):
        A, b = [], []

        def add(rows_, rhs, sigma):
            A.append(np.asarray(rows_) / np.reshape(sigma, (-1, 1)))
            b.append(np.asarray(rhs) / np.asarray(sigma))
        for i, (q, cells, u, acc) in enumerate(held):
            slope = np.column_stack([_known(robot, x + 1e-4 * e, q, cells, acc, legs, dof)[0] for e in np.eye(2 + n)])
            r0, floor, push = _known(robot, x, q, cells, acc, legs, dof)           # last: the robot stands as x says from here on
            slope = (slope - r0[:, None]) / 1e-4
            feet = slice(k + 6 * i, k + 6 * i + 6)
            E = np.zeros((n, size))                                                  # what each leg joint gives is what it needs
            E[:, at["share"]], E[:, at["offset"]], E[:, at["sensor"]] = np.diag(u[col]), -np.eye(n), -slope[:n]
            E[:, at["mass"]] = -9.81 * np.column_stack([robot.jac_point(c, robot.d.xipos[c])[0][2][dof] * w for c, w in zip(heavy, mass)])
            for j, s in enumerate(proto.SIDES):
                jp, jr = robot.jac_point(robot.foot[s], floor[s][1])
                E[:, k + 6 * i + 3 * j:k + 6 * i + 3 * j + 3] = np.column_stack((jp[0], jp[1], jr[2]))[dof]
                c, R = robot.sole_frame(s)
                hx, hy = robot.sole_half(s)[:2]
                for g, (a1, a2) in enumerate(((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))):
                    E[:, at["cell"].start + 4 * j + g] = cells[j][g] * robot.jac_point(robot.foot[s], c + R @ np.array([a1, a2, 0.0]))[0][2][dof]
            on_stop = (q[legs] < low + near) | (q[legs] > high - near)
            add(E, r0[:n] - slope[:n] @ x, np.where(on_stop, STOP_NM, P["torque_nm"]))
            S = np.zeros((6, size))                                                  # the soles tip only under their load, her centre of mass is over the floor's push
            S[:, at["sensor"]] = slope[n:]
            for j, s in enumerate(proto.SIDES):
                R, (br, fr, fl, bl) = robot.sole_frame(s)[1][:2], cells[j]
                S[2 * j:2 * j + 2, at["tip"]] = -np.column_stack(((fr + fl - br - bl) * R[:, 0], (fl + bl - br - fr) * R[:, 1], cells[j].sum() * R[:, 0]))
            S[4:, at["mass"]] = ((robot.d.xipos[heavy, :2] - robot.com()[:2]) * mass[:, None] / mass.sum()).T
            add(S, slope[n:] @ x - r0[n:], level)
            F = np.zeros((2, size))                                                  # the feet alone push her sideways
            F[0, feet], F[1, feet] = [1, 0, 0, 1, 0, 0], [0, 1, 0, 0, 1, 0]
            add(F, push[:2], np.full(2, P["balance_n"]))
            G = np.zeros((6, size))
            G[:, feet] = np.eye(6)
            add(G, np.zeros(6), np.array([P["side_n"], P["side_n"], P["twist_nm"]] * 2))
        cells = np.mean([c for _, c, _, _ in held], axis=0).reshape(-1) / 9.81       # what the cells weigh is what her segments do
        W = np.zeros((1, size))
        W[0, at["mass"]], W[0, at["cell"]] = mass, -cells
        add(W, [cells.sum() - mass.sum()], np.array([P["weight"] * mass.sum()]))
        add(np.eye(k, size), np.concatenate((np.ones(n), np.zeros(k - n))), prior)
        found = np.linalg.lstsq(np.vstack(A), np.concatenate(b), rcond=None)[0]
        x = found[at["sensor"]]
    named = lambda keys, values: dict(zip(keys, (float(v) for v in values)))  # noqa: E731
    return Found(x[:2], named(names, found[at["share"]]), named(names, x[2:]), named([m.body(b).name for b in heavy], found[at["mass"]]))


class Corrected:
    """The controller `module`, already reset for `model`, handed the tilt and the joint sensors turned back by what was measured, its
    torques divided by the measured shares."""
    CONTRACT = proto.CONTRACT

    def __init__(self, module, model, actuated, tilt, shares: dict, sensors: dict | None = None):
        self.module, self.VERSION = module, module.VERSION
        self.back = pb.Sensors(None, model, {int(model.joint(n).qposadr[0]): -v for n, v in (sensors or {}).items()}, tilt_quat(-np.asarray(tilt, dtype=float)))
        self.gain = np.array([1.0 / shares.get(n, 1.0) for n in actuated])

    def act(self, obs):
        return np.asarray(self.module.act(self.back.read(obs)), dtype=float) * self.gain


def reweigh(module, model, masses: dict) -> None:
    """Start the controller `module` again, with a copy of `model` whose segments weigh what was measured. What she believes, not what she is."""
    import mujoco as mj
    model = copy.deepcopy(model)
    for name, d in masses.items():
        b = model.body(name).id
        model.body_mass[b] *= 1.0 + d
        model.body_inertia[b] *= 1.0 + d
    mj.mj_setConst(model, mj.MjData(model))
    module.reset(model, module.controller().p_stand)


class Measured(pb.Body):
    """One body with its measured correction switched on: a Body for everything that takes one (runs and recordings)."""

    def __init__(self, number, kinds, scale, found: Found):
        super().__init__(number, tuple(kinds), float(scale))
        self.found = found

    @property
    def name(self) -> str:
        return super().name + "-self-measured"

    def __call__(self, su, driver):
        if self.found.masses:                       # before the body gets its own masses: her model is still the one everybody has
            reweigh(driver.module, su.derived.model, self.found.masses)
        driver.module = Corrected(driver.module, su.derived.model, su.actuated, self.found.tilt, self.found.shares, self.found.sensors)
        return super().__call__(su, driver)


# ------------------------------------------------------------------------------ one body

def look(number: int, kinds, scale, tilt, shares, todo, gates, options) -> tuple:
    """One round of the routine, corrected by `tilt` and `shares`. -> (what happened, the rows it measured, her own model)"""
    body = pb.Body(number, tuple(kinds), float(scale))
    scenario = body.scenario(proto.load_scenario("stand"))
    module = proto.simrun.load_controller(scenario["controller"], None)
    routine = Routine(module, todo)
    su = proto.setup(scenario, number, gates=gates, options=options)
    driver = proto.make_driver(routine, su, scenario["params"], float(scenario.get("delay_s", 0.0)))
    routine.fix = Corrected(module, su.derived.model, su.actuated, tilt, shares)
    driver = Cells(body.hook()(su, driver), su.derived.model, cell_gain(number))
    sim = proto.simulate(su, driver, duration_s=routine.places[-1][2], fall=gates["common"]["fall"])
    rows, c = means(routine.log), module.controller()
    did = {"outcome": sim.outcome, "steps": int(c.stepper.steps), "places": len({r[0] for r in rows}), "simulated_s": round(float(sim.trace["t"][-1]), 2)}
    return did, rows, c.robot


def measure(number: int, kinds=pb.KINDS, scale=1.0, gates=None, options=None) -> dict:
    """The whole routine on one body. -> {body, rounds, missed, and Found's fields}. Everything measured in any
    round counts in the answer; `missed` counts the places of plan() that never were."""
    gates, options = gates or proto.load_gates(), options or proto.load_options()
    found, rounds, rows, todo, missed = Found(np.zeros(2), {}, {}, {}), [], [], plan(), 0
    for k in range(MAX_ROUNDS):
        did, new, robot = look(number, kinds, scale, found.tilt, found.shares, todo if k else todo[:1], gates, options)
        rounds.append(did)
        rows += [((k, r[0]), *r[1:]) for r in new]
        if rows:
            found = solve(robot, rows)
        if k:                                          # the first place not reached is the one she had to step at: it is left out
            left = [x for i, x in enumerate(todo, 1) if i not in {r[0] for r in new}]
            missed, todo = missed + len(left[:1]), left[1:]
            if not todo:
                break
    return {"body": int(number), "rounds": rounds, "missed": missed + len(todo), **found._asdict(), "tilt": [float(x) for x in found.tilt]}


def answer(measured: dict) -> Found:
    return Found(*(measured[k] for k in Found._fields))


def run_one(found: dict, case: dict, kinds=pb.KINDS, scale=1.0, gates=None, options=None) -> dict:
    """pb.run_one with the correction `found` (measure's answer) switched on."""
    number = found["body"]
    body = Measured(number, kinds, scale, answer(found))
    scenario = body.scenario(proto.load_scenario(case["milestone"]))
    with pb.judged():
        r = proto.run_case(case, number, scenario, gates=gates, options=options, experiment=body.hook())
    val = next((f["value"] for f in r["findings"] + r["report"] if f["metric"] == "mean_speed"), None)
    t, ok = r["trace"]["t"], pb.handled(r["outcome"])
    end = round(float(t[-1]), 3) if len(t) else 0.0
    return {"body": number, "case": case["id"], "outcome": r["outcome"], "handled": int(ok), "ended_at_s": None if ok or not len(t) else end,
            "simulated_s": end, "broken_rules": sorted({f["metric"] for f in r["findings"] if not f["ok"]}),
            "mean_speed_mps": None if val is None else round(float(val), 4), "drawn": body.drawn, "wall_s": round(r["sim"].wall_s, 1),
            "controller": r["controller"]}


class Job:
    """pb.run_set's job for bodies that have measured themselves; an error is reported as pb's own job reports it."""

    def __init__(self, found: dict):
        self.found = found

    def __call__(self, args) -> dict:
        number, task, case, kinds, scale, gates, options = args
        try:
            return {"task": task, **run_one(self.found[number], case, kinds, scale, gates, options)}
        except Exception as e:      # noqa: BLE001 - one body that breaks the code must not end the others
            return {"task": task, "body": number, "case": case["id"], "outcome": "error", "handled": 0, "ended_at_s": None, "simulated_s": 0.0,
                    "broken_rules": [], "mean_speed_mps": None, "drawn": {}, "wall_s": 0.0, "controller": None, "error": f"{type(e).__name__}: {e}"[:300]}


# ------------------------------------------------------------------------------ the set

def inputs() -> dict:
    out = pb.inputs()
    out["harness"].update(pr.input_hashes(pb.REPO, {"harness": ["sim/scripts/protoselfmeasure.py"]})["harness"])
    return out


def measure_set(kinds, scale, bodies, *, jobs=4, store=None, say=None, one=measure) -> dict:
    """{body: measure's answer}; those already in `store` (a .jsonl file) are taken from there."""
    found = {}
    if store is not None and Path(store).is_file():
        found = {r["body"]: r for r in map(json.loads, Path(store).read_text(encoding="utf-8").splitlines())}
    todo = [b for b in bodies if b not in found]

    def keep(r):
        found[r["body"]] = r
        if store is not None:
            Path(store).parent.mkdir(parents=True, exist_ok=True)
            with open(store, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(r, sort_keys=True) + "\n")
        if say:
            say(f"  {r['body']:3d} measured in {len(r['rounds'])} rounds, the last: {r['rounds'][-1]['outcome']}; {r['missed']} places missed")
    if jobs > 1 and len(todo) > 1:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            for f in as_completed([pool.submit(one, b, tuple(kinds), scale) for b in todo]):
                keep(f.result())
    else:
        for b in todo:
            keep(one(b, tuple(kinds), scale))
    return {b: found[b] for b in bodies}


def share_errors(found: dict, wrong: dict) -> dict:
    """{kind of joint: {mean, sd, worst} of measured minus true share, both sides of every body}; wrong: {body: what is wrong with it}."""
    out = {}
    for kind in (*LEGS, BACK):
        both = [kind] if kind == BACK else [f"{kind}_{s}" for s in proto.SIDES]
        e = [f["shares"].get(j, 1.0) - (wrong[b].get("strength") or {}).get(j, 1.0) for b, f in found.items() for j in both]
        out[kind] = {"mean": round(float(np.mean(e)), 4), "sd": round(float(np.std(e)), 4), "worst": round(float(np.max(np.abs(e))), 4)}
    return out


def build_result(found: dict, rows: list, kinds, scale, bodies, tasks, hashed, dev=False) -> dict:
    res = pb.build_result(rows, tuple(kinds), scale, bodies, tasks, hashed, dev=dev)
    res["set"] += "-self-measured"
    res["generated_by"] = f"fy proto selfmeasure ({res['set']})"
    for b in res["bodies"]:
        f = found[b["body"]]
        b["measured"] = {"missed": f["missed"], "tilt_deg": [round(math.degrees(x), 4) for x in f["tilt"]], "shares": {k: round(v, 4) for k, v in f["shares"].items()},
                         "sensors_deg": {k: round(math.degrees(v), 4) for k, v in f["sensors"].items()}, "masses": {k: round(v, 4) for k, v in f["masses"].items()},
                         "rounds": f["rounds"]}
    res["share_errors"] = share_errors(found, {b["body"]: b["wrong"] for b in res["bodies"]})
    res["bodies_that_fell_measuring"] = sum(any(r["outcome"] != "completed" for r in f["rounds"]) for f in found.values())
    return res


# ------------------------------------------------------------------------------ command line

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy proto selfmeasure", description="The bodies of `fy proto bodies`, each corrected by what it measured standing (report only, never a gate).")
    ap.add_argument("--only", help=f"only these errors on, joined by commas ({', '.join(pb.KINDS)})")
    ap.add_argument("--without", help="every error on but these")
    ap.add_argument("--none", action="store_true", help="no error on: the control")
    ap.add_argument("--scale", type=float, default=1.0, help="every error this many times as large")
    ap.add_argument("--bodies", default=f"0-{pb.COUNT - 1}")
    ap.add_argument("--tasks", default=",".join(pb.TASKS))
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--dev", action="store_true", help="write under .fy-cache/proto/")
    ap.add_argument("--out", help="directory for the result or the recording")
    ap.add_argument("--record", metavar="TASK", help="make the recording of one body on this task instead of running the set")
    ap.add_argument("--body", type=int, default=0, help="with --record")
    ap.add_argument("--view", choices=("side", "front"), default="side", help="with --record")
    a = ap.parse_args(argv)
    say = lambda m: print(m, flush=True)  # noqa: E731
    try:
        kinds = () if a.none else pb.parse_kinds(a.only, a.without)
        hashed, name = inputs(), pb.set_name(kinds, a.scale) + "-self-measured"
        measured = pb.store_path(name + "-routine", hashed)
        if a.record:
            import protorecord
            f = measure_set(kinds, a.scale, [a.body], store=measured)[a.body]
            gates, out = proto.load_gates(), Path(a.out) if a.out else pb.REPO / ".fy-cache" / "proto" / "recordings"
            case = pb.task_cases(a.record, a.body, gates)[0]
            with pb.judged():
                r = protorecord.record(case["milestone"], case["id"], a.body, view=a.view, out_dir=out, replay_dir=out, gates=gates,
                                       variant=Measured(a.body, kinds, a.scale, answer(f)))
            say(f"body {a.body}, {a.record}: {r['outcome']}")
            return 0
        bodies, tasks = pb._numbers(a.bodies), [t for t in pb.TASKS if t in a.tasks.split(",")]
        if (bodies != list(range(pb.COUNT)) or tasks != list(pb.TASKS)) and not (a.dev or a.out):
            raise proto.ProtoError("fewer bodies or tasks than the whole set: use --dev or --out")
        found = measure_set(kinds, a.scale, bodies, jobs=a.jobs, store=measured, say=say)
        rows = pb.run_set(kinds, a.scale, bodies, tasks, jobs=a.jobs, job=Job(found), store=pb.store_path(name, hashed), say=say)
        result = build_result(found, rows, kinds, a.scale, bodies, tasks, hashed, dev=a.dev)
        path = pr.write(result, pb.result_path(name, a.dev, a.out))
        for t in tasks:
            say(f"  {t:<9} handled by {result['handled'][t]} of {result['count']}")
        say(f"  every task handled by {result['handled_all_tasks']} of {result['count']} -> {path.name}")
        return 1 if any(r["outcome"] == "error" for r in rows) else 0
    except proto.ProtoError as e:
        print(f"fy proto selfmeasure: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
