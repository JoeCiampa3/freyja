# Memo 134: the quiet-standing knee angle from the Camargo static trials

STATE: base f591db0e2991 | brief architecture sha256:1b95d98f2eda, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4371/4383 | dirty yes (this memo, uncommitted)

## Decision summary

- **What this is.** How bent each Camargo subject's knee reads in the dataset while standing still, from the 17 raw static IK trials (one per subject), beside that subject's knee at 1.4 m/s from memo 131. The question is whether memo 131's walking knee (5 to 10° more flexed than textbook) reflects an offset. Nothing is corrected. File: `sim/benchmarks/walk_static_knee.json`.
- **The prompt's stop rule fired, so this memo draws no conclusion** on offset versus real flexion and makes no recommendation on subtracting. Three standing knees are outside −2 to 15°:
  - AB15's right knee reads **−2.1°** and its left **23.6°**, in its one trial (`static_01`). Its hips read −21.1° and +18.1°, so this is not a feet-together stance; it looks like a split stance or an IK failure. AB15 is also one of memo 131's two "offset" subjects.
  - AB21's right knee reads **16.1°** (`static_01`). That 25 s trial is also the only one that drifts past 2° peak to peak (2.18° right, 2.17° left).
- **How bent a standing knee reads.** The right knee's median is **9.3°** (interquartile range 6.5 to 12.0°; all 17 range from −2.1 to 16.1°). The left knee's median is 7.3° (5.2 to 9.2°). For reference, the controller holds Freyja's standing knee at 3.6 to 4.2° against a gate line of 5°.
- **Hips and ankles at the same time.** Hip flexion median **0.6°** (−2.4 to 1.9°), ankle dorsiflexion median **9.8°** (8.3 to 13.6°), pelvis anterior pitch median −0.2°. Across subjects the standing knee correlates with the ankle (r = 0.44, or **0.81 without AB15**) and weakly with the hip (0.58, or **0.19 without AB15**). The without-AB15 values are post hoc.
- **The straightest stance knee at 1.4 m/s, less each subject's standing knee.** Median **1.9°** in each subject's own walking (interquartile −0.7 to 3.5°, range −4.7 to 8.7°), against memo 131's 10.3° unscaled. Scaled to Freyja's leg: median **0.5°**, mean 1.0 ± 3.8°, against memo 131's band mean of 9.8°. Six of 17 subjects walk straighter than they stand. Heel strike less standing: median 6.9°, against 15.5° unscaled in memo 131.
- **The dataset already ships this subtraction.** Its readme calls `ik_offset` "Inverse kinematics with angles relative to the angles found during the static pose". In 13 of 17 subjects, `ik − ik_offset` on the first treadmill trial is exactly the static mean (residual 0.0000°). In AB07, AB08, AB13 and AB16 it is not (residuals 2.24, 3.47, 0.11 and 1.31°).
- **Decisions for you:**
  1. *AB15 and AB21.* Recommended: keep all 17 and read medians, with AB15 listed as not standing still. Without AB15 the standing median is 9.4° and the median difference 1.3°; without both it is 9.3° and 1.9°.
  2. *Whether to draw the conclusion and whether to subtract.* That is yours to authorise after decision 1. The numbers are in the file.
  3. *`sim/local_config.json`.* Its `camargo_raw_dir` names the old machine's path, which does not exist on this PC. The archives are in the migrated `camargo_raw_dir` folder on this PC's second drive, and I used `CAMARGO_RAW_DIR` for this session only. Recommended: point the key there, or move the archives (only you edit that file).
- **What would change this.** A knee angle from the static markers, using the hip centre, `R_Knee_Lat` and `R_Ankle_Lat` (lateral markers only), would not depend on OpenSim's knee zero. It would separate a model offset from a bent stance, which these joint angles cannot. A second static trial per subject would show how repeatable the 9.3° is; there is only one.

## What was built

