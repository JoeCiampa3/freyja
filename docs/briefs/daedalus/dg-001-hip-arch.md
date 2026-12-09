---
id: dg-001-hip-arch
title: Which hip actuation layout meets the walking loads inside the slim pelvis and thigh
placement: cloud
daedalus_model: fable
athena_model: sonnet         # the coordinator's call, 2026-12-09: Athena stays a Sonnet subagent for this goal (the Athena-as-thread question stays deferred)
budget:
  p1_minutes: 90
  p2p3_minutes: 720          # an overnight run; Joe: usage is plentiful until 2026-12-09 14:00 ET
  usage_share: 0.20
  rounds: 4
---

# dg-001-hip-arch: the hip actuation architecture

Written by Daedalus from `docs/briefs/daedalus/TEMPLATE.md` on the coordinator's dispatch of 2026-12-09 (Joe's messages of 01:27Z and 01:40Z:
run Daedalus on Fable, independently and overnight; the coordinator and Daedalus answer the in-run gates; Joe reviews only the final product).
There was no planning-thread ticket, so the gate text below was authored by the agent that then works it. That is a deviation from
`docs/agents/daedalus.md` ("written by Joe with the planning thread") and is repeated in the report. The gates were committed before any
candidate was scored, and are not restated, loosened or swapped afterwards.

## Objective

The roadmap needs `decisions/0010-hip-actuation-architecture.md` (`rm.v1-hip-architecture-adr`: "earlier hip-module work is an input, not a
commitment"). Find which hip actuation layout (how many actuators, where each sits, and how each reaches the three hip hinges: on-axis,
remote through cable or belt, serial or coupled through a differential) best meets the walking loads at the sizing speeds inside the
pelvis and thigh envelopes. Freyja is 170 cm and 65 kg, waist-to-hip 0.68, slim legs; the aesthetic envelope is not negotiable. The
product is a proposed record 0010 with its rejected options and the evidence behind each, and a memo Joe can read in plain language.

## Scorer

A candidate is a topology (which actuator drives which hinge through which elements), the catalog entry at each port, each element's
ratio, and a placement (each actuator body and each transmission element as an oracle primitive, owned by the pelvis or the thigh).
It gets three verdicts and a set of reported numbers.

**L, load (adr-0009 on adr-0035's map).** Demand: the `walk_treadmill` trials at 1.4 and 1.6 m/s, method A_filtered, every subject-stride,
the three hip hinges sampled at the same instants (angle, speed, torque), right and left limbs both (the left mirrored onto the right
module). They are mapped to each actuator's port by adr-0035 D1 (rates by J, torques by virtual work, efficiency by direction of power
flow), every statistic taken after the map (adr-0009 D2b), the candidate's own inertia added (D3). Rows: envelope, recurring peak, tail and
thermal, with the balance factors of adr-0009 D4 (1.5, 1.5, 1.0, 1.25) and the capabilities of D6 with its defaults where the datasheet
is silent (a geared unit's T_rep = T_cont; T_mom = the datasheet peak; the boundary built from the entry's cited points at its rated
voltage, provisional as adr-0009 says until 0028). The life row is reported as unrated where the entry has no life rating. `u_L` is the
largest utilization over the rows that close. The static rows of `stand_static` and `rom_sweep` enter as one-sample continuous cases.

**F, fit (adr-0007 through the clearance oracle).** Every primitive keeps a skin margin of at least t = 5 mm in its owner's body
(`pelvis`, `thigh_R`, the union of the two for hardware in the joint zone, adr-0007 D5), clears the pelvis reservations of
`data/envelope/reserved/pelvis.yaml` and the mirror image of the module across y = 0, and parts on different bodies stay clear of each
other over the hip range of motion read from `sim/models/freyja.xml`. `m_F` is the least skin margin in mm; a part-on-part overlap is
reported with its depth.

