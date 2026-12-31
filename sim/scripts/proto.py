"""
The controller prototype's harness (controller prototype brief 1, M0): runs a controller on a model derived in memory
from the committed sim/models/freyja.xml, with shoves and operator commands, fills the trace that
sim/scripts/protometrics.py defines, and scores cases and gates against sim/scenarios/proto/gates.yaml.

    fy proto gate <milestone> [--dev] [--jobs N] [--half-step]     a gate's cases; writes the result file
    fy proto case <milestone> <case-id> [--seed K]                  one case, printed
    fy proto status                                                 every result file: passed, stale, attempts
    fy proto record <milestone> <case-id> [--seed K] [--view side|front] [--out DIR]   a recording (protorecord.py)
    fy proto numerics                                               the numerical-settings evidence (protonumerics.py)

It extends the scenario runner rather than replacing it: every step goes through simrun.step_loop, the loop `fy run`
uses. What it adds:

  - The derived model. The joints gates.yaml lists as locked are removed with mujoco.MjSpec, each one's body fixed to its
    parent at the angle the pose gives the joint (a hinge at angle a about an axis through point p of the body frame moves
    the body by p - R(a) p and turns it by R(a), MuJoCo's own kinematics). Numerical options come from
    sim/scenarios/proto/options.yaml. Nothing is written to disk and no friction, mass, geometry, damping or armature
    changes. A model whose LF-normalised sha256 does not start with gates.yaml's model_sha256_prefix is refused.
  - The initial state: the scenario's pose (simrun._apply_pose on the full model), the pelvis moved to x = y = 0 (the start
    line is the world x axis), the case seed's uniform joint angle and speed noise on the actuated hinges, then the root
    re-seated so the lowest sole corner is simrun.SETTLE_M below the floor.
  - The controller contract (brief section 2): a module with CONTRACT = "proto/1", VERSION, reset(model, params) ->
    {"rate_hz": ...} and act(obs) -> one torque per actuated joint. obs holds copies of t, qpos, qvel, foot_force,
    command and arms, and in the runs that have them (memo 129v) chair, the word "sit" or "stand", and stairs, the stairs she
    is to climb now; nothing else. arms (M6; Joe, 2026-12-23): the operator's arm pose command, {joint: the angle wanted now, rad} of
    the arm joints that are commanded, empty when none is. What the hands carry is not told.
    Legacy modules (reset(model, data, params), step(model, data, t)) run unchanged, every step.
  - Shoves through xfrc_applied (with the torque that moves the force to the pelvis body origin) and operator commands.

Row k of the trace is the state at the start of step k, read between mj_step1 and mj_step2; its contact forces are read
after mj_step2, solved for that same state.
"""
from __future__ import annotations

import copy
import hashlib
import math
import sys
import time
import zlib
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

import protometrics as pm
import simrun

REPO = simrun.REPO
PROTO_DIR = REPO / "sim" / "scenarios" / "proto"
GATES_FILE = PROTO_DIR / "gates.yaml"
OPTIONS_FILE = PROTO_DIR / "options.yaml"
CACHE_DIR = REPO / ".fy-cache" / "proto"
BENCH_DIR = REPO / "sim" / "benchmarks"
CONTRACT = "proto/1"
SIDES = pm.SIDES
SCENARIO_KEYS = {"name", "controller", "params", "pose", "delay_s"}
OPTION_KEYS = {"timestep_s", "integrator", "cone", "impratio", "solver", "iterations", "ls_iterations", "tolerance", "noslip_iterations"}
CONES = {"pyramidal": 0, "elliptic": 1}
SOLVERS = {"pgs": 0, "cg": 1, "newton": 2}
STEP_TOL = 1e-6   # a rate or a delay must be a whole number of steps to this relative tolerance (round-off of 1 / (rate x dt) only)
PUBLISHED_ONSET_S = 5.0   # brief M0 prompt: the published shove cases begin at 5 s
LEG_PARTS, ARM_PARTS = ("thigh", "shank", "foot", "toe"), ("upper_arm", "forearm", "hand")


class ProtoError(ValueError):
    """A scenario, case or request the harness cannot carry out."""


class ModelHashError(RuntimeError):
    """The model file is not the one gates.yaml names."""


# ------------------------------------------------------------------------------ files

def sha256_lf(path) -> str:
    """sha256 of a file with CRLF read as LF, so a Windows checkout hashes as the committed bytes do."""
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _yaml(path) -> dict:
    import yaml
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


def load_gates(path=None) -> dict:
    return _yaml(path or GATES_FILE)


def load_options(path=None) -> dict:
    opts = _yaml(path or OPTIONS_FILE)
    unknown = set(opts) - OPTION_KEYS
    if unknown:
        raise ProtoError(f"options: unknown keys {sorted(unknown)}")
    return opts


def load_scenario(name: str, proto_dir=None) -> dict:
    path = Path(proto_dir or PROTO_DIR) / f"{name}.yaml"
    if not path.is_file():
        raise ProtoError(f"no proto scenario {path.name}")
    s = _yaml(path)
    if s.get("name") != name:
        raise ProtoError(f"{path.name}: name is '{s.get('name')}', it must be '{name}'")
    unknown = set(s) - SCENARIO_KEYS
    if unknown:
        raise ProtoError(f"{path.name}: unknown keys {sorted(unknown)}")
    if not (s.get("controller") or {}).get("name"):
        raise ProtoError(f"{path.name}: names no controller")
    if not s.get("pose"):
        raise ProtoError(f"{path.name}: needs a pose block")
    return take_over(s, path.name)


def take_over(scenario: dict, name: str, root=None) -> dict:
    """The scenario with the `params` of the files it names in params.param_file (repo-relative; protoresult.param_files hashes them)
    added to its own. A parameter that both set is an error: neither may win unseen."""
    named = (scenario.get("params") or {}).get("param_file") or []
    for f in [named] if isinstance(named, str) else named:
        more = _yaml(Path(root or REPO) / f).get("params") or {}
        twice = sorted(set(more) & set(scenario["params"]))
        if twice:
            raise ProtoError(f"{name}: {', '.join(twice)} set here and in {f}")
        scenario = {**scenario, "params": {**scenario["params"], **more}}
    return scenario


def check_model(model_path, gates) -> str:
    """-> the model's sha256, or ModelHashError when it does not start with gates.yaml's prefix (brief section 9: a stop)."""
    sha = sha256_lf(model_path)
    if not sha.startswith(str(gates["model_sha256_prefix"])):
        raise ModelHashError(f"{Path(model_path).name} hashes to {sha[:12]}, gates.yaml names {gates['model_sha256_prefix']}: stop and report")
    return sha


def apply_options(model, options: dict):
    """The shared numerical options onto a compiled model (only model.opt changes)."""
    o = model.opt
    if "timestep_s" in options:
        o.timestep = float(options["timestep_s"])
    if "integrator" in options:
        if options["integrator"] not in simrun.INTEGRATORS:
            raise ProtoError(f"integrator '{options['integrator']}' must be one of {sorted(simrun.INTEGRATORS)}")
        o.integrator = simrun.INTEGRATORS[options["integrator"]]
    if "cone" in options:
        o.cone = CONES[options["cone"]]
    if "impratio" in options:
        o.impratio = float(options["impratio"])
    if "solver" in options:
        o.solver = SOLVERS[options["solver"]]
    if "iterations" in options:
        o.iterations = int(options["iterations"])
    if "ls_iterations" in options:
        o.ls_iterations = int(options["ls_iterations"])
    if "tolerance" in options:
        o.tolerance = float(options["tolerance"])
    if "noslip_iterations" in options:
        o.noslip_iterations = int(options["noslip_iterations"])
    return model


