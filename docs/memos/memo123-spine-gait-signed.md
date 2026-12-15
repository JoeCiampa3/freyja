STATE: base d1fe5e330b0c | brief architecture sha256:a65d8252c141, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3951/3978 | dirty no (Joe's PC, 4 test workers, FY_BUILD_WORKERS=4; fy state ran with this memo staged and a placeholder still in this line, so one of its 2 reds was this memo's unparsed line, rerun green below; the other is the wide-screen UI test, red at main; this memo and docs/STATE.md are the uncommitted change)

# Memo 123: the spine's walking moments reverse in nearly every stride; fore-aft the reverse swing is half the peak, sideways it is not

Prompt: memo 123 (Hephaestus, Ariadne, Joe's PC), signed walking moments for dg-006's reversal bound. Branch `claude/spine-gait-signed`
from `origin/main` at 8954943, worktree `freyja-123`, every heavy step after `tools/agents/wait-idle.ps1` (CPU 3.0 to 3.8 %). Opus.

## Decision summary

- **What it means for Freyja.** The case the signed rerun was meant to find, a moment that keeps one sign so its idle tendon needs no
  preload, does not occur. At 1.4 m/s every trunk moment changes sign in 92 to 100 % of the 469 subject-strides, in every mode. The
  lowest is `hold_pitch` flexion at 92.3 %; flexion in the other two modes is at 99.6 %.
- **Fore-aft, the reverse swing is about half the peak.** Minority-side p95 is 40.4 N m, against the 85.8 N m plus-and-minus bound dg-006
  used (claim C5): 53 % lower. The signed range at p5 / p95 is -42.7 to +85.8 N m (first_harmonic median). The large side is the
  **flexing** moment, so under G2 as written (no slack anywhere in the range) the tendon that unloads under a flexing moment still
  sees 85.8. Only its antagonist's bound halves. A symmetric preload gains nothing; an asymmetric one could.
- **Sideways and in twist there is little to gain.** Side bend is -30.5 to +26.3 N m, minority p95 25.6 against 30.55 (16 % lower).
  Twist is 3.5 to 20.6 % lower, on moments under 2.4 N m.
- **Part of the fore-aft asymmetry comes from the retargeting, not from walking.** The stride-mean flexion moment is +8.9 N m (median),
  against -8.6 N m standing at the design stance. It is gravity on a trunk that leans back. In the first 1.4 m/s stride of each of the 17
  subjects, the trunk's mean pitch is -16.0 to +1.3 degrees, against the stance's +4.6 forward, because the trunk inherits each subject's
  measured mean pelvis pitch. With the trunk held at the stance pitch, simple arithmetic (not a run) puts the range near -57 / +63 N m:
  nearly symmetric.
- **The simultaneous pair changes nothing.** At the lumbosacral peak the thoracolumbar flexion moment is 0.631 of it (median), always the
  same sign (0.562 to 0.746). The ratio of the two unsigned p95s, which dg-006's profile uses, is 0.634.
- **Claim C30's 4 Hz question has a number.** Fore-aft, the 4th harmonic (twice the step frequency; 3.84 to 4.46 Hz, p5 to p95 of the
  strides) is 23.8 N m at p95. The step-frequency harmonic is 31.5. So the content near L2's 4.02 Hz pitch mode is three quarters of
  the step content at p95 (a little over half at the median), not small.

The prompt's table at 1.4 m/s, the only sizing speed (adr-0050 D1); the first value column is today's unsigned p95 / max from `spine_gait.json`, as dg-006's `reversal.json` reads it:

