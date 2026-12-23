"""
The extra experiments E2 and E3 (controller prototype brief 1, section 8): `fy proto experiment`. Report only, never a gate.

Each experiment makes ONE change the controller is not told about (but for e3-delay-4ms-told) and runs, with the gate's rules, numerics and noise seeds,
M1's published shove cases (the `stand` gate's published pushes, on stand.yaml) and M3's published walk (`walk-0p5`):

  e2-ankle-roll-off      E2  zero torque on ankle_ie_left and ankle_ie_right: the controller runs unchanged and its command for
                             those two joints is replaced by zero on its way to the plant (qfrc_applied), every step
  e3-friction-0p6        E3  sliding friction 0.6 between the feet and the floor: the floor geom's and the foot and toe geoms'
                             sliding coefficients go from 1.0 to 0.6 in the derived model in memory (MuJoCo takes the larger of
                             the two geoms' values when their priorities are equal, so both sides must change)
  e3-delay-4ms           E3  4 ms between sensing and torque: the harness's own delay_s (proto.ContractDriver), 16 steps of
                             0.25 ms. The controller still acts on the present state; each output reaches the plant 16 steps
                             after the observation it was computed from (zero torque for the first 16 steps of the run)
  e3-delay-4ms-told      E3  the same delay, and the controller knows it (its parameter torque_delay_s): the one variant that is not
                             kept from the controller. A real drive chain's delay is known; its error is what e3-delay-4ms shows
  e3-thorax-plus-10pct   E3  the thorax body's mass and inertia x 1.1 in the derived model in memory, then mj_setConst (the
                             constants MuJoCo derives from the masses), so the plant is the model a file with the heavier thorax
                             compiles to. A shove's impulse stays total mass x delta_v of the plant, so its velocity change is
                             the gate's

Nothing is written to the model file, the scenarios or gates.yaml. The model edits are made after the controller was handed its
own copy of the derived model (proto.ContractDriver: reset(copy.deepcopy(model), ...)), so the controller's model of the robot
stays the nominal one. A variant reaches a run only through proto.run_case's `experiment` hook and, for the delay, through a
copy of the scenario dict.

The baseline. Every case and seed is also run with no variant through the same code (proto.run_case with experiment=None, which
is the gate runner's own call), so a difference between the two is the variant's and not this tool's. One call for several
experiments (`all`, or names joined by commas) runs the baseline once.

Writes sim/benchmarks/proto_experiment_<name>.json, schema proto-experiment/1: the variant and what it changed (numbers before
and after), per case and noise seed the outcome, pass or fail and every finding as the gate results store them, with the
baseline's beside it, and a summary (cases passed of cases run per milestone; per rule the worst finding beside the same case
and seed's value without the variant). Banner `generated_by`, `inputs` (hashed as the gate results are); sorted keys, floats to
7 significant digits, no timestamps or absolute paths. --dev writes under .fy-cache/proto/; --out DIR anywhere else. A run of
fewer cases or seeds than the full set (`complete` 0) is refused the tracked file. Not a gate result: `fy proto status` and the
result-file tests skip it.

    fy proto experiment <name>|all [--jobs N] [--dev] [--out DIR] [--cases a,b] [--seeds 0,1,2]
    fy proto experiment <name> --record <case> [--seed N] [--view side|front] [--dev] [--out DIR]

--record makes the WebP, the frame strip and the replay file of `fy proto record` for one case with the variant applied
(protorecord.record), the variant's name in the overlay text and at the front of each file name.
"""
from __future__ import annotations

import argparse
import copy
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import proto
import protogate
import protoresult as pr

REPO = proto.REPO
SCHEMA = "proto-experiment/1"
MILESTONES = ("stand", "walk-0p5")          # M1's shoves, M3's walk (brief section 8)
ANKLE_ROLL = ("ankle_ie_left", "ankle_ie_right")
FRICTION = 0.6                              # brief section 8, E3
DELAY_S = 0.004                             # brief section 8, E3
THORAX_SCALE = 1.1                          # brief section 8, E3: 10 % more thorax mass
FOOT_BODIES = ("foot", "toe")               # the bodies whose geoms the harness counts as a foot (proto.Recorder.foot_code)
BASELINE = "the same cases and seeds through the same code with no variant (proto.run_case, experiment=None: the gate runner's call)"


