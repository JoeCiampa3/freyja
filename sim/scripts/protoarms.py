"""
Arm movements, the stage Joe asked for on 2026-12-24 and started on 2026-12-26: she reaches, lifts, brings her hand to her face, reaches
overhead and waves on command while she keeps her balance. `fy proto arms`. It answers two things: what torque, speed and acceleration the
shoulder and the elbow give in a real movement of the whole body, and, in the replays (drawn by `fy look film`), which speed looks too slow
or too fast. Report only, never a gate.

The movements (MOVES) are the right arm's: from hanging to a pose, held, and back. Their joint angles are chosen here, not measured on
people. Every joint of a stroke follows the same minimum-jerk course (record 0008 D3's profile), and a stroke may bend the elbow on its way
(`via`), as an arm does that is brought up close to the body. A speed names the peak speed of the FASTEST joint of the movement, deg/s;
the stroke's time follows from it. The wave swings the forearm sideways about its pose, WAVES times, at the rate the speed gives.

SPEEDS: 110 is half of 222 and about 1.3 times the mean speed of a relaxed reach; 180 is today's design speed with 1 kg; 222 and 332 are
the mean and the mean plus two standard deviations of the peak shoulder speed of 20 people at two table tasks (memo 83). 332 is today's
design speed of the empty arm.

What she is told (Wanted). The controller follows an arm pose command with a spring and a damper (posture_kp, posture_kd) and with the
command's speed, not its acceleration: at these speeds the arm would trail far behind. The controller is not changed for this stage (every gate
would have to run again); the command leads the movement instead, by exactly what its spring and damper turn into the missing acceleration:
    lead + (kd / kp) lead' = q'' / kp.      `--plain` leaves the lead out.

    fy proto arms [--moves a,b] [--speeds a,b] [--kg 0,1] [--walking] [--plain] [--seeds N] [--jobs N] [--dev] [--replays DIR]

Writes sim/benchmarks/proto_arms.json (proto-arms/1; with --walking proto_arms-walking.json): per run and arm joint the torque, speed,
acceleration and power, how closely the arm followed, and how much the movement moved her. Torques are at the joint: the motors' own rotors
are not in the model. With --replays also one .npz (t, qpos of the full model) per run of seed 0. No timestamps or absolute paths.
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

REPO = proto.REPO
SCHEMA = "proto-arms/1"
SIDE = "right"
JOINTS = proto.ARM_JOINTS
ELBOW_NM = 13.0                        # the elbow's ceiling here (scenario()): gates.yaml's until 2026-12-27
SPEEDS = (110.0, 180.0, 222.0, 332.0)
LOADS = (0.0, 1.0)                     # kg at the hand's centre of mass (record 0008's design payload); she is not told
# deg, the model's own signs; what is not named stays hanging. swing: the wave's amplitude about the pose
MOVES = {"reach": {"pose": {"shoulder_fe": 70.0, "shoulder_ier": 5.0, "elbow": 30.0}, "via": {"elbow": 35.0}},
         "side": {"pose": {"shoulder_aa": -85.0}, "via": {}},
         "face": {"pose": {"shoulder_fe": 69.0, "shoulder_aa": -8.0, "shoulder_ier": 34.0, "elbow": 124.0}, "via": {}},
         "overhead": {"pose": {"shoulder_fe": 144.0, "shoulder_ier": 7.0, "elbow": 34.0}, "via": {"elbow": 50.0}},
         "wave": {"pose": {"shoulder_fe": 84.0, "shoulder_aa": -48.0, "shoulder_ier": -19.0, "elbow": 87.0}, "via": {},
                  "swing": {"shoulder_ier": 20.0, "elbow": -14.0}}}
WAVES = 4
START_S, HOLD_S, REST_S = 2.0, 1.0, 1.5       # she stands, moves, holds the pose, brings the arm back, stands
WALK_START_S = 8.0                            # walking: the ramp to 0.5 m/s ends at 4 s; seed n starts n thirds of a stride later,
WALK_SHIFT_S = 0.5                            # so that the seeds move the arm at different points of the step (a stride takes 1.5 s)
ACC_WINDOW_S = 0.01                           # the acceleration is the speed's change over this long
GRID_S = 0.0005


def _bell(u):
    """The way out and back of a `via` over a stroke, 1 at its middle, no speed or acceleration at its ends."""
    return 64.0 * (u * (1.0 - u)) ** 3


def _course(u):
    return u ** 3 * (10.0 - 15.0 * u + 6.0 * u * u)


def _diff(x, h):
    return np.gradient(x, h, axis=0)


class Wanted:
    """The arm command of one movement, {joint: rad} at a time, as proto.simulate asks for it. q, qd, qdd (n, 4): the movement itself on
    the grid t; told (n, 4): what the controller is told (q plus the lead)."""

    def __init__(self, move: str, speed_deg_s: float, start: dict, *, at_s=START_S, kp=60.0, kd=15.0, lead=True):
        m = MOVES[move]
        self.names = [f"{j}_{SIDE}" for j in JOINTS]
        self.q0 = np.array([float(start[n]) for n in self.names])
        delta = np.array([math.radians(m["pose"][j]) - q if j in m["pose"] else 0.0 for j, q in zip(JOINTS, self.q0)])
        via = np.array([math.radians(m["via"].get(j, 0.0)) for j in JOINTS])
        swing = np.array([math.radians(m.get("swing", {}).get(j, 0.0)) for j in JOINTS])
        speed = math.radians(speed_deg_s)
        u = np.linspace(0.0, 1.0, 4001)
        per_s = np.abs(_diff(_course(u)[:, None] * delta + _bell(u)[:, None] * via, u[1])).max()      # the fastest joint in a stroke of 1 s
        self.stroke_s = per_s / speed
        self.wave_hz = speed / (2.0 * math.pi * np.abs(swing).max()) if swing.any() else 0.0
        self.hold_s = WAVES / self.wave_hz if swing.any() else HOLD_S
        self.at_s, self.back_s = at_s, at_s + self.stroke_s + self.hold_s
        self.end_s = self.back_s + self.stroke_s
        self.stop_s = self.end_s + REST_S
        self.t = np.arange(int(math.ceil(self.stop_s / GRID_S)) + 2) * GRID_S
        up, down = (np.clip((self.t - a) / self.stroke_s, 0.0, 1.0) for a in (self.at_s, self.back_s))
        self.q = self.q0 + (_course(up) - _course(down))[:, None] * delta + (_bell(up) + _bell(down))[:, None] * via
        if swing.any():
            x = np.clip((self.t - self.at_s - self.stroke_s) / self.hold_s, 0.0, 1.0)
            grown = _course(np.clip(np.minimum(x, 1.0 - x) * WAVES, 0.0, 1.0))                      # the first and the last wave grow and fade
            self.q = self.q + (grown * np.sin(2.0 * math.pi * WAVES * x))[:, None] * swing
        self.qd = _diff(self.q, GRID_S)
        self.qdd = _diff(self.qd, GRID_S)
        self.told = self.q + (self._lead(kp, kd) if lead else 0.0)

    def _lead(self, kp, kd):
        out, x, k = np.zeros_like(self.q), np.zeros(len(JOINTS)), math.exp(-kp / kd * GRID_S)
        for i in range(1, len(out)):
            x = k * x + (1.0 - k) * 0.5 * (self.qdd[i] + self.qdd[i - 1]) / kp
            out[i] = x
        return out

    def _at(self, table, t):
        return np.array([np.interp(t, self.t, table[:, j]) for j in range(len(JOINTS))])

    def __call__(self, t: float) -> dict:
        return dict(zip(self.names, map(float, self._at(self.told, t))))


def _peak(x) -> float:
    return float(np.abs(x).max())


def measure(trace, wanted: Wanted) -> dict:
    """Per arm joint what it did from the movement's start to REST_S after its end, and what the movement did to her."""
    t, dt = trace["t"], float(trace["t"][1] - trace["t"][0])
    m = (t >= wanted.at_s) & (t <= wanted.stop_s)       # a walk goes on after it, and its stop swings the arms too
    if m.sum() < 3:
        return {}
    w = max(1, round(ACC_WINDOW_S / dt))
    out = {}
    for i, n in enumerate(wanted.names):
        j = list(trace["joints"]).index(n)
        q, qd, tau = trace["q"][m, j], trace["qd"][m, j], trace["tau"][m, j]
        want = np.interp(t[m], wanted.t, wanted.q[:, i])
        moving = t[m] <= wanted.end_s
        out[JOINTS[i]] = {"torque_peak_nm": _peak(tau), "torque_held_20ms_nm": float(pm._held_torque(tau[:, None], round(pm.HELD_S / dt))[0]),
                          "torque_rms_nm": float(np.sqrt(np.mean(tau[moving] ** 2))), "speed_peak_deg_s": math.degrees(_peak(qd)),
                          "acceleration_peak_deg_s2": math.degrees(_peak((qd[w:] - qd[:-w]) / (w * dt))) if len(qd) > w else None,
                          "power_peak_w": float(max(0.0, (tau * qd).max())), "power_braking_peak_w": float(max(0.0, (-tau * qd).max())),
                          "torque_holding_nm": float(abs(tau[int(np.searchsorted(t[m], wanted.back_s)) - 1])) if t[-1] > wanted.back_s else None,
                          "off_the_movement_deg": math.degrees(_peak(q - want))}
    com = trace["com_xy"][m]
    return {"joints": out, "com_travel_mm": [float(1000.0 * np.ptp(com[:, a])) for a in (0, 1)],
            "trunk_pitch_travel_deg": math.degrees(float(np.ptp(trace["trunk_pitch"][m])))}