def numerics_of(model) -> dict:
    """The numerical settings a model runs with, as the result file records them."""
    o = model.opt
    inv = lambda table, v: next(k for k, x in table.items() if x == int(v))  # noqa: E731
    return {"timestep_s": float(o.timestep), "integrator": inv(simrun.INTEGRATORS, o.integrator), "cone": inv(CONES, o.cone),
            "impratio": float(o.impratio), "solver": inv(SOLVERS, o.solver), "iterations": int(o.iterations),
            "ls_iterations": int(o.ls_iterations), "tolerance": float(o.tolerance), "noslip_iterations": int(o.noslip_iterations)}


# ------------------------------------------------------------------------------ joints and the derived model

def hinge_names(model) -> list:
    return [h["name"] for h in simrun._hinges(model)]


def expand_kinds(model, kinds) -> list:
    """gates.yaml names a joint kind (tj_fe, hip_fe) or a sided joint (wrist_right): the model's hinges it covers, in model order."""
    want = set(kinds)
    return [n for n in hinge_names(model) if n in want or pm.base_name(n) in want]


def _quat_axis_angle(axis, angle):
    a = np.asarray(axis, dtype=float)
    a = a / np.linalg.norm(a)
    return np.array([math.cos(angle / 2), *(math.sin(angle / 2) * a)])


def _quat_mul(a, b):
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return np.array([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                     w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2])


def _quat_rot(q, v):
    import mujoco as mj
    out = np.zeros(3)
    mj.mju_rotVecQuat(out, np.asarray(v, dtype=float), np.asarray(q, dtype=float))
    return out


@dataclass
class Derived:
    """The model the harness simulates, and how its qpos maps back to the full model's."""
    model: object
    full: object
    locked: dict                       # joint name -> the angle it is locked at, rad
    qpos_map: list                     # (derived qpos index, full qpos index)
    full_qpos: np.ndarray              # the full model's qpos at the pose: the locked joints' angles come from here
    method: str = "removed with mujoco.MjSpec; each body fixed to its parent at the joint's starting angle"
    names: list = field(default_factory=list)

    def expand(self, qpos) -> np.ndarray:
        """A derived-model qpos (or an (n, nq) array of them) as the full model's qpos, locked joints at their start angle."""
        q = np.asarray(qpos, dtype=float)
        one = q.ndim == 1
        q = q[None, :] if one else q
        out = np.tile(self.full_qpos, (len(q), 1))
        d, f = np.array([a for a, _ in self.qpos_map]), np.array([b for _, b in self.qpos_map])
        out[:, f] = q[:, d]
        return out[0] if one else out


def derive_model(model_path, full_qpos, lock, options=None, scene=None) -> Derived:
    """Compile the model with the named hinges removed, each locked at its angle in full_qpos. options: the shared numerics.
    scene(spec): adds what stands on the floor (a chair, memo 129v); the model file is not touched."""
    import mujoco as mj
    full = mj.MjModel.from_xml_path(str(model_path))
    spec = mj.MjSpec.from_file(str(model_path))
    lock = list(lock)
    jid = {n: mj.mj_name2id(full, mj.mjtObj.mjOBJ_JOINT, n) for n in lock}
    missing = [n for n, j in jid.items() if j < 0]
    if missing:
        raise ProtoError(f"no joints {missing} to lock")
    by_body = {}
    for n, j in jid.items():
        by_body.setdefault(int(full.jnt_bodyid[j]), []).append(j)
    locked = {}
    for b, joints in by_body.items():
        own = [j for j in range(full.njnt) if full.jnt_bodyid[j] == b]
        if sorted(joints) != own:
            raise ProtoError(f"body {mj.mj_id2name(full, mj.mjtObj.mjOBJ_BODY, b)}: lock all of its joints or none")
        pos, quat = full.body_pos[b].copy(), full.body_quat[b].copy()
        for j in own:   # MuJoCo's order: each joint turns the frame the previous ones left, about its own anchor
            name = mj.mj_id2name(full, mj.mjtObj.mjOBJ_JOINT, j)
            angle = float(full_qpos[full.jnt_qposadr[j]] - full.qpos0[full.jnt_qposadr[j]])
            qj = _quat_axis_angle(full.jnt_axis[j], angle)
            p = full.jnt_pos[j]
            pos = pos + _quat_rot(quat, p - _quat_rot(qj, p))
            quat = _quat_mul(quat, qj)
            locked[name] = angle
        body = spec.body(mj.mj_id2name(full, mj.mjtObj.mjOBJ_BODY, b))
        body.pos, body.quat = pos, quat / np.linalg.norm(quat)
        for j in own:
            spec.delete(spec.joint(mj.mj_id2name(full, mj.mjtObj.mjOBJ_JOINT, j)))
    if scene is not None:
        scene(spec)
    model = spec.compile()
    model.opt.timestep = full.opt.timestep
    apply_options(model, options or {})
    qmap = []
    for j in range(model.njnt):
        name = mj.mj_id2name(model, mj.mjtObj.mjOBJ_JOINT, j)
        if model.jnt_type[j] == mj.mjtJoint.mjJNT_FREE:
            fj = next(i for i in range(full.njnt) if full.jnt_type[i] == mj.mjtJoint.mjJNT_FREE)
            width = 7
        else:
            fj, width = mj.mj_name2id(full, mj.mjtObj.mjOBJ_JOINT, name), 1
        for i in range(width):
            qmap.append((int(model.jnt_qposadr[j]) + i, int(full.jnt_qposadr[fj]) + i))
    return Derived(model=model, full=full, locked=locked, qpos_map=qmap, full_qpos=np.asarray(full_qpos, dtype=float).copy(),
                   names=simrun.qpos_names(full))


def sole_geom(model, side) -> int:
    """The foot box geom of foot_<side> (the sole is its bottom face)."""
    import mujoco as mj
    b = mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, f"foot_{side}")
    boxes = [g for g in range(model.ngeom) if model.geom_bodyid[g] == b and model.geom_type[g] == mj.mjtGeom.mjGEOM_BOX]
    if len(boxes) != 1:
        raise ProtoError(f"foot_{side} must have exactly one box geom, has {len(boxes)}")
    return boxes[0]


def sole_rect(model, side) -> np.ndarray:
    hx, hy, _ = model.geom_size[sole_geom(model, side)]
    return np.array([-hx, hx, -hy, hy])


def sole_corners_world(model, data, side) -> np.ndarray:
    """(4, 3) world positions of the sole rectangle's corners."""
    g = sole_geom(model, side)
    hx, hy, hz = model.geom_size[g]
    local = np.array([[-hx, -hy, -hz], [hx, -hy, -hz], [hx, hy, -hz], [-hx, hy, -hz]])
    return data.geom_xpos[g] + local @ data.geom_xmat[g].reshape(3, 3).T


def _root_qposadr(model) -> int:
    import mujoco as mj
    return int(model.jnt_qposadr[next(j for j in range(model.njnt) if model.jnt_type[j] == mj.mjtJoint.mjJNT_FREE)])


# ------------------------------------------------------------------------------ the initial state

@dataclass
class Setup:
    derived: Derived
    data: object
    actuated: list           # names, in model order
    passive: list
    act_dofs: np.ndarray
    seed: int


def pose_qpos(model_path, pose) -> np.ndarray:
    """The full model's qpos at the scenario's pose (simrun._apply_pose), with the pelvis moved to x = y = 0."""
    import mujoco as mj
    full = mj.MjModel.from_xml_path(str(model_path))
    data = mj.MjData(full)
    mj.mj_forward(full, data)
    simrun._apply_pose(mj, full, data, pose)
    q = data.qpos.copy()
    r = _root_qposadr(full)
    q[r:r + 2] = 0.0
    return q


