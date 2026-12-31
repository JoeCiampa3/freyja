"""
Standing up from a chair and sitting down on it, the stage Joe started on 2026-12-31 (memo 129v). `fy proto chair`. She sits, stands up on
the operator's word, stands, sits down again. It gives the loads of the joints for both ways, on seats of 40, 43 and 46 cm. Report only:
gates.yaml has no limits for a chair.

The chair is one flat box: 43 cm is an ordinary dining chair. Its front edge lies under her hip joints, so she sits on the front of it and
her thighs carry nothing. That is on the safe side for the loads: a thigh resting on the seat would take weight off the hips and knees.
She is told the seat's height and gets her weight's course from it; what the seat carries she does not feel.

The rules are the gates' own where they fit (joint ranges, torque limits, the arms' limits, legs not touching, soles not moving), and
FALL for a fall: she bends too far forward and too low for the walking gates' limits. She must also get to the other end (REACHED_M) and be at
rest there (REST_MPS, the step gate's). The rules count from SETTLED_S on: the small random errors every run starts with leave her a few
millimetres off the seat or the floor, and she drops onto them first. The soles are judged for each way by itself: they creep up to 5 mm along
the floor in each, with hardly any force on them. That is the simulator's: holding a contact, MuJoCo leaves out the acceleration that comes
from the leg's own turning (J' q'), here 1.2 m/s2, and lets the sole creep at that over its damping rate, 105 per s: 11 mm/s, as measured.

    fy proto chair [--seats 0.40,0.43,0.46] [--seeds N] [--half] [--jobs N] [--dev] [--replays DIR]

Writes sim/benchmarks/proto_chair.json (proto-chair/1; with --half, half the timestep, proto_chair-half.json). With --replays also one .npz
(t, qpos of the full model) per run of seed 0. No timestamps or absolute paths.
"""
from __future__ import annotations

import argparse
import math
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

import proto
import protometrics as pm
import protoresult as pr

sys.path.insert(0, str(proto.REPO / "sim" / "controllers"))
import wbc_model  # noqa: E402
import wbc_rise  # noqa: E402

REPO = proto.REPO
SCHEMA = "proto-chair/1"
RESULT = REPO / "sim" / "benchmarks" / "proto_chair.json"
PARAMS = "sim/scenarios/proto/chair.yaml"
SEAT = "seat"
SEATS_M = (0.40, 0.43, 0.46)
SEEDS = 3
SEAT_SIZE = (0.40, 0.44, 0.04)                # depth, width, thickness, m
SEAT_MU = 0.5
STAND_AT_S, SIT_AT_S, END_S = 1.0, 5.0, 8.5   # the operator's words; standing up and sitting down take about 2 s each
FALL = {"pelvis_height_fraction": 0.3, "trunk_tilt_deg": 85, "floor_contact_other_than_feet": True}
REACHED_M, REST_MPS = 0.010, 0.05
SETTLED_S = 0.5                               # as gates.yaml's cop_margin_mm rule


def scenario() -> dict:
    """The standing gate's scenario with the chair's parameters (chair.yaml) added."""
    scn = proto.load_scenario("stand")
    more = proto._yaml(REPO / PARAMS)["params"]
    named = scn["params"].get("param_file") or []
    return {**scn, "params": {**scn["params"], **more, "param_file": [*([named] if isinstance(named, str) else named), PARAMS]}}


def robot(su) -> wbc_model.Robot:
    return wbc_model.Robot(su.derived.model, su.actuated)


