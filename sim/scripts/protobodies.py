"""
Part A of the first learning stage: 100 bodies that differ from what the controller is told. `fy proto bodies`. Report only, never a gate.

Every body is Freyja with all of these errors at once (Joe approved the list and the ranges on 2026-12-25; they were written before any
run). The controller is given the nominal robot, as in the gates:

  mass         each segment's mass and inertia x 0.8 to 1.2, drawn for each segment (its centre of mass inside the segment stays)
  strength     each actuated joint gives 80 to 100 % of the torque the controller asks for
  delay        the torque arrives 2 to 4 ms after the sensing, in whole simulation steps. She is told 4 ms: the controller takes a delay
               only in whole control periods of 2 ms, and memo 129i found that a real delay above the told one is the dangerous side
  friction     sliding friction of feet and floor 0.5 to 1.0
  joint_angle  each joint's angle sensor is off by up to 0.25 deg, fixed for the run (memo 139's bound for a joint)
  tilt         the trunk's tilt sensor is off by up to 0.8 deg in any direction, fixed for the run (the sensor of memo 139)
  bumps        a floor whose highest and lowest points are up to 10 mm apart, smooth, a bump about as long as her foot

A kind that is switched off is as in the gates (told 0 ms and 0 ms for the delay). A draw depends only on SEED, the body's number, the
kind and the name of the segment or joint, so body 17 is the same body in every task, with every other kind on or off, and later.

What the sensors do. The controller's position of the pelvis comes from the harness, which no robot has. With a wrong angle or tilt an
exact pelvis position would put both feet through or above the floor, so Sensors does what a real estimator does: it takes the pelvis
to be where it must be for the loaded foot to be where it is. Forces and the pelvis speed are turned by the tilt error too.

Tasks, on the gates' own published cases: walk-0p5, walk-1p4, circle (left for even bodies, right for odd ones) and shoves (standing,
the full-strength shoves of the stand gate from four sides). A body HANDLES a task when it ends the run on its feet: no fall, no
divergence, no time-out. The gates' other rules are counted beside that and not required: a toe that touches early is no reason to
send a robot back, and some of the rules measure heights above a flat floor.

Nothing the gates hash is changed. The plant is edited in memory through proto.run_case's `experiment` hook, and floor() lets the
recorder count a height field as floor for the length of one run.

    fy proto bodies [--only a,b | --without a,b] [--scale S] [--bodies 0-99] [--tasks a,b] [--jobs N] [--dev]
    fy proto bodies --record TASK --body N [--view side|front] [--only ...] [--out DIR]

Writes sim/benchmarks/proto_bodies_<set>.json, schema proto-bodies/1 (`all`, `only-mass`, `without-delay`, `only-mass-x1p5`): inputs
hashed as the gate results are, per body what is wrong with it, per task the outcome, the fall time and the gate rules it broke.
Finished runs are kept in .fy-cache/proto/bodies/ under the hash of the inputs, so an interrupted set goes on where it stopped.
A set of fewer bodies or tasks is refused the tracked file. No timestamps or absolute paths.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import json
import math
import sys
import tempfile
import zlib
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

import proto
import protoexperiment as ex
import protoresult as pr

REPO = proto.REPO
SCHEMA = "proto-bodies/1"
SEED = 20261225                 # of the whole set; a new set of bodies (Part B's test bodies) gets another one
COUNT = 100
KINDS = ("mass", "strength", "delay", "friction", "joint_angle", "tilt", "bumps")
MASS, STRENGTH_LOSS, FRICTION_LOSS = 0.2, 0.2, 0.5
JOINT_DEG, TILT_DEG, BUMP_M = 0.25, 0.8, 0.010
DELAY_MID_S, DELAY_HALF_S, DELAY_TOLD_S = 0.003, 0.001, 0.004
# the bumpy floor: a grid of 0.1 m over everything the tasks walk on, smoothed over BUMP_LENGTH_M, flat where she starts
FLOOR_X, FLOOR_Y, FLOOR_CELL_M, BUMP_LENGTH_M, FLAT_START_M = (-3.0, 35.0), (-4.0, 4.0), 0.1, 0.12, 0.4
PLANE_DROP_M = 0.05             # the flat floor waits this far below the bumpy one, past its edges
FLOOR_NAME = "bumps"
SHOVE_CASES = ("push-000-1p00", "push-090-1p00", "push-180-1p00", "push-270-1p00")
TASKS = ("walk-0p5", "walk-1p4", "circle", "shoves")


def unit(body: int, kind: str, name: str = "") -> float:
    """The draw of one number, uniform in 0 to 1."""
    return float(np.random.default_rng([SEED, int(body), zlib.crc32(f"{kind}:{name}".encode("utf-8"))]).uniform())


# ------------------------------------------------------------------------------ the errors in the plant and on the way

class Weak:
    """A driver whose joints give only a share of the torque asked for."""

    def __init__(self, inner, dofs, share):
        self.inner, self.dofs, self.share = inner, np.asarray(dofs, dtype=int), np.asarray(share, dtype=float)

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def before(self, k, model, data, obs):
        self.inner.before(k, model, data, obs)
        data.qfrc_applied[self.dofs] *= self.share


class Sensors:
    """A driver that hands the controller what faulty sensors say. joint_rad: {qpos index: error}; tilt: the unit quaternion of the
    tilt sensor's own turn in the pelvis. The plant's state is only read."""

    def __init__(self, inner, model, joint_rad: dict, tilt):
        import mujoco as mj
        self.inner, self.mj, self.m = inner, mj, copy.deepcopy(model)          # lengths only: no error changes them
        self.d = mj.MjData(self.m)
        self.root = proto._root_qposadr(self.m)
        self.idx = np.array(list(joint_rad), dtype=int)
        self.err = np.array(list(joint_rad.values()), dtype=float)
        self.tilt = np.asarray(tilt, dtype=float)
        self.soles = [proto.sole_geom(self.m, s) for s in proto.SIDES]
        self.shift = np.zeros(3)

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def _soles(self, qpos) -> np.ndarray:
        self.d.qpos[:] = qpos
        self.mj.mj_kinematics(self.m, self.d)
        return self.d.geom_xpos[self.soles].copy()

    def read(self, true: dict) -> dict:
        r, q = self.root, true["qpos"].copy()
        q[self.idx] += self.err
        quat = true["qpos"][r + 3:r + 7]
        q[r + 3:r + 7] = proto._quat_mul(quat, self.tilt)
        load = np.array([max(0.0, float(true["foot_force"][s][2])) for s in proto.SIDES])
        if load.sum() > 0.0:                    # in the air the last shift is kept
            self.shift = (load / load.sum()) @ (self._soles(true["qpos"]) - self._soles(q))
        q[r:r + 3] += self.shift
        inv = np.array([quat[0], -quat[1], -quat[2], -quat[3]])
        turn = lambda v: proto._quat_rot(proto._quat_mul(quat, self.tilt), proto._quat_rot(inv, v))  # noqa: E731
        v = true["qvel"].copy()
        v[:3] = turn(v[:3])                     # the free joint's first three; the turning speeds are the pelvis's own axes already
        return {**true, "qpos": q, "qvel": v, "foot_force": {s: turn(f) for s, f in true["foot_force"].items()}}

    def before(self, k, model, data, obs):
        self.inner.before(k, model, data, lambda: self.read(obs()))


def heights(body: int, top_to_bottom_m: float) -> np.ndarray:
    """(rows along y, columns along x) heights of the bumpy floor in m, between -half and +half of top_to_bottom_m. White noise smoothed
    to BUMP_LENGTH_M, then every height made equally likely (so the whole range is met on every few steps, not once in a walk),
    then faded to 0 around the start."""
    nx = int(round((FLOOR_X[1] - FLOOR_X[0]) / FLOOR_CELL_M)) + 1
    ny = int(round((FLOOR_Y[1] - FLOOR_Y[0]) / FLOOR_CELL_M)) + 1
    z = np.random.default_rng([SEED, int(body), zlib.crc32(b"bumps:field")]).standard_normal((ny, nx))
    r = int(math.ceil(4 * BUMP_LENGTH_M / FLOOR_CELL_M))
    w = np.exp(-0.5 * (np.arange(-r, r + 1) * FLOOR_CELL_M / BUMP_LENGTH_M) ** 2)
    for axis in (0, 1):
        z = np.apply_along_axis(lambda a: np.convolve(np.pad(a, r, mode="wrap"), w, mode="valid"), axis, z)
    rank = np.empty(z.size)
    rank[np.argsort(z, axis=None, kind="stable")] = np.arange(z.size) / (z.size - 1)
    z = (rank.reshape(z.shape) - 0.5) * float(top_to_bottom_m)
    x, y = np.linspace(*FLOOR_X, nx), np.linspace(*FLOOR_Y, ny)
    far = np.hypot(*np.meshgrid(x, y)) - FLAT_START_M
    return z * np.clip(far / 0.4, 0.0, 1.0)


def bumpy_model(su, h: np.ndarray):
    """The plant's model again with a height field in place of the flat floor, which stays PLANE_DROP_M below."""
    import mujoco as mj
    spec = mj.MjSpec.from_file(str(proto.simrun.MODEL_FILE))
    half = float(np.abs(h).max())
    sx, sy = (FLOOR_X[1] - FLOOR_X[0]) / 2, (FLOOR_Y[1] - FLOOR_Y[0]) / 2
    spec.add_hfield(name=FLOOR_NAME, nrow=h.shape[0], ncol=h.shape[1], size=[sx, sy, 2 * half, 0.1], userdata=[0.0, 1.0] + [0.5] * (h.size - 2))
    old = su.derived.model
    floor = ex._floor_geoms(old)[0]
    spec.worldbody.add_geom(name=FLOOR_NAME, type=mj.mjtGeom.mjGEOM_HFIELD, hfieldname=FLOOR_NAME, pos=[sum(FLOOR_X) / 2, sum(FLOOR_Y) / 2, -half],
                            friction=[float(f) for f in old.geom_friction[floor]], condim=int(old.geom_condim[floor]))
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "bumpy.xml"
        spec.compile()
        path.write_text(spec.to_xml(), encoding="utf-8")
        new = proto.derive_model(path, su.derived.full_qpos, list(su.derived.locked), proto.load_options()).model
    new.opt.timestep = old.opt.timestep
    g = mj.mj_name2id(new, mj.mjtObj.mjOBJ_GEOM, FLOOR_NAME)
    for f in ("geom_solref", "geom_solimp", "geom_margin", "geom_gap", "geom_priority", "geom_solmix", "geom_contype", "geom_conaffinity"):
        getattr(new, f)[g] = getattr(old, f)[floor]
    plane = ex._floor_geoms(new)[0]
    new.geom_pos[plane][2] -= PLANE_DROP_M
    new.geom_sameframe[plane] = 0                                   # else MuJoCo takes the world's own frame and never reads geom_pos
    new.hfield_data[:] = ((h + half) / (2 * half)).ravel()          # row 0 lies at the smallest y; the heights in the file were a stand-in
    return new


