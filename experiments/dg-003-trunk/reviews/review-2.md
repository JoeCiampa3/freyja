# dg-003-trunk: Athena review 2

Scratch copy of commit 55e2c94. System Python already had scipy, mujoco, trimesh, shapely, pyyaml and rtree. Originals of `package/data/` were copied to `scratch_out/data_orig/` before any rerun. I did not read branches, notes, responses or history. I tried to open Sibson et al. (nature.com) and the proxy refused the host (HTTP 403), so no source was checked.

## Reproduction

Everything the package ships was rerun in place: `modes.py`, `run_b1.py`, `search.py fields|s1|s2`, `run_candidates.py`, `run_tube.py`, `check_fine.py`, and `pytest experiments/dg-003-trunk/tests` (17 passed in 10 s).

- `candidates.json`, `tube_trade.json`, `search_s1.json`, `search_s2.json`, `fine_check.json` and `b1_baseline.json` are byte-identical to the committed files. The round-1 defect is fixed: `b1_baseline.json` now carries `checks.tube_no_modules.skin_radius_lumbar_mm` = 28.33 and `..._adr0047_predicted` = 34.26, as C7 cites.
- `modes.json` differs only at the 1e-6 to 1e-7 N m level (floating-point noise in the `own_*` and `peak_*` fields; I diffed every leaf). Every number the claims quote is unchanged. Rigid-vs-export max is 1.49e-5 N m (lsj_lat), hip_cr-vs-hip-export max 0.00305 N m (lsj_lat), extract check 0.00027 N m. These match C12 and C22.
- `check_fine.py`: largest coarse-vs-fine channel-gap difference 0.008 mm, no gate-3 verdict changed (C6).

## What I checked against the ticket