def seated(scn: dict, seat_m: float, seed: int, *, noise=True, options=None) -> tuple:
    """(setup, chair block, scenario params): she sits on a seat this high. ValueError when she could not get up from it."""
    import mujoco as mj
    gates, options = proto.load_gates(), options or proto.load_options()
    plain = proto.setup(scn, seed, gates=gates, options=options, noise=False)
    chair = {**scn["params"]["chair"], "seat_m": float(seat_m), "stand_qpos": plain.data.qpos.copy()}
    r = robot(plain)
    start = wbc_rise.path(r, plain.data.qpos.copy(), chair, 0.05)["q"][0]
    r.update(start, np.zeros(r.nv))
    front = float(np.mean([r.body_pos(r.body[f"thigh_{s}"])[0] for s in proto.SIDES]))

    def scene(spec):
        depth, width, thick = SEAT_SIZE
        spec.worldbody.add_geom(name=SEAT, type=mj.mjtGeom.mjGEOM_BOX, size=[depth / 2, width / 2, thick / 2],
                                pos=[front - depth / 2, 0.0, seat_m - thick / 2], priority=1, condim=3, friction=[SEAT_MU, 0.005, 0.0001],
                                rgba=[0.5, 0.35, 0.2, 1.0])
    su = proto.setup(scn, seed, gates=gates, options=options, noise=noise, scene=scene, start=start)
    return su, chair, {**scn["params"], "chair": chair}


def word(t: float) -> str:
    return "stand" if STAND_AT_S <= t < SIT_AT_S else "sit"


class Seat:
    """What the seat carries and how high her hips are, every EVERY steps (on_row)."""
    EVERY_S = 0.001

    def __init__(self, model):
        import mujoco as mj
        self.mj, self.geom = mj, mj.mj_name2id(model, mj.mjtObj.mjOBJ_GEOM, SEAT)
        self.hips = [mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, f"thigh_{s}") for s in proto.SIDES]
        self.every, self.f6 = max(1, round(self.EVERY_S / model.opt.timestep)), np.zeros(6)
        self.t, self.force, self.hip_z = [], [], []

    def __call__(self, k, model, data, rec):
        if k % self.every:
            return
        f = 0.0
        for i in range(data.ncon):
            if self.geom in (data.contact[i].geom1, data.contact[i].geom2):
                self.mj.mj_contactForce(model, data, i, self.f6)
                f += float(self.f6[0])
        self.t.append(k * float(model.opt.timestep))
        self.force.append(f)
        self.hip_z.append(float(np.mean([data.xpos[b][2] for b in self.hips])))

    def arrays(self) -> tuple:
        return np.array(self.t), np.array(self.force), np.array(self.hip_z)


def merged(loads: dict) -> dict:
    """joint_loads with the two sides' joints together: the larger of each."""
    out = {}
    for name, v in loads.items():
        b = pm.base_name(name)
        out[b] = {k: max(x, out.get(b, {}).get(k, 0.0)) for k, x in v.items()}
    return out


def cut(trace, start_s, end_s) -> dict:
    """The trace from start_s to end_s."""
    n, m = len(trace["t"]), (trace["t"] >= start_s - 1e-12) & (trace["t"] < end_s - 1e-12)
    out = {k: (v[m] if isinstance(v, np.ndarray) and v.shape[:1] == (n,) else v) for k, v in trace.items() if k != "feet"}
    return {**out, "feet": {s: {k: (v[m] if k != "sole_rect" else v) for k, v in f.items()} for s, f in trace["feet"].items()}}


def way(trace, t, hip_z, start_s, end_s) -> dict:
    """One way, from the operator's word to end_s: how long until her hips stay within REACHED_M of where they end, whether she is at
    rest there, how far her chest leans, and the joints' loads."""
    use = (t >= start_s) & (t < end_s)
    off = np.abs(hip_z[use] - hip_z[use][-1]) > REACHED_M
    last = int(np.flatnonzero(off)[-1]) if off.any() else 0
    m = (trace["t"] >= start_s) & (trace["t"] < end_s)
    rest = (trace["t"] >= end_s - 0.5) & (trace["t"] < end_s)
    speed = float(np.linalg.norm(trace["com_vel_xy"][rest], axis=1).max()) if rest.any() else None
    part = cut(trace, start_s, end_s)
    move, lift = (next(f["value"] for f in pm.no_step(part, 0, 0) if f["metric"] == k) for k in ("sole_move", "sole_lift"))
    return {"seconds": float(t[use][last] - start_s), "rest_speed_mps": speed, "hip_travel_m": float(hip_z[use][-1] - hip_z[use][0]),
            "chest_lean_deg": math.degrees(float(np.arccos(np.clip(trace["trunk_cos_tilt"][m].min(), -1, 1)))), "sole_move_mm": move, "sole_lift_mm": lift,
            "loads": merged(pm.joint_loads(part))}


