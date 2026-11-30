STATE: base 457e6e540946 | brief architecture sha256:bd2d997fe5e8, ariadne sha256:a2f27cb3e2e1 | snapshot sha256:492fe816e6d8 | tests 2774/2777 | dirty no

(`fy state` ran on the committed tree at 457e6e5, clean, and ran the full suite itself: 2774 passed, 0 failed, 3 skipped, 26 `inputs` tests not run again, 911 s (finding 12). No xfail. This memo and `docs/STATE.md` are committed together after it.)

# Memo 76: the upper arm's characterization file (Checkpoint F), after hinge axes as addresses (T10a) and the schema additions (T10b)

Brief: `docs/briefs/ariadne/upper-arm-characterization-brief.md`, Amendment 4 (T10a, T10b), then Group F (T11). Its sha256 `a2f27cb3e2e1…` matches the prompt's A2F27CB3E2E1 (LF, no mismatch). One checkpoint, reached. The session spanned two days: Joe paused it after T10b's suite and resumed it the next day.

Commits, in order:
- 7b0617d: T10a.
- 84dd862: T10b.
- 457e6e5: T11 (one commit, coupled, said before building).
- Then this memo with `docs/STATE.md`.

What did not change: the model, the template, `pre_processor`, the sheet, every decision record and roadmap node, `CLAUDE.md`, the T5 inputs file and every authored thread record except the new work item. `CONVENTIONS.md` changed twice, each in its task's commit (rule 7): section 3 (T10a) and section 8 (T10b). Nothing is stamped, no record is set `active`, and `work.upper-arm-cad` stays `current`.

Joe ruled on two questions this session, before anything was built: the hinge axis's address (finding 1) and how G-F4 is shown (finding 2).

## Decision summary

- **What this means for Freyja.** The upper arm now has its characterization file, `data/characterization/upper_arm.json`: the room, the range, the interfaces and every demand load at both interface frames, in the right-side CAD frame. Every number in it is read from one of the 111 addresses its work item consumes, or computed from them by committed code. It is the input end of the Ariadne loop: `rm.v1-upper-arm-requirements` is authored from it.
  - **Normal use is small**: at most **6.33 N·m** about the elbow hinge and **14.6 N·m** at the shoulder (swing S3).
  - **Falls govern every force and every bending moment that matters**: **30 kN** through both frames, **316.5 N·m** across the elbow (band 210.8 to 422.3 over the 7 mm bar), and at the shoulder **120 N·m** at the governing γ = 0, rising to **643 N·m** at γ = 45°. The file names 643 N·m as what the proximal structure's rating will need.
  - **The elbow's room is tight under flexion**: the inner shells first touch at **78°**, well inside the 157° mechanism end (memo 65's result, carried unchanged).
- **Numbers, each beside its reference:**
  - G-L1 static hinge torque **5.0006 / 3.4471 / 1.8936 N·m** against adr-0008's 5.00 / 3.45 / 1.89. Unchanged from memo 74 to the last digit: `loads()` is byte-identical except its provenance line (G-T4).
  - Hand-arm fall moment **316.5 N·m** against adr-0008's 320 (inside the band).
  - Lateral family **120.0 / 642.8 N·m** (γ = 0 / 45°) against memo 74's 120 / 643.
  - Addresses: **2187 of 2197** existing addresses keep their hash after T10a. The 10 that moved are the joint documents' whole-document pointers, which gained `hinge_axes` (G-T2).
  - Consumes: **111** addresses. The file's `consumes`, the work item's `consumes`, and what a recording resolver saw are the same set (G-F3).
  - Full suite at the T11 commit: **2749 passed, 28 skipped, 0 failed, 921 s** (memo 74: 2668 passed, 854 s).
- **Decisions for Joe** (my recommendation first):
  1. **Sign off `rm.v1-upper-arm-char-file`'s work, and stamp `work.upper-arm-characterization`.** Recommended: **yes**. The leaf reads `awaiting` until the stamp, as the brief expects. Your prompt did not call for the stamp, so I did not stamp.
  2. **G-F4 as written cannot pass** (finding 2). Recommended: **accept the two substitutes in the gate table**, and decide whether `fy thread impact --edit` should learn to edit tracked files in memory and report unstamped consumers. That is a small tooling brief, not done here.
  3. **The file is 286 KB, mostly the static sweep** (6 rows × 163 angles × 5 vectors). Recommended: **keep it**. It is the full demand the requirements are authored from, and the governing selection sits in `interfaces`.