def reseat(model, data):
    """Move the root vertically so the lowest sole corner is simrun.SETTLE_M below the floor; then mj_forward."""
    import mujoco as mj
    mj.mj_forward(model, data)
    low = min(sole_corners_world(model, data, s)[:, 2].min() for s in SIDES)
    data.qpos[_root_qposadr(model) + 2] -= low + simrun.SETTLE_M
    mj.mj_forward(model, data)


def setup(scenario: dict, seed: int, *, gates: dict, options: dict, model_path=None, lock_all=False, noise=True, model_edit=None,
          scene=None, start=None) -> Setup:
    """The derived model and its initial state for one case seed. lock_all: every hinge locked (the statue of the tests).
    model_edit(model): a test's change to the compiled derived model (gravity, contacts), never used by a gate.
    scene: derive_model's. start: the derived model's qpos to start from instead of the scenario's pose (sitting on a chair)."""
    import mujoco as mj
    model_path = Path(model_path or simrun.MODEL_FILE)
    check_model(model_path, gates)
    q0 = pose_qpos(model_path, scenario["pose"])
    full = mj.MjModel.from_xml_path(str(model_path))
    joints = gates["common"]["joints"]
    lock = hinge_names(full) if lock_all else expand_kinds(full, joints["locked"])
    derived = derive_model(model_path, q0, lock, options, scene)
    model = derived.model
    if model_edit is not None:
        model_edit(model)
    data = mj.MjData(model)
    for d, f in derived.qpos_map:
        data.qpos[d] = q0[f]
    if start is not None:
        data.qpos[:] = start
    actuated = expand_kinds(model, joints["actuated"])
    passive = expand_kinds(model, joints["passive"])
    hinges = {h["name"]: h for h in simrun._hinges(model)}
    act_dofs = np.array([hinges[n]["dof"] for n in actuated], dtype=int)
    if noise and actuated:
        rng = np.random.default_rng(int(seed))
        nz = gates["common"]["initial_noise"]
        da = np.radians(nz["joint_angle_deg"]) * rng.uniform(-1.0, 1.0, len(actuated))
        dv = np.radians(nz["joint_speed_deg_s"]) * rng.uniform(-1.0, 1.0, len(actuated))
        for i, n in enumerate(actuated):
            data.qpos[hinges[n]["qpos"]] += da[i]
            data.qvel[hinges[n]["dof"]] += dv[i]
    reseat(model, data)
    return Setup(derived=derived, data=data, actuated=actuated, passive=passive, act_dofs=act_dofs, seed=int(seed))


# ------------------------------------------------------------------------------ shoves and commands

def ellipse_limit(theta_deg: float, fore_aft: float, lateral: float) -> float:
    """The polar ellipse through the two limits: a b / sqrt((b cos)^2 + (a sin)^2), a fore-aft, b lateral."""
    th = math.radians(theta_deg)
    a, b = float(fore_aft), float(lateral)
    return a * b / math.sqrt((b * math.cos(th)) ** 2 + (a * math.sin(th)) ** 2)


@dataclass
class Shove:
    onset_s: float
    duration_s: float
    direction_deg: float     # 0 forward (+x), 90 to the robot's left (+y)
    delta_v_mps: float

    def force(self, mass) -> np.ndarray:
        th = math.radians(self.direction_deg)
        f = mass * self.delta_v_mps / self.duration_s
        return np.array([f * math.cos(th), f * math.sin(th), 0.0])

    def steps(self, dt) -> tuple:
        """[first, one past the last) step on which the force acts: duration_s / dt steps, so the impulse is exact."""
        k0 = int(round(self.onset_s / dt))
        return k0, k0 + int(round(self.duration_s / dt))


class Command:
    """The operator command of a gate's `command` block: stand, ramp up, hold until the pelvis has travelled the distance
    along the start line (the world x axis), ramp down at the same rate, stand stop_stand_s more, end. settle_s (M4): the
    distance is counted from where the pelvis is settle_s after the ramp up ends. Time-out: 3 x distance / speed after the
    stand without reaching the distance ends the run ("timeout")."""

    def __init__(self, block: dict, x0: float = 0.0):
        self.stand_s, self.accel, self.speed = float(block["stand_s"]), float(block["accel_mps2"]), float(block["speed_mps"])
        self.distance, self.stop_s, self.settle_s = float(block["distance_m"]), float(block["stop_stand_s"]), float(block.get("settle_s", 0.0))
        self.x0 = float(x0)
        self.timeout_s = self.stand_s + 3.0 * self.distance / self.speed
        self.section_from = None if self.settle_s else self.x0       # the start of the counted distance, along the line
        self.down_at = None
        self.v_down0 = None
        self.outcome = None

    def max_duration_s(self) -> float:
        return self.timeout_s + self.speed / self.accel + self.stop_s + 1.0

    def __call__(self, t: float, pelvis_x: float) -> tuple:
        if t < self.stand_s:
            return (0.0, 0.0, 0.0)
        up = min(self.speed, self.accel * (t - self.stand_s))
        if self.section_from is None and t >= self.stand_s + self.speed / self.accel + self.settle_s:
            self.section_from = pelvis_x
        if self.down_at is None:
            if self.section_from is not None and pelvis_x - self.section_from >= self.distance:
                self.down_at, self.v_down0 = t, up
            elif t >= self.timeout_s:
                self.outcome = "timeout"
                return (up, 0.0, 0.0)
            else:
                return (up, 0.0, 0.0)
        v = max(0.0, self.v_down0 - self.accel * (t - self.down_at))
        if v == 0.0 and t >= self.down_at + self.v_down0 / self.accel + self.stop_s:
            self.outcome = "completed"
        return (v, 0.0, 0.0)


# M5's turn on the spot as the operator asks for it. gates.yaml gives its angle and its time (180 deg within 8 s), not its rate: at
# 0.6 rad/s, reached at 1 rad/s2, the command itself takes 5.8 s and leaves 2.2 s for the time she is behind it
SPOT_TURN_RAD_S, SPOT_TURN_RAD_S2 = 0.6, 1.0


def _turn_block(gates, shape, sign) -> dict:
    """M5: the command of a turning case as pieces on a clock: {"shape", "sign", "stand_s", "pieces": [{"at_s", "ramp_s", "hold_s",
    "speed_mps", "yaw_rate_rad_s"}], "end_s"}. The stand before, the ramp and the stand after every piece are M3's (walk-0p5)."""
    g, w = gates["gates"]["turn"], gates["gates"]["walk-0p5"]["command"]
    a, stop, t = float(w["accel_mps2"]), float(w["stop_stand_s"]), float(w["stand_s"])
    pieces = []

    def add(amount, top, accel, speed, rate):
        nonlocal t
        ramp = top / accel
        pieces.append({"at_s": t, "ramp_s": ramp, "hold_s": amount / top - ramp, "speed_mps": speed, "yaw_rate_rad_s": rate})
        t += amount / top + ramp + stop

    if shape == "circle":
        v, rate = float(g["circle"]["speed_mps"]), float(g["circle"]["yaw_rate_rad_s"])
        add(2.0 * math.pi * float(g["circle"]["turns"]) * v / rate, v, a, v, sign * rate)
    else:
        b = g["out_and_back"]
        leg, v = float(b["leg_m"]), float(b["speed_mps"])
        add(leg, v, a, v, 0.0)
        add(math.radians(float(b["turn_deg"])), SPOT_TURN_RAD_S, SPOT_TURN_RAD_S2, 0.0, sign * SPOT_TURN_RAD_S)
        add(leg, v, a, v, 0.0)
    return {"shape": shape, "sign": sign, "stand_s": float(w["stand_s"]), "pieces": pieces, "end_s": t}