# ------------------------------------------------------------------------------ the changes

class ZeroedTorque:
    """A harness driver whose torque on `dofs` never reaches the plant: the inner driver (and the controller under it) runs
    unchanged, then those entries of qfrc_applied are set to zero. command_peak keeps the largest |torque| it discarded."""

    def __init__(self, inner, dofs, index):
        self.inner, self.dofs, self.index = inner, np.asarray(dofs, dtype=int), np.asarray(index, dtype=int)
        self.command_peak = np.zeros(len(self.dofs))

    def __getattr__(self, name):          # rate_hz and whatever else the harness reads from a driver
        return getattr(self.inner, name)

    def before(self, k, model, data, obs):
        self.inner.before(k, model, data, obs)
        np.maximum(self.command_peak, np.abs(data.qfrc_applied[self.dofs]), out=self.command_peak)
        data.qfrc_applied[self.dofs] = 0.0


def _geoms_of(model, prefixes) -> list:
    import mujoco as mj
    return [g for g in range(model.ngeom)
            if (mj.mj_id2name(model, mj.mjtObj.mjOBJ_BODY, int(model.geom_bodyid[g])) or "").split("_")[0] in prefixes]


def _floor_geoms(model) -> list:
    import mujoco as mj
    return [g for g in range(model.ngeom) if model.geom_bodyid[g] == 0 and model.geom_type[g] == mj.mjtGeom.mjGEOM_PLANE]


def pair_friction(model, g1, g2) -> float:
    """The sliding friction MuJoCo gives a contact of two geoms with no explicit pair: the higher-priority geom's, or the larger
    of the two when the priorities are equal."""
    p1, p2 = int(model.geom_priority[g1]), int(model.geom_priority[g2])
    if p1 != p2:
        return float(model.geom_friction[g1 if p1 > p2 else g2][0])
    return float(max(model.geom_friction[g1][0], model.geom_friction[g2][0]))


def foot_floor_friction(model) -> list:
    """The effective sliding friction of every (foot or toe geom, floor) pair."""
    return [pair_friction(model, g, f) for g in _geoms_of(model, FOOT_BODIES) for f in _floor_geoms(model)]


def contact_friction(model, data):
    """The sliding friction MuJoCo itself set on the foot-floor contacts now in `data` (None: no such contact; a list: they differ)."""
    floor, feet = set(_floor_geoms(model)), set(_geoms_of(model, FOOT_BODIES))
    got = sorted({float(data.contact[i].friction[0]) for i in range(data.ncon)
                  if {int(data.contact[i].geom[0]), int(data.contact[i].geom[1])} & floor
                  and {int(data.contact[i].geom[0]), int(data.contact[i].geom[1])} & feet})
    return None if not got else got[0] if len(got) == 1 else got


def _one(values, what):
    got = sorted(set(float(v) for v in values))
    if len(got) != 1:
        raise proto.ProtoError(f"{what}: expected one value, found {got}")
    return got[0]


def set_foot_floor_friction(model, mu: float) -> dict:
    """Sliding friction mu between the feet and the floor, on a compiled model in memory. -> what changed.
    Both sides are set: with equal priorities MuJoCo takes the larger of the two geoms' coefficients. Torsional and rolling
    friction, condim and every other geom are left alone, so any other geom on the floor keeps max(mu, its own)."""
    import mujoco as mj
    floor, feet = _floor_geoms(model), _geoms_of(model, FOOT_BODIES)
    if len(floor) != 1 or not feet:
        raise proto.ProtoError(f"friction: expected one floor plane and the foot geoms, found {len(floor)} and {len(feet)}")
    if model.npair or len({int(model.geom_priority[g]) for g in floor + feet}) != 1:
        raise proto.ProtoError("friction: the model has explicit contact pairs or unequal geom priorities; this edit does not cover them")
    before = {"effective": _one(foot_floor_friction(model), "foot-floor friction"),
              "floor": _one((model.geom_friction[g][0] for g in floor), "floor friction"),
              "feet": _one((model.geom_friction[g][0] for g in feet), "foot geom friction")}
    for g in floor + feet:
        model.geom_friction[g][0] = float(mu)
    bodies = sorted({mj.mj_id2name(model, mj.mjtObj.mjOBJ_BODY, int(model.geom_bodyid[g])) for g in feet})
    return {"effective_foot_floor_sliding_friction": {"before": before["effective"], "after": _one(foot_floor_friction(model), "foot-floor friction")},
            "floor_geom_sliding_friction": {"before": before["floor"], "after": float(mu)},
            "foot_and_toe_geoms_sliding_friction": {"before": before["feet"], "after": float(mu), "bodies": bodies},
            "combination": "the larger of the two geoms' coefficients (equal priorities, no explicit pair)",
            "left_alone": "torsional and rolling friction, condim, every other geom (on the floor it keeps the larger value, its own)"}


