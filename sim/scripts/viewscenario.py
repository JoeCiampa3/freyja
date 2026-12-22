"""
View a scenario live in the MuJoCo viewer (no run record is written).

    python sim/scripts/viewscenario.py hold_pose [--set pose.com_x_rel_ankle_m=0.02] [--speed 0.5]    (or: fy view hold_pose)

The scenario is set up exactly as the runner sets it up (timestep and integrator overrides, the solved pose, the
controller), after the same model and snapshot hash check. Stepping is paced against the wall clock; at the 0.0002 s
timestep hold_pose needs 5000 steps per second, so on a slow machine it runs slower than real time (see --speed).
Close the window to stop. --look [human|shapes] draws a figure (tools/look) in place of the primitive geoms; the physics is the same.

    python sim/scripts/viewscenario.py --replay sim/benchmarks/proto_replays/<file>.npz [--speed 0.25]    (or: fy view --replay FILE)

plays a replay file of `fy proto record` (the full model's qpos at 100 Hz) in the same viewer, posed frame by frame (no
dynamics), at --speed times real time; pause, slow down and turn the camera in the viewer as usual.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

import simrun


def build(scn: dict, model_path=None, snapshot_path=None, meta_path=None, controllers_dir=None, look=False):
    """-> (model, data, controller) ready to step; raises the runner's errors for a stale model or a bad scenario."""
    import mujoco as mj
    simrun.check_scenario(scn)
    model_path = model_path or simrun.MODEL_FILE
    simrun.verify_inputs(model_path, snapshot_path or simrun.SNAPSHOT_FILE, meta_path or simrun.META_FILE)
    ctrl = simrun.load_controller(scn.get("controller"), controllers_dir)
    options = scn.get("options") or {}
    if look:
        sys.path.insert(0, str(simrun.MODEL_FILE.parents[2] / "tools"))
        from look import model as lookmodel
        model = lookmodel.display_model(model_path=model_path, figure="human" if look is True else look)
    else:
        model = mj.MjModel.from_xml_path(str(model_path))
    if "timestep_s" in options:
        model.opt.timestep = float(options["timestep_s"])
    model.opt.integrator = simrun.INTEGRATORS[options.get("integrator", "euler")]
    if scn["support"] == "gantry":
        model.opt.disableflags |= int(mj.mjtDisableBit.mjDSBL_CONTACT)
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    if scn.get("pose"):
        simrun._apply_pose(mj, model, data, scn["pose"])
    ctrl.reset(model, data, {**(scn.get("params") or {}), "seed": scn["seed"]})
    return model, data, ctrl


def advance(model, data, ctrl, scn) -> None:
    """One timestep of the scenario's drive."""
    import mujoco as mj
    if scn["drive"] == "controller":
        mj.mj_step1(model, data)
        ctrl.step(model, data, data.time)
        mj.mj_step2(model, data)
    else:  # gantry playback: the pose follows the prescribed trajectory (no dynamics to integrate)
        ctrl.prescribe(model, data, data.time)
        mj.mj_forward(model, data)
        data.time += model.opt.timestep


class ReplayError(ValueError):
    """A replay file that does not fit the model."""


def load_replay(path, model) -> tuple:
    """-> (t, qpos) of a replay file (sim/scripts/protorecord.py: t, qpos, qpos_names), checked against the model's qpos names."""
    with np.load(path, allow_pickle=False) as z:
        missing = {"t", "qpos", "qpos_names"} - set(z.files)
        if missing:
            raise ReplayError(f"{Path(path).name} lacks {sorted(missing)}")
        t, qpos, names = np.asarray(z["t"], dtype=float), np.asarray(z["qpos"], dtype=float), [str(n) for n in z["qpos_names"]]
    if names != simrun.qpos_names(model):
        raise ReplayError(f"{Path(path).name} was written for another model (its qpos names differ from the model's {model.nq})")
    if qpos.ndim != 2 or qpos.shape[1] != model.nq or len(t) != len(qpos) or len(t) == 0:
        raise ReplayError(f"{Path(path).name}: qpos {qpos.shape} and t {t.shape} do not fit a model with nq {model.nq}")
    if np.any(np.diff(t) <= 0):
        raise ReplayError(f"{Path(path).name}: t is not increasing")
    return t, qpos


def frame_at(t, sim_time: float) -> int:
    """The index of the last frame at or before sim_time (the first before the start, the last after the end)."""
    return int(np.clip(np.searchsorted(t, sim_time + 1e-12, side="right") - 1, 0, len(t) - 1))


def show_frame(model, data, qpos) -> None:
    """Pose the model at a replay frame (kinematics only: mj_forward, no dynamics)."""
    import mujoco as mj
    data.qpos[:] = qpos
    data.qvel[:] = 0.0
    mj.mj_forward(model, data)


def play_replay(path, speed=1.0, model_path=None) -> int:
    import mujoco as mj
    import mujoco.viewer
    model = mj.MjModel.from_xml_path(str(model_path or simrun.MODEL_FILE))
    data = mj.MjData(model)
    t, qpos = load_replay(path, model)
    start = time.perf_counter()
    with mujoco.viewer.launch_passive(model, data) as viewer:
        while viewer.is_running():
            now = t[0] + (time.perf_counter() - start) * speed
            show_frame(model, data, qpos[frame_at(t, now)])
            viewer.sync()
            if now > t[-1]:
                break
            time.sleep(0.01)
    print(f"view: replayed {t[-1] - t[0]:.2f} s of {Path(path).name}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy view", description="View a scenario live in the MuJoCo viewer, or play a replay file (fy proto record).")
    ap.add_argument("scenario", nargs="?")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--speed", type=float, default=1.0, help="wall-clock speed target (0.5 = half speed)")
    ap.add_argument("--replay", metavar="FILE", help="play a replay file (.npz: t, qpos, qpos_names) instead of simulating")
    ap.add_argument("--look", nargs="?", const="human", default=False, choices=("human", "shapes"),
                    help="draw a figure in place of the primitive geoms: human (default) or shapes, the jointed mannequin (display only; key 3 shows the geoms)")
    args = ap.parse_args(argv)
    if args.replay:
        try:
            return play_replay(args.replay, args.speed)
        except (ReplayError, OSError) as e:
            print(f"view: {e}", file=sys.stderr)
            return 2
    if not args.scenario:
        ap.error("name a scenario or give --replay FILE")
    try:
        scn = simrun.apply_overrides(simrun.load_scenario(args.scenario), args.set)
        model, data, ctrl = build(scn, look=args.look)
    except (simrun.ScenarioError, simrun.StaleModelError) as e:
        print(f"view: {e}", file=sys.stderr)
        return 2
    import mujoco.viewer
    start = time.perf_counter()
    with mujoco.viewer.launch_passive(model, data) as viewer:
        while viewer.is_running() and data.time < scn["duration_s"]:
            due = (time.perf_counter() - start) * args.speed
            while data.time < min(due, scn["duration_s"]):
                advance(model, data, ctrl, scn)
            viewer.sync()
            time.sleep(0.004)
        print(f"view: simulated {data.time:.2f} s of {scn['duration_s']} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
