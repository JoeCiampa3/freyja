# dg-001-hip-arch: response to review 3

Review 3: 10 upheld (C1, C3, C5, C7, C8, C9, C17, C18, C19, C22), 8 weakened (C4, C6, C10, C11, C15, C20, C21, C23), 5 untested (C2, C12, C13, C14, C16), none refuted. Against round 2 the changes are which claims this round reran; one finding is new.

## Accepted, and run

- **The frameless kits were pruned on a wrong reason (C4, C12).** adr-0046 is accepted and gives a gearless kit `T_rep = T_mom`. The sweep skipped the kits as "not a housed geared unit", and I never asked what an accepted record already allows them. The check the review names is run: `study_frameless.py`, `results/frameless.json`, new claim **C24**.
  - Result: the motor's rows close with room. One kit an axis, turn -25 degrees, two stages at 0.9025, with the speed margin, A_filtered | the dataset's own flexion: RI115-PH KV40 0.477 | 0.495 at 23.7:1 and 38.1:1; RO100 KV55 lite 0.516 | 0.550; RI85-PH KV85 0.632 | 0.673. 8 of 21 scored entries close on both bases. The thermal row, which D2 keeps on `T_cont`, is at 0.27 to 0.40 for these. The 6 Parker kits cannot be scored (rated at 340 V, no speed in the entry).
  - What it does not give: a candidate. The ratios are 23:1 to 87:1, so each kit needs a gear stage; that stage is an element with its own rows, and the catalog's three reducers are rated 2.4, 8 and 15 N m against 111 to 203 N m at the axis. No housing, bearing, encoder or gear stage has a size or a mass, so F and the mass are unknown. By the ticket a candidate's transmission elements are catalog elements; none exists for this route.
  - What it changes in the conclusion: the wording of the open item. The motor does not limit the hip on either route (the AKE90-8 pair under `T_rep = T_pk` is at 0.42 to 0.66). What is open is a gear stage's repeated torque: unpublished for the AKE90-8's own 8:1 stage, and a number some reducer vendors print. The record's fallback list gets this route beside the third AKE90-8.
  - C4 now says its "best single unit" is of the 25 housed geared units; C12 names the second route. Claim ids are unchanged; C24 is new.
- **Count.** The review says 26 frameless kits; the catalog holds 27 (21 CubeMars RI and RO, 6 Parker) and one more entry without a complete rating. C4 now gives the count.

## Accepted, no change possible in this run

- **F is not scored as the ticket writes it (C20, C23).** No transmission element has a geometry; the carrier is an owner the ticket does not name; the joint sphere is a [design] radius that moves the headline pack by 7.9 mm. All three are C23's listed deviations and go into the record's text as limits.
- **K's margin is thin (C9).** 0.633 at -27 degrees, 0.581 at -30, 0.490 at -35. The record gives the turn as -25 to -27 degrees and excludes turns past -33.
- **The ticket and the `## Joe` block are mine, not Joe's approval.** Stated in the ticket, the proposal, the report and the memo's list of my mistakes.
- **C2 cannot be reproduced from the package.** It stays "untested" in the report; the argument is in the claim, the files are not in the repo.
- **C23: L is open, not promising.** That is what C23 says since round 1. The verdicts of A3 to A6 rest on stored searches; every search resumes from its file and the commands are in the How-to-run table.

## Weakened because rerun in part (C6, C10, C11, C15, C21)

No change. For C10's stride fractions (1.35 % and 0.32 %): they are at the bare optimum, key `strides_outside` of `results/turned_final_chart.json`; the review's 1.5 to 2.8 % at the margin point is `margin_design.strides_outside` of the same file and agrees with the 2.8 % and 1.5 % the report gives.

## Changes for round 4

- `package/study_frameless.py` (new), `package/results/frameless.json` (new), two tests in `tests/test_engine.py` (31 tests now).
- `package/claims.md`: C4 and C12 reworded as above, C24 added, How-to-run table.
