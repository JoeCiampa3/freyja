# Response to review 1

Review 1: 9 upheld, 5 weakened (C3, C4, C8, C11, C16), 1 refuted (C15), 1 untested (C14). Every finding is taken. Nothing in the
review is contested. What changed, in the review's order.

## 1. The hole check had no read location (refutes C15, weakens C16)

Right, and it was the most serious error in the package: as written, a reader with the hole in the model would compare a strain
that contains the hole with an allowable that contains it too.

- D6(c) now gives two reads and forbids the mixed one. Read 1: hole left out of the model, section strain against the open-hole
  value, only for holes up to the coupon's diameter. Read 2: hole in the model, strain read d0 in from the edge against the plain
  value, d0 fitted from the laminate's own plain and open-hole coupons. D9 item 4 says the same for the FEA step, and the
  conflict between "not read at ply ends" and "open-hole values at ply ends" is removed (ply ends take the section strain one
  thickness away on the thin side).
- The review asked for the stated read scored on another hole size. Done: a new source (the Bristol scaling series, IM7/8552
  quasi-isotropic, holes 3.2 to 50.8 mm, `data/sources/hole_size.yaml`, the four smaller sizes returned identically from two
  papers), `score_hole_size.py`, claim C17, `figures/holes.png`.
- The new data broke the first draft a second way: the open-hole coupon value is unsafe for a hole bigger than the coupon's
  (16 to 34 % too much on average values). Read 1 is therefore limited to holes no larger than the coupon's. Read 2 follows the
  three larger holes within -0.1 and +3 %.
- Still open, and said so in D6(c) and C17: one laminate, tension only, strips five diameters wide. No compression series.

## 2. Scores quoted at 90 % for a method that prescribes 95 and 99 %

Right. `score_coverage.py` reruns every design-value score at 90, 95 and 99 %, with the published counts and with the plan's 10
(C18). The draft now quotes all three wherever it quotes a score, and C16 has a table by coverage. My numbers match the review's
(own coupons up to 1.61 / 1.62; transfer 4 and 2 above 2.0 at 99 %; forged 2 and 0). The draft keeps the 95 and 99 % classes; it
is a question for Joe whether carbon should follow adr-0019's classes or one 90 % basis.

## 3. Errors in the draft and the plan

| finding | change |
|---|---|
| "every number is one of C2 to C14" false | C15 reworded: scored numbers carry a claim id, choices carry `[design]`. D10 now cites C12 and says the 99 % figure (49 %) is below the starved line, so no leg or pelvis member is designed on a typical value. D7(e) modulus scatter corrected to 5 to 19 % from the entries (C9). |
| percentages (23/30, 22/28, 17/20, 8-13/9-15) | every "predicts x % too much" is now 1/r - 1 computed by `claims_numbers.py`; the draft uses 30, 29, 21, 34 and 9 to 15 %. |
| frame 46 to 50 kN against 71.3 kN | C13, the plan and Consequences now give a frame table: 50 kN (with small strips for fibre-rich laminates, forged to 3.7 mm) or 100 kN. |
| forged strip width contradictory | 38 mm, the width of the scored strips; narrower loaded features need their own strip (C8d: 0.74). The "three chip lengths" option is gone; the `cases.yaml` comment is corrected (4.5 chip widths). |
| 18 coupons do not cure the starved case | D6(b) and the plan now say so: 0.40 / 0.49 / 0.54 at 10 / 18 / 30 coupons; the cure is less scatter. |
| shear check dropped silently | D6(c) states it: the proposal's shear-strain check and coupon are dropped, the fibre-direction check is argued to cover shear through the +-45 plies, and nothing scored it. The +-45 strip is an optional coupon. Listed under Open. |

## 4. Scorer commitments not delivered

- S3 (a) to (c): C19, counts authored in `cases.yaml` `usability` with what each counts.
- G2: scored in `score_fatigue.py`, C20. It is safe and 2.5 to 4.5 times too careful at every failure point.
- Hobby layup quality: still not scored, because no scatter for it was found (C14). C19 says what the method does instead.

## 5. Ticket bar, C4 mislabel, C3, C8, C11

- C16 rewritten by coverage, with the mean-value failures of the transfer (5 of 16) and of the forged rule (3 of 21) stated.
- C4 split: the one-direction strip exists for IM7/8552 only (6 cases); the cross-ply-backed value covers 12.
- C3: "no better" replaced by what the numbers say (less wasteful, unsafe on one case).
- C8: (e) added, the notched-coupon form is post hoc for the six compression hole cases.
- C11 rewritten: 5 labelled failures, 3 unclear, none in tension-tension; the reversed slope hangs on one unclear point; the
  other-material survivors are short and scored against residual strength; nothing independent failed.

## Checks the review named that were not run

- A shear or two-axis case for D6(c): no such published case with coupon data was obtained. Open.
- A hole size or strip width other than the published ones in compression: none read. Open.
