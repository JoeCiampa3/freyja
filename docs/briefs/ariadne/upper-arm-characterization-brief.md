# Upper-arm characterization brief (for Claude Code): the schema, geometry, loads and file leaves of rm.v1-upper-arm-characterized

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives, then the newest memo in `docs/memos/`, then `decisions/0045-upper-arm-characterization-contract.md` (all of it: this brief implements it and adds nothing to it except where "Decisions this brief makes" says so), `decisions/0008-elbow-load-basis.md` (D2 to D7 and its Amendments), `decisions/0042-arm-joint-anchors.md` (D1 to D5 and its Amendments), memo 59 (finding 7 and the shoulder row of its table), memo 60, `docs/schemas/envelope-oracle.md` and `tools/envelope/README.md`. This brief belongs to the Ariadne track. It specifies four roadmap leaves, in this order, each closed by Joe's sign-off of its own checkpoint memo: `rm.v1-upper-arm-char-schema`, `rm.v1-upper-arm-geometry-extracted`, `rm.v1-upper-arm-loads-computed`, `rm.v1-upper-arm-char-file`.

Tag: Delegate, all four groups. End each session with a few lines for Joe (the decision summary of `CLAUDE.md` rule 6, kept short); the full memo is for the next Code session.

## Purpose

The upper arm is the first part through the Ariadne loop. Its characterization file is the loop's input end: what the world and the task demand of the segment, the room it has, the range it moves through and where its interfaces sit, stated in the right-side CAD frame with every number traceable to an address and every position carrying its anchor's error bar. The requirement records (`rm.v1-upper-arm-requirements`) are authored from it, and every later segment is characterized by the same schema and the same library. So the library is segment-generic and the upper arm is its first instance (adr-0045 D2).

## Run order and what can run now

