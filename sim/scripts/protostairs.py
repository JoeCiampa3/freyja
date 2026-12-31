"""
Up and down stairs, one foot per step, without a hand rail: the stage Joe started on 2026-12-31 (memo 129v). `fy proto stairs`. She stands in
front of four steps, goes up (or down) on the operator's word and stands at the other end. It gives the loads of the joints for both ways on
two flights: an ordinary one (17 cm high, 29 cm deep) and the steepest the US code for homes allows (IRC R311.7.5: at most 196 mm high, at
least 254 mm deep). Report only: gates.yaml has no limits for stairs.

The steps are boxes with the floor's own friction and stiffness, without nosings. She is told where the first edge is, how high and deep
the steps are and how many there are, exactly; what an error in that does is not measured here.

The rules are the gates' own where they fit (joint ranges, torque limits, the arms' limits, legs not touching) and FALL for a fall. For
the stairs themselves: no foot may push against a riser (RISER_N), no standing foot may slide further than SLIDE_M, and she must end at rest
(REST_MPS, the step gate's) with both feet on the last floor.

    fy proto stairs [--flights ordinary,steep] [--ways up,down] [--seeds N] [--half] [--jobs N] [--dev] [--replays DIR]

Writes sim/benchmarks/proto_stairs.json (proto-stairs/1; with --half, half the timestep, proto_stairs-half.json). With --replays also one .npz
(t, qpos of the full model, the steps) per flight and way of seed 0. No timestamps or absolute paths.
"""
from __future__ import annotations

import argparse
import math
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

import proto
import protochair
import protometrics as pm
import protoresult as pr

REPO = proto.REPO
SCHEMA = "proto-stairs/1"
RESULT = REPO / "sim" / "benchmarks" / "proto_stairs.json"
PARAMS = "sim/scenarios/proto/stairs.yaml"
FLIGHTS = {"ordinary": (0.17, 0.29), "steep": (0.196, 0.254)}       # riser, tread, m
WAYS = ("up", "down")
STEPS = 4
SEEDS = 3
EDGE_M = {"up": 0.235, "down": 0.18}          # the first edge from where she stands (the start line)
WIDTH_M, LANDING_M = 1.0, 1.5
GO_AT_S, REST_S = 1.0, 1.0                    # the operator's word; how long she stands at the end
FALL = {"pelvis_height_fraction": 0.3, "trunk_tilt_deg": 50, "floor_contact_other_than_feet": True}
RISER_N, SLIDE_M, REST_MPS = 5.0, 0.02, 0.05
SETTLED_S = 0.5                               # as gates.yaml's cop_margin_mm rule


def scenario() -> dict:
    """The standing gate's scenario with the stairs' parameters (stairs.yaml) added."""
    scn = proto.load_scenario("stand")
    more = proto._yaml(REPO / PARAMS)["params"]
    named = scn["params"].get("param_file") or []
    return {**scn, "params": {**scn["params"], **more, "param_file": [*([named] if isinstance(named, str) else named), PARAMS]}}


def told(way: str, riser_m: float, tread_m: float) -> dict:
    """What the operator tells her."""
    return {"edge_x_m": EDGE_M[way], "riser_m": riser_m if way == "up" else -riser_m, "tread_m": tread_m, "steps": STEPS}


def duration_s(params: dict) -> float:
    p = params["stairs"]
    return GO_AT_S + p["first_s"] + (STEPS + 1) * (p["double_s"] + p["single_s"]) + p["double_s"] + p["last_s"] + REST_S


def boxes(way: str, riser_m: float, tread_m: float) -> list:
    """(name, x from, x to, top): the steps, the last one the landing; going down, she starts on step_0 and ends on the floor."""
    e, out = EDGE_M[way], []
    if way == "down":
        out.append((f"{proto.STEP}0", e - LANDING_M, e, STEPS * riser_m))
    for k in range(1, STEPS + 1):
        x = e + (k - 1) * tread_m
        top = k * riser_m if way == "up" else (STEPS - k) * riser_m
        if top > 0:
            out.append((f"{proto.STEP}{k}", x, x + (LANDING_M if k == STEPS else tread_m), top))
    return out