def measure(trace, seat: Seat, stand_hip_z: float, seat_hip_z: float) -> dict:
    t, force, z = seat.arrays()
    up, down = way(trace, t, z, STAND_AT_S, SIT_AT_S), way(trace, t, z, SIT_AT_S, END_S)
    at = lambda s: z[max(0, int(np.searchsorted(t, s)) - 1)]  # noqa: E731
    up["reached"] = bool(abs(at(SIT_AT_S) - stand_hip_z) <= REACHED_M and up["rest_speed_mps"] < REST_MPS)
    down["reached"] = bool(abs(at(END_S) - seat_hip_z) <= 2 * REACHED_M and down["rest_speed_mps"] < REST_MPS)
    after = np.flatnonzero((t > SIT_AT_S + 0.5) & (force > 5.0))
    speed = np.gradient(z, t)
    end = t > END_S - 0.3
    feet = sum(trace["feet"][s]["fz"][trace["t"] > END_S - 0.3].mean() for s in proto.SIDES)
    return {"stand_up": up, "sit_down": down, "seat_landing_speed_mps": float(-speed[max(0, after[0] - 5):after[0] + 1].min()) if len(after) else None,
            "seat_force_peak_n": float(force[t > SIT_AT_S].max()), "resting_on_seat_n": float(force[end].mean()), "resting_on_feet_n": float(feet),
            "weight_n": float(trace["weight_n"]), "arm_body_contact_steps": int(trace["arm_body"].sum())}


def judge(trace, gates, row) -> list:
    """The broken rules' names."""
    n, settled = gates["standing_rules"]["no_step"], proto.subtrace(trace, SETTLED_S)
    if not len(settled["t"]):
        return ["fall"]
    found = [pm.fall(trace, FALL)] + pm.apply_rules(settled, gates, ["joints", "torque_sanity", "arm_limits", "leg_self_contact"])
    for start, end in ((STAND_AT_S, SIT_AT_S), (SIT_AT_S, END_S)):
        if trace["t"][-1] > start:
            found += pm.no_step(cut(trace, start, end), n["sole_lift_mm"], n["sole_move_mm"])
    bad = {f["metric"] for f in found if not f["ok"] and f["metric"] != "arm_body_contact"}
    return sorted(bad | {w for w in ("stand_up", "sit_down") if not (row.get(w) or {}).get("reached")})


def run_one(seat_m: float, seed: int = 0, *, half=False, replay=None) -> dict:
    gates, options, scn = proto.load_gates(), dict(proto.load_options()), scenario()
    if half:
        options["timestep_s"] = options["timestep_s"] / 2
    su, chair, params = seated(scn, seat_m, seed, options=options)
    m = su.derived.model
    driver = proto.make_driver(proto.simrun.load_controller(scn["controller"]), su, params, float(scn.get("delay_s", 0.0)))
    seat = Seat(m)
    r = robot(su)
    height = lambda q: (r.update(q, np.zeros(r.nv)), float(np.mean([r.body_pos(b)[2] for b in (r.body["thigh_left"], r.body["thigh_right"])])))[1]  # noqa: E731
    stand_z, seat_z = height(chair["stand_qpos"]), height(su.data.qpos.copy())
    sim = proto.simulate(su, driver, duration_s=END_S, chair=word, fall=FALL, on_row=seat, keep_qpos_every=round(0.005 / m.opt.timestep) if replay else None)
    row = {"seat_m": float(seat_m), "seed": int(seed), "outcome": sim.outcome, "solver_warnings": len(sim.warnings or [])}
    if sim.outcome == "completed":
        row.update(measure(sim.trace, seat, stand_z, seat_z))
    row["broken_rules"] = judge(sim.trace, gates, row)
    if replay:
        Path(replay).parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(replay, t=sim.qpos_t, qpos=su.derived.expand(sim.qpos), seat_m=seat_m, seat_x=m.geom_pos[seat.geom][0])
    return row


