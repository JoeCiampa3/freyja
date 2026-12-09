---
id: dg-003-trunk
title: Trunk modes and the spine reservation - which trunk mode v1 walks in and is sized for, and where the v2 spine modules go
placement: cloud
daedalus_model: fable
athena_model: sonnet         # the dispatch names Sonnet; never Daedalus's model
budget:
  p1_minutes: 90
  p2p3_minutes: 480          # one overnight run; Joe's usage note of 2026-12-09 (plentiful until the weekly reset)
  usage_share: 0.25
  rounds: 3
---

# dg-003-trunk: trunk modes and the spine reservation

Written by Daedalus from `docs/briefs/daedalus/TEMPLATE.md` on the coordinator's dispatch of 2026-12-09 (project thread "Research trunk modes and
spine reservation"), under Joe's standing rule of the same day: Daedalus runs on his own overnight, answers the J-gates himself with the reasoning
recorded, puts no card to Joe mid-run, and Joe reviews the final product before anything enters the project. Joe did not write or approve this
text line by line; where it is wrong about what he wants, that is a finding for his review, not a licence.

## Objective

Two open roadmap decisions and one CAD hand-over.

**A. Trunk modes** (`rm.v1-trunk-modes-decided`, record `decisions/0005-trunk-modes.md`). v1's torso is one 3-DOF lumbosacral joint, unlocked and
actuated in gait, with the thoracolumbar and cervicothoracic joints rigid. Decide, with numbers, (A1) which of the envelope's trunk modes v1 walks
in, and (A2) which mode the lumbosacral hardware is sized for. The record feeds `rm.v1-lsj-concept` and `rm.v1-lsj-actuator-map`.

**B. Spine reservation** (`rm.v1-spine-reservation-decided`, record `decisions/0041-spine-reservation.md`). v2 aims at an actuated continuum
spine; `data/envelope/reservations.yaml` reserves three AKH70-size modules (diameter 90 mm, length 81.5 mm, 1.4 kg each, clearance 5 mm;
1,555,442 mm3). Decide which body or bodies hold them, where, in what orientation, and the density the rest of each body must then carry. The node's
deferral trigger stands: if no placement leaves a density the rest can carry, say so and fall back to a simpler v2 spine.

**C. The CAD hand-over.** Joe is about to place the spine actuators by hand in Fusion with the CAD workbench (`cad/workbench/`, memo 100). Produce
placement candidates and the parameters he needs there: module centres and axes, the keep-outs that bind them, and the trunk joint points of the
sculpt stance, each in the workbench frame and in the mesh frame.

The final product is the two proposed decision records, `docs/memos/memo103-*.md` and a pull request (the coordinator's dispatch; this overrides the
charter's "no `docs/memos/` number, never a PR against main" for this goal, because Joe's rule makes the PR his review of the product).

## Scorer

**A.** A trunk mode is scored per lumbosacral hinge (`lsj_fe`, `lsj_lat`, `lsj_ax`) at the sizing speeds 1.4 and 1.6 m/s (0.5 m/s is the acceptance
speed, shown, never sizing) by the demand it puts on the actuator: the 95th percentile and the maximum of the stride peak torque, the 95th percentile
of speed and of positive power, from the tracked extract `sim/benchmarks/gait_extract.json` (the Camargo data is not in the cloud, so no stride is
recomputed), beside the static rows of `stand_static` and `rom_sweep`. Each is expressed as a utilisation of the reservation's reference module with
adr-0009 D4's balance-class factor (1.5) where a rating exists for the quantity. The extract has no time series and no RMS (adr-0009, State of
play), so the thermal row is closed only by a model whose assumptions are listed, never by the extract alone. A claim about a mode the extract does
not hold (any sagittal mode, any compliant mode) rests on an independent model in the package and is labelled as a model result.

**B.** A candidate is three module poses (centre and axis direction of each cylinder), each assigned to the trunk body that holds its centre.
It is **feasible** when all of these hold:

