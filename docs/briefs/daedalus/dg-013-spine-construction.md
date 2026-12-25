---
id: dg-013-spine-construction
title: Fix the spine's known construction problems, starting with the cable bosses
placement: cloud
daedalus_model: fable
athena_model: sonnet
budget:
  p1_minutes: 45
  p2p3_minutes: 240
  usage_share: 0.08
  rounds: 3
---

# dg-013-spine-construction

Memo 144. A construction review of the current column. The concept stays as it is.

## Objective
Collect every known problem with how the spine is built, from before the CAD and from the CAD session, and find a fix for each that Joe can make, or show that none exists. Joe's lead concern (2026-12-22): the bosses that hold the bend cables stand outside the vertebrae. Too far out, they meet the skin of her back, and anything past the 10 mm allowance around the vertebrae takes room from Harmonia. He also worries that the smaller upper vertebrae make this worse.

## Known problems, to verify first
1. **Bosses too far out.** Up to 17.9 mm outside the bone (front, L2) against 10 mm; over at the front of every vertebra T9 to S1, at the sides T9 to L5, and at the back from T12 down.
2. **Upper vertebrae.** The cables are not at one distance: the back lever falls from 48.8 mm at L4/5 to 33.55 mm at T9/10. There the back bushes already cut into the canal (-1.17 mm), so they cannot simply move inward. Show each level's boss reach in mm and relative to its own vertebra's size.
3. **Skin.** Measure from each boss, bush and cable to the skin of the back, upright and at the bend and twist limits. This has not been checked boss by boss.
4. **Stiffness trade.** Moving a cable inward cuts stiffness with the square of the lever. Give the trade per level, not one number.
5. **Other fit failures.** Stop pads overlap back bosses at 8 of 9 levels; tube mouths lack room for the 50 mm cable bend radius (five tube mouths; back mouths at L4/5 kink 13.4 and 13.8 degrees).
6. **From the CAD log.** The vertebra's internal load path has never been checked: the plate and tube stack opens near 23 N m unclamped and about 50 N m with four M3 screws, against 121 to 214 N m lumbar design moments. Screws barely fit on L4 and will be worse higher up. Plate fastening with pivots on both faces is open. Mouth bushes load the printed plastic to 94 % of an assumed creep limit.
7. **From the drive study (memo 137, unreviewed).** Side cables reach the pelvis shaft at a bad angle, the shaft bearings are too small, and cable life may be about a year. Report where a boss fix helps or hurts these; do not redesign the drive.

Read `/mnt/project-files/spine-design/pivot-bench/cad-thread-log.md` in full and add anything missing from this list.

## What to try for the bosses
At least: smaller bushes or thinner cable; more, thinner cables; bosses inside the bone outline or in the processes; a different front-to-back ratio; metal inserts in place of printed walls; and different layouts for upper and lower levels. Daedalus adds its own.

## Scorer
Daedalus proposes one in P1. It must cover, for every level T9 to S1: reach outside the bone, gap to the skin over the full motion, canal clearance, stiffness kept, cable bend and life, strength of the vertebra's load path, and whether Joe can make and service it.

## Promising
One boss and cable layout, allowed to differ by level, that stays within 10 mm of the bone, clears the skin at every pose, keeps the canal clear, and carries record 0049's loads with its factors.

## Disproven
No layout meets that at some level. Give the smallest allowance that would work, level by level, and what it costs Harmonia in litres.

## Frozen
`docs/agents/frozen.md`; records 0049, 0050 and 0056; the rigid T1 to T8 block, one twist joint at T8/9, nine pivots below it, no springs in the first prototype; the outside body shape. In-house manufacture. The L4/5 pivot bench Joe is building: say plainly if a finding changes any part of it, because he is about to buy material.

## Out of scope
A new column concept, springs, the twist joint, the drive's motors, CAD models, edits to accepted records or Harmonia's files.

## Inputs
`experiments/dg-007-spine-column-r3/` (spec sections 5, 7 and 17), memos 124, 130 to 130d and 133 to 133b, `data/spine_bench/`, `data/skeleton/`, branch `claude/project-thread-he1d85` (memo 137), project memory `spine-round3-result.md`, `spine-pivot-bench.md` and `spine-drive-interface.md`.

## Finish
One page for Joe on the review shelf: a side and back view of the column showing each boss against the bone, the 10 mm line and the skin, then a table of problem, fix and confidence, and at most three decisions.

## Running it
Follow `docs/agents/daedalus.md` and `/mnt/project-files/holiday-window/00-overnight-rules.md`. Joe's standing rule of 2026-12-09 applies: answer J1 yourself and record the reasoning; no card to Joe mid-run; he reviews only the final product. Copy this ticket verbatim to `docs/briefs/daedalus/` on your branch and commit it first. Use scripts, not hand estimates; check fit on the real outline early; vendor any code from another goal's directory before Athena's first round; mark anything read only through a fetch summary as `fetch-summary`.