| | What | Checked against |
|---|---|---|
| T1 | `sim/scripts/gait_static.py` (`extract [--write]`, `figure --out`), `tests/test_gait_static.py`, `sim/benchmarks/walk_static_knee.json`, its CONVENTIONS.md row, `docs/memos/memo134-assets/standing_knee.png` | 12 offline tests on synthetic static tables with known answers, 1 on the tracked `walk_kinematics.json` (the sign check) and 2 on the raw archives, all passing. The tracked file reproduces a fresh build byte for byte, and the PNG is byte-identical across two renders. |
| T2 | this memo | |

**A script of its own, not a `static` subcommand of `gait_kinematics.py`.** The prompt left the place to memo 131's code, which made the same choice for the same reason: `gait_kinematics.py`'s own bytes are in `walk_kinematics.json`'s inputs hash, so editing it would have made that locked file stale. `gait_static.py` imports `ingest_camargo` (`raw_dir`, `read_table`) and `gait_spatiotemporal` (rounding, attribution), and changes neither.

**The walking values are memo 131's own numbers, read from `walk_kinematics.json`.** For each subject they are `subjects.<s>.unscaled.1.4` and `scaled.1.4`: `knee_stance_min_deg`, `knee_hs_deg` and `knee_swing_peak_deg`. They are not re-derived. That file's bytes are in this file's inputs hash, and `test_gait_kinematics.py`'s reproduction test guards it against a fresh build.

**The file** carries `generated_by`, `inputs`, `input_files` (repo-relative), `dataset_manifest_sha256`, the sign rule, the thresholds and the definitions. `inputs` is a sha256 over the script, `ingest_camargo.py`, `gait_spatiotemporal.py`, the ingest spec, the manifest, `walk_kinematics.json`, the mapping and the sorted sha256 of every raw trial read. Keys are sorted, every float is rounded to 4 decimals, and the file has no timestamp, absolute path or commit. It is 1,884 lines.

## Method

- **Trials.** For each subject in `data/camargo2021/ingest_spec.yaml`, every zip member matching the ingest's own pattern `/static/ik/*.mat` is read with `ingest_camargo.read_table`. Each subject has exactly one. Each trial's sha256 equals the manifest's `files_sha256["<subject>/<stem>/ik"]` for all 17 (`static_ik_in_manifest: true`). That proves these are the files the ingest hashed for its static pelvis numbers. The archives were only read.
- **Signs.** Each angle is the mapping's sign times the dataset channel (`camargo_mapping.yaml`):
  - Knee: −1 × `knee_angle_{r,l}`.
  - Hip: +1 × `hip_flexion_{r,l}`.
  - Ankle: +1 × `ankle_angle_{r,l}`, dorsiflexion positive. The mapping's −3.4° Freyja-foot offset is not applied: these are the dataset's own zeros.
  - Pelvis anterior pitch: −1 × `pelvis_list`, the mapping's `pelvis_pitch`.

  The sign check the prompt asked for: with the same −1, every subject's 1.4 m/s swing peak comes out positive, at 61.7 to 73.5° (median 68.7°). A test bounds it to 45 to 85°.
- **Per trial**, over every frame: mean, SD (ddof 0, the spread within the trial), peak-to-peak, minimum and maximum. The duration is the last time stamp minus the first. A subject's standing value is its mean over trials, here the single trial.
- **Differences**: the straightest stance knee and the heel-strike knee at 1.4 m/s, each less the subject's standing right knee. They are given unscaled (the subject's own walking) and scaled to Freyja's leg. The standing angle is a constant of the subject, so it is subtracted from both unchanged.
- **Across subjects**: median, quartiles (numpy linear), IQR, minimum, maximum, mean and sample SD.
- **Context checks, reported only:**
  - The dataset's `ik_offset` static trial: its channel means are all 0.0000 in all 17 subjects.
  - On each subject's first treadmill trial: max |(ik − ik_offset) − static mean| over the seven channels.
  - The Pearson r across subjects of the standing right knee with the standing hip, ankle, pelvis and left knee. I added the correlation before seeing any number; the without-AB15 values were added after.

## Numbers

Per subject (deg, flexion and dorsiflexion positive). The walking columns are at 1.4 m/s, each subject's own (unscaled), from memo 131. "Straightest − standing" is unscaled.

