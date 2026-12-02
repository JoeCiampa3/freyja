# Yaw concept brief (for Claude Code): the humerus's room for a long, thin yaw actuator, shared with the elbow drive

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives. Then read:
- adr-0025, all of it, its Amendments included; the entry of 2026-11-29 on D4(c) is why this brief exists;
- adr-0008 D2 to D7, the elbow's demand;
- adr-0045 D1 and D3;
- memos 64 and 65, the elbow flexion clearance and its keep-out M3;
- memo 72's decision summary, and memo 75's yaw section and findings 1, 5 and 6;
- `catalog/actuators/_SCHEMA.md` and `_INDEX.md`;
- `docs/schemas/envelope-oracle.md`.

This brief belongs to the Ariadne track. It has two groups, A then B, each closed by its own checkpoint. Its output is the concept input to the yaw actuator, which adr-0025 D4(c) as amended leaves open. It closes no roadmap leaf and selects nothing.

Tag: Delegate, both groups. End each session with a few lines for Joe (the decision summary of `CLAUDE.md` rule 6, kept short).

## Purpose

Yaw (gimbal axis 3, along the humerus) stays in the upper arm (Joe, 2026-11-29): the thorax is full. No catalog unit fits the arm: memo 75 found every unit that passes the screen is Ø79 mm or more, against a proximal inscribed diameter of about 70 mm. So yaw is a custom actuator, long and thin, along the humerus: a frameless motor with a reducer, custom or catalogue. The elbow drive also lives in the upper arm. The real question is therefore how the humerus's length and diameter are shared.

- **Group A** maps the room: the usable radius along the humerus after every keep-out, with the narrow points named.
- **Group B** turns that room into yaw concepts. For each cylinder the room allows, it gives the motor torque density and speed a reducer of a given ratio would need, and screens sourced frameless motors and reducers against them.

What is already known:
- The proximal arm's inscribed radius at t = 5 is 32 to 35 mm from about 45 to 75 mm below the SJC. Memo 75 confirmed skin at a pinch of 19.2 mm radius at ledger station 120, about 84 mm below the SJC, then 30 mm and more again from about 104 mm.
- Whether the pinch is anatomy or an artefact of the A-pose mesh near the armpit fold is open. Memo 70 R6, relabelling the arm and thorax regions in the hanging pose, would show it.

## What this brief does not do

- It selects no actuator, reducer or elbow drive, and it writes nothing into a requirement record.
- It changes nothing in the model, the sheet, `tools/envelope/`, `reservations.yaml` or any registry. Any keep-out enters inside the script.
- It edits no decision record, roadmap node or thread record, and stamps nothing. It edits no catalog file it did not create.
- It does not design the gimbal's yaw stage, its bearing or the column. Their envelopes are stated proxies.
- It does not screen linear-drive concepts (last section). Group A's output is written so that a later brief can use it.

## Ground rules

- **Frame.** The upper arm's CAD frame (CONVENTIONS section 3: origin at the SJC, x anterior, y proximal, z lateral, mm). Stations are converted from the ledger's distance-below-top through the ledger's own joint station, never assumed. Convert frames only through `registry.isb_to_segment`.
- **Shell.** t = 5 mm (adr-0007 D4).
- **Input hashes are address-level** (memo 73 finding 1): the canonical JSON of each address read. Files read whole are listed.
- **The region pinholes** (memo 75 finding 6). Inside the upper arm's own body, a point is held when its skin distance is at least t. The region label is used only within each joint zone at the two cut planes: `bodies.ZONE_H_MM` above the elbow plane, and the joint ball at the shoulder. This is applied in the script, not in `tools/envelope/`. G-A2 checks it against the ledger.
- **Demand.** Read from `data/shoulder/demand.json` by address, at adr-0025 D4(e)'s rows as amended. Joe is deciding the loaded row (chat, 2026-11-29). So run both 180 and 360 deg/s loaded as rows, each with 540 deg/s unloaded, and label which is basis once his ruling is in the brief's prerequisites.

## Group A: the humerus's room

### Keep-outs, each from an address or a stated proxy