- **What would change this:** a sourced loaded arc (narrows the payload claim; nothing recomputed); a forearm or hand over its mass budget (moves every static and swing row); adr-0008 D6(h)'s off-line moment once the shoulder hardware exists (replaces the idealised zero at the shoulder); the round yield surface failing (adr-0025 D7(d): the 30 kN rating rises).

## Gates

### T10a: hinge axes as addresses

| Gate | Result | Numbers |
|---|---|---|
| G-T1 | pass | 10 joints list `hinge_axes` for exactly their `bound_hinges` (33 hinges, every hinge of the model). Each axis equals the XML attribute normalised (an independent parse). Every clinical factor equals `tools/envelope/foreign.clinical_factor` through mujoco (33 of 33). `thread/derived/jnt.elbow.json#/hinge_axes/elbow_right` → `{axis: [0, −1, 0], clinical_factor: 1}`: memo 74's axis, factor +1. |
| G-T2 | pass | Before the change I enumerated 2197 addresses: every address string in the records, stamps and CAD sidecars, and every JSON pointer into every derived document and `graph.json`. After: 2187 unchanged; 10 moved, exactly the ten `thread/derived/jnt.*.json#` whole-document pointers, each of which gained a key; 0 gone. G-S5's test passes; `work.upper-arm-cad` is `current`. |
| G-T3 | pass | A model with the elbow axis flipped moves the address's hash, and the factor becomes −1. The left elbow and the hip keep their hashes. After T11: with an in-memory baseline stamp of the work item, the same flip turns it `stale`, with the hinge address the one moved; `fy thread impact <hinge address>` lists it. |
| G-T4 | pass | `loads()` before and after, canonical JSON: identical except `report.hinge`, which drops `model` and `model_sha256_12` and gains `address`. Its consumes grew from 93 to 94 (the hinge address). |
| G-T5 | pass | `fy thread build`: 0 errors, 0 warnings. Full suite at 7b0617d: 2706 passed, 28 skipped, 0 failed, 850 s. |

### T10b: schema additions

| Gate | Result | Numbers |
|---|---|---|
| G-T6 | pass | The existing fixture (`tests/fixtures/characterization/minimal.json`) validates unchanged, by the schema and by `writer.errors`. A copy with a family and a note validates. The schema keeps `$id` `segment-characterization/1`. |
| G-T7 | pass | Each fails for its own reason: two governing rows (`maxContains`); none (`contains`); a `worst` that is not the largest \|moment\| (`writer.errors` only: the schema alone passes it, and a test pins that). Also failing: a `worst` of the wrong magnitude, no `worst`, a row without a source or with a source that is not an address, an unknown row key, an empty note. |
| Ties | done | A tie list longer than 5 becomes its count, its first and last members, and the angle and instant ranges (`writer.tie_note`), in the wrench's `note`. The elbow's axial force: "tied within 0.001 N with 163 others, from 'static: design payload, -4 deg' to 'S2: start -4.7 deg, flexing, t 0.0000 s'; static rows at 162 angles, -4 to 157 deg; swing instants: 1, t 0.0000 to 0.0000 s". The full list stays in `loads()`'s report. Full suite at 84dd862: 2719 passed, 29 skipped, 0 failed, 780 s. |

### Group F

| Gate | Result | Numbers |
|---|---|---|
| G-F1 | pass | `data/characterization/upper_arm.json` passes `writer.errors` (the schema and the family rule): 0 errors, fresh and committed. |
| G-F2 | pass | Two builds render byte-identical (285,994 bytes); the committed file equals a fresh build. The banner's `inputs` is sha256:59d7a53181dd, the hash of {address: hash} over `consumes`; it did not move when the work item record was added (the record changes `seg.upper_arm`'s `consumed_by`, which the file does not read). No path, no timestamp. |
| G-F3 | pass | A resolver wrapped around the build recorded every address asked: the set equals the file's `consumes` and the work item's `consumes`, 111 each, the hinge address among them. Nothing under `sim/models/` or `catalog/`. No module under `tools/characterization/` names `freyja.xml` or imports ElementTree. |
| G-F4 | **fails as written; passes in substance** (finding 2) | As written: `fy thread impact --edit` refuses the CSV cell, the T5 input and the hinge axis ("only thread records and snapshot values are editable"). On the snapshot and the case energy it runs, but it can list no status change for an unstamped item. Substitutes, both tested: (a) `fy thread impact <address>` lists `work.upper-arm-characterization` for all five rows and lists none for `snapshot#/thigh_right_mass`; (b) a build with an in-memory baseline stamp turns the item from `current` to `stale` on each of the five edits, every moved address overlapping the edit, and leaves it `current` on the thigh's mass. The CSV and inputs edits go through an in-memory override of the file document, the hinge through a re-parsed model. |
| G-F5 | pass | `fy thread build`: 36 records, 2 work items, 0 errors, 0 warnings. Full suite at T11: 2749 passed, 28 skipped, 0 failed, 921 s. Every computed value and its function: the table below. |

