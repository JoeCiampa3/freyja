# dg-003-trunk: Athena review 1

Scratch copy of commit fc774f6. I installed scipy, mujoco, trimesh, shapely, pyyaml and rtree into the system Python. I reran `modes.py`, `run_b1.py`, `search.py fields|s1|s2`, `run_candidates.py` and `run_tube.py` in place. The package data under `package/data/` was therefore overwritten in the scratch copy. Originals are in `scratch_out/data_orig/`. I did not run the pytest suite. I did not fetch Sibson et al.

## Reproduction

- `modes.json`, `candidates.json`, `tube_trade.json`, `search_s1.json` and `search_s2.json` are byte-identical to the committed files after rerun. This confirms the numbers behind a decision (B placement, A mode demand).
- `b1_baseline.json` is NOT identical. The committed file has an older schema: `checks.tube_no_modules` holds `{at_mm, binds, radius_mm: 11.36}` and has no `s4_tube`/`tube` split.
  - C7 cites `checks.tube_no_modules` for the lumbar 28.33 mm. That value is only in the regenerated file, not in the committed file.
  - The values themselves reproduce on rerun (28.33 lumbar, 34.26 with adr-0047). The stale file is a documentation defect.
- Independent check of A: the extract (`sim/benchmarks/gait_extract.json`, `results/1.6/{rigid,counter_rotate}/joints/*/B/peak_torque_nm`) gives rigid p95 119.41 / 113.34 / 21.38 and counter_rotate p95 120.00 / 22.07 / 1.98. The package's recomputed torques match these. The `modes.py` check against the pipeline is real. The pipeline is not an independent source for the new modes, but the kill criterion of the amended P2 (0.01 N m) is met: rigid vs export max 1.5e-5 N m.
- Independent check of B: I wrote `scratch_out/asym.py`. It scans single-module poses on a 10 mm lattice in the thorax, axes x, y and z. Each pose must clear the skin at 5 mm (union field), the shoulder channel at 5 mm, and a 28 mm tube along LJC-TJC-CJC. It then searches for asymmetric triples with pair gap at least 5 mm.
  - 146 single poses pass, and 0 triples exist, symmetric or not. This supports C5's direction without the symmetry restriction. The lattice is coarse and the axes are axis-aligned only.

## Against the ticket

1. **Static rows missing.** The ticket scorer A requires "beside the static rows of `stand_static` and `rom_sweep`". No package script reads `stand_static`, `rom_sweep` or `gait_extract.json` (grep over `package/` finds none). The A2 kill criterion (model standing `lsj_fe` within 2% of 16.15 N m) is not reported as run anywhere in the claims. The gravity means of 17.3 to 18.7 N m are stride means in walking, not the standing check.
2. **No claim states A1 or A2.** The ticket asks which mode v1 walks in and which mode the hardware is sized for. The claims give demand tables only. The decision belongs to the records, which I was not given.
3. **Promising A changed.** The ticket's rule is factored p95 against the module's peak torque (222 N m), and every mode passes it. The package substitutes adr-0009 D4 with T_rep = T_cont = 74 N m. That is the rule adr-0009 itself calls its "heaviest [design] rule". The package discloses this (C16). A decision resting on "no mode passes flexion" (C15) rests on that [design] default, not on the ticket's text.
4. **Pelvis density.** The 1.5 kg/l bar is applied to the worst holding body. This is consistent with the ticket.
5. **Tube and breast cap.** The 28 mm tube is not a ticket gate. It is a [design] keep-out (adopted in B4), so C5 and C6 are conditional on it.
   - The shell itself allows only 11.36 mm radius at the CJC end (binds at (23.4, 0, -0.5)). A "28 mm tube free over the whole line" can therefore never be a real room; the gate only keeps modules out.
   - The ticket's s4 is a scored column, not a gate.
