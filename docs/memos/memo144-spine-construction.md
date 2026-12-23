# Memo 144: the spine column's construction problems (dg-013-spine-construction)

STATE: base 385bfb7 | brief architecture sha256:1b95d98f2eda, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests not run | dirty no (cloud; `fy state` not run. Overnight rules: targeted tests only. `python -m pytest experiments/dg-013-spine-construction/tests`: 149 passed)

## Decision summary

**What it means for Freyja.** The spine's cable bosses stand up to 18 mm outside the vertebrae and Harmonia allows 10. They can be brought inside 10 mm, but only just: the cables move 4 to 9 mm closer to the pivots, the bushes sit in thin metal ears of the end plates instead of printed bosses, and the cables end up 1 per cent over their strength bar with about 60 per cent of the stiffness. Allowing the bosses 12 mm gives a sturdier ear and real margin for one millilitre of Harmonia's volume. No boss touches the skin in either case. Three things are not solved on any layout: room for the cable mouths' flares, a joint for the small upper vertebrae, and the back ears' shape. Nothing here is ready to build.

**The numbers that matter.**

| | This run | Reference |
|---|---|---|
| Round 3's worst boss reach | 18.5 mm | 17.9 mm in round 3; allowance 10 mm |
| Nearest boss to the back skin, any limit pose | 11.3 mm (round 3), 12.9 to 15.9 mm (options) | bar 5 mm; the bone's own tips are at 5.4 mm |
| Smallest allowance, bush in a 1.0 mm-wall ear or no bush | 10 mm, cable factor 4.04 to 4.07 | bar 4.0; round 3 has 4.63 |
| Smallest allowance, bush in a 1.5 mm-wall ear, or printed boss | 11 to 12 mm, cable factor 4.12 to 4.37 | same bar |
| Cable stiffness kept at the worst level | 0.57 to 0.64 at 10 mm, 0.67 at 12 mm | 1.00 is round 3 |
| What one vertebra must pass in bending | about 39 to 43 N m (59 to 64 factored) | the CAD log compared with 121 to 214 N m; four M3 hold 50 |
| Plate faces with room for four M3 screws | 7 of 18 (none from T9 to L2) | CAD log: tight at L4 already |

**Decisions for Joe** (each with my recommendation):

1. **Let the cable bosses reach 12 mm, or hold them to 10?** Recommended: 12 mm for the bosses only. It costs 0.001 litres of boss volume beyond the 10 mm line (0.27 litres if the whole spine allowance moves instead), and buys a 1.5 mm ear wall, 8 per cent of cable margin and 10 points of stiffness. Holding 10 mm means 1.0 mm ear walls or no bush, neither strength-checked.
2. **Supersede record 0056 D2's L4/5 cable positions?** Recommended: yes, once decision 1 is made, and before any phase B cable part is cut. Every option moves L4/5's levers from 48.8 / 27.8 / 31.3 mm to about 41 / 20 / 29 mm and widens the back pair from 9 to 13 mm (which also clears the stop pads). Phase A of the bench is unchanged: buy its material as planned.
3. **Run one more spine round before CAD?** Recommended: yes, a narrow one on the three open items: the cable mouth's flare and bell drawn as a part, the joint for T9 to L2 (four screws do not fit; one-piece spools are the candidate), and the back ears' arms round the canal.

**What would change the conclusion.** A sourced cable breaking load under 8.3 kN, or an end-fitting loss, takes the 10 mm options under the strength bar (they have 1 per cent). A pivot friction above 0.22 on the bench raises the vertebra's 39 to 43 N m in proportion. A skin model with soft-tissue bulge could cut the skin gaps. A drawn flare whose bell opens outward could add up to 3 to 5 mm to any reach above.

## Findings

Full detail, the option table, the problem-by-problem table, limits and levers: `experiments/dg-013-spine-construction/report.md`. Claims with their data keys: `experiments/dg-013-spine-construction/package/claims.md`. Picture: `experiments/dg-013-spine-construction/package/figures/column_views.png`.

