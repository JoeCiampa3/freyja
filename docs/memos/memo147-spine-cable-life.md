# Memo 147: spine cable life, current and moved-in cable positions

STATE: base e6f0b06b0319 | brief architecture sha256:1b95d98f2eda, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests not run | dirty yes (cloud; `fy state --no-run --no-build`. Targeted tests only, per the overnight rules: the goal's 25 tests pass.)

Asked by Joe through the coordinator on 2026-12-23: can the spine cables move closer to the pivot, as memo 144 recommends, and still last
long enough? If not, what would make them last? This is a study on top of memo 137 (dg-008). No referee round was asked for and none was run.

## Decision summary

**What it means for Freyja.** Cable life is not a reason to hold memo 144's move. The cables do not last long enough where they are now,
and they do not last long enough moved in. The gap to the 10-year target is a factor of 10 to 100 in both positions, and the move changes
it by 12 to 23 per cent on the cable that wears out first. That cable is the side one, which memo 144 barely moves. The move does hurt the
front cables if the drive pulleys shrink with it, so the pulleys should stay at today's size. What sets cable life is how hard the cables
pull (25 to 37 per cent of their breaking load in an everyday bend), not where they sit. Every life number here is a calculated estimate.
No published test covers this cable at these loads, so the bench has to count it.

![Estimated bends before each cable wears out](../../experiments/dg-008-spine-drive/memo147/figures/cable_life.png)

**The numbers that matter** (current position, then moved in with the pulleys kept large).

| What | Now | Moved in | Reference |
|---|---|---|---|
| Side cable life, bends (estimate) | 6,900 to 19,000 | 6,000 to 16,000 | target 730,000 (200 bends a day for 10 years, my placeholder from memo 137) |
| Front cable life, bends (estimate) | 32,000 to 58,000 | 20,000 to 33,000 (12,000 to 20,000 if the pulleys shrink) | same target |
| Back cable life, bends (estimate) | 26,000 to 67,000 | 22,000 to 56,000 | same target |
| Side cable pull in an everyday bend | 2841 N, 34 % of break | 3076 N, 37 % | published advice for long life: at most 7 % of break |
| Forward-back drive torque, rated | 253 N m | 294 N m (257 if the pulleys shrink) | memo 137: 253 |
| Shaft bearing factor, cables alone | 1.42 / 1.30 | 1.28 / 1.24 | bar 1.5; both already failed in memo 137 |

**Decisions for Joe.**
1. Memo 144's move (cable bosses to 12 mm, cables closer in). Recommended: yes, with the drive pulleys kept at 45.4 mm back and 22.2 mm
   front instead of shrinking to 39.6 and 19.4. It costs 16 per cent more drive torque and about 10 per cent on margins that already fail.
2. Treat the cables as a part that gets replaced, and count bends on the bench. Recommended: yes. Add to bench phase C one side cable at
   3 kN on a 33 mm pulley, bent until the first broken wire. That one number replaces every estimate in this memo.
3. Carry two life-extension variants to that bench test: a nylon-jacketed cable, and two thinner cables in place of one. Recommended: yes,
   as test variants only. No design change now.

**What would change the conclusion.** A bench count more than 10 times the estimate would make the cables a long-life part and the move
free. Preloads for the moved-in layout that differ from round 3's (memo 144 states none) would shift the front numbers. A drive pulley
that cannot stay large (no room to lead the cable onto it) would make the move cost the front cables 60 per cent of their life.

## Findings

### F1. Neither position lasts; the move is a small change on a large shortfall

Three options were solved with memo 137's own solver and life formula (`memo147/scripts/cable_life.py`, data in
`memo147/data/cable_life.json`):

- `current`: round 3 levers, front lever 0.57 of the back, pulleys 45.4 / 25.9 / 33.4 mm (back / front / side). Reproduces memo 137.
- `moved_in_follow`: memo 144's 12 mm pick, ratio 0.49, pulleys shrunk to the new L5/S1 levers, 39.65 / 19.43 / 31.6 mm.
- `moved_in_large_pair`: the same column, pulleys kept at 45.4 / 22.25 / 33.35 mm.

