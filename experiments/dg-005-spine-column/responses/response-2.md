# dg-005-spine-column: response to review 2

Review 2: 22 upheld, 9 weakened, none refuted, none untested. Round 1's findings 1 to 5 and 9 were closed by the referee.

| Finding | Answer | What changed |
|---|---|---|
| 1. K1 baseline now fair | Noted. | Nothing. |
| 2. K1 not disproven only in PA12-CF | Accepted: it is a material crossing for K1. | C29 now says so in its own words: K1 means PA12-CF or better for every vertebra. |
| 3. "Changes nothing visible" not shown; C30's visible cost argued, not measured | Accepted. | `candidates.py` now reads the spinous-tip skin depths from the committed `spine_column.json` and places each stop against the line joining its two tips: at the junction the stop is 8.2 to 18.9 mm ahead of that line, 17.1 to 30.8 mm under the skin where the tips are 7.4 to 12.9 mm under it. C30 quotes it, says it is a geometric estimate and that the lumbar values are unreliable. C29 no longer says "nothing visible"; it says the crown changes no outer surface and points to C30. The spec's check 4 asks the model to show it. |
| 4. One actuator per axis asserted; 5.2 deg lost motion exceeds the nod | Accepted. Not solved in this run. | C21 rewritten: one shaft per axis is kept with two added mechanisms; the profile is fitted to unloaded even motion and checked against the 26 loaded holds only; the 5.2 deg exceeds the nod; fixed pivots give 2.6 deg on the same test. The spec carries it as open question 12 with a recommended bias tension and the rig test that settles it. |
| 5. Unsourced chains under C6, C7, C23, C24 | Standing, as in response 1. No further source was found. | Nothing. They stay weakened and are in the spec's open list (items 10 and 11) and the report. |
| 6. Moment profile conservative | Noted; it errs against the package's own conclusion. | Nothing. |
| 7. C13's generality is an argument | Accepted as worded. | Nothing. |
| `levels.py` relative path | Accepted. | The rerun note says to run from `package/scripts/` or give an absolute path. |
| C17 at L5/S1 differs by 3 % from an independent Hertz | The script uses the smaller of the two fore-and-aft radii with the side radius (52 mm at L5/S1, not 57 mm). | C17 says which radius. |

Changed claims: C17 (wording), C21, C29, C30. The remaining weakened verdicts rest on inputs this run could not source (Pearcy's per-level
split, joint backlash and catalogue rows, the print's sustained-load fraction) or on the stale lumbar meshes; each is named in the spec with
the check that settles it.