def _job(a) -> dict:
    seat_m, seed, half, replays = a
    return run_one(seat_m, seed, half=half, replay=Path(replays) / f"chair_{100 * seat_m:.0f}cm.npz" if replays and seed == 0 else None)


def worst(rows: list) -> dict:
    """Per way and joint, the largest of every load over the runs that ended."""
    out = {}
    for w in ("stand_up", "sit_down"):
        full = [r[w]["loads"] for r in rows if w in r]
        out[w] = {j: {k: max(x[j][k] for x in full) for k in full[0][j]} for j in full[0]} if full else {}
    return out


def inputs() -> dict:
    scn = scenario()
    groups = {g: set(p) for g, p in pr.input_files("stand", [scn["controller"]["name"]], REPO, scn).items()}
    groups["harness"] |= {"sim/scripts/protochair.py"}
    return pr.input_hashes(REPO, {g: sorted(p) for g, p in groups.items()})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy proto chair", description="She stands up from a chair and sits down again (report only, never a gate).")
    ap.add_argument("--seats", default=",".join(f"{s:g}" for s in SEATS_M), help="heights in m")
    ap.add_argument("--seeds", type=int, default=SEEDS)
    ap.add_argument("--half", action="store_true", help="half the timestep")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--dev", action="store_true", help="write under .fy-cache/proto/")
    ap.add_argument("--replays", metavar="DIR", help="also write seed 0's motion, one .npz per seat")
    a = ap.parse_args(argv)
    say = lambda m: print(m, flush=True)  # noqa: E731
    seats = [float(s) for s in a.seats.split(",")]
    whole = tuple(seats) == SEATS_M and a.seeds == SEEDS
    if not whole and not a.dev:
        say("fy proto chair: less than the whole set: use --dev")
        return 2
    hashed, work, rows = inputs(), [(s, n, a.half, a.replays) for s in seats for n in range(a.seeds)], {}

    def keep(w, r):
        rows[w] = r
        text = ""
        if "stand_up" in r:
            text = " ".join(f"{n} {r[n]['seconds']:.1f} s, knee {r[n]['loads']['knee']['torque_peak_nm']:.0f}, hip {r[n]['loads']['hip_fe']['torque_peak_nm']:.0f}, "
                            f"back {r[n]['loads']['lsj_fe']['torque_peak_nm']:.0f} N m;" for n in ("stand_up", "sit_down"))
        say(f"  seat {100 * r['seat_m']:.0f} cm seed {r['seed']}  {r['outcome']:<9} {text} {' '.join(r['broken_rules'])}")
    if a.jobs > 1 and len(work) > 1:
        with ProcessPoolExecutor(max_workers=a.jobs) as pool:
            todo = {pool.submit(_job, w): w for w in work}
            for f in as_completed(todo):
                keep(todo[f], f.result())
    else:
        for w in work:
            keep(w, _job(w))
    ordered = [rows[w] for w in work]
    result = {"schema": SCHEMA, "generated_by": f"fy proto chair{' --half' if a.half else ''}", "dev": int(a.dev), "complete": int(whole),
              "half_timestep": int(a.half), "inputs": hashed, "worst": worst(ordered), "runs": ordered}
    path = (REPO / ".fy-cache" / "proto" if a.dev else RESULT.parent) / f"{RESULT.stem}{'-half' if a.half else ''}.json"
    pr.write(result, path)
    say(f"  every rule kept in {sum(not r['broken_rules'] for r in ordered)} of {len(ordered)} runs -> {path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
