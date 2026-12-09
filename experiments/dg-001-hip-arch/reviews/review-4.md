# Review 4, dg-001-hip-arch (commit dbc73f61)

Referee: Athena. Scratch copy only. I did not read review-1 to review-3 or any notes. Judged against `docs/briefs/daedalus/dg-001-hip-arch.md`.

## What I ran

| Check | Result |
|---|---|
| `pytest experiments/dg-001-hip-arch/tests` | 31 passed, 14 s |
| `study_load.py demand` | recomputed `demand.json`; every statistic equals the stored file. Only an added `boundary` key differs. |
| `study_load.py direct` | recomputed; 25-unit screen equal (AKE90-8 2.1488 flexion, 2.3831 adduction; AKH70-48 recurring peak 1.82 / 1.88 with speed row 1.69). The stored file differs only by a `boundary` key. |
| `study_turned.py final` and `final --boundary chart` | byte-identical `turned_final.json` and `turned_final_chart.json` (pair 0.957 and 1.123 bare; 1.026 and 1.235 with margin; every sensitivity row). |
| `study_turned.py holdout --boundary chart` | byte-identical `turned_holdout_chart.json`. |
| K, independent | I recomputed the singular floor from `chain.solve` as the inverse (actuator-to-hinge) map with columns normalised, which is the ticket's wording, and also as the row-normalised hinge-to-actuator map. Both give 0.633 at -27, 0.581 at -30, 0.490 at -35, 0.535 at +25 and 1.0 at zero turn. A row-normalised inverse gives 0.655, so the ticket's reading cannot move the verdict. |
| Fit verification of the stored placements | re-verified at the package's verification sampling: A5 pack +4.056 mm, `m_F` 9.156 (stored 4.057, 9.157); with reservation at r0047 -10.413, `m_F` 0.718; at base -9.960, `m_F` -0.801. |
| Reservation geometry (C19, C23) | by hand from `data/envelope/reserved/pelvis.yaml` and `hip_registration.json`: HJC at z = -98.06 in the pelvis frame, module 2 at z = -57 with length 81.5, so its bottom face is at -97.75 (0.31 mm above the HJC). Module 2 is 29.1 mm ahead and 3.4 mm inboard of the HJC, which is inside its 45 mm radius. A joint at the HJC therefore lies under the module's footprint and inside its 5 mm clearance. Holds without any sphere radius. |
| Scorer fidelity | `rows.py` applies the adr-0009 D4 balance factors 1.5 / 1.5 / 1.0 / 1.25, T_rep = T_cont for geared units, T_mom = peak, and a torque-only factor on the boundary. This matches the ticket. |
| Catalog dimensions | AKE90-8 107.5 x 43.5 mm, 1.4 kg, 55 / 170 N m, 120 / 210 rpm: equal to the entry. |
| Chart read | I opened the AKE90-8 chart image. The speed trace reads about 175 rpm at 0, about 130 at 55 N m, about 97 at 108 and about 54 at 170, matching C5's numbers within a pixel. |

I did not rerun the 15 to 30 minute searches (`sweep`, `candidates`, `scan`, `needed`, `coupled`, `frameless`, fit searches). Those claims rest on stored results that I only checked for internal consistency with `summary.py`.

## Findings