| subject | knee R | knee L | hip R | hip L | ankle R | ankle L | pelvis | trial (s) | knee R ptp | straightest | heel strike | swing peak | straightest − standing | heel strike − standing |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AB06 | 13.78 | 4.92 | 4.95 | −0.63 | 13.65 | 11.29 | −0.23 | 2.0 | 1.69 | 9.10 | 13.60 | 69.0 | −4.68 | −0.18 |
| AB07 | 9.56 | 7.10 | 0.60 | −0.65 | 9.58 | 7.10 | 0.76 | 2.2 | 0.49 | 13.01 | 16.63 | 73.5 | 3.45 | 7.07 |
| AB08 | 8.88 | 10.35 | 2.15 | 3.93 | 8.35 | 9.86 | −0.06 | 1.6 | 0.31 | 11.66 | 15.80 | 66.7 | 2.78 | 6.92 |
| AB09 | 10.33 | 8.87 | 1.90 | 0.84 | 9.36 | 9.30 | −0.10 | 3.1 | 0.19 | 13.55 | 15.03 | 68.6 | 3.23 | 4.70 |
| AB10 | 6.04 | 1.62 | 1.68 | −0.18 | 7.54 | 5.59 | 0.54 | 1.5 | 0.11 | 10.44 | 21.02 | 69.1 | 4.40 | 14.98 |
| AB11 | 11.89 | 8.79 | −4.23 | −3.85 | 14.52 | 12.36 | −6.36 | 2.2 | 0.64 | 9.76 | 24.02 | 69.4 | −2.13 | 12.13 |
| AB12 | 8.59 | 5.28 | −5.94 | −6.68 | 9.83 | 8.09 | 0.33 | 2.5 | 0.14 | 7.93 | 15.67 | 70.7 | −0.65 | 7.08 |
| AB13 | 3.20 | 8.44 | 4.50 | 4.67 | 6.61 | 12.02 | 4.97 | 2.1 | 0.23 | 7.83 | 14.54 | 66.7 | 4.63 | 11.33 |
| AB14 | 9.28 | 9.18 | 1.16 | 1.52 | 13.37 | 12.01 | 2.02 | 15.5 | 1.17 | 9.07 | 15.14 | 69.9 | −0.21 | 5.86 |
| **AB15** | **−2.12** | **23.65** | −21.06 | 18.05 | 15.04 | −3.79 | −6.35 | 1.9 | 0.36 | 6.57 | 12.57 | 61.7 | 8.69 | 14.69 |
| AB16 | 7.82 | 5.18 | −1.43 | −2.58 | 9.73 | 7.74 | −1.99 | 1.8 | 0.62 | 13.35 | 15.11 | 68.7 | 5.53 | 7.29 |
| AB17 | 12.90 | 6.40 | −2.39 | −5.48 | 18.40 | 14.78 | −5.67 | 2.8 | 0.57 | 13.53 | 17.42 | 70.9 | 0.63 | 4.52 |
| AB18 | 2.83 | 1.03 | −2.44 | −4.35 | 6.61 | 6.23 | −0.61 | 2.3 | 0.22 | 4.68 | 9.10 | 64.8 | 1.85 | 6.27 |
| AB19 | 12.42 | 10.95 | −6.26 | −5.22 | 16.41 | 11.78 | −1.01 | 3.4 | 0.24 | 8.50 | 12.13 | 70.8 | −3.92 | −0.29 |
| AB20 | 12.02 | 7.31 | 0.97 | −0.30 | 11.57 | 8.47 | −3.22 | 2.7 | 0.25 | 12.66 | 16.97 | 63.4 | 0.64 | 4.95 |
| **AB21** | **16.08** | 13.37 | 9.13 | 9.33 | 13.42 | 12.99 | 1.65 | 25.3 | **2.18** | 14.27 | 15.43 | 63.5 | −1.81 | −0.65 |
| AB23 | 6.46 | 4.30 | −1.90 | −3.68 | 8.34 | 7.86 | −3.98 | 20.8 | 0.74 | 9.12 | 13.43 | 65.6 | 2.66 | 6.98 |

Across the 17 subjects:

