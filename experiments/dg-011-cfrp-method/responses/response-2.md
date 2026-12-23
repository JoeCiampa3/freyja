# Response to review 2

Review 2: 13 upheld, 6 weakened (C8, C14, C16, C17, C18, C19), 1 refuted (C15). Every finding is taken; none is contested.

## 1. Read 2 was written as a strain read and scored as a stress read

Right. Scored now as written: `cfrplib.hole_fibre_strain` searches the closed-form field round the hole for the largest strain
along any fibre direction at d0, and `fit_d0_strain` finds the d0 that reproduces the coupon (0.56 mm; the review's refit gave the
same). Results match the review's third row: 0.86 for the small hole, 1.024 / 1.001 / 1.031 for the three larger ones. D6(c) now
defines d0 by that read (model the open-hole coupon, find where the read equals the plain failure strain) and warns that a d0
from the stress form puts the strain read 5 % unsafe on its own coupon. The stress form is kept in the script and in C17(d) for
comparison only. Draft numbers changed: "+0.1 to +3 %", "16 % too much" for the half-size hole, design values 1.17 to 1.59.

## 2. Temperature limit unconservative twice

Right on both counts. D6(g) and C14 now say the 28 C margin is below the wet glass transition, that the datasheet onsets are
dry, that all four hardener entries of the one resin give 46.7 to 53.9 C, and that 18.9 to 26.1 C is therefore an upper bound on
the limit. `claims_numbers.py` reads every `west-105.tg-onset.*` entry. D7(f) applies D6(g) to forged carbon.

## 3. The plan did not measure the compression modulus the scores used

Right. The rule is now stated with one modulus, the tension coupon's, for both signs (D6c), the plan's L2 row says no strain is
read, and the rule is rescored that way at all three coverages (`coverage.json`, `tension_modulus_for_every_check`; C18): own
coupons 1.09 to 1.21 / 1.13 to 1.29 / 1.20 to 1.49, transfer max 2.38 / 2.54 / 2.91 with 1 / 1 / 2 above 2.0, none below 1.00.
The review's probe (minimum 1.02, maximum 2.38) agrees. The draft quotes these; C5 and C7 keep the two-modulus scoring and say so.
C19's count of 6 / 3 stands for the rule as now written.

## 4. Other errors

| finding | change |
|---|---|
| "every score at all three" false | Header reworded: adopted rules at all three, rejected rules labelled 90 %. `coverage.json` gains the rows the review listed (quasi-isotropic for hard, point stress carried, forged plain net section, max-stress, cross-ply fibre strain); C18 lists what is still outside the sweep. |
| "eight failure points" | "eight points that failed or may have failed (5 labelled failures, 3 of unclear outcome)". |
| six compression hole results | five; W is the notched coupon (D7c, C8e). |
| D7(c) net-section average in bending | Reworded: principal stress at the point away from a notch; at a notch, the hand net-section stress from force and moment. Says only axial strips were scored. |
| D8 has no reliability term | Said in D8(b), as open. |
| unsourced textbook forms | Listed and tagged in the claims header. |
| 929 MPa is the strongest quasi-isotropic strip | C13 and the plan note 46.5 kN; no frame row changes. |

## 5. Ticket bar

C16 now says what the review says: the independent laminate evidence is the stopgap transfer and one tension hole series; five
forged cases informed the rule's form; nothing tests a load that is not along the strip.

## Not done

No shear, two-axis, bending or compression hole-size case was found to score. These stay open and are listed in the draft's
Consequences.