def hand_speed(trace, wanted: Wanted, model, every_s=0.005) -> float:
    """The peak speed of the hand's centre of mass against her thorax, m/s, from the arm's measured joint angles."""
    import mujoco as mj
    data, step = mj.MjData(model), max(1, round(every_s / float(trace["t"][1] - trace["t"][0])))
    rows = np.flatnonzero((trace["t"] >= wanted.at_s) & (trace["t"] <= wanted.stop_s))[::step]
    if len(rows) < 2:
        return 0.0
    at = [model.jnt_qposadr[mj.mj_name2id(model, mj.mjtObj.mjOBJ_JOINT, n)] for n in wanted.names]
    j = [list(trace["joints"]).index(n) for n in wanted.names]
    hand, x = mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, f"hand_{SIDE}"), []
    for k in rows:
        data.qpos[at] = trace["q"][k, j]
        mj.mj_kinematics(model, data)
        mj.mj_comPos(model, data)
        x.append(data.xipos[hand].copy())
    return float(np.linalg.norm(np.diff(x, axis=0), axis=1).max() / (trace["t"][rows[1]] - trace["t"][rows[0]]))


def scenario(walking: bool) -> dict:
    """The gate's scenario without the arm's design limits (memo 129r): this study asks what a movement needs, and those limits came
    out of it. The elbow gets the 13 N m it had then."""
    scn = proto.load_scenario("walk-0p5" if walking else "stand")
    p = {k: v for k, v in scn["params"].items() if k != "arm_limits"}
    return {**scn, "params": {**p, "torque_limit_nm": {**p["torque_limit_nm"], "elbow": ELBOW_NM}}}