- **The shoulder end.** The joint ball B (R_B, `data/shoulder/room.json`) and the gimbal's yaw stage, as a proxy: a disc of radius R_B and height 15 mm [design, this brief], directly below the ball, on axis 3. Report the station where the yaw actuator's room begins.
- **The elbow end.** The elbow's joint zone, `bodies.ZONE_H_MM`, above the elbow plane. Also memo 65's M3 keep-out for the upper arm body, by address from `data/characterization/upper_arm_flexion_clearance.json`: the room the forearm's travel takes from rigid hardware.
- **The column wall.** The upper arm's column carries 30 kN axially (adr-0008 D6(f)). Take it as a tube wall inside the shell. Its area is at least 30 kN / 240 MPa = 125 mm² [adr-0008 D6(f)'s illustrative figure, σ_y source needed], and its thickness is the larger of that area's wall and 1.5 mm [design, this brief]. The column's bending at the stop (memo 74: 317 N·m, band 211 to 422) is reported against the tube's section, not sized.
- **The harness.** Ø6 mm along the humerus [design, as in the packaging brief], at the side that leaves the most coaxial room.
- **`part.arm.upper_member`** is the CAD placeholder: report it, but do not subtract it, as in earlier briefs.

### Measures

- **A1. The budget r(s).** For s from the yaw stage's lower face to the elbow zone's upper face, at the ledger's stations: the largest coaxial radius left after every keep-out, and what binds (skin, which side; the wall; the M3 keep-out).
- **A2. Boxes.** For D from 30 to 70 mm in 2 mm steps, the longest coaxial cylinder of diameter D that fits, with its station range. Report the three zones separately: above the pinch, through it, and below it. Report each box twice:
  - with the yaw-stage proxy at the shoulder end (the baseline, the room Group B uses);
  - without the proxy disc: the free room from the joint ball's lower face to the elbow zone, where a cylinder may start anywhere below the ball. This is the room a concept with the yaw bearing placed lower in the humerus would have. It is reported only; Group B does not use it.
- **A3. The pinch.**
  - Its station, its radius, and the side its skin binds on: anterior, posterior, medial or lateral by the `hw_` directions.
  - Whether it lies at the axillary fold of the A-pose mesh. Use the ledger's labels, the vertex region it comes from, and its height against the thorax ledger's axilla.
  - State plainly whether the hanging-pose relabel (memo 70 R6) could remove it, as far as this data says.

### Gates (Group A)

- **G-A1.** A1's radius without keep-outs equals the ledger's `cheb_r_t5_mm` at each station, by address, to the ledger's precision.
- **G-A2.** The pinhole rule's disc radius at stations 100 to 140 is within one voxel (2 mm) of the ledger's inscribed radius, where memo 75's oracle read 3.2 and 14.1 mm.
- **G-A3.** A synthetic tube with an inner wall and a box keep-out reproduces its analytic budget within one voxel, and with the proxy disc removed it reproduces the tube's free length within one voxel.
- **G-A4.** Address hashing: an edit to an unread part of an input leaves the hash unchanged; an edit to a read value moves it.
- **G-A5.** Two builds are byte-identical, and the committed file equals a fresh build.

**Checkpoint A.** Memo per `CLAUDE.md` rule 6. Lead with three things in plain language:
- the room profile: radius against station, with the three zones;
- the longest box at Ø30, Ø38, Ø50 and Ø60, with and without the proxy;
- what the pinch is.

Then the gate table, the A1 and A2 tables, findings and questions. `fy state`, stop. Group B starts after Joe signs off and names the loaded speed row.

## Group B: yaw concepts in that room

### Requirement

For each speed row, from `data/shoulder/demand.json`, yaw's static hold at 1 kg, its swing peak and its peak speed, with adr-0009 D4's task factors as a screen (as the packaging brief; labelled as a screen):
- T_out_pk = 1.25 × the swing peak;
- T_out_cont = 1.25 × the static hold;
- ω_out = the peak joint speed.

### For each A2 box (D, L), baseline room

- **Split the box.** Divide it between a motor and a reducer, in reducer length fractions of 0.3, 0.4 and 0.5 [design, this brief].
- **For each reduction ratio N** in 10, 20, 30, 50, 80 and 100, with reducer efficiency η_r cited from the reducer's datasheet (or 0.7 for a strain wave and 0.85 for a planetary stage, tagged `source_needed`):
  - the motor's required torque, T_out / (N η_r), and its speed, N ω_out;
  - the required torque density: per unit active length, and per kg where a mass is cited.