Life on the pulley at the everyday bend (brisk bend, arms hanging), in bends, low to high across the two constant sets:

| Cable | Pull now | Now | Moved in, shrunk | Moved in, large | Limit from bends along the column |
|---|---|---|---|---|---|
| Back | 2097 N | 25,800 to 66,500 | 15,400 to 39,900 | 21,500 to 56,000 | at least 27,300 |
| Front | 741 N | 31,900 to 58,300 | 12,500 to 20,000 | 19,500 to 33,300 | at least 288,000 |
| Side | 2841 N | 6,940 to 18,600 | 5,350 to 14,600 | 6,040 to 16,400 | at least 14,900 |

At 200 bends a day the side cable lasts 1.1 to 3.1 months now, 1.0 to 2.7 months moved in with large pulleys, and 0.9 to 2.4 months with
shrunk ones. The side cable sets the replacement interval in every option.

Rare heavy cases are shorter still. The front cable under a backward bend with payload: 7,550 to 18,000 now, 4,000 to 9,900 moved in
large, 2,850 to 7,000 moved in shrunk.

### F2. The front cable pulls 18 per cent harder, not a third, except at worst-case friction

The coordinator's note scaled memo 137 and got "about a third harder". Re-solved: the front cable's worst pull goes from 1858 N to 2191 N
(+18 %) at expected pivot friction, and from 1895 N to 2505 N (+32 %) at the worst-case friction bound. The back cable goes from 2097 N
to 2297 N in the everyday bend (+10 %) and the side cable from 2841 N to 3076 N (+8 %). The front cable's bent length on its pulley over a
full forward bend falls from 6.3 to 4.8 cable diameters, which is the "4.9 instead of 6.5" in the note.

### F3. The bends along the column do not limit life, but they cap what a bigger pulley can buy

Each cable is pulled round a 50 mm radius (25 cable diameters) at every vertebra's mouth. The angle that changes during a bend is at most
14.7 degrees now and 11.6 degrees moved in, so 2 to 3 cable diameters of cable bend and straighten at each mouth. Scored as if they were
full pulley bends, which overstates the damage, the mouths still allow more bends than the pulley in every case. They are close behind
on the back cable (27,300 against 21,500) and the side cable (14,900 against 6,040). So a much larger pulley, or a chain over the pulley,
would move the weak point into the column and gain at most 1.3 times on the back cable and 2.5 times on the side.

### F4. Life is set by cable pull, and the pull is 3 to 5 times too high for a long-life steel cable

For 730,000 bends the same formula allows 470 to 720 N per cable at the mouths' radius, 390 to 600 N on the back pulley and 200 to 270 N
on the side pulley. The cables carry 2100 to 3100 N. One published rule agrees: keep the pull under 7 per cent of break (584 N for this
cable) and the pulley over 20 cable diameters. Round 3's standing preloads alone are 941 N back and 1400 N front.

### F5. Ways to extend life, scored on the moved-in layout with large pulleys

| Way | Gain on pulley life | Basis | Cost |
|---|---|---|---|
| Two 3.18 mm cables in place of each 4 mm cable | 2.5 to 3.3 times | estimate | twelve cables and mouths; room in the ears not checked |
| Nylon-jacketed cable | 2.9 to 3.8 times | published, but from a test at 1 % of break | about 0.8 mm more diameter; unknown at our loads |
| No pivot friction (the ceiling for a slicker pivot) | side 2.1 to 2.3 times, back 1.25 | estimate | not a design; the bench measures the friction |
| Back pulley 60 mm, front 29.4 mm | 2.0 to 2.9 times | estimate | torque 1.32 times; not shown to fit under S1 |
| Cable pull 25 % lower | 1.4 to 1.8 times | estimate | less preload means less stiffness |
| Chain or steel band over the pulley | removes the pulley bend; F3's cap applies | not scored | a joint per cable in the pelvis |
| Replace cables on a schedule | no gain | estimate | six cables every 1 to 3 months at 200 bends a day |

The first three stacked give about 15 times on the side cable: 90,000 to 280,000 bends, still short of 730,000. No single change and no
stack scored here reaches the target by estimate. The 200 bends a day is itself my placeholder from memo 137, borrowed from record 0019's
payload lifts. At 20 full bends a day the target would be 73,000 and the stack would meet it.

