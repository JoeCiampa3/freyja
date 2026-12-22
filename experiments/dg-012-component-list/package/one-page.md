# dg-012 on one page: what has to go in each body segment

**Asked.** Every component each segment must hold, with real sizes; a shortlist of what could drive each joint; first sizes for bones and
frames; and which of Joe's open answers would remove the most uncertainty. Nothing was placed.

**Answer.**
The list now has 375 parts and 42 drive options, each option with its motor, drive train, driver board, mount and bearings.
Fewer than half of the parts (43 %) have a size from a real source; the rest are still estimates, so the list is a much better guess, not a finished one.
On load, 31 of 42 drive options work at a 48 V bus, but only three have ever been checked for room, and the knee, the upper-arm twist and the elbow have no option that both carries the load and fits.

![State of the list by segment](figures/build_body_state.png)

![Every drive option against its limit](figures/build_margins.png)

**Decisions (at most three), each with a recommendation.**
1. **Is the neck rigid in v1?** Recommend rigid. It takes three motors, their cables and boards (0.82 l) out of the chest, and the neck has
   no load figure and no drive concept to size against.
2. **Fix the bus voltage window before choosing any drive** (the record the repo calls 0028: lowest and highest voltage, 12 or 13 cells in
   series). Recommend yes, first. A full 13-cell pack is above the limit of the boards in 14 of 42 options, and several options that work
   at 48 V stop working at 43 V, both hip axes among them.
3. **Spine bends: motor with a gear on the shaft, or a motor with a cable stage?** Recommend the gear on the shaft as Harmonia's lead, on
   condition that a seller and a price for the gear are found. It is worth 1.23 l in the pelvis and avoids 118 to 212 mm cable wheels.

The shoulder concept is worth the most room in the chest (1.67 l), but no answer helps yet: the upper arm cannot hold a twist drive and
an elbow drive in line (the shortest pair that carries the load is 77 mm too long).

**How solid.** A referee model reran every script and tried to break each claim over three rounds; her last table is in `report.md`.
Every maker number was read through a summarising fetch. The earlier hip, knee, ankle and spine-drive studies this builds on are not
reviewed or accepted.