**K, kinematics.** The module reaches the model's hip limits on all three hinges, and for a coupled layout the smallest singular value
of the actuator-to-hinge Jacobian over the range, normalised so that a decoupled 1:1 drive scores 1, is at least 0.5 (the floor of the
hip-packing brief, constraint 7).

**Reported, never gating:** module mass and the share carried by the thigh; copper dissipation per actuator and per segment at each
sizing speed (adr-0009 D3e, D7); output-referred inertia; backdrive torque; the count of actuators, cable runs and bearings; the
0.5 m/s rows, labelled as the acceptance speed.

## Promising

`u_L` <= 1.0 on every row that closes, `m_F` >= 5 mm with no part-on-part overlap, and K met.

## Disproven

Any one of:
- `u_L` > 1.5 on the recurring-peak or the thermal row with the best catalog pairing and ratio the topology admits (more than half
  short on the two rows that do not depend on the bus voltage);
- `m_F` < 0 mm at the best placement found by a seeded search of at least 2000 evaluations (hardware through the skin: the frozen
  envelope, so the candidate is excluded, not traded);
- K's floor below 0.25, or a hip limit the module cannot reach.

Between the two thresholds a candidate is **open**, and is reported with the single change that would move it.

## Frozen

`docs/agents/frozen.md`. For this goal also: t = 5 mm; the sizing speeds 1.4 and 1.6 m/s (`docs/OVERVIEW.md`); adr-0009's factors,
classes and D6 defaults and adr-0035's map rules, as accepted records; the hip joint centre and limits as the model has them at the
goal's base commit.

## Negotiable

Each crossing is costed in the report (what it gains, what it gives up).
- **The actuator family.** The dispatch names AKH70-family modules for the main axes. A candidate may use another catalog entry on any
  axis; the cost entry states mass, volume, price and what the AKH70 option lacked.
- **An external ratio** between an actuator and its hinge (cable capstan, belt, linkage), with its efficiency and its volume.
- **Where the yaw (internal-external rotation) axis sits** and what drives it.
- **The sagittal demand's basis.** The record's A_filtered torque, or the dataset's own moment scaled to Freyja (`ENVELOPE.md`: the
  dataset-direct column is the sagittal sizing basis until the ankle gain is explained). Both are run; the headline names which.
- **The trunk mode** (A's leg rows do not depend on it; stated for completeness).

Not negotiable, though it will be reported: adr-0009 D6's T_rep default. A layout that passes only under another T_rep is not promising;
the T_rep at which it would pass is reported as the bench question it raises.

## Inputs

`decisions/0009-actuator-sizing-method.md`, `0035-actuator-map-method.md`, `0007-envelope-extraction.md`, `0004-hip-stop-pelvis-pose.md`,
`0039-hip-registration.md`, `0047-hjc-anteroposterior.md`, `0025-shoulder-actuation-concept.md` (the worked cable concept);
`drives/jnt.shoulder.yaml`, `tools/drives/` and memos 94 and 94b (the shoulder map as the example); `sim/runs/ENVELOPE.md`,
`sim/gait/*/GAIT*.md`, `sim/benchmarks/gait_extract.json`; `catalog/actuators/` (AKH70-48, AKH70-16 and the rest);
`data/envelope/pelvis.yaml`, `thigh_R.yaml`, `hip_registration.json`, `reservations.yaml`, `reserved/pelvis.yaml`,
`docs/schemas/envelope-oracle.md`, `tools/envelope/`; `docs/briefs/experiments/hip-packing-search-brief.md` and the branch
`exp/hippack-opus` (memos 1 to 3: the earlier packing search, an input and not a commitment); the roadmap nodes under
`rm.v1-hip-actuation`.

## Out of scope

The knee and the trunk (sibling goals dg-002 and dg-003 run in parallel; their experiment directories are not touched). Cable type and
size (0011), the B2 transmission selection (0012), the yaw actuator selection record (0013), bearings, structure and strength
(adr-0019), falls, the controller, CAD. Stairs and sit-to-stand have no reference kinematics in the repo, so no demand: the report says
what they could change and does not invent them.
