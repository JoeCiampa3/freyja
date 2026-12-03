STATE: base 8f388150cddc | brief architecture sha256:cbb8d3e98538, ariadne sha256:85e17c128aa5 | snapshot sha256:492fe816e6d8 | tests 3137/3141 | dirty yes

(dirty: this memo, untracked when `fy state` ran, and `docs/STATE.md`. `fy state` reported the full suite run on this tree content without repeating it (tree key 3c7ee17b08fe): 3111 passed, 30 skipped, 1 xfailed in 959.73 s under `fy test`; 3137/3141 as `fy state` counts; one strict xfail, memo 81's G-A2.)

# Memo 83: arm speed source brief, T0 and Group A: what Valevicius 2019 reports on arm speed

Brief: `docs/briefs/ariadne/arm-speed-source-brief.md`, sha256 `85e17c128aa5…`, matching the prompt's 85E17C128AA5 (LF, committed at d9f5412). T0, then Group A, Checkpoint A.

Nothing changed in the model, sheet, template, `pre_processor`, `tools/envelope/`, any registry, decision record, roadmap node, thread record or demand. Nothing is stamped. No part of the PDF is committed; the extraction holds numbers with page citations and quotes under 15 words.

Commits:
- b3a7820: T0, `catalog/actuators/_INDEX.md` retitled "Actuator catalog: index" (memo 82 question 4; line 1 only).
- 5baf51e: T1, `data/shoulder/sources/valevicius2019.yaml` and G-A2, with the CONVENTIONS rows.
- 8f38815: T2, `analysis/arm_speed_sources.py` and G-A3, with the CONVENTIONS row.
- Then this memo with `docs/STATE.md`.

## Decision summary

- **What the paper measured.** 20 healthy young adults (9 F, 11 M; 25.8 ± 7.2 y; 173.8 ± 8.3 cm), motion capture at 120 Hz, two standardised pick-and-place tasks (a pasta box to shelves and back; two bead-filled cups over a partition), 20 successful attempts each. It reports, per movement, the group mean of each trial's **peak angular velocity** of ten joint angles, with the between-participant SD (Tables 1 and 2). No maximum, no percentile, no per-phase split, no velocity figure.
- **What it says about speed.** The shoulder's fastest angle is flexion/extension: **221.8 ± 55.0 deg/s** (Cup Transfer, Movement 3, a reach from Home) and 221.3 ± 39.6 (Pasta Box, Movement 3). Abduction peaks at 94.7; axial rotation at **178.7 ± 54.2**. The elbow (270.3), forearm (293.0) and wrist (288.5) are faster than the shoulder. adr-0025 D4(e)'s secondary citation "100 to 221 deg/s" is confirmed: the shoulder flexion rows run 100.4 to 221.8.
- **The candidate rows** (memo arithmetic, `analysis/arm_speed_sources.py`):

| Row | deg/s | Beside |
|---|---|---|
| R1 task peak (mean peak, shoulder flexion, Cup M3) | **221.8** | loaded basis 180 (R1 is 1.23 ×); unloaded basis 540 (0.41 ×) |
| R2 = R1 + 2 SD (≈ 97.5th percentile of participants' mean peaks, normality assumed) | **331.8** | 0.61 × 540; below the old loaded 360 |
| R3 axial rotation (mean peak, Cup M3; information for yaw) | **178.7** (+2 SD: 287.1) | q3 already sees 410.9 deg/s from the 180 deg/s elevation strokes (worst over R) |
| Rosenberg 2024 mean / its minimum-jerk peak (× 1.875) | 85.7 / 160.7 | R1 is 1.38 × Rosenberg's peak |

- **Neither R1 nor R2 is under 205 deg/s.** Memo 82's 103:1 concept stops passing at **205.13 deg/s** (540 / 2.6325, reducer input speed, linear in the row). R1 is 8.1 % above it, R2 62 %. So that concept fails a row at R1 on speed alone, loaded or not.
- **One mapping question can move R1 across 205** (the brief's stop-and-ask): the paper's velocities are rates of Cardan angles, not the humerus's angular speed. With abduction as the middle angle, the humerus speed at R1's instant is at least cos 28.4° × 221.8 = **195.1 deg/s**, and it can be higher (axial and abduction rates add). The sequence is in Boser 2018 (not in hand). This does not affect R2 (≥ 291.9 by the same bound).
- **What the paper cannot tell us.**
  - Expressive motion (a wave, a gesture) is not in it: a row from it is a floor for "lifelike", not a ceiling.
  - Payload: no object mass is printed, and a peak per movement mixes the unloaded reach and the loaded transport. The text puts R1 (Cup M3) in the reach, an empty hand. So it says nothing about 180 deg/s with 1 kg.
- **Decisions for you** (recommendation first):
  1. **Group B's rows.** Recommended: **unloaded basis R2 = 331.8 deg/s** [sourced floor] in place of 540; **keep 180 deg/s with 1 kg** [design] (the paper neither supports nor refutes it); add **R1 = 221.8** to the family as information; keep 540 in the family as the [design] expressive row. Alternatives: R1 for both rows; or R1 loaded and R2 unloaded.
  2. **The mapping:** take the Cardan flexion rate as the humerus speed (the brief's direct mapping; recommended), or first get Boser et al. 2018 for the sequence. Only the R1-against-205 comparison depends on it.
  3. **Tables 3 and 4** (ICC, SEM, MDC of each peak velocity) are identified and not typed. Recommended: leave them.
  4. **The version of record and Valevicius 2018 (PLoS One, the tasks' paper, which may give the object masses):** worth getting before the loaded row is sourced.
  5. Sign off the gate table.
- **What would change this:** the Cardan sequence (R1 against 205 only); object masses near 1 kg (would let R1 or R2 source the loaded row); a source for expressive arm speed (would source 540 or replace it).

## Gates (Group A)

| Gate | Result | Numbers |
|---|---|---|
| G-A1 extraction check | pass | 210 values (70 cells of Tables 1 and 2) typed once; a second reading of PDF pages 29 to 32 agrees on all 70 cells (table below). 13 text values restate their rows (rounded; the test checks each). No value is read from a figure: no figure plots velocity. |
| G-A2 the YAML | pass | `tests/test_literature_extract.py`, 13 tests, the YAML only: loads as `literature-extract/1`; every row carries the 9 keys; every page in 1..36; each cell typed once; the validator fails on 9 broken copies (a missing key, page 37, page 0, a figure value without its resolution, a bad `restates`, a bad sha256, a convention without a page, empty `not_reported`). |
| G-A3 R1 to R3 | pass | `tests/test_arm_speed_sources.py`, 8 tests: R1, R2, R3 equal the test's own closed forms from the YAML to 1e-9 and the memo's 221.8 / 331.8 / 178.7; a mutated row moves R1, R2 and R3; Rosenberg's peak, the 205.13 deg/s limit, the Cardan bound and the q3 speeds equal their closed forms. |

Joe signs off this table.

## The candidate rows

From `python analysis/arm_speed_sources.py` (it writes nothing). Rows are indices into `valevicius2019.yaml#/rows`.

| Row | deg/s | Read from | Definition |
|---|---|---|---|
| R1 | 221.8 | row 132: Table 2 (p. 31), Cup Transfer, Movement 3, shoulder flexion/extension, mean of peaks | the largest mean peak over shoulder flexion/extension and abduction/adduction, both tasks, every movement |
| R2 | 331.8 | rows 132 and 133 (SD 55.0) | R1 + 2 SD |
| R3 | 178.7 | row 156: Table 2, Cup Transfer, Movement 3, shoulder internal/external rotation (SD 54.2) | the largest mean peak axial rotation; + 2 SD = 287.1, information |
| Rosenberg 2024 | 85.7 / 160.7 | `demand.yaml#/speed/sourced/0` | the mean as given / 1.875 × the mean |

- **The runner-up is within 0.5 deg/s of R1:** Pasta Box, Movement 3, shoulder flexion/extension, 221.3 ± 39.6 (rows 33 and 34). Its R2 would be 300.5. Both tasks' fastest shoulder movement is the third, a reach across or back across the body.
- **Abduction is slow:** at most 94.7 ± 28.2 (Pasta M3). R1 is a flexion row.
- **R2's meaning.** The SD is between participants' mean peaks. 2 SD above the mean covers about 97.5 % of participants' average fastest reach if those are normal (assumed; the paper gives no distribution). A single trial of a fast participant can exceed it: the within-participant variability on R1's cell is 22.9 deg/s, and R2 does not include it.

### How the rows map to the demand's speed

`demand.yaml#/speed` is the peak humerus angular speed of a 90° minimum-jerk stroke.

- **Shoulder flexion/extension and abduction/adduction** are angles of the upper arm (relative to the trunk, by the paper's setup; the parent segment is not printed). By the brief, they map directly: a peak is a peak, so no 1.875 factor.
- **Elbow, forearm, wrist and trunk rows** do not map; they are in the YAML and reported only.
- **The Cardan difference** (brief T2, third bullet). The velocities are rates of Cardan angles from "joint angle time series" (p. 11). For a sequence whose middle angle is β, the humerus's angular velocity is ω = α̇ e₁ + β̇ e₂′ + γ̇ e₃″, and:
  - the middle angle's rate is exact: |ω| ≥ |β̇|;
  - the first and third angles' rates are not: |ω| ≥ |α̇| cos β, and |ω| can exceed |α̇| by up to |β̇| + |γ̇|.
  - The sequence is in Boser et al. 2018 (ref. 19, not in hand). With flexion first and abduction in the middle (the common Z-X-Y order), β in R1's movement runs from the mean peak −0.6° to −0.6 − 27.8 = −28.4° (the `context` cells: mean peak angle and mean RoM, Table 2). So at R1's instant the humerus turns at **≥ 195.1 deg/s** (0.880 × 221.8). For the Pasta row: ≥ 200.9 (cos 24.8°).
  - The upper side is loose: the mean peaks of axial rotation (178.7) and abduction (94.5) in the same movement need not coincide with flexion's.
  - If flexion is the middle angle, R1 is a strict lower bound on the humerus's speed.
  - **It decides one thing:** whether R1 is above memo 82's 205.13 deg/s. On the table value it is (8.1 % above). On the lower bound it is not (195.1). Per the brief, I stop and ask (question 2). It decides nothing for R2: 0.880 × 331.8 = 291.9.

### R3 and yaw

- The demand has no axial stroke. Yaw's speed comes from the gimbal's rate gain on the elevation strokes: q3 runs at up to 2.2826 × the stroke speed (`demand.json#/D4/3/D1_peak_speed_rad_s`).
- At the 180 deg/s row that is **410.9 deg/s** worst over R (366.6 in the swing trials themselves); at 540, 1232.6.
- A pure twist about the humerus drives q3 alone at gain 1 (axis 3 is the humerus, the last rotation of R(q)). The sourced axial rate, **178.7 deg/s, is 0.43 × what the 180 deg/s elevation strokes already ask of q3** (287.1 with 2 SD: 0.70 ×). So yaw's speed is set by the elevation rows, not by axial rotation. If R1 became a row, q3 would see 2.2826 × 221.8 = 506.3 deg/s from it.

### Loaded and unloaded

- **The objects:** a box of pasta; two compliant cups ("Dixie") filled with therapeutic beads. **No mass is printed** (p. 10). The tasks' defining paper (Valevicius 2018, PLoS One, ref. 20) may give them.
- **No phase split:** each peak is over a whole movement (reach, grasp, transport, release). The text attributes Cup M3's flexion peak, R1's row, to "Reaching for the cups from the 'Home' position" (p. 15): an empty hand. Pasta M3's 221.3 cannot be assigned.
- So a row from this paper applies to the loaded 1 kg row only as far as a pasta box resembles 1 kg, which the paper does not let me say. It is an unloaded-or-light-object figure.

## Extraction check (G-A1)

Each cell's three values in `valevicius2019.yaml` beside the PDF cell as read the second time. Page = the PDF page (Table 1: 29 and 30; Table 2: 31 and 32). The cell is the table's row "Peak angular velocity (degrees/sec)", the column of the joint and DOF, the line of the movement; values are "Mean ± SD" then "WPV".

| Rows | Table, page | Joint, DOF | Movement | YAML: mean ± SD, WPV | PDF cell, second reading | Equal |
|---|---|---|---|---|---|---|
| 0-2 | Table 1, p. 29 | trunk flexion/extension | 1 | 20.9 ± 7.7, 5.4 | 20.9 ± 7.7, 5.4 | yes |
| 3-5 | Table 1, p. 29 | trunk flexion/extension | 2 | 15.8 ± 5.3, 3.8 | 15.8 ± 5.3, 3.8 | yes |
| 6-8 | Table 1, p. 29 | trunk flexion/extension | 3 | 19.9 ± 5.7, 4.3 | 19.9 ± 5.7, 4.3 | yes |
| 9-11 | Table 1, p. 29 | trunk lateral bending | 1 | 22.7 ± 6.7, 5.4 | 22.7 ± 6.7, 5.4 | yes |
| 12-14 | Table 1, p. 29 | trunk lateral bending | 2 | 13.6 ± 3.7, 3.0 | 13.6 ± 3.7, 3.0 | yes |
| 15-17 | Table 1, p. 29 | trunk lateral bending | 3 | 22.1 ± 4.7, 6.8 | 22.1 ± 4.7, 6.8 | yes |
| 18-20 | Table 1, p. 29 | trunk axial rotation | 1 | 44.7 ± 7.3, 6.7 | 44.7 ± 7.3, 6.7 | yes |
| 21-23 | Table 1, p. 29 | trunk axial rotation | 2 | 34.2 ± 7.6, 4.8 | 34.2 ± 7.6, 4.8 | yes |
| 24-26 | Table 1, p. 29 | trunk axial rotation | 3 | 59.9 ± 10.7, 8.4 | 59.9 ± 10.7, 8.4 | yes |
| 27-29 | Table 1, p. 29 | shoulder flexion/extension | 1 | 186.4 ± 35.9, 15.8 | 186.4 ± 35.9, 15.8 | yes |
| 30-32 | Table 1, p. 29 | shoulder flexion/extension | 2 | 191.1 ± 37.0, 14.3 | 191.1 ± 37.0, 14.3 | yes |
| 33-35 | Table 1, p. 29 | shoulder flexion/extension | 3 | 221.3 ± 39.6, 20.4 | 221.3 ± 39.6, 20.4 | yes |
| 36-38 | Table 1, p. 29 | shoulder abduction/adduction | 1 | 72.3 ± 20.8, 9.6 | 72.3 ± 20.8, 9.6 | yes |
| 39-41 | Table 1, p. 29 | shoulder abduction/adduction | 2 | 75.8 ± 28.9, 11.0 | 75.8 ± 28.9, 11.0 | yes |
| 42-44 | Table 1, p. 29 | shoulder abduction/adduction | 3 | 94.7 ± 28.2, 11.2 | 94.7 ± 28.2, 11.2 | yes |
| 45-47 | Table 1, p. 29 | shoulder internal/external rotation | 1 | 141.2 ± 30.0, 16.0 | 141.2 ± 30.0, 16.0 | yes |
| 48-50 | Table 1, p. 29 | shoulder internal/external rotation | 2 | 116.2 ± 19.7, 14.7 | 116.2 ± 19.7, 14.7 | yes |
| 51-53 | Table 1, p. 29 | shoulder internal/external rotation | 3 | 167.6 ± 31.2, 20.1 | 167.6 ± 31.2, 20.1 | yes |
| 54-56 | Table 1, p. 30 | elbow flexion/extension | 1 | 260.3 ± 48.4, 20.6 | 260.3 ± 48.4, 20.6 | yes |
| 57-59 | Table 1, p. 30 | elbow flexion/extension | 2 | 257.9 ± 43.4, 18.6 | 257.9 ± 43.4, 18.6 | yes |
| 60-62 | Table 1, p. 30 | elbow flexion/extension | 3 | 256.2 ± 43.3, 18.4 | 256.2 ± 43.3, 18.4 | yes |
| 63-65 | Table 1, p. 30 | forearm pronation/supination | 1 | 293.0 ± 63.5, 45.6 | 293.0 ± 63.5, 45.6 | yes |
| 66-68 | Table 1, p. 30 | forearm pronation/supination | 2 | 164.0 ± 51.4, 29.8 | 164.0 ± 51.4, 29.8 | yes |
| 69-71 | Table 1, p. 30 | forearm pronation/supination | 3 | 175.2 ± 42.6, 37.0 | 175.2 ± 42.6, 37.0 | yes |
| 72-74 | Table 1, p. 30 | wrist flexion/extension | 1 | 126.9 ± 29.0, 27.0 | 126.9 ± 29.0, 27.0 | yes |
| 75-77 | Table 1, p. 30 | wrist flexion/extension | 2 | 113.8 ± 33.4, 22.8 | 113.8 ± 33.4, 22.8 | yes |
| 78-80 | Table 1, p. 30 | wrist flexion/extension | 3 | 115.8 ± 33.7, 36.9 | 115.8 ± 33.7, 36.9 | yes |
| 81-83 | Table 1, p. 30 | wrist radial/ulnar deviation | 1 | 103.2 ± 36.9, 22.8 | 103.2 ± 36.9, 22.8 | yes |
| 84-86 | Table 1, p. 30 | wrist radial/ulnar deviation | 2 | 88.4 ± 21.9, 18.5 | 88.4 ± 21.9, 18.5 | yes |
| 87-89 | Table 1, p. 30 | wrist radial/ulnar deviation | 3 | 108.6 ± 23.4, 29.7 | 108.6 ± 23.4, 29.7 | yes |
| 90-92 | Table 2, p. 31 | trunk flexion/extension | 1 | 11.8 ± 3.8, 3.8 | 11.8 ± 3.8, 3.8 | yes |
| 93-95 | Table 2, p. 31 | trunk flexion/extension | 2 | 24.2 ± 6.9, 3.8 | 24.2 ± 6.9, 3.8 | yes |
| 96-98 | Table 2, p. 31 | trunk flexion/extension | 3 | 28.8 ± 9.1, 4.5 | 28.8 ± 9.1, 4.5 | yes |
| 99-101 | Table 2, p. 31 | trunk flexion/extension | 4 | 14.3 ± 5.0, 4.6 | 14.3 ± 5.0, 4.6 | yes |
| 102-104 | Table 2, p. 31 | trunk lateral bending | 1 | 10.6 ± 4.1, 2.3 | 10.6 ± 4.1, 2.3 | yes |
| 105-107 | Table 2, p. 31 | trunk lateral bending | 2 | 17.6 ± 6.2, 3.6 | 17.6 ± 6.2, 3.6 | yes |
| 108-110 | Table 2, p. 31 | trunk lateral bending | 3 | 15.6 ± 3.7, 3.8 | 15.6 ± 3.7, 3.8 | yes |
| 111-113 | Table 2, p. 31 | trunk lateral bending | 4 | 11.4 ± 3.2, 2.9 | 11.4 ± 3.2, 2.9 | yes |
| 114-116 | Table 2, p. 31 | trunk axial rotation | 1 | 22.0 ± 4.3, 3.9 | 22.0 ± 4.3, 3.9 | yes |
| 117-119 | Table 2, p. 31 | trunk axial rotation | 2 | 29.3 ± 7.1, 4.4 | 29.3 ± 7.1, 4.4 | yes |
| 120-122 | Table 2, p. 31 | trunk axial rotation | 3 | 39.9 ± 8.9, 5.5 | 39.9 ± 8.9, 5.5 | yes |
| 123-125 | Table 2, p. 31 | trunk axial rotation | 4 | 23.6 ± 6.9, 3.8 | 23.6 ± 6.9, 3.8 | yes |
| 126-128 | Table 2, p. 31 | shoulder flexion/extension | 1 | 136.0 ± 40.2, 14.1 | 136.0 ± 40.2, 14.1 | yes |
| 129-131 | Table 2, p. 31 | shoulder flexion/extension | 2 | 100.4 ± 27.3, 13.4 | 100.4 ± 27.3, 13.4 | yes |
| 132-134 | Table 2, p. 31 | shoulder flexion/extension | 3 | 221.8 ± 55.0, 22.9 | 221.8 ± 55.0, 22.9 | yes |
| 135-137 | Table 2, p. 31 | shoulder flexion/extension | 4 | 106.3 ± 24.7, 13.4 | 106.3 ± 24.7, 13.4 | yes |
| 138-140 | Table 2, p. 31 | shoulder abduction/adduction | 1 | 77.6 ± 21.7, 9.4 | 77.6 ± 21.7, 9.4 | yes |
| 141-143 | Table 2, p. 31 | shoulder abduction/adduction | 2 | 60.8 ± 15.7, 10.3 | 60.8 ± 15.7, 10.3 | yes |
| 144-146 | Table 2, p. 31 | shoulder abduction/adduction | 3 | 94.5 ± 33.0, 11.7 | 94.5 ± 33.0, 11.7 | yes |
| 147-149 | Table 2, p. 31 | shoulder abduction/adduction | 4 | 73.7 ± 17.4, 9.3 | 73.7 ± 17.4, 9.3 | yes |
| 150-152 | Table 2, p. 31 | shoulder internal/external rotation | 1 | 111.6 ± 53.5, 16.4 | 111.6 ± 53.5, 16.4 | yes |
| 153-155 | Table 2, p. 31 | shoulder internal/external rotation | 2 | 168.0 ± 32.9, 20.1 | 168.0 ± 32.9, 20.1 | yes |
| 156-158 | Table 2, p. 31 | shoulder internal/external rotation | 3 | 178.7 ± 54.2, 21.6 | 178.7 ± 54.2, 21.6 | yes |
| 159-161 | Table 2, p. 31 | shoulder internal/external rotation | 4 | 151.5 ± 36.0, 19.0 | 151.5 ± 36.0, 19.0 | yes |
| 162-164 | Table 2, p. 32 | elbow flexion/extension | 1 | 165.7 ± 39.4, 15.4 | 165.7 ± 39.4, 15.4 | yes |
| 165-167 | Table 2, p. 32 | elbow flexion/extension | 2 | 195.7 ± 39.3, 19.7 | 195.7 ± 39.3, 19.7 | yes |
| 168-170 | Table 2, p. 32 | elbow flexion/extension | 3 | 270.3 ± 51.9, 21.3 | 270.3 ± 51.9, 21.3 | yes |
| 171-173 | Table 2, p. 32 | elbow flexion/extension | 4 | 216.0 ± 37.3, 18.5 | 216.0 ± 37.3, 18.5 | yes |
| 174-176 | Table 2, p. 32 | forearm pronation/supination | 1 | 111.0 ± 21.7, 22.3 | 111.0 ± 21.7, 22.3 | yes |
| 177-179 | Table 2, p. 32 | forearm pronation/supination | 2 | 175.3 ± 42.3, 36.3 | 175.3 ± 42.3, 36.3 | yes |
| 180-182 | Table 2, p. 32 | forearm pronation/supination | 3 | 190.1 ± 46.0, 46.1 | 190.1 ± 46.0, 46.1 | yes |
| 183-185 | Table 2, p. 32 | forearm pronation/supination | 4 | 179.2 ± 59.4, 26.3 | 179.2 ± 59.4, 26.3 | yes |
| 186-188 | Table 2, p. 32 | wrist flexion/extension | 1 | 272.1 ± 69.7, 38.7 | 272.1 ± 69.7, 38.7 | yes |
| 189-191 | Table 2, p. 32 | wrist flexion/extension | 2 | 263.2 ± 71.1, 40.4 | 263.2 ± 71.1, 40.4 | yes |
| 192-194 | Table 2, p. 32 | wrist flexion/extension | 3 | 155.9 ± 59.8, 47.0 | 155.9 ± 59.8, 47.0 | yes |
| 195-197 | Table 2, p. 32 | wrist flexion/extension | 4 | 288.5 ± 61.5, 41.0 | 288.5 ± 61.5, 41.0 | yes |
| 198-200 | Table 2, p. 32 | wrist radial/ulnar deviation | 1 | 133.3 ± 37.7, 23.4 | 133.3 ± 37.7, 23.4 | yes |
| 201-203 | Table 2, p. 32 | wrist radial/ulnar deviation | 2 | 121.5 ± 40.6, 22.7 | 121.5 ± 40.6, 22.7 | yes |
| 204-206 | Table 2, p. 32 | wrist radial/ulnar deviation | 3 | 113.7 ± 35.3, 25.8 | 113.7 ± 35.3, 25.8 | yes |
| 207-209 | Table 2, p. 32 | wrist radial/ulnar deviation | 4 | 123.8 ± 35.8, 25.6 | 123.8 ± 35.8, 25.6 | yes |

Text values (Results), each restating its rows:

| PDF page (printed) | Text as printed | Rows | Table value |
|---|---|---|---|
| 14 (12) | "Trunk DOFs displayed the lowest angular velocities (14±4 to 60±11 degrees/sec)" | 12, 13; 24, 25 | 13.6 ± 3.7; 59.9 ± 10.7 |
| 14 (12) | "largest angular velocity values (above 250 degrees/sec) were observed for elbow flexion/extension" | 54, 57, 60 | 260.3, 257.9, 256.2 (but see finding 3) |
| 15 (13) | "Trunk DOFs displayed the lowest peak angular velocity values (11±4 to 40±9 degrees/sec)" | 102, 103; 120, 121 | 10.6 ± 4.1; 39.9 ± 8.9 |
| 15 (13) | "shoulder flexion/extension peak angular velocities (222±55 degrees/sec)" | 132, 133 | 221.8 ± 55.0 |
| 15 (13) | "shoulder internal/external rotation angular velocities (168±33 degrees/sec)" | 153, 154 | 168.0 ± 32.9 (but see finding 4) |

The `context` cells (angles, Table 2 p. 31 and Table 1 p. 29, shoulder abduction/adduction, Movement 3): peak angle −0.6 ± 5.9 and 2.4 ± 6.8; range of motion 27.8 ± 8.5 and 27.2 ± 8.9. The YAML holds the means.

## Findings

1. **The paper gives usable shoulder speeds, as tables.** Peak angular velocity per movement, as group mean of per-trial peaks ± between-participant SD, with WPV. No maximum, percentile, phase split or velocity figure (`not_reported`, 10 items).
2. **adr-0025 D4(e)'s secondary citation is confirmed.** "100 to 221 deg/s from a secondary citation of Valevicius 2019, unverified": the paper's shoulder flexion/extension rows run 100.4 (Cup M2) to 221.8 (Cup M3). The citation rounded the top down.
3. **Text against table (p. 14, printed 12):** "largest angular velocity values (above 250 degrees/sec) were observed for elbow flexion/extension", and "for shoulder, elbow, and wrist joints, flexion/extension ... displayed the largest peak angular velocities". Table 1's forearm pronation/supination, Movement 1, is **293.0 ± 63.5**, above every elbow row (≤ 260.3). True if "elbow" excludes the forearm; the table groups them as "Elbow/Forearm". It touches no candidate row.
4. **Text against table (p. 15, printed 13):** "changing the grasp to pick up the next cup in Movements 2 and 4 displayed larger shoulder internal/external rotation angular velocities (168±33 degrees/sec)". Table 2's Movement 3 is larger, **178.7 ± 54.2** (M2 168.0, M4 151.5, M1 111.6). R3 is the table's 178.7. The version of record would settle which is meant.
5. **Neither R1 nor R2 is under 205.13 deg/s** (memo 82's 103:1 concept's speed limit). R1 by 8.1 %, R2 by 62 %. The 103:1 concept fails at either on reducer input speed, loaded or unloaded (speed rows are exact in the row's speed, not interpolated).
6. **R1 against 205 depends on the Cardan sequence** (above; question 2). The lower bound is 195.1.
7. **No sourced row is above 540 deg/s.** The fastest mean peak of any DOF is 293.0 (forearm); R2 is 331.8.
8. **The young-adult population.** Mean age 25.8. Rosenberg's 60-year-olds' effortless movement peaks near 160.7; R1 is 1.38 × that.
9. **Angle-side, not checked further:** p. 13 (printed 11) calls −25 ± 7° "peak shoulder abduction" in Pasta M1, while Table 1 prints its peak as −6.1 ± 4.7 with RoM 19.1 (so −25 is the minimum). Whether the figure labels "+ve = abduction" I cannot read at the rendered resolution. Speeds are unaffected.

## What every number is

- **Typed from the PDF:** the 210 rows, 4 context cells, 13 text values, and the study's numbers, in `data/shoulder/sources/valevicius2019.yaml`, each with its PDF page.
- **Read by address:** Rosenberg's mean (`demand.yaml#/speed/sourced`), q3's speeds (`demand.json#/D4/3/...`), the 103:1 concept's u (`yaw_concepts.json#/concepts`, found by motor, reducer, ratio, box and fraction).
- **Computed:** `analysis/arm_speed_sources.py` (R1 to R3, Rosenberg's peak, the Cardan bound, the 205.13 limit, q3's speeds). Ratios in this memo (1.23 ×, 8.1 %, 0.43 × and the like) are memo arithmetic on those.

## Tolerances and choices

- **From the brief:** R1 to R3's definitions; 2 SD; 1e-9 (G-A3); 1.875 (Rosenberg, memo 72).
- **Mine:**
  - **`page` is the PDF page index** (1 to 36), so G-A2 can check it against the count; the printed number is PDF − 2 on pages 4 to 26 (`file.page_numbering`).
  - **"Elevation-type"** = shoulder flexion/extension and abduction/adduction (the brief's "flexion or abduction"); internal/external rotation is axial.
  - **Statistics named as the paper gives them:** "mean of peaks" (group mean, N = 20, of per-trial peaks), "SD" (between-participant), "WPV" (average within-participant variability, which the paper does not define further).
  - **Tables 3 and 4 not typed** (ICC, SEM, MDC of each peak velocity, N = 10): reliability statistics of the measure, not speeds; they feed no row (question 3).
  - **The Cardan bound** takes abduction as the middle angle and β's extremes as mean peak and mean peak − mean RoM (exact for the mean of the minimum only if peak means the maximum; the paper does not say).
  - **The 205.13 limit** from u rounded to 4 decimals in `yaw_concepts.json`: ± 0.004 deg/s.

## My mistakes

- **The second reading is not independent of the first.** Both readings are mine, in one session, with the first in context. It catches a mistyped digit; it would not catch a misread I made twice. Your spot check of a few cells (R1's and R3's at least: Table 2, PDF page 31) is the real check.
- **CRLF.** The YAML's rows came from a script's stdout on Windows and landed with CRLF; I converted it to LF before the T1 runs (the commit says so).
- **T0 had no test first:** nothing reads the title, so there was no test to fail.

## Questions for Joe

1. **Sign off the Group A gate table?**
2. **The Cardan mapping (the brief's stop-and-ask):** take shoulder flexion/extension's rate as the humerus's speed (recommended; the brief's direct mapping, and it decides nothing unless R1 itself is a basis row), or get Boser et al. 2018 for the sequence first?
3. **Tables 3 and 4:** leave untyped (recommended), or extract the shoulder's SEM and MDC?
4. **Group B's rows** (decision 1 above): unloaded R2 = 331.8 with loaded 180 kept [design] and R1 beside (recommended), or another combination? And the amendment to adr-0025 D4(e).
5. **Sources to fetch:** the version of record (findings 3 and 4) and Valevicius 2018 (object masses)?

## Timings

| Run | Result |
|---|---|
| T0, `fy test` | 3090 passed, 30 skipped, 1 xfailed, 994.13 s; `--quick` 1427 passed, 1 skipped, 231.36 s |
| T1, `fy test` | 3104 passed, 29 skipped, 1 xfailed, 1042.72 s; `--quick` 1427 passed, 1 skipped, 229.17 s |
| T2, `fy test` | 3111 passed, 30 skipped, 1 xfailed, 959.73 s; `--quick` 1427 passed, 1 skipped, 230.38 s |
| New tests alone | `test_literature_extract.py` 13 passed, 0.31 s; `test_arm_speed_sources.py` 8 passed, 0.67 s |