def setup(scn: dict, way: str, riser_m: float, tread_m: float, seed: int, *, noise=True, options=None):
    import mujoco as mj

    def scene(spec):
        floor = next(g for g in spec.worldbody.geoms if g.type == mj.mjtGeom.mjGEOM_PLANE)
        for name, x0, x1, top in boxes(way, riser_m, tread_m):
            spec.worldbody.add_geom(name=name, type=mj.mjtGeom.mjGEOM_BOX, size=[(x1 - x0) / 2, WIDTH_M / 2, top / 2], pos=[(x0 + x1) / 2, 0.0, top / 2],
                                    friction=floor.friction, solref=floor.solref, solimp=floor.solimp, condim=floor.condim, priority=floor.priority,
                                    margin=floor.margin, gap=floor.gap, contype=floor.contype, conaffinity=floor.conaffinity, rgba=[0.62, 0.62, 0.66, 1.0])
    su = proto.setup(scn, seed, gates=proto.load_gates(), options=options or proto.load_options(), noise=noise, scene=scene)
    if way == "down":
        su.data.qpos[2] += STEPS * riser_m
        mj.mj_forward(su.derived.model, su.data)
    return su


class Steps:
    """What the harness' trace does not know of stairs, every step (on_row): a foot pushing against a riser, how far a standing foot slides."""
    LOADED_N = 100.0

    def __init__(self, model):
        import mujoco as mj
        self.mj, self.f6 = mj, np.zeros(6)
        self.foot = {mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, f"{b}_{s}"): s for b in ("foot", "toe") for s in proto.SIDES}
        self.body = {s: mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, f"foot_{s}") for s in proto.SIDES}
        self.sole = {s: next(g for g in range(model.ngeom) if model.geom_bodyid[g] == b and model.geom_type[g] == mj.mjtGeom.mjGEOM_BOX) for s, b in self.body.items()}
        self.riser_n, self.slide_m, self.since = 0.0, 0.0, dict.fromkeys(proto.SIDES)

    def ball(self, model, data, s):
        """The middle of the sole's front edge, which stays where it is while the foot rolls."""
        g = self.sole[s]
        h = model.geom_size[g]
        return (data.geom_xpos[g] + data.geom_xmat[g].reshape(3, 3) @ np.array([h[0], 0.0, -h[2]]))[:2]

    def __call__(self, k, model, data, rec):
        load = dict.fromkeys(proto.SIDES, 0.0)
        for i in range(data.ncon):
            c = data.contact[i]
            b1, b2 = model.geom_bodyid[c.geom1], model.geom_bodyid[c.geom2]
            s = self.foot.get(b1) or self.foot.get(b2)
            if s is None or (b1 and b2):
                continue
            self.mj.mj_contactForce(model, data, i, self.f6)
            if abs(c.frame[2]) < 0.5:                                    # its normal is level: a riser
                self.riser_n = max(self.riser_n, float(self.f6[0]))
            else:
                load[s] += float(self.f6[0]) * abs(float(c.frame[2]))
        for s, f in load.items():
            if f < self.LOADED_N:
                self.since[s] = None
                continue
            x = self.ball(model, data, s)
            self.since[s] = x if self.since[s] is None else self.since[s]
            self.slide_m = max(self.slide_m, float(np.linalg.norm(x - self.since[s])))


def measure(trace, steps: Steps, way: str, riser_m: float, tread_m: float, end_s: float) -> dict:
    part = protochair.cut(trace, GO_AT_S, end_s)
    rest = trace["t"] >= end_s - 0.5
    total = sum(part["feet"][s]["fz"] for s in proto.SIDES) / float(trace["weight_n"])
    floor = STEPS * riser_m if way == "up" else 0.0
    on = [abs(float(trace["feet"][s]["low_z"][-1]) - floor) < 0.005 and float(trace["feet"][s]["fz"][rest].min()) > 0.2 * trace["weight_n"] for s in proto.SIDES]
    speed = float(np.linalg.norm(trace["com_vel_xy"][rest], axis=1).max())
    return {"reached": bool(all(on) and speed < REST_MPS), "rest_speed_mps": speed, "floor_force_peak_bw": pm_held(total, trace["t"]), "floor_force_least_bw": float(total.min()),
            "riser_force_n": steps.riser_n, "slide_mm": 1000 * steps.slide_m,
            "chest_lean_deg": math.degrees(float(np.arccos(np.clip(part["trunk_cos_tilt"].min(), -1, 1)))), "loads": protochair.merged(pm.joint_loads(part))}


