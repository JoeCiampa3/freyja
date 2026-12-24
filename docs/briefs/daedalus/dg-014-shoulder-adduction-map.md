---
id: dg-014-shoulder-adduction-map
title: A map for how shoulder adduction is treated, from the joint to the sheet, the model and the tools
placement: cloud
daedalus_model: fable
athena_model: sonnet
budget:
  p1_minutes: 30
  p2p3_minutes: 240
  usage_share: 0.05
  rounds: 3
---

# dg-014-shoulder-adduction-map

Memo 149. Roadmap node `rm.v1-shoulder-adduction-defined` (its record is `decisions/0043-shoulder-adduction.md`). Written by the thread
"Define how shoulder adduction works" from Joe's message of 2026-12-23 ("investigate the shoulder-adduction-defined node, and come up with a
map for how to treat shoulder adduction. This one is actually going to be used in the repo") and the coordinator's dispatch note. The branch
is the one the thread was given, `claude/project-thread-kg3aae`. J1 is answered by Daedalus under Joe's standing rule of 2026-12-09 and
recorded in `proposal.md`. A Hephaestus stage in the same thread puts the refereed result into the repo; this ticket covers the research
stage only.

## Objective

The sheet's shoulder adduction row is a deliberate 0, so `shoulder_aa` runs from -182.7 to 0 degrees and the standing arm sits on its stop
(memo 25 item 4). adr-0002 already says the value is pose dependent and is to be built from a known horizontal flexion value. Joe's question
of 2026-10-31: the hanging arm cannot adduct at all, a flexed arm can, so how far, and as a function of what?

The product is a map: for the model's chain (`shoulder_fe`, then `shoulder_aa`, then `shoulder_ier`), the largest adduction angle as a
function of the flexion angle over the whole flexion range, with, at each flexion angle, what sets it (the body in the way, or the joint
itself), and how much the answer moves with arm rotation and elbow bend. From the map follow: one sourced number and its exact definition
for the sheet row; a recommendation for how the model, the checks, the sweeps and the controller treat the pose-dependent part; what the map
says about the shoulder gimbal's required set and singular line (adr-0025 D2); and a draft of record 0043, status `proposed`.

It feeds Joe's decision on record 0043 and the sheet edit that `rm.v1-rom-gaps-filled` waits on.

## Scorer

No single scalar. The result is scored on five gates, each a numbered claim with one script and one number:

- **G1, sourced.** The value proposed for the sheet row comes from a named table (paper, table, row, sex, method, active or passive,
  starting position), read from the paper's own text, and is compared with at least one independent source. A value from memory or from a
  summary of a paper fails this gate.