def scale_body_mass(model, body: str, scale: float) -> dict:
    """A body's mass and inertia x scale on a compiled model in memory, then mj_setConst. -> what changed.
    mj_setConst recomputes the constants MuJoCo derives from the masses (subtree masses, dof_M0, the inverse weights), which
    makes the model the one a file with the scaled body compiles to (a test compares the two)."""
    import mujoco as mj
    b = mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, body)
    if b < 0:
        raise proto.ProtoError(f"no body '{body}'")
    before = {"mass": float(model.body_mass[b]), "inertia": [float(x) for x in model.body_inertia[b]], "total": float(model.body_mass.sum())}
    model.body_mass[b] *= float(scale)
    model.body_inertia[b] *= float(scale)
    mj.mj_setConst(model, mj.MjData(model))          # on a scratch MjData: the run's own state is not touched
    return {"body": body, "scale": float(scale), "body_mass_kg": {"before": before["mass"], "after": float(model.body_mass[b])},
            "body_inertia_kg_m2": {"before": before["inertia"], "after": [float(x) for x in model.body_inertia[b]]},
            "total_mass_kg": {"before": before["total"], "after": float(model.body_mass.sum())}}


def _edit_ankle_roll_off(su, driver) -> tuple:
    missing = [j for j in ANKLE_ROLL if j not in su.actuated]
    if missing:
        raise proto.ProtoError(f"ankle roll: {missing} are not actuated joints")
    index = [su.actuated.index(j) for j in ANKLE_ROLL]
    changed = {"zeroed_joints": list(ANKLE_ROLL),
               "torque_at_plant_nm": {"before": "the controller's command (each run's peak is in its `effect`)", "after": 0.0}}
    return changed, (None if driver is None else ZeroedTorque(driver, su.act_dofs[index], index))


def _edit_friction(su, driver) -> tuple:
    import mujoco as mj
    model = su.derived.model
    at_start = contact_friction(model, su.data)
    changed = set_foot_floor_friction(model, FRICTION)
    mj.mj_forward(model, su.data)                    # the contacts of the initial state again, now with the new coefficient
    changed["contact_sliding_friction_at_start"] = {"before": at_start, "after": contact_friction(model, su.data)}
    return changed, driver


def _edit_delay(su, driver) -> tuple:
    dt = float(su.derived.model.opt.timestep)
    steps = proto.whole_steps(DELAY_S, dt, "the delay")
    if driver is not None and getattr(driver, "delay", None) != steps:
        raise proto.ProtoError(f"the delay: the driver delays {getattr(driver, 'delay', None)} steps, not {steps} (a proto/1 controller on the variant's scenario?)")
    changed = {"delay_s": {"before": 0.0, "after": DELAY_S}, "delay_steps": {"before": 0, "after": steps}, "timestep_s": dt,
               "control_period_steps": None if driver is None else int(driver.period),
               "delayed": "the torque: act() is called on the present state and its output is applied this many steps later; "
                          "nothing reaches the plant for the first steps of the run"}
    return changed, driver


def _edit_thorax(su, driver) -> tuple:
    import mujoco as mj
    model = su.derived.model
    changed = scale_body_mass(model, "thorax", THORAX_SCALE)
    mj.mj_forward(model, su.data)                    # the initial state's forces for the heavier body
    return changed, driver


# ------------------------------------------------------------------------------ the variants