1. every module passes `tools/envelope/oracle.clearance_union` on the trunk bodies it touches at `required_mm = 5` (the design shell, adr-0007 D4),
   skin only, with the committed caches (`envelope-cache-d06247595f10`);
2. every pair of modules keeps the file's 5 mm clearance between surfaces;
3. no module, dilated by its clearance, enters the shoulder's axial channel of adr-0025 D8(a) on either side: the joint ball (R_B from
   `data/shoulder/room.json`) swept 60 mm medially along the clavicle member from the envelope SJC.

A feasible candidate is then scored on a vector, never a single weighted number: (s1) least skin margin; (s2) the density the rest of each body
must carry with the modules inside its sheet mass, against the same body without modules; (s3) the clavicle member radius the modules leave
(adr-0025 D8(c); `data/shoulder/room.json` m4 rows are the reference); (s4) the largest vertical column left from the LSJ to the CJC (the corridor
of `data/envelope/corridor_result.json`); (s5) the shift of each holding body's centre of mass that three 1.4 kg modules cause, against the
sheet's; (s6) the volume of each module lying forward of the breast cap defined in P1 [design], reported, not a gate unless J1 makes it one.

## Promising

**A.** A mode in which every lumbosacral hinge's factored recurring peak (p95 x 1.5) at 1.6 m/s is within the reference module's peak torque and its
p95 speed within the rated speed. **B.** A feasible candidate whose holding bodies each keep a rest-density no higher than 1.5 kg/l with the modules
inside the sheet mass (the trunk's own no-module densities are 0.66, 1.19 and 1.85 kg/l; 1.5 is [design], chosen before any run, as a figure a
structure with batteries and actuators can plausibly meet and above which the body is mostly metal) and that leaves the clavicle member at least
the 8.68 mm radius adr-0025 D8(c) was written around.

## Disproven

**A.** A mode in which some hinge's unfactored p95 peak at a sizing speed exceeds the reference module's peak torque. **B.** A candidate that is
infeasible, or whose modules exceed the sheet mass of a holding body.

## Frozen

`docs/agents/frozen.md`. For this goal also: the module of `data/envelope/reservations.yaml` (count, diameter, length, mass, clearance); the three
trunk modes as `sim/scripts/retarget.py` defines them and the extract as committed; adr-0025's shoulder joint centre, ball and D8(a) channel;
adr-0040's sculpt stance (the sculpt is never moved to meet a joint).

## Negotiable

Each crossing is costed in the report.

- The module's orientation (the file gives none; `fy envelope reserve` assumed vertical axes at one height).
- One body for all three, or a split across bodies.
- The breast cap (no rule in the repo; Joe's stated intent in the planning chat is that breast volume is not hardware room).
- The hip joint centre's anterior-posterior position: main's snapshot has 56.94 mm ahead of the LSJ; adr-0047 (accepted 2026-12-09) moves it to
  43.47 mm once the sheet edit and the PC rerun land. Any result that depends on it is given for both or flagged.

## Inputs

`docs/OVERVIEW.md` section 7; `sim/runs/ENVELOPE.md`; `sim/benchmarks/gait_extract.json`; `sim/scripts/retarget.py` (the modes);
`decisions/0009-actuator-sizing-method.md`, `0025-shoulder-actuation-concept.md` (D8), `0040-trunk-stack-offset.md`, `0007-envelope-extraction.md`;
`data/envelope/reservations.yaml`, `reservations_result.json`, `corridor_result.json`, `trunk_joints.json`, the caches; `data/shoulder/room.json`,
`fall_arc.json`; `docs/schemas/envelope-oracle.md`; memos 39, 70, 71, 95, 96, 96c and 100; `catalog/actuators/cubemars-akh70-*.md`;
`cad/workbench/README.md`.

## Out of scope

The lumbosacral mechanism concept (`rm.v1-lsj-concept`), any actuator selection, the hip and knee (sibling goals), the controller, any change to
the sim, the sheet, the model, `tools/` or `analysis/`, rerunning the shoulder analyses on main's files, and any edit to an accepted record.