def run_one(move: str, speed: float, kg: float, seed: int = 0, *, walking=False, lead=True, replay=None) -> dict:
    gates, options, scn = proto.load_gates(), proto.load_options(), scenario(walking)
    row = {"move": move, "speed_deg_s": float(speed), "kg": float(kg), "seed": int(seed)}
    su = proto.setup(scn, seed, gates=gates, options=options)
    p = scn["params"]
    driver = proto.make_driver(proto.simrun.load_controller(scn["controller"]), su, p, float(scn.get("delay_s", 0.0)))
    if kg:
        proto.load_hands(su.derived.model, [SIDE], kg)          # after the controller got its copy of the model: she is not told
    wanted = Wanted(move, speed, dict(zip(su.derived.names, su.derived.full_qpos)), at_s=WALK_START_S + WALK_SHIFT_S * (int(seed) % 3) if walking else START_S,
                    kp=float(p["posture_kp"]), kd=float(p["posture_kd"]), lead=lead)
    command = None
    if walking:
        c = {**gates["gates"]["walk-0p5"]["command"]}
        c["distance_m"] = max(float(c["distance_m"]), math.ceil(float(c["speed_mps"]) * wanted.stop_s))
        command = proto.Command(c, float(su.data.qpos[proto._root_qposadr(su.derived.model)]))
    sim = proto.simulate(su, driver, duration_s=round(wanted.stop_s, 2), command=command, arms=wanted, fall=gates["common"]["fall"],
                         keep_qpos_every=16 if replay else None)
    gates["common"]["torque_sanity_nm"]["elbow"] = ELBOW_NM
    found = pm.apply_rules(sim.trace, gates, ["fall", "joints", "torque_sanity", "leg_self_contact"] + ([] if walking else ["standing_rules"]))
    if walking:                                  # from the end of the opening stand, as proto.walking_rules_from_s has it for the gates
        found += pm.apply_rules(proto.subtrace(sim.trace, float(c["stand_s"])), gates, ["walking_rules"])
    broken = sorted(f["metric"] for f in found if not f["ok"] and f["metric"] != "arm_body_contact")
    row.update({"outcome": sim.outcome, "broken_rules": broken, "stroke_s": wanted.stroke_s, "wave_hz": wanted.wave_hz, **measure(sim.trace, wanted),
                "hand_speed_peak_m_s": hand_speed(sim.trace, wanted, su.derived.model)})
    if replay:
        Path(replay).parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(replay, t=sim.qpos_t, qpos=su.derived.expand(sim.qpos))
    return row


def _job(a) -> dict:
    move, speed, kg, seed, walking, lead, replays = a
    name = f"arms_{move}_{speed:g}_{kg:g}kg{'_walking' if walking else ''}.npz"
    return run_one(move, speed, kg, seed, walking=walking, lead=lead, replay=Path(replays) / name if replays and seed == 0 else None)