class BumpyRecorder(proto.Recorder):
    """The harness's recorder with a height field of the world counted as floor."""

    def __init__(self, model, data, n, joints):
        import mujoco as mj
        super().__init__(model, data, n, joints)
        self.is_floor = self.is_floor | ((self.geom_body == 0) & (np.asarray(model.geom_type) == mj.mjtGeom.mjGEOM_HFIELD))


@contextlib.contextmanager
def floor():
    """For the runs inside: proto.simulate records with BumpyRecorder. On a flat floor the two recorders are the same."""
    kept, proto.Recorder = proto.Recorder, BumpyRecorder
    try:
        yield
    finally:
        proto.Recorder = kept


# ------------------------------------------------------------------------------ one body

@dataclass(frozen=True)
class Body:
    """A body of the set with only `kinds` wrong, each `scale` times as wrong. Used as a protoexperiment.Variant is: name, scenario(),
    hook()."""
    number: int
    kinds: tuple = KINDS
    scale: float = 1.0
    drawn: dict = field(default_factory=dict, compare=False)

    @property
    def name(self) -> str:
        return f"body{self.number:03d}"

    def off(self, kind) -> bool:
        return kind not in self.kinds or self.scale == 0.0

    def real_delay_s(self, dt: float) -> float:
        s = DELAY_MID_S + self.scale * DELAY_HALF_S * (2 * unit(self.number, "delay") - 1)
        return round(max(0.0, s) / dt) * dt

    def scenario(self, scenario: dict) -> dict:
        s = copy.deepcopy(scenario)
        if not self.off("delay"):
            s["params"] = {**(s.get("params") or {}), "torque_delay_s": DELAY_TOLD_S}
            s["delay_s"] = self.real_delay_s(float(proto.load_options()["timestep_s"]))
        return s

    def hook(self) -> "Body":
        return self

    def __call__(self, su, driver):
        import mujoco as mj
        n, s = self.number, self.scale
        if not self.off("bumps"):
            h = heights(n, s * BUMP_M * unit(n, "bumps"))
            new = bumpy_model(su, h)
            data = mj.MjData(new)
            data.qpos[:], data.qvel[:] = su.data.qpos, su.data.qvel
            su.derived.model, su.data = new, data
            self.drawn["bumps_mm"] = round(1e3 * float(h.max() - h.min()), 3)
        model = su.derived.model
        if not self.off("mass"):
            self.drawn["mass"] = {}
            for b in range(1, model.nbody):
                if model.body_mass[b] > 0.0:
                    name = mj.mj_id2name(model, mj.mjtObj.mjOBJ_BODY, b)
                    f = 1.0 + s * MASS * (2 * unit(n, "mass", name) - 1)
                    model.body_mass[b] *= f
                    model.body_inertia[b] *= f
                    self.drawn["mass"][name] = round(f, 4)
            mj.mj_setConst(model, mj.MjData(model))
            self.drawn["total_mass_kg"] = round(float(model.body_mass.sum()), 3)
        if not self.off("friction"):
            mu = max(0.05, 1.0 - s * FRICTION_LOSS * unit(n, "friction"))
            for g in ex._floor_geoms(model) + ex._geoms_of(model, ex.FOOT_BODIES) + [g for g in range(model.ngeom) if model.geom_type[g] == mj.mjtGeom.mjGEOM_HFIELD]:
                model.geom_friction[g][0] = mu
            self.drawn["friction"] = round(mu, 4)
        if not self.off("delay"):
            self.drawn["delay_ms"] = round(1e3 * self.real_delay_s(float(model.opt.timestep)), 3)
        mj.mj_forward(model, su.data)
        if not self.off("strength"):
            share = [max(0.0, 1.0 - s * STRENGTH_LOSS * unit(n, "strength", j)) for j in su.actuated]
            self.drawn["strength"] = {j: round(x, 4) for j, x in zip(su.actuated, share)}
            driver = Weak(driver, su.act_dofs, share)
        joints, tilt = {}, np.array([1.0, 0.0, 0.0, 0.0])
        if not self.off("joint_angle"):
            deg = {h["name"]: s * JOINT_DEG * (2 * unit(n, "joint_angle", h["name"]) - 1) for h in proto.simrun._hinges(model)}
            joints = {h["qpos"]: math.radians(deg[h["name"]]) for h in proto.simrun._hinges(model)}
            self.drawn["joint_angle_deg"] = {k: round(v, 4) for k, v in deg.items()}
        if not self.off("tilt"):
            size, to = s * TILT_DEG * unit(n, "tilt", "size"), 2 * math.pi * unit(n, "tilt", "direction")
            tilt = np.array(proto._quat_axis_angle([-math.sin(to), math.cos(to), 0.0], math.radians(size)))    # she reads: leaning towards `to`
            self.drawn["tilt"] = {"deg": round(size, 4), "towards_deg": round(math.degrees(to), 1)}
        if joints or tilt[0] != 1.0:
            driver = Sensors(driver, model, joints, tilt)
        return driver


