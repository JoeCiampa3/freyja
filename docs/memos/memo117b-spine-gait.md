STATE: base 624a5161f078 | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3902/3931 | dirty no (Joe's PC, 8 workers, FY_BUILD_WORKERS=4; fy state ran with this memo staged, so it and docs/STATE.md are the uncommitted change)

# Memo 117b: walking with the trunk held upright needs 44 N m of flexion; bending still sets every spine axis

Prompt: memo 117b (Hephaestus, Ariadne, Joe's PC). The walking half of memo 117's spine loads, on branch `claude/project-thread-nbsigc`
(PR for memo 117), at 624a516, in its own worktree after `tools/agents/wait-idle.ps1` (CPU 2.4 %). Opus.

## Decision summary

- **What it means for Freyja.** Walking sets no spine axis. The new `hold_pitch` mode (trunk held at its stride-mean pitch, no roll or
  yaw) needs **44.2 N m** of flexion at 1.6 m/s (p95), against 142.7 N m for memo 117's calm payload bend. That is 3.2 times less, so
  the D3 "governs" column and memo 117's first finding stand.
- **Three walking numbers per axis** (1.6 m/s p95, N m; counter_rotate / first_harmonic median / hold_pitch), beside memo 117's
  governing bending case and record 0005's row:

  | axis | walking: counter_rotate / first_harmonic / hold_pitch | bending (memo 117) | record 0005 |
  |---|---|---|---|
  | flexion | 108.0 / 109.0 / **44.2** | 142.7 | 120.8 |
  | side bend | 23.7 / 38.2 / 21.4 | 65.6 | 38.0 |
  | twist | 0.66 / 2.42 / 0.65 | 16.9 | 5.4 |

- **hold_pitch against record 0005's estimate.** Record 0005 estimated 55 to 63 N m for a pitch-holding mode (55.5 with all three
  hinges holding, the closest match to `hold_pitch`; 57.3 and 62.9 for its two variants). The pipeline measures 44.2: **11 to 19 N m
  lower (20 to 30 %)**. So it does not confirm the estimate; it beats it. Its speed agrees: flexion hinge p95 1.09 rad/s, the same as
  record 0005's 1.09.
- **Decision for Joe.** Accept the walking rows now in record 0049's D3 and D4: **yes**. Choosing the walking trunk mode stays
  record 0005's question. Under record 0049 that choice sets only the flexion actuator's walking duty: 44 N m p95 in `hold_pitch`, 108
  to 109 in the other two (after adr-0009's 1.5 factor: 66 against 162 to 164 N m). It no longer sets the actuator's class.
- **What would change this.** Nothing at 1.6 m/s walking comes near to overturning the bending result. `hold_pitch` would have to be
  about 100 N m higher at p95. One new point for Joe: `hold_pitch`'s worst stride (84.5 N m) is 1.9 times its p95. The other two modes
  are 1.4 times. I did not look into which strides those are (finding 3).

## Findings

### 1. The walking rows (`sim/benchmarks/spine_gait.json`)

`python sim/scripts/spine_loads.py gait --workers 12 --write`: 53 s. 297 / 469 / 519 subject-strides at 0.5 / 1.4 / 1.6 m/s, per trunk mode.
Lumbosacral peak torque, N m, p95 (max):

| speed | mode | flexion | side bend | twist |
|---|---|---|---|---|
| 1.6 | counter_rotate | 108.0 (149.4) | 23.7 (74.9) | 0.66 (1.72) |
| 1.6 | first_harmonic median | 109.0 (148.1) | 38.2 (82.6) | 2.42 (2.93) |
| 1.6 | hold_pitch | 44.2 (84.5) | 21.4 (56.0) | 0.65 (1.84) |
| 1.4 | counter_rotate | 84.5 (106.9) | 21.0 (27.9) | 0.59 (0.86) |
| 1.4 | first_harmonic median | 85.8 (108.3) | 30.6 (36.0) | 2.39 (3.15) |
| 1.4 | hold_pitch | 41.4 (49.8) | 18.9 (28.0) | 0.59 (0.84) |

At 0.5 m/s, flexion p95 is 44.9 / 45.0 / 30.7. In `hold_pitch` the flexion hinge moves (p95 1.09 rad/s at 1.6 m/s). In the other two modes
it is fixed (0.0). Side bend and twist hardly change with `hold_pitch`: holding the pitch takes nothing off the roll and yaw that
counter_rotate already cancels. Thoracolumbar (T12/L1) flexion p95 at 1.6 m/s is 25.4 (max 48.6) in `hold_pitch`, against 73.6 in
counter_rotate. Memo 117's 73.6 is reproduced.

### 2. The run reproduces the extract and memo 117's quoted walking figures

`tests/test_spine_loads.py`'s last test (skipped in the cloud, run here for the first time) compares counter_rotate and first_harmonic
median, lateral and axial, at 1.4 and 1.6 m/s, median, p95 and max, with `sim/benchmarks/gait_extract.json`. All 24 values agree; the
largest gap is **0.0047 N m**, which is the file's two-decimal rounding (tolerance 0.01). Memo 117 quoted 108.0 (149.4) for flexion, 73.6
for T12/L1 and 1.62 / 1.68 rad/s for the side and twist hinges. The extract has no flexion row, so these came from somewhere else. All
four come out of `spine_gait.json` unchanged (108.01 / 149.42, 73.62, 1.62, 1.68).

### 3. hold_pitch's tail at 1.6 m/s

The ratio of max to p95 in flexion is 1.91 for `hold_pitch` (84.5 / 44.2), 1.38 for counter_rotate and 1.36 for first_harmonic. At 1.4 m/s it
is 1.20 (49.8 / 41.4). So a few 1.6 m/s strides hold the trunk with much more effort than the rest. The side-bend tail at 1.6 (56.0
against 21.4) may come from the same strides as memo 117's first_harmonic side-bend max of 82.6 ("one stride"). I have not checked. The
file keeps only the distribution, not the strides, so naming them needs a rerun. It does not touch the result: 84.5 is below every
flexion bending case, even the empty horizontal hold (92.7).

### 4. Record 0005's estimate was high

Record 0005 (dg-003, PR 100) estimated the pitch-holding flexion at 55.5 / 57.3 / 62.9 N m. That was before records 0047 and 0048 moved
the hip forward. The other walking rows fell by about as much since then: record 0005's 120.8 against 109.0 today for the larger of
counter_rotate and first_harmonic, -11.8 N m (-9.8 %). `hold_pitch` against 55.5 is -11.3 N m. The same absolute drop suggests the same cause
(the hip move and the design stance). I have not tested that: it would take running the pre-0047 model through `hold_pitch`.

## The record (`decisions/0049-spine-load-basis.md`, proposed)

- D3's walking column: the three modes' 1.6 m/s p95 (max) on each axis, from `spine_gait.json`, replacing the extract's numbers.
- D4: `hold_pitch`'s flexion p95, 44.2 N m (max 84.5, 519 subject-strides).
- **One edit beyond the letter of the prompt.** D3's lead-in said the walking column came from `gait_extract.json` "until memo 117b
  replaces them from `spine_gait.json`". I changed that clause to name `spine_gait.json` and the stride count. Left alone, it would have
  named a source the column no longer comes from. Nothing else in the record changed: the "governs" column, the Consequences
  (142.7 against 108.0 still holds) and the rest are untouched. Revert that clause if you want the record exactly as prompted.
- **Precision I chose.** Flexion and side bend take one decimal, like the bending columns. Twist takes two: the values are under 3 N m,
  where one decimal is off by up to 8 %, and `hold_pitch`'s 0.65 is stored at two decimals and cannot be rounded honestly to one.
  counter_rotate's side-bend p95 is stored as 23.65; the extract's unrounded 23.652 makes it 23.7.

## Tests

- `fy test tests/test_spine_loads.py` after the gait run: **27 passed** in 7.1 s, the gait comparison among them (finding 2).
- `fy test` (8 workers, `FY_BUILD_WORKERS=4`, envelope cache envelope-cache-4d0cae31273a pulled into the worktree first), with the record
  edit, `spine_gait.json` and this memo in the tree: **222 files ran, 0 reused** (a fresh worktree has no records); **3902 passed,
  0 failed, 29 skipped, 5 xfailed**, 955.6 s.
- `fy state` with this memo staged: **27 files ran, 195 reused (3499 tests); 436 passed, 0 failed, 1 skipped**, 93.1 s.
  **tests 3902/3931**, against memo 117's cloud 3858/3931. I did not break the 44 extra passes down. The gait comparison test is
  one of them: it was skipped in the cloud.

## Mistakes

- My first `fy test` started while Joe's scheduled `fy test --all` (task "freyja fy test --all (freyja)", main clone, started 12:20:57,
  about three minutes after my idle check passed) was running. At 8 workers beside its pool, the commit charge ran out (5.1 of 69.3 GB
  free). The runner died spawning a process (WinError 1455, paging file too small) after 32 s, with 15 files green and 3 marked FAIL with no
  tests. I stopped my orphaned pytest (test_bias.py, two processes), left the nightly alone, waited with `wait-idle.ps1` and ran again.
  This was the machine, not the branch, but I should have run `wait-idle.ps1` again before `fy test` and not only before the gait run.
- I drafted this memo with a placeholder first line, `STATE: PENDING`. My first `fy state` then failed
  `test_ui_library.py::test_g_c3_every_memo_its_summary_exactly_and_its_state_line`, which parses every memo's STATE line: 534 passed,
  1 failed in 29 files, 3399 tests reused in 193 files, 109.8 s. A well-formed line fixed it; the second `fy state` is below.

## Questions for Joe

- Accept record 0049's walking rows (D3, D4) as written: recommend **yes**.
- Should a later pass name `hold_pitch`'s tail strides at 1.6 m/s (finding 3), or test record 0005's estimate against the pre-0047 model
  (finding 4)? Neither changes a sizing number. I recommend neither, unless `hold_pitch` becomes the walking mode.
