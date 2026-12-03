# Arm speed source brief (for Claude Code): a sourced arm speed from Valevicius 2019, and the yaw screen rerun at it

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives. Then read:
- adr-0025 D4(d) to D4(f) and its Amendments, the entries of 2026-11-29 and 2026-12-02 above all;
- adr-0009 D4 and D6 (the task factors; T_rep defaults to T_cont);
- the shoulder demand brief's Inputs and decision 4, and `data/shoulder/inputs/demand.yaml` (the speed family, the swing strokes, and the Rosenberg 2024 entry, which is the pattern for a sourced row);
- memo 72's decision summary;
- memo 82, all of it: this brief answers its decisions 1 and 2;
- the yaw concept brief and its Amendment 1, whose rules Group B reuses unchanged unless this brief says otherwise;
- `catalog/actuators/_SCHEMA.md`, `catalog/reducers/_SCHEMA.md`.

This brief belongs to the Ariadne track. It has two groups, A then B, each closed by its own checkpoint. It closes no roadmap leaf and selects nothing.

Tag: Delegate, both groups. End each session with a few lines for Joe (the decision summary of `CLAUDE.md` rule 6, kept short).

## Purpose

Memo 82: no yaw concept passes at the basis rows (180 deg/s with 1 kg, 540 deg/s unloaded). One concept, K032100 on a GP 32 HP 103:1 in the Ø32 box, passes the loaded row and fails the unloaded row on input speed alone; it would pass at about 205 deg/s unloaded. Both rows are [design] and unsourced (adr-0025 D4(e)). The one sourced figure so far is Rosenberg 2024's mean elevation speed (85.7 deg/s, a mean, not a peak).

Joe has put Valevicius et al. 2019 in `data/literature/` (gitignored), as the open (accepted) manuscript: `data/literature/Valevicius 2019 Open Manuscript.pdf`. It reports upper-limb joint kinematics during two standardised functional tasks.

- **Group A** extracts what it reports on joint angular velocity, and proposes sourced speed rows from it. Joe picks the rows at Checkpoint A.
- **Group B** adds the chosen rows to the demand, and reruns the yaw screen at them, with two sensitivities memo 82 asked for: a Ø45 box with Parker's K044, and the static hold carried by a brake.

What a sourced row can and cannot say: the paper measures pick-and-place tasks. Its peaks are what daily manipulation needs. Faster expressive motion (a wave, a gesture) is not in it, so a row from it is a floor for "lifelike", not a ceiling. Say so in the memo; Joe decides how to use it.

## What this brief does not do

- It edits no decision record, roadmap node or thread record, and stamps nothing. Joe amends adr-0025 from the checkpoint.
- It changes nothing in the model, the sheet, `tools/envelope/` or any registry.
- It does not rerun the packaging check for pitch and roll (a later brief), except as `fy` requires when the demand changes (Group B, T5).
- It does not touch the UI schema test of memo 82 finding 9; that waits for an architecture brief.
- It commits no part of the PDF, and no figure or table copied from it. The extraction file holds numbers with citations, nothing else.

## T0. Housekeeping (Joe approves it by committing this brief)

- Retitle `catalog/actuators/_INDEX.md` "Actuator catalog: index" (memo 82 question 4). Change nothing else in it.

## Group A: what Valevicius 2019 reports

### T1. Read and extract

- Read the PDF with the Read tool, page by page. Identify: the tasks and their phases (movement segments); the joints and degrees of freedom reported; their angle conventions (the Euler or Cardan sequence for the shoulder, and whether elevation, plane of elevation and axial rotation are reported, or flexion, abduction and rotation); the participants (N, age, sex, handedness); the capture and filtering; and every table or figure that reports angular velocity.
- Extract into `data/shoulder/sources/valevicius2019.yaml` (authored, a new file and directory; add the CONVENTIONS section 2 row in the same commit), schema `literature-extract/1`, written in its header comment:
  - `citation`: authors, title, journal, year, DOI if printed, and `version: accepted manuscript (open), not the version of record`;
  - `file`: the repo-relative path of the gitignored PDF, and its sha256;
  - `conventions`: the angle definitions as the paper states them, quoted under 15 words or paraphrased, with the page;
  - `rows`: one entry per reported value of angular velocity: `{joint, dof, task, phase, statistic, value, unit, page, table_or_figure}`. `statistic` names exactly what the paper gives (mean of peaks, SD, max, median, IQR). Values read from a figure, not a table, carry `read_from: figure` and the reading's resolution; prefer tables.
  - `not_reported`: what the brief asks for and the paper does not give, said plainly (for example, no peak over all participants, or no axial rotation velocity).
- A value is typed once, from the PDF, and checked once: in the memo, a table listing each extracted value beside the PDF text it came from (page, the line or table cell). This is a one-off check, not a lasting test: the PDF is gitignored.

### T2. Proposed sourced rows (computed, not chosen)

