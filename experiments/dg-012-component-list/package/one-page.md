# dg-012 on one page: what has to go in each body segment

**Asked.** Every component each segment must hold, with real sizes; a shortlist of what could drive each joint; first sizes for bones and
frames; and which of Joe's open answers would remove the most uncertainty. Nothing was placed.

**Answer.**
The list now has 375 parts and 42 drive options, each option with its motor, drive train, driver board, mount and bearings.
About 4 parts in 10 have a size from a real source (43 % by the script, 40 % by the referee's stricter count); the rest are estimates,
so this is a much better guess, not a finished list.
On load, 31 of 42 drive options work at a 48 V bus, but only 3 of those are also known to fit, 10 are known not to fit, and the knee,
the upper-arm twist and the elbow have no option that both carries the load and fits.

![State of the list by segment](figures/build_body_state.png)

![Every drive option against its limit](figures/build_margins.png)

**Decisions (at most three), each with a recommendation.**
1. **Is the neck rigid in v1?** Recommend rigid. It takes three motors, their cables and boards (0.82 l) out of the chest, and the neck has
   no load figure and no drive concept to size against.
2. **Fix the bus voltage window before choosing any drive** (the record the repo calls 0028: lowest and highest voltage, 12 or 13 cells in
   series). Recommend yes, first. A full 13-cell pack is above the board limit in 14 of 42 options, and several options that work
   at 48 V stop working at 43 V, both hip axes among them.
3. **Spine bends: a motor with a gear on the shaft, or a motor with a cable stage?** Recommend carrying both in Harmonia and not choosing
   yet. Gear on both shafts is the smaller set (2.68 l, 7.41 kg against 3.16 to 3.91 l, 6.62 to 8.58 kg for cable on both, so the form
   is worth 0.47 to 1.23 l) and avoids 118 to 212 mm cable wheels. But the gear option fails at 43 V (1.59 times its limit), sits at
   1.01 to 1.15 on the strict reading of the heat rule, has a motor that can deliver 2.8 times the gear's repeated-peak rating
   (unchecked), and has no seller or price. Decision 2 settles the first of those.

The shoulder concept is worth the most room in the chest (1.67 l), but no answer helps yet: the upper arm cannot hold a twist drive and
an elbow drive in line (the shortest pair that carries the load is 77 mm too long).

**How solid.** A referee model reran every script and tried to break each claim in three rounds. Her last table (22 claims upheld,
4 weakened, 1 refuted) is in `../report.md`; the corrections she asked for in round 3 are made in this page and the report but were not
refereed again. Every maker number was read through a summarising fetch. The earlier hip, knee, ankle and spine-drive studies this
builds on are not reviewed or accepted.
