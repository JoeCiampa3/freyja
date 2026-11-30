# Shoulder packaging brief (for Claude Code): do real actuators fit each gimbal axis, starting with the roll cable

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives. Then read:
- adr-0025 (all of it, its Amendments included) and adr-0009 (D2 to D6);
- the decision summaries of memos 70, 71 and 72, and memo 73's finding 1;
- `catalog/README.md` and every file under `catalog/actuators/`;
- `docs/schemas/envelope-oracle.md` and `data/envelope/reserved/thorax.yaml`.

This brief belongs to the Ariadne track. It has one group and one checkpoint. Its output closes adr-0025 D4(f), the placement check. It closes no roadmap leaf and selects no actuator: selection is `rm.v1-shoulder-actuator-qualified`'s, through the adr-0009 map.

Tag: Delegate. End the session with a few lines for Joe (the decision summary of `CLAUDE.md` rule 6, kept short).

## Purpose

adr-0025 places the shoulder's three actuators:
- **pitch:** hollow, driven from the thorax side, on axis 1;
- **roll:** in the chest, driving a cable pair through the pitch bore;
- **yaw:** in the proximal upper arm.

The demand of adr-0025 D4(e) is at the hinge, with no factor. Speed rows are provisional: 360 deg/s of arm speed with 1 kg, and 720 deg/s unloaded. Per axis at those rows:

| | pitch | roll | yaw |
|---|---|---|---|
| peak joint speed (rad/s) | 14.3 / 28.7 | 6.3 / 12.6 | 14.3 / 28.7 |
| static at 1 kg (N·m) | 8.7 | 12.1 | 4.7 |
| swing peak, 1 kg at 360 deg/s (N·m) | 20.5 | 31.3 | 9.8 |
| swing peak, unloaded at 720 deg/s (N·m) | 27.4 | 42.2 | 9.0 |

This brief answers one question per axis: does a real actuator from `catalog/actuators/` meet its axis's capability screen and fit its room, through a transmission that also fits?

**Remote actuation is allowed on every axis** (Joe, 2026-11-29). An actuator may sit away from its joint and drive it through a belt, shaft or cable. adr-0025 D4 names one placement per axis. If an axis passes only through a remote option that D4 does not name (yaw anywhere but the proximal upper arm, for instance), that is a finding: changing D4 is Joe's ruling, not this brief's.

Roll goes first. It carries the most torque and has to deliver it through a cable, so it is the axis most likely to fail.

## What this brief does not do

- It selects nothing. Every catalog entry it writes is a candidate, said so in its `notes`. The screen below is not adr-0009's check: no map is built, and no statistic is taken from it.
- It changes nothing in the model, the sheet, `tools/envelope/`, `reservations.yaml` or any registry, and it adds no component to any registry. The fall sweep of adr-0025 D8(b) enters as a keep-out computed inside the script.
- It edits no decision record, roadmap node or thread record, and stamps nothing. It edits no catalog file it did not create.
- It does not design the gimbal, the bypass, the capstan or the belt. Their envelopes here are stated proxies.

## Ground rules

- **Input hashes.** The script hashes the values it reads, not whole files: the canonical JSON of each resolved address. This is memo 73 finding 1's fix, applied here from the start. A test shows that editing an unread part of an input file leaves the output's inputs hash unchanged, and editing a read value changes it.
- **Frames and room.** The thorax model frame, the envelope SJC (adr-0025 D5a), shell t = 5 mm. Reservations are reported both on and off, as in memos 70 and 71.
- **Catalog entries.** Every actuator value comes from a catalog entry, cited as adr-0009 D6 requires. A value the datasheet does not give is "not stated", and the row that needs it does not close (adr-0009 D6, "where the datasheet is silent").

## Inputs

`data/shoulder/inputs/packaging.yaml`, authored. Each entry is `{value, unit, source}`; nothing an address already holds is typed.