def worst(rows: list) -> list:
    """Over the seeds: per movement, speed and load the largest of every measure, and in how many runs she kept every rule."""
    out = []
    for key in dict.fromkeys((r["move"], r["speed_deg_s"], r["kg"]) for r in rows):
        mine = [r for r in rows if (r["move"], r["speed_deg_s"], r["kg"]) == key]
        full = [r for r in mine if r.get("joints")]
        out.append({"move": key[0], "speed_deg_s": key[1], "kg": key[2], "runs": len(mine), "kept_every_rule": sum(not r["broken_rules"] for r in mine),
                    "stayed_up": sum(r["outcome"] not in ("fell", "diverged") for r in mine), "stroke_s": mine[0]["stroke_s"], "wave_hz": mine[0]["wave_hz"],
                    "joints": {j: {k: max((r["joints"][j][k] for r in full if r["joints"][j][k] is not None), default=None) for k in full[0]["joints"][j]} for j in JOINTS} if full else {},
                    "hand_speed_peak_m_s": max((r["hand_speed_peak_m_s"] for r in full), default=None),
                    "com_travel_mm": [max(r["com_travel_mm"][a] for r in full) for a in (0, 1)] if full else None})
    return out


def inputs(walking: bool) -> dict:
    scn = scenario(walking)
    groups = {g: set(p) for g, p in pr.input_files("walk-0p5" if walking else "stand", [scn["controller"]["name"]], REPO, scn).items()}
    groups["harness"] = groups["harness"] | {"sim/scripts/protoarms.py"}
    return pr.input_hashes(REPO, {g: sorted(p) for g, p in groups.items()})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy proto arms", description="Arm movements at several speeds, empty and with 1 kg (report only, never a gate).")
    ap.add_argument("--moves", default=",".join(MOVES))
    ap.add_argument("--speeds", default=",".join(f"{s:g}" for s in SPEEDS))
    ap.add_argument("--kg", default=",".join(f"{k:g}" for k in LOADS))
    ap.add_argument("--walking", action="store_true", help="while she walks at 0.5 m/s")
    ap.add_argument("--plain", action="store_true", help="without the lead: the controller is told the movement as it is")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--dev", action="store_true", help="write under .fy-cache/proto/")
    ap.add_argument("--replays", metavar="DIR", help="also write seed 0's motion, one .npz per run")
    a = ap.parse_args(argv)
    say = lambda m: print(m, flush=True)  # noqa: E731
    moves, speeds, loads = a.moves.split(","), [float(s) for s in a.speeds.split(",")], [float(k) for k in a.kg.split(",")]
    if set(moves) - set(MOVES):
        say(f"fy proto arms: no movement {sorted(set(moves) - set(MOVES))}; there are {', '.join(MOVES)}")
        return 2
    whole = moves == list(MOVES) and speeds == list(SPEEDS) and loads == list(LOADS) and a.seeds == 3 and not a.plain
    if not whole and not a.dev:
        say("fy proto arms: less than the whole set: use --dev")
        return 2
    hashed = inputs(a.walking)
    work = [(m, s, k, n, a.walking, not a.plain, a.replays) for m in moves for s in speeds for k in loads for n in range(a.seeds)]
    rows = {}

    def keep(w, r):
        rows[w] = r
        j = r.get("joints") or {}
        say(f"  {r['move']:<9}{r['speed_deg_s']:4g} deg/s {r['kg']:g} kg seed {r['seed']}  {r['outcome']:<9} "
            + " ".join(f"{n.replace('shoulder_', 'sh_')} {v['torque_peak_nm']:.1f} N m, off {v['off_the_movement_deg']:.0f};" for n, v in j.items()) + f" {' '.join(r['broken_rules'])}")
    if a.jobs > 1 and len(work) > 1:
        with ProcessPoolExecutor(max_workers=a.jobs) as pool:
            todo = {pool.submit(_job, w): w for w in work}
            for f in as_completed(todo):
                keep(todo[f], f.result())
    else:
        for w in work:
            keep(w, _job(w))
    ordered = [rows[w] for w in work]
    result = {"schema": SCHEMA, "generated_by": f"fy proto arms{' --walking' if a.walking else ''}{' --plain' if a.plain else ''}", "dev": int(a.dev), "complete": int(whole),
              "walking": int(a.walking), "lead": int(not a.plain), "inputs": hashed, "limits_nm": {j: ELBOW_NM if j == "elbow" else proto.load_gates()["common"]["torque_sanity_nm"][j] for j in JOINTS},
              "movements": MOVES, "worst": worst(ordered), "runs": ordered}
    base = REPO / ".fy-cache" / "proto" if a.dev else REPO / "sim" / "benchmarks"
    path = pr.write(result, base / f"proto_arms{'-walking' if a.walking else ''}{'-plain' if a.plain else ''}.json")
    say(f"  every rule kept in {sum(not r['broken_rules'] for r in ordered)} of {len(ordered)} runs -> {path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
