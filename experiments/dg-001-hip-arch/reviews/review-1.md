# Athena review 1: dg-001-hip-arch, commit 38013596

## What I did

Scratch export only, Python with scipy/mujoco installed into the sandbox interpreter. Read the ticket, proposal, claims.md, `hiparch/rows.py`, `catalog.py`, `chain.py`, the catalog entries of AKE90-8, AK10-9 V3 and AK80-64, `data/envelope/reserved/pelvis.yaml`, and the result files.

Reruns (stored results deleted first, then recomputed):

- `pytest experiments/dg-001-hip-arch/tests`: 29 passed.
- `study_load.py demand` and `direct`: identical to the stored files apart from the metadata key `boundary`.
- `study_load.py sweep`: I kept 4 units (AKE90-8, AK10-9 V3, AKH70-16, AKH70-48), deleted the rest and let it resume. It recomputed all 25 units, and the `t_cont/x1` rows equal the stored values for every unit (AKE90-8 1.299 / 0.831 / 0.468; AKH70-16 4.855; AKH70-48 5.257).
- `study_turned.py final` (two-point) and `final --boundary chart`: no difference from the stored files at 1e-6. Two-point pair 0.957 at ratios 3.226 / 4.441; margin point 1.026; chart pair 1.123, margin point 1.235.
- `study_turned.py needed --boundary chart` (about 15 min): identical to the stored file at 1e-4 relative, zero differences.
- `study_fit._verified` on the stored placements: PC/none/turn-27 gives slack 4.056 and m_F 9.156 (stored 4.0567 and 9.1572). PC/trunk-tp/turn-27 gives slack -5.298 and m_F 0.196 (stored -5.2986 and 0.1967).
- K, recomputed independently with `chain.solve` over the 590 poses: row-scaled sigma_min 0.633 at -27 degrees, 0.668 at -25, 1.0 at 0. The mechanism angle ranges and max |p2| of 52.6 degrees match C9.
- Holdout files re-read: 15 of 17 folds finite, AB14 and AB15 at 1e6, medians as claimed.
- The vendor chart image for the AKE90-8: zero-torque speed about 172 rpm, about 97 rpm at 108 N m, about 54 rpm at 170 N m. This matches C5.

Not rerun: the scan (30 min), the `coupled` search (30 min), the `dataset_direct_fe` needed run, the full pack searches (only the verification of stored placements), the `holdout` script, and the C2 export, which cannot be rerun here.

## Findings that govern the verdicts