class TurnCommand:
    """The operator command of an M5 case (_turn_block): each piece ramps up, holds and ramps down, by the clock alone."""

    def __init__(self, block: dict):
        self.block, self.outcome, self.section_from = block, None, None

    def max_duration_s(self) -> float:
        return float(self.block["end_s"]) + 1.0

    def __call__(self, t: float, pelvis_x: float) -> tuple:
        if t >= self.block["end_s"]:
            self.outcome = "completed"
        for q in self.block["pieces"]:
            u = t - q["at_s"]
            if 0.0 <= u < 2.0 * q["ramp_s"] + q["hold_s"]:
                share = min(1.0, u / q["ramp_s"], (2.0 * q["ramp_s"] + q["hold_s"] - u) / q["ramp_s"])
                return (share * q["speed_mps"], 0.0, share * q["yaw_rate_rad_s"])
        return (0.0, 0.0, 0.0)


# M6. A held pose is measured from this long after the arms are up, as M1's quiet standing is from its reference window; and a
# commanded arm joint counts as held within the turning gate's own angle tolerance: gates.yaml names none for the arms
HOLD_REFERENCE_S = 5.0
STEP = "step_"      # a scene's boxes named so are floor to stand on (stairs, memo 129v)
ARM_JOINTS = ("shoulder_fe", "shoulder_aa", "shoulder_ier", "elbow")


def _arm_block(gates, name, at_s, hold=True) -> dict:
    """M6: the arm command of a pose of gates.yaml's payload.poses: {"pose", "at_s", "raise_s", "hold_s" (None: to the end), "lower_s",
    "target_deg": {joint: angle}, "loaded_hands", "kg"}. The arms that carry are the arms that move."""
    g = gates["gates"]["payload"]
    pose, h = g["poses"][name], g["hold"]
    target = {f"{k.removesuffix('_deg')}_{side}": float(v) for side in pose["loaded"] for k, v in pose.items() if k != "loaded"}
    return {"pose": name, "at_s": float(at_s), "raise_s": float(h["raise_s"]), "hold_s": float(h["hold_s"]) if hold else None,
            "lower_s": float(h["lower_s"]), "target_deg": target, "loaded_hands": list(pose["loaded"]), "kg": float(g["mass_per_hand_kg"])}


class ArmCommand:
    """The operator's arm command (_arm_block): from the angles the scenario's pose gives the joints (start, {joint: rad}) to the target
    along a quintic with no speed or acceleration at its ends, held, and back the same way. The command names every joint of an
    arm that moves; those without a target of their own stay at start."""

    def __init__(self, block: dict, start: dict):
        self.block = block
        self.start = {f"{j}_{side}": float(start[f"{j}_{side}"]) for side in block["loaded_hands"] for j in ARM_JOINTS}
        self.target = {**self.start, **{n: math.radians(v) for n, v in block["target_deg"].items()}}

    def __call__(self, t: float) -> dict:
        b = self.block
        u = min(1.0, max(0.0, (t - b["at_s"]) / b["raise_s"]))
        if b["hold_s"] is not None:
            u = min(u, max(0.0, 1.0 - max(0.0, t - b["at_s"] - b["raise_s"] - b["hold_s"]) / b["lower_s"]))
        s = u ** 3 * (10.0 - 15.0 * u + 6.0 * u * u)
        return {n: q + s * (self.target[n] - q) for n, q in self.start.items()}


def load_hands(model, hands, kg):
    """M6: `kg` added at the centre of mass of each named hand ("right", "left"), as record 0049's payload is
    (spine_loads.payload_model), on the compiled model in memory."""
    import mujoco as mj
    for side in hands:
        model.body_mass[mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, f"hand_{side}")] += float(kg)
    mj.mj_setConst(model, mj.MjData(model))          # on a scratch MjData: the run's own state is not touched


# ------------------------------------------------------------------------------ the trace