- **Screen the candidates:**
  - CubeMars frameless motors from the catalog, within their published sizes;
  - reducers and long-stack frameless motors from the web, at most three of each per box class, each written as a catalog entry in `actuator-spec/v1` with its datasheet cited. Good families to look in: strain-wave component sets of size 8 to 17, small planetary stages, and frameless motors offered in more than one stack length.
- **Stack lengths.** A motor's torque at a stack length its vendor does not offer is not extrapolated. If a vendor publishes torque at two or more stacks, report the line through them as [derived, vendor points] and say so.

### Output per passing concept

The motor, the reducer, N, the box and its station range, and the screen's utilization at each row. Also:
- mass, and the reflected inertia N² J_rotor at the yaw joint, against the arm's inertia about its own axis;
- backdrive torque, if cited;
- what length and diameter the concept leaves for the elbow drive, beside adr-0008's elbow demand (5.00 N·m static, 6.33 N·m at S3, 2.95 rad/s). Information only: the elbow drive is selected elsewhere.

### Also report

- **The yaw output path.** The actuator's output must reach the yaw stage at the top. For a box that starts below the stage, report the torque tube or shaft it needs through the narrowest station on the way: its diameter at T_out_pk, at a shear stress for the tube material [source needed], and whether it fits.
- **Below the pinch.** A concept wholly below the pinch therefore needs its shaft through it. Say whether one fits.

### Gates (Group B)

- **G-B1.** The transmission arithmetic equals the closed form to 1e-9: T_m = T_out / (N η_r), ω_m = N ω_out, and power conserved less losses.
- **G-B2.** Every candidate value equals its catalog entry. A mutation of one entry moves its row.
- **G-B3.** No stack-length extrapolation: a test feeds a motor with one published stack length and a box longer than it, and the screen uses only that stack.
- **G-B4.** As G-A4 and G-A5, for Group B's output.

**Checkpoint B.** Memo with:
- the concepts that pass, at the basis row and the other;
- for each box class, the best concept, its mass and reflected inertia, and what it leaves the elbow;
- the closest failures, with every failing row's shortfall;
- findings and questions.

`fy state`, stop.

## Concepts held for a later brief (not screened here)

Two linear-drive ideas (Joe, 2026-11-30). Group B screens rotary drives only. These need Group A's rooms, with and without the proxy, before they are worth a brief.

