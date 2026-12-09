---
id: dg-004-ankle
title: Ankle actuation concept (actuated DOF, mechanism, placement, governing load case)
placement: cloud
daedalus_model: fable
athena_model: sonnet         # never Daedalus's model; Joe's model plan of 2026-12-08 (Daedalus Fable, Athena Sonnet)
budget:
  p1_minutes: 60
  p2p3_minutes: 300
  usage_share: 0.15
  rounds: 4
---

# dg-004-ankle: ankle actuation concept

Written by Daedalus from `docs/briefs/daedalus/TEMPLATE.md` at the coordinator's dispatch of 2026-12-09, under Joe's standing rule of the
same day: Daedalus runs on his own, answers the J gates himself with the reasoning recorded, and Joe reviews only the final product
(one proposed decision record and one memo) before anything enters the project. The gate text below is never restated, loosened or
swapped for an easier problem (`docs/agents/daedalus.md`).

This run is also a model-mix trial Joe asked for: Daedalus (Fable) plans, prunes, judges, words the claims and reviews; the scripts are
written by subagents on Opus from Daedalus's briefs. The split is recorded in `ledger.md` and reported in the memo. It changes nothing
in what counts as evidence: a number is a claim only when a committed script reproduces it and Athena has had the chance to rerun it.

## Objective

One open roadmap decision: `rm.v1-ankle-concept`, the record `decisions/0016-ankle-actuation-concept.md`. The node's title names what the
record must state:

1. **The actuated degrees of freedom.** The model's ankle has two hinges, plantar-dorsiflexion (`ankle_pdflex`) and inversion-eversion
   (`ankle_ie`). Which are driven, and what the undriven one (if any) is instead.
2. **The mechanism.** What turns motor torque into ankle torque (direct, gear, screw and lever, parallel rods, cable), as a chain of
   adr-0035 element types or with the new type it needs named.
3. **The placement.** Where the actuators sit (shank, foot, on the axis, remote), given what the knee concept (proposed adr-0014,
   goal dg-002-knee) leaves of the shank and that the shank's lower end is the leg's narrowest section.
4. **The governing load case.** Which demand sizes the ankle under adr-0009 D1: the basis (method A_filtered or the dataset-direct row)
   and statistic for level walking at the sizing speeds (1.4 and 1.6 m/s); what the inversion-eversion demand is worth, given that
   `sim/runs/ENVELOPE.md` marks it unverified; standing; and the cases the gait data does not hold (stairs), from a cited source scaled
   to Freyja or the statement that none exists. If the ankle needs its own load-basis record like the knee's (the node's note), the
   product says so and proposes its content inside 0016; it does not open a second record.

The product is one proposed decision record and one memo. Nothing is selected or sized: the actuator selection, the ankle's drive file
and map, and the shank and foot structures come after.

## Scorer

Daedalus proposes one in P1, and under Joe's standing rule approves it himself at J1 with the reasoning recorded in `proposal.md`.
Whatever the scorer is, it judges a concept on at least these four things, each with a number:

- **Fit.** The concept's hardware inside the inner envelope at t = 5 mm, by `tools/envelope/oracle` on the shank and foot caches,
  over the ankle range the concept claims, outside the volume the knee concept takes at the top of the shank.
- **Demand.** The rows of adr-0009 D4 that can close at concept level (envelope, recurring peak, tail, thermal), with adr-0009's
  factors for a balance joint and its defaults for a silent datasheet (adr-0009 D6, adr-0046), on the walking trials, through the
  transmission as adr-0035 maps it, with both hinges' samples taken at the same instants where an actuator serves both (adr-0009 D2).
- **Passage.** What the concept puts through the shank's narrowest section (inscribed radius 19.75 mm at t = 5 mm, station 370 mm)
  and what cross-section it leaves there for the shank's own structure.
- **Cost.** Mass and where it sits along the leg, the number of non-catalog parts, and the price where the catalog gives one.

## Promising

A concept is promising when all of these hold:

1. every solid it places has a skin margin of at least 5 mm in the oracle (feasible, no slab overrun) over the ankle range it claims,
   and that range covers at least the walking range of the trials;
2. every adr-0009 D4 row that can close at concept level has utilization u <= 1 for the level-walking case, on the basis the
   load-case part recommends, with motors or actuators that are in `catalog/actuators/`;