@dataclass(frozen=True)
class Variant:
    name: str
    experiment: str            # the brief's experiment: E2 or E3
    change: str                # the one change
    how: str                   # how it is made
    edit: object               # (setup, driver) -> (what changed, the driver to use)
    delay_s: float = 0.0
    told: bool = False         # the controller is told the delay (its parameter torque_delay_s)

    def scenario(self, scenario: dict) -> dict:
        """The scenario a run of this variant gets: a deep copy, never the dict handed in; a delay variant's carries delay_s, and
        the same number as the controller's torque_delay_s when it is told."""
        s = copy.deepcopy(scenario)
        if self.told:
            s["params"] = {**(s.get("params") or {}), "torque_delay_s": self.delay_s}
        if self.delay_s:
            if float(s.get("delay_s", 0.0)):
                raise proto.ProtoError(f"scenario {s.get('name')} already has delay_s {s['delay_s']}: the variant's 'before' would not be 0")
            s["delay_s"] = self.delay_s
        return s

    def hook(self) -> "Applied":
        return Applied(self)


class Applied:
    """One run's application of a variant: proto.run_case's `experiment` hook. Called once, after the setup and after the
    controller was given its copy of the model; `changed` then says what was changed, with the numbers before and after."""

    def __init__(self, variant: Variant):
        self.variant, self.changed, self.driver = variant, None, None

    def __call__(self, su, driver):
        self.changed, self.driver = self.variant.edit(su, driver)
        return self.driver

    def effect(self, trace):
        """What the run shows of the change itself (E2: the roll torque the controller asked for and the plant got), or None."""
        if not isinstance(self.driver, ZeroedTorque):
            return None
        joints = list(trace["joints"])
        return {name: {"command_peak_nm": float(self.driver.command_peak[i]),
                       "applied_peak_nm": float(np.max(np.abs(trace["tau"][:, joints.index(name)]))) if len(trace["tau"]) else 0.0}
                for i, name in enumerate(self.changed["zeroed_joints"])}


VARIANTS = {v.name: v for v in (
    Variant("e2-ankle-roll-off", "E2", "zero torque on ankle_ie_left and ankle_ie_right",
            "the controller runs unchanged and does not know; its command for those two joints is replaced by zero before it reaches "
            "the plant (qfrc_applied), every step", _edit_ankle_roll_off),
    Variant("e3-friction-0p6", "E3", "sliding friction 0.6 between the feet and the floor",
            "the sliding coefficient of the floor geom and of every foot and toe geom set to 0.6 in the derived model in memory, "
            "after the controller got its copy; MuJoCo takes the larger of the two geoms' values at equal priority", _edit_friction),
    Variant("e3-delay-4ms", "E3", "4 ms between sensing and torque",
            "the harness's own delay_s on a copy of the scenario: the controller acts on the present state and each output reaches "
            "the plant 16 steps of 0.25 ms later (zero torque for the first 16 steps)", _edit_delay, delay_s=DELAY_S),
    Variant("e3-delay-4ms-told", "E3", "4 ms between sensing and torque, and the controller is told so",
            "as e3-delay-4ms, with the controller's parameter torque_delay_s set to the same 4 ms: it plans on the state it expects "
            "when the torque arrives", _edit_delay, delay_s=DELAY_S, told=True),
    Variant("e3-thorax-plus-10pct", "E3", "10 % more thorax mass",
            "the thorax body's mass and inertia x 1.1 in the derived model in memory, then mj_setConst, after the controller got "
            "its copy: the controller's own model stays the nominal robot. A shove's impulse is total mass x delta_v of the "
            "heavier plant", _edit_thorax))}


# ------------------------------------------------------------------------------ cases and runs

def experiment_cases(gates: dict, ids=None) -> list:
    """The experiments' cases in gate order: M1's published shoves and M3's published walk; `ids` picks among the published
    cases of the two gates (the quiet stand too, on request)."""
    pool = [c for m in MILESTONES for c in proto.gate_cases(gates, m)]
    if ids is None:
        return [c for c in pool if c["kind"] in ("push", "walk")]
    unknown = sorted(set(ids) - {c["id"] for c in pool})
    if unknown:
        raise proto.ProtoError(f"no published case {', '.join(unknown)} in {' or '.join(MILESTONES)} (cases: {', '.join(c['id'] for c in pool)})")
    return [c for c in pool if c["id"] in set(ids)]