def parse_kinds(only=None, without=None) -> tuple:
    names = [k for k in (only or without or "").split(",") if k]
    bad = sorted(set(names) - set(KINDS))
    if bad or (only and without):
        raise proto.ProtoError(f"no kind {', '.join(bad)} (kinds: {', '.join(KINDS)})" if bad else "--only or --without, not both")
    return tuple(k for k in KINDS if (k in names) == bool(only)) if names else KINDS


def set_name(kinds: tuple, scale: float) -> str:
    out = [k for k in KINDS if k not in kinds]
    s = "none" if not kinds else "all" if not out else "without-" + "-".join(out) if len(out) < len(kinds) else "only-" + "-".join(kinds)
    return s.replace("_", "-") + ("" if scale == 1.0 else f"-x{scale:g}".replace(".", "p"))


# ------------------------------------------------------------------------------ tasks and runs

def task_cases(task: str, body: int, gates: dict) -> list:
    pick = lambda m, ids: [c for c in proto.gate_cases(gates, m) if c["id"] in ids]  # noqa: E731
    if task in ("walk-0p5", "walk-1p4"):
        return pick(task, (task,))
    if task == "circle":
        return pick("turn", ("circle-left" if body % 2 == 0 else "circle-right",))
    if task == "shoves":
        return pick("stand", SHOVE_CASES)
    raise proto.ProtoError(f"no task '{task}' (tasks: {', '.join(TASKS)})")