class Recorder:
    """Fills the trace of protometrics.py, row by row."""

    def __init__(self, model, data, n, joints):
        import mujoco as mj
        self.mj, self.model, self.n = mj, model, n
        bid = lambda name: mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, name)  # noqa: E731
        self.pelvis, self.thorax = bid("pelvis"), bid("thorax")
        ng = model.ngeom
        gb = np.asarray(model.geom_bodyid).copy()
        self.geom_body = gb
        # per-geom lookup tables; side codes are 1 + the index in SIDES, 0 for none
        self.is_floor = np.array([gb[g] == 0 and (model.geom_type[g] == mj.mjtGeom.mjGEOM_PLANE or (mj.mj_id2name(model, mj.mjtObj.mjOBJ_GEOM, g) or "").startswith(STEP))
                                  for g in range(ng)])
        self.sole = {s: sole_geom(model, s) for s in SIDES}
        self.sole_rect = {s: sole_rect(model, s) for s in SIDES}
        self.foot_code = np.zeros(ng, dtype=int)
        self.leg_code = np.zeros(ng, dtype=int)
        for i, s in enumerate(SIDES):
            self.foot_code[np.isin(gb, [bid(f"foot_{s}"), bid(f"toe_{s}")])] = i + 1
            self.leg_code[np.isin(gb, [bid(f"{p}_{s}") for p in LEG_PARTS])] = i + 1
        self.is_arm = np.isin(gb, [bid(f"{p}_{s}") for p in ARM_PARTS for s in SIDES])
        self.root_com_body = int(model.body_rootid[self.pelvis])
        hinges = {h["name"]: h for h in simrun._hinges(model)}
        self.joints = list(joints)
        self.dofs = np.array([hinges[n]["dof"] for n in joints], dtype=int)
        self.qadr = np.array([hinges[n]["qpos"] for n in joints], dtype=int)
        self.ranges = {n: hinges[n]["limit"] for n in joints if hinges[n]["limit"] is not None}
        self.weight = float(model.body_mass.sum() * abs(model.opt.gravity[2]))
        nj = len(joints)
        z = lambda *shape: np.zeros((n, *shape))  # noqa: E731
        self.tr = {"t": z(), "pelvis_z": z(), "trunk_cos_tilt": z(), "other_floor": np.zeros(n, bool), "com_xy": z(2), "com_vel_xy": z(2),
                   "pelvis_xy": z(2), "pelvis_yaw": z(), "trunk_pitch": z(), "leg_leg": np.zeros(n, bool), "arm_body": np.zeros(n, bool),
                   "q": z(nj), "qd": z(nj), "tau": z(nj), "command": z(3), "shove_n": z(3)}
        self.feet = {s: {"fz": z(), "cop_sole": np.full((n, 2), np.nan), "corner_z": z(4), "low_z": z(), "centre_xy": z(2), "slip_vel_xy": z(2),
                         "yaw": z(), "roll": z(), "force": z(3)} for s in SIDES}
        self.pelvis_z0 = float(data.xpos[self.pelvis][2])
        hx = {s: model.geom_size[self.sole[s]] for s in SIDES}
        self.corners = {s: np.array([[-h[0], -h[1], -h[2]], [h[0], -h[1], -h[2]], [h[0], h[1], -h[2]], [-h[0], h[1], -h[2]]]) for s, h in hx.items()}
        self.boxes = {s: [int(b) for b in np.flatnonzero(self.foot_code == i + 1)] for i, s in enumerate(SIDES)}   # foot and toe
        self.f6 = np.zeros(6)
        self.last_force = {s: np.zeros(3) for s in SIDES}
        self.fall_cfg = None

    def pre(self, k, data, t):
        """The state at the start of step k (between mj_step1 and mj_step2)."""
        tr, mj = self.tr, self.mj
        tr["t"][k] = t
        tr["pelvis_z"][k] = data.xpos[self.pelvis][2]
        tr["pelvis_xy"][k] = data.xpos[self.pelvis][:2]
        pm_ = data.xmat[self.pelvis]
        yaw = math.atan2(pm_[3], pm_[0])
        tr["pelvis_yaw"][k] = yaw
        th = data.xmat[self.thorax]
        tr["trunk_cos_tilt"][k] = th[8]
        tr["trunk_pitch"][k] = math.atan2(th[2] * math.cos(yaw) + th[5] * math.sin(yaw), th[8])
        tr["com_xy"][k] = data.subtree_com[0][:2]
        mj.mj_subtreeVel(self.model, data)
        tr["com_vel_xy"][k] = data.subtree_linvel[0][:2]
        tr["q"][k] = data.qpos[self.qadr]
        tr["qd"][k] = data.qvel[self.dofs]
        tr["tau"][k] = data.qfrc_applied[self.dofs]
        for s in SIDES:
            g = self.sole[s]
            R = data.geom_xmat[g].reshape(3, 3)
            f = self.feet[s]
            f["corner_z"][k] = data.geom_xpos[g][2] + self.corners[s] @ R[2]
            f["low_z"][k] = min(data.geom_xpos[b][2] - np.abs(data.geom_xmat[b][6:9]) @ self.model.geom_size[b] for b in self.boxes[s])
            f["centre_xy"][k] = (data.geom_xpos[g] + R[:, 2] * self.corners[s][0, 2])[:2]
            f["yaw"][k] = math.atan2(R[1, 0], R[0, 0])
            f["roll"][k] = math.asin(max(-1.0, min(1.0, R[2, 1])))

    def post(self, k, data):
        """The contacts of step k, after mj_step2 solved their forces. -> True when a fall condition holds."""
        tr = self.tr
        c = self.contacts(data, with_kinematics=True)
        tr["other_floor"][k], tr["leg_leg"][k], tr["arm_body"][k] = c["other"], c["leg"], c["arm"]
        for i, s in enumerate(SIDES):
            f = self.feet[s]
            mine = c["code"] == i + 1
            fz = float(c["normal"][mine].sum())
            force = c["force"][mine].sum(axis=0)
            f["fz"][k] = fz
            f["force"][k] = force
            self.last_force[s] = force
            if fz > 0.0:
                w = c["normal"][mine][:, None] / fz
                g = self.sole[s]
                R = data.geom_xmat[g].reshape(3, 3)
                cop = (w * c["pos"][mine]).sum(axis=0)
                f["cop_sole"][k] = (R.T @ (cop - data.geom_xpos[g]))[:2]
                f["slip_vel_xy"][k] = (w * c["vel"][mine]).sum(axis=0)[:2]
        cfg = self.fall_cfg
        if cfg is None:
            return False
        return bool(tr["pelvis_z"][k] < cfg["pelvis_height_fraction"] * self.pelvis_z0
                    or tr["trunk_cos_tilt"][k] < math.cos(math.radians(cfg["trunk_tilt_deg"]))
                    or (cfg.get("floor_contact_other_than_feet") and c["other"]))

    def initial_forces(self, data):
        """Each foot's floor force in the state after the initial mj_forward (the controller's first foot_force)."""
        c = self.contacts(data)
        self.last_force = {s: c["force"][c["code"] == i + 1].sum(axis=0) for i, s in enumerate(SIDES)}

    def contacts(self, data, with_kinematics=False) -> dict:
        """The contacts in `data`, classified: per floor contact of a foot or toe geom its side code, normal force, force on the
        foot (world), point and (with_kinematics) the point's velocity as a material point of its body; and whether another
        geom touches the floor (other), the legs touch each other (leg), an arm touches another body (arm)."""
        n = data.ncon
        empty = {"code": np.zeros(0, int), "normal": np.zeros(0), "force": np.zeros((0, 3)), "pos": np.zeros((0, 3)), "vel": np.zeros((0, 3)),
                 "other": False, "leg": False, "arm": False}
        if n == 0:
            return empty
        con = data.contact
        geom = np.asarray(con.geom[:n])
        g1, g2 = geom[:, 0], geom[:, 1]
        f1, f2 = self.is_floor[g1], self.is_floor[g2]
        floor = f1 | f2
        g = np.where(f1, g2, g1)                       # the geom that is not the floor
        code = np.where(floor, self.foot_code[g], 0)
        lc1, lc2 = self.leg_code[g1], self.leg_code[g2]
        out = {"other": bool((floor & (code == 0)).any()),
               "leg": bool((~floor & (lc1 > 0) & (lc2 > 0) & (lc1 != lc2)).any()),
               "arm": bool((~floor & (self.is_arm[g1] | self.is_arm[g2]) & (self.geom_body[g1] != self.geom_body[g2])).any())}
        idx = np.flatnonzero(code > 0)
        if idx.size == 0:
            return {**empty, **out}
        f6 = np.zeros((idx.size, 6))
        for j, i in enumerate(idx):
            self.mj.mj_contactForce(self.model, data, int(i), f6[j])
        frames = np.asarray(con.frame[:n])[idx].reshape(-1, 3, 3)          # rows: normal (from geom1 to geom2), tangents
        sign = np.where(f1[idx], 1.0, -1.0)                                 # the force pushes geom2 along +normal
        force = sign[:, None] * np.einsum("nij,ni->nj", frames, f6[:, :3])
        pos = np.asarray(con.pos[:n])[idx]
        out.update(code=code[idx], normal=f6[:, 0].copy(), force=force, pos=pos)
        if with_kinematics:
            cv = data.cvel[self.geom_body[g[idx]]]                          # [angular; linear at the root subtree's com]
            r = pos - data.subtree_com[self.root_com_body]
            w = cv[:, :3]
            out["vel"] = cv[:, 3:] + np.column_stack((w[:, 1] * r[:, 2] - w[:, 2] * r[:, 1], w[:, 2] * r[:, 0] - w[:, 0] * r[:, 2],
                                                      w[:, 0] * r[:, 1] - w[:, 1] * r[:, 0]))   # w x r (np.cross costs 50 us a call)
        else:
            out["vel"] = np.zeros((idx.size, 3))
        return out

    def finish(self, done) -> dict:
        tr = {k: v[:done] for k, v in self.tr.items()}
        tr["pelvis_yaw"] = np.unwrap(tr["pelvis_yaw"])
        tr.update(weight_n=self.weight, pelvis_z0=self.pelvis_z0, joints=list(self.joints), joint_range=dict(self.ranges))
        tr["feet"] = {}
        for s in SIDES:
            f = {k: v[:done] for k, v in self.feet[s].items()}
            f["yaw"] = np.unwrap(f["yaw"])
            f["sole_rect"] = self.sole_rect[s].copy()
            tr["feet"][s] = f
        return tr


# ------------------------------------------------------------------------------ controllers

def is_contract(module) -> bool:
    return getattr(module, "CONTRACT", None) == CONTRACT


def whole_steps(seconds: float, dt: float, what: str) -> int:
    n = seconds / dt
    k = int(round(n))
    if abs(n - k) > STEP_TOL * max(1.0, abs(n)):
        raise ProtoError(f"{what} of {seconds} s is not a whole number of {dt} s steps")
    return k