def _job(args) -> dict:
    """One case and seed with a variant (by name) or, with None, as the gate runs it. The dict is protogate._job's plus the variant."""
    case, seed, scenario, options, name = args
    variant = VARIANTS[name] if name is not None else None
    hook = variant.hook() if variant is not None else None
    r = proto.run_case(case, seed, variant.scenario(scenario) if variant is not None else scenario, options=options, experiment=hook)
    sim = r["sim"]
    dt = float(r["setup"].derived.model.opt.timestep)
    return {"case": case["id"], "seed": int(seed), "outcome": r["outcome"], "passed": bool(r["passed"]), "findings": r["findings"],
            "report": r["report"], "simulated_s": sim.steps * dt, "wall_s": sim.wall_s, "loads": r["loads"], "steps": sim.steps,
            "controller": r["controller"], "numerics": proto.numerics_of(r["setup"].derived.model),
            "locked": sorted(r["setup"].derived.locked), "lock_method": r["setup"].derived.method,
            "variant": name, "changed": None if hook is None else hook.changed, "effect": None if hook is None else hook.effect(r["trace"])}


def run_experiments(names: list, cases: list, seeds: list, *, jobs=3, job=_job, gates=None, options=None, dev=False, say=None) -> dict:
    """-> {name: its result}. Every case and seed once with no variant and once per named variant; `job` is injectable (tests)."""
    gates = gates or proto.load_gates()
    options = options if options is not None else proto.load_options()
    scenarios = {m: proto.load_scenario(m) for m in MILESTONES}
    cases = sorted(cases, key=lambda c: c["kind"] != "walk")           # the long runs first; the entries keep the gate's order
    work = [(c, s, scenarios[c["milestone"]], options, n) for n in [None, *names] for c in cases for s in seeds]
    if say:
        say(f"proto experiment {', '.join(names)}: {len(work)} runs ({len(cases)} cases x {len(seeds)} seeds x (baseline + {len(names)})) on {jobs} processes")
    if jobs > 1 and len(work) > 1:
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            runs = list(ex.map(job, work))
    else:
        runs = [job(w) for w in work]
    if say:
        say(f"proto experiment: {sum(r['simulated_s'] for r in runs):.0f} simulated s in {sum(r['wall_s'] for r in runs):.0f} s of the processes' time")
    ordered = experiment_cases(gates, [c["id"] for c in cases])
    complete = [c["id"] for c in ordered] == [c["id"] for c in experiment_cases(gates)] and list(seeds) == protogate.seeds(gates)
    inputs = _inputs(scenarios)
    base = [r for r in runs if r["variant"] is None]
    return {n: build_result(VARIANTS[n], ordered, [r for r in runs if r["variant"] == n], base, list(seeds), inputs, dev=dev, complete=complete)
            for n in names}


def _inputs(scenarios: dict) -> dict:
    groups = {}
    for m, scn in scenarios.items():
        for g, paths in pr.input_files(m, [scn["controller"]["name"]], REPO, scn).items():
            groups[g] = sorted(set(groups.get(g, [])) | set(paths))
    groups["harness"] = sorted(set(groups["harness"]) | {"sim/scripts/protoexperiment.py"})
    return pr.input_hashes(REPO, groups)


# ------------------------------------------------------------------------------ the result

def margin(f: dict):
    """How far inside its limit a finding's value is, in the finding's unit (negative: outside). None without a value or a limit."""
    v, lim = f.get("value"), f.get("limit")
    if v is None or lim is None:
        return None
    if f["metric"] in pr.BAND:
        return min(v - lim[0], lim[1] - v)
    if f["metric"] in pr.LOWER_BOUND:
        return v - lim
    return lim - v


def _badness(f: dict) -> tuple:
    """Sorts findings worst first: a failed one before a passed one, then the smaller margin; a failed finding with no value
    (the run ended before it could be measured) is the worst of the failed, a passed one with none the best of the passed."""
    ok, m = pr.finding_ok(f), margin(f)
    return (ok, (float("inf") if ok else float("-inf")) if m is None else m)


def _entries(cases, runs) -> list:
    out = protogate.case_entries(cases, runs)
    for c, e in zip(cases, out):
        e["milestone"] = c["milestone"]
        e["failed_metrics"] = sorted({f["metric"] for r in e["runs"] for f in r["findings"] if not pr.finding_ok(f)})
        for r in e["runs"]:
            eff = next(x["effect"] for x in runs if x["case"] == c["id"] and x["seed"] == r["seed"])
            if eff is not None:
                r["effect"] = eff
    return out


