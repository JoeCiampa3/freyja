# Memo 131: human knee, pelvis-height and heel-lift reference for the controller, scaled to Freyja

STATE: base 95ea2592e378 | brief architecture sha256:0253aa703783, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4225/4238 | dirty yes (this memo, uncommitted)

## Decision summary

- **What this is.** Reference bands for the reworked whole-body controller (memos 129 and 129b), which is to stand and step on near-straight legs. They cover knee flexion through the stride, the pelvis's rise and fall, and when the heel lifts, all at 0.5 and 1.4 m/s. They come from the 17 Camargo subjects' right legs on the treadmill, scaled to Freyja's leg (0.806 m) as memo 128 did (Hof 1996). Nothing here passes or fails. File: `sim/benchmarks/walk_kinematics.json`.
- **How straight a human stance knee gets.** The straightest point between loading response and the other foot's heel strike averages **10.8° at 0.5 m/s** (±3.3° SD; band 4.1 to 17.5°) and **9.8° at 1.4 m/s** (±3.0°; band 3.9 to 15.8°). It falls at 39–40 % of the stride. Individual subjects range from 4.7° to 14.3° at 1.4 m/s. Nobody walks with a locked knee, and nobody crouches either. Loading response peaks at 17.5° (0.5 m/s) and 29.0° (1.4 m/s).
- **How far the hips rise and fall, for Freyja.** The pelvis rises and falls **21 mm per step at 0.5 m/s** (±3 mm; band 15 to 27 mm) and **44 mm at 1.4 m/s** (±6 mm; band 31 to 56 mm). That is twice per stride: the low comes 3 % of the stride after each heel strike and the high 29–30 % after it, in mid single support. This is the OpenSim pelvis origin, a point fixed in the pelvis, not the centre of mass. The hip-joint midpoint moves within 1.2 mm of it.
- **When the heel lifts.** The heel rises 10 mm off its flat-foot height at **49 % of the stride at 0.5 m/s**, which is about when the other foot strikes (0.006 before it). At **1.4 m/s it lifts at 34 %**, 0.16 of the stride before the other foot strikes and 0.26 before toe-off. At 0.5 m/s the heel stays down through almost all of single support; at 1.4 m/s it comes up in its second half.
- **How much scaling moved each.** Very little, because Freyja's leg is only 3.8 % shorter than the subjects' mean. Scaled minus unscaled band means: straightest knee −0.47° at 1.4 m/s and +0.06° at 0.5 m/s; pelvis excursion 0.0 mm at 1.4 m/s and −0.6 mm at 0.5 m/s; heel lift −0.002 of the stride at both speeds. The largest shift is in the swing and loading peaks at 1.4 m/s, ±0.6°.
- **Finding 1: Camargo's knee angles sit about 5–10° more flexed than textbook gait.** That holds at heel strike (13–16° against roughly 0–5°) and at the straightest point (10° against roughly 5°). It may be a zero offset in the OpenSim knee and not real flexion. The processed arrays carry no quiet-stand knee angle that would settle it (item 4 of the prompt: not extracted).
- **Finding 2: the heel-lift reference had to change, by your choice.** The heel marker is at its lowest at the instant of heel strike, then climbs 7 mm (0.5 m/s) to 11 mm (1.4 m/s) as the foot rolls flat. Measured from that point, the 10 mm rise is crossed at 9 % of the stride at 1.4 m/s, which is the roll to foot-flat, not heel-off. The band is measured from the lowest point in single support.
- **Decisions for you:**
  1. *Quiet-stand knee.* Recommended: read the `knee_angle` channels of the static IK trials from the raw archives on the main PC (a read-only script, no ingest change). That gives each subject's standing knee, which says how much of finding 1 is offset. Until then, use 9.8° as an upper bound on how straight a human stance knee gets at 1.4 m/s.
  2. *`test_testkit.py` under Python 3.11* (finding 5, item 6): one test uses a Python 3.12 call, so it fails on this PC's 3.11.9 venv. Recommended: guard that probe by Python version rather than move the PC to 3.12, because 3.11.9 is the version the run records name.
  3. *Which point the controller tracks vertically.* Recommended: the pelvis band as delivered. The hip-joint midpoint differs from it by at most 1.2 mm.
