# dg-003-trunk: Athena review 3

Scratch copy of commit 508aeee. System Python had numpy, scipy, mujoco, trimesh, shapely and pyyaml; `contourpy` is missing, so `handover.py` stopped at its section step (`ModuleNotFoundError`) and I did not regenerate the section outlines. I did not read branches, notes, responses or history. Originals of `package/data/` were copied to `scratch_out/data_orig/` before any rerun. nature.com and crossref.org are refused by the proxy (HTTP 403), so no external source was checked.

## Reproduction

Rerun in place: `modes.py`, `run_b1.py`, `search.py fields|s1|s2`, `run_candidates.py`, `run_tube.py`, `check_fine.py`, and `pytest experiments/dg-003-trunk/tests` (17 passed in 9.9 s).

- `b1_baseline.json`, `search_s1.json`, `search_s2.json`, `candidates.json`, `tube_trade.json` and `fine_check.json` are byte-identical to the committed files. `data/handover/` is unchanged (the partial `handover.py` run did not alter it).
- `modes.json` differs only in noise: the largest leaf difference over every numeric key is 3.8e-6 N m (`peak_max_nm`, 0.5 m/s). No quoted number moves.
- I read the claim numbers against `modes.json` / `candidates.json` for C13 to C27 (p95s, u values, ticket-rule values, level_g80 / level_g50 / fh_level rows, the Sibson-comparison statistic, angle extremes and swings, s5 rows, static rows). All match the claims' wording.

## Checks against the ticket

1. **Parameters and thresholds.** B uses the file's module (90 x 81.5 mm, 1.4 kg, 5 mm), the committed caches and gates 1 to 3; s1 to s6 are all reported (s5 now in C27). A uses the extract plus the static rows. Both ticket thresholds (Promising A and Disproven A) are passed or not hit by every mode (C16), so they do not discriminate between modes. The package separates modes on adr-0009 with T_rep defaulted to the continuous rating, which adr-0009 D6 calls a [design] default, and says so (C15).
2. **Promising B is met by no candidate.** Every arrangement using the pelvis has a rest density of 1.695 to 1.844 kg/l against 1.5 (C4). The all-thorax arrangement (C3) has density 1.043 kg/l and clears gate 3, but leaves a column of 0.0 mm and sits on the sculpt-stance joint line; the C6 arrangement has the pelvis at 1.83 kg/l. The package reports these costs; it does not claim a "promising" B candidate. The deferral trigger is neither claimed met nor refuted; this is left to Joe, and the package states the trades.
3. **Circularity.** C12 and C22 test the code against the pipeline's own exported torques for rigid, counter_rotate and first_harmonic. None of those moves the flexion hinge, so the `level` / `sagittal` / `fh_level` flexion rows have no independent check except the Sibson table (C19), which I could not open. This is the weakest part of the package and C26 says so.
4. **Frozen items.** No file outside the package differs by anything I can see; the module, `retarget.py` modes, extract, adr-0025 SJC and D8(a) channel and adr-0040 sculpt stance are used as given. C26 names a sizing row from modes that are not one of the three frozen modes (level, level at 80 %, `fh_level`). It marks this provisional and gives the frozen-mode fallback, so no frozen wall is crossed, but the hardware recommendation rests on a mode v1 cannot walk in as `retarget.py` stands.
5. **hjc_x.** Placement rows are given for both values (C7, C9, C11); the torque rows by C20 (largest p95 change 1.155 N m, a first-order stand-in; retarget rerun not done).
6. **Citations.** [design] tags are present for the 28 mm tube, the cap and the 1.5 kg/l bar. The only external number set is Sibson et al. Table 4, still unchecked by me.

## Points that decide claims