class ContractDriver:
    """Runs a proto/1 controller: act() every `period` steps on a copy of the observation, output held between calls,
    applied `delay` steps after the observation it came from, on the actuated dofs only (everything else gets zero)."""

    def __init__(self, module, setup_: Setup, params: dict, delay_s: float = 0.0):
        model = setup_.derived.model
        self.module, self.dt = module, float(model.opt.timestep)
        info = module.reset(copy.deepcopy(model), {**(params or {}), "actuated": list(setup_.actuated), "dt": self.dt})
        if not isinstance(info, dict) or "rate_hz" not in info:
            raise ProtoError("reset() must return a dict with rate_hz")
        self.rate_hz = float(info["rate_hz"])
        self.period = whole_steps(1.0 / self.rate_hz, self.dt, "the control period")
        if self.period < 1:
            raise ProtoError(f"rate {self.rate_hz} Hz is above the simulation rate")
        self.delay = whole_steps(float(delay_s), self.dt, "the delay")
        self.dofs = setup_.act_dofs
        self.held = np.zeros(len(self.dofs))
        self.queue = deque()
        self.calls = 0

    def before(self, k, model, data, obs):
        if k % self.period == 0:
            u = np.asarray(self.module.act(obs()), dtype=float).reshape(-1)
            if u.shape != (len(self.dofs),):
                raise ProtoError(f"act() returned {u.shape[0]} torques for {len(self.dofs)} actuated joints")
            self.queue.append((k + self.delay, u.copy()))
            self.calls += 1
        while self.queue and self.queue[0][0] <= k:
            self.held = self.queue.popleft()[1]
        data.qfrc_applied[:] = 0.0
        data.qfrc_applied[self.dofs] = self.held


class LegacyDriver:
    """A simrun controller module (reset(model, data, params), step(model, data, t)), run unchanged every step."""

    def __init__(self, module, setup_: Setup, params: dict, seed: int):
        self.module = module
        self.rate_hz = 1.0 / float(setup_.derived.model.opt.timestep)
        module.reset(setup_.derived.model, setup_.data, {**(params or {}), "seed": seed})

    def before(self, k, model, data, obs):
        self.module.step(model, data, data.time)


def make_driver(module, setup_: Setup, params: dict, delay_s: float = 0.0):
    if is_contract(module):
        return ContractDriver(module, setup_, params, delay_s)
    if hasattr(module, "step") and hasattr(module, "reset"):
        if delay_s:
            raise ProtoError("a delay needs a proto/1 controller")
        return LegacyDriver(module, setup_, params, setup_.seed)
    raise ProtoError(f"{getattr(module, '__name__', module)} is neither a proto/1 nor a legacy controller")


# ------------------------------------------------------------------------------ one simulation

@dataclass
class Sim:
    trace: dict
    outcome: str
    steps: int
    wall_s: float
    controller: dict
    qpos: np.ndarray | None = None       # derived qpos, every keep_qpos_every steps
    qpos_t: np.ndarray | None = None
    section_from_m: float | None = None
    warnings: dict = field(default_factory=dict)


def solver_warnings(data) -> dict:
    """{warning name: count} of every MuJoCo warning raised so far."""
    import mujoco as mj
    names = [n for n in dir(mj.mjtWarning) if n.startswith("mjWARN_")]
    return {n: int(data.warning[int(getattr(mj.mjtWarning, n))].number) for n in names if data.warning[int(getattr(mj.mjtWarning, n))].number}


def step_count(duration_s: float, dt: float) -> int:
    """The steps that cover duration_s: the last ends at or past it (round() fell up to half a step short of a held-out
    onset's rest window, which is off the timestep grid)."""
    return int(math.ceil(float(duration_s) / float(dt) - 1e-6))


def simulate(setup_: Setup, driver=None, *, duration_s: float, shove: Shove | None = None, command: Command | None = None, arms: ArmCommand | None = None,
             chair=None, stairs=None, fall: dict | None = None, disturb=None, on_row=None, keep_qpos_every: int | None = None) -> Sim:
    """Step the setup's model through simrun.step_loop. driver: a ContractDriver or LegacyDriver (None: no torque at all).
    chair(t): the operator's word "sit" or "stand", added to the observation as "chair" (memo 129v).
    stairs(t): None or the stairs she is to go up or down now, added as "stairs" (wbc_stairs.py's docstring).
    fall: gates.yaml's common.fall (None: never stop for a fall). disturb(k, model, data): a test's extra xfrc_applied.
    on_row(k, model, data, recorder): after row k is complete (recordings)."""
    import mujoco as mj
    model, data = setup_.derived.model, setup_.data
    dt = float(model.opt.timestep)
    n = step_count(command.max_duration_s() if command is not None else duration_s, dt)
    joints = hinge_names(model)
    rec = Recorder(model, data, n, joints)
    rec.fall_cfg = fall
    rec.initial_forces(data)
    pelvis = rec.pelvis
    mass = float(model.body_mass.sum())
    shove_steps = shove.steps(dt) if shove is not None else (0, 0)
    shove_f = shove.force(mass) if shove is not None else np.zeros(3)
    cmd = [(0.0, 0.0, 0.0)]
    kept, kept_t = [], []

    def obs():
        return {"t": float(data.time), "qpos": data.qpos.copy(), "qvel": data.qvel.copy(),
                "foot_force": {s: rec.last_force[s].copy() for s in SIDES}, "command": tuple(float(c) for c in cmd[0]),
                "arms": arms(float(data.time)) if arms is not None else {}, **({"chair": chair(float(data.time))} if chair is not None else {}),
                **({"stairs": stairs(float(data.time))} if stairs is not None else {})}

    def before(k):
        t = k * dt
        if command is not None:
            cmd[0] = command(t, float(data.xpos[pelvis][0]))
        if driver is not None:
            driver.before(k, model, data, obs)
        data.xfrc_applied[:] = 0.0
        if shove_steps[0] <= k < shove_steps[1]:
            # xfrc_applied acts at the body's centre of mass: the torque (origin - com) x F moves it to the body origin
            data.xfrc_applied[pelvis, :3] = shove_f
            data.xfrc_applied[pelvis, 3:] = np.cross(data.xpos[pelvis] - data.xipos[pelvis], shove_f)
            rec.tr["shove_n"][k] = shove_f
        if disturb is not None:
            disturb(k, model, data)
        rec.tr["command"][k] = cmd[0]
        rec.pre(k, data, t)
        if keep_qpos_every and k % keep_qpos_every == 0:
            kept.append(data.qpos.copy())
            kept_t.append(t)

    def after(k):
        fell = rec.post(k, data)
        if on_row is not None:
            on_row(k, model, data, rec)
        if fell:
            return "fell"
        if command is not None and command.outcome:
            return command.outcome
        return None

    t0 = time.perf_counter()
    outcome, done = simrun.step_loop(mj, model, data, n, before, after)
    wall = time.perf_counter() - t0
    warnings = solver_warnings(data)
    ctrl = {"rate_hz": driver.rate_hz if driver is not None else None}
    return Sim(trace=rec.finish(done), outcome=outcome, steps=done, wall_s=wall, controller=ctrl,
               qpos=np.array(kept) if kept else None, qpos_t=np.array(kept_t) if kept else None,
               section_from_m=None if command is None else command.section_from, warnings=warnings)


# ------------------------------------------------------------------------------ cases

def _fmt(x: float) -> str:
    return f"{x:.2f}".replace(".", "p")


def _push_case(milestone, push_cfg, direction, fraction, onset, case_id, held_out) -> dict:
    limit = ellipse_limit(direction, push_cfg["delta_v_fore_aft_mps"], push_cfg["delta_v_lateral_mps"])
    return {"id": case_id, "milestone": milestone, "kind": "push", "held_out": held_out,
            "push": {"direction_deg": float(direction), "fraction": float(fraction), "limit_mps": limit, "delta_v_mps": fraction * limit,
                     "onset_s": float(onset), "duration_s": float(push_cfg["duration_s"])}}