| Mode | Joint | Plus/minus peak used now, p95 / max (N m) | Signed max p95 | Signed min p5 | Minority-side p95 / max | Strides that reverse | tj / lsj at the lsj peak, median |
|---|---|---|---|---|---|---|---|
| first_harmonic median | lsj_fe | 85.79 / 108.32 | 85.79 | -42.65 | 40.38 / 55.36 | 467 of 469 (99.6 %) | 0.631 |
| counter_rotate | lsj_fe | 84.54 / 106.86 | 84.54 | -42.56 | 40.50 / 54.84 | 467 of 469 (99.6 %) | 0.635 |
| hold_pitch | lsj_fe | 41.42 / 49.84 | 41.36 | -29.06 | 20.56 / 28.69 | 433 of 469 (92.3 %) | 0.566 |
| first_harmonic median | lsj_lat | 30.55 / 35.95 | 26.29 | -30.48 | 25.61 / 30.25 | 469 of 469 (100.0 %) | 0.591 |
| counter_rotate | lsj_lat | 21.03 / 27.93 | 19.28 | -18.83 | 15.94 / 18.36 | 469 of 469 (100.0 %) | 0.522 |
| hold_pitch | lsj_lat | 18.94 / 27.97 | 17.59 | -18.16 | 15.95 / 22.15 | 469 of 469 (100.0 %) | 0.548 |
| first_harmonic median | tj_fe | 54.40 / 69.91 | 54.40 | -29.31 | 27.59 / 36.16 | 469 of 469 (100.0 %) | (the lsj row's pair) |
| counter_rotate | tj_fe | 54.46 / 70.11 | 54.36 | -28.86 | 26.96 / 37.06 | 469 of 469 (100.0 %) | (the lsj row's pair) |
| hold_pitch | tj_fe | 23.55 / 28.92 | 23.46 | -17.44 | 11.60 / 16.77 | 452 of 469 (96.4 %) | (the lsj row's pair) |
| first_harmonic median | tj_lat | 18.09 / 21.35 | 15.64 | -17.93 | 15.28 / 18.34 | 469 of 469 (100.0 %) | (the lsj row's pair) |
| counter_rotate | tj_lat | 10.32 / 15.02 | 9.20 | -10.03 | 8.45 / 10.82 | 469 of 469 (100.0 %) | (the lsj row's pair) |
| hold_pitch | tj_lat | 10.32 / 15.07 | 9.21 | -10.04 | 8.45 / 10.81 | 469 of 469 (100.0 %) | (the lsj row's pair) |
| first_harmonic median | lsj_ax | 2.39 / 3.15 | 2.38 | -2.32 | 2.28 / 2.91 | 469 of 469 (100.0 %) | 0.950 |
| counter_rotate | lsj_ax | 0.59 / 0.86 | 0.58 | -0.52 | 0.48 / 0.63 | 469 of 469 (100.0 %) | 0.573 |
| hold_pitch | lsj_ax | 0.59 / 0.84 | 0.58 | -0.52 | 0.48 / 0.58 | 469 of 469 (100.0 %) | 0.574 |
| first_harmonic median | tj_ax | 2.26 / 2.88 | 2.22 | -2.22 | 2.18 / 2.79 | 469 of 469 (100.0 %) | (the lsj row's pair) |
| counter_rotate | tj_ax | 0.34 / 0.49 | 0.33 | -0.30 | 0.27 / 0.37 | 469 of 469 (100.0 %) | (the lsj row's pair) |
| hold_pitch | tj_ax | 0.34 / 0.47 | 0.33 | -0.30 | 0.28 / 0.32 | 469 of 469 (100.0 %) | (the lsj row's pair) |

| Number (1.4 m/s, first_harmonic median unless named) | This run | Reference |
|---|---|---|
| Flexion strides that change sign | 467 of 469 (99.6 %) | the rerun's hope: some moments keep one sign |
| Flexion minority-side p95 | 40.38 N m | 85.79, plus and minus the unsigned p95 (dg-006 C5) |
| Flexion signed range, p5 / p95 | -42.65 / +85.79 N m | -85.79 / +85.79 (C5) |
| Side bend minority-side p95 | 25.61 N m | 30.55 (C5) |
| Thoracolumbar / lumbosacral flexion at the lumbosacral peak, median | 0.631 | 0.634, the ratio of the p95 peaks (dg-006's profile) |
| Flexion stride-mean moment, median | +8.90 N m (flexing) | -8.60 N m standing at the design stance (`spine_articulation.json`) |

**Decisions for Joe.**
1. Hand `sim/benchmarks/spine_gait_signed.json` to dg-006's next round as the input to the reversal bound: per direction, the signed ends
   (p5 of the minimum, p95 of the maximum) in place of plus and minus the peak, with the minority-side figure as a second reading.
   Recommended: **yes**.
2. Add a trunk mode that holds the trunk at the design stance's pitch, not at each subject's mean pelvis pitch. That is a change to
   `retarget.py`, so it needs your go (CLAUDE.md rule 3). Recommended: **yes**, and before anyone sizes an asymmetric preload on the -42.7 N m
   extending end. Finding 4 estimates that end moves to about -57.

**What would change this.** If a stance-pitch trunk mode gives a near-symmetric fore-aft range, the per-direction gain mostly goes. The
minority side would still be about half the peak. A Freyja gait controller whose trunk moves unlike the retargeted human strides would
need its own run.

## Findings

### 1. The file, and its check against `spine_gait.json`

`python sim/scripts/spine_loads.py gait-signed --workers 8 --write` wrote `sim/benchmarks/spine_gait_signed.json` (`spine-gait-signed/1`,
90 kB, LF, sorted keys, no timestamp) in 108.3 s. Stride counts are 297 / 469 / 519 at 0.5 / 1.4 / 1.6 m/s, the same in every mode and
equal to `spine_gait.json`'s. Each stride's `abs_peak_nm` (= max(|signed min|, signed max)) reduces to median, p95 and max across strides.
These equal `spine_gait.json`'s `peak_torque_nm` for all 3 speeds x 3 modes x 6 joints x 3 statistics (162 values). The **largest gap is
0.00 N m**: the same strides through the same code, rounded the same way. The signed ends never pass the unsigned peaks, as they cannot
(test `test_no_signed_end_passes_the_unsigned_peak`), so no result contradicts record 0049, memo 117 or dg-006's claims.

`spine_gait.json` is byte-identical before and after each of the three runs (sha256 `8ab1d4a06092`). The code never writes it on this
path (test `test_gait_signed_writes_only_its_own_file`). To share one torque history, I split `gait_task`'s Cycle-and-inverse-dynamics
lines into `gait_history`, which both paths call. Checked: a full unsigned rebuild in memory (`gait_loads(8)`, 106.8 s, not written)
gives a table identical to the tracked one in every key. Only its `inputs` hash differs, because that hash covers `spine_loads.py`.

### 2. No trunk moment keeps one sign

Strides with at least one sign change, at 1.4 m/s: flexion 99.6 % (first_harmonic, counter_rotate) and 92.3 % (`hold_pitch`).
Thoracolumbar flexion: 100 % and 96.4 %. Side bend and twist: 100 % in every mode. The lowest anywhere is `hold_pitch` flexion at 0.5 m/s,
79.8 % (237 of 297). The moments change sign often. Flexion has a median of 6 sign changes per stride (p95 8, max 12) in first_harmonic
and counter_rotate, and 4 in `hold_pitch`. Side bend has a median of 2 (p95 4 to 6).

Which side dominates is not fixed either. The positive (flexing) side is the larger one in 421 of 469 flexion strides (first_harmonic),
417 (counter_rotate) and 346 (`hold_pitch`). In side bend it is 164, 262 and 261 of 469: no preferred side, as expected for alternating steps.

### 3. Fore-aft: the reverse swing is half the peak, and the large side is flexing

The model's sign: positive `lsj_fe` is flexion (`checks/joint_polarity.yaml`), and the joint row is the moment the joint applies to the
trunk. A forward lean needs a negative moment: -72.2 N m at 45 degrees, -8.6 standing (`spine_articulation.json`). So negative is the
extending moment, carried by tendons behind the pivot, and positive is the flexing moment, carried by tendons in front. In walking the
large side is positive: signed max p95 +85.79 against signed min p5 -42.65 (first_harmonic). Under a flexing moment the tendons behind
the pivot unload, so they face the 85.8 N m end. The ones in front face 42.7.

Minority-side p95 against the peak it replaces, 1.4 m/s:

| Joint | first_harmonic median | counter_rotate | hold_pitch |
|---|---|---|---|
| lsj_fe | 40.38 vs 85.79 (-52.9 %) | 40.50 vs 84.54 (-52.1 %) | 20.56 vs 41.42 (-50.4 %) |
| lsj_lat | 25.61 vs 30.55 (-16.2 %) | 15.94 vs 21.03 (-24.2 %) | 15.95 vs 18.94 (-15.8 %) |
| lsj_ax | 2.28 vs 2.39 (-4.6 %) | 0.48 vs 0.59 (-18.6 %) | 0.48 vs 0.59 (-18.6 %) |
| tj_fe | 27.59 vs 54.40 (-49.3 %) | 26.96 vs 54.46 (-50.5 %) | 11.60 vs 23.55 (-50.7 %) |
| tj_lat | 15.28 vs 18.09 (-15.5 %) | 8.45 vs 10.32 (-18.1 %) | 8.45 vs 10.32 (-18.1 %) |
| tj_ax | 2.18 vs 2.26 (-3.5 %) | 0.27 vs 0.34 (-20.6 %) | 0.28 vs 0.34 (-17.6 %) |

The minority side is a per-stride figure, and its sign varies from stride to stride (finding 2). It is the right bound only if G2 lets the
dominant side's idle tendon go slack. For G2 as dg-006 words it (no slack anywhere in the range), the matching bound is each direction's
own end: [-42.65, +85.79] for flexion and [-30.48, +26.29] for side bend. dg-006's slack cases (`leadcheck.json` `reversal.cases`) are
evaluated at plus and minus M, so which of its tendons faces which end has not been checked. That is the mapping its next round needs.

### 4. The fore-aft asymmetry comes partly from the retargeted trunk's mean lean

The stride-mean flexion moment at 1.4 m/s is +8.90 N m median (p5 -2.70, p95 +18.74; first_harmonic). Standing at the design stance it
is -8.60. A diagnostic (scratch script, not committed) on the first 1.4 m/s stride of each of the 17 subjects, counter_rotate and
`hold_pitch`, gave three results:

- The stride mean is gravity. The gravity-only moment at the same poses (zero velocity and acceleration) is within 0.8 N m of the stride
  mean in all 34 cases.
- The thorax's stride-mean world pitch runs from -15.99 degrees (AB15, leaning back) to +1.29 (AB14). The design stance is +4.59 forward.
  The stride mean moment follows it: -3.45 N m at +1.29 degrees (AB14, `hold_pitch`) up to +20.84 at -15.99 (AB15, counter_rotate),
  about -1.4 N m per degree.
- The source is the modes. In counter_rotate and first_harmonic the lumbosacral flexion hinge is fixed at the stance value (speed exactly
  0.0), so the trunk pitches with the pelvis. `hold_pitch` holds the trunk at the stride-mean pelvis pitch. Either way the trunk takes the
  subject's measured mean pelvic tilt, and that tilt differs from the stance's by up to about 20 degrees.

The swings about the stride mean are less one-sided than the ends: up (max - mean) p95 71.49 N m, down (mean - min) p95 48.65
(first_harmonic). Arithmetic estimate, not a run: put those swings on a trunk held at the stance pitch (mean -8.6) and the range is
about -57.3 / +62.9 N m. That is nearly symmetric, against the -42.65 / +85.79 measured. It combines two p95s from different strides and
assumes the swings do not depend on the mean pitch, so treat it as a direction, not a number. In `hold_pitch` the same arithmetic gives
about -36.8 / +16.2 N m, with the extending side dominant. Decision 2 asks for the mode that would replace this estimate.

### 5. Side bend and twist are nearly symmetric

Side bend at 1.4 m/s, first_harmonic: -30.48 / +26.29 N m (p5 / p95), stride mean +0.03. Counter_rotate: -18.83 / +19.28. `hold_pitch`:
-18.16 / +17.59. Twist is symmetric to within 0.1 N m in every mode. Nothing in the signed data shrinks the sideways bound by more than
the 15.5 to 24.2 % in finding 3.

### 6. The simultaneous pair: dg-006's profile is what happens

At the frame of the signed lumbosacral peak, thoracolumbar over lumbosacral, 1.4 m/s:

| Axis | first_harmonic median | counter_rotate | hold_pitch | Ratio of the unsigned p95s |
|---|---|---|---|---|
| fe | 0.631 (min 0.562, max 0.746) | 0.635 (0.573 to 0.742) | 0.566 (0.494 to 0.650) | 0.634 / 0.644 / 0.569 |
| lat | 0.591 (p5 0.444, min -0.095) | 0.522 (p5 0.248, min 0.044) | 0.548 (p5 0.416, min 0.265) | 0.592 / 0.491 / 0.545 |
| ax | 0.950 (0.465 to 1.144) | 0.573 (0.504 to 0.619) | 0.574 (0.536 to 0.600) | 0.946 / 0.576 / 0.576 |

In flexion the two joints peak together and with the same sign in every stride (minimum ratio 0.494). In side bend the ratio is above
0.248 in 95 % of strides in every mode, and only first_harmonic has any opposite-sign stride (minimum -0.095). dg-006's "both peaks at once, same sign" profile (`reversal.json` `profile_rule`) is not an upper bound with slack in it; it is
what the strides do. The file also carries the signed thoracolumbar moment at that frame (`tj_at_lsj_peak_nm`).

### 7. Harmonics, and the stride frequency (claim C30)

Stride frequency at 1.4 m/s: median 1.033 Hz (p5 0.960, p95 1.115). At 0.5 m/s it is 0.644 Hz, and 1.096 Hz at 1.6. Amplitudes at 1.4 m/s,
first_harmonic median, N m, median / p95 (harmonic k is at k times the stride frequency):

| Joint | H1 (stride) | H2 (step) | H3 | H4 (2 x step) |
|---|---|---|---|---|
| lsj_fe | 3.68 / 7.55 | 21.66 / 31.54 | 4.67 / 12.20 | 12.19 / 23.76 |
| lsj_lat | 14.44 / 21.39 | 1.74 / 4.56 | 3.71 / 6.90 | 1.57 / 3.56 |
| tj_fe | 2.48 / 4.97 | 13.67 / 20.28 | 3.19 / 8.48 | 7.93 / 15.61 |
| tj_lat | 8.93 / 12.96 | 0.80 / 1.86 | 1.78 / 3.74 | 0.81 / 1.83 |

Counter_rotate is within 1 N m of these in flexion. `hold_pitch` flexion is 13.71 / 17.10 at H2 and 6.04 / 8.61 at H4. Side bend sits at the
stride frequency and flexion at the step frequency, as expected. For C30: H4 spans 3.84 to 4.46 Hz (p5 to p95 of the strides), and L2's
pitch mode at 4.02 Hz is inside that band. Its amplitude is not small next to H2.

### 8. The moment when the motion reverses

This is the largest |torque| at the instants the joint velocity changes sign, linearly interpolated between the two samples either side.
At 1.4 m/s: side bend p95 26.67 N m (first_harmonic; peak p95 30.55), 18.32 (counter_rotate; 21.03), 16.34 (`hold_pitch`; 18.94).
`hold_pitch` flexion: 37.84 (peak 41.42). So when a hinge turns round, its moment is near its peak, which is where friction hysteresis
acts (dg-006 C6). Fixed hinges have no reversal, and the file holds `null` with a count of 0 strides for them: lumbosacral flexion in
counter_rotate and first_harmonic, and every thoracolumbar hinge in every mode. Their velocity is exactly 0.0 in every sample, checked on
real strides, so no zero tolerance was needed.

### 9. The same table at 0.5 and 1.6 m/s

0.5 m/s (v1's acceptance speed):

| Mode | Joint | Plus/minus peak used now, p95 / max (N m) | Signed max p95 | Signed min p5 | Minority-side p95 / max | Strides that reverse | tj / lsj at the lsj peak, median |
|---|---|---|---|---|---|---|---|
| first_harmonic median | lsj_fe | 45.05 / 124.24 | 42.50 | -33.31 | 27.23 / 74.27 | 291 of 297 (98.0 %) | 0.626 |
| counter_rotate | lsj_fe | 44.93 / 124.09 | 43.25 | -33.47 | 26.98 / 74.24 | 292 of 297 (98.3 %) | 0.623 |
| hold_pitch | lsj_fe | 30.74 / 75.13 | 30.71 | -18.36 | 12.03 / 31.00 | 237 of 297 (79.8 %) | 0.558 |
| first_harmonic median | lsj_lat | 24.91 / 50.65 | 20.27 | -24.21 | 19.69 / 29.94 | 297 of 297 (100.0 %) | 0.585 |
| counter_rotate | lsj_lat | 14.59 / 49.45 | 14.35 | -14.05 | 12.29 / 30.15 | 297 of 297 (100.0 %) | 0.561 |
| hold_pitch | lsj_lat | 14.60 / 43.04 | 14.30 | -14.11 | 12.52 / 27.71 | 297 of 297 (100.0 %) | 0.568 |
| first_harmonic median | tj_fe | 27.82 / 88.35 | 26.83 | -22.36 | 18.29 / 50.91 | 297 of 297 (100.0 %) | (the lsj row's pair) |
| counter_rotate | tj_fe | 27.86 / 89.80 | 26.25 | -22.12 | 17.99 / 51.38 | 297 of 297 (100.0 %) | (the lsj row's pair) |
| hold_pitch | tj_fe | 17.09 / 43.38 | 17.09 | -10.81 | 7.09 / 17.43 | 246 of 297 (82.8 %) | (the lsj row's pair) |
| first_harmonic median | tj_lat | 14.54 / 30.95 | 12.81 | -14.02 | 12.43 / 17.05 | 297 of 297 (100.0 %) | (the lsj row's pair) |
| counter_rotate | tj_lat | 8.54 / 24.93 | 7.74 | -8.37 | 7.15 / 15.56 | 297 of 297 (100.0 %) | (the lsj row's pair) |
| hold_pitch | tj_lat | 8.54 / 24.90 | 7.75 | -8.38 | 7.15 / 15.61 | 297 of 297 (100.0 %) | (the lsj row's pair) |
| first_harmonic median | lsj_ax | 1.28 / 1.69 | 1.24 | -1.13 | 1.09 / 1.63 | 297 of 297 (100.0 %) | 0.931 |
| counter_rotate | lsj_ax | 0.50 / 1.40 | 0.48 | -0.45 | 0.40 / 0.97 | 297 of 297 (100.0 %) | 0.575 |
| hold_pitch | lsj_ax | 0.49 / 1.40 | 0.48 | -0.43 | 0.40 / 0.89 | 297 of 297 (100.0 %) | 0.572 |
| first_harmonic median | tj_ax | 1.18 / 1.55 | 1.17 | -1.08 | 1.04 / 1.50 | 297 of 297 (100.0 %) | (the lsj row's pair) |
| counter_rotate | tj_ax | 0.28 / 0.79 | 0.28 | -0.25 | 0.23 / 0.58 | 297 of 297 (100.0 %) | (the lsj row's pair) |
| hold_pitch | tj_ax | 0.28 / 0.79 | 0.28 | -0.25 | 0.22 / 0.51 | 297 of 297 (100.0 %) | (the lsj row's pair) |

1.6 m/s, **reference speed, not for sizing** (adr-0050 D2):

| Mode | Joint | Plus/minus peak used now, p95 / max (N m) | Signed max p95 | Signed min p5 | Minority-side p95 / max | Strides that reverse | tj / lsj at the lsj peak, median |
|---|---|---|---|---|---|---|---|
| first_harmonic median | lsj_fe | 109.02 / 148.11 | 106.62 | -81.07 | 66.03 / 133.67 | 519 of 519 (100.0 %) | 0.641 |
| counter_rotate | lsj_fe | 108.01 / 149.42 | 105.49 | -81.01 | 66.07 / 131.85 | 519 of 519 (100.0 %) | 0.644 |
| hold_pitch | lsj_fe | 44.18 / 84.47 | 42.62 | -39.62 | 27.13 / 49.46 | 504 of 519 (97.1 %) | 0.566 |
| first_harmonic median | lsj_lat | 38.16 / 82.60 | 33.56 | -37.12 | 32.61 / 38.44 | 519 of 519 (100.0 %) | 0.590 |
| counter_rotate | lsj_lat | 23.65 / 74.93 | 20.75 | -21.93 | 18.87 / 34.06 | 519 of 519 (100.0 %) | 0.503 |
| hold_pitch | lsj_lat | 21.37 / 56.03 | 19.13 | -20.10 | 17.09 / 29.16 | 519 of 519 (100.0 %) | 0.549 |
| first_harmonic median | tj_fe | 73.29 / 104.44 | 70.38 | -59.30 | 45.78 / 89.07 | 519 of 519 (100.0 %) | (the lsj row's pair) |
| counter_rotate | tj_fe | 73.62 / 105.08 | 69.66 | -60.83 | 45.33 / 87.62 | 519 of 519 (100.0 %) | (the lsj row's pair) |
| hold_pitch | tj_fe | 25.37 / 48.62 | 24.29 | -23.00 | 15.51 / 28.19 | 510 of 519 (98.3 %) | (the lsj row's pair) |
| first_harmonic median | tj_lat | 22.23 / 37.89 | 19.87 | -21.91 | 19.25 / 23.20 | 519 of 519 (100.0 %) | (the lsj row's pair) |
| counter_rotate | tj_lat | 11.25 / 32.50 | 10.04 | -10.66 | 9.07 / 15.56 | 519 of 519 (100.0 %) | (the lsj row's pair) |
| hold_pitch | tj_lat | 11.25 / 32.39 | 10.05 | -10.64 | 9.05 / 15.53 | 519 of 519 (100.0 %) | (the lsj row's pair) |
| first_harmonic median | lsj_ax | 2.42 / 2.93 | 2.37 | -2.30 | 2.24 / 2.80 | 519 of 519 (100.0 %) | 0.961 |
| counter_rotate | lsj_ax | 0.66 / 1.72 | 0.61 | -0.57 | 0.52 / 0.84 | 519 of 519 (100.0 %) | 0.574 |
| hold_pitch | lsj_ax | 0.65 / 1.84 | 0.61 | -0.58 | 0.52 / 0.89 | 519 of 519 (100.0 %) | 0.575 |
| first_harmonic median | tj_ax | 2.28 / 2.79 | 2.21 | -2.22 | 2.16 / 2.71 | 519 of 519 (100.0 %) | (the lsj row's pair) |
| counter_rotate | tj_ax | 0.39 / 0.94 | 0.36 | -0.33 | 0.30 / 0.47 | 519 of 519 (100.0 %) | (the lsj row's pair) |
| hold_pitch | tj_ax | 0.38 / 1.05 | 0.35 | -0.33 | 0.30 / 0.51 | 519 of 519 (100.0 %) | (the lsj row's pair) |

At 0.5 m/s, flexion reverses less often in `hold_pitch` (79.8 %). The maxima there are large (124 N m flexion against a p95 of 45); that
tail is already in `spine_gait.json`. At 1.6 m/s the flexion minority side is 66 N m at p95, 61 % of the peak: the reverse swing grows with speed
faster than the peak does.

## What changed

- `sim/scripts/spine_loads.py`: `gait_history` (the Cycle and the inverse-dynamics rows, split out of `gait_task`, which now calls it and
  returns the same dict), and the new `sign_changes`, `at_reversals`, `signed_metrics`, `simultaneous`, `gait_signed_task`, `signed_table`,
  `gait_signed`, `GAIT_SIGNED_FILE`, `SIGNED_SCHEMA`, `AXES`, `HARMONICS`, plus the `gait-signed` subcommand. `joint_metrics`,
  `gait_table`, `gait_loads`, `GAIT_FILE` and `spine-gait/1` are unchanged.
- Beyond the prompt's list, the file also carries the stride mean, the swings about it, the stride frequency (to put the harmonics in Hz
  for C30), the count of positive-dominant strides, the count of strides with a velocity reversal, the signed thoracolumbar moment at the
  lumbosacral peak, and min and p5 of the ratio. They cost nothing to compute. The mean and the swings are what finding 4 rests on.
- `sim/benchmarks/spine_gait_signed.json`: new, generated.
- `sim/benchmarks/spine_articulation.json`: regenerated with `spine_loads.py articulation --write`. Only its `inputs` hash changed
  (5d9dc2fdf7db to 66cb83820023), because that hash covers `spine_loads.py`. Its test compares the hash, so the edit turned it red until
  the rebuild. Every number is byte-identical.
- `sim/benchmarks/spine_gait.json` is untouched, as the prompt requires. Its `inputs` hash now names the old `spine_loads.py`, so it is
  stale by hash though not by content (finding 1). No test reads that hash.
- `CONVENTIONS.md`: the generated-files table row for the new file, and its description in section 6 beside the other two spine files
  (rule 7).
- `tests/test_spine_gait_signed.py`: 11 tests (below).

## Tests

Written first and seen red: 9 failed and 2 skipped before the implementation (no `signed_metrics` and so on; the file tests skip with no
file). The second round for the extras (swings, stride frequency) was 4 failed, 7 passed before its code. Now 11 passed:

- synthetic 2 + 4 cos x + cos 2x and its negative (min -1 / max 7 at samples 50 and 0, mean 2, swings 5 and 3, 2 sign changes, minority 1,
  harmonics 4, 1, 0, 0, and the torque at the two velocity reversals, the mean of the bracketing samples, 6.9921);
- a one-sign history (5 + sin x: no sign change, minority 0, harmonics 1, 0, 0, 0);
- a fixed hinge (no velocity reversal, `None`);
- sign changes counted around the cycle with zeros skipped;
- the simultaneous pair read at the signed peak's frame;
- the reduction across 20 synthetic strides (spreads, counts, `None` handling, stride frequency);
- the command writes only its own file and leaves `spine_gait.json`'s bytes alone;
- on real strides (AB06, 1.4 m/s, stride 0, all three modes), each joint's max(|signed min|, signed max) equals `gait_task`'s
  `peak_torque_nm` exactly, and the stride frequency is 1 / duration;
- the tracked file reproduces `spine_gait.json`'s peaks to 0.01 N m on the same stride counts, with 469 per mode at 1.4 m/s;
- no signed end passes the unsigned peak.

`python tools/fy test` (PowerShell, `PYTEST_XDIST_AUTO_NUM_WORKERS=4`, `FY_BUILD_WORKERS=4`, Fusion open) ran 223 files and reused 0,
because this was a fresh worktree; seeding main's `deps.json` and `attest/` matched nothing, as memo 119 found. Result: 3952 passed,
**1 failed**, 25 skipped, 5 xfailed, 1416.1 s. The failure, `tests/test_ui_library.py::test_an_open_record_fills_a_wide_screen`, is not
mine. The reading column measures 943.36 px against the test's > 1000. It fails the same way, deterministically, in a clean detached
worktree at 8954943 (origin/main) on this PC, and with my memo moved out. Memo 122 added it and checked it on a cloud box (its
line 82); on Windows the column comes out narrower, probably because the fonts differ. Not fixed here: it is outside this prompt.
Main's last nightly (at e591e85, before memo 122) had 8 different failures and 2 errors in envelope, shoulder, agents-toy and gait files,
and all of those pass here.

## Times

`wait-idle.ps1` 32.3 s (the one call I timed). The unsigned in-memory rebuild took 106.8 s at 8 workers. `gait-signed`
took 108.4, 108.3 and 108.3 s at 8 workers (three runs; see mistakes), and `articulation --write` about 8 s, twice. Free commit was 8.2 to
9.5 GB of 46 to 48 with Fusion open, so I used 8 gait workers, not memo 117b's 12, and 4 test workers. `fy test` 1417.7 s wall
(1416.1 s in the suite). `fy state` 478.8 s wall: 42 files run, 181 reused (3159 tests), 815 passed and 2 failed, 473.8 s in the
suite. The memo-only change reselected 42 files at 4 workers. One of its reds was this memo's placeholder STATE line. After the real line
went in, `tests/test_ui_library.py` reran with 9 passed and 1 failed (the wide-screen test, red at main) in 19.4 s.

## Tolerances

- None new in the computation. The sign changes skip exact zeros only. The fixed hinges' velocities are exactly 0.0 (checked), and a moving
  hinge's torque or velocity is never exactly 0.0 in these strides, so no threshold was needed or chosen.
- Test tolerances: 1e-12 on the synthetic closed forms (float round-off), 1e-9 on the interpolated reversal torque, 0.01 N m against
  `spine_gait.json` (one unit in its second decimal, the same as the existing extract-agreement test). The measured gap is 0.00.

## My mistakes

- I added the extras (swings, stride frequency) after the first full run, and then rewrapped the script's docstring after the second.
  Each edit to `spine_loads.py` changes the `inputs` hash of both generated files, so it took three `gait-signed` runs (325 s) and two
  articulation rebuilds where one of each would have done.
- I did not expect that editing `spine_loads.py` would turn `test_the_tracked_articulation_file_is_what_the_code_builds` red through the
  `inputs` hash. The test caught it.
- In the reduction test I first wrote p5 = 0.801 for synthetic frequencies 0.80 + 0.01 k. The true value is 0.8095, which sits on a rounding
  tie. I changed the synthetic step to 0.02 so that no expected value sits on a tie.

## Questions for Joe

1. Hand the signed file to dg-006's next round as the reversal bound's input, per direction, with the minority side as a second reading?
   Recommended: yes.
2. A trunk mode that holds the design stance's pitch (a `retarget.py` change, rule 3)? Recommended: yes, before any preload is sized
   asymmetrically on the extending end.