1. **The package's own "promising" for A5 is not the ticket's.** The ticket's F is: clear the reservations in `reserved/pelvis.yaml`, m_F >= 5 mm, and no overlap. Module 2 (a 90 mm cylinder) sits on the hip joint. Against any joint sphere from R35 to R65 the reserved term is -39 to -69 mm (`fit_probe.json`). Against the reservation as moved with adr-0047, the best complete hip is -6.92 mm. Against the trunk goal's `tp` module the best is -5.30 mm with m_F 0.20 (rerun above). The "promising" in C23 is therefore F with the reservation removed, a modification Daedalus made in P1 and approved for himself. The proposal states it, and C23 states it as a deviation, but the headline "promising by the ticket as written" is not accurate. As written, F is unmet by every layout, A5 included. Per the ticket, F is what stands between "open" and "disproven" here, and nothing in the package turns F into a pass.
2. **L is a knife-edge on a design-tagged boundary.** 0.957 is a bare optimum with ratios chosen so that the fastest sample sits at 0.97 to 0.985 of the no-load speed (rerun rows: speed 0.973 and 0.985). The boundary is a straight line through two cited points, labelled `[design, this goal]`. The vendor chart in the catalog reads about 18 percent slower at zero torque (172 rpm against 210) and gives 1.123. Every perturbation tried with ratios held is above 1.0 under the two-point line: friction 1.048 and 1.087, inertia doubled 1.096, cable efficiency 0.90 gives 1.080, turn off by 2 to 8 degrees 1.05 to 1.09. adr-0009 says the rated-voltage boundary is provisional and a lower bus voltage is expected; a lower bus voltage can only raise u. The package reports all of this. It still labels A5 "promising", which only holds for a case the evidence itself calls fragile.
3. **The rotation unit's ratio is not placed.** The scorer takes the AK10-9 V3 at 6.70:1 (direct 4.74, which fails) or, under the chart, the AKE90-8 at 3.55:1. F places only an AK80-64 can of 98 x 62 mm on the thigh axis, with no reduction stage. The proposal's argument that a unit on the thigh axis drives rotation "without a transmission" contradicts the 6.7:1 that L needs. The chart-boundary rotation unit is a third AKE90-8 can (107.5 x 43.5), which F never places. The ticket asks for every transmission element as a primitive, and none is placed (C23 admits this). A carrier body (owner `carrier`) is also not one of the ticket's two owners; it is checked against the rigid union of pelvis and thigh skin over all poses, which is the stricter reading.
4. **Joint sphere.** The 45 mm radius is a design value. C22 shows slack of +5.99, +4.06 and -1.90 mm at 35, 45 and 55 mm, so F for the one fitting pack hinges on it.
5. **Held-out subjects.** With AB14 or AB15 left out, the ratios chosen from the other 16 put that subject's fastest samples beyond the no-load speed: 2 of 17 subjects (12 percent) give a non-finite row, so the bare optimum does not generalise to the cohort's fastest walkers. C14 reports this accurately. It means 0.957 is a fit to this dataset's extremes.
6. **No circularity found** in the L scoring itself: demand and capability are independent, and the holdout is a genuine out-of-sample test of the ratio and turn choice. Factors are applied as in adr-0009 D4 (1.5 / 1.5 / 1.0 / 1.25) in `rows.py`; T_rep = T_cont and T_mom = T_pk are the D6 defaults.
7. **K definition.** K as the package computes it follows the ticket text (row-scaled sigma_min = 0.633). The unscaled ratio of smallest to largest singular value is 0.468 at -27 degrees, below 0.5. This is not the ticket's definition, but it shows that K is not generously met. The turned mechanism's rotation axis travels 151 degrees against the model's 89.
8. **Frozen and negotiable items.** The hip joint centre stays at the base commit's 56.94 mm (adr-0047's 43.47 mm is run only as the `r0047` reservation variant). The actuator family crossed from AKH70 to AKE90-8: C4 costs it (mass 1.4 kg, 107.5 x 43.5, speed row), and the AKH70-48 and AKH70-16 fail by 4.85 to 5.26. The sagittal-basis crossing is run both ways (C17). The T_rep default is respected and a bench T_rep of 62 to 71 N m is reported.
9. **Citation.** Ratios, efficiency 0.95 (cable) and the 0.9 speed margin are `[design]` in the package. The 590-pose sampling and the 3 mm verification spacing are the engine's choices and are stated.
10. **C2** rests on a run whose files are not in the package. The argument offered (method A's hip torque comes from the leg below and the foot force, so a joint-centre shift leaves it unchanged) is doubtful: moving the hip centre changes the lever arm of the knee and foot reaction about the hip, and the effect could be several N m at the large knee forces. I cannot check it.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Demand file recomputes to the stored values; 29 tests pass, including the 18-of-18 match to `gait_extract.json`. |
| C2 | untested | The what-if export is not in the package; the stated argument is doubtful (lever arms change with the hip centre) and cannot be rerun. |
| C3 | upheld | `study_load.py direct` rerun is identical: AKE90-8 2.15 / 2.38, AKH70-48 1.82 / 1.88 with speed row 1.69. |
| C4 | upheld | Sweep rerun reproduces the `t_cont/x1` rows for all 25 units (AKE90-8 1.299 / 0.831 / 0.468, AK10-9 V3 2.433 / 1.635 / 0.901, AKH70-16 4.855, AKH70-48 5.257). |
| C5 | upheld | The chart image reads 172 rpm at zero torque, 97 rpm at 108 N m and 54 rpm at 170 N m; the rated-point test passes. |
| C6 | weakened | Model-axes 1.283 / 1.434 and the pair rows are consistent with my reruns, but the three- and four-unit and AK10-9 rows come from `candidates.py` searches (two seeds), which I did not rerun. |
| C7 | upheld | Chain tests pass; my own `chain.solve` run gives identity at zero turn and the stated angle ranges at -27 degrees. |
| C8 | weakened | Best turn -27 degrees, 0.957 and 1.123 reproduce for the final points, but the 5-degree scan itself was not rerun, and the 0.957 is a bare optimum with the speed row at 0.97 to 0.985 (see Finding 2). |
| C9 | upheld | Independent sigma_min over 590 poses: 0.633 at -27, 0.668 at -25, 1.0 at 0; angle ranges match. |
| C10 | upheld | `final --boundary chart` rerun reproduces rows and the 1.35 percent and 0.32 percent exceedance. |
| C11 | upheld | Both final files reproduce at 1e-6, including all sensitivities: 1.026 two-point and 1.235 chart at the margin. |
| C12 | upheld | `needed --boundary chart` rerun reproduces the stored file with zero differences; 1.127 and 1.237 x T_cont match 62 and 68 N m. |
| C13 | untested | The coupled searches (30 min) and families were not rerun; the 3 x 3 result is self-described as unconverged. |
| C14 | upheld | Holdout files re-read: 15 of 17 finite, medians 0.82 and 0.99, AB14 and AB15 at 1e6; the script was not rerun. |
| C15 | weakened | The menu numbers reproduce in `final`, but the 6.7:1 and 3.55:1 ratios have no placed element and the chart choice is a third AKE90-8 can that F never places. |
| C16 | upheld | The `reported` block in both final reruns matches; mass 2.8 kg plus 0.94 / 1.40, cable tension 2.5 and 3.0 kN at 45 mm. |
| C17 | untested | The `dataset_direct_fe` needed runs were not rerun; the 1.086 two-point sensitivity inside `final` reproduces. |
| C18 | upheld | Test suite (11 fit tests) passes; fit verification of stored packs reproduces to 0.001 mm. |
| C19 | upheld | Probe values re-read; the reserved file shows module 2 at (86, -84, -57) with a 90 mm cylinder, consistent with a negative reserved term at every sphere radius. |
| C20 | weakened | The PC placement verifies (+4.056 mm, m_F 9.16); the claim "fits" is for cans and a design-radius sphere only, with no rotation-ratio stage, no cable or pulley, and a sphere that fails at 55 mm. The other packs were not reverified. |
| C21 | weakened | The `tp` complete-hip value reproduces (-5.30, m_F 0.20); the claim itself flags it as unconverged to a few millimetres and a search value rather than a bound. |
| C22 | weakened | The three-unit and sphere-radius results are first-stage searches that I did not rerun; the 35 mm and 55 mm numbers are taken as stored. |
| C23 | weakened | "Promising by the ticket as written" for A5 fails on F as written (-5.3 to -6.9 mm against the reservation, m_F 0.20), and L at 0.957 is a bare optimum that tips over 1.0 under every perturbation and under the vendor chart (1.123); the package's own strict reading says open, and that is the one I support. |