def summarize(entries: list) -> dict:
    """Cases and runs passed of those run, per milestone, and per rule the worst finding over the milestone's cases and seeds
    beside the value the same case and seed gave without the variant."""
    out = {}
    for m in MILESTONES:
        mine = [e for e in entries if e["milestone"] == m]
        if not mine:
            continue
        runs = [(e, r, b) for e in mine for r, b in zip(e["runs"], e["baseline"]["runs"])]
        worst = {}
        for e, r, b in runs:
            base = {f["metric"]: f for f in b["findings"]}
            for f in r["findings"]:
                if f["metric"] not in worst or _badness(f) < worst[f["metric"]][0]:
                    bf = base.get(f["metric"], {})
                    worst[f["metric"]] = (_badness(f), {"case": e["id"], "seed": r["seed"], "ok": pr.finding_ok(f), "value": f["value"],
                                                        "limit": f["limit"], "unit": f["unit"], "at_s": f["at_s"], "margin": margin(f),
                                                        "baseline_value": bf.get("value"), "baseline_ok": pr.finding_ok(bf) if bf else None})
        out[m] = {"cases": {"run": len(mine), "passed": sum(e["verdict"] for e in mine), "baseline_passed": sum(e["baseline"]["verdict"] for e in mine)},
                  "runs": {"run": len(runs), "passed": sum(r["passed"] for _, r, _ in runs), "baseline_passed": sum(b["passed"] for _, _, b in runs)},
                  "worst": {k: worst[k][1] for k in sorted(worst)}}
    return {"passed": int(all(e["verdict"] for e in entries)), "baseline_passed": int(all(e["baseline"]["verdict"] for e in entries)),
            "milestones": out}


def build_result(variant: Variant, cases: list, runs: list, baseline_runs: list, seeds: list, inputs: dict, *, dev: bool, complete: bool) -> dict:
    entries = _entries(cases, runs)
    for e, b in zip(entries, _entries(cases, baseline_runs)):
        e["baseline"] = {"verdict": b["verdict"], "failed_metrics": b["failed_metrics"], "runs": b["runs"]}
    first = runs[0]
    return {"schema": SCHEMA, "generated_by": f"fy proto experiment {variant.name}" + (" --dev" if dev else ""), "dev": int(dev),
            "complete": int(complete), "experiment": variant.experiment, "seeds": [int(s) for s in seeds], "baseline": BASELINE,
            "variant": {"name": variant.name, "change": variant.change, "how": variant.how, "changed": first["changed"]},
            "inputs": inputs, "numerics": first["numerics"], "locked_joints": {"method": first["lock_method"], "joints": first["locked"]},
            "controller": {"name": first["controller"]["name"], "version": first["controller"]["version"], "rate_hz": first["controller"]["rate_hz"]},
            "cases": entries, "summary": summarize(entries)}


def result_path(name: str, dev: bool, out=None) -> Path:
    base = Path(out) if out else (REPO / ".fy-cache" / "proto" if dev else REPO / "sim" / "benchmarks")
    return base / f"proto_experiment_{name}.json"


def write(result: dict, path) -> Path:
    return pr.write(result, path)


# ------------------------------------------------------------------------------ the recording

def record_case(case_id: str, gates: dict) -> tuple:
    """-> (milestone, case) of a published case of the experiments' gates."""
    case = experiment_cases(gates, [case_id])[0]
    return case["milestone"], case


def record(name: str, case_id: str, seed=0, *, view="side", out_dir=None, replay_dir=None) -> dict:
    """`fy proto record`'s files for one case with the variant applied (protorecord.record does the work)."""
    import protorecord
    gates = proto.load_gates()
    milestone, _ = record_case(case_id, gates)
    return protorecord.record(milestone, case_id, seed, view=view, out_dir=out_dir, replay_dir=replay_dir, gates=gates, variant=VARIANTS[name])


# ------------------------------------------------------------------------------ command line

def _say(msg):
    print(msg, flush=True)


def _rel(p) -> str:
    p = Path(p).resolve()
    try:
        return p.relative_to(REPO.resolve()).as_posix()
    except ValueError:
        return p.as_posix()