### F6. Bearings and cable strength get about 10 per cent worse, on bars they already failed

| Check | Now | Moved in | Bar |
|---|---|---|---|
| 6905 pair, forward-back shaft, cables alone | 1.42 | 1.28 | 1.5 |
| 6905 pair, side shaft, cables alone | 1.30 | 1.24 | 1.5 |
| Same with a cable link to a pelvis motor | 0.60 to 0.62 / 0.88 to 0.90 | 0.53 to 0.54 / 0.84 to 0.86 | 1.5 |
| Static rating needed, motor on the shaft | 4.8 / 5.3 kN | 5.4 / 5.5 kN | 6905 has 4.55 kN |
| Static rating needed, with link | 11.5 / 8.0 kN | 13.2 / 8.4 kN | |
| Cable breaking factor in moving cases, back / front / side | 3.76 / 4.49 / 2.56 | 3.41 / 3.81 / 2.45 | 4.0 |
| Rated drive pull, forward-back / side | 5569 / 5361 N | 6479 / 5617 N | |

These do not depend on the pulley size. Memo 144's own cable factor of 4.37 is for holds; these are moving cases with pivot friction.

## Which numbers are published and which are estimates

Published (all read through a summarising fetch, so tagged `fetch-summary`; none is our cable):

- Battelle 1974, 12.7 mm six-strand rope: 19,600 to 37,300 bends at a pulley of 10 diameters and 20 % of break; 38,800 to 67,600 at 20
  diameters and 40 %. This is the only high-load data found.
- The aircraft cable acceptance test (MIL-DTL-83420): 70,000 to 130,000 reversals bare and 200,000 to 500,000 jacketed, at about 1 % of
  break. It is a pass test, not a life.
- Design advice: pulley at least 16 to 25 cable diameters; pull at most 7 % of break for long life. Reverse bends cost about 0.72 times.
- Chain breaking loads (ISO 606): 9.0 kN for 06B, 18.0 kN for 08B.

Estimates the bench has to settle: every "bends" figure for our cable in F1, F3, F4 and F5. They come from Feyrer's formula with two
published constant sets, used below its 6 mm size limit and below its bent-length limit of 10 diameters. Placed beside Battelle's points,
the formula reads low by 1.9 to 2.6 times on one set and 4.9 to 7.3 times on the other (2.7 to 12.6 for the finer rope), using a recalled
breaking load for Battelle's rope. So the real life may be 2 to 7 times the figures here. That does not close a gap of 10 to 100.

## Tolerances and choices

- Moved-in preloads: memo 144 states none for its pick, so round 3's are kept (940.9 / 1400 / 300 N per cable). Lowering the front preload
  by 0.49/0.57 instead changes front everyday life to 27,200 to 42,800 and back to 23,500 to 60,700; no conclusion moves.
- Mouth bends for the moved-in layout use memo 144's `ears4` candidate (50 mm radius), the nearest candidate with per-mouth angles. The
  12 mm pick itself reports only its largest kink, 25.0 degrees against round 3's 26.0.
- Each mouth is scored as a full bend. No tolerance was tuned.

## My mistakes

- Memo 137 scored the front cable only at its standing preload and at the payload backward bend. Most of its bends happen in forward
  bends, where it carries 741 N. This memo adds that case; it is the fairer everyday figure and is longer than memo 137's.
- The Battelle rope's breaking load is recalled, not fetched. It is used only for the comparison in the section above.
- One test assertion had the two constant sets swapped and was corrected before the first pass.
- `package/scripts/loads.py` was split into `compute()` and `run()` so another layout can be solved. `data/loads.json` is byte-identical.

## Questions for Joe

The three decisions at the top. One more, lower priority: what bend count should the spine cables be held to? 200 full bends a day for 10
years is a placeholder; a count taken from how the robot will be used would move the target by up to 10 times.

## Files

`experiments/dg-008-spine-drive/memo147/` (scripts, data, figure, sources), `experiments/dg-008-spine-drive/tests/test_memo147.py`
(6 tests). Run: `python experiments/dg-008-spine-drive/memo147/scripts/cable_life.py`.