- **G2, the body's part of the map is reproducible.** One script computes, from the envelope cache (key in Inputs) and the committed model,
  the largest adduction before the arm's skin meets the rest of the body's skin, per flexion angle. Halving the angle step and halving the
  surface sample spacing each move the limit by at most 1.0 degree at every flexion angle (1.0 because the sourced ranges carry standard
  deviations of 8 to 10 degrees, and the envelope's grid is 2 mm on a 0.6 m arm, 0.2 degrees). At the zero pose the arm does not read as
  colliding outside the stated joint keep-out. The contact tolerance and the keep-out are stated before the map is computed and are not
  tuned afterwards.
- **G3, a form the repo can hold.** A table or a small fit of the map that reproduces the computed limit within 2.0 degrees at every
  flexion angle in the model's range (-57.3 to 172), small enough to live in one authored or generated file and to be evaluated by a tool
  without the envelope cache.
- **G4, the treatment options are compared on the model.** At least: keep 0; one box value and nothing else; one box value plus the map as
  data that tools and checks read; the map enforced inside the simulation. For the last, a variant of the model built in memory (the
  template is not edited) shows how closely the mechanism follows the map and what it costs in simulation time and in changed results.
- **G5, a picture.** One figure Joe can read without the text: the map over flexion, what sets it where, the box the sheet gives today and
  the box proposed, and where the standing arm, the arm swing and the gimbal's singular line sit in it.

## Promising

A way of building the map is promising when the limit is defined at every flexion angle of the model's range, every number in it is either
sourced (G1) or reproduced by script (G2), and it passes G3.

## Disproven

A way of building the map is disproven when it cannot hold G2's convergence, when a number it rests on cannot be sourced or scripted, or
when it needs a frozen item crossed. A treatment option is disproven when it leaves the standing pose on a stop, lets the arm pass through
the body in a run the repo already makes, or changes a committed result without that being stated.

## Frozen

`docs/agents/frozen.md`, plus for this goal:

- The chain order `shoulder_fe`, `shoulder_aa`, `shoulder_ier` and the template. The sim is not re-chained (adr-0025 D3, "Simulation").
- The gimbal's axis 1 (`data/shoulder/axis_search.json#/basins/1/u1`, adr-0025 D2b). The map is compared with it; it is not moved.
- adr-0002's statement that shoulder adduction is pose dependent and built from a known horizontal flexion value.
- The sheet. The proposed edit is written out for Joe (cell, old value, new value, note text); it is not made.
- No arm-torso contact tolerance, keep-out or soft-tissue allowance is chosen by looking at the resulting map.

## Negotiable

Each crossing is costed in the report (what it gains, what it gives up).

- The arm pose the reference map is drawn for (rotation and elbow angle), as long as the sensitivity to both is reported.
- Hard skin against hard skin, or an allowance for soft tissue giving way. The default is hard on hard: Freyja's shells do not compress.
- The joint keep-out: how much of the arm next to the shoulder joint is left out of the contact test, where the two bodies overlap by
  construction (adr-0007 D5).
- Whether the map is stated in the model's two angles or in ISB plane and elevation, as long as both are given for the picture.

## Inputs

- `roadmap/nodes/rm.v1-shoulder-adduction-defined.md`, `roadmap/nodes/rm.v1-rom-gaps-filled.md`.
- `docs/memos/memo25-*.md` item 4; `docs/briefs/ariadne/stage2g-sheet-spec.md` section 3; `decisions/0002-anthropometric-basis.md`.
- `decisions/0025-shoulder-actuation-concept.md` D2 and D3; `data/shoulder/inputs/axis_search.yaml` (B1, and S2, whose cross-body value is
  from memory "until decision 0043 exists"); `data/shoulder/axis_search.json`.
- `sim/models/freyja.xml` and `params/snapshot.csv` at commit 7684ad0 (shoulder ranges: flexion 172, extension 57.3, abduction 182.7,
  adduction 0, external rotation 99.6, internal rotation 67.1).
- The envelope cache `envelope-cache-a7afe1727753` (`fy envelope cache pull`), read through `tools/envelope`; `tools/envelope/joint_poses.py`
  for the relative pose of two bodies at given joint angles.
- Joe's chat of 2026-10-31 to 2026-11-02, "Shoulder adduction range of motion": the 0 is a placeholder; the limit at rest is the torso, not
  the joint; horizontal adduction at 90 degrees of flexion is the reported quantity; the question is how the limit changes with flexion.
- Candidate sources named by the node and the sheet spec: Moromizato et al. 2016 (J Physiol Anthropol 35:23) Table 1, females; Boone and
  Azen 1979 (J Bone Joint Surg Am 61:756). For the shape of the joint's own limit: the published humerothoracic range-of-motion envelopes
  (for example Engin and Chen 1986; Haering, Raison and Begon 2014).

## Out of scope

- Correcting the other shoulder rows (the abduction side of the same box, extension, rotation). If the map shows their overstatement for
  free, it is reported in one paragraph and goes to `ideas.md`.
- Clavicle and scapula degrees of freedom, and moving the shoulder joint centre.
- Choosing or moving the gimbal's axes, re-chaining the sim, and any actuator sizing.
- Editing the template, `pre_processor`, the sheet or any committed run or benchmark.