def _uniform(spec: str) -> tuple:
    """'uniform 5 to 8' -> (5.0, 8.0)."""
    words = str(spec).split()
    if len(words) != 4 or words[0] != "uniform" or words[2] != "to":
        raise ProtoError(f"cannot read '{spec}' as 'uniform A to B'")
    return float(words[1]), float(words[3])


def held_out_rng(held_out_seed: str, milestone: str):
    """The held-out cases' generator: the commit's first 8 hex digits and the milestone (so two gates on one commit differ)."""
    return np.random.default_rng([int(str(held_out_seed), 16), zlib.crc32(milestone.encode("utf-8"))])


def gate_cases(gates: dict, milestone: str, held_out_seed: str | None = None) -> list:
    """The cases of a gate, published first; held-out cases only when a seed is given."""
    g = gates["gates"][milestone]
    out = []
    if milestone == "harness":
        out.append({"id": "stand-10s", "milestone": milestone, "kind": "stand", "held_out": False, "duration_s": float(g["pd_hold_stand_s"])})
    elif milestone in ("stand", "step"):
        if milestone == "stand":
            out.append({"id": "quiet", "milestone": milestone, "kind": "quiet", "held_out": False, "duration_s": float(g["quiet"]["duration_s"])})
        p = g["push"]
        for d in p["published"]["directions_deg"]:
            for f in p["published"]["fractions"]:
                out.append(_push_case(milestone, p, d, f, PUBLISHED_ONSET_S, f"push-{int(d):03d}-{_fmt(f)}", False))
        if held_out_seed is not None:
            h = p["held_out"]
            rng = held_out_rng(held_out_seed, milestone)
            for i in range(int(h["count"])):
                d, f, o = rng.uniform(*_uniform(h["direction_deg"])), rng.uniform(*_uniform(h["fraction"])), rng.uniform(*_uniform(h["onset_s"]))
                out.append(_push_case(milestone, p, d, f, o, f"held-{i + 1}", True))
        for c in out:
            if c["kind"] == "push":
                c["duration_s"] = run_length_s(gates, milestone, c["push"]["onset_s"])
    elif milestone.startswith("walk-"):
        out.append({"id": milestone, "milestone": milestone, "kind": "walk", "held_out": False, "command": dict(g["command"]),
                    "band_mps": list(g["mean_speed_mps"])})
        if held_out_seed is not None:
            h = g["held_out"]
            v = float(held_out_rng(held_out_seed, milestone).uniform(*_uniform(h["speed_mps"])))
            cmd = {**g["command"], "speed_mps": v, "distance_m": float(h["distance_m"])}
            tol = float(h["mean_speed_tolerance"])
            out.append({"id": "held-walk", "milestone": milestone, "kind": "walk", "held_out": True, "command": cmd,
                        "band_mps": [v * (1 - tol), v * (1 + tol)]})
    elif milestone == "turn":
        for shape in ("circle", "out-and-back"):
            for name, sign in (("left", 1), ("right", -1)):
                out.append({"id": f"{shape}-{name}", "milestone": milestone, "kind": "turn", "held_out": False,
                            "turn": _turn_block(gates, shape, sign)})
    elif milestone == "payload":
        stand, w = gates["gates"]["walk-0p5"]["command"], g["walk"]
        for name in g["poses"]:
            arms = _arm_block(gates, name, stand["stand_s"])
            out.append({"id": f"hold-{name.replace('_', '-')}", "milestone": milestone, "kind": "hold", "held_out": False, "arms": arms,
                        "duration_s": arms["at_s"] + arms["raise_s"] + arms["hold_s"] + arms["lower_s"] + float(stand["stop_stand_s"])})
        # the arms rise during the walk command's own opening stand, which lasts as long as the raise
        out.append({"id": f"walk-{w['pose'].replace('_', '-')}", "milestone": milestone, "kind": "walk", "held_out": False,
                    "command": dict(w["command"]), "band_mps": list(w["mean_speed_mps"]), "arms": _arm_block(gates, w["pose"], 0.0, hold=False)})
    else:
        raise ProtoError(f"no case construction for gate '{milestone}' yet")
    return out


def run_length_s(gates, milestone, onset_s) -> float:
    g = gates["gates"][milestone]
    if milestone == "stand":
        return onset_s + g["push"]["recover"]["within_s"] + 1.0
    a = g["at_rest"]
    return onset_s + a["within_s"] + a["both_feet_loaded_for_s"]


def _is_must_step(gates, case) -> bool:
    """gates.yaml step.must_step_cases: 'fore-aft at fraction 1.0' -> directions 0 and 180 at fraction 1.0."""
    p = case.get("push") or {}
    return (case["milestone"] == "step" and not case["held_out"] and abs(p.get("fraction", 0) - 1.0) < 1e-9
            and min(abs((p["direction_deg"] % 360.0) - a) for a in (0.0, 180.0, 360.0)) < 1e-9)


def walk_section(case, sim_section_from=None) -> tuple:
    """(from_m, to_m) along the start line over which mean speed and cadence are measured. M3 (no settle_s): 2 m to the
    distance (gates.yaml '# over 2 m to 10 m', the held-out walk the same to its own distance). M4 (settle_s): the section
    starts where the pelvis is settle_s after the ramp up and runs distance_m."""
    c = case["command"]
    if c.get("settle_s"):
        if sim_section_from is None:
            return None, None
        return float(sim_section_from), float(sim_section_from) + float(c["distance_m"])
    return 2.0, float(c["distance_m"])


def measures(trace, case, gates, sim_section_from=None) -> tuple:
    """-> (gating findings beyond the rule set, report-only findings) of a case."""
    g = gates["gates"][case["milestone"]]
    gating, report = [], []
    kind = case["kind"]
    if case["milestone"] == "payload":
        a, tol = case["arms"], gates["gates"]["turn"]["out_and_back"]["final_heading_deg"]
        up = a["at_s"] + a["raise_s"]
        if kind == "hold":
            down = up + a["hold_s"]
            gating.append(pm.quiet_excursion(trace, g["hold"]["com_excursion_mm"], (up, up + HOLD_REFERENCE_S), down))
            gating.append(pm.arm_pose(trace, up + HOLD_REFERENCE_S, down, a["target_deg"], tol))
            return gating, report
        g = g["walk"]
        gating.append(pm.arm_pose(trace, up + HOLD_REFERENCE_S, float(trace["t"][-1]), a["target_deg"], tol))
    if kind == "quiet":
        gating.append(pm.quiet_excursion(trace, g["quiet"]["com_excursion_mm"]))
        if "knee_flexion_max_deg" in g["quiet"]:
            gating.append(pm.knee_bend(trace, g["quiet"]["knee_flexion_max_deg"]))
    elif kind == "push" and case["milestone"] == "stand":
        r = g["push"]["recover"]
        gating += pm.push_recovery(trace, case["push"]["onset_s"], r["within_s"], r["com_within_mm"], r["com_speed_mps"])
    elif kind == "push" and case["milestone"] == "step":
        a = g["at_rest"]
        gating += pm.at_rest(trace, case["push"]["onset_s"], a["within_s"], a["com_speed_mps"], a["both_feet_loaded_for_s"], gates["walking_rules"]["loaded_min_bw"])
        steps = pm.step_count(trace, case["push"]["onset_s"], g["max_steps"])
        gating.append(steps)
        if _is_must_step(gates, case):
            report.append(pm.finding("must_step", True, steps["value"], None, "steps",
                                     detail="survived without a step: a finding, not a fail" if steps["value"] == 0 else "stepped, as expected"))
    elif kind == "walk":
        a, b = walk_section(case, sim_section_from)
        if a is None:
            gating.append(pm.finding("mean_speed", False, None, list(case["band_mps"]), "m/s", detail="the section never began"))
        else:
            gating.append(pm.mean_speed(trace, a, b, case["band_mps"]))
        gating.append(pm.lateral_deviation(trace, g["lateral_deviation_m"]))
        if "final_heading_deg" in g:
            gating.append(pm.final_heading(trace, g["final_heading_deg"]))
        if a is not None:
            if "cadence_spm" in g and not case["held_out"]:
                gating.append(pm.cadence(trace, a, b, g["cadence_spm"]))
            else:
                band = (g.get("report_only") or {}).get("cadence_spm_band")
                report.append({**pm.cadence(trace, a, b, None), "detail": f"report only; human band {band}" if band else "report only"})
            if "trunk_pitch_peak_to_peak_deg" in g:
                gating.append(pm.trunk_pitch_swing(trace, a, b, g["trunk_pitch_peak_to_peak_deg"]))
    elif kind == "turn":
        c = case["turn"]
        if c["shape"] == "circle":
            q, b = c["pieces"][0], g["circle"]
            gating.append(pm.circle_radius(trace, q["at_s"] + q["ramp_s"], q["at_s"] + q["ramp_s"] + q["hold_s"], b["radius_m"]))
            gating.append(pm.heading_change(trace, b["heading_change_deg"], c["sign"]))
        else:
            # leg_length is not in gates.yaml: without it a robot that never walked would end where it began. Its tolerance is the
            # gate's own for the final position
            b, turn, back = g["out_and_back"], c["pieces"][1]["at_s"], c["pieces"][2]["at_s"]
            angle = c["sign"] * float(b["turn_deg"])
            gating.append(pm.leg_length(trace, turn, b["leg_m"], b["final_position_m"]))
            gating.append(pm.turn_time(trace, turn, back, angle, b["final_heading_deg"], b["turn_within_s"]))
            gating.append(pm.turn_drift(trace, turn, back, b["turn_drift_m"]))
            gating.append(pm.final_position(trace, b["final_position_m"]))
            gating.append(pm.final_heading(trace, b["final_heading_deg"], angle))
    return gating, report


