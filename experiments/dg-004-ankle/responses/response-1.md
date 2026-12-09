# dg-004-ankle: response to review 1

Review 1: 13 upheld, 5 weakened, 0 refuted. All five weakenings and the four gaps are accepted.

- **C4 (the literature figure).** Accepted. The Sun 2018 figure was read through a page summary and its plantarflexion scale does not match the
  dataset's. The claim now says no independent check exists in the package and nothing rests on the figure.
- **C7 ("every").** Accepted. The claim now says 25 of 26 integrated units are scored, names the AKA60-6 as skipped (no rotor inertia cited) and
  gives its sibling with the same ratings (AK60-6 V3: 11.99 and 10.24).
- **C9 and C15 (the ie range).** Accepted: -25 to +17 degrees is the 1st to 99th percentile, not the walking range. For the drive carried
  forward, `a7_slider.py` now rechecks every reference at the model's ie limits and at the trials' extremes and reports how many admissible
  geometries survive (`ie_range`). Result: the rod keeps 6.9 mm at the extremes and 5 mm to at least 45 degrees either way. C9's trunnion drive
  was not re-swept (it fails on demand regardless); the claim now states the range it was swept over.
- **C12 (the bias spring).** Accepted. The claim now gives the failed holdout (0.76 in-sample, 2.44 held out), the 0.5 m/s thermal row, and
  that the grid was widened twice toward that corner after results; it is described as what the rows reward, not as a candidate.
- **C15 (costs and limits).** Accepted. Added to the claim: the adr-0035 D2 cost of a tandem (a load-sharing rule in a decision record), the
  catalog-scope cost, the result with the knee keep-out removed (`no_knee_keepout`), and the sensitivity of the counts and best u to each
  [design] limit (`threshold_sensitivity`).
- **Gap: no recommended basis.** New claim C19.
- **Gap: stairs.** The record will say the stair row was not obtained in this run (a fetch failed), not that no source exists.
- **Gap: the undriven hinge.** New claim C20: the package does not size it; what it does show is listed.
- **Gap: the life row is not one of the ticket's four.** Agreed; the report keeps it as a finding (C16) and not as a promising test.
- New claim C21 from the keep-out check: four RI75-PH on one shaft pass both bases and fit only if the knee's share is given up.

All existing numbers in `out/a7_slider.json` are byte-identical after the additions (checked by removing the new keys and comparing).