Groups S (schema) and G (geometry) can run now. Group L (loads) waits on `rm.v1-fall-case-arm-backward`, which waits on `rm.v1-shoulder-concept` (Joe's ruling, 2026-11-13, in the loads node). Group F (file) waits on L. Do not start L or F until `fy roadmap` shows `rm.v1-upper-arm-loads-computed` ready, and do not start any group whose predecessor's memo Joe has not signed off. If adr-0025 changes anything group L assumes (the backward case's load path, its stop, the flag of lc.fall-shoulder-lateral), that is a finding at L's T0: stop, and Joe overwrites this brief.

## What this brief does not do

- It reads nothing from `catalog/actuators/` and carries no actuator quantity: no peak or stall torque, torque-speed curve or reflected inertia (adr-0045 D1). The actuator-peak case belongs to `rm.v1-upper-arm-requirements`.
- It carries no bolt circle, clocking, fastener, dowel, compliance stroke or overload stop (adr-0045 D3; decision 0020).
- It assumes no shoulder geometry and carries no shoulder ROM (adr-0045 D3, D4).
- It subtracts no component from the available volume. The volume is the body envelope inside the 5 mm shell, not the free field: `part.arm.upper_member` is a placeholder, and demand-only means the room the body offers, not what is left after a design.
- It edits no decision record, no roadmap node, no accepted thread record except lc.fall-shoulder-lateral's one field (T2), no `done_when` and no `signed_off`. It sets no record `active`. It stamps nothing unless Joe's prompt says so.
- It runs no simulation and does not rebuild the envelope. If a value it needs exists only in the voxel cache or the mesh, that is a finding (see "Stop and ask").

## Ground rules

`CONVENTIONS.md` section 9 and the `CLAUDE.md` session rules apply in full, rule 10 on coupled tasks included. There is no test-run waiver: every group changes library code, so the full suite (about 8 minutes) runs as `CLAUDE.md` rule 1 says, and every checkpoint runs `fy state`.

The frame of the file is the right-side ISB/CAD segment frame (CONVENTIONS section 3: origin at the shoulder joint centre, x anterior, y proximal, z lateral, mm). The envelope ledgers are in the model body frame (x anterior, y left, z up). Convert only through `tools/envelope/registry.isb_to_segment` and its transpose; never retype the rotation. Ledger stations are distances below the top of the field, not below the joint centre (the upper arm's field is 291.23 mm long against the sheet's 255.234 mm); read the joint stations from the ledger and the sheet, never assume them.

Every number in any output is one of three things, and the memo says which: read from an address the work item consumes; computed from such values by committed code (the memo names the function); or one of the authored inputs of T5, each citing its clause. A number that is none of the three is a defect.

## Stop and ask before

- Any change to `thread-record/2` beyond the optional `contact_in` and the derived `fall_contacts` (adr-0045 D5), or to the CSV addressing beyond T3's definition.
- Extending `tools/envelope/foreign.py`, the oracle or the ledger build, or writing a second sweep tool, if the existing ones cannot sweep the forearm envelope over elbow flexion (T7).
- Reading geometry from `data/envelope/cache/` or the mesh into any value the file carries.
- Any authored input in T5 whose clause does not state it as a number (for example Morrey's arc bounds, which 0008 D2 marks [source needed]).
- Any flag for a (case, segment) pair that adr-0045 D5(e) does not give, including the backward case's.
- Adding a dependency.

## Report as a finding, and stop if it blocks a task

- The upper arm ledger's origin is not the adr-0042 D1 shoulder joint centre (the sheet's, through the trunk registration), or its axis does not end on the D1 elbow node.
- The two joint centres are not the sheet's `upper_arm_right_length` apart within 0.1 mm (adr-0042 D3).
- Any reproduction gate below (G-L1, G-L3, G-L4) misses its reference. The reference is the accepted record; the code does not get tuned toward it, and the record is not quietly trusted over the code either.
- Any ray labelled skin that the ledger records as ending on a cut plane (memo 59, finding 7).
- A case reaching `seg.upper_arm` through `fall_cases` or `fall_contacts` with no flag.

## Gate criteria

Authored before the work (roadmap README section 8). Each is reported in its group's memo as pass or fail with its numbers, and Joe signs off the gate table. Do not change a criterion to make a result pass; a criterion that looks wrong is a finding.

### Group S: `rm.v1-upper-arm-char-schema`

- **G-S1** (adr-0045 G1). Every existing thread record validates unchanged under the amended `thread-record/2`, checked before lc.fall-shoulder-lateral is edited. Report the count.
- **G-S2** (adr-0045 G2). Every segment's derived `fall_cases` is byte-identical to before.
- **G-S3** (adr-0045 G3). `seg.upper_arm`'s `fall_contacts` is exactly [lc.fall-hand-arm, lc.fall-shoulder-lateral]; `seg.thorax`'s `fall_contacts` no longer holds lc.fall-shoulder-lateral; `seg.thorax`'s `fall_cases` still does.
- **G-S4** (adr-0045 G4). A mutation test: `contact_in` naming a non-segment fails the build; `contact_in` on a gait or scenario case fails the build.
- **G-S5. Addressing unchanged.** After T3, every address in every existing record, stamp and CAD sidecar resolves to the same hash as before. Report the count. `work.upper-arm-cad` stays `current`.
- **G-S6. CSV addresses.** A CSV address resolves to the cell's string as written. Mutation tests: editing a different row leaves the address's hash unchanged; editing the cell changes it; a duplicate first-column key, a missing column and a missing row each fail with an error naming the file and the key.
- **G-S7. Schemas.** A hand-written minimal fixture validates against `segment-characterization/1`, and one against the inputs schema of T4. Mutation tests, each must fail: a missing banner key; an unknown top-level key (`actuator` among them); a position without its bar; an SJC bar of 0 (only a number from a record or the string `unstated` is allowed); a fall case without a flag or without its basis.
- **G-S8.** `fy thread build` reports 0 errors and 0 warnings, and the full suite passes.

### Group G: `rm.v1-upper-arm-geometry-extracted`

- **G-G1. Provenance.** The upper arm and forearm ledgers name `data/makehuman/freyja-body-v3.obj`; report their inputs hashes (the upper arm read `770c1272e683` at memo 59; a different hash is reported, not a fail).
- **G-G2. Frames.** The shoulder and elbow frames share axes; the axes are orthonormal and right-handed to 1e-9; the elbow origin is `upper_arm_right_length` from the shoulder origin within 0.1 mm, along -y.
- **G-G3. Bars.** Elbow 7 mm, mostly anteroposterior; wrist 5 mm; shoulder `unstated` (adr-0045 D6). The axis tilt bound atan(bar / length) is computed and reproduces adr-0045 D6(a)'s 1.6 degrees to 0.05 degrees.
- **G-G4. Interface sections.** Each interface carries its two bracketing ledger rows with their signed offsets from the joint station, no interpolation. Every ray is labelled `skin` or `cut_plane` by the ledger's own definition (Code finds and cites it; a zero `hw_` is the observed signature, not the definition). At the shoulder, the first row with a lateral skin ray is station 40 and its `hw_lat_mm` reproduces memo 59's 34.30 mm to 0.01 mm.
- **G-G5. Elbow room on the D1 node.** At the last full-section row above the elbow station, every `r_` ray from the node's axis is positive. Report all eight, the anterior-minus-posterior and medial-minus-lateral differences, and each against the 7 mm bar. A non-positive ray is a finding (memo 43's one-sided room on the old anchor is what this checks).
- **G-G6. ROM.** The anatomical range is read from the snapshot (`elbow_extension`, `elbow_flexion`) and equals it exactly; the mechanism's flexion end comes from the T5 inputs file; signs follow `checks/joint_polarity.yaml`, flexion positive, extension negative.
- **G-G7. Volume.** The inner volume at the 5 mm shell equals the ledger's `inner_volume_l.t5` exactly (read, not recomputed). The station rows carried are the ledger's rows, converted to CAD y, unchanged in value.
- **G-G8. Flexion clearance** (adr-0045 Consequences). The forearm envelope swept over elbow flexion from 0 to the mechanism's end, against the upper arm's: the least separation of the two 5 mm inner shells and the deepest skin interpenetration, at 1 degree steps from 120 degrees to the end and at 0, 30, 60 and 90. Two runs byte-identical. At 0 degrees the inner shells are separated; if not, stop. The angle at which the inner shells first touch is reported; if it is at or below the mechanism's end, that is a finding for Joe, not a fail of this gate. Skin interpenetration is reported and not gated: skin is soft tissue in a human and a shell in Freyja, and which it is here is a design question.

### Group L: `rm.v1-upper-arm-loads-computed`

- **G-L1. Static reproduction.** From the snapshot, the elbow hinge torque at forearm horizontal is 5.00, 3.45 and 1.89 N·m at the design payload, the nominal payload and self-weight, to ±0.005 N·m (adr-0008 D2, D7).
- **G-L2. Sweep exact.** The gravity wrench is linear in the gravity direction, so its maximum over the sphere per component and in magnitude is computed analytically at every elbow angle. A sampled cross-check (at least 2000 directions, Fibonacci) is never above the analytic value and is within 0.5% of it everywhere.
- **G-L3. Swing reproduction.** Inertia about the hinge 0.046, 0.097 and 0.147 kg·m² (to ±0.0005); S1 to S3 inertial torque 0.42, 0.33, 1.33 N·m and with static 2.3, 5.3, 6.3 N·m, to the record's printed precision; peak speeds 2.95 and 1.47 rad/s (adr-0008 D3, D7). The minimum-jerk constants 1.875 and 5.77 are computed from the polynomial, not typed.
- **G-L4. Hand-arm fall geometry.** The miss distance of the hand-to-shoulder line from the elbow node at the extension stop, computed from the sheet's lengths and the model's hinge, is reported against adr-0008 D6(f)'s "about 10 mm", and the moment at the 30 kN rating as a band over the elbow's ±7 mm anteroposterior bar, against 0008's 320 N·m. The transverse force from the frame tilt at 30 kN reproduces adr-0045 D6(a)'s 0.8 kN to 0.05 kN. 320 N·m outside the band is a finding; the record is not amended here.
- **G-L5. Case coverage.** The fall cases in the output are exactly `fall_cases` ∪ `fall_contacts` of `seg.upper_arm`, read from the derived document (adr-0045 D5(c)). Each carries its flag and the flag's basis from the T5 inputs file. Mutation: removing a flag from the inputs fails generation.
- **G-L6. Shoulder-lateral row.** It carries the station and normal from `data/falls/room.json`, the energy from the case record (540 J), the skin depth along the normal from the CSV (34.30 mm), the flag `clearance`, provisional, and a clearance magnitude of null with its reason (`rm.v1-shoulder-concept`).
- **G-L7. Demand only.** The work item consumes no `catalog/` address, and a test shows the loads code reads nothing under `catalog/`.

### Group F: `rm.v1-upper-arm-char-file`

- **G-F1.** `data/characterization/upper_arm.json` validates against `segment-characterization/1`.
- **G-F2.** Two builds are byte-identical, and a test shows the committed file equals a fresh build.
- **G-F3. Consumes exactly.** A test with a recording resolver shows the set of addresses the generator resolves equals `work.upper-arm-characterization`'s `consumes`, no more and no fewer.
- **G-F4. Staleness works.** `fy thread impact --edit` on each of `snapshot#/forearm_right_mass`, one CSV cell of the upper arm's sections, `lc.fall-hand-arm#/source/energy_j` and one T5 input lists `work.upper-arm-characterization`; `snapshot#/thigh_right_mass` does not.
- **G-F5.** `fy thread build` reports 0 errors and 0 warnings, the full suite passes, and the memo lists every computed value with the function that computes it.

## Tasks

**T0. Baseline (every group, no commit).** `fy thread build`, `fy test --quick`; record counts, warnings and timings. Check adr-0045, 0008, 0042 and 0037 are `accepted`. Check the leaves this group needs are ready in `fy roadmap`. Group S also: confirm the address resolver has no CSV support today, and `seg.upper_arm`'s `fall_cases` is [lc.fall-hand-arm]. Group G also: confirm the ledger's origin and axis against adr-0042 D1 (the first two findings above), read `foreign.py`'s stops and say whether it can take the elbow (owner `forearm_R`, host `upper_arm_R`) without change.

### Group S

**T1. Contact field and derived relation (one commit).** In `thread-record/2`, in place: optional `contact_in` on the energy-defined form only, naming a segment record; derived `fall_contacts` on each segment, every case whose contact is that segment (`contact_in`, else `zone_in`). Housing, reserves, claims and budgets stay keyed on `zone_in`. CONVENTIONS sections 3 (thread terms: `contact_in`, `fall_contacts`, the reading rule of adr-0045 D5(c)) and 8 (the load-case line) change in the same commit (rule 7). Tests first; G-S1 is measured before T2. G-S2, G-S4.

**T2. lc.fall-shoulder-lateral gains `contact_in: seg.upper_arm` (one commit).** Its `notes` gains one sentence citing memo 59 finding 7 and adr-0045 D5(d). G-S3.

**T3. CSV addressing (one commit).** A tracked CSV is an address source. Its value is a mapping from the first column's cell string to a mapping of header to cell string, `#`-prefixed lines skipped, cells kept as written (no float parse, so the hash is the text's). Example: `data/envelope/upper_arm_R_sections.csv#/40.0/hw_lat_mm`. CONVENTIONS section 3's address definition changes in the same commit. G-S5, G-S6.

