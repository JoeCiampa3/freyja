# dg-004-ankle: report (P4)

Ticket: `docs/briefs/daedalus/dg-004-ankle.md`. Claims and scripts: `package/`. The proposed record is
`decisions/0016-ankle-actuation-concept.md`; the memo for Joe is `docs/memos/memo105-ankle-concept.md`.

## Decision summary

- The ankle is limited by power, not torque. Push-off at 1.6 m/s asks 134 N m (95th percentile, basis D) while the joint already turns, and
  adr-0009's envelope row binds every candidate.
- The two torque series are 6 to 7 % apart at push-off (41 % at the knee). The basis choice decides one verdict only (three kits against four).
- No integrated geared module passes at any ratio, alone or as a pair (best AKE90-8: 1.86 on D, 2.18 on A).
- No single catalog motor both passes and fits. The ones that pass D (RO100 lite 0.89, RI115-PH 0.90) miss the calf's 5 mm rule by 15.7 and
  17.4 mm; the knee's RI85-PH has 1.18 and 3.0 mm; the kits that fit fail by 2.1 to 5.3 times.
- The foot gives one lever (a pin up to 43.5 mm behind the axis on the centre line) and the calf does not take two stacked drives, so only
  plantarflexion is driven from the calf in this skin.
- What works: several RO60 lite kits on one shaft, fixed in the upper calf, turning a fixed 16 mm ball screw whose guided nut pulls a
  connecting rod to the heel pin. Three kits: 0.90 on D, 1.05 on A, 5.23 mm, about 1.92 kg. Four kits: 0.71 on D, 0.83 on A, 5.48 mm, about
  2.24 kg. Both hold at a 10 % bus sag and on held-out subjects.
- Open: the screw's life row fails on the cited screw (1.14 at best); the inversion hinge is undriven and undesigned; stairs have no source;
  the mass is mostly estimate.
- Proposed: record 0016 (plantarflexion driven, inversion passive and sprung; fixed motor and screw in the upper calf, guided nut and rod; a
  long narrow motor, with four RO60 lite kits on one shaft as the reference).

## Results ranked

| Approach | State | The number that decides |
|---|---|---|
| A3 variant: one fixed screw drive, kits stacked on one shaft, slider-crank | promising on Fit and Demand, both bases at n = 4; screw life and inversion hinge open | 0.71 (D), 0.83 (A), 5.48 mm, 2.24 kg; n = 3: 0.90, 1.05, 5.23 mm |
| A1 governing load case | recommendation: walking at 1.4 and 1.6 m/s, envelope row; D sizes, A reported | A is 1.06 to 1.07 times D at push-off; no independent check |
| A6 parallel spring | not adopted; kept as one of two ways to close the screw's life | standing-neutral spring: required screw rating 11.5 to 6.45 kN; preloaded bias fails held-out subjects (0.76 to 2.44) |
| A3 as proposed: one catalog kit on a trunnion screw | disproven on Demand for every kit that fits | best 2.66 (D), 3.06 (A) over 580 admissible combinations |
| A4 two equal stacked drives | disproven on Fit | lower motor does not fit, or one rod passes through the other drive by 7.6 to 10.3 mm |
| A5 small second drive for inversion | disproven on Fit beside a single-kit drive; not placed beside the stack | 68 to 82 N m available; lower motor misses the rule by 22 to 25 mm |
| A2 integrated geared modules | disproven | best 1.86 (D), 2.18 (A); as a pair 1.05, 1.22; linkage bound 1.38 (D) |

## What failed and why

- A2: the envelope row. A geared unit's repeatable torque is its continuous rating, and the ankle needs torque at speed. Even with the
  datasheet peak the AKE90-8 has 1.36 on D. The disproof condition holds: every scorable entry, both bases, every ratio, alone and paired.
- A3 with one kit: the joint's fastest sample (7.57 rad/s) caps the ratio (RI75-PH 47) below what the torque asks. The motors with enough
  power are 118 and 121 mm housed in an 85 to 87 mm calf.
- A4, A5: the heel has no room for two pins apart (none at 20 or 25 mm off the centre line), and two bodies along the calf do not clear each
  other's rods.
- The trunnion mount for the stack: the body must lie on the line to the heel pin and swing with the foot; best 4.49 mm (n = 3).
- The preloaded bias spring: 53 N m to stand still, and its pass on A does not survive the subject split. Its grid was widened twice toward
  it after seeing results; it is reported as what the rows reward, not as a candidate.

## What looked promising, and the next check

The stacked RO60 lite on a fixed screw. Next checks, in the order of what could overturn it:

1. A screw and nut with a catalog entry that closes the life row (a 20 mm screw or a longer lead), or the standing-neutral spring. Until
   then the concept fails one adr-0009 row.
2. A housing layout for the stack. The 5.48 mm motor margin rests on [est.] allowances (5 mm around the rotor, 24 mm of length, 4 mm per
   extra kit); 0.5 mm more wall and it is under 5 mm.
3. One long-stack motor of the same envelope (about 70 mm stator, 80 to 100 mm long) from a vendor, to replace the stack.
4. What the inversion hinge is (spring rate, range, stops) and whether the first controller can stand on one foot without driving it.
5. A source or a simulation for stairs and rising from a chair. None was obtained here.
6. The stride window: 7 to 8 % of stride-limbs peak at the first or last frame (Athena, outside the claims), and by her count the three-kit
   drive's failure on A rests on two left-limb stride-limbs. I did not script that check.
7. The structure section on the rod's own line near station 370, which no script computes (the 39.0 mm figure is at the section's best
   point for a rod on the centre line).
