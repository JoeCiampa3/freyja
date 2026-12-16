# dg-007-spine-column-r3: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-007-spine-column-r3.md` (sha256 2d818dae398b). Branch `claude/project-thread-yfpwpx`, base main at
9848887 (PRs 130 and 132 merged). Literature: `inputs/literature/`, copied from `origin/claude/spine-r3-literature` at c08bce3.

Every number below comes from `package/scripts/p1_explore.py` (output `package/data/p1_explore.json`), which reads round 2's pinned
`leadcheck.json`, `levels.json` and `targets.json`. No hand estimates. The script's spring stiffness per level is round 2's ring target
(every level reaches its range at the same 1200 N of tendon tension, C12/C13 of dg-006); P2 treats that tension as a swept parameter.

## What P1 found

| Level | Lever behind the pivot, mm | Spinous spring: rate N/mm, travel forward / back mm, force at full forward N | Side spring each: rate N/mm, travel mm, force N | Gap between spinous processes, mm |
|---|---|---|---|---|
| T9/10 | 41.6 | 648, 1.4 / 1.0, 932 | 553, 0.8, 445 | 10.0 |
| T10/11 | 33.6 | 914, 1.3 / 0.8, 1157 | 862, 0.7, 593 | 9.1 |
| T11/12 | 32.8 | 937, 1.3 / 0.9, 1224 | 1024, 0.7, 736 | 12.3 |
| T12/L1 | 31.7 | 1031, 1.4 / 0.9, 1438 | 1199, 0.7, 792 | 14.3 |
| L1/2 | 50.0 | 193, 5.3 / 3.3, 1026 | 211, 2.4, 499 | 3.4 |
| L2/3 | 35.0 | 295, 5.4 / 1.6, 1594 | 162, 3.0, 483 | 5.4 |
| L3/4 | 43.3 | 153, 8.5 / 0.7, 1298 | 139, 3.4, 470 | 4.8 |
| L4/5 | 42.8 | 144, 9.5 / 1.5, 1368 | 156, 3.0, 470 | 4.8 |
| L5/S1 | 45.8 | 165, 7.4 / 4.1, 1216 | 169, 2.3, 392 | 3.6 |

- The ticket's scale figures hold in order of magnitude: junction 650 to 1030 N/mm over 1.3 to 1.4 mm, lumbar 144 to 295 N/mm over 5 to
  10 mm. The forces do not look small: 0.9 to 1.6 kN per spinous spring at full forward bend. That is as large as a tendon preload, and
  it lands on the pivot as squeeze (a spring behind the pivot that resists forward bend pulls the two vertebrae together).
- The lumbar spinous gaps are 3.4 to 5.4 mm. A spring with 9.5 mm of travel does not go between the processes as fitted. It has to sit
  beside or behind them, or the printed processes are reshaped. That is the fit question for P2, on the real outline and the skin.
- A spring at the front rim (13 to 18 mm of lever) needs 760 to 4850 N/mm and 2.5 to 3.4 kN at full bend.
- A continuous sliding strip behind the column (a leaf, like the supraspinous ligament) is plausible at the junction: spring steel 20 mm
  wide and 4.4 to 4.7 mm thick, 0.3 % strain. In the lumbar a single strip strains 0.6 to 0.9 % in steel (too much) and 1.0 to 1.6 % in
  glass laminate (too much). Stacked thin strips halve that; scripted in P2.
- **A bug to avoid, found here.** Extrapolating round 2's two-joint moment line above the thoracolumbar joint gives a side moment that
  grows with height (130 N m at T7/8 against 77 at T12/L1). That is wrong for a static hold: there is less mass above, not more. P2
  computes the moment at the twist joint from the model's masses above that level, case by case. With the ticket's upper bound
  (101 N m forward, 65 side, factor 1.5) two bearings 60 mm apart see about 3.0 kN radial each; 45 mm apart, 4.0 kN.

## Approaches

### A1. Spinous and transverse coil-spring cartridges, stock springs (the ticket's lead)

One two-way preloaded cartridge between neighbouring spinous processes per level and one each side between transverse processes. Die
springs in the lumbar, disc-spring stacks or short heavy die springs at the junction. Rates from the share target, with the common
full-range tension swept from 300 to 1600 N.

- Expected scorer behaviour: unloaded share error within 25 % at every level (rates are chosen for it; stock rates are discrete, so not
  zero). Loaded redistribution falls as the springs stiffen, and the tendon force and squeeze rise in step. G4 is the risk in the lumbar.