def pm_held(x, t, held_s=0.002) -> float:
    """The largest value x keeps for held_s: a contact's spike of a single simulation step is the simulator's."""
    n = max(1, int(round(held_s / float(t[1] - t[0]))))
    return float(np.lib.stride_tricks.sliding_window_view(x, n).min(axis=1).max())


def past_stop(trace) -> dict:
    """{joint: (degrees past its range, for how many ms by more than 1 deg)} of the joints that went past it by more than 1 deg (gates.yaml's rule)."""
    out, settled = {}, proto.subtrace(trace, SETTLED_S)
    for j, name in enumerate(settled["joints"]):
        lo, hi = settled["joint_range"].get(name, (-np.inf, np.inf))
        over = np.degrees(np.maximum(lo - settled["q"][:, j], settled["q"][:, j] - hi))
        if len(over) and over.max() > 1.0:
            out[name] = [round(float(over.max()), 2), round(1000 * float((over > 1.0).sum() * (settled["t"][1] - settled["t"][0])), 1)]
    return out


def judge(trace, gates, row) -> list:
    """The broken rules' names."""
    settled = proto.subtrace(trace, SETTLED_S)
    if not len(settled["t"]):
        return ["fall"]
    found = [pm.fall(trace, FALL)] + pm.apply_rules(settled, gates, ["joints", "torque_sanity", "arm_limits", "leg_self_contact"])
    bad = {f["metric"] for f in found if not f["ok"] and f["metric"] != "arm_body_contact"}
    return sorted(bad | {n for n, broken in (("reached", not row.get("reached")), ("riser", row.get("riser_force_n", 0.0) > RISER_N),
                                             ("slide", row.get("slide_mm", 0.0) > 1000 * SLIDE_M)) if broken})


def run_one(flight: str, way: str, seed: int = 0, *, half=False, replay=None, edit=None) -> dict:
    """edit: changes of the stairs' parameters, for trials and tests."""
    riser, tread = FLIGHTS[flight]
    gates, options, scn = proto.load_gates(), dict(proto.load_options()), scenario()
    if edit:
        scn["params"]["stairs"] = edit(scn["params"]["stairs"])
    if half:
        options["timestep_s"] = options["timestep_s"] / 2
    su = setup(scn, way, riser, tread, seed, options=options)
    m, end = su.derived.model, duration_s(scn["params"])
    module = proto.simrun.load_controller(scn["controller"])
    driver = proto.make_driver(module, su, scn["params"], float(scn.get("delay_s", 0.0)))
    steps, word = Steps(m), told(way, riser, tread)
    sim = proto.simulate(su, driver, duration_s=end, stairs=lambda t: word if t >= GO_AT_S else None, fall=FALL, on_row=steps,
                         keep_qpos_every=round(0.005 / m.opt.timestep) if replay else None)
    her = module.controller().stairs
    row = {"flight": flight, "way": way, "riser_m": riser, "tread_m": tread, "seed": int(seed), "outcome": sim.outcome, "seconds": float(sim.steps * m.opt.timestep),
           "solver_warnings": len(sim.warnings or []), "refused": her.refused, "steps_without_an_answer": int(her.failures), "gave_way": dict(sorted(her.gave.items()))}
    if sim.outcome == "completed":
        row.update(measure(sim.trace, steps, way, riser, tread, end))
    row["broken_rules"], row["past_stop"] = judge(sim.trace, gates, row), past_stop(sim.trace)
    if replay:
        Path(replay).parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(replay, t=sim.qpos_t, qpos=su.derived.expand(sim.qpos), boxes=np.array([b[1:] for b in boxes(way, riser, tread)]))
    return row