3. its moving parts pass the shank's narrowest section with the scorer's 5 mm kept, and the section left for structure is stated.

The load-case part is promising when every case it names has either a cited source with the number scaled to Freyja or an explicit
"no source", and each choice between candidate rows is made by a check that can tell them apart, not by preference.

## Disproven

A concept is disproven when any of these holds:

1. no placement tried fits: the best skin margin found is below 5 mm by more than one voxel (2 mm);
2. a closable adr-0009 D4 row has u > 1 for the level-walking case with every candidate in `catalog/actuators/` that fits, on both
   candidate bases (A_filtered and dataset-direct), so no choice of basis rescues it;
3. it crosses a frozen item.

## Frozen

`docs/agents/frozen.md`. For this goal also:

- the shell thickness t = 5 mm (adr-0007 D4's default);
- adr-0009's factors, classes and silent-datasheet defaults, and adr-0046's rule, as written: the ankle is a balance joint;
- adr-0035's formulation: a transmission is a chain of admitted element types, ratio and efficiency per sample; a type with more
  actuators than hinges needs a load-sharing rule in a decision record (D2);
- adr-0001: the toe is passive and no volume is reserved in the foot for a toe drive;
- the committed gait products as the walking data. No gait run is made in the cloud: the raw dataset is not there. The per-stride
  arrays are the ones the hip goal exported from the pipeline on Joe's PC (branch `exp/daedalus-dg-001-hip-arch`, commit 38013596),
  read by hash.

## Negotiable

- **The knee's share of the shank.** adr-0014 is proposed, not accepted. Daedalus states the shank volume he assumes the knee crank
  and link sweep and reports each concept's fit with and without it. Costed as the margin each concept loses.
- **Full range.** A concept may cover less than the model's ankle ranges (-62.1 to 25.0 degrees and -19.2 to 36.2 degrees) if it covers
  the walking range of the trials. Costed as the degrees given up and what posture they remove.
- **Catalog scope.** A concept may use an element with no catalog entry (a ball screw, a rod end, a spring). Costed as one
  `source needed` per element, with the vendor figure it was screened on cited.
- **The inversion-eversion demand.** The envelope marks it unverified. A concept may be scored against a stated bracket of it rather
  than one number. Costed as the range of the result across the bracket.
- **An elastic element.** A spring in parallel or in series with the drive may be scored if the trials alone can score it (the joint's
  net torque and motion are unchanged). Costed as the element adr-0035 does not yet admit and what the spring does outside walking.

## Inputs

`decisions/0009-actuator-sizing-method.md`, `0035-actuator-map-method.md`, `0046-repeated-peak-gearless-elements.md`,
`0037-fall-design-basis.md` (D5(b), the shank's wall room; the foot has no fall zone), `0001-toe-joint.md`, `0007-envelope-extraction.md`,
`0014-knee-actuation-concept.md` and `0003-knee-load-basis.md` (proposed; the form of the records and the knee's share of the shank),
`0025-shoulder-actuation-concept.md` (the form of a concept record); `experiments/dg-002-knee/` (the knee goal: `package/kneelib.py`,
`a4_lever.py`, `kneegeom.py` as the template); `sim/runs/ENVELOPE.md` and `sim/runs/DIGEST.md` (the ankle rows, the unverified
inversion table, standing); `data/envelope/shank_R*.{yaml,csv}`, `foot_R*.{yaml,csv}` and the cache (`fy envelope cache pull`);
`docs/schemas/envelope-oracle.md`; `tools/drives/` (the element types); `catalog/actuators/`; `roadmap/nodes/rm.v1-ankle-*.md`,
`rm.v1-shank-structure.md`, `rm.v1-foot-structure.md`; `thread/records/jnt.ankle.yaml`, `jnt.toe.yaml`, `lc.walk-1p4.yaml`,
`lc.walk-1p6.yaml`, `lc.stand-static.yaml`; `sim/models/freyja.xml` (the ankle's axes, ranges and the foot box).

## Out of scope

The knee and hip concepts; selecting or sizing the ankle actuator; the ankle's drive file and map as tracked artifacts; the shank and
foot structures; the toe; any change to the model, the sheet, the gait pipeline, a check or a tolerance; a controller; running the gait
pipeline. Ideas he spots go in `ideas.md`.