**T4. Schemas, layout rows (one commit).** `docs/schemas/segment-characterization-1.schema.json` (adr-0045 D2) and `docs/schemas/characterization-inputs-1.schema.json` (T5). The characterization schema requires: banner keys and no timestamps; `segment`, `side: right`; the frame statement; anchors with positions and bars; interfaces as frame plus bracketing section rows plus a wrench per case; ROM (anatomical, mechanism, loaded arc, flexion clearance); volume; load cases split static, inertial and fall, each fall case with energy, direction, contact station, flag, basis and, where 0008 D6 gives one, the rating. `additionalProperties: false` throughout. Field names are Code's; Joe reviews them at this checkpoint, so the memo prints the schema's outline (keys and types, not the JSON). CONVENTIONS section 2 gains rows for `data/characterization/` (generated, plus `inputs/` authored) and `tools/characterization/`; section 8 gains the inputs file and the sentence "A change to a decision record that moves a value a characterization inputs file carries edits that file in the same commit." G-S7, G-S8.

**Checkpoint S.** Memo per `CLAUDE.md` rule 6 with the gate table, the schema outline, the counts of G-S1 and G-S5, every finding and the questions for Joe. `fy state`, stop.

### Group G

**T5. Authored inputs (one commit).** `data/characterization/inputs/upper_arm.yaml`, each entry `{value, unit, source}` with the source a decision clause, and nothing that an address already holds: the shell 5 mm (adr-0007 D4); anchor bars 7 mm elbow, anteroposterior, and 5 mm wrist (adr-0042 D2); the mechanism's flexion end 157 degrees (adr-0008 D4); payloads 1.0 and 0.5 kg at the hand's centre of mass (0008 D2); the swing rows S1 to S3, amplitude, duration and payload (0008 D3); the hand-arm contact at the wrist (0008 D5's design reach) and its rating 30 kN axial (0008 D6(f)); the loaded arc as null with `source_needed` (0008 D2); the BSIP spread about 3% (0008 D2); the flags, lc.fall-hand-arm `structural` (0008 D6(f)) and lc.fall-shoulder-lateral `clearance`, provisional (adr-0037 D5, adr-0045 D5(e)). The memo carries one table: entry, value as written, the clause's number as read from the decision (quoting at most the cell or phrase), equal or not. All equal, or a finding.

**T6. Geometry library (one or more commits).** `tools/characterization/` (segment-generic) with `geometry.py`: the two frames, the bars and the tilt bound, the bracketing section rows at each interface with ray labels, the elbow-room readout, ROM, volume. Everything read through `tools/thread` address resolution. `fy characterize <segment> --dry-run` prints a summary (no arrays). G-G1 to G-G7.

**T7. Flexion clearance (one commit).** Reuse `foreign.py` and the oracle if T0 found they can sweep the forearm envelope in the upper arm's frame over elbow flexion; otherwise stop and ask. Write `analysis/elbow_flexion_clearance.py`, no arguments, output `data/characterization/upper_arm_flexion_clearance.json` (generated, tracked, banner keys), the way `analysis/fall_room.py` writes `data/falls/room.json`; the file reads it by address. G-G8.

**Checkpoint G.** Memo with the gate table, the T5 table, the interface sections with labels, the elbow-room rays, the flexion table, findings, questions. `fy state`, stop.

### Group L

**T8. Static sweep.** `loads.py`. For each payload (design, nominal, none), elbow angle over the mechanism travel at 1 degree and both ends, the wrench of gravity on everything distal of each interface, at each interface origin in that frame: the forearm, hand and payload at the elbow; those plus the upper arm's own mass at the shoulder. The gravity direction is free over the sphere (decision 4), maximised analytically (G-L2), and the governing direction is reported. Payload rows across the whole travel are labelled "beyond the claim outside the loaded arc, whose bounds are unsourced" and the self-weight rows stand beside them, so that sourcing the arc narrows the claim without recomputation. Each value carries the BSIP spread; each value resolved in a frame carries the tilt bound. G-L1, G-L2.

**T9. Swing rows.** Minimum-jerk elbow strokes S1 to S3 with the shoulder fixed (decision 5), inertia from the snapshot, start angle swept over every start that keeps the stroke inside the travel. The output is the envelope over start angle and time of the full wrench (static at the worst gravity direction plus inertial) at each interface, provisional as 0008 D3. G-L3.

**T10. Fall cases.** The cases of G-L5. lc.fall-hand-arm: energy and direction from the record, contact at the wrist, the 30 kN rating as compression along the hand-to-shoulder line at the extension stop, the wrench at both frames with the moment band of G-L4; the shoulder frame's idealised zero moment is stated as such, and 0008 D6(h)'s off-line moment on the shoulder mounts is carried as open (`rm.v1-shoulder-concept`), not computed. lc.fall-hand-arm-backward: from its record and adr-0025 only. lc.fall-shoulder-lateral: G-L6. G-L4 to G-L7.

**Checkpoint L.** Memo with the gate table, the reproduction tables beside 0008's numbers, the governing case per interface and wrench component, findings, questions. `fy state`, stop.

### Group F

**T11. Work item and file (one commit; coupled, so say so first).** `thread/records/work.upper-arm-characterization.yaml`, `proposed`, `of: seg.upper_arm`, `mode: assisted`, `output: data/characterization/upper_arm.json`, `consumes` exactly the addresses the generator resolves. `fy characterize upper_arm` writes the file. G-F1 to G-F5. Do not stamp unless the prompt says so; the leaf's criterion reads `awaiting` or not current until Joe's stamp, which is expected.

**Checkpoint F.** Memo with the gate table, a one-page reading of the file for Joe (what governs each interface, the room, the ROM and its clearance, what is provisional and why), findings, questions. `fy state`, stop.

## Decisions this brief makes (Joe approves them by committing it)

1. Four groups, four checkpoints, one leaf each. L and F wait on the backward case (Joe's ruling); S and G run now.
2. CSV addressing (T3). The section ledgers live only in CSV, which CONVENTIONS section 3 does not address, so without it the file could not consume its own volume and section data. Rejected: duplicating the rows into JSON (two generated homes), and consuming the ledger YAML's inputs hash as a proxy (it does not move when ledger code alone changes).
3. An authored inputs file per segment (T5) for values that live only in decision prose, with the CONVENTIONS section 8 sentence. adr-0045 D2's "none is typed" then holds for the file and its generator; the typing lives in one authored file, checked against its clauses as the fall cases' energies were.
4. The static sweep takes gravity over the whole sphere in the segment frame. That is a superset of any shoulder pose, so it assumes no shoulder ROM (adr-0045 D4) and cannot be invalidated by the shoulder concept, only made conservative.
5. Swing rows hold the shoulder fixed; shoulder swing waits on the shoulder concept.
6. Interface sections are the bracketing ledger rows with their offsets, not interpolated, and every ray is labelled skin or cut plane.
7. Available volume is the body envelope inside the 5 mm shell, not the free field.
8. The library is `tools/characterization/`, segment-generic, called by `fy characterize <segment>`; the flexion clearance is an `analysis/` script writing tracked JSON, after `fall_room.py`.

## Prerequisites for Joe

- Point the "Current Ariadne brief" line in `CLAUDE.md` at this file, commit the brief, and prompt Code with its path, its `sha256sum` prefix and the group to run (S first).
- Sign off each leaf from its memo (`signed_off: true`); Code never sets it.
- Roadmap batch owed by adr-0045's Consequences: `rm.v1-upper-arm-requirements` gains `rm.v1-elbow-actuator-selected` as a blocker.
- Before F: the stamp of `work.upper-arm-characterization` is yours to call for in the prompt.


## Amendment 1 (2026-11-14): Group G close-out after memos 63 and 64

This amendment supersedes G-G4's labelling clause, G-G5's ray family and all of G-G8, and adds T7a to T7d. Everything else above stands. Read memos 63 and 64 before starting. Tag: Delegate.

### Why a gate changes after a result

The brief's method forbids changing a criterion to make a result pass. These changes are not that. G-G8 as written was ill-posed: adjacent envelope segments share the elbow plane, so any set-based measure reads contact at 0 degrees by construction, for every possible sculpt (memo 64 finding 1). It measured the cut, not the body. G-G4's labels assumed the CSV keeps which branch ended each ray, and it does not (memo 63 finding 2). The new criteria below are authored before the new measurement runs. The literal G-G8 table of memo 64 stays on record as what the old measure gave.

### Rulings on memo 63 and memo 64 questions

- **Memo 63 Q2, ray labels.** Accept the conservative CSV rule (`geometry.ray_label`): it can label a skin ray `cut_plane` but never the reverse, so it can only understate room. Exact labels wait for a branch column written by `fy envelope build` at the next envelope rebuild. That is a follow-up, not this amendment's work; do not touch the ledger build.
- **Memo 63 Q4, G-G5.** The gated rays are the `hw_` rays from the axis, where the D1 node lies. The `r_` rays are reported beside them.
- **Memo 64 Q1, the measure.** Below (M1 to M3).
- **Memo 64 Q2, skin.** Skin interpenetration is reported, never gated (M2). Whether Freyja's cover compresses, slides or is cut away at the cubital fossa is a design decision for the part, not a characterization result.
- **Memo 64 Q3, forearm twist.** Checked by T7b.
- **Memo 64 Q4, browser test.** T7d.
- **Memo 64 Q5, memos.** Ruling 1 of 2026-11-14 governs repo data files only. A memo may report cache-derived numbers if it labels them diagnostic. No tracked data file other than T7's output carries one.
- **Memo 64 finding 5, private imports.** Leave them. The hinge-chain module is migrated and the helpers made public when a third joint (knee or shoulder) arrives, as planned.

### Amended gates

- **G-G4 (labelling clause replaced).** No ray is labelled `skin` where the ledger's own `Section.ray` ended it on a region boundary or outside. Skin rays labelled `cut_plane` are allowed, counted and listed. Memo 63's 361 of 372 with 0 overstated passes this clause; the rest of G-G4 is unchanged.
- **G-G5 (ray family).** "Every ray from the node's axis" means the four `hw_` rays. Memo 63's numbers pass.
- **G-G8 (replaced).** The validation gates below must pass; the measurement rows are reported, not gated, except where stated.
  - **V1, synthetic.** The analytic-cylinder, slab-gap, hinged-pair and sign-mutation tests of memo 64's draft pass, each within one voxel (2 mm), without the cache.
  - **V2, sculpt reassembly (T7b).** Posed by the sculpt's own relative transform of the two fields (from the registration code, not retyped), with no zone excluded, the measure m is within one voxel of zero at t = 0 and at t = 5: the two bodies reassemble the solid they were cut from. More than 2 mm is a stop: the pose chain or the twist convention is wrong.
  - **V3, zero pose with zones excluded.** At 0 degrees with the 25 mm zones excluded (M1), the inner separation is 50 mm within one voxel: two parallel faces 25 mm either side of the plane.
  - **V4.** Two builds are byte-identical.
  - **M1, hardware clearance (reported; first contact at or below 157 degrees is a finding, not a fail).** The inner sets at the 5 mm shell, excluding each body's elbow joint zone: the upper arm's last `ZONE_H_MM` and the forearm's first `ZONE_H_MM`. That is 25 mm, read from the ledger if it records it, otherwise from `tools/envelope/bodies.ZONE_H_MM` with its location in the output's provenance. Report inner separation at memo 64's angles and the first-contact angle. Sensitivity rows at zone heights of 35 and 50 mm give the first-contact angle only, labelled sensitivity, not basis.
  - **M2, skin (reported).** Skin interpenetration with the same exclusion, at the same angles.
  - **M3, keep-out (reported).** Over flexion from 0 to the mechanism's end, the part of each body's inner set, outside its zone, that the other body's posed inner set passes through at some angle. Per body: the volume in litres, the deepest penetration, the stations it spans in that body's ledger, and which side (anterior, posterior, medial, lateral) by the `hw_` directions. This is the room the elbow's travel takes from rigid hardware. It is reported, not subtracted from G-G7's volume.

### Tasks

**T7a. Clearance script (one commit; tests first).** Rewrite `analysis/elbow_flexion_clearance.py` and `tests/test_elbow_flexion_clearance.py` from memo 64's description, with the measure, stamp and output path unchanged except for the zone exclusion, the sensitivity rows, the keep-out and the V checks. The output keeps the literal 0-zone table as a labelled `no_exclusion` block, so memo 64's result is reproduced in the record. The output test that needs the cache skips without it and says so.

**T7b. Sculpt reassembly and twist (same commit or the next).** From the arm registration, compute the relative rotation of the forearm field to the upper arm field in the sculpt. Decompose it into flexion about the model's elbow hinge, the out-of-plane residue (the carrying angle) and the axial twist, and report all three against memo 64's 40.78 degrees between the axes. Run V2. If the twist exceeds 2 degrees, report it as a finding for memo 64 finding 3; do not change the posing convention.

**T7c. Wire the result in.** `tools/characterization/geometry.py` reads the committed JSON by address for `rom.flexion_clearance`: M1's rows, its first-contact angle and the zone height. `fy characterize upper_arm --dry-run` prints them. No other file changes.

**T7d. Browser test (own commit, last; may be skipped if the session runs long).** Make the headless-browser tests run serially rather than raising the timeout, if the test harness supports it, so that they never share the CPUs with the `inputs` tests; otherwise raise the timeout to 180 s and say why. Then `fy state` must show 0 failed.

**Stop and ask before:** changing the measure's definition beyond the zone exclusion; a zone height other than `ZONE_H_MM` as the basis; reading the cache from anything except the T7 script and its test; subtracting M3 from any volume; any change under `tools/envelope/`.

**Checkpoint G (close-out).** Memo with the amended gate table (G-G1 to G-G8, V1 to V4), the M1 table with first contact and the sensitivity rows, M2, M3 per body, T7b's decomposition, timings, findings, questions. Recommend sign-off of `rm.v1-upper-arm-geometry-extracted` or say what blocks it. `fy state`, stop. Do not start Group L.


## Amendment 2 (2026-11-29): Group L resumes after adr-0025

This amendment:
- adds T7e and T7f and Checkpoint E;
- supersedes the Run order's sentence on what Group L waits on, G-L5's case list, all of G-L6, T10's lateral and backward items, T5's `fall_flags` entry for lc.fall-shoulder-lateral, and the thread-record clause of "What this brief does not do".

Everything else above, Amendment 1 included, stands.

Read first: adr-0025 (all of it, its Amendments included); the 2026-11-29 entries in adr-0037's Revisions and adr-0045's Amendments; and memo 71's and memo 72's decision summaries. Tag: Delegate.

### Why it changes

The brief said that a change by adr-0025 to anything Group L assumes is a finding at L's T0, and that Joe overwrites the brief. adr-0025 changes three such things:
1. **lc.fall-shoulder-lateral is structural on the upper arm** (adr-0025 D7(g)), not a clearance constraint. Its force passes through the upper arm's proximal structure and the gimbal bypass into the clavicle (D6(e)).
2. **The hand-and-arm zone is housed in the thorax** (D7(h)). The absorbers are clavicle structure. So lc.fall-hand-arm needs `contact_in: seg.upper_arm`; without it, adr-0045 D5(c)'s reading rule would drop it from the upper arm.
3. **The backward arrest exists** (D7(f)) and gets its record here.

The new criteria below are authored before the work.

### Ground rules added

- This amendment may edit lc.fall-hand-arm (T7e), create lc.fall-hand-arm-backward as `proposed` (T7e), and edit the T5 inputs file (T7f).
- No other thread record changes. No record is set `active`.
- T7e and T7f are coupled: the inputs test reads the cases T7e writes. Say so before building, and commit them together (rule 10).

### Tasks

**T7e. Thread records (tests first).**
- `lc.fall-hand-arm`: `zone_in: seg.thorax`; add `contact_in: seg.upper_arm`; add adr-0025 D7(h) to `evidence`. One sentence in `notes`: the housing moved under adr-0025 D7(h), and the contact stays the upper arm's.
- New `lc.fall-hand-arm-backward`, as `rm.v1-fall-case-arm-backward`'s body specifies:
  - zone `hand-arm`; direction "backward arrest on one arm; no sharing";
  - `energy_j: 430`; `energy_basis`: "assumed equal to the forward case (adr-0008 D6(c))";
  - `zone_in: seg.thorax`, `contact_in: seg.upper_arm`;
  - `independent_source_required: true`; evidence adr-0025 D7(f) and adr-0008 D6(c);
  - `notes` in the style of lc.fall-hand-arm's. They state that no committed script backs the 430 J (fall-inputs brief T2, held) and that the heel-pivot check (420 to 427 J) covers arms leaning toward the feet only.

**T7f. Inputs file.** In `data/characterization/inputs/upper_arm.yaml`:
- `fall_flags`:
  - lc.fall-shoulder-lateral: `structural`, `provisional: false`, source adr-0025 D7(g);
  - add lc.fall-hand-arm-backward: `structural`, source adr-0025 D7(f) and D7(e).
- `fall_contact_points`:
  - add lc.fall-shoulder-lateral: contact at memo 59's station (upper_arm_R s = 40, lateral normal), rating 30 kN along the inward contact normal, source adr-0025 D7(e);
  - add lc.fall-hand-arm-backward: contact at the wrist (adr-0008 D5), rating 30 kN axial compression along the hand-to-shoulder line, source adr-0008 D6(f) and adr-0025 D7(e).
- `tests/test_characterization_inputs.py` checks each value against its clause's text, as for every other entry.

Gates for T7e and T7f:
- **G-E1.** `fy thread build` reports 0 errors and 0 warnings.
- **G-E2.** `seg.upper_arm`'s derived `fall_cases` is empty. Its `fall_contacts` is exactly [lc.fall-hand-arm, lc.fall-hand-arm-backward, lc.fall-shoulder-lateral].
- **G-E3.** `seg.thorax`'s `fall_cases` gains exactly lc.fall-hand-arm and lc.fall-hand-arm-backward. Every other segment's `fall_cases` and `fall_contacts` is byte-identical to before.
- **G-E4.** Both cases derive `sourcing: sourced`, every evidence entry resolving.
- **G-E5.** The inputs test passes with the new entries. A mutation that sets the lateral flag back to `clearance` fails it, because adr-0025 D7(g) says structural.
- **G-E6.** The full suite passes. No stamp, work status or other record changes.

**Checkpoint E.** A short memo: gate table, the two record diffs, the inputs diff, findings. `fy state`, stop. Joe signs off `rm.v1-fall-case-arm-backward`. Group L starts in the next session, once `fy roadmap` shows `rm.v1-upper-arm-loads-computed` ready.

### Group L amended

- **G-L5 (replaced).** The fall cases in the output are exactly `seg.upper_arm`'s `fall_cases` ∪ `fall_contacts`, read from the derived document: lc.fall-hand-arm, lc.fall-hand-arm-backward and lc.fall-shoulder-lateral. Each carries its flag and the flag's basis from the inputs file. Mutation: removing a flag from the inputs fails generation.
- **G-L6 (replaced).** The shoulder-lateral row carries:
  - the station and normal from `data/falls/room.json`;
  - the energy from the case record (540 J);
  - the skin depth along the normal from the CSV (34.30 mm);
  - the flag `structural`, with its basis adr-0025 D7(g);
  - the rating 30 kN along the inward normal (adr-0025 D7(e)).
  - The wrench at the shoulder frame: the 30 kN force along the normal through the contact point, and its moment about the SJC from the contact station's position. Label that moment as the one the upper arm's proximal structure and the gimbal bypass carry: adr-0025 D6(e) makes the gimbal a near-pin at fall forces, so its actuators carry none of it. Report its magnitude.
  - The wrench at the elbow frame is zero: the contact is proximal of the elbow. Say so.
- **T10 (amended).**
  - *lc.fall-hand-arm-backward* is computed as lc.fall-hand-arm is: energy and direction from its record, contact at the wrist, the 30 kN rating as compression along the hand-to-shoulder line at the extension stop, the wrench at both frames with G-L4's moment band.
  - *lc.fall-shoulder-lateral*: G-L6 as amended.
  - adr-0008 D6(h)'s off-line moment on the shoulder mounts is carried as open, owned by the shoulder detail design (adr-0025 D7(e)), not by `rm.v1-shoulder-concept`.

### Report as a finding

- If adr-0025 D7(e)'s rating cannot be stated as a wrench in the shoulder frame without choosing a contact geometry the brief does not give, report it and carry the force alone.

### Prerequisites for Joe

- Commit this amendment with the adr-0037, adr-0045 and adr-0025 amendment edits and the expanded `rm.v1-fall-case-arm-backward` node. `CLAUDE.md`'s Current Ariadne brief line points here.
- Prompt Code with this brief's path, its `sha256sum` prefix and "Amendment 2, T7e and T7f".


## Amendment 3 (2026-11-29): rulings on memo 73, then Group L

This amendment adds T7g to T7i, which run before Group L's T8 in the same session, and amends G-L6. Everything above, Amendments 1 and 2 included, stands. Read memo 73 first. Tag: Delegate.

### Rulings on memo 73

- **Q1.** `rm.v1-fall-case-arm-backward` is signed off by Joe.
- **Q2.** The backward flag's basis is accepted as Code read it (finding 3): adr-0025 D7(e) with adr-0045 D5(e)'s definition, through `IN_WORDS`.
- **Q3.** The notes-only edit is allowed (T7h).
- **Q4.** Address-level input hashes and the repointed backward energy are done first (T7g).
- **Q5.** G-L6 reports the whole D7(a) γ family; the inward normal (γ = 0) governs.
- **Q6.** Joe edits `CONVENTIONS.md` section 7 himself. Nothing here.

### Tasks

**T7g. Address-level input hashes (one commit; tests first; before T7h).** Four scripts:
- `analysis/shoulder_room.py`, `analysis/shoulder_fall_arc.py`, `analysis/elbow_flexion_clearance.py` and `analysis/fall_room.py` change their inputs hash. It becomes the canonical JSON of each address they resolve, as the thread's address hash is, in place of whole-file bytes.
- Where a script reads a whole document by design (a ledger, a cache, a mesh), it keeps hashing that file, and the memo lists which.
- Gates:
  - **G-H1.** For each script, a test edits an unread part of each input file it reads (a comment, a `notes` field, another entry), and the inputs hash does not move. Editing a read value moves it.
  - **G-H2.** Each script's numeric output is byte-identical to the committed file, except the banner's inputs-hash lines. Each regenerated file is then committed.
  - **G-H3.** `shoulder_fall_arc.py`'s backward family reads `thread/records/lc.fall-hand-arm-backward.yaml#/source/energy_j` (memo 73 finding 2). Its numbers do not move, since both cases are 430 J. A test shows that editing the backward energy moves only the backward family's results.
  - **G-H4.** The full suite passes.

**T7h. Notes edit (own commit, after T7g).** In lc.fall-hand-arm and lc.fall-shoulder-lateral, replace the "has no cap yet" sentence with one that names the cap: "Its cap is 20 kN, set by adr-0025 D7(b), with its stroke in D7(c)." No other field changes. After T7g, this edit must leave every `analysis/` output current. A test checks that, and the memo says so with the hashes.

**T7i. G-L6 amended (Q5).** The shoulder-lateral row reports the wrench at the shoulder frame for every γ in adr-0025 D7(a)'s lateral family, read from `data/shoulder/inputs/fall_arc.yaml` by address and not typed. It marks γ = 0 as governing. Each wrench is the 30 kN force along that γ's direction through the contact point, and its moment about the SJC, labelled as in Amendment 2.

Then Group L: T8 to T10 under Amendment 2 as amended here, and Checkpoint L. Checkpoint L's memo also reports T7g's gate table and T7h's hashes.


## Amendment 4 (2026-11-29): rulings on memo 74, then Group F

This amendment adds T10a and T10b before T11, and amends T11 and G-F3. Everything above, Amendments 1 to 3 included, stands. Read memo 74 first. Tag: Delegate.

### Rulings on memo 74

- **Q1.** `rm.v1-upper-arm-loads-computed` is signed off by Joe.
- **Q2.** The elbow's hinge axis becomes an address, by a thread change made here (T10a), not under a separate brief.
- **Q3.** The schema additions are approved: an optional `direction_family` on `fall_case`, and an optional `note` on `wrench` (T10b).
- **Q4.** γ = 0 governs the lateral case, as adr-0025 D7(a) and Amendment 3's ruling say. The family's worst moment (memo 74: 643 N·m at γ = 45°) is named beside it in the file, labelled as the moment the proximal structure's rating will need.
- **Q5.** `CLAUDE.md`'s line is handled by Joe.
- **Q6.** The catalog questions are Joe's; nothing here.

### Tasks

**T10a. Hinge axes as addresses (one commit; tests first).**
- **The change.** `fy thread build` already reads `sim/models/freyja.xml` for each joint's `bound_hinges`. It now also writes, into each `thread/derived/jnt.*.json`, a `hinge_axes` mapping. Each bound hinge maps to:
  - its axis as the model gives it, in its body's frame: a unit vector, normalised, with the residual reported in the build if it is not unit to 1e-12;
  - its clinical sign from `checks/joint_polarity.yaml`, the same probe `tools/envelope/foreign` uses.
- **CONVENTIONS.** Section 3's derived joint document gains the field, in the same commit (rule 7). Joe approves the edit through this amendment.
- **Loads.** `tools/characterization/loads.py` reads the elbow axis through `Reader` at `jnt.elbow#/hinge_axes/elbow_right`, replacing its own XML read. Memo 74's figures must not move.
- **Gates:**
  - **G-T1.** Every joint's derived document lists `hinge_axes` for exactly its `bound_hinges`. `jnt.elbow#/hinge_axes/elbow_right` resolves to memo 74's axis, (0, −1, 0) in the model frame, with the factor +1.
  - **G-T2.** Every address that existed before resolves to the same hash: the derived documents gain a key and change no existing value. Report the count, as G-S5 did.
  - **G-T3.** Mutation: a model whose elbow axis is flipped changes `hinge_axes/elbow_right`'s address hash, and `fy thread impact` lists the characterization work item once it exists (T11). Before T11, the test checks the address hash alone.
  - **G-T4.** `loads()` output is byte-identical to memo 74's, except its provenance line, which now names the address.
  - **G-T5.** `fy thread build` reports 0 errors and 0 warnings, and the full suite passes.

**T10b. Schema additions (one commit; tests first; may share T11's commit if rule 10 couples them, and say so).**
- `segment-characterization/1` gains two optional fields:
  - **`fall_case.direction_family`:** a list of rows {`gamma_deg`, `governs` (bool), `force_n` [3], `moment_nm` [3], `source` (address)}, exactly one row with `governs: true`, plus a `worst` entry naming the row of largest |moment| and its magnitude;
  - **`wrench.note`:** a string.
- The schema keeps its id (/1), because both fields are optional and a file without them validates as before. That follows adr-0045 D5(f)'s rule for an optional field. The schema doc and CONVENTIONS section 8's line change in the same commit.
- **Gates:**
  - **G-T6.** Every existing fixture validates unchanged.
  - **G-T7.** Mutation tests, each must fail: two rows with `governs: true`; none; a `worst` that is not the largest |moment|.
- **Tie lists (memo 74 finding 12).** A tie list longer than 5 is printed as its count, its first and last members, and the instant or angle range. The full list stays in `loads()`'s report, not in the file.

### T11 and Group F amended

- **The work item's `consumes`** includes `jnt.elbow#/hinge_axes/elbow_right`, and no read of `sim/models/freyja.xml` remains outside `Reader`. G-F3's recording resolver must show it.
- **The file carries the lateral case's `direction_family`** from `loads()`, γ = 0 governing and `worst` set, and the wrench notes memo 74 put in the report: the moment label (proximal structure and gimbal bypass, adr-0025 D6(e)), the elbow's zero for the lateral case, and the hand-arm cases' idealised zero at the shoulder with adr-0008 D6(h) open.
- **The file states that the wrist is held at 0** (memo 74 finding 10), with the reason given there.
- **G-F4 gains one row:** `fy thread impact --edit jnt.elbow#/hinge_axes/elbow_right=…` lists `work.upper-arm-characterization`.

Then Checkpoint F as written, with T10a's and T10b's gate tables in its memo.
