---
id: dg-002-knee
title: Knee actuation concept and knee design load case
placement: cloud
daedalus_model: fable
athena_model: sonnet         # never Daedalus's model; Joe's model plan of 2026-12-08 (Daedalus Fable, Athena Sonnet)
budget:
  p1_minutes: 60
  p2p3_minutes: 300
  usage_share: 0.15
  rounds: 4
---

# dg-002-knee: knee actuation concept and knee design load case

Written by Daedalus from `docs/briefs/daedalus/TEMPLATE.md` at the coordinator's dispatch of 2026-12-09, under Joe's standing rule of the
same day: Daedalus runs on his own, answers the J gates himself with the reasoning recorded, and Joe reviews only the final product
(proposed decision records and one memo) before anything enters the project. The gate text below is never restated, loosened or swapped
for an easier problem (`docs/agents/daedalus.md`).

## Objective

Two open roadmap decisions, answered together because each fixes the other's inputs.

1. **The knee design load case** (`rm.v1-knee-load-basis`, the record `decisions/0003-knee-load-basis.md`): which demand the knee is
   designed to, per adr-0009 D1. For level walking at the sizing speeds (1.4 and 1.6 m/s): the basis (method A_filtered or the
   dataset-direct row) and the statistic. For the cases the envelope does not hold (stair ascent and descent, sit-to-stand, standing):
   a cited source and a number scaled to Freyja (170 cm, 65 kg), or the statement that none exists. For each case its recurrence class,
   whether its duration is bounded and its share of powered time (adr-0009 D1, D5). For the fall case `lc.fall-knee-forward` (260 J,
   adr-0037 D3): what it loads and through what path.
2. **The knee actuation concept** (`rm.v1-knee-concept-adr`, the record `decisions/0014-knee-actuation-concept.md`): where the actuator
   sits (thigh, shank, on the knee axis, or remote), what transmits its torque to the knee (direct, gear or belt, linkage, screw and
   lever, cable), and, because this record owns the knee fall zone (adr-0044 D2, D3), the zone's mechanism, its cap from the 10, 20,
   40 kN series and the stroke home with the geometry that shows it holds the reserved stroke.

The product is two proposed decision records and one memo. Nothing is selected or sized: the actuator selection (`decisions/0015`),
the knee's drive file and map, and the thigh and shank structures come after.

## Scorer

Daedalus proposes one in P1, and under Joe's standing rule approves it himself at J1 with the reasoning recorded in `proposal.md`.
Whatever the scorer is, it judges a concept on at least these four things, each with a number:

- **Fit.** The concept's hardware inside the inner envelope at t = 5 mm, by `tools/envelope/oracle` on the thigh and shank caches,
  over the knee range the concept claims.
- **Demand.** The rows of adr-0009 D4 that can close at concept level (envelope, recurring peak, tail, thermal), with adr-0009's
  factors for a balance joint and its defaults for a silent datasheet (adr-0009 D6, adr-0046), on the knee demand the load-basis part
  recommends, through the transmission as adr-0035 maps it.
- **Fall.** A stroke home for 260 J at a cap in the series, with the geometry (adr-0044 D2), and the load path's order under
  adr-0037 D5.
- **Cost.** Mass and where it sits along the leg, the number of non-catalog parts, and the price where the catalog gives one.

## Promising

A concept is promising when all of these hold:

1. every solid it places has a skin margin of at least 5 mm in the oracle (feasible, no slab overrun) over the knee range it claims,
   and that range covers at least the walking range of the load basis;
2. every adr-0009 D4 row that can close at concept level has utilization u <= 1 for the level-walking case on the recommended basis,
   with at least one actuator or motor that is in `catalog/actuators/`;
3. it names a knee fall stroke home whose room, measured in the envelope, holds s_res at a cap in the 10, 20, 40 kN series.