def handled(outcome: str) -> bool:
    return outcome == "completed"


def run_one(number: int, case: dict, kinds=KINDS, scale=1.0, gates=None, options=None) -> dict:
    """One body on one case; the initial noise's seed is the body's number."""
    body = Body(number, tuple(kinds), float(scale))
    scenario = body.scenario(proto.load_scenario(case["milestone"]))
    with floor():
        r = proto.run_case(case, number, scenario, gates=gates, options=options, experiment=body.hook())
    val = lambda m: next((f["value"] for f in r["findings"] + r["report"] if f["metric"] == m), None)  # noqa: E731
    t = r["trace"]["t"]
    return {"body": number, "case": case["id"], "outcome": r["outcome"], "handled": int(handled(r["outcome"])),
            "ended_at_s": None if handled(r["outcome"]) or not len(t) else round(float(t[-1]), 3),
            "simulated_s": round(float(t[-1]), 3) if len(t) else 0.0,
            "broken_rules": sorted({f["metric"] for f in r["findings"] if not f["ok"]}),
            "mean_speed_mps": None if val("mean_speed") is None else round(float(val("mean_speed")), 4),
            "drawn": body.drawn, "wall_s": round(r["sim"].wall_s, 1), "controller": r["controller"]}


def _job(args) -> dict:
    number, task, case, kinds, scale, gates, options = args
    try:
        return {"task": task, **run_one(number, case, kinds, scale, gates, options)}
    except Exception as e:      # noqa: BLE001 - one body that breaks the code must not end the other 99; it is reported as what it is
        return {"task": task, "body": number, "case": case["id"], "outcome": "error", "handled": 0, "ended_at_s": None, "simulated_s": 0.0,
                "broken_rules": [], "mean_speed_mps": None, "drawn": {}, "wall_s": 0.0, "controller": None, "error": f"{type(e).__name__}: {e}"[:300]}