1. **Joe's two questions.** The cables are not at one distance at every vertebra: round 3's back lever runs from 33.5 mm at T9/10 to 48.8 mm at L4/5. The upper levels are not where it is worst; L2 is (18.5 mm, 0.58 of its body depth, against 13.4 mm at T9). And no boss meets the skin.
2. **Slimming the boss alone does not work** (17.0 mm with a bare tube). The cables must move in, which costs stiffness and cable strength margin.
3. **The stop pad overlap is a spacing problem.** With the back pair 13 mm each side instead of 9 it disappears at all nine levels.
4. **The vertebra's own load path is a smaller problem than the CAD log feared, and a different one.** The level moment goes through cables and stops. What is left is mostly pivot friction, which the bench's phase A measures.
5. **The upper vertebrae cannot be screwed together through their plates.** From T9 to L2 the pivot seat takes the room.
6. **Drive side.** The L5/S1 levers shrink, so memo 137's pelvis sectors shrink and the front cable's peak tension rises 43 to 58 per cent. Not redesigned here.

## Tolerances and design values I chose

Listed in `package/README.md` and at the top of each script, tagged `[design]`: ear walls 1.0 and 1.5 mm, ear length 6 mm, search grid 0.25 mm, zigzag cap 1.0 mm (chosen after seeing the first joined layout's kinks; the referee showed it moves each smallest allowance by about 1 mm), ear arm floor 6 mm, M3 spacing rules, friction 0.22 and factor 1.5 in the load path. Skin bar 5 mm, canal wall 1.0 mm and cable bar 4.0 are the project's.

## My mistakes

Seven, listed in `report.md`. The two that mattered: my first metal ear had no wall round its bush, and my second search threw away back spacings before testing them. The referee caught both; the final numbers come from the third pass. The last round's four corrections are written into the report but were not checked again.

## Referee

Athena (Sonnet), three rounds, cap reached: last round 19 upheld, 4 weakened, 4 refuted of 27. Every data file reproduced exactly in all three rounds. Reviews and responses: `experiments/dg-013-spine-construction/reviews/`, `responses/`.

## Joe's answers, 2026-12-23

1. Bosses to 12 mm: yes ("letting them reach 12mm is fine with me").
2. Replace record 0056 D2's L4/5 cable positions: yes.
3. One more spine round: yes. It waits until the hips and spine base study (dg-015) finishes, because that study may change the bottom of the spine.

What was done with them, on this branch:
- `decisions/0064-spine-cable-positions.md` (adr-0064, `proposed`; Joe sets it). It carries the 12 mm boss allowance, the nine levels' cable positions of the `sturdy_12` option (L4/5: 41.25 / 20.21 / 29.30 mm, back pair 13 mm either side, front at 0.49 of back at every level), the amended tendon row of adr-0056 D2, and the drive pulleys kept at 45.4 / 22.2 mm (memo 147; Joe, 2026-12-23).
- `docs/levers.md`: four open levers and two pulled rows from this run.

Three corrections to what this memo said above:
- **adr-0056 is not on `main`.** It is accepted, but lives only on `claude/spine-pivot-cad` (15 commits ahead of `main`, no pull request). So its Amendments line pointing to adr-0064 cannot be added here; it goes on that branch. Until that branch merges, adr-0064's link to adr-0056 points at a file `main` does not hold.
- **The back preload moves with the levers**, which this memo did not say. Standing balance on the new levers: 846.7 N for the back pair (940.9 in adr-0056 D4), front and side unchanged, squeeze 2847 N against 2941 N (-3.2 %). Phase A is still unchanged. Phase B's set point is a question for Joe (below).
- **Finding 6 no longer describes the drive.** Its +43 to 58 % on the front cable assumed the pelvis sectors shrink with the L5/S1 levers. With the pulleys kept large, memo 147 has the front cable's pull at +18 % (+32 % only at worst friction).

Also stale now: adr-0056's predictions table (stiffness, first slack, holding moment) and the `Freyja L45 Bench` layout and build pack on `claude/spine-pivot-cad`, all on the old positions. The spine pivot CAD brief recomputes and redraws them before any phase B part is cut.

Phase B's squeeze set point: adr-0064 carries 2847 N (the new levers' standing balance) in place of adr-0056's 2941 N. The project coordinator picked it on 2026-12-23; Joe confirms it when he sets the record. The record was first written as 0059 and renumbered, because 0059 to 0063 are reserved for Brisingamen.

## Questions that need Joe

The three decisions above. Also: is the spinal canal needed as a clear duct at the plate planes? If not, the back ears get much easier.
