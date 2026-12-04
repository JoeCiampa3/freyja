# Shoulder rerun brief (for Claude Code): the yaw screen under adr-0046 with CubeMars frameless candidates, then the pitch and roll packaging at the sourced basis

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives. Then read:
- adr-0046, all of it (new; it amends adr-0009 D6 for frameless kits);
- adr-0009 D2 to D6 (the map, statistics, rows and defaults);
- adr-0025's Amendments of 2026-12-02 (both) and 2026-12-03;
- memos 82, 83 and 84, the decision summaries and findings;
- the yaw concept brief with its Amendment 1, and the arm speed source brief with its Amendment 1: this brief reuses their rules unless it says otherwise;
- the shoulder packaging brief;
- `catalog/actuators/_SCHEMA.md`, `catalog/reducers/_SCHEMA.md`.

This brief belongs to the Ariadne track. It has two groups, A then B, each closed by its own checkpoint. It closes no roadmap leaf and selects nothing.

Tag: Delegate, both groups. End each session with a few lines for Joe (the decision summary of `CLAUDE.md` rule 6, kept short).

## Purpose

Memo 84: no yaw concept passes at the sourced basis, and the closest fail only on defaults. adr-0046 now replaces one of them for frameless kits: their peak rows are checked against T_mom, and every swing case enters the thermal row as continuous. This brief applies it.

Two things memo 84 did not try:
- **CubeMars frameless kits paired with the 3-stage GP 32 HP.** The RI30 (Ø38, 14 mm long, about 51 USD) was screened only with the CSF-8, because the yaw concept brief split each box into fixed motor and reducer fractions (0.3, 0.4, 0.5). With a 14 mm motor, the 0.5 fraction gave the reducer at most half the box and so excluded the 55 mm 3-stage gearhead in every box the RI30 fits. That rule was Claude's, in the brief, and it is replaced here.
- **Two RI30 kits on one shaft,** as one built-up candidate.

Joe also wants cost to be visible: a candidate at about 470 USD is a real cost on this project, against 51 USD for the RI30.

- **Group A** reruns the yaw screen with these changes.
- **Group B** reruns the pitch and roll packaging check at the sourced basis, with adr-0046 applied to the frameless options.

## What this brief does not do

- It edits no decision record, roadmap node or thread record, and stamps nothing.
- It changes nothing in the model, the sheet, `tools/envelope/` or any registry.
- It does not size a brake. It reports each concept's unused length, as memo 84 did.
- It does not start the elbow concept.
- It does not touch the UI schema test (memo 82 finding 9).

## Ground rules

- **Basis rows:** 180 deg/s with 1 kg [design] and 331.8 deg/s unloaded [sourced floor], read from `data/shoulder/inputs/yaw_concepts.yaml` as memo 84 set them. Information rows unchanged (180 / 540, 360 loaded, 221.8).
- **adr-0046 in the screen.** The rule enters through the inputs file with its source (`adr-0046 D1`, `D2`), never as an edit to a catalog entry's ratings. Which entries are gearless is read from each entry's `category`, per adr-0046 D4. List the categories you treat as gearless in the memo; if any entry is ambiguous, stop and ask.
- **The thermal row** (adr-0046 D2; adr-0009 D3(c), D4): for each basis case that loads the motor, the pooled RMS of the mapped torque over the case's trials, from `demand.json`'s kept samples, times 1.25, against T_cont. The static hold is its own case (one sample). Under S-H the hold leaves the motor's rows. Report the largest single-trial RMS of each swing case beside the pooled value, as information. Mark every frameless thermal row `provisional (adr-0046 D3)`.
- **Address-level hashing, byte-identical rebuilds,** as before.

## Group A: the yaw screen

### T0. Housekeeping

- `data/shoulder/inputs/packaging.yaml#/yaw` still describes the arm's room as memo 75 read it (the 32 to 35 mm section and the 85 to 95 mm dip). Correct the entries' sources and notes to cite memo 81 and adr-0025's Amendments of 2026-12-02 (first entry). If any script reads their values, say which and what moves; if a value would change, stop and ask.

### T1. The fit rule (replaces the yaw concept brief's "Split the box")

- A concept fits a box when its motor length + its reducer length + an allowance ≤ the box length, and each part's diameter ≤ the box's.
- The allowance is 8 mm [design, this brief], for the coupling and bearing memo 82 finding 11 says the lengths omit. It goes in the inputs file.
- The fraction rule's results stay in the output as an information block, so memo 84's numbers can be compared.