def inputs(gates=None) -> dict:
    groups = {}
    for m in ("stand", "walk-0p5", "walk-1p4", "turn"):
        scn = proto.load_scenario(m)
        for g, paths in pr.input_files(m, [scn["controller"]["name"]], REPO, scn).items():
            groups[g] = sorted(set(groups.get(g, [])) | set(paths))
    groups["harness"] = sorted(set(groups["harness"]) | {"sim/scripts/protobodies.py", "sim/scripts/protoexperiment.py"})
    return pr.input_hashes(REPO, groups)


def store_path(name: str, hashed: dict) -> Path:
    h = hashlib.sha256(json.dumps(hashed, sort_keys=True).encode()).hexdigest()[:12]
    return REPO / ".fy-cache" / "proto" / "bodies" / f"{name}-{h}.jsonl"


def run_set(kinds=KINDS, scale=1.0, bodies=range(COUNT), tasks=TASKS, *, jobs=4, job=_job, store=None, say=None) -> list:
    """Every body on every case of the tasks; runs already in `store` (a .jsonl file) are taken from there. -> rows in order."""
    gates, options = proto.load_gates(), proto.load_options()
    work = [(int(b), t, c, tuple(kinds), float(scale), gates, options) for b in bodies for t in tasks for c in task_cases(t, int(b), gates)]
    key = lambda r: (r["body"], r["task"], r["case"])  # noqa: E731
    rows = {}
    if store is not None and Path(store).is_file():
        rows = {key(r): r for r in map(json.loads, Path(store).read_text(encoding="utf-8").splitlines()) if r["outcome"] != "error"}
    todo = [w for w in work if (w[0], w[1], w[2]["id"]) not in rows]
    if say:
        say(f"proto bodies {set_name(tuple(kinds), scale)}: {len(work)} runs, {len(work) - len(todo)} already done, on {jobs} processes")

    def keep(r):
        rows[key(r)] = r
        if store is not None:
            Path(store).parent.mkdir(parents=True, exist_ok=True)
            with open(store, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(r, sort_keys=True) + "\n")
        if say:
            say(f"  {r['body']:3d} {r['case']:<14} {r['outcome']:<9} {'' if r['handled'] else 'at %s s ' % r['ended_at_s']}{r.get('error', '')}")
    if jobs > 1 and len(todo) > 1:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            for f in as_completed([pool.submit(job, w) for w in todo]):
                keep(f.result())
    else:
        for w in todo:
            keep(job(w))
    return [rows[(w[0], w[1], w[2]["id"])] for w in work]


