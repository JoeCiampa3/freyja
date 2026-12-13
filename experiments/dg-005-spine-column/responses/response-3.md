# dg-005-spine-column: response to review 3

Review 3 (the cap): 26 upheld, 5 weakened (C6, C7, C21, C23, C24), none refuted, none untested. Round 2's weakened verdicts on C29 and
C30 are now upheld. The loop stops here on the round cap. No claim changed after this review.

| Finding | Answer | What changed |
|---|---|---|
| 1. K1 baseline and its PA12-CF condition stay closed | Noted. | Nothing. |
| 2. Visible cost of the stops now has a number; still a geometric estimate | Accepted as worded. The spec's check 4 hands it to the 3D model. | Nothing. |
| 3. C21: one shaft per axis is kept with two added mechanisms; the profile is fitted to 26 loaded holds; 5.2 deg of lost motion at reversal exceeds the nod; lumbar crown geometry is stale | Accepted. It is the weakest frozen-item argument in the package and it is not solved. | Nothing in the package. It is question 2 in the report and open question 12 in the spec, with the rig test that settles it. |
| 4. Unsourced chains under C6, C7, C23, C24 | Standing since round 1. No further source was found in three rounds. | Nothing. Each is in the spec's open list (items 10, 11) with the confirmation a builder needs. |
| 5. C13's generality is argued, not tested | Accepted as worded: five lever layouts, three preloads, one cable pattern. | Nothing. |
| 6. C16: the nod's margin to 3 deg is thin at some variants (2.83 deg in PETG with pedicle levers) | Accepted. | One sentence added to the spec's section 7 table: 2.83 deg (pedicle levers), 2.63 deg (first joint at T8/9), 2.90 deg (T7/8), all PETG, all already in `data/candidates.json`. This sentence was written after the last review and no referee has read it. |
| 7. s1 = 0 for K2b is by construction | Noted; C12 says so. | Nothing. |
| 8. No unmarked frozen crossing | Noted. | Nothing. |

Final state of the 31 claims: 26 upheld, 5 weakened. The five weakened claims reproduce; what weakens them is their inputs.

| Claim | What it says | What would close it |
|---|---|---|
| C6 | A chain of universal joints, one per disc, does not fit | The catalogue rows for the joint sizes, read from the maker's table itself, and a measured backlash |
| C7 | The doc's per-level ranges against published ranges | Pearcy 1984's per-level flexion and extension split, read from the paper (a scan in Joe's literature folder) |
| C21 | One shaft per axis for bending | A bias tension or a second take-up shown on Rig B to bring the 5.2 deg of lost motion under the nod |
| C23 | Junction-only twist drive; lumbar facets carry the rest | Lumbar levels re-measured from regenerated meshes; the same catalogue rows and backlash as C6 |
| C24 | Bearing stress on the printed vertebrae | A sustained-load test of the chosen print material (creep at 25 % and 50 % of short-term strength) |

## Correction made after this response, not reviewed

While writing the report I found an error of mine in the spec's section 9 that no round had caught. It said the junction's 6.6 deg each
way was "near the 12.7 deg peak-to-peak" of the gait model's walking twist. The model's figure is not peak-to-peak: `inputs/spine_gait.json`
gives the peak angle over each stride (12.68 to 13.87 deg at p95, 7.49 to 8.01 deg at the median, all three trunk modes). C7 quotes it
correctly; the spec's gloss was wrong. Section 9 and open question 3 now say: 6.6 deg each way under control, at most 12.1 deg counting
all 5.5 deg of undriven facet clearance, enough for the median stride and 0.6 to 1.8 deg short of the p95 stride, so the gait's trunk
twist needs a cap. No claim changed.