6. **s4 omitted from C3.** C3's thorax candidate has s4 = 0.0 mm (`s4_column.best_min_diameter_mm`): the modules block the whole LSJ-to-CJC vertical column. The pelvis arrangement of C11 keeps 70 mm (30 mm with the lumbar tube). C3 reports its other score values and omits this one.
7. **Frozen items.** The module, the three retarget modes and the extract are untouched. `level` and `sagittal` are new modes, labelled model results, and `retarget.py` is not modified. No sculpt or ADR-0025 centre is moved. The hip x dependence is given for both values (C7, C11). Breast cap: the ticket lists it as negotiable, and the crossing is costed (C10).
8. **C11 caveat.** The vertical midline pelvis module at z = -498.5 has its top at -457.75, 0.14 mm below the lumbosacral plane (-457.61). Feasibility is judged only in neutral pose, per the ticket. The module would nonetheless sit at the plane of a joint that is actuated in gait. The package flags only "crosses the plane" (False).

## Claims

- C1 to C2: rerun reproduces. Harness margins 17.92 / 14.24 against committed 17.0 / 13.5. The 0.74 mm difference is within the proposal's kill tolerance. Thorax module 2 gap -0.20 mm and module 3 gap +0.39 mm to the channel reproduce. The pelvis placement passes gates 1 to 3.
- C3: numbers reproduce (47.97, gap 5.64, channel 28.94, member 13.36, rest density 1.0432). The candidate is feasible under the ticket's gates and "promising" by its B rule. The s4 = 0 omission is above.
- C4: pelvis rest density ranges 1.6953 to 1.8436 over all 38 pelvis-bearing rows, so "1.695 to 1.844" holds. The no-module value is 1.852.
- C5: reproduces (25.65, 17.72, 13.72, 9.72, and no row at R of at least 20). The wording is "mirror-symmetric ... in the search"; my asymmetric scan found no triple. It is conditional on the [design] 28 mm tube.
- C6: reproduces (28.34 mm margin, 6.2 mm channel gap, column 54.0). The channel gap of 6.2 mm sits 1.2 mm over the 5 mm gate, so the result is sensitive to the 1 mm sampling.
- C7: values reproduce on rerun. The committed `b1_baseline.json` does not carry them, so the cited key is stale.
- C8: reproduces (37.70 mm, tube radius -0.71 mm, 12.16 mm with the lumbar tube). The mass argument is 2.8 kg against 2.665 kg sheet mass.
- C9: reproduces (-12.50 and -0.23 mm).
- C10: g0 and g1 rows are equal in every family. Largest cap excess is -18.8 mm. Smallest member radius is 12.43 mm. The cap [design] is permissive by construction (x at or behind the midline front skin), so "never binds" says little about the breast. The tube-trade closest approach of -4.8 mm is not rechecked.
- C11: reproduces (28.71 mm, margin 17.89, 15.33 mm with adr-0047). See caveat 8.
- C12: the hip_cr check is 0.0031 N m max, as claimed. The rigid check is at most 1.49e-5 N m (lsj_lat), not 1.3e-5. This is trivial.
- C13: all stated values reproduce (rigid, hip_cr as "pipeline counter_rotate", sagittal, level at 1.4 and 1.6). The package's own `counter_rotate` decomposition differs slightly (121.4 / 25.4 / 3.4 at 1.6) and is not the one quoted. The "pipeline's counter_rotate" label is accurate.
- C14: terms reproduce (31.5 / 56.8 / 97.0 at 1.4 and 29.8 / 58.8 / 119.4 at 1.6). The p95s of non-additive terms are compared, and "gravity at each frame's orientation" includes the pelvis's pitch posture. "Reaction to pelvis motion" is fair but loose.
- C15: u values reproduce (rigid 2.42 / 2.30 / 0.43; counter_rotate = hip_cr 2.43 / 0.45 / 0.04; level 1.13 / 0.46 / 0.04). The tail row is at most 0.77 and the thermal row at most 0.74. The verdict rests on the T_rep = T_cont [design] default (item 3). The thermal row uses RMS from the recomputation, with listed assumptions.
- C16: 0.81 for rigid flexion and a largest of 0.82 reproduce. The factor 3 is 222/74. The level speeds 1.09 / 1.61 / 1.66 against 2.93 rad/s reproduce.
- C17: the differential illustration reproduces (0.68 / 0.65 level, 1.31 / 1.21 hip_cr, 2.02 / 2.08 rigid). It is labelled hypothetical.
- C18: ranges reproduce over the 1285 strides including 0.5 m/s (fe -20.8 to -3.8, lat -8.4 to 10.6, ax -17.1 to 13.5), inside the limits.
- C19: the model side reproduces (level lateral RMS 7.4 / 7.7, rigid 36.1 / 43.6; BW x h arithmetic gives 7.58 and 9.75 N m, flexion 11.9 and 13.0). I did not check the Sibson numbers against the source, which the package itself admits it read through a web fetch and did not check against the PDF. The flexion mismatch (level 22.6 against 13.0) is explained after the fact by the mean offset. Once the mean is removed the RMS is 14.2 N m, so the explanation is plausible but untested.
- C20: by inspection, `stride_series` uses the pelvis motion and the hinge angles only, so the lumbosacral rows do not depend on the hip x. The mode rows were run once, under the committed snapshot. The placement dependence is shown through `stack_for`.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | `run_b1.py` rerun gives 17.92 and 14.24 mm, the inner volumes and the 70.0 column. |
| C2 | upheld | Rerun gives channel gaps of -0.20 and 0.39 mm for the thorax, and the pelvis passes gates 1 to 3. |
| C3 | weakened | Numbers reproduce and the candidate is feasible, but s4 = 0.0 mm (it blocks the whole LSJ-CJC column) and the claim omits it. |
| C4 | upheld | The range is 1.6953 to 1.8436 over all 38 rows, and the no-module value is 1.852. |
| C5 | weakened | `tube_trade.json` reproduces and my asymmetric scan found no triple, but the result depends on the [design] 28 mm tube, which the shell cannot supply near the CJC (11.36 mm). |
| C6 | weakened | Numbers reproduce, but the arrangement is conditional on the [design] tube and the channel gap is 6.2 mm against the 5 mm gate. |
| C7 | weakened | 28.33 and 34.26 mm reproduce on rerun, but the committed `b1_baseline.json` is stale and lacks the cited key. |
| C8 | upheld | Rerun gives 37.70 and 12.16 mm and the mass comparison of 2.8 against 2.665 kg. |
| C9 | upheld | Rerun gives -12.50 and -0.23 mm. |
| C10 | upheld | g0 and g1 rows are equal in every family, the largest cap excess is -18.8 mm and the minimum member radius is 12.43 mm. The cap [design] is permissive by construction. |
| C11 | upheld | Rerun gives 28.71 and 15.33 mm and a margin of 17.89 mm. The module top is 0.14 mm under the lumbosacral plane, which the claim does not mention. |
| C12 | upheld | Checks hold (hip_cr 0.0031 N m). The rigid maximum is 1.49e-5 rather than 1.3e-5, which is immaterial against the 0.01 N m criterion. |
| C13 | upheld | All quoted p95 values reproduce, and rigid and hip_cr match the committed extract's p95 values. |
| C14 | upheld | Gravity, linear and full terms reproduce at both speeds. The wording is loose about posture. |
| C15 | weakened | u values reproduce, but "no mode passes" rests on the [design] T_rep = T_cont default, and the ticket's own rule passes every mode. |
| C16 | upheld | Ticket-rule utilisations of 0.81 and 0.82 and the factor 3 are checked, and the level speeds reproduce. |
| C17 | upheld | The differential values reproduce. It is labelled an illustration. |
| C18 | upheld | Angle min and max over 1285 strides reproduce and sit inside the ranges. |
| C19 | untested | Model RMS reproduces, but the Sibson et al. 2024 values were not checked against the source, and the flexion comparison is explained post hoc. |
| C20 | weakened | By inspection `stride_series` has no hip input, but the mode rows were run only at the committed snapshot, so the independence is argued, not shown. |