def _job(a) -> dict:
    flight, way, seed, half, replays = a
    return run_one(flight, way, seed, half=half, replay=Path(replays) / f"stairs_{flight}_{way}.npz" if replays and seed == 0 else None)


def worst(rows: list) -> dict:
    """Per way, flight and joint, the largest of every load over the runs that ended."""
    out = {}
    for w in WAYS:
        for f in FLIGHTS:
            full = [r["loads"] for r in rows if r["way"] == w and r["flight"] == f and "loads" in r]
            if full:
                out.setdefault(w, {})[f] = {j: {k: max(x[j][k] for x in full) for k in full[0][j]} for j in full[0]}
    return out


def inputs() -> dict:
    scn = scenario()
    groups = {g: set(p) for g, p in pr.input_files("stand", [scn["controller"]["name"]], REPO, scn).items()}
    groups["harness"] |= {"sim/scripts/protostairs.py", "sim/scripts/protochair.py"}
    return pr.input_hashes(REPO, {g: sorted(p) for g, p in groups.items()})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy proto stairs", description="She goes up and down stairs (report only, never a gate).")
    ap.add_argument("--flights", default=",".join(FLIGHTS))
    ap.add_argument("--ways", default=",".join(WAYS))
    ap.add_argument("--seeds", type=int, default=SEEDS)
    ap.add_argument("--half", action="store_true", help="half the timestep")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--dev", action="store_true", help="write under .fy-cache/proto/")
    ap.add_argument("--replays", metavar="DIR", help="also write seed 0's motion, one .npz per flight and way")
    a = ap.parse_args(argv)
    say = lambda m: print(m, flush=True)  # noqa: E731
    flights, ways = a.flights.split(","), a.ways.split(",")
    if set(flights) - set(FLIGHTS) or set(ways) - set(WAYS):
        say(f"fy proto stairs: flights are {', '.join(FLIGHTS)}; ways are {', '.join(WAYS)}")
        return 2
    whole = set(flights) == set(FLIGHTS) and set(ways) == set(WAYS) and a.seeds == SEEDS
    if not whole and not a.dev:
        say("fy proto stairs: less than the whole set: use --dev")
        return 2
    hashed, work, rows = inputs(), [(f, w, n, a.half, a.replays) for f in flights for w in ways for n in range(a.seeds)], {}

    def keep(w, r):
        rows[w] = r
        q = r.get("loads") or {}
        text = " ".join(f"{n} {q[j]['torque_peak_nm']:.0f}/{q[j]['torque_held_20ms_nm']:.0f}" for n, j in (("knee", "knee"), ("hip", "hip_fe"), ("side", "hip_aa"), ("ankle", "ankle_pdflex"), ("back", "lsj_fe"))) if q else ""
        say(f"  {r['flight']:<8} {r['way']:<4} seed {r['seed']}  {r['outcome']:<9} {text} N m, floor {r.get('floor_force_peak_bw', 0):.2f} x weight {' '.join(r['broken_rules'])}")
    if a.jobs > 1 and len(work) > 1:
        with ProcessPoolExecutor(max_workers=a.jobs) as pool:
            todo = {pool.submit(_job, w): w for w in work}
            for f in as_completed(todo):
                keep(todo[f], f.result())
    else:
        for w in work:
            keep(w, _job(w))
    ordered = [rows[w] for w in work]
    result = {"schema": SCHEMA, "generated_by": f"fy proto stairs{' --half' if a.half else ''}", "dev": int(a.dev), "complete": int(whole),
              "half_timestep": int(a.half), "inputs": hashed, "worst": worst(ordered), "runs": ordered}
    path = (REPO / ".fy-cache" / "proto" if a.dev else RESULT.parent) / f"{RESULT.stem}{'-half' if a.half else ''}.json"
    pr.write(result, path)
    say(f"  every rule kept in {sum(not r['broken_rules'] for r in ordered)} of {len(ordered)} runs -> {path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
