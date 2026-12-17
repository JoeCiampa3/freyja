# Memo 128: human walking timing reference for the controller gates, scaled to Freyja

STATE: base 80ca817af397 | brief architecture sha256:0253aa703783, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4129/4158 | dirty yes (this memo, uncommitted)

## Decision summary

- **What this is.** A reference band for the controller ticket's gates M3 and M4 ("looks human"). It covers cadence, step length, double support and step width at 0.5 and 1.4 m/s, from the 17 Camargo subjects' treadmill strides, scaled to Freyja's leg length (Hof 1996). It decides no pass or fail. File: `sim/benchmarks/walk_spatiotemporal.json`.
- **Freyja's leg against the subjects'.** Freyja's hip-to-ankle length is 0.806 m. The subjects' estimates run from 0.746 to 0.884 m (mean 0.838), so Freyja would be the 4th shortest of 18. Her dimensionless speed v^ is 0.178 at 0.5 m/s and 0.498 at 1.4 m/s. Both are inside the range the subjects walked (0.170 to 0.591), so nothing is extrapolated past the data. At 0.5 m/s, three subjects' fitted lines are extended slightly below their own slowest v^ (AB14 by 3.8%, AB21 by 2.2%, AB09 by 0.4%).
- **The band (all 17 subjects, mean ± SD, mean ± 2 SD in brackets; the subjects' own unscaled mean after the arrow):**

| | 0.5 m/s | 1.4 m/s |
|---|---|---|
| cadence (steps/min) | 79.6 ± 7.0 [65.5, 93.6] → 77.4 | 128.1 ± 5.2 [117.8, 138.5] → 124.1 |
| step length (m, treadmill) | 0.380 ± 0.035 [0.310, 0.450] → 0.390 | 0.657 ± 0.027 [0.603, 0.710] → 0.678 |
| double support (of stride) | 0.339 ± 0.032 [0.275, 0.402] → 0.342 | 0.204 ± 0.014 [0.176, 0.233] → 0.195 |

- **How much scaling moved the band.** At 1.4 m/s, cadence rose 4.0 steps/min (+3.2%) and step length fell 21 mm (−3.1%). At 0.5 m/s the shifts were +2.2 steps/min and −10 mm. These are the size Hof predicts for a leg 3.8% shorter than the mean, since lengths scale with L and frequencies with 1/√L. Leaving out the offset or pitch-flagged subjects moves the band means by at most 1.2 steps/min and 6 mm.
- **Finding 1: the straight-line fit is biased at 1.4 m/s.** I chose the line before looking at residuals, as the prompt asked. At 1.4 m/s the measured double support sits 0.0126 below every subject's line on average, with an SD of only 0.0026 across subjects, so the relation is curved, not noisy. That bias is larger than the scaling effect itself. The 1.4 m/s double support of 0.204 is mostly fit bias. Interpolating piecewise-linearly through each subject's own three points gives 0.195, cadence 127.5 and step length 0.660 m.
- **Finding 2: the stance flags in the processed arrays carry short runs above threshold.** The ingest's contact rule drops them; the flags `gait.py` reads (`fp[..., 6]`) keep them. The worst case is AB21 at 1.4 m/s: 216 runs in 28 strides, which inflate double support read from the flags by 0.156. This deliverable uses the events, so it is unaffected. Whether `gait.py`'s stance-based steps are affected is not measured.
- **Decisions for Joe:**
  1. *The fit form for the 1.4 m/s band.* Recommended: piecewise linear. Freyja's v^ is within 5% of each subject's own v^ at both target speeds, so the band should be the subjects' own values moved along their local slope. A single line drawn through a slow speed and two close fast ones does not do that. I did not switch, because changing a form after seeing its residuals is the tuning rule 3 forbids. Both are in the file.
  2. *Step width (0.157 ± 0.023 m at 1.4 m/s)* is extracted, but it is measured on a split-belt treadmill, where the belt gap can widen the step. Recommended: report it, do not gate on it.
  3. *Memo number.* The prompt assigned 127, but `docs/memos/memo127-body-mesh-skin.md` already exists on `claude/body-mesh` (Checkpoint A, commit 9bd17ec, not yet on main). I used 128. Renaming is one `git mv` if you want 127 or 127b.
  4. *The stance flags (finding 2).* Recommended: a short audit counting the frames where `gait.py` reads a swing-phase flag as stance. That is out of scope here, and the ingest is locked.
- **What would change the conclusion.** A Freyja leg length different from the model's 0.806 m. Each 5% of leg moves cadence about 2.5% the other way. An overground reference instead of a treadmill one would also differ; neither paper here gives that number.

## What was built

| Commit | What | Checked against |
|---|---|---|
| 80ca817 | `sim/scripts/gait_spatiotemporal.py` (`extract [--write]`, `figure --out`), `tests/test_gait_spatiotemporal.py`, `sim/benchmarks/walk_spatiotemporal.json`, its `CONVENTIONS.md` row | 16 offline tests on a synthetic fixture and 1 real-data test, all passing; the tracked file reproduces a fresh build byte for byte (`test_the_tracked_file_reproduces_a_fresh_build`) |
| T2 (the commit carrying this memo) | this memo and `docs/memos/memo128-assets/walk_step_length.png` | the PNG is byte-identical across two renders (sha256 4ab0f6f15e07…) |

**A standalone script, not an `fy gait` subcommand.** `fy gait <spec>` runs the retargeting and inverse-dynamics pipeline over a spec. This extraction needs neither: it reads the ingest's event phases and heel markers and the model's leg once. It follows `spine_loads.py`'s layout: subcommands, a `--write` flag and banner keys. It reads the gait spec only for its speeds and exclusion lists.

**Inputs, as gait.py reads them.** It uses `data/camargo2021/processed/<subject>.npz` and the manifest, with nothing re-ingested. Every quantity comes from arrays the ingest already stores: `duration_s`, `toe_off_phase`, `contra_hs_phase`, `contra_to_phase` and `foot_markers`.

**The file** carries `generated_by`, `inputs` (sha256 over the script, `retarget.py`, the manifest, the gait spec and the model), the full `dataset_manifest_sha256` and `model_sha256`, and Freyja's two leg lengths. Keys are sorted, values rounded to 4 decimals, and there is no timestamp or commit, so a rerun on the same inputs is byte-identical.

## Method

1. **Per subject and speed**, it takes the mean over the strides the ingest accepted (15 to 33 per subject and speed).
   - Stride time: right heel strike to the next right heel strike.
   - Cadence: 120 / mean stride time.
   - Step length: speed × mean step time, which is half the mean stride time. **This is treadmill step length**: the belt speed is the nominal 0.5, 1.4 or 1.6 m/s, and the ingest keeps strides whose plateau is within 0.01 m/s of it with a belt ripple of at most 0.001 m/s. It is not a distance between footprints.
   - Double support: the left toe-off phase plus (right toe-off − left heel strike), all from the force plates at the ingest's 20 N threshold, the same threshold that finds heel strike.
   - Step width: the lab-x distance from the left heel marker at left heel strike to the right heel marker at the two bounding right heel strikes, averaged. Lab x is the subject's right, per `camargo_mapping.yaml`.
2. **Leg length.** For subjects, L = 0.491 × stature (`retarget.SUBJECT_LEG_FRACTION`, Winter). For Freyja, L is hip to ankle at the neutral pose (`retarget.leg_length_ratio`): 0.8062 m.
3. **Scaling** (Hof 1996, Table 1): v^ = v/√(gL), s^ = s/L, w^ = w/L, g = 9.81. Double support is dimensionless, but it still depends on v^, so it is fitted the same way.
4. **Fit**, chosen before any residual was computed: a least-squares straight line per subject for s^, double support and w^ against v^ over that subject's three speeds. I chose it because it is the prompt's default. I also expected it to be adequate, because each target v^ for Freyja lies within 5% of a speed the subject walked (the ratio is √(L_subject/L_Freyja), 0.962 to 1.047). That expectation held at 0.5 m/s and failed at 1.4 m/s (finding 1). The fit is evaluated at Freyja's v^ and converted back with her L. At Freyja's speed, cadence is 60 v/s and stride time 2 s/v.
5. **Band**: the mean across subjects, the sample SD (ddof 1), and mean ± 2 SD. It is given over all 17 subjects, without the offset subjects (AB13, AB15; 15 left) and without the pitch-flagged ones (AB07, AB12, AB18, AB19; 13 left), with the lists read from `walk_treadmill.yaml` as `gait.py` reads them.
6. **Extrapolation guard.** If Freyja's v^ at a target speed falls outside the pooled range of v^ the subjects walked, the build raises and writes nothing. Where her v^ falls outside one subject's own range, the file records by how much (`extrapolation.per_subject`).

## Numbers

**Exclusion sets**, band mean (scaled), 1.4 m/s: cadence 128.1 / 127.1 / 129.3 steps/min; step length 0.657 / 0.662 / 0.650 m; double support 0.204 / 0.203 / 0.205 (all / without offset / without pitch-flagged). At 0.5 m/s: 79.6 / 78.7 / 80.3; 0.380 / 0.384 / 0.377; 0.339 / 0.345 / 0.335.

**Unscaled, 1.6 m/s** (not a target, for reference): cadence 131.5, step length 0.731 m, double support 0.189, step width 0.162 m.

**Sensitivities** (all subjects, band mean at 1.4 m/s; the band itself is the first row):

| | cadence | step length (m) | double support | step width (m) |
|---|---|---|---|---|
| line, hip-to-ankle leg (the band) | 128.1 | 0.657 | 0.204 | 0.157 |
| piecewise linear through each subject's points | 127.5 | 0.660 | 0.195 | 0.156 |
| power law s^ = a v^^b (step length only) | 127.2 | 0.661 | – | – |
| Hof's hip-to-floor leg (subjects 0.530 × stature; Freyja 0.872 m, hip above sole) | 128.0 | 0.657 | 0.204 | 0.157 |

At 0.5 m/s all four agree to within 0.2 steps/min, 1 mm and 0.002 of double support. The leg definition does not matter here. Hof's own l0 is hip to floor; the prompt's is hip to ankle. Freyja's ankle is 0.081 of her hip-to-ankle length, and Winter's 0.039/0.491 is 0.079, so the two definitions scale alike.

**Line residuals** (measured − line, subject mean, at 0.5 / 1.4 / 1.6 m/s): s^ −0.0011 / +0.0059 / −0.0048; double support +0.0023 / −0.0126 / +0.0103; w^ +0.0005 / −0.0028 / +0.0023. The largest per-subject RMS residual is 0.0148 for s^ and 0.0141 for double support. For double support the residual is positive at 0.5 and 1.6 m/s and negative at 1.4 m/s in all 17 subjects; for s^ the opposite pattern holds in 12 of 17 at 1.4 m/s. The relation is curved in v^, and a line through a slow speed and two close fast ones cannot follow it.

**Figure.** Step length against speed, every subject's three points and fitted line converted to Freyja's size, with the band (mean ± 2 SD) at 0.5 and 1.4 m/s, scaled in blue and unscaled in orange:

![step length against speed](memo128-assets/walk_step_length.png)

## Findings

1. **The line fit's bias at 1.4 m/s** is in the summary. For double support it is larger than the scaling effect, so the scaled 1.4 m/s band's shift from 0.195 to 0.204 comes from the fit, not from Freyja's size.
2. **The processed stance flags count short above-threshold runs.** `fp[:, :, :, 6]` in the processed arrays is the 20 N threshold applied to the phase-normalised force, sample by sample. The events instead apply the ingest's contact rule, which drops contacts shorter than `min_contact_s` (0.25 s). With interior runs under 0.25 s removed from the flags, the flags' double support exceeds the events' by +0.009 on average, mostly the half-sample bias explained below. With them left in, the excess is up to +0.156 per subject-speed (AB21 at 1.4 m/s; AB10 at 1.4 m/s +0.043, AB18 +0.033). AB21's right plate reads up to 28.5 N during swing (median 8.7 N) in its first 1.4 m/s stride, so the 20 N threshold flickers there. Of the right-foot samples in mid-swing (toe-off + 3% to 97% of the stride), 159 of 41,382 are flagged as stance. `gait.py` uses these flags for the free-toe rolling rule, the stance polygons and `B`'s double-support split. I measured none of that.
3. **Fukuchi & Duarte 2018 tabulates no spatiotemporal numbers.** It is a dataset paper whose figures show angles, moments and ground forces, so it gives no independent band here. Its Figshare data (treadmill at 8 speeds from 40 to 145% of each subject's comfortable Froude number, plus overground) could, at the cost of a second dataset outside the repo. It also defines leg length differently again, ASIS to medial malleolus, with Hof's v* (its p. 4).

## Tolerances and choices

- **Fit form**: a straight line, chosen and written into the module docstring before any residual was computed (above).
- **Band**: mean ± 2 SD with the sample SD, as the prompt asked.
- **Rounding**: 4 decimals for every float in the file, which is 0.1 mm, 0.0001 s and 0.0001 of double support. That is far below any band's SD, and fine enough that the reproduction test is exact.
- **Real-data test**, double support from events against flags (AB06, every speed):
  - Per stride, |difference| ≤ 0.04 once the short runs are removed from the flags. Four boundaries, each off by at most one 1% sample.
  - At 0.5 m/s, where AB06 has no short runs, the mean of (flags − events) equals the half-sample bias, 0.005, within 3σ of the mean's quantisation noise: σ = √(3/12) / 100 / √n. The bias arises because the first double support starts exactly on sample 0, so the grid counts it about half a sample long. Measured: +0.0060 against 0.005 ± 0.0036.
- **Synthetic tests**: 1e-9 where the answer is exact, and 2e-4 where two values rounded to 4 decimals are compared.

## My mistakes

- **The first real-data test claimed the mean difference between events and flags was within 0.01, and it failed at 0.0123.** My argument had missed the half-sample bias at the right heel strike and the short runs in the flags. Finding the cause gave finding 2. The per-stride bound (0.04) is the one I wrote first. The mean claim was replaced by the prediction the sampling argument actually makes, and it is checked only where the flags are clean.
- **I did not read the controller ticket draft** (`/mnt/project-files/controller/controller-prototype-ticket-draft.md`). That path is in the desktop project, not on this PC. The band is built to the prompt's description of gates M3 and M4.

## Tests

`tests/test_gait_spatiotemporal.py`: 17 passed (16 on the synthetic fixture, 1 on AB06; the tracked-file test passed against the real arrays).

`fy test` before T1 ran at `PYTEST_XDIST_AUTO_NUM_WORKERS=4` and `FY_BUILD_WORKERS=4`, while a game held 17 GB of commit:

- **First run.** In a fresh worktree with no records, every file was selected: 4128 passed, 1 failed, 29 skipped and 5 xfailed in 230 files, in 1636.6 s. The failure was in `test_analysis_inputs_hash.py`: `ImportError: DLL load failed ... The paging file is too small`. That is the commit limit (3.9 GB free at the start), not a test fault.
- **Rerun.** 10 files ran (311 passed, 1 xfailed), and 220 files and 3851 tests were reused, in 236.5 s. `test_analysis_inputs_hash.py` passed 37 of 37.
- **`fy state` after T1.** 30 files ran (539 passed, 1 skipped), and 3623 tests in 200 files were reused, in 146.9 s, giving the STATE line above. The `fy test` before the T2 commit is in that commit's message, because the memo cannot carry the run that commits it.