- **What would change the conclusion.** A quiet-stand knee of 5° or more would lower every knee number by that much, so the straightest point would become about 5°. A Freyja leg length different from 0.806 m would move the pelvis excursion in proportion. Overground walking may differ from treadmill walking.

## What was built

| | What | Checked against |
|---|---|---|
| 95ea259 | `sim/scripts/gait_kinematics.py` (`extract [--write]`, `figure --which knee\|pelvis --out`), `tests/test_gait_kinematics.py`, `sim/benchmarks/walk_kinematics.json`, its CONVENTIONS.md row, the two figures | 20 offline tests on a synthetic fixture with known answers and 3 real-data tests, all passing; the tracked file reproduces a fresh build byte for byte; each PNG is byte-identical across two renders |
| T2 | this memo | |

**A script of its own, not subcommands of `gait_spatiotemporal.py`.** That script's own bytes are in the inputs hash of `walk_spatiotemporal.json`, so editing it would have left memo 128's file stale, and existing benchmark files are locked. `gait_kinematics.py` imports memo 128's band statistic, Hof scaling, line and piecewise fits, Freyja's leg (`freyja_legs`), rounding, inputs hash, loader and extrapolation guard, and uses them unchanged. The guard runs first: it calls `gait_spatiotemporal.reference` on the same arrays and raises before anything is computed.

**The file** carries `generated_by`, `inputs` (sha256 over this script, `gait_spatiotemporal.py`, `retarget.py`, the manifest, the gait spec, `camargo_mapping.yaml` and the model), the full `dataset_manifest_sha256` and `model_sha256`, and Freyja's L. Keys are sorted, every float is rounded to 4 decimals, there is no timestamp or commit, and each list of numbers sits on one line. That last choice keeps the file at about 8,000 lines, 420 kB; with one number per line it would be about 30,000.

## Method

**Inputs.** The processed arrays `data/camargo2021/processed/<subject>.npz` and the manifest, read as `gait.py` reads them. Nothing was re-ingested. Right limb, every stride the ingest accepted (297 at 0.5 m/s, 469 at 1.4 m/s, 519 at 1.6 m/s), on the ingest's 101-point phase grid from right heel strike. Each quantity is computed per stride, then averaged per subject and speed.