- **Map to the demand's definition.** `demand.yaml#/speed` is the peak humerus angular speed of a 90° minimum-jerk stroke (sagittal and abduction families). State how each extracted row relates to it:
  - an elevation or flexion or abduction angular velocity of the humerus relative to the thorax maps directly;
  - a combined or a forearm or elbow velocity does not, and is reported only;
  - if the paper's shoulder angles are a Cardan sequence whose rates do not equal the humerus's angular speed (for example, a plane-of-elevation rate near zero elevation), say how large the difference can be, and stop and ask if it decides a row.
- **Candidate rows,** each as memo arithmetic from the extracted values, never a new measurement:
  - **R1, task peak:** the largest mean peak humeral elevation-type velocity over tasks and phases;
  - **R2, task peak plus spread:** R1's row plus 2 SD where an SD is given (about the 97.5th percentile of participants, if normal; say that the normality is assumed);
  - **R3, axial rotation:** the largest reported peak axial (internal or external) rotation velocity, for yaw as information. The demand has no axial stroke, so yaw's speed comes from the gimbal's rate gain on elevation strokes (memo 72: up to 2.28 on axes 1 and 3). Report whether the sourced axial rate is above or below what the elevation strokes already demand of q3.
  - Rosenberg 2024's mean, and its minimum-jerk peak (1.875 × mean), beside them.