| | median | IQR | min | max | mean ± SD |
|---|---|---|---|---|---|
| standing knee, right | **9.28** | 6.46 to 12.02 | −2.12 | 16.08 | 8.82 ± 4.55 |
| standing knee, left | 7.31 | 5.18 to 9.18 | 1.03 | 23.65 | 8.04 ± 5.14 |
| standing knee, right minus left | 2.46 | 1.46 to 3.30 | −25.77 | 8.85 | 0.78 ± 7.50 |
| standing hip flexion, right | 0.60 | −2.44 to 1.90 | −21.06 | 9.13 | −1.09 ± 6.49 |
| standing ankle dorsiflexion, right | 9.83 | 8.35 to 13.65 | 6.61 | 18.40 | 11.31 ± 3.55 |
| standing pelvis anterior pitch | −0.23 | −3.22 to 0.54 | −6.36 | 4.97 | −1.14 ± 3.11 |
| straightest stance knee, 1.4 m/s, unscaled | 9.76 | 8.50 to 13.01 | 4.68 | 14.27 | 10.30 ± 2.81 |
| **straightest − standing, unscaled** | **1.85** | −0.65 to 3.45 | −4.68 | 8.69 | 1.48 ± 3.51 |
| **straightest − standing, scaled to Freyja** | **0.48** | −1.60 to 3.27 | −5.58 | 8.68 | 1.00 ± 3.76 |
| heel strike − standing, unscaled | 6.92 | 4.70 to 7.29 | −0.65 | 14.98 | 6.69 ± 4.66 |
| heel strike − standing, scaled | 7.00 | 5.09 to 8.07 | −0.15 | 16.81 | 7.02 ± 4.82 |

The scaled straightest knee before subtraction is 9.82 ± 2.97, memo 131's band mean.

**Sensitivity to AB15 and AB21** (post hoc, after the stop rule showed them; all 17 / without AB15 / without both):

| | all 17 | without AB15 | without AB15, AB21 |
|---|---|---|---|
| standing knee R, median | 9.28 | 9.42 | 9.28 |
| straightest − standing, unscaled, median (mean) | 1.85 (1.48) | 1.25 (1.03) | 1.85 (1.21) |
| straightest − standing, scaled, median (mean) | 0.48 (1.00) | 0.43 (0.52) | 0.48 (0.73) |
| r, standing knee R with ankle R | 0.44 | 0.81 | 0.84 |
| r, standing knee R with hip R | 0.58 | 0.19 | −0.12 |
| r, standing knee R with knee L (all 17) | −0.19 | | |

**Trials.** One static trial per subject; no subject has none. Durations are 1.5 to 3.4 s for 14 subjects, and 15.5 s (AB14), 20.8 s (AB23) and 25.3 s (AB21) for the other three, all at 200 Hz. The knee's SD within a trial is 0.02 to 0.48°. Only AB21 drifts past 2° peak to peak (2.18° right, 2.17° left); the next largest is AB06 at 1.69°. No trial was dropped.

**Figure.** For each subject, sorted by standing knee: the standing right knee, and the straightest stance knee and heel-strike knee at 1.4 m/s (unscaled). A grey bar joins standing to straightest.

![standing knee beside the walking knee](memo134-assets/standing_knee.png)

## Findings

1. **The stop rule (prompt section 4).**
   - AB15 `static_01`: right knee −2.12°, left knee 23.65°. Its hips read −21.06° and +18.05°, its ankles +15.04° and −3.79°, and its pelvis −6.35° anterior. The right leg reads back and straight and the left forward and bent, which is a split stance or an IK failure, not quiet standing. The trial itself is quiet (right knee ptp 0.36°).
   - AB21 `static_01`: right knee 16.08°, left 13.37°, with 9.1° and 9.3° of hip flexion, over a 25.3 s trial whose knees drift 2.18° and 2.17° peak to peak.

   As instructed, I stopped before concluding whether memo 131's 5 to 10° is an offset, real flexion or mixed.