### T2. Candidates

- **CubeMars frameless kits** already in the catalog that fit a box: RI20 and RI30, at every winding the catalog holds.
- **The RI30 pair** (built-up, adr-0009 D2(d)): two RI30 kits of one winding on one shaft, rotors phase-aligned [design, this brief]. Torque ratings and mass are twice the entry's; length is twice the entry's plus a 2 mm gap [design, this brief]; rotor inertia is twice. Each value is read from the one entry. This is not a stack-length extrapolation: it is two published units. Write it as a derived candidate in the output, not a catalog entry.
- **Voltage.** The RI30 is rated at 24 V. Screen it at 24 V and at 48 V. At 48 V, its speed limit is derived from its KV as the K032's was from K_e; tag the 48 V rows `source_needed: CubeMars has not stated 48 V operation`.
- **Reducers:** every reducer entry, as before. No new reducer.
- **Cost.** Add an optional `price_usd` to `actuator-spec/v1` and `reducer-spec/v1` (`{value, currency, source, read}`: the vendor's or a distributor's public price for one unit, the page and the date read). Add it to the entries this screen uses, where a public price exists; null with `source_needed` otherwise. Add the field to both `_SCHEMA.md` files and CONVENTIONS in the same commit (rule 7). Each concept reports its parts' total price, with the parts that have none named. A built-up pair counts its kit twice.

### T3. The screen

- Every concept at the basis, with and without S-H.
- Rows per element: motor (T_mom-based peak for gearless entries per adr-0046, thermal, speed); reducer (as memo 84). For geared integrated units and every reducer, nothing changes.
- The B-E1 elbow room for each passing concept, read by its lower end as before (with the allowance in its length).

### Gates (Group A)

- **G-A1.** The adr-0046 rule: a synthetic gearless motor failing only its T_cont-based peak row passes with T_rep = T_mom; a synthetic geared unit with the same numbers does not; a mutation of the inputs file's rule moves exactly the gearless rows.
- **G-A2.** The thermal row: the pooled RMS of a synthetic two-trial case equals its closed form to 1e-9; mapping by N η is applied before the RMS (adr-0009 D2(b)).
- **G-A3.** The fit rule: a synthetic box admits a pair whose summed length plus allowance equals the box length and refuses one 0.1 mm longer.
- **G-A4.** The RI30 pair's values equal twice the entry's, and its length the stated sum; a mutation of the entry moves the pair's rows.
- **G-A5.** Every `price_usd` validates against its schema; a concept's total equals the sum of its parts.
- **G-A6.** As memo 84's G-B5: hashing and determinism.

**Checkpoint A.** Memo. Lead with the trade table at the basis, with and without S-H: for each box, the best concept, its worst row and u, length, mass, total price, and the elbow room it leaves. Say first whether any concept passes, and whether any CubeMars-motor concept does. Then: the K032100 + 51:1 and the RI30 + 51:1 on every row; the thermal row's pooled and single-trial RMS; the 24 V against 48 V difference for the RI30. Then gates, findings, questions. `fy state`, stop. Group B starts after Joe signs off.

## Group B: pitch and roll packaging at the sourced basis