# ------------------------------------------------------------------------------ the result

def build_result(rows: list, kinds: tuple, scale: float, bodies: list, tasks: list, hashed: dict, dev=False) -> dict:
    out = []
    for b in bodies:
        mine = [r for r in rows if r["body"] == b]
        drawn = next((r["drawn"] for r in mine if r["drawn"]), {})
        out.append({"body": int(b), "wrong": drawn, "tasks": {t: {
            "handled": int(all(r["handled"] for r in mine if r["task"] == t)),
            "runs": [{k: r.get(k) for k in ("case", "outcome", "ended_at_s", "broken_rules", "mean_speed_mps") + (("error",) if r.get("error") else ())}
                     for r in mine if r["task"] == t]} for t in tasks}})
    ctl = next((r["controller"] for r in rows if r["controller"]), None)
    return {"schema": SCHEMA, "generated_by": f"fy proto bodies ({set_name(kinds, scale)})", "dev": int(dev),
            "complete": int(list(bodies) == list(range(COUNT)) and list(tasks) == list(TASKS)), "set": set_name(kinds, scale), "kinds": list(kinds), "scale": float(scale),
            "seed": SEED, "told_delay_s": DELAY_TOLD_S if "delay" in kinds else 0.0, "controller": ctl, "inputs": hashed,
            "handled": {t: sum(b["tasks"][t]["handled"] for b in out) for t in tasks},
            "handled_all_tasks": sum(all(b["tasks"][t]["handled"] for t in tasks) for b in out), "count": len(out), "bodies": out}