8. A flexed-ankle mesh. Every moved-foot margin rests on the union rule.

## Cost of each negotiable item crossed

- **Both hinges driven** (negotiable): crossed. Inversion is passive. Gains: one drive, one rod, a fit. Gives up: active roll of the foot;
  method A's inversion torque (49 N m at the 95th percentile, unverified) lands on a spring and stops.
- **Catalog scope** (negotiable): crossed. The screw is one vendor's 16 mm ball screw read from a web page; the stack's shaft and housing,
  the guide and the rod have no entry. Gains: a scored concept. Gives up: the life row cannot close under adr-0009 D6, and most of the mass
  is estimate.
- **adr-0035's element types and one actuator per hinge** (negotiable): crossed twice. A slider-crank is not an admitted type, and n kits
  on one hinge need a load-sharing rule. Record 0016 states the rule and asks the ankle's map record to admit the type.
- **The knee's share of the shank** (negotiable): not crossed. The 42 mm keep-out is kept; without it four RI75-PH also fit (C21).
- **Full range** (negotiable): partly crossed. No dead centre in the model's range, and the ratio falls to 11 at the plantarflexion limit
  (74 N m at T_rep, three kits).

## Athena's final verdict table (review 4, unedited)

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | 70/70 tests pass incl. the 12 ENVELOPE ankle rows; counts 594/938/1038 |
| C2 | upheld | a1 rerun json sha-identical; 135.5/160.9, 127.7/149.9, 143.9/177.0, 134.1/151.6 |
| C3 | upheld | a1 rerun identical: A/D 6 and 7 %, 182.0 vs 22.5 N m, top 5 % on D from 2 of 17 subjects |
| C4 | upheld | trial numbers reproduce; literature figure labelled unverified, nothing rests on it |
| C5 | upheld | a3 rerun json identical; margins, circles, 39.2/39.0 mm |
| C6 | upheld | a3 rerun identical: 43.5 mm, none at 20 or 25 mm off centre, 13.5 mm for 6 mm pair |
| C7 | upheld | a2 json unchanged since review 3 (not rerun this round); AKE90-8 2.18/1.86 etc. as before |
| C8 | upheld | a2/a5 json unchanged since review 3 (not rerun); figures as quoted |
| C9 | upheld | a4 json unchanged since review 3 (not rerun); ie sweep limit stated |
| C10 | upheld | a4/a2 json unchanged since review 3 (not rerun); scope stated in C20 |
| C11 | upheld | a4 json unchanged since review 3 (not rerun) |
| C12 | upheld | a6 json unchanged since review 3 (not rerun); a7 spring lines agree (k200 D 0.72 sag 0.79, A 0.99); grid/split disclosure present |
| C13 | upheld | a5 json unchanged since review 3 (not rerun); a7 console consistent |
| C14 | upheld | a5 json unchanged since review 3 (not rerun) |
| C15 | upheld | a7 rerun sha-identical: 0.90 D / 1.05 A (n=3), 0.71 / 0.83 (n=4), 339/123/0, tighten and keep-out tables, motor 5.23 mm |
| C16 | upheld | a7 rerun: u_life 1.14, reqCa 11502 vs 10.1 kN, 3463/4151 N, side 788/956 N, spring case 6450 N |
| C17 | upheld | a7 rerun identical: N 46/41/32/11, T_rep 298/205/74, T_cont 99/25 |
| C18 | upheld | a7 json identical: 1.915 kg at 138 mm, 0.553 kg m^2; 2.237 kg at 137 mm, 0.644 kg m^2 |
| C19 | upheld | verdict change reproduces (n=3 0.90 D / 1.05 A; n=4 0.71 / 0.83); claim states no check separates A from D |
| C20 | weakened | corrected figures reproduce (13.2 to 18.7, 7.2 to 11.7 mm, 49/113 N m, rod 45 degrees), but the "80.5 mm body" phrasing matches no computed case and the objective's "what the undriven hinge is instead" stays unanswered, as the claim says |
| C21 | upheld | a7 rerun identical: 27 geometries, 0.77 D / 0.89 A at sag, 6.26 mm at station 100, 0.42 mm short with keep-out |

After this table the "80.5 mm body" phrase in C20 was reworded as the review asked. No referee has read the rewording; the cap was reached.

## Questions for Joe

1. Accept the concept: only plantarflexion driven, from a fixed motor and screw in the upper calf through a rod to the heel?
   (Recommended: yes, as the direction; not yet as a selection.)
2. Is an ankle that cannot actively roll acceptable for v1? (Recommended: yes; it is also the only thing that fits.)
3. Three kits or four as the reference? (Recommended: four. It passes on both torque series, for 0.32 kg.)
4. How should the screw's life be closed: a bigger screw, or a spring that is slack at standing? (Recommended: a bigger screw first.)
5. Is about 2.2 kg per ankle drive acceptable to carry into the mass budget as an estimate? (Recommended: yes, flagged, with a long-stack
   motor search as the way down.)

## Run

Daedalus on Fable (cloud thread) for planning, pruning, claims, responses and this report; eight Opus subagents wrote every script and test
from briefs (about 1.43 M tokens, 6175 lines with tests); Athena on Sonnet (fresh subagent per round, through `fy agents package`). Four
rounds, stopped at the cap: 13 / 19 / 20 / 20 upheld of 18 / 21 / 21 / 21 claims, none refuted. Athena's rounds took about 34, 33, 31 and
5 minutes and 157k, 178k, 111k and 73k tokens. Wall clock: P1 about 50 min, P2 about 200 min, P3 about 140 min, P4 about 60 min, plus a
90 minute stall on an API error. No PC job.