- **C19 untested.** The model side reproduces exactly (level lateral 6.8 (1.3) / 6.8 (1.0), flexion 22.1 (6.3) / 21.5 (5.5); first_harmonic lateral 11.2 (2.3) / 13.4 (2.9); rigid 34.1 (6.4) / 40.7 (7.9)). The human side (7.6 / 9.7 lateral, 11.9 / 13.0 flexion, 6.5 / 7.6 axial) I could not verify (HTTP 403). The claim itself says the author alone read the table. The statistic is now the table's own (per-subject RMS of the ensemble mean), which fixes the pooled-versus-ensemble objection of review 2.
- **C25 weakened.** Numbers reproduce (rigid lateral 113.3 vs 22.1 N m, RMS 43.6 vs 8.0, thermal u 0.74 vs 0.14, ticket-rule 0.77 vs 0.15). But the choice of counter_rotate rests on (a) a [design] T_rep default that the ticket's own rule does not support (every mode passes), and (c) the unverified C19. It is labelled a judgement and the flexion caveat (u = 2.43, same as rigid) is now stated. The recommendation also does not reconcile with C26: v1 walks in a mode whose flexion hinge carries 120.0 N m p95 (counter_rotate, pitching with the pelvis), while C26 sizes the hardware on 62.9 N m flexion from a pitch-holding mode v1 does not have. If A1 is followed and A2 sized on C26's primary row, the flexion hinge in the walking mode runs at 120.0 / 62.9 = 1.9 times the sizing row (u 2.43 on one AKH70-48). The package does give the fallback row (120.8 / 38.0 / 5.4), but A1 and the primary A2 answer are not consistent with each other.
- **C26 weakened.** Round 3 fixed the lateral and axial rows (38.6 and 5.9 from `fh_level`, covering the repo's human-like reference 38.0). Flexion stays the least supported number: a model-only row (`level_g80` 62.9; `level` 55.5; `fh_level` 57.3), an RMS 1.7 to 1.9 times the one human table (and 2.4 times for rigid / counter_rotate flexion mean-curve RMS: 31.1 against 13.0), no human-like pitch row, no independent check. The sizing row is also a maximum taken over three differently constructed modes, which is a hybrid that no single mode realises. Labelled provisional; I weaken it for the incoherence with C25 above and the missing check.
- **C23 upheld.** 80 % and 50 % rows and `fh_level` reproduce (57.3 / 38.6 / 5.9; p95 hinge speeds 1.09 / 1.87 / 1.46 rad/s). Labelled a sensitivity.
- **C18 upheld.** Level-mode extremes (flexion -20.8 to -3.8 over all three speeds including 0.5; -20.2 to -4.5 at 1.6) and swings (6.1 / 6.9 flexion, 12.4 / 13.7 lateral, 16.6 / 19.3 axial at 1.4 / 1.6) reproduce; rigid swing is 0.0. The claim's range is the union over 0.5, 1.4 and 1.6 m/s.
- **C27 upheld.** `s5_com` in `candidates.json`: C3 thorax (-1.7, 0.1, 1.4); C6 pelvis (9.1, 0.0, -5.3) and thorax (-1.2, 0.1, 5.6); C11 pelvis (18.3, 0.1, -15.9); committed pelvis (24.3, -0.1, -18.3); committed thorax (-3.7, 0.3, 9.3). The "41 to 62 mm forward, 36 to 41 mm below" range reproduces (41.3 to 61.7; 35.7 to 41.3).
- **C28 weakened.** The ticket asks for module centres, axes and joint points "in the workbench frame and in the mesh frame". The package's "mesh frame" is the envelope cache frame (x from the hip line, z from the CJC plane), which is the oracle frame, not the raw MakeHuman export frame; the claim states this. The `Value` column matches `hjc_x` / `hjc_z` / `cjc_z` plus the stated constants (the `hjc_z` and `cjc_z` bases are consistent to 0.006 mm; I could not regenerate the section outlines for lack of `contourpy`). Nothing was imported into Fusion, so the hand-over is untested by its consumer. The meshes (`trunk_skin.obj`, `trunk_shell.obj`) are listed as "project files, not in the repo".
- **C5, C6 conditionality.** C5 depends on the [design] 28 mm tube and on a mirror-symmetric search; the asymmetric scan of review 1 found nothing under the 28 mm tube, so it holds as written.

## Questions a check would settle

- Does Sibson et al. Table 4 read as C19 states (needs a host this environment cannot reach)?
- Is the flexion hinge's torque under a real pitch-holding mode close to 55 to 63 N m? Needs the retarget change out of scope here (`sim/scripts/retarget.py`) and the Camargo strides on the PC.
- Does the section generation and Fusion parameter import in `handover.py` run on a machine with `contourpy` and Fusion?

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | `run_b1.py` rerun byte-identical: volumes 14.4780 / 4.0228 / 5.1244 l, column 70.0, margins 17.92 and 14.24 mm. |
| C2 | upheld | Channel gaps -0.20 and +0.39 mm for the committed thorax modules reproduced; pelvis passes gates 1 to 3. |
| C3 | upheld | `candidates.json` byte-identical: margin 47.97, pair gap 5.64, channel 28.94, member 13.36, density 1.0432, column 0.0, tube -29.89 / 51.89. |
| C4 | upheld | Pelvis rest density 1.695 to 1.844 over the rerun rows and 1.852 with no module. |
| C5 | upheld | `tube_trade.json` byte-identical (47.97, 25.65, 17.72, 13.72, 9.72, nothing at 20 mm or more); wording states the [design] tube. |
| C6 | upheld | Margin 28.34, column 54.0, channel gap 6.20 mm; `check_fine.py` rerun gives the same 0.008 mm maximum difference, no verdict changed. |
| C7 | upheld | `b1_baseline.json` byte-identical; lumbar 28.33, full 11.36, adr-0047 prediction 34.26; stack test passes. |
| C8 | upheld | Abdomen single module 37.70 mm, -0.7 mm tube, 12.16 mm with the lumbar tube; 2.8 kg against 2.665 kg. |
| C9 | upheld | Joint-coaxial pair -12.50 mm and -0.23 mm (adr-0047) in the byte-identical `candidates.json`. |
| C10 | upheld | `[g0_ticket]` and `[g1_cap_member]` rows equal per family; largest cap excess -18.8 mm; tube trade -4.8 mm at 16 mm. |
| C11 | upheld | Margin 17.89, clearance 28.71 (15.33 with adr-0047), column 30.0, top face 0.14 mm below the plane. |
| C12 | upheld | Rigid-vs-export maximum 1.5e-5 N m, hip_cr-vs-hip-export 0.003 N m, both inside the 0.01 and 0.1 N m criteria. |
| C13 | upheld | p95 rows reproduce (rigid 119.4 / 113.3 / 21.4; hip_cr 120.0 / 22.1 / 2.0; sagittal 55.4 / 113.8 / 21.5; level 55.5 / 22.7 / 2.1). |
| C14 | upheld | Gravity, plus-linear and full p95s reproduce at both speeds (29.8 / 58.8 / 119.4 at 1.6 m/s). |
| C15 | upheld | u = 1.5 x p95 / 74 reproduces (rigid 2.42 / 2.30 / 0.43; level flexion 1.13); T_rep default disclosed with flip values 83.2 and 180.0 N m. |
| C16 | upheld | Ticket-rule rigid flexion 0.807, factor 222/74 = 3.0, level p95 speeds 1.09 / 1.61 / 1.66 rad/s reproduce. |
| C17 | upheld | Differential illustration reproduces and is labelled an illustration of adr-0009 D2. |
| C18 | upheld | Angle extremes and p95 swings reproduce from `modes.json` (6.1 / 6.9, 12.4 / 13.7, 16.6 / 19.3 deg); rigid swing 0.0. |
| C19 | untested | Model side reproduces exactly; every human value comes from a source I could not reach (HTTP 403), and the claim says only the author read it. |
| C20 | upheld | `shift_root` rerun gives largest p95 change 1.155 N m over rigid and level at three speeds; first-order limits stated. |
| C21 | upheld | Standing lsj_fe 16.154 vs 16.15 N m (0.023 %), ROM holds 78.05 / 48.66 / 0.06, thermal 0.27, 1.32 and 0.82 reproduce. |
| C22 | upheld | Largest difference against `gait_extract.json` 0.00027 N m (rigid, counter_rotate) and 0.0004 N m (first_harmonic); `modes.json` checks key reproduces. |
| C23 | upheld | 80 %, 50 % and `fh_level` rows reproduce (62.9 / 29.6 / 5.0; 82.2 / 59.2 / 11.0; 57.3 / 38.6 / 5.9); labelled a sensitivity. |
| C24 | upheld | hip_cr flexion 120.0 vs rigid 119.4 with p95 speed 0.00 rad/s; sagittal 55.4, differing from rigid in one hinge's rule only. |
| C25 | weakened | Numbers reproduce, but rigid's rejection rests on adr-0009's [design] T_rep (the ticket's rule passes every mode), support (c) is untested, and the answer is inconsistent with C26's flexion sizing row (120.0 vs 62.9 N m in the recommended mode). |
| C26 | weakened | Rows reproduce, but flexion is model-only with no independent check, 1.7 to 1.9 times the one human RMS, from a pitch-holding mode v1 does not have, and the sizing row is a hybrid maximum over three modes. |
| C27 | upheld | `s5_com` rows reproduce for all five arrangements; the 41 to 62 mm forward and 36 to 41 mm below range holds (41.3 to 61.7; 35.7 to 41.3). |
| C28 | weakened | The "mesh frame" delivered is the cache frame, not the raw MakeHuman frame the ticket's wording points at; `Value` columns match their expressions, but section outlines were not regenerated here and nothing was imported into Fusion. |