## The file, for Joe (one page)

**Frame.** Right-side CAD frame of `seg.upper_arm`: origin at the shoulder joint centre, x anterior, y proximal, z lateral, mm. The zero pose. The loads pose only the elbow, and the wrist is held at 0, with memo 74 finding 10's reason in the frame statement.

**Anchors.**
- Shoulder (0, 0, 0): bar `unstated` (adr-0045 D6(b)).
- Elbow (0, −255.23, 0): 7 mm, mostly anteroposterior.
- Wrist (0, −514.67, 0): 5 mm.
- Axis tilt bound 1.571°, from the elbow's bar over the segment length.

**Interfaces.**

| Interface | Joint station | Bracketing rows |
|---|---|---|
| Shoulder | 36.0 | 30.0 and 40.0 |
| Elbow | 291.23 | 290.0 and 291.2 |

- Each row carries its ray labels: skin, or cut plane by the conservative rule.
- Each interface carries 8 governing wrenches, one per component, each naming its case.

**What governs.** Every magnitude is a fall; the components are mixed.

| Component | Shoulder | Elbow |
|---|---|---|
| force x, y | lc.fall-hand-arm, tied with backward | lc.fall-hand-arm, tied with backward |
| force z | lc.fall-shoulder-lateral, 30 kN | static, 1 kg: 21.3 N at every angle (the 163-way tie, now a count) |
| moment x | lc.fall-shoulder-lateral, 120 N·m | S3, 5.00 N·m |
| moment y | S3, 4.75 N·m | S3, 5.01 N·m |
| moment z | S3, 14.56 N·m | lc.fall-hand-arm, 316.5 N·m (the hinge), tied with backward |
| \|F\| | 30 kN, three falls tied | 30 kN, the hand-arm pair |
| \|M\| | lc.fall-shoulder-lateral, 120 N·m | the hand-arm pair, 316.5 N·m |

**The fall cases.** All three reach the upper arm through `fall_contacts`; all are `structural`, 30 kN.
- lc.fall-hand-arm and lc.fall-hand-arm-backward: 430 J. Contact at the wrist at the 4.7° extension stop. Compression along the hand-to-shoulder line, with the elbow moment band. At the shoulder the moment is idealised zero, with adr-0008 D6(h) carried as an open item.
- lc.fall-shoulder-lateral: 540 J. Skin at s = 40 mm, 34.30 mm lateral.
  - `direction_family`: γ −15 / 0 / 15 / 30 / 45° give moments of 382.2 / 120.0 / −150.4 / −410.6 / −642.8 N·m about x.
  - γ = 0 governs. `worst` is γ = 45°, 642.76 N·m, labelled as the moment the proximal structure's rating will need.
  - The shoulder wrench's note: the moment is carried by the proximal structure and the gimbal bypass (adr-0025 D6(e)). The elbow wrench is zero, with a note saying why.

**Room and ROM.**
- Volume 0.8346 l inside the 5 mm shell, over 31 station rows.
- Anatomical range −4.7° to 150°; mechanism −4.7° to 157°.
- The loaded arc is `source_needed`.
- Flexion clearance with the 25 mm zones excluded: the inner shells first touch at 78°.

**What is provisional, and why.**
- The payload rows are claimed beyond the loaded arc, whose bounds are unsourced (adr-0008 D2).
- The swing rows are provisional (adr-0008 D3).
- The shoulder mounts' off-line moment is open; it waits on the shoulder detail design.
- The 30 kN rating stands on adr-0025 D7(d)'s round yield surface.

## Every computed value and its function (G-F5)