1. **Headline by the ticket is correct.** The ticket's F includes clearing `reserved/pelvis.yaml`. The geometry shows that no hardware at the HJC can do so. The best-found A5 layout is -9.96 / -10.41 mm on that term. The package states this and does not call A5 promising. It also labels its F verdict for A5 as a reading with the reservation removed, which is not the ticket's. I agree with that labelling.
2. **A5's F evidence is narrower than the ticket's F.** The 45 mm joint sphere is a [design] primitive not in the ticket. It is the binding term (pair, +4.06 mm), and the result flips at 55 mm (-1.90). The carrier is a third owner the ticket does not name. No ratio stage, pulley, cable, bearing or structure is placed, although the ticket asks for each transmission element as a primitive. The package states all of this (C20, C22, C23). So `m_F` 9.16 and "fits" hold only for cans plus sphere. The reported F is a necessary condition, not a verdict.
3. **L is open, not promising, and the package says so.** The ticket-conforming number (two-point line, frozen T_rep, A_filtered) is 0.957 only at a bare optimum with the fastest sample on the boundary (speed row 0.973 / 0.985). It reaches 1.026 with a 0.90 speed margin, a [design] margin the ticket does not have. The chart boundary gives 1.12 to 1.29. Under the ticket's own rule, the bare 0.957 is the value that counts and that is what the package headlines. The bare optimum is in-sample on ratio and turn. C14's leave-one-out shows the turn is stable (16 of 17 folds under the two-point line), but held-out chart values reach 1.22 and two subjects (AB14, AB15) go past zero-torque speed with ratios from the other 16. This is disclosed.
4. **C5's wording is half-true.** "The chart is slower than the line through the table points" holds at low torque (172 against 210 rpm at zero) but not at the rated point, where the chart is faster (about 132 rpm against the table's 120 at 55 N m). The numbers quoted are correct. In the operating band (about 40 N m at the unit) the two boundaries differ by about 3 percent, so the large chart/two-point gap (1.12 against 0.96) is driven mostly by the zero-torque end that the fastest samples sit on. The chart is read for two units only, and the AKE90-8 calibration is typed and checked only by reading the axis labels, not by the printed rated point (the printed-rated-point test is for the AK10-9 V3).
5. **The efficiency of 0.95 for a cable stage and 0.9025 for two stages in C24 are [design] and tagged as such.** Frameless kits are not a ticket candidate: the gear stage is not placed or scored, so C24 is correctly labelled a route, not a result.
6. **Frozen items.** T = 5 mm, sizing speeds, adr-0009 factors, D6 defaults, hip centre and limits are respected. T_rep what-ifs are labelled and never used as verdicts. The actuator family and sagittal basis are run both ways. Both are costed in the text.
7. **C2 is not reproducible from the package.** The package says so. The code argument (retarget uses the hip midpoint as root reference, `retarget.py` `root_ref = "hip_midpoint"`) is consistent with my reading of the source, but I have no run. Treated as untested.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | reran `demand`: all 17 per-speed statistics equal the claim and the stored file; 31 tests pass including the 18-value record check |
| C2 | untested | the package concedes the evidence files are absent; only a code argument (root_ref = hip_midpoint) which I read but did not run |
| C3 | upheld | reran `direct`: AKE90-8 2.1488 / 2.3831 recurring peak; AKH70-48 1.82 / 1.88 with speed row 1.69 |
| C4 | untested | 15 minute sweep not rerun; stored values consistent with summary, and the AKE90-8 turned-scan model-axes numbers (1.283 / 0.823 / 0.465) match |
| C5 | weakened | chart numbers read off the image match, but "slower than the line" is false at the rated point (about 132 against 120 rpm) and the AKE90-8 axis calibration lacks the printed-rated-point check |
| C6 | untested | 25 minute candidate search not rerun; only the one-per-hinge 1.283 / 1.434 matches reruns of the scan values |
| C7 | upheld | chain tests pass; my K recomputation uses `chain.solve` and gives the identity at zero turn |
| C8 | upheld | reran `final` for both boundaries: byte-identical, 0.957 / 0.951 and 1.123 / 1.117 at -27, speed fractions 0.973 / 0.985 / 0.996 |
| C9 | upheld | independent recomputation of the singular floor in both directions: 0.633 at -27, 0.581, 0.490, 0.535, 1.0 |
| C10 | upheld | `final --boundary chart` identical: rows 1.123 / 0.858 / 0.242 / 0.743 / 0.230 and strides outside 0.0135 |
| C11 | upheld | `final` reruns identical for margin points 1.026 and 1.235 and every sensitivity row; the margin is a [design] choice and is labelled |
| C12 | untested | `needed` searches not rerun |
| C13 | untested | 30 minute coupling search not rerun |
| C14 | upheld | chart holdout rerun byte-identical (two-point not rerun); wording about AB14 / AB15 matches the stored file |
| C15 | untested | the menu numbers match the `final` rerun (0.912 at 6.70, 0.528 at 3.55), but the rotation pack at +3.11 mm was not rerun |
| C16 | upheld | reported figures (2.8 kg, 113.9 / 135.7 N m, 3.5 W, inertia 0.16 / 0.29) match the `final` rerun's `reported` block |
| C17 | untested | `needed --basis dataset_direct_fe` not rerun |
| C18 | upheld | the 11 fit tests pass; stored placements re-verify to within 0.001 mm |
| C19 | upheld | reservation geometry recomputed by hand: bottom face 0.31 mm above the HJC, HJC under the footprint at 29.3 mm radial distance; sphere overlaps match the stored values |
| C20 | weakened | A5 pack re-verifies at +4.056 mm and `m_F` 9.156, but "fits" covers cans and a [design] 45 mm sphere only, with no ratio stage placed, and flips at 55 mm |
| C21 | weakened | r0047 and base packs re-verify at -10.413 / -9.960 and `m_F` 0.718 / -0.801, but the package itself calls the trunk-arrangement values unconverged and non-monotone |
| C22 | untested | the three-unit packs (25000 evaluations) and the 35 / 55 mm sphere packs were not rerun |
| C23 | upheld | the reservation geometry checks and the verdict follows the ticket's F; the A5 reading with the reservation removed is labelled as the proposal's choice and L is reported open |
| C24 | untested | the 25 minute frameless run was not rerun; the claim is correctly scoped as a route with the gear stage unscored |