- **Demand.** The speed rows and per-axis figures are read from `data/shoulder/demand.json` by address. Use the trials' (τ, q̇) samples for the torque-speed screen.
- **Bus.** 48 V nominal. Cite its decision record or note by address if one exists; if not, report it. The minimum bus voltage has no record (adr-0009: 0028 is unwritten), so the speed screen uses the datasheet's rated voltage and is provisional.
- **Reading `actuator-spec/v1`** (`catalog/actuators/_SCHEMA.md`):
  - T_cont is `ratings[].rated_torque_nm` and T_mom is `peak_torque_nm`, both at the output. T_rep is not published, so T_rep = T_cont (adr-0009 D6).
  - Use only the voltages a file rates. A unit rated at 24 V alone is screened at 24 V, never extrapolated to 48 V.
  - Check `suspect_fields` before using any value, and report every value read from a suspect field.
  - The datasheets give no torque-speed curve. For the screen, the boundary is the line through (0, `no_load_speed_rpm`) and (`rated_torque_nm`, `rated_speed_rpm`), clipped at `peak_torque_nm` [design, this brief, a screen boundary built from cited points, as adr-0009 D6 allows; labelled as such].
- **Screen factors** (adr-0009 D4, task class):
  - 1.25 on torque against T_rep, or T_cont when T_rep is not stated (adr-0009 D6);
  - 1.25 on the continuous static hold against T_cont;
  - 1.0 on peak torque against T_mom.
  - These are the record's factors used as a screen, labelled as such.
- **Transmission proxies** [design, this brief]:
  - **Belt or gear stage:** ratio k from 1 to 4, efficiency 0.95.
  - **Cable capstan:** radius r from 8 mm up to the room the joint allows (below); capstan efficiency 0.95.
  - **Bowden conduit:** friction μ. Source μ for a lined conduit if you can (catalog or literature). If you cannot, run μ = 0.10 and 0.20 as sensitivity, labelled `source_needed`. Losses follow the capstan equation, e^(μ Σθ), over the conduit's total bend angle on the path you route.
  - **Cable:** for each tension the screen needs, find a sourced steel or synthetic cable with breaking load at least 3 times that tension [design factor, this brief], and its diameter. Its conduit's outer diameter is cited too, or tagged.
- **Harness proxy:** a bundle of Ø6 mm through the clavicle corridor [design, this brief: signal and 48 V for the yaw actuator and the hand].
- **Keep-out:** the shoulder module's fall sweep from memo 71's paths, recomputed in the script by memo 71's functions. That is the joint ball and the member (with the member at memo 72 T0a's on-state radius), swept to adr-0025 D7(c)'s strokes: rotation to Δθ_res in every direction perpendicular to the member, and axial travel to 60 mm. This is adr-0025 D8(b)'s reservation, held in the script only.

## Candidates

1. **The CubeMars files Joe has put in `catalog/actuators/`.** Screen every one against every axis. A unit that fails the capability screen for an axis is not fitted for that axis.
2. **If no CubeMars unit passes both the screen and the fit for an axis,** search the web for at most three more candidates for that axis: small housed actuators with a published datasheet that gives at least peak and continuous torque, speed, mass and dimensions.
   - A built-up actuator counts as one candidate (adr-0009 D2(d)). That means a CubeMars frameless motor already in the catalog, plus a reduction stage with its own datasheet, such as a strain-wave component set. Both elements are screened, and the reduction's ratio, efficiency, rated torques and envelope are cited.
   - Write one catalog entry per new part, in `actuator-spec/v1` with its `_INDEX.md` row, `notes` recording the source. Screen and fit them as above.
3. **If still none passes,** stop at the checkpoint with the three candidates closest to passing for that axis. For each, give every failing row's shortfall, as a number and as a ratio. Joe decides.

## Placement options per axis