| Value in the file | Function |
|---|---|
| frame axes, anchors' positions | `geometry.Segment.anchors`, `cad_axes`, `to_cad` |
| axis tilt bound | `geometry.Segment.tilt_bound` |
| interface frames, bracketing rows, ray labels, offsets | `geometry.Segment.interfaces`, `bracket`, `section_row`, `ray_label` |
| ROM: anatomical, mechanism, sign, loaded arc | `geometry.Segment.rom` |
| flexion clearance rows (read, not computed) | `geometry.Segment.flexion_clearance` |
| volume and station rows (read; converted to CAD y) | `geometry.Segment.volume`, `y_of` |
| static rows: per-angle maxima, magnitudes, governing direction | `loads.Loads.static` (`gravity_maps`, `sphere_max`) |
| swing rows: inertia, peak speed and acceleration, maxima | `loads.Loads.swing` (`minimum_jerk_constants`, `inertia_about_hinge`, `swing_samples`) |
| hand-arm fall: contact, force line, wrenches, moment band | `loads.Loads._anchor_case` |
| lateral fall: contact, normal, wrenches, direction family, worst | `loads.Loads._skin_case` |
| governing wrench per interface and component | `loads.Loads.governing`, `_offer`, `_mag_max` |
| tie notes | `writer.tie_note` |
| `open`, `consumes`, `inputs`, `generated_by` | `writer.characterize` |
| hinge axis and clinical factor (read by address) | `thread.build.hinge_entry`, at `fy thread build` |

The authored inputs are those of T5 and Amendment 2 (`data/characterization/inputs/upper_arm.yaml`, 19 addresses), each checked against its clause by `tests/test_characterization_inputs.py`; unchanged here. Everything else is read.

What the 111 addresses are:

| Source | Addresses |
|---|---|
| snapshot | 43 |
| the T5 inputs file | 19 |
| thread derived documents | 12 |
| thread records | 9 |
| the upper arm's ledger | 8 |
| the fall-arc inputs | 8 |
| the flexion clearance | 4 |
| the forearm's ledger | 2 |
| the sections CSV | 2 |
| `data/falls/room.json` | 2 |
| the polarity file | 1 |
| the demand inputs (g) | 1 |

## Findings

1. **The brief's hinge address does not resolve.**
   - Amendment 4 writes `jnt.elbow#/hinge_axes/elbow_right`. Under CONVENTIONS section 3, a record id addresses the authored record, which holds no axes.
   - Making record ids fall through to the derived document would change what existing addresses mean, and with it G-T2.
   - I asked; you ruled for the derived document's address, `thread/derived/jnt.elbow.json#/hinge_axes/elbow_right`. It is used in loads, consumes, G-F4 and CONVENTIONS section 3, which says why a record id does not reach it.
2. **G-F4 cannot pass as written.**
   - `fy thread impact --edit` edits only records and snapshot values. It refuses three of the five rows: the CSV cell, the T5 input and the hinge axis.
   - Its what-if reports status changes, and an unstamped work item has none to report. So even the two editable rows cannot list the item.
   - I asked; you ruled to report it and prove it two other ways (gate table).
   - The tool's limit is real for anyone using `--edit` on file-sourced work, which this item now is (CONVENTIONS section 9, rule 9).
3. **CONVENTIONS section 8 had no line for the characterization file**, only for its inputs. T10b asks that "section 8's line" change, so I added a short paragraph for `segment-characterization/1`: the writer's rule, and the in-place optional fields.
4. **`direction_family` is an object, `{rows, worst}`, not a list.** The brief describes "a list of rows … plus a `worst` entry"; a JSON list cannot carry a sibling key. The rows carry exactly the brief's five fields.
5. **The wrist statement lives in the frame statement.** The schema has no free-text slot in `load_cases`, and T10b added none, so the frame statement, which already says what pose the file is in, carries it.
6. **The tie lists live in the interface wrenches' `note`.** The schema has no tie field. T10b's `note` is the one place, and it keeps the file free of the 163-member list.
7. **`hinge_axes` makes each joint document depend on `checks/joint_polarity.yaml`.**
   - Each joint document now depends on its rows and on `angle_rad`.
   - The thread's fixtures needed the file:
     - the base fixture gained a hand-written one;
     - `fy thread fixture` copies the real one;
     - the hook test stages `checks/`;
     - one real-thread test copies it into its fake repo.
   - The build measures the probe without mujoco. It reads the body frame as the world frame, which holds while no body is rotated and the model has no `<default>`. Otherwise the factor is null, with a `hinge-polarity` warning. A test pins all 33 factors against mujoco's.
8. **The dossiers first showed `hinge_axes` under "Authored".** The renderer lists unknown keys as authored. I saw it in the diff, moved the axes under "Binding and values", and added a test.
9. **Four tests pinned the state before T11** and were updated in its commit:
   - the hook test's literal "1 work items" (now counted);
   - the real thread's work list;
   - the geometry CLI test's expectation that the command refuses to write, and its line-length bound (the summary now carries the loads).