The load-basis part is promising when every case it names has either a cited source with the number scaled to Freyja or an explicit
"no source", and the walking basis is chosen by a check that can tell the two candidate rows apart, not by preference.

## Disproven

A concept is disproven when any of these holds:

1. no placement tried fits: the best skin margin found is below 5 mm by more than one voxel (2 mm);
2. a closable adr-0009 D4 row has u > 1 for the level-walking case with every candidate in `catalog/actuators/` that fits, on both
   candidate bases (A_filtered and dataset-direct), so no choice of basis rescues it;
3. it crosses a frozen item.

A basis is disproven when an independent source contradicts it by more than the spread between the two candidate rows.

## Frozen

`docs/agents/frozen.md`. For this goal also:

- the shell thickness t = 5 mm (adr-0007 D4's default);
- adr-0009's factors, classes and silent-datasheet defaults, and adr-0046's rule, as written: the knee is a balance joint;
- adr-0035's formulation: a transmission is a chain of admitted element types, ratio and efficiency per sample;
- the knee zone's design energy of 260 J and the cap series 10, 20, 40 kN (adr-0037 D2, D3; adr-0044 D2): a different drop height may
  be reported as a sensitivity and costed, never used to pass a concept;
- the committed gait extract (`sim/benchmarks/gait_extract.json`) and the committed diagnostics of memos 11 and 12 as the walking
  data. No gait run is made in the cloud: the raw dataset is not there.

## Negotiable

- **The hip.** The hip architecture is not decided (`rm.v1-hip-architecture-adr`, a sibling goal). Daedalus states the thigh volume he
  assumes the hip keeps and reports each concept's result with and without it. Costed as the margin each concept loses.
- **Full range.** A concept may cover less than the model's knee range (-1.6 to 141.9 degrees) if it covers the walking, stair and
  sit-to-stand ranges. Costed as the degrees given up and what posture they remove.
- **Catalog scope.** A concept may use an element with no catalog entry (a ballscrew, a belt, a linkage bearing). Costed as one
  `source needed` per element, with the vendor figure it was screened on cited.
- **The knee drop height** behind 260 J (0.40 m, [design]). Reported as a sensitivity at 0.55 m (about 360 J, adr-0037 Consequences).

## Inputs

`decisions/0009-actuator-sizing-method.md`, `0035-actuator-map-method.md`, `0046-repeated-peak-gearless-elements.md`,
`0036-fall-intent.md`, `0037-fall-design-basis.md`, `0044-fall-zone-caps.md`, `0019-structural-method.md`, `0008-elbow-load-basis.md`
(the form of a load-basis record), `0025-shoulder-actuation-concept.md` (the form of a concept record), `0007-envelope-extraction.md`;
`sim/runs/ENVELOPE.md`, `sim/benchmarks/gait_extract.json`, `docs/memos/memo11-stage2d-diagnosis.md` (T5, the knee's moment, angle and
speed tables), `docs/memos/memo12-stage2-close.md` (the knee's tails and the basis question), `docs/memos/memo59-fall-room-t1.md` and
`data/falls/room.json` (the knee's room); `data/envelope/thigh_R*.{yaml,csv}`, `shank_R*.{yaml,csv}` and the cache
(`fy envelope cache pull`); `docs/schemas/envelope-oracle.md`; `tools/drives/` (the element types, `ballscrew_lever` among them);
`catalog/actuators/` (the AKH70 family and the frameless kits); `roadmap/nodes/rm.v1-knee-*.md`; `thread/records/jnt.knee.yaml`,
`lc.fall-knee-forward.yaml`, `lc.walk-1p4.yaml`, `lc.walk-1p6.yaml`.

## Out of scope

The hip architecture and the ankle concept; selecting or sizing the knee actuator; the knee's drive file and map as tracked
artifacts; the thigh and shank structures; any change to the model, the sheet, the gait pipeline, a check or a tolerance; a controller;
running the gait pipeline. Ideas he spots go in `ideas.md`.