Each option states where the actuator sits, how it drives the axis, and what it must clear. The fit is evaluated with the oracle: the actuator as a cylinder of its catalog diameter and length (or box, if the datasheet's housing is not round), and the transmission as a capsule along its path. A fit has skin margin at least t and every component margin at least 0, against:
- the reservations, both states;
- the keep-out;
- for roll and for the cable path, the clavicle member and the cables already routed in earlier tasks.

**Roll (first).**
- **R1, the only option** (adr-0025 D4b): the actuator is thorax-fixed in the chest. A Bowden pair runs from it, through the clavicle corridor, to a capstan on axis 2 at the joint. The cables pass along axis 1 through the pitch bore.
- **Capstan radius.** Choose r inside the joint-local room: the capstan as a disc about axis 2 at the SJC, inside memo 70's ball B. Report the largest r that fits, and every row at that r and at 8 mm.
- **The chain to report:**
  - cable tension at the 360 deg/s loaded peak and at the static hold, at the capstan;
  - tension at the actuator after conduit loss over the routed path, at each μ row;
  - the actuator torque and speed through its own drum, with the drum radius as a free parameter within the actuator's room;
  - the cable and conduit diameters from the cable entries;
  - the corridor fit: memo 70's M4 capsule radius (on and off) against the two conduits, the harness proxy and a clavicle structure ring of 1.5 mm wall [design, this brief, a CFRP tube as adr-0025 D8(c) names it]. Report the residual radius.
  - The chest placement: the actuator's best position in the thorax free field outside the keep-out, its margin and what binds, and the conduit path from it to the corridor's sternal end, with its total bend angle.
- **Continuous heat.** Report the static hold as continuous torque at the actuator, with adr-0009 D3(e)'s copper loss if the entry gives K_m. The static hold is permanent while the arm is out, and conduit friction is paid on it.

**Pitch.** Every option must keep a bore on axis 1 large enough for R1's two conduits, or route them around the pitch stage. Report which.
- **P1, coaxial at the joint, on the module.** The actuator's radius must stay within memo 70's R_w over its length. Expected to fail at catalog sizes; report the margin.
- **P2, on the member near its sternal end.** It moves with the module, but little: at the pivot the fall rotation moves it by its distance from P times Δθ_res. It drives axis 1 through a belt or a second Bowden pair along the corridor. Fit it in the free field near P, outside the keep-out swept about P. For a belt, check the belt capsule along the corridor, and the pulley on axis 1 inside the disc budget.
- **P3, thorax-fixed, by Bowden to a capstan on axis 1.** This is R1's arrangement applied to pitch, with the same chain to report as R1, and the corridor then carries four conduits.
- **Corridor bookkeeping.** For every combination that passes on all three axes, report the corridor's total load (conduits, harness and tube wall) against memo 70's M4 radius, reservations on and off. With P3 and Y3 together, it carries six conduits.

**Yaw.**
- **Y1, coaxial with axis 3 in the proximal upper arm** (adr-0025 D4c). It sits in the upper arm's section from 45 to 75 mm below the SJC (`data/envelope/upper_arm_R_sections.csv`, `cheb_r_t5`, by address). The elbow drive also lives in the upper arm and is not selected (adr-0045 D1), so report the axial length yaw leaves free above the elbow's mechanism.
- **Y2, lower in the upper arm.** The actuator sits further down the upper arm and drives axis 3 at the joint through a coaxial tube or a belt. Report the section it takes and the length it leaves the elbow drive.
- **Y3, thorax-fixed, by Bowden to a capstan on axis 3.** The conduits cross axes 1 and 2, so report their total bend angle as the worst over the required set R, not at neutral. Over R, report the cable path-length change that couples yaw to q1 and q2, as a bound. The corridor then carries two more conduits.
- **Report for each yaw option:**
  - the actuator mass that leaves the arm, against Y1;
  - a note that memo 72's demand counted the yaw actuator inside the upper arm's mass budget (its decision 5). Moving it out only lowers the demand, so nothing is recomputed.
- **The radius dip.** Check the 19 to 21 mm dip at 85 to 95 mm below the SJC: is it skin, or a cut or region artefact? Use the ledger's own labels and the oracle, then say which.

## Stop and ask before

- Any change under `tools/envelope/`, or adding a registry component.
- Adding a dependency.
- Editing a catalog file Joe wrote, beyond T0a's pruning. A value in one that looks wrong is a finding.
- Choosing any proxy, factor, step or tolerance not in the inputs file, or tuning one toward a fit.
- More than three web candidates for an axis.

## Report as a finding, and stop if it blocks a task

- A CubeMars file lacks a value the screen needs (peak torque, continuous torque, speed at rated voltage, dimensions, mass). Report which, and screen it on what it has.
- No sourced Bowden friction coefficient, or no sourced cable at R1's tension. Run the sensitivity rows and say so.
- The corridor cannot pass R1's two conduits with the reservations on. That is adr-0025 D8(c)'s open risk realised. Report the residual radius, and continue with the reservations off.
- Any fit whose binding is a slab overrun or a cut plane, not skin, a component or the keep-out.

## Gates

Authored before the work. Each gate is reported pass or fail with its numbers, and Joe signs off the gate table.

- **G1. Addresses.**
  - Every demand figure equals `data/shoulder/demand.json` at its address.
  - Every actuator value equals its catalog entry.
  - A test mutates one catalog value and one demand value, and the output changes.
- **G2. Address hashing.** An edit to an input file's unread part leaves the output's inputs hash unchanged, and an edit to a read value changes it (the ground rule).
- **G3. Transmission arithmetic.**
  - For a synthetic chain, the actuator-side torque and speed equal the closed form to 1e-9, both with and without conduit loss: τ_act = τ_joint e^(μΣθ) r_drum / (r_cap η_cap), and ω_act = ω_joint r_cap / r_drum.
  - Power through the chain is conserved less the losses, to 1e-9.
- **G4. Fit, synthetic.** A cylinder placed against a known cylinder component and against the keep-out's synthetic analogue reports its margin at the analytic value, within the oracle's sample spacing.
- **G5. Keep-out.** The recomputed sweep reproduces memo 71's ball-only s_avail at c = 25 mm, i = 0, for forward 90° and lateral 0°, within 0.1 mm.
- **G6.** Two builds of `data/shoulder/packaging.json` are byte-identical, and the committed file equals a fresh build. The test that needs the cache skips without it and says so.

## Tasks

**T0. Baseline (no commit).**
- `fy thread build`, `fy test --quick`; record counts and timings.
- List the catalog files present. For each, state whether it has every value the screen needs.
- Confirm the demand, room and fall-arc addresses resolve.

**T0a. Prune the catalog (own commit; Joe's instruction, 2026-11-29).**
- `git rm` every file whose `category` is `gimbal_motor`: direct drive, no gearbox, single-digit N·m. Remove their rows from `_INDEX.md` and correct its entry count. The commit message lists the ids.
- Nothing else is pruned. Frameless motors stay as elements of built-up candidates, and size is left to the screen: it is arithmetic, and only units that pass it are fitted with the oracle, so keeping them costs little run time.

**T1. Inputs, script and gates (one commit; tests first).**
- `analysis/shoulder_packaging.py`, no arguments, writing `data/shoulder/packaging.json` (generated, tracked, banner keys, no timestamp).
- The inputs file.
- Tests for G1 to G6.

**T2. Screens and fits, roll first (one or more commits).** R1, then P1 to P3, then Y1, each over every passing candidate. Then the web candidates, if step 2 of Candidates is reached, as their own commit with their catalog entries.

**Checkpoint.** Memo per `CLAUDE.md` rule 6. Lead with the decision summary, in plain language:
1. **Roll.** Does a candidate pass through R1 with the reservations on? At what capstan radius, cable tension and actuator torque? How much corridor radius is left? What does conduit friction cost, continuously and at the peak?
2. **Pitch.** Which option passes, with which candidate, and whether the roll conduits still pass the pitch stage.
3. **Yaw.** Which of Y1 to Y3 passes, and with which candidate; how much length Y1 or Y2 leaves the elbow; and what the radius dip is. If only Y2 or Y3 passes, adr-0025 D4(c) needs Joe's ruling, and the memo says so.
4. **Per axis:** the best candidate's screen utilizations, beside the 1.25 factor, and its mass.
5. **Shortfalls.** What fails, and by how much. Whether lowering the speed rows (adr-0025 D4e, Joe's downsizing clause) would make it pass, and at what row.

Then the gate table, a table per axis and option over every candidate, findings and questions. `fy state`, stop.

## Decisions this brief makes (Joe approves them by committing it)

1. **The screen is adr-0009's factors on the hinge demand through stated transmission proxies.** It is a feasibility check for adr-0025, not adr-0009's map or selection.
2. **The transmission proxies, the cable safety factor of 3 and the harness and tube proxies are [design].** Each is reported, and none is tuned.
3. **The fall sweep is a keep-out inside the script,** not a registry component, until adr-0025 D8(b)'s reservation is authored.
4. **Input hashes are address-level** in this script (memo 73 finding 1).
5. **Web candidates are limited to three per failing axis,** written as catalog entries with status candidate.

## Prerequisites for Joe

- The CubeMars files are in `catalog/actuators/`, one per unit, each with its datasheet cited.
- `CLAUDE.md`'s Current Ariadne brief line points here. Commit, then prompt Code with this path and its `sha256sum` prefix.
