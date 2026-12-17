# sim/scenarios/

One authored `<name>.yaml` per scenario; `fy run <name>` runs it. The file name must equal its `name:` key.

Keys: `model`, `seed`, `support` (`ground` or `gantry`), `drive` (`inverse_dynamics_playback`, gantry only, or
`controller`, forward dynamics), `controller` (`name` of a module in `sim/controllers/`, `version`), `duration_s`,
`window` (`start_s`, `end_s`: the measurement window), `options` (`timestep_s`, `integrator`, `verify_inverse`),
`fall` (thresholds, defaults: pelvis height below 60% of initial, trunk tilt beyond 45 degrees) and `params`
(handed to the controller). Everything in the file, PD gains and any timestep or integrator override included, is copied
into the run record.

- `rom_sweep.yaml` each limited joint across 99% of its model range, gantry, inverse dynamics
- `hold_pose.yaml` ideal-torque PD holds a standing pose, forward dynamics, applied torque. Verification only
  (`envelope: false`): its torques are kp times a sag angle, so they depend on the gains
- `stand_static.yaml` the gain-independent static solve for the same pose (`drive: static_equilibrium`,
  `support: ground_wrench`, zero-width window): contacts disabled, ground reaction supplied explicitly. Use this for standing loads
- `sweeps/*.yaml` posture sweeps for `fy sweep`: a base scenario, a grid of up to three pose parameters and constraints
- `gait/walk_treadmill.yaml` the spec for `fy gait walk_treadmill` (Stage 2): the dataset, speeds, subjects, methods B / A_native / A_filtered / H, smoothing, `pitch_mean`, `trunk` (a mode or a list: `rigid`, `counter_rotate`), `stand_pose` (`design`, the default, or `sculpt`: the trunk segment angles of `data/envelope/trunk_joints.json`, record 0040, proposed; `gait/walk_treadmill_sculpt.yaml` is walk_treadmill with it) and the double-support rule; `gait/camargo_mapping.yaml` maps the dataset's joints to the model's with signs. Gait specs are not run scenarios: they write `sim/gait/<id>/` and the envelope's gait rows, not `sim/runs/`

- `proto/` the controller prototype's gates (controller prototype brief 1; `fy proto ...`, `sim/scripts/protogate.py`). Not `fy run`
  scenarios. `gates.yaml` holds every threshold (Joe's; a test pins its hash). `options.yaml` holds the numerics every gate runs with
  (`timestep_s`, `integrator`, `cone`, `impratio`, `solver`, `iterations`, `ls_iterations`, `tolerance`, `noslip_iterations`; frozen at
  M0, evidence `fy proto numerics`). One `<milestone>.yaml` per gate (`harness.yaml` for M0, `stand.yaml` for M1, ...) with `name`,
  `controller` (`name`, `version`: a proto/1 module or a legacy one), `params` (handed to the controller), `pose` (as below) and an
  optional `delay_s` (sensing to torque, proto/1 controllers only, a whole number of steps). The harness removes gates.yaml's locked
  joints in a model derived in memory; nothing is written to the model file. `step.yaml` (M2) runs the same controller and
  parameters as `stand.yaml`; `fy proto shovemap` runs both (`sim/benchmarks/proto_shove_map.json`).

`pose` block (hold_pose, stand_static, proto): `com_x_rel_ankle_m` (required) and sagittal offsets `lsj_fe_deg`, `tj_fe_deg`,
`cj_fe_deg`, `pelvic_tilt_deg` (default 0, positive in the model's flexion direction), solved by `sim/scripts/leanpose.py`.
`envelope: false` marks a verification-only scenario: the load envelope lists it as excluded and it never drives a row.
`fy run <name> --set key.sub=value` overrides a value and records it.

Joint torque is about the model's own hinge axes (the decoupled hip architecture), not actuator torque.
