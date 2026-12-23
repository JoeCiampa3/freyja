---
id: dg-015-hips-spine-base
title: Design the hips and the base of the spine as one mechanism
placement: cloud
daedalus_model: fable
athena_model: sonnet
budget:
  p1_minutes: 45
  p2p3_minutes: 240
  usage_share: 0.08
  rounds: 3
---

# dg-015-hips-spine-base

Memo 151. Written by the coordinator, who chose this goal under Joe's free-choice permission of 2026-12-23 07:49Z. Joe has not yet answered memo 148's five decisions; this goal is its recommendation 1, and the result is a proposal only.

## Objective
Find one concept for the pelvis region in which the hip drives (two motors and their transmission at each hip) and the two spine bend drives fit together and still carry their loads, or show why none exists and name the smallest change that would make one exist. The thigh's row (second hip motor, rotation wheel, rotation motor, knee motor and screw) belongs to the same problem.

## Known state, to verify first (memo 148)
- The spine's front-back shaft with a 176 mm pulley (4:1) misses by 15 mm alone, and the hip motors by 10 mm alone, because a 53 mm ball is kept free round each hip joint for a 100 mm wheel. Without the balls the hip motors have 6 mm to spare.
- The thigh misses by 20.5 mm, and no single part is the cause.
- By volume alone the pelvis needs at least 102 % of its room.
- Those numbers use memo 143's part sizes, which are mostly estimates, and memo 148's rules for mounts, tool room and reach.

## What to try, at least
Smaller hip wheels, or wheels that only need the arc they sweep; different hip axis arrangements and motor positions (record 0010 as proposed is one candidate, not a constraint); sector pulleys and smaller drums on the spine shafts; front-back spine motor in the belly on a frame fixed to the pelvis, side bend flat on the pelvis's back wall; screws or linkages in place of cable stages; the thigh parts moved off the bone's line; motor housings used as structure. Daedalus adds its own.

## Scorer
Daedalus proposes one in P1. It must cover, for each concept: fit on the real outline with mounts and tool room, over the full hip and spine motion; torque and speed against the current load records with their factors; cable bend and life where there are cables; bearing loads; and whether Joe can make, assemble and service it.

## Promising
One concept that fits on the real outline over the full motion and carries the loads on published motor ratings. State separately what it leaves unsolved.

## Disproven
No concept meets that. Give the best few, how far each misses, and the smallest change to a part, a load or a spec that would close it, in the order Joe would mind least.

## Frozen
`docs/agents/frozen.md`; accepted records; the outside body shape; the joint centres; Joe's settled cable positions (memo 144's 12 mm option with drive pulleys kept large, memo 147), unless a finding shows they cannot stand, which is then reported and not changed. In-house manufacture.

## Out of scope
Whole-body placement searches (Joe has them on hold): fit checks inside this region only. The chest, the shoulders, the ankle, detailed CAD, and edits to records or Harmonia's files. No purchase, no metal, no use of Joe's computers.

## Money
Joe's budget is tight. Do not rest a concept on buying a motor to wear out. Prefer motors that serve several joints.

## Load caution
The walking controller's hip peak (224 N m at 1.4 m/s) comes from a flat-footed landing that is being fixed. Do not size from it.

## Inputs
Branch `claude/project-thread-3vdfsb` (PR 174, not merged when this was written: memo 148, `bodyplan/`, `data/skeleton/pelvis_bone.json`); memos 101, 102, 137, 143, 144, 147 and their branches; project memory `harmonia-mounted-parts.md`, `hip-architecture.md`, `knee.md`, `spine-drive-interface.md`, `component-list.md`, `spine-motor-repeated-peak.md`, `spine-loads.md`.

## Finish
One page for Joe on the review shelf: a front and side picture of the best concept inside the skin, three plain sentences, and at most three decisions, each with a recommendation.

## Running it
Follow `docs/agents/daedalus.md` and `/mnt/project-files/holiday-window/00-overnight-rules.md`. Joe's standing rule of 2026-12-09 applies: answer J1 yourself and record the reasoning; no card to Joe mid-run. Copy this ticket verbatim to `docs/briefs/daedalus/` on your branch and commit it first. Check fit on the real outline early, look at a picture before running the rest, use scripts and not hand estimates, vendor any code from another goal's directory before Athena's first round, and mark anything read only through a fetch summary as `fetch-summary`.
