---
schema: roadmap-node/2
id: rm.v1-workbench-sim
title: "Sim pane: Code's runs viewed in the app as in MuJoCo's viewer, the model drawn from its own XML and any recorded run played and scrubbed, with joint torques, speeds and contact forces on one time cursor"
short: Sim pane
parent: rm.v1-workbench
blocked_by: [rm.v1-workbench-window]
estimate_days: 3.0
done_when:
  type: manual
signed_off: true
---
Joe's preference (2026-12-15): an extension of the MuJoCo viewer inside the app, so Code's results are seen without leaving it. MuJoCo's WebAssembly build is the first candidate. A tracked, generated pose file per run, written by `fy` from the run's raw arrays, is the fallback if WebAssembly proves too complex. Either way, the run's data reaches the pane through a file the repo's rules admit: `raw.npz` is gitignored, and `tools/ui` reads tracked files and imports no `mujoco`.

The controller prototype's viewer recordings (rm.v1-controller-prototype) should play here too, so they need one format with this pane.

Manual: Joe signs off after scrubbing a recorded run in the pane.