- Kill: no stock spring set fits inside the outline and skin at the stiffness that beats 5.4 deg / 16 mm, or the squeeze it adds breaks
  the pivot or cable gates.
- Cost: one Opus agent for the solver and sizing, one for catalogue parts and fit. About 90 minutes.

### A2. A sliding leaf strip behind the column (alone, or junction only with A1 in the lumbar)

A spring-steel or laminate strip running down the spinous row, clamped at one level and sliding in guides at the others. It bends with
the column, so it shares the bend as a smooth curve by construction, with no travel stops and no cartridge at the junction where the
travel is 1.3 mm and a coil is awkward.

- Expected: best m2 (no kinks). Strain decides it: passes at the junction, needs stacked strips in the lumbar.
- Kill: strain above the sourced fatigue limit at walking amplitude, or the strip stands proud of the skin line.
- Cost: inside the A1 solver job.

### A3. Modifiers on A1 or A2 that attack the loaded shape directly

- **Progressive springs** (rate rises towards the end of travel): the level that takes too much under load stiffens. Scored on the same holds.
- **Lever layout matched to the load.** With one cable pair, a load whose moment at each level is proportional to that level's cable lever
  is carried with no change of shape. The levers are negotiable in the ticket. P2 computes the lever profile that minimises the
  redistribution over record 0049's holds within the outline, keeping front/back 0.57 or saying why not.
- Kill: gain under 1 deg on the worst hold.
- Cost: inside the A1 solver job.

### B1. Twist: hollow shaft and two stock deep-groove bearings in the block (Joe's lead)

Axis derived first from the extracts (White and Panjabi Fig. 2-20, Widmer / Xia 2010) and the fitted skeleton, with its uncertainty.
Loads from the model's masses above each candidate level, not the extrapolation. Bearings sized from the loads, then shaft, bearings and
housing placed in the skeleton and the body mesh at T7/8, T8/9 and T9/10, with clearances and views.

- Expected: passes G5 with 68- or 69-series bearings at 45 to 75 mm spacing if the block has the length; G4 hinges on the bearing outer
  ring against Joe's visibility test and the cage zones.
- Kill: no stock pair has the static rating at the spacing that fits, at any of the three levels.
- Cost: one Opus agent, about 120 minutes (geometry and images).

### B2. Twist: thin-section four-point ring (the alternative)

Scored on the same axis and loads, for the comparison and the fallback. No crossed rollers.

### C. Detail of the lead column, D. the range table, E. the test plan

Not approaches; they are the ticket's parts C, D and E. D runs first because A1's share targets and the page's human overlay read it.

## Pruned in P1

| Idea | The number that killed it |
|---|---|
| Springs at the front rim of the body | 760 to 4850 N/mm and 2.5 to 3.4 kN per level at full forward bend, 2.3 to 2.7 times the posterior spring's force, with 13 to 18 mm of lever (`p1_explore.json`) |
| Urethane ring beside the pivot | round 2 C39: -0.2 to 0.1 mm of room at the junction. Frozen out by the ticket |
| Single unstacked leaf strip in the lumbar | 0.6 to 0.9 % strain in steel, 1.0 to 1.6 % in glass laminate at full forward bend |
| A second cable pair anchored mid-column (two driven segments) | not scored: it adds actuators, which are Harmonia's (ticket, Frozen). Recorded in `ideas.md` |
| Crowns, discs, bought spherical bearings, U-joint shaft | ruled out in round 2; the ticket does not reopen them |

## Joe

Answered by Daedalus under Joe's standing rule of 2026-12-09 (no card mid-run; Joe reviews the final product).

- A1: approve, first. It is the ticket's lead and the main job.
- A2: approve as a comparison inside A1's solver job. Reason: it is the only idea here that removes the cartridge from the junction, where
  the travel is 1.3 mm and the force 0.9 to 1.4 kN.
- A3: approve both modifiers. Reason: the 5.4 deg redistribution comes from the load, not from the unloaded share, so stiffer springs
  alone buy it down only by raising every tendon force. The lever match attacks the cause.
- B1: approve, at all three levels. B2: approve as the scored alternative.
- Order: D (range table) and the carry-over first, then A1 with A2/A3, B1/B2 and C in parallel, the slider page after A1, E last.
- Risk I am accepting: A3's lever change touches round 2's 0.57 front/back ratio, which is what gave zero dead band. Any lever profile
  that breaks the matched ratio is excluded, not traded.
