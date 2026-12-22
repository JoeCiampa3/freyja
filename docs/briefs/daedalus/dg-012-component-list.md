---
id: dg-012-component-list
title: What has to go in each body segment, with real sizes and a shortlist for each drive
placement: cloud
daedalus_model: fable
athena_model: sonnet
budget:
  p1_minutes: 45
  p2p3_minutes: 300
  usage_share: 0.10
  rounds: 3
---

# dg-012-component-list

Memo 143. This run gathers information. It does not look for a body plan.

## Objective
Harmonia cannot give a useful answer while parts are missing from its list. Joe (2026-12-22) wants that information built first: every component each segment must hold, the ballpark size of the actuators with a shortlist of what fits, the drive trains, and the structural members.
Start from the draft "Freyja parts list by body segment" (Claude Doc id 8861cde1-391d-493d-8959-8fe4a1f71139). Turn each "unknown" or "estimated" row into a sized entry with a source, or say exactly what blocks it.

The products, in the package:
1. **Component list** per segment: part, count, size and shape, mass, what fixes its location (a joint axis, a neighbour, or free), source, and status (settled, estimated, unknown). Exact for chest, belly, pelvis, shoulder, upper arm and thigh; rough for the rest.
2. **Actuator shortlist** for each driven v1 joint: at most three options, each with torque, speed and duty margin against that joint's current load basis, its drive train (direct, screw, cable, belt, gear), its driver board, and the size and mass of the whole set. If nothing passes, say so and by how much.
3. **Structure**: first-cut sections for the limb bones, clavicle, pelvis frame and waist link, plus the main joint bearings, sized by script from the repo's load cases.
4. **What each open decision is worth**: the short list of Joe's answers that would remove the most uncertainty.

## Order of work
Chest, belly and pelvis; then thigh; then shoulder and upper arm; then the rest, roughly. If the budget runs short, stop at a segment boundary with the finished segments complete.
Known gaps to close first: driver boards (at least 12 motors have none in Harmonia), limb bones, joint bearings, clavicles with shoulder cables and fall absorbers, the elbow drive, the hip rotation reduction, and the forward-back spine motor (253 N m needed at the shaft, 222 N m peak from today's stand-in).

## Scorer
Daedalus proposes one in P1. It must cover: share of rows with a sourced size, margins recomputed by script, whole-set size (motor, drive, driver, mount, bearings) and not the bare motor, and whether Joe can buy the part singly or make it in house.

## Promising
Every row for chest, belly, pelvis and thigh is sized with a source, and every driven joint there has at least one passing option or a stated miss in numbers.

## Disproven
A joint for which no obtainable actuator and drive train meets its load basis. Report the miss and the lever that would close it.

## Frozen
`docs/agents/frozen.md`; accepted records; the body's shape; the 1.4 m/s sizing walk (0050); spine loads (0049); the actuator torque ceiling (0053). No CubeMars rating beyond its data sheets, and no assumed repeated-peak rating. No outsourced custom parts.

## Negotiable
Motor family, reduction, drive type, bone section and material. The earlier hip, knee, ankle and trunk research are candidates, not settled choices.

## Joe's standing views
Read project memory `shoulder-elbow-maps.md` in full. For the shoulder and elbow, list and size what each surviving concept would need; do not pick a concept. Keep forearm room for wrist and finger motors. Arm parts sit centred on the arm axis.
Two answers are still open: whether the neck moves in v1, and how long a battery charge lasts. Carry both cases of each; do not assume.

## Inputs
`bodyplan/` (including `PLACEMENT.md` and `allowances.yaml`), memo 136, `catalog/`, `data/maker-extracts/`, `data/drives/`, records 0008, 0010, 0014, 0016, 0019, 0025, 0035, 0049, 0050 and 0053 (check each one's status before using it), project memory `hip-architecture.md`, `knee.md`, `ankle.md`, `supplier-questions.md`. Memos 137 (spine drives) and 139 (sensors) are unreviewed: use them, but mark every row that depends on them.

## Out of scope
Placing parts, ranking body plans, any edit to Harmonia's files or accepted records, a new joint concept, CAD. Deliver Harmonia-ready rows as a proposed file in the package only.

## Finish
One page for Joe on the review shelf: a picture of the body with each segment's list state (known, estimated, blocked), and at most three decisions.

## Running it
Follow `docs/agents/daedalus.md` and `/mnt/project-files/holiday-window/00-overnight-rules.md`. Joe's standing rule of 2026-12-09 applies: answer J1 yourself and record the reasoning; no card to Joe mid-run; he reviews only the final product. Copy this ticket verbatim to `docs/briefs/daedalus/` on your branch and commit it first. Use scripts, not hand estimates; vendor any code from another goal's directory before Athena's first round; mark anything read only through a fetch summary as `fetch-summary`.