HARNESS_RULES = ["fall"]                                                   # gate M0 (a): pd_hold stands 10 s with no fall
HARNESS_REPORT_RULES = ["joints", "torque_sanity", "leg_self_contact"]     # the rest of every gate's rules, reported at M0


def walking_rules_from_s(case) -> float:
    """gates.yaml walking_rules: "M2 after the push, M3 to M6 while moving". The walking rules are applied to the trace from the
    push onset (M2) or from the end of the command's opening stand (walks); the other rules to the whole trace."""
    if case["kind"] == "push":
        return float(case["push"]["onset_s"])
    if case["kind"] == "walk":
        return float(case["command"]["stand_s"])
    if case["kind"] == "turn":
        return float(case["turn"]["stand_s"])
    return 0.0


def subtrace(trace, start_s) -> dict:
    """The trace from start_s on (every per-step array cut; the constants kept)."""
    keep = trace["t"] >= start_s - 1e-12
    n = len(trace["t"])
    out = {k: (v[keep] if isinstance(v, np.ndarray) and v.shape[:1] == (n,) else v) for k, v in trace.items() if k != "feet"}
    out["feet"] = {s: {k: (v[keep] if k != "sole_rect" else v) for k, v in f.items()} for s, f in trace["feet"].items()}
    return out


def case_findings(trace, case, gates, outcome, sim_section_from=None) -> tuple:
    """-> (findings that decide the case, report-only findings)."""
    if case["milestone"] == "harness":
        rules, report = HARNESS_RULES, pm.apply_rules(trace, gates, HARNESS_REPORT_RULES)
    else:
        rules, report = gates["gates"][case["milestone"]]["rules"], []
        if case["milestone"] == "payload":           # its last two entries say which case each of the two rule sets is for
            own = "standing_rules" if case["kind"] == "hold" else "walking_rules"
            rules = [r for r in rules if not r.startswith(("standing_rules", "walking_rules"))] + [own]
    findings = pm.apply_rules(trace, gates, [r for r in rules if r != "walking_rules"])
    if "walking_rules" in rules:
        findings += pm.apply_rules(subtrace(trace, walking_rules_from_s(case)), gates, ["walking_rules"])
    more, more_report = measures(trace, case, gates, sim_section_from)
    findings += more
    report += more_report
    findings.append(pm.finding("diverged", outcome != "diverged", 1 if outcome == "diverged" else 0, 0, "runs",
                               trace["t"][-1] if outcome == "diverged" and len(trace["t"]) else None))
    report += [f for f in findings if f["metric"] == "arm_body_contact"]     # counted and reported, never a fail (gates.yaml)
    findings = [f for f in findings if f["metric"] != "arm_body_contact"]
    return findings, report


def run_case(case: dict, seed: int, scenario: dict, *, gates=None, options=None, model_path=None, controllers_dir=None,
             timestep_scale: float = 1.0, controller=None, on_row=None, keep_qpos_every=None, experiment=None) -> dict:
    """Simulate one case with one noise seed. -> {"trace", "findings", "report", "passed", "outcome", "sim", "setup", "loads"}.
    experiment(setup, driver) -> driver: a report-only experiment's change to the plant, or to the torque on its way there
    (protoexperiment.py), made after the controller was given its copy of the model; never used by a gate."""
    gates = gates or load_gates()
    options = dict(options if options is not None else load_options())
    if timestep_scale != 1.0:
        options["timestep_s"] = float(options["timestep_s"]) * timestep_scale
    su = setup(scenario, seed, gates=gates, options=options, model_path=model_path)
    module = controller if controller is not None else simrun.load_controller(scenario["controller"], controllers_dir)
    driver = make_driver(module, su, scenario.get("params") or {}, float(scenario.get("delay_s", 0.0)))
    if experiment is not None:
        driver = experiment(su, driver)
    shove = command = None
    if case["kind"] == "push":
        p = case["push"]
        shove = Shove(p["onset_s"], p["duration_s"], p["direction_deg"], p["delta_v_mps"])
    if case["kind"] == "walk":
        command = Command(case["command"], float(su.data.qpos[_root_qposadr(su.derived.model)]))
    if case["kind"] == "turn":
        command = TurnCommand(case["turn"])
    arms = None
    if case.get("arms"):
        # the weights go into the plant after the controller was given its copy of the model: it is not told about them
        load_hands(su.derived.model, case["arms"]["loaded_hands"], case["arms"]["kg"])
        arms = ArmCommand(case["arms"], dict(zip(su.derived.names, su.derived.full_qpos)))
    sim = simulate(su, driver, duration_s=float(case.get("duration_s") or 0.0), shove=shove, command=command, arms=arms, fall=gates["common"]["fall"],
                   on_row=on_row, keep_qpos_every=keep_qpos_every)
    if case.get("arms"):
        sim.trace["hand_kg"] = {side: float(case["arms"]["kg"]) for side in case["arms"]["loaded_hands"]}
    findings, report = case_findings(sim.trace, case, gates, sim.outcome, sim.section_from_m)
    ver = str(getattr(module, "VERSION", ""))
    return {"trace": sim.trace, "findings": findings, "report": report, "passed": all(f["ok"] for f in findings), "outcome": sim.outcome,
            "sim": sim, "setup": su, "loads": pm.joint_loads(sim.trace), "controller": {"name": scenario["controller"]["name"], "version": ver,
                                                                                          "rate_hz": sim.controller["rate_hz"]}}


# ------------------------------------------------------------------------------ command line (the gate runner is protogate.py)

def main(argv=None) -> int:
    import protogate
    return protogate.main(argv)


if __name__ == "__main__":
    sys.exit(main())
