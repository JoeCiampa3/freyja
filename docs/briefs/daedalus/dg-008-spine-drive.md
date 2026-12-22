---
id: dg-008-spine-drive
title: How each spine axis gets its drive, and how far away its motor may sit
placement: cloud
daedalus_model: fable
athena_model: sonnet
budget:
  p1_minutes: 45
  p2p3_minutes: 240
  usage_share: 0.10
  rounds: 3
---

# dg-008-spine-drive

Memo 137. Roadmap node `rm.v1-spine-drive-interface`.

## Objective
Joe's lead (2026-12-18): each spine axis ends in a drive shaft with its cables pre-tensioned on it, so a motor only couples to that shaft and can sit anywhere. Test that idea and turn it into an interface: for bend forward and back, bend sideways, and twist, the shaft size, torque, travel, speed, mount, and how far and by what route a motor may sit from the column. It feeds three things: Harmonia, which can then treat spine motors as free to place at a known cable cost; the driven multi-level mockup that follows the single-pivot bench; and the spine concept record 0017.
The product is a draft `decisions/0057-spine-drive-interface.md`, status `proposed`, kept in the package, plus a drawing of each axis's drive.

## Scorer
Daedalus proposes one in P1. It must cover: lost motion at a load reversal, losses, cable life at walking cycles, room next to the column (chest contents included), parts Joe can make or buy singly, service, and what a fall does to it.

## Promising
Every axis carries its record 0049 loads at the 1.5 factor on bends and the 1.4 m/s walk of record 0050, with no lost motion at reversal, and a stated maximum motor distance that is more than zero.

## Disproven
An axis where no route passes at any distance. Then say what the motor must do instead, by how much the route misses, and which lever would rescue it.

## Frozen
`docs/agents/frozen.md`; adr-0056; Joe's V1 spine: rigid T1 to T8 block, one twist joint at T8/9 with two 6905 bearings on a 25 x 16 shaft, nine lumbar and lower thoracic pivots below, no springs in the first prototype, motion locked in gait. No outsourced custom parts. Actuator selection and placement stay Harmonia's.

## Negotiable
Shaft size and place, pulley or drum type, cable count, tensioning method, sheath or pulley routing, whether twist uses a cable at all.

## Inputs
`experiments/dg-007-spine-column-r3/` (spec, claims, C-numbers), records 0049, 0050 and 0035; adr-0056 on branch `claude/spine-pivot-cad` (not on main); `sim/benchmarks/spine_articulation.json` and `spine_gait_signed.json`, memos 94 and 94b (cable losses), memos 115, 124 and 130 to 130d, `bodyplan/`, and project memory `spine-round3-result.md`. Twist needs about 29.3 N m at the joint (memo 124): recompute it.

## Out of scope
Sharing springs, a new column design, choosing motors, CAD, and any change to Harmonia files.

## Running it
Follow `docs/agents/daedalus.md` and `/mnt/project-files/holiday-window/00-overnight-rules.md`. Joe's standing rule of 2026-12-09 applies: answer J1 yourself and record the reasoning; no card to Joe mid-run; he reviews only the final product. Copy this ticket verbatim to `docs/briefs/daedalus/` on your branch and commit it first. Lessons from earlier runs: use scripts, not hand estimates; check physical fit on the real outline early; vendor any code from another goal's directory before Athena's first round; mark anything read only through a fetch summary as `fetch-summary`; maker sites are often blocked in the cloud, so use `data/maker-extracts/`, `data/literature-extracts/` and `catalog/` first.