- **Loaded and unloaded.** State what payload the tasks carry (the objects' masses, if printed). A row sourced from these tasks applies to the loaded row only as far as the objects resemble the 1 kg design payload; say how far.

### Gates (Group A)

- **G-A1.** Every extracted value appears in the memo's check table with its page and cell, and equals the PDF text as printed (the one-off check). Any value read from a figure is listed separately with its resolution.
- **G-A2.** `valevicius2019.yaml` loads, every row carries every key, and every `page` is within the PDF's page count (a test that reads the YAML only, not the PDF).
- **G-A3.** R1 to R3 equal their closed forms from the YAML to 1e-9, by a test.

**Checkpoint A.** Memo per `CLAUDE.md` rule 6. Lead with, in plain language:
- what the paper measured, on whom, and what it says about speed;
- R1, R2 and R3 beside the current rows (180 / 540 deg/s) and Rosenberg's;
- whether R1 or R2 is under about 205 deg/s, the unloaded row at which memo 82's 103:1 concept passes;
- what the paper cannot tell us (expressive motion; payload).

Then the gate table, the extraction check table, findings and questions. `fy state`, stop. Joe names the rows for Group B, and amends adr-0025 D4(e).

## Group B: the yaw screen at the sourced rows

Group B starts only after Joe names its rows in the prompt or in an amendment to this brief. Until then the basis stays 180 / 540.

### T4. Add the rows to the demand

- Add each row Joe names to `data/shoulder/inputs/demand.yaml#/speed/family`, with its source pointing to `data/shoulder/sources/valevicius2019.yaml` by address (`#/rows/<n>`) and to adr-0025's amendment, as the Rosenberg entry does. Keep 180 to 720 in the family.
- Regenerate `data/shoulder/demand.json`. Every existing row's numbers stay byte-identical (a test, G-B1).

### T5. What the demand change stales

- Run `fy thread build` and `fy thread impact` on the changed addresses. List every generated output and work item it moves. `upper_arm.json` reads only `demand.yaml#/gravity/value` and must stay current (address-level hashing); if it does not, stop and report.
- Regenerate `data/shoulder/packaging.json` only if a test requires it (its inputs hash covers `demand.json` by address), and say whether any verdict moved. Its speed rows stay 360 / 720 as authored: the packaging rerun is a later brief.

### T6. The yaw screen, rerun

`analysis/yaw_concepts.py` with the basis rows set to Joe's sourced rows, by inputs file, not code. Everything else as the yaw concept brief's Group B and Amendment 1. Report 180 / 540 beside it, as information.

Two sensitivities, each its own block in `yaw_concepts.json`, neither changing the basis verdicts:

- **S-D45: a Ø45 box with Parker's K044** (memo 82 decision 2, Joe: yes).
  - The box: the longest coaxial Ø45 cylinder in Group A's room, computed by `yaw_room`'s own box function over the committed profile, read by address from `data/shoulder/yaw_room.json`. Report its station range; memo 82 finding 5 says the profile holds Ø45.0 from 84 to 144 mm below the SJC and wider above.
  - The motor: K044 in its published stacks, entered in `catalog/actuators/` as the K032 entries were (`actuator-spec/v1`, datasheet pages cited, the 7Y winding).
  - Screen every reducer that fits Ø45 against it, at the basis and at 180 / 540.
- **S-H: the static hold carried by a brake or a self-locking stage** [design, this brief]. Yaw's continuous rows come from the 1 kg static hold (4.74 N·m × 1.25). A held pose need not load the motor or wear the reducer:
  - motor: drop the static-hold continuous row; keep the peak rows. State that the motor's continuous duty is then unchecked until a duty cycle exists (the swings' recurrence class, adr-0009);
  - reducer: check the static hold against its repeated-peak torque where published, else its rated torque, instead of the rated torque alone (a strain wave's rated torque is a life rating at speed; a stopped reducer does not cycle);
  - the brake is not sized. Report each concept's unused length in its box, so Joe can see whether a brake of a given length would fit.
- Report, for S-H, which concepts pass that failed at the basis, and on which row each still fails.

### Gates (Group B)

- **G-B1.** demand.json's existing rows are byte-identical before and after T4; the new rows exist and equal the script's closed form at their speed.
- **G-B2.** The yaw screen's basis now reads the rows from the inputs file: a test that changes the inputs file's basis moves the verdict rows and nothing else.
- **G-B3.** S-D45's box equals `yaw_room`'s function on the profile, by test; K044's values equal its entry; a mutation moves its rows.
- **G-B4.** S-H on a synthetic concept: a reducer that fails rated torque on the hold and passes its repeated peak passes S-H and fails the basis.
- **G-B5.** As memo 82's G-B4: address-level hashing and byte-identical rebuilds, for every output this group writes.

**Checkpoint B.** Memo. Lead with the trade table of memo 82, at the sourced basis, then at S-D45 and S-H. Say first whether any concept passes at the basis. Then the gates, findings, questions. `fy state`, stop.

## Stop and ask before

- Choosing a row's statistic that the paper does not give (for example, a percentile it does not report).
- Any mapping from the paper's angles to the humerus's speed that decides a row (T2).
- Interpolating demand between speeds (do not; add a row).
- Any change under `tools/envelope/`, adding a dependency, editing a catalog file Joe wrote (beyond T0).
- More than one web motor (K044) or any new reducer in this brief.

## Report as a finding

- The paper reports no peak angular velocity for the humerus at all, or only figures. Extract what there is and stop at Checkpoint A.
- The accepted manuscript disagrees with itself (a table against the text). Report both; the published version of record would settle it, and Joe can try to get it.
- A sourced row above 540 deg/s.

## Decisions this brief makes (Joe approves them by committing it)

1. Valevicius 2019's open manuscript is an admissible source for the speed rows, cited as the accepted manuscript, until the version of record is in hand.
2. A sourced row is a floor for lifelike motion, not a ceiling; Joe decides at Checkpoint A whether it replaces or sits beside the [design] rows.
3. The extraction is authored data with page citations, checked once by hand against the PDF, never committed with the PDF.
4. S-D45 and S-H are sensitivities; neither changes a basis verdict.
5. The packaging rerun for pitch and roll is not in this brief.

## Prerequisites for Joe

- `CLAUDE.md`'s Current Ariadne brief line points here. Commit, then prompt Code in a fresh session with this path, its `sha256sum` prefix and "T0, then Group A".

## Amendment 1 (2026-12-02, after memo 83; Group B's rows)

Joe signed off Checkpoint A (memo 83's gate table) and named Group B's rows, by chat; adr-0025's Amendments entry of 2026-12-02 (second entry) records them. Group A is done. Group B may start. Its prompt need not name rows: this amendment does.

### The rows (replaces "Group B starts only after Joe names its rows")

- **Basis:** 180 deg/s loaded with 1 kg [design], and **331.8 deg/s unloaded** [sourced floor: R2, `valevicius2019.yaml#/rows` 132 and 133]. Every pass and fail in Group B is judged at this basis.
- **Information, reported beside the basis and deciding nothing:**
  - 540 deg/s unloaded (the old basis, the expressive row);
  - 360 deg/s loaded (the old loaded row);
  - R1 = 221.8 deg/s unloaded (row 132).
- **T4:** add 221.8 and 331.8 to `demand.yaml#/speed/family` (the family becomes 180, 221.8, 331.8, 360, 540, 720). Each new entry's source points to the YAML rows by address and to adr-0025's amendment. Do not interpolate between rows: `demand.json` holds a row for each speed.
- **T6's basis** is these rows, set by the inputs file, not code (as the brief says). The yaw screen's rows at 180 / 540 from memo 82 stay in `yaw_concepts.json` as the information block.

### Settled by Joe, not to be re-asked

- The mapping is direct: the shoulder flexion/extension rate is the humerus's peak speed (memo 83 question 2).
- Tables 3 and 4 of the paper stay untyped (question 3).
- The version of record is not needed (question 5). Valevicius 2018 is not part of this brief.

### Report at Checkpoint B, in addition

- For the concept that came closest at memo 82's basis (K032100 on a GP 32 HP, 3-stage 51:1, Ø32 box), its utilisation on every row at the new basis. Say which rows were binding at 540 and are no longer, and which do not depend on the speed row at all.
- Which concepts pass at S-H and S-D45, and on which row the others still fail.
- Whether the sourced row, as the unloaded basis, leaves pitch and roll's 2026-11-29 packaging verdicts unchanged or improves them. Report only: the packaging rerun is a later brief (decision 5).

### Decision this amendment makes (Joe approves it by committing it)

6. Group B's basis is 180 deg/s loaded and 331.8 deg/s unloaded; 540 deg/s unloaded, 360 deg/s loaded and 221.8 deg/s are information.