10. **The characterization depends on two shoulder-brief inputs files.** g comes from `data/shoulder/inputs/demand.yaml`, as memo 74 finding 7 says, and the γ family from `data/shoulder/inputs/fall_arc.yaml`. Editing either stales this work item. That is correct, and now visible in `fy thread impact`.
11. **T10b's run skipped 29, T10a's and T11's 28.** T11's run used `-rs`, so it names its skips: the 3 standing ones (`test_toe_methods`, `test_envelope_landmarks` and `test_ansur_provenance`) plus 25 `inputs` tests reused on unchanged inputs. So the 29th was one more `inputs` reuse. That is not proven, because T10b's log does not name its skips. No failure is ever skipped (CONVENTIONS section 7).
12. **Why `fy state` reruns the suite (memo 73 finding 10, memo 74 finding 15): found.**
    - The pre-commit hook regenerates `roadmap/STATUS.md` and `roadmap/state.json` at commit time and stages them. T11's commit changed them, because the char-file leaf went from `unknown` to `awaiting`; so did T10a's (2 lines each).
    - The suite had run on the tree before the hook. So the committed tree's key differs from the one the last-full-run record holds, and `fy state` runs the suite again: at this checkpoint 911 s, the third full run of the same code this session.
    - `fy thread build` before the suite (CLAUDE.md's rule) avoids the same trap for the thread's outputs, but nothing says so for the roadmap's.
    - Recommended: add `fy roadmap build` beside `fy thread build` in CLAUDE.md's instruction, or have `fy test` run both builds first. CLAUDE.md is yours, so I changed nothing.
13. **The roadmap's pre-existing warning is gone.** `rm.v1-upper-arm-char-file` named a work item that did not exist (memo 70 finding 10 onward). It now evaluates `awaiting`: unstamped, needs current.

## Tolerances and choices

- **From the brief:**
  - the unit-axis residual of 1e-12;
  - the tie-list length of 5;
  - every Group L tolerance, unchanged.
- **Mine:**
  - `PROBE_MIN_M` = 1 mm, the polarity file's own rule;
  - `WORST_TOL_NM` = 1e-3 N·m: the family's components and magnitudes are each rounded to 1e-4, so their norms agree to under 2e-4;
  - the `inputs` banner as the address-level hash over `consumes`, as T7g did for the analysis scripts;
  - JSON with indent 1, to keep the 286 KB file from growing.
- **G-T2's enumeration is a one-off measurement, not a lasting test.** A lasting test would need a stored copy of the old hashes. G-S5's test and G-T1's key-set test stand in for it.

## My mistakes

1. **My first G-T1 test typed 9 joints and 34 hinges.** The toe makes 10 joints, and the 34th `<joint>` is the free joint. The test failed against correct code. I replaced the typed numbers with independent reads; the code did not change.
2. **My first G-T4 assertion barred every polarity read from the loads' consumes.** But `geometry.rom` reads the elbow's row for the sign's words. The code was right; I narrowed the test.
3. **The dossier rendering** (finding 8): caught in the diff, not by a test I had written first.
4. **Two edits by shell broke Python and were caught at once.** A heredoc split a `"\n"` literal in `writer.render`, and a `sed` put double quotes inside an f-string in the CLI. Both were fixed with the editor before any test or commit. CLAUDE.md rule 1 says multi-line edits go through the editor, and the first was one.
5. **T11's file tests carried a duplicate of T10b's tie-note test.** It passed before the code existed, so it proved nothing there; I removed it.

## Timings

| Step | Time |
|---|---|
| `fy thread build` | 0.7 s |
| `fy test --quick` (T0) | 170 s, 1130 passed |
| `fy characterize upper_arm --dry-run` | 5.1 s |
| `tests/test_thread_hinge_axes.py` | 2.6 s, 15 tests |
| `tests/test_characterization_file.py` | 13.8 s, 29 tests |
| Full suite at T10a | 850 s (2706 passed, 28 skipped) |
| Full suite at T10b | 780 s (2719 passed, 29 skipped) |
| Full suite at T11 | 921 s (2749 passed, 28 skipped) |

All on 6 logical CPUs, inside `CLAUDE.md`'s "about 14 minutes"; its timing line is unchanged.

## Questions for Joe

1. Sign off the gate tables (T10a, T10b, Group F), with G-F4 as reported.
2. Stamp `work.upper-arm-characterization`? It is ready; the stamp is yours to call for.
3. `fy thread impact --edit` on tracked files, and unstamped consumers in the what-if: a tooling brief, or leave it?
4. Keep the full static sweep in the file (286 KB), or carry only the governing rows and leave the sweep in a sidecar?
5. `fy roadmap build` before the full suite (finding 12): add it to CLAUDE.md, or make `fy test` run it?
6. `CLAUDE.md`'s Current Ariadne brief line: this brief's Group F is done. Point it at the next brief when you write it.