**Signs and the vertical axis.**
- Knee flexion is the mapping's sign (−1) times `knee_angle_r`, read from `camargo_mapping.yaml`. As a check, the swing peak lies above 45° in every AB06 stride, about 25° or more above mid-stance (real-data test).
- The vertical lab axis is read from the mapping (`lab_to_model`'s z row is lab y), so the pelvis channel is `pelvis_ty`. Three independent readings confirm lab y is up, all of AB06 at 1.4 m/s:
  - The two plates' y forces average 1.031 × body weight over the stride, while their x and z forces average 10.9 N and 0.8 N.
  - The centre of pressure's y is exactly 0.000 m with SD 0: the plate surface is one horizontal plane.
  - `pelvis_ty` averages 0.962 m (0.53 of stature) and oscillates twice per stride. `pelvis_tx` swings once per stride by 39 mm, which is the lateral sway. `pelvis_tz` is fore-aft. The heel marker's y comes within 4–30 mm of the plate plane in stance and reaches about 270 mm in swing.

  The first, second and part of the third reading are in `test_lab_y_is_vertical_in_the_real_data`.

**Quantities** (definitions also in the file's `definitions`):
- *Knee.*
  - At heel strike, phase 0.
  - Loading peak: the largest flexion on the grid points in phases 0 to 0.25.
  - Straightest point: the smallest flexion on the grid points from that peak to the last one at or before `contra_hs_phase`. It is flagged when it lands on that last point, because then the window, not the knee, set it. At 0.5 m/s this happens in 26 of 297 strides (the knee is still extending when the other foot lands); at 1.4 and 1.6 m/s, in none.
  - At `toe_off_phase`, linearly interpolated.
  - Swing peak: the largest flexion at or after toe-off.

  Because each point is averaged over strides, the straightest point is the mean of each stride's own minimum. That is why the dot in figure (a) sits below the mean curve at 0.5 m/s (10.8° against about 11.5° for the curve).
- *Pelvis.* Peak-to-peak of `pelvis_ty` within each stride; the curve with each stride's own mean removed; and the phases of the lows and highs. The stride does not quite close: the end height differs from the start by 2.2 mm on average at 1.4 m/s (subject median; at most 5.7 mm). That gap is part of the peak-to-peak as measured, not removed. Because of the per-stride average, the peak-to-peak (43.6 mm at 1.4 m/s) is larger than the mean curve's (about 39 mm in figure b): strides differ in timing, so averaging the curves flattens them.
- *Heel lift.* The phase at which the right heel marker first rises 10 mm above its lowest point in single support (from the other foot's toe-off, `contra_to_phase`, to this foot's toe-off). It is searched forward from that low point and interpolated linearly between grid points, then reported relative to the other foot's heel strike and to toe-off. A stride that never rises raises an error rather than being dropped; none did.

**Scaling** (Hof 1996), as memo 128:
- Per subject, a least-squares straight line against v^ = v/√(gL) over the subject's three speeds, evaluated at Freyja's v^ (0.178 at 0.5 m/s, 0.498 at 1.4 m/s).
- Angles and phases are used as they come out. Lengths (pelvis peak-to-peak and the pelvis curve) are fitted as x/L and multiplied back by Freyja's L.
- Each of the 101 phase points of the knee and pelvis curves is fitted the same way.
- L is 0.491 × stature for a subject and 0.8062 m (hip to ankle) for Freyja.
- **Extrapolation:** Freyja's v^ lies inside the pooled range the subjects walked (0.170 to 0.591), so memo 128's guard passed. At 0.5 m/s three subjects' lines reach slightly below their own slowest v^: AB14 by 3.8 %, AB21 by 2.2 % and AB09 by 0.4 %, the same as memo 128.

**Band**: the mean, the sample SD (ddof 1) and mean ± 2 SD across subjects. It is given for all 17 subjects, without the offset subjects (AB13, AB15) and without the pitch-flagged subjects (AB07, AB12, AB18, AB19), with the lists read from `walk_treadmill.yaml`. The unscaled band (each subject's own mean at the nominal speed) sits beside it.

## Numbers

Scaled band, all 17 subjects: mean ± SD [mean − 2 SD, mean + 2 SD] → unscaled mean. Angles in degrees, phases as a fraction of the stride from right heel strike, lengths in mm.

| | 0.5 m/s | 1.4 m/s |
|---|---|---|
| knee at heel strike | 13.1 ± 3.6 [5.9, 20.4] → 13.1 | 15.8 ± 3.0 [9.9, 21.8] → 15.5 |
| knee loading peak | 17.5 ± 5.2 [7.0, 27.9] → 17.4 | 29.0 ± 4.1 [20.9, 37.1] → 28.4 |
| at phase | 0.125 ± 0.051 | 0.119 ± 0.010 |
| **knee straightest in stance** | **10.8 ± 3.3 [4.1, 17.5] → 10.7** | **9.8 ± 3.0 [3.9, 15.8] → 10.3** |
| at phase | 0.393 ± 0.062 | 0.398 ± 0.018 |
| knee at toe-off | 46.0 ± 5.6 [34.8, 57.2] → 45.9 | 46.8 ± 4.2 [38.5, 55.2] → 47.3 |
| knee swing peak | 59.7 ± 4.7 [50.2, 69.2] → 59.5 | 67.3 ± 2.7 [61.8, 72.7] → 67.8 |
| at phase | 0.737 ± 0.020 | 0.706 ± 0.009 |
| toe-off phase | 0.664 ± 0.018 → 0.666 | 0.603 ± 0.006 → 0.600 |
| contralateral heel strike | 0.496 ± 0.006 | 0.499 ± 0.004 |
| **pelvis rise and fall per stride (mm)** | **20.6 ± 3.0 [14.6, 26.6] → 21.2** | **43.6 ± 6.2 [31.2, 55.9] → 43.6** |
| pelvis low, after the heel strike before it | 0.031 ± 0.015 | 0.033 ± 0.015 |
| pelvis high, after the heel strike before it | 0.299 ± 0.020 | 0.289 ± 0.013 |
| **heel lift (10 mm)** | **0.490 ± 0.025 [0.441, 0.540] → 0.493** | **0.339 ± 0.044 [0.251, 0.426] → 0.340** |
| heel lift minus contralateral heel strike | −0.006 ± 0.026 | −0.160 ± 0.044 |
| heel lift minus toe-off | −0.174 ± 0.026 | −0.265 ± 0.045 |

**Unscaled, 1.6 m/s** (not a target, for reference): straightest knee 9.3°, pelvis 50.5 mm, heel lift 0.312.

**Per subject, straightest knee, unscaled** (deg), 1.4 m/s: AB06 9.1, AB07 13.0, AB08 11.7, AB09 13.6, AB10 10.4, AB11 9.8, AB12 7.9, AB13 7.8, AB14 9.1, AB15 6.6, AB16 13.4, AB17 13.5, AB18 4.7, AB19 8.5, AB20 12.7, AB21 14.3, AB23 9.1. That is 9 of 17 subjects below 10°. At 0.5 m/s the range is 2.5° (AB18) to 15.3° (AB07), with 7 of 17 below 10°.

**Exclusion sets**, scaled band mean (all / without offset / without pitch-flagged):

| | straightest knee (deg) | pelvis (mm) | heel lift |
|---|---|---|---|
| 0.5 m/s | 10.81 / 10.82 / 11.40 | 20.6 / 20.5 / 20.3 | 0.490 / 0.492 / 0.487 |
| 1.4 m/s | 9.82 / 10.10 / 10.41 | 43.6 / 42.9 / 43.4 | 0.339 / 0.339 / 0.330 |

**Sensitivities** (all subjects, scaled band mean):

| | 0.5 m/s | 1.4 m/s |
|---|---|---|
| heel lift at 5 mm / **10 mm** / 20 mm | 0.448 / **0.490** / 0.527 | 0.289 / **0.339** / 0.389 |
| heel lift, 10 mm from the lowest point over all of stance (the literal reference) | 0.327 ± 0.118 | 0.089 ± 0.053 |
| hip-joint midpoint rise and fall in place of the pelvis origin (mm) | 20.0 ± 3.1 | 44.8 ± 6.4 |
| piecewise linear in place of the line: straightest knee, pelvis, heel lift | 10.74°, 20.7 mm, 0.491 | 10.09°, 43.1 mm, 0.337 |

Every 5 mm of rise threshold moves the heel lift by about 0.04–0.05 of the stride. The line's residual at 1.4 m/s (measured minus line, subject mean) is +0.43° for the straightest knee, −0.0011 L (−0.9 mm) for the pelvis and −0.003 for the heel lift. The curvature memo 128 found is here too, but small: the piecewise fit moves the straightest knee by 0.27°, against a band SD of 3.0°.

**Figures.** (a) Knee flexion over the stride: the scaled band (mean ± 2 SD) with its mean in blue, the unscaled mean dashed in orange, and stance (heel strike to the scaled mean toe-off) shaded:

![knee flexion over the stride](memo131-assets/knee_flexion.png)

(b) Pelvis height about its stride mean, in mm scaled to Freyja, same layout:

![pelvis height over the stride](memo131-assets/pelvis_height.png)

## Findings

1. **The knee curve sits about 5–10° more flexed than textbook gait.** At heel strike it reads 13.1° (0.5 m/s) and 15.8° (1.4 m/s); the straightest point reads 10.8° and 9.8°. From memory (not re-read for this memo), textbook values are roughly 0–5° at initial contact and roughly 5° at the straightest point (Perry & Burnfield; Winter; Kadaba et al. 1990). The swing peak (67.3° at 1.4 m/s) is at the high end of the usual 60–65°. The shape and timing agree with the textbooks: loading peak at 12 %, straightest at 40 %, swing peak at 71 %. A uniform offset, from the OpenSim knee's zero or the marker set, would explain the gap, but this data cannot separate an offset from real flexion. The prompt's trigger ("never below 10°") is not met: the 1.4 m/s band mean is 9.8°, and 9 of 17 subjects are below 10°.
2. **Read literally, "lowest stance height" measures the foot rolling flat, not heel lift.** The posterior heel marker is at its lowest at heel strike and climbs, on average, 7.0 mm (0.5 m/s; subjects 1.3 to 10.8 mm) and 11.2 mm (1.4 m/s; 1.2 to 14.5 mm) by single support. It sits behind the pivot as the foot rotates down about the heel. From that low point the 10 mm rise is crossed at 0.089 ± 0.053 of the stride at 1.4 m/s, inside loading response, and the 0.5 m/s result scatters (SD 0.118). I asked you; you chose the lowest point in single support. That reference is set by force-plate events, not by the heel data, and the 10 mm rise stayed as chosen. The literal version is kept in the file as the `stance_reference` sensitivity.
3. **The pelvis's lowest and highest phases are bimodal across subjects** when taken as a stride phase. The lows fall at 0.00–0.07 for some subjects and at 0.50–0.56 for others; the highs at 0.27–0.31 or 0.76–0.82. The two steps are near mirror images, and which one dips deeper differs by subject. Measured from the heel strike before each one, they are tight: low 0.031–0.033, high 0.289–0.299. The per-step per-stride lows in the file (`pelvis_right_step_low_phase` and the others) scatter widely (SD 0.12) because the low region is flat across double support. Use the after-heel-strike numbers.
4. **The pelvis peak-to-peak scales to Freyja unchanged at 1.4 m/s** (43.6 mm scaled and unscaled). Two effects cancel. Freyja's shorter leg shrinks every length by 3.8 %. But at the same belt speed her v^ is higher than the subjects', and pelvis excursion over leg length rises with v^.
5. **Setup on this machine** (prompt section 0):
   - (1) The tree was clean. `main` was at 71414ba, equal to `origin/main` after a fetch, and the branch was made from it.
   - (2) `.venv` (Python 3.11.9) matches `requirements.txt` in every pinned package. It also has `Pygments 2.21.0`, which `requirements.txt` does not list (probably pulled in by pytest); I left it.
   - (3) All 17 `<subject>.npz` files are present, and every subject and speed's stride count equals the manifest's (1,285 strides). `processed/` also holds an `ankle_lat/` folder of older npz files, which nothing here reads.
   - (4) `fy envelope cache pull` restored envelope-cache-a7afe1727753, 10 files, 266.8 MB.
   - (5) This PC has 16 GB of RAM, a 19.9 GB commit limit and 6 logical CPUs. The first `fy test` (default worker count) was killed partway when VS Code ran out of memory. The second, with 4 workers, ran every file (no records on this machine). It got 4131 passed and 12 failed, with 8 errors, in 233 files over 1567 s. In 8 of the 11 failing files the failure was `MemoryError` or a broken process pool: the envelope and shoulder rebuilds each allocate hundreds of MB and overran the commit limit four at a time. The 6 timeouts in `test_workbench.py` came in the same window. Rerunning the failed files with 2 workers cleared all of them except `test_envelope_arm_independence_mutation.py` (a 690 MiB allocation, again `MemoryError`) and `test_testkit.py` (item 6). The final run's numbers are in the T1 commit message. None of these files reads anything this work changed.
   - (6) **`tests/test_testkit.py::test_the_os_path_and_pathlib_existence_functions_are_probes_recorded_with_whether_the_path_exists` fails under Python 3.11.** It calls `pathlib.Path.exists(follow_symlinks=False)` and lists `is_junction`, and both exist only from Python 3.12. This PC's `.venv` is 3.11.9, which is also the Python the CONVENTIONS run-record example names. The cloud runs 3.13. So the test fails on main wherever the venv is 3.11. I left it alone (outside this brief). The fix is either to guard the two probes on `sys.version_info` or to pin the venv to 3.12 or later. Which one is your call, since it decides the supported Python.

## Thresholds and choices

- **Heel rise 10 mm**, chosen and written into the module docstring before any lift was computed. Optical marker noise on a treadmill is of order 1 mm. The posterior heel marker also moves a few mm in flat stance as the heel pad loads and the foot rolls. 10 mm is about ten times the noise, above that motion, and small against the heel's rise by toe-off (AB06's mean heel is 228 mm up at 60 % of the stride at 1.4 m/s). 5 and 20 mm are the sensitivity, as the prompt asked.
- **Heel reference: the lowest point in single support.** Joe's choice after the first build (finding 2), not mine.
- **Loading window 0 to 0.25** and the **stance window from the loading peak to `contra_hs_phase`**: the prompt's definitions. All extremes are taken on grid points, so phases have 0.01 resolution. Toe-off and heel lift are interpolated.
- **Per stride, then the subject mean**, for every scalar. The global low and high phases are the exception: they come from the subject's mean curve, since a per-stride global extreme would flip between the two steps.
- **Rounding**: 4 decimals: 0.0001° and 0.1 mm. That is far below any band SD and keeps the reproduction test exact.
- **Synthetic tests**: 1e-12 where the answer is exact, and 2e-4 where values rounded to 4 decimals are compared.
- **Real-data test bounds**: plate forces within 5 % of body weight, with x and z under 3 %. Pelvis height between 0.45 and 0.65 of stature, since a hip-height point is 0.53 (Winter). Heel within 40 mm of the plate plane. A swing peak above 45° and 25° above mid-stance. Each bound is several times looser than the measured value (1.031, 0.53, 4–30 mm, about 69°), because the tests check axes and signs, not magnitudes.

## My mistakes

- **I started the first `fy test` with the default worker count on a 16 GB machine**, and VS Code was killed for running out of memory partway through (the module write in flight was lost, not partly applied). Even 4 workers overran the commit limit. On this PC the heavy envelope files need 2 workers, and the arm-independence mutation test needs 1.
- **My first heel-lift test assumed the wrong physics.** It modelled a heel marker that settles *down* after heel strike, so it "counted from the lowest point" correctly in a world where the real marker does the opposite. The real data showed the marker rising 7–11 mm as the foot rolls flat (finding 2). The test now models the real behaviour.
- **I guessed an unscaled spread (> 0.05°) in a synthetic test** instead of working it out. At 0.5 m/s the four synthetic legs spread v^ by only 0.015, which gives 0.04°. The test now computes the exact expected SD.
- **I wrote a diagnostic `heel_settle_m` that measured the wrong thing** (heel-strike height above the stance minimum: about 0, since the minimum is at heel strike). I replaced it with `heel_climb_to_flat_m`, the single-support low minus the heel-strike height.
- **The global pelvis low and high phases went into the first build** even though I expected them to be bimodal. The after-heel-strike versions were added after I saw the spread. They re-express the same extremes and change no other number.

## Tests

`tests/test_gait_kinematics.py`: 23 passed (20 on the synthetic fixture, 3 on the real arrays; the tracked-file test passed against them). The `fy test` numbers for T1 are in its commit message: three passes at 4, 2 and 1 workers, for the memory reasons in finding 5. `fy state` after T1 (1 worker) ran 32 files: 648 passed, 1 failed (the `test_testkit.py` test of finding 5, item 6) and 1 skipped. It reused 3593 tests in 201 files, taking 824.5 s, and gave the STATE line above (4225 of 4238). The `fy test` before this memo's commit is in that commit's message.