- **T4.** `data/shoulder/inputs/packaging.yaml#/speed_rows`: loaded 180 deg/s with 1 kg [design], unloaded 331.8 deg/s [sourced floor], each citing adr-0025's Amendments; 360 / 540 and 360 / 720 kept as information rows. Regenerate `packaging.json`. Memo 84's scratch numbers at 180 / 331.8 for the top-three entries are the check: they must be reproduced exactly (G-B1).
- **T5.** adr-0046 for the frameless options (the RI115 built-up option's motor), with the thermal row as in Group A. The AK units and the gear stage are unchanged.
- **T6.** Price, as in T2, for the entries in each option's top three.
- **Report:** per axis and option, the top three at the basis and at μ = 0.10 and 0.20; the mass on the chest for the best pair (pitch and roll, both sides) against Joe's ceiling of four AKE90-8s (about 5.6 kg); total price per side.

### Gates (Group B)

- **G-B1.** The committed screen at 180 / 331.8 reproduces memo 84's scratch table to its printed precision.
- **G-B2.** adr-0046 moves only frameless rows (as G-A1).
- **G-B3.** Hashing and determinism.

**Checkpoint B.** Memo. Lead with the best pitch and roll pair at the basis, its chest mass and price, and what changed from memo 75. Gates, findings, questions. `fy state`, stop.

## Stop and ask before

- Treating any category as gearless that is not a frameless kit.
- Any 48 V claim for a CubeMars kit beyond the derived speed limit.
- Adding a reducer, a web motor, or editing a catalog entry's ratings.
- Any allowance, gap or factor not in the inputs file, or tuning one toward a fit.
- Any change under `tools/envelope/`, or a new dependency.

## Report as a finding

- A concept that passes only at 48 V, or only with S-H, or only by the fit rule: say which.
- A price that differs between the vendor and a distributor by more than 20 %.
- A frameless concept whose thermal row binds: the duty assumption (back-to-back swings, adr-0046 D2) is then what decides it.

## Decisions this brief makes (Joe approves them by committing it)

1. The fit rule is the summed length plus an 8 mm allowance [design]; the fraction rule is retired.
2. The RI30 pair is a valid built-up candidate, valued from the one entry.
3. Price is an optional catalog field, cited and dated, and every concept reports its total.
4. The RI30 is screened at 24 V and, as `source_needed`, at 48 V.
5. Group B's basis is 180 / 331.8 for pitch and roll, with the old rows as information.

## Prerequisites for Joe

- Commit adr-0046, the adr-0009 and adr-0025 amendments and this brief together. `CLAUDE.md`'s Current Ariadne brief line points here. Prompt Code with this path, its `sha256sum` prefix and "Group A".
- Separately, if you can: email maxon for the GP 32 HP's maximum intermittent input speed. The answer enters as a catalog edit you make, or as a later amendment.

## Amendment 1 (2026-12-03, after memo 85; before Group B)

Joe signed off Checkpoint A (memo 85's gate table). His rulings, by chat:
- **S-H is the path for yaw:** the static hold is carried by a power-off brake, not the motor. Every yaw concept from here is judged under S-H, and the basis screen without it stays in the output as information.
- **The thermal row is the pooled RMS** (adr-0046 D2, adr-0009 D3(c)), as Group A computed it. The single-trial maximum stays as information and is not a check. Frameless thermal rows stay provisional (adr-0046 D3).
- **No Bayside quote.** The K032100 concept is the fallback if CubeMars confirms neither 48 V operation nor a faster RI30 winding. Joe asks CubeMars about both.
- **The information rows stay** in the output.

Group B runs as written, then T7. Commit the other session's UI harness test files from that session before Group B's first suite run. If they are still uncommitted when you start, stop and ask.

### T7. Yaw: the brake, and the RI30's other windings

- **Brakes.** Find one to three power-off (spring-applied) brakes from public datasheets that:
  - hold at least the yaw hold at the motor shaft for each passing S-H concept: 1.25 × the static hold / N, with no efficiency credit [design, this brief: the backdriving efficiency is unsourced];
  - fit the unused length and diameter of that concept's box: 28.7 / 27.7 mm in ×38 / ×40 for the RI30 + GP 32 HP 51:1, less for the others.
  
  Enter each one in a new `catalog/brakes/` with a minimal `brake-spec/v1`: holding torque, the voltage and power to release it, OD, length, mass, inertia, price, and a citation per value. Add the schema file, `_SCHEMA.md` and `_INDEX.md` for the directory, and the CONVENTIONS row in the same commit (rule 7). Report per passing concept the brakes that fit, the updated length, mass and price, and the elbow room that's left. Report it as a finding if none fits.
- **RI30 windings.** If CubeMars's public pages list RI30 windings other than KV260, enter each in `actuator-spec/v1` as the KV260 entry is. Screen them at 24 V under S-H with the GP 32 HP and GP 42 C ratios, under the Group A rules. Report whether any passes at 24 V. If none is listed, say so. A winding is published data, not a new motor, so this does not need the "stop and ask" for a web motor.

**Checkpoint B** adds, after its pitch and roll lead: the yaw concepts with a brake (length, mass, price, elbow room) and the 24 V winding result.

### Decision this amendment makes (Joe approves it by committing it)

6. Yaw is judged under S-H. The brake is a catalog element of the built-up actuator (adr-0009 D2(d)). The thermal check is the pooled RMS.