- **Roll drive in the humerus.** A ball screw and nut in the proximal humerus pulling a cable around a capstan at the roll axis (memo 75's capstan, with the cable running along the humerus to the nut instead of through the pitch bore to the thorax). The serial order pitch, roll, yaw holds only if the screw sits in a part that does not yaw: the yaw bearing is placed lower in the humerus and the upper arm's shell stays still, or the pull is coaxial with axis 3 through a thrust swivel. It spends the humerus's length, which yaw and the elbow share, and moves mass outward.
- **Yaw as a screw-cam.** A steep-lead helical shaft whose nut is driven along the axis by a second, ordinary ball screw. Torque capacity does not depend on the shaft's diameter, and the overall reduction is the ratio of the two leads.

## Stop and ask before

- Any change under `tools/envelope/`, or adding a registry component.
- Adding a dependency.
- Editing a catalog file Joe wrote.
- Any proxy, step or factor not in the inputs file, or tuning one toward a fit.
- More than three web candidates of a kind per box class.

## Report as a finding, and stop if it blocks a task

- The pinch's binding skin is on the medial side at axillary height. That would suggest an A-pose artefact: report it, and continue with the pinch as measured.
- The column wall's area at a box's diameter cannot carry 125 mm² inside the shell. The column and the actuator housing would then have to be one part. That is a design question for Joe.
- No sourced reducer or motor gives the published values the screen needs.

## Decisions this brief makes (Joe approves them by committing it)

1. Yaw is a coaxial actuator in the humerus. Its room is the humerus less the keep-outs above, and the elbow drive takes what is left.
2. The pinhole rule, applied in the script, until `tools/envelope` is fixed.
3. The yaw stage, column wall and harness proxies are [design].
4. No motor torque is extrapolated beyond published stack lengths.
5. Both loaded rows are run until Joe names one.
6. Group A also reports the room without the yaw-stage proxy, for a later concept brief. Group B uses only the baseline.

## Prerequisites for Joe

- Name the loaded speed row: 180 deg/s, omitting fast loaded swings from v1 (Joe's instinct, chat 2026-11-29), or 360. That is an adr-0025 D4(e) amendment.
- `CLAUDE.md`'s Current Ariadne brief line points here. Commit, then prompt Code with this path, its `sha256sum` prefix and "Group A".

## Amendment 1 (2026-12-02, after memo 81; before Group B)

Joe signed off Checkpoint A with G-A2 as a strict xfail, kept M3 a hard keep-out for Group B, and named the loaded row (adr-0025's Amendments entry of 2026-12-02). Memo 81 changed the question Group B answers: the Ø44 box of 100.7 mm is the humerus's only coaxial room (finding 3), so whatever yaw takes, the elbow drive cannot have coaxially. This amendment replaces the parts of Group B named below; everything else in Group B stands. Execute B0, then Group B with these changes, in order.

### B0. Memo 81's blanks

Memo 81's STATE line and its two timing rows still read "(filled in)". Fill the STATE line from `docs/STATE.md` at 9f823ba. Fill the timing rows from the session's logs if they exist, otherwise write "not recorded". Commit it alone, before Group B's first commit.

### Speed rows (replaces the ground rule "Demand" and decision 5)

- **Basis: 180 deg/s loaded with 1 kg, and 540 deg/s unloaded** (adr-0025, Amendments, 2026-12-02 (1)). Every pass and fail is judged at the basis.
- **360 deg/s loaded** is run as information only: report each concept's utilization there beside the basis, so the margin to the old row is visible. It decides nothing.
- The rows are read from `data/shoulder/demand.json` by address. If it holds no 180 deg/s loaded row for yaw, stop and ask; do not interpolate between rows.

### The room Group B uses

The boxes are read by address from `data/shoulder/yaw_room.json` (`a2`, the baseline with the yaw stage proxy), not recomputed. Group B uses every baseline box from Ø30 to Ø44 and nothing larger. The room without the proxy stays reported only.

### What a yaw concept leaves the elbow (replaces the third bullet of "Output per passing concept")

The elbow drive cannot be coaxial below the yaw box, so report what is left off the axis.

- **B-E1. The off-axis room.** For each start station s0 from 100 to 160 mm below the SJC in 10 mm steps (the yaw box's lower end, so any yaw length can be read off), down to the elbow zone's upper face (230.2 mm below the SJC):
  - for D from 16 to 44 mm in 2 mm steps, the longest cylinder of diameter D parallel to axis 3, anywhere in the section, that starts at or below s0. Give its axis's offset from axis 3 (anterior/posterior and medial/lateral, mm) and its station range;
  - the free volume, in litres.
- **The rules for that room.** The same as Group A's coaxial room: t = 5, the pinhole rule, M3 hard, and the yaw box itself subtracted above s0. Two differences:
  - The coaxial column is not subtracted below s0, because memo 81 finding 3 shows it cannot follow M3 there. Report the room as free of any column, and say in the memo that the column's route past M3 is unaccounted.
  - The Ø6 harness is placed where it costs the off-axis cylinder least, and the memo names where.
- **Per passing concept:** read its box's lower end against B-E1 and give the best off-axis cylinder it leaves, beside the elbow's demand (adr-0008: 5.00 N·m static, 6.33 N·m at S3, 2.95 rad/s). Information only: the elbow drive is selected elsewhere.
- **G-B5.** A synthetic tube with an off-axis box keep-out and a coaxial plug reproduces its analytic off-axis cylinder (diameter, offset, length) within one voxel, at two start stations.

### Checkpoint B (adds to it)

Lead the decision summary with the trade in one table: for yaw boxes of Ø30, Ø38 and Ø44 at the best passing concept for each (or the closest failure if none passes), the yaw concept's length and mass, and the best off-axis cylinder left for the elbow at that concept's lower end. If no yaw concept passes at the basis in any box, say so first, with the shortfall at Ø44.

### Decisions this amendment makes (Joe approves them by committing it)

7. The basis rows are 180 deg/s loaded and 540 deg/s unloaded; 360 deg/s loaded is information only.
8. Group B reads Group A's boxes by address and screens Ø30 to Ø44 only.
9. What a yaw concept leaves the elbow is the off-axis room below its box, free of the column, which is left unaccounted below the box.