def _fmt(v) -> str:
    return "n/a" if v is None else f"{v:.4g}"


def print_result(result: dict, say=_say):
    s = result["summary"]
    say(f"experiment {result['variant']['name']} ({result['experiment']}): {result['variant']['change']}"
        + ("" if result["complete"] else "  [partial run]"))
    for m, x in s["milestones"].items():
        say(f"  {m}: {x['cases']['passed']} of {x['cases']['run']} cases passed (baseline {x['cases']['baseline_passed']}); "
            f"runs {x['runs']['passed']} of {x['runs']['run']} (baseline {x['runs']['baseline_passed']})")
        for k, w in x["worst"].items():
            say(f"    {'ok  ' if w['ok'] else 'FAIL'} {k:<18} {_fmt(w['value']):>9} {w['unit']:<9} limit {w['limit']}  baseline {_fmt(w['baseline_value'])}"
                f"  ({w['case']} seed {w['seed']})")
    for c in result["cases"]:
        say(f"  {c['id']:<16} {'pass' if c['verdict'] else 'FAIL'} (baseline {'pass' if c['baseline']['verdict'] else 'FAIL'}) "
            f"{', '.join(c['failed_metrics'])}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy proto experiment", description="The extra experiments E2 and E3 (report only, never a gate).")
    ap.add_argument("name", help=f"{', '.join(VARIANTS)}; several joined by commas, or all (one baseline for all of them)")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--dev", action="store_true", help="write under .fy-cache/proto/")
    ap.add_argument("--out", help="directory for the result (or, with --record, for the recording and its replay file)")
    ap.add_argument("--cases", help="only these published cases (ids joined by commas); needs --dev or --out")
    ap.add_argument("--seeds", help="only these noise seeds (joined by commas); needs --dev or --out")
    ap.add_argument("--record", metavar="CASE", help="make the recording of this case with the variant applied instead of running the experiment")
    ap.add_argument("--seed", type=int, default=0, help="with --record: the noise seed")
    ap.add_argument("--view", choices=("side", "front"), default="side", help="with --record")
    a = ap.parse_args(argv)
    try:
        names = list(VARIANTS) if a.name == "all" else a.name.split(",")
        unknown = [n for n in names if n not in VARIANTS]
        if unknown or len(set(names)) != len(names):
            raise proto.ProtoError(f"no experiment '{', '.join(unknown) or a.name}' (experiments: {', '.join(VARIANTS)}, or all)")
        gates = proto.load_gates()
        if a.record:
            if len(names) != 1:
                raise proto.ProtoError("--record takes one experiment")
            rec_dir = Path(a.out) if a.out else (REPO / ".fy-cache" / "proto" / "recordings" if a.dev else None)
            r = record(names[0], a.record, a.seed, view=a.view, out_dir=rec_dir, replay_dir=rec_dir)
            _say(f"experiment {names[0]}, {a.record} seed {a.seed}: {r['outcome']}, {'PASS' if r['passed'] else 'FAIL'}; {r['frames']} frames, "
                 f"WebP {r['webp_bytes'] / 1e6:.2f} MB at quality {r['quality']}, every {r['webp_every']} frame(s); strip at {r['strip_s']} s")
            for f in r["files"]:
                _say(f"  {_rel(f)}")
            return 0
        cases = experiment_cases(gates, a.cases.split(",") if a.cases else None)
        seeds = [int(s) for s in a.seeds.split(",")] if a.seeds else protogate.seeds(gates)
        partial = [c["id"] for c in cases] != [c["id"] for c in experiment_cases(gates)] or seeds != protogate.seeds(gates)
        if partial and not (a.dev or a.out):
            raise proto.ProtoError("a run of fewer cases or seeds is not the experiment: give --dev or --out DIR")
        t0 = time.perf_counter()
        results = run_experiments(names, cases, seeds, jobs=max(1, int(a.jobs)), gates=gates, dev=a.dev, say=_say)
        _say(f"proto experiment: done in {time.perf_counter() - t0:.0f} s")
        for n, result in results.items():
            path = write(result, result_path(n, a.dev, a.out))
            print_result(result)
            _say(f"-> {_rel(path)}")
    except (proto.ProtoError, proto.ModelHashError) as e:
        print(f"proto experiment: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