2. **The dataset's own `ik_offset` is "subtract the static pose", but not for every subject.**
   - Its readme (`data/camargo2021/README (1).txt`, lines 47 to 48) says: "ik_offset - Inverse kinematics with angles relative to the angles found during the static pose. Sampled at 200Hz. (Included in update 4/28/2024)."
   - Every subject's static `ik_offset` trial has channel means of 0.0000.
   - On the first treadmill trial, `ik − ik_offset` equals the static mean exactly in 13 subjects. It differs by up to 2.24° (AB07, `treadmill_01_01`), 3.47° (AB08), 0.11° (AB13) and 1.31° (AB16). For those four, the dataset's offset was taken from something other than the static trial now in the archive. I did not look further.
3. **The OpenSim model** is the Delp et al. gait2392-family 23-DOF model (the credits in `osimxml/AB06.osim`). `knee_angle_r` defaults to 0 with a range of −120 to +10°. The dataset's scripts (`scripts.zip`, `RUN_OSIM.m`) run IK on the static markers with the same scaled model. `data/literature` holds no Camargo paper or data descriptor; the readme and scripts above are the only sources I found on the static pose, and neither describes the pose the subjects took.
4. **`sim/local_config.json`'s `camargo_raw_dir` points at the old machine** (a folder absent here; CONVENTIONS section 9, rule 9). Without `CAMARGO_RAW_DIR` set, `raw_dir()` resolves to a missing folder, and every raw-data test on this PC skips without saying why beyond its reason line. The archives (22 zips, 17 of them in the spec) are in the migrated folder on the second drive.

## Thresholds and choices

- **Drift 2° peak to peak, and the stop band −2 to 15°**: the prompt's numbers, used as given.
- **SD within a trial, ddof 0**: the spread of the trial's frames about their own mean. It is not an estimate from a sample.
- **Quartiles**: numpy's default linear percentiles. With 17 subjects these land exactly on the 5th and 13th of the sorted values. Another convention could move them by up to the gap to a neighbouring value: 6.04 to 7.82° at the right knee's lower quartile, 12.02 to 12.42° at its upper.
- **Rounding**: 4 decimals, as memo 131. That is far below any spread here and keeps the reproduction test exact.
- **Swing-peak sign bound 45 to 85°**: a sign check, several times looser than the 61.7 to 73.5° found, in the same spirit as memo 131's bounds.
- **Synthetic tests**: 1e-12 where the answer is exact. The drift test uses 0.01°, because a sampled sine's peak-to-peak falls short of its amplitude by less than that.

## My mistakes

- I first headed the summary "Summary for Joe", copying memo 131. The app's home page and library read `## Decision summary` (`tools/ui/home.py`, `SUMMARY_HEADING`), so `test_ui_home.py` failed on the memo commit's `fy test`. I renamed the heading. Two things for you: memo 131's summary does not show in the app for the same reason, and the test reports a missing heading as an `IndexError` at `tests/test_ui_home.py:104` rather than as a failed assertion.

- I searched 12 folders before searching whole drives. The archives were in a migrated folder on the second drive, which a drive-wide `dir /s` found at once.
- My first table printout failed: PowerShell 5.1 stripped the double quotes from inline Python code. Scripts in the scratchpad worked.
- Two additions go beyond the prompt, both report-only: the `ik_offset` check and the knee correlations. The without-AB15 sensitivity was chosen after I saw AB15's numbers, and is labelled post hoc wherever it appears.

## Tests

`tests/test_gait_static.py`: 15 passed with the raw archives. That is 12 on synthetic tables, 1 on `walk_kinematics.json` (the swing-peak sign check, which runs anywhere) and 2 on the raw data (the manifest hashes and the reproduction of the tracked file). Without `CAMARGO_RAW_DIR` the 2 raw tests skip.

T1's `fy test` used 4 workers (Fusion was open) with `CAMARGO_RAW_DIR` set. It ran all 241 files and reused none: the variable's hash is in the shared key, so setting it moved every record. The result was 4371 passed, 0 failed, 12 skipped and 5 xfailed, in 1618.6 s. `fy state` after T1 ran 33 files (585 passed, 1 skipped) and reused 3802 tests in 208 files, in 206.3 s, giving the STATE line above (4371 of 4383, 0 failed). The `fy test` before this memo's commit is in that commit's message.