def result_path(name: str, dev: bool, out=None) -> Path:
    base = Path(out) if out else (REPO / ".fy-cache" / "proto" if dev else REPO / "sim" / "benchmarks")
    return base / f"proto_bodies_{name}.json"


def record(task: str, number: int, *, kinds=KINDS, scale=1.0, case_id=None, view="side", out_dir=None, replay_dir=None) -> dict:
    """`fy proto record`'s files for one body on one task (its first case, or case_id)."""
    import protorecord
    gates = proto.load_gates()
    cases = task_cases(task, number, gates)
    case = next((c for c in cases if c["id"] == case_id), cases[0])
    with floor():
        return protorecord.record(case["milestone"], case["id"], number, view=view, out_dir=out_dir, replay_dir=replay_dir, gates=gates,
                                  variant=Body(number, tuple(kinds), float(scale)))


# ------------------------------------------------------------------------------ command line

def _numbers(text: str) -> list:
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out += range(int(a), int(b or a) + 1)
    return sorted(set(out))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy proto bodies", description="100 bodies that differ from what the controller is told (report only, never a gate).")
    ap.add_argument("--only", help=f"only these errors on, joined by commas ({', '.join(KINDS)})")
    ap.add_argument("--without", help="every error on but these")
    ap.add_argument("--scale", type=float, default=1.0, help="every error this many times as large")
    ap.add_argument("--bodies", default=f"0-{COUNT - 1}")
    ap.add_argument("--tasks", default=",".join(TASKS))
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--dev", action="store_true", help="write under .fy-cache/proto/")
    ap.add_argument("--out", help="directory for the result or the recording")
    ap.add_argument("--record", metavar="TASK", help="make the recording of one body on this task instead of running the set")
    ap.add_argument("--body", type=int, default=0, help="with --record")
    ap.add_argument("--case", help="with --record shoves: which shove")
    ap.add_argument("--view", choices=("side", "front"), default="side", help="with --record")
    a = ap.parse_args(argv)
    say = lambda m: print(m, flush=True)  # noqa: E731
    try:
        kinds = parse_kinds(a.only, a.without)
        if a.record:
            out = Path(a.out) if a.out else REPO / ".fy-cache" / "proto" / "recordings"
            r = record(a.record, a.body, kinds=kinds, scale=a.scale, case_id=a.case, view=a.view, out_dir=out, replay_dir=out)
            say(f"body {a.body}, {a.record}: {r['outcome']}")
            return 0
        bodies, tasks = _numbers(a.bodies), [t for t in TASKS if t in a.tasks.split(",")]
        complete = bodies == list(range(COUNT)) and tasks == list(TASKS)
        if not complete and not (a.dev or a.out):
            raise proto.ProtoError("fewer bodies or tasks than the whole set: use --dev or --out")
        hashed, name = inputs(), set_name(kinds, a.scale)
        rows = run_set(kinds, a.scale, bodies, tasks, jobs=a.jobs, store=store_path(name, hashed), say=say)
        result = build_result(rows, kinds, a.scale, bodies, tasks, hashed, dev=a.dev)
        path = pr.write(result, result_path(name, a.dev, a.out))
        for t in tasks:
            say(f"  {t:<9} handled by {result['handled'][t]} of {result['count']}")
        say(f"  every task handled by {result['handled_all_tasks']} of {result['count']} -> {path.name}")
        return 1 if any(r["outcome"] == "error" for r in rows) else 0
    except proto.ProtoError as e:
        print(f"fy proto bodies: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