1. **Objective and parameters.** The scorer's A rows (p95 and max of the stride peak, p95 speed, power, static rows, adr-0009 factor 1.5) are all present. The static rows that review 1 found missing are now in C21 (`stand_static` 16.15 N m reproduced by inverse dynamics at 16.154, `rom_sweep` 78.05 / 48.66 / 0.06 read from `ENVELOPE.md`). The B module is the file's (90 x 81.5 mm, 1.4 kg, 5 mm). Gates 1 to 3 are applied with the committed caches. The s1 to s4 values appear in the claims. s5 (centre-of-mass shift) is in `candidates.json` but in no claim (for example the C11 pelvis arrangement moves the pelvis's centre of mass by about 18 mm forward and 16 mm down at first order), and s6 is reported only as "cap never binds" (C10). Neither is a gate.
2. **A1 and A2 are now answered (C25, C26).** The ticket's own Promising A (1.5 x p95 against the 222 N m peak) is passed by every mode, and Disproven A (unfactored p95 above 222) by none (C16). So the ticket's thresholds do not discriminate between modes. The package separates modes by adr-0009's rule with T_rep defaulted to the continuous rating, which adr-0009 D6 itself calls a [design] default, and says so (C15). That is honest, but both mode answers rest on that default and on a judgement.
3. **Circularity.** C12 and C22 check the package's torque recomputation against the pipeline's own exported torques for the two modes the pipeline holds. That is a check of the code, not of the new modes, and the package says so. The new `level` and `sagittal` modes have no independent check except the Sibson comparison (C19), which I could not verify.
4. **Frozen items.** The reservation module, `retarget.py`, the extract, adr-0025's SJC, ball and D8(a) channel, and adr-0040's sculpt stance are untouched. No file outside the package is edited. The sizing proposal in C26 names a mode that is not one of the three frozen modes. It leaves `retarget.py` unchanged and marks the result provisional, so it does not cross the frozen list, but it asks for the frozen mode set to be extended.
5. **hjc_x.** Placement results are given for both values where they depend on it (C7, C9, C11). C20 covers the torque rows.
6. **Citations.** The 28 mm tube, the breast cap and the 1.5 kg/l density bar are tagged [design]. The Sibson numbers are the only external citation (not checked, see C19).

## Points that decide claims

- **C3 (round 1 weakened).** The reworded claim now states s4 = 0.0 mm and the tube clearance of -29.89 mm. Reproduced: `s4_column.best_min_diameter_mm` = 0.0, `tube.module_radius_full_mm` = -29.89, `module_radius_lumbar_mm` = 51.89, margin 47.97, pair gap 5.64, channel 28.94, member 13.36, thorax rest density 1.0432.
- **C6.** Reproduces (28.34 mm margin, column 54.0, channel gap 6.20 mm confirmed at 0.02 mm sampling). The claim does not itself say the pelvis then carries 1.8328 kg/l (above the ticket's 1.5), but C4 states that every pelvis-bearing arrangement fails the bar and the 1.83 is inside its stated 1.695 to 1.844 range. No arrangement in this claim is "promising" by Promising B, and the package says so in C4.
- **C5 and the asymmetric case.** Review 1's asymmetric lattice scan found 0 triples under the 28 mm tube, so the symmetric restriction does not carry C5. It remains conditional on the [design] 28 mm tube, and the claim says so, including that the shell alone allows only 11.36 mm at the CJC end.
- **C15, C16.** The u values reproduce (rigid 2.42 / 2.30 / 0.43; counter_rotate 2.43 / 0.45 / 0.04; level 1.13 / 0.46 / 0.04). The claim now states that "flexion needs more than one unit" is exactly as strong as the T_rep default, and gives the vendor T_rep (83.2 N m for level flexion, 180.0 for counter_rotate) at which it flips. The ticket-rule values (0.81, largest 0.82) and the factor 222/74 = 3.0 reproduce.
- **C20.** `shift_root` shifts the pelvis origin by the rigid-body relations and the rerun gives a largest p95 change of 1.155 N m over rigid and level at three speeds. It covers `rigid` and `level` only (not counter_rotate, level_g80 or level_g50). It is a first-order stand-in for the retarget rerun, as the claim says, and the retarget rerun (memo 104) does not exist. The claim is worded to that limit.
- **C21.** Standing 16.154 vs 16.15 N m (0.023 %, against the 2 % kill criterion), thermal 0.27, ROM holds 1.32 / 0.82 / 0.00 of the continuous rating and 0.35 / 0.22 of the peak. All reproduce. The "largest sustained flexion load in the repo" is true of the rows in `ENVELOPE.md` and `DIGEST.md` that I searched; I did not search other files.
- **C23.** The 80 % and 50 % sensitivity rows reproduce (62.9 / 29.6 / 5.0 and 82.2 / 59.2 / 11.0). It is a sensitivity, not a controller model, and the claim says so. What it does not bracket is the human-like trunk. The repository's own `first_harmonic` reference (`retarget.py` T3c.2 defaults: trunk-to-pelvis amplitude ratio 0.63 roll and 0.76 yaw at 1.6 m/s, phase lag 116 and 65 degrees) means the trunk keeps most of the pelvis's oscillation, and `ENVELOPE.md` gives it a lateral p95 of 38.0 N m (max 80.0) at 1.6 m/s. That is 1.7 times the level mode's 22.7 and 1.7 times counter_rotate's 22.1, and the `level_g80` margin case (29.6) does not cover it.
- **C25.** The numbers it cites reproduce. Its reasons are: (a) rigid at 2.42 / 2.30 on adr-0009's [design] rule, which the ticket's own rule does not support (rigid passes at 0.81); (b) the lateral RMS match to the human value, which rests on the unchecked Sibson numbers (C19); (c) first_harmonic is "a reference, never a headline" (true, `retarget.py` line 68). It also does not restate that counter_rotate leaves flexion at u = 2.43, the same as rigid (C15, C24). It is labelled a judgement and it is one, but two of its three supports are untested or rest on a [design] default.
- **C26.** The level-mode numbers reproduce (55.5 / 22.7 / 2.1; 62.9 / 29.6 / 5.0 at 80 %), and C24's logic holds: sagittal 55.4 vs rigid 119.4 changes only the flexion hinge. Problems for using it as a sizing row: level is a feed-forward mode with perfect tracking and zero delay that holds the trunk at the stride-mean orientation, which is not human-like. Its flexion RMS is 22.6 N m, 1.7 times the Sibson value, by the package's own C19; its hinge flexion swings -20.8 to -3.8 degrees, which the package does not compare with a human lumbar range; and the repo's human-like reference lateral demand (38.0 N m) is above the level row and above the 80 % margin case. The claim is labelled provisional and gives the fallback (counter_rotate 120.0 / 22.1 / 2.0), which is what the ticket's frozen modes support, so a reader can see the weakness. But the primary recommendation sits on the least-supported number in the package.
- **C24.** "64 N m of the 119.4 is the cost of pitching the trunk" is a difference of two p95s (119.4 - 55.4 = 64.0). C14 says p95s of different series do not add, but here the two series differ in one hinge's rule only, so the difference is a fair comparison. Upheld.

## Not claimed but in the ticket

Part C (hand-over) is in `package/HANDOVER.md` and `data/handover/`, not in `claims.md`. The ticket asks for centres and axes "in the workbench frame and in the mesh frame". The package gives the oracle frame (x from the mesh hip line, z from the CJC plane) and the workbench frame (oracle + (hjc_x, 0, cjc_z)) as Fusion parameter expressions; I found no coordinates in the raw MakeHuman mesh frame, though `handover.py` can write the skin and shell meshes in workbench coordinates. HANDOVER says nothing has been opened in Fusion. I did not test the import.

## Questions a check would settle

- Does `level` flexion hold when the hinges follow a human-like fraction of the pelvis's motion (gain 0.63 and 0.76 with the repo's lags) instead of 80 % and 50 % at zero lag? That is the `first_harmonic` input run through the package's `modes.py`; it needs no new data.
- Does Sibson's Table 4 (L5/S1, 1.35 and 1.65 m/s) say 0.007 (0.002) and 0.009 (0.003) lateral and 0.011 (0.003) and 0.012 (0.003) flexion? Opening the PDF settles C19. Also, is the model's RMS taken over all strides compared with an RMS of an ensemble-averaged curve? The two differ by the inter-stride variance.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | `run_b1.py` rerun is byte-identical: volumes 14.4780 / 4.0228 / 5.1244 l, column 70.0, margins 17.92 and 14.24 mm. |
| C2 | upheld | Rerun gives channel gaps -0.20 and +0.39 mm for the committed thorax placement and gates 1 to 3 passed for the pelvis one; byte-identical `b1_baseline.json`. |
| C3 | upheld | `candidates.json` byte-identical on rerun: margin 47.97, pair gap 5.64, channel 28.94, member 13.36, density 1.0432, and the reworded claim now states s4 = 0.0 mm and tube -29.89 / 51.89 mm. |
| C4 | upheld | Pelvis rest density over the 38 rows is 1.695 to 1.844 and 1.852 with no module; rerun is byte-identical. |
| C5 | upheld | `tube_trade.json` byte-identical (47.97, 25.65, 17.72, 13.72, 9.72, nothing at 20 mm or more); wording states the [design] tube, the symmetric search and the 11.36 mm shell limit. |
| C6 | upheld | Margin 28.34, column 54.0, channel gap 6.20 mm at 0.02 mm sampling (largest coarse-to-fine difference 0.008 mm, no verdict changed); the 1.83 kg/l pelvis density is in C4's range. |
| C7 | upheld | Regenerated `b1_baseline.json` carries `skin_radius_lumbar_mm` 28.33, `skin_radius_full_mm` 11.36 and the adr-0047 prediction 34.26; the stale-key defect is fixed, and the stack reproduction test passes. |
| C8 | upheld | Rerun (byte-identical): abdomen single module 37.70 mm, tube radius -0.71, 12.16 mm with the lumbar tube; 2.8 kg against 2.665 kg sheet mass. |
| C9 | upheld | Joint-coaxial pair -12.50 mm and -0.23 mm (adr-0047) in the byte-identical `candidates.json`. |
| C10 | upheld | `[g0_ticket]` and `[g1_cap_member]` rows are equal per family, largest cap excess -18.8 mm, lowest member radius 12.43 mm; the cap is permissive by construction and the claim says what it shows. |
| C11 | upheld | Margin 17.89 mm, joint-line clearance 28.71 mm (15.33 mm with adr-0047), column 30.0 mm and the 0.14 mm top-face caveat all in the rerun; density 1.6994 is in C4. |
| C12 | upheld | Rigid vs export max 1.49e-5 N m (claim 2e-5 at most), hip_cr vs hip export 0.00305 N m (claim 0.0031); both under the 0.01 and 0.1 N m criteria. |
| C13 | upheld | All p95s reproduce (rigid 119.4 / 113.3 / 21.4; hip_cr 120.0 / 22.1 / 2.0; sagittal 55.4 / 113.8 / 21.5; level 55.5 / 22.7 / 2.1); rigid and hip_cr also equal the committed extract's p95. |
| C14 | upheld | Gravity, +linear and full p95s reproduce at both speeds (31.5 / 56.8 / 97.0 and 29.8 / 58.8 / 119.4), and the claim now says the three figures do not add. |
| C15 | upheld | u = 1.5 x p95 / 74 reproduces (2.42 / 2.30 / 0.43; 2.43 / 0.45 / 0.04; 1.13 / 0.46 / 0.04), the T_rep default is disclosed, and the flip values 83.2 and 180.0 N m are 1.5 x 55.5 and 1.5 x 120.0. |
| C16 | upheld | Ticket-rule utilisations 0.81 and largest 0.82 reproduce, the factor is 222/74 = 3.0, and level p95 speeds 1.09 / 1.61 / 1.66 rad/s against rated 2.93 reproduce. |
| C17 | upheld | Differential illustration reproduces (0.68 / 0.65 level; 1.31 / 1.21 counter_rotate; 2.02 / 2.08 rigid) and is labelled an illustration of adr-0009 D2. |
| C18 | upheld | Hinge angle extremes over 1285 strides reproduce from `modes.json` and sit inside the model ranges. |
| C19 | untested | The model RMS side reproduces (level lateral 7.4 / 7.7, rigid 36.1 / 43.6, level flexion 23.0 / 22.6), but nature.com refused the proxy (HTTP 403), so I could not check any Sibson value; the flexion excess is explained by a hypothesis the package says it does not test. |
| C20 | upheld | `shift_root` rerun gives largest p95 change 1.155 N m over rigid and level; the claim's limits (first-order stand-in, memo 104 not done, two modes only) are stated. |
| C21 | upheld | Standing lsj_fe 16.154 vs 16.15 N m (0.023 %), lateral 0.08 and axial 0.02, ROM holds 78.05 / 48.66 / 0.06 read from `ENVELOPE.md` and the thermal ratios 1.32 / 0.82 / 0.27 all reproduce. |
| C22 | upheld | Largest difference of any p95 or max against `gait_extract.json` over 18 rows is 0.00027 N m. |
| C23 | upheld | 80 % row 62.9 / 29.6 / 5.0 and 50 % row 82.2 / 59.2 / 11.0 reproduce, as do the differential values at 80 % (0.75, 0.83) and 50 % (1.18, 1.29); it is labelled a sensitivity. |
| C24 | upheld | hip_cr flexion p95 120.0 vs rigid 119.4 with p95 speed 0.00 rad/s, sagittal 55.4; the 64 N m is a comparison of two modes differing in one hinge's rule. |
| C25 | weakened | The cited numbers reproduce, but rigid's rejection rests on adr-0009's [design] T_rep default (the ticket's rule passes rigid at 0.81), the human-RMS support rests on unchecked C19, and flexion stays at u = 2.43 under counter_rotate. |
| C26 | weakened | Level-mode numbers reproduce, but the row is an ideal feed-forward mode with flexion RMS 1.7 times human, and the repo's human-like reference (`first_harmonic`, lateral p95 38.0 N m at 1.6 m/s) is 1.7 times the level row and above the 80 % margin case (29.6). |
