STATE: base 081649032ebf | brief architecture sha256:cbb8d3e98538, ariadne sha256:e2916ec72ae4 | snapshot sha256:492fe816e6d8 | tests 3171/3175 | dirty yes

(dirty: this memo, untracked when `fy state` ran, `docs/STATE.md`, and another session's two uncommitted browser-harness test files, `tests/test_ui_browser.py` and `tests/test_ui_harness.py`. `fy state` ran the full suite on this tree under `fy test`: 3171 passed, 0 failed, 4 skipped, the 26 `inputs` tests not run again because their inputs are unchanged since they last passed. The harness fix is in that tree; without it `tests/test_ui_browser.py::test_pages_share_one_browser_and_nothing_else` fails, as on a clean HEAD.)

# Memo 85: shoulder rerun brief, Group A: the yaw screen under adr-0046

Brief: `docs/briefs/ariadne/shoulder-rerun-brief.md`, sha256 `e2916ec72ae4…` (the prompt gave no hash prefix, so nothing was checked against one). Group A (T0 to T3, gates G-A1 to G-A6), Checkpoint A. Group B is not started.

Nothing changed in the model, sheet, template, `pre_processor`, `tools/envelope/`, any registry, decision record, roadmap node or thread record. No dependency was added. Nothing is stamped. No catalog entry's ratings were edited; the entries only gained an optional `price_usd`.

Commits:
- 3c59322: T0. `packaging.yaml`'s yaw entries cite memo 81 and adr-0025's Amendments of 2026-12-02. No value moved.
- cc870b0: T2's price field. Optional `price_usd` in `actuator-spec/v1` and `reducer-spec/v1` (one `$defs/price`), both `_SCHEMA.md`, CONVENTIONS, the prices read on 2026-12-03, `yaw_concepts.json` regenerated for its input hash only.
- 0816490: T1 to T3. `analysis/yaw_concepts.py` (`yaw-concepts/3`), its inputs file (`yaw-concepts-inputs/3`), G-A1 to G-A6 in `tests/test_shoulder_rerun.py`, `tests/test_yaw_concepts.py` and `analysis/arm_speed_sources.py` (and its test) following the new keys, CONVENTIONS in the same commit.
- Then this memo with `docs/STATE.md`.

## Decision summary

**No yaw concept passes at the sourced basis, and no CubeMars-motor concept does: 0 of 453, in every box.** The basis is 180 deg/s with 1 kg and 331.8 deg/s unloaded, with the hold. Ø30 admits no pair at all. The new fit rule (motor + reducer + 8 mm ≤ box length) admits 276 concepts from the catalog entries as they are (195 under the fraction rule), 453 with the RI30 at 48 V and the pair; the fraction rule's own results reproduce memo 84's (0 pass, closest 1.2517).

**It gets close, and then it needs three things at once.** Without the hold on the motor (S-H, a brake or self-locking stage), 11 concepts pass: 1 Parker and 10 CubeMars. Every one of them also needs (a) adr-0046 D1 (T_rep = T_mom for a frameless kit; at T_cont every one fails its peak row by 1.4 to 2.8x) and (b) for the 10 CubeMars ones, 48 V operation that CubeMars has not stated.

| Number | Value | Reference |
|---|---|---|
| Concepts passing at the basis | 0 of 453 | 0 of 195 at memo 84 |
| Closest at the basis | RI30 pair + GP 32 HP 51:1, 1.087 (the hold on the motor, +8.7 %) | single RI30: 2.17 |
| Passing under S-H | 11 (K032100 in Ø32; RI30 and its pair at 48 V in Ø38 to Ø44) | 0 of 195 at memo 84 |
| RI30 at 24 V, S-H, unloaded row | 1.037 on motor speed (+3.7 %), so it fails | 0.518 at 48 V |
| Cheapest passing | RI30 at 48 V + GP 32 HP 51:1: 253 g, 77.0 mm, $409.25 | pair $461.15, 293 g |
| Thermal row at the basis | pooled 0.79 (single RI30), 0.40 (pair), 0.50 (K032100); never the worst row | single-trial maximum 1.90, 0.95, 1.20 |

Decisions for you, with my recommendation:
1. **Get CubeMars to state the RI30's 48 V rating, or drop the CubeMars route.** Without it no CubeMars concept passes even with S-H. Recommend: ask CubeMars in writing; do not build on the derived 48 V speed.
2. **Decide whether S-H is the path.** All 11 passes need a brake or a self-locking stage that the screen does not size; the RI30 concepts leave 7.7 to 28.7 mm of the box, the K032100 concept 2.1 mm. Recommend: yes, and size the brake next.
3. **Decide what the swing duty is for the frameless thermal row.** The pooled RMS passes; the single worst trial would fail the single RI30 (1.90) and the K032100 (1.20). Recommend: treat the thermal row as provisional (adr-0046 D3 already says so) and get a duty cycle before relying on it.
4. **Prices:** Parker publishes none, and two maxon ratios have no shop page. Recommend a Bayside quote for the K032100 if it stays a candidate.

What would change the conclusion: a CubeMars statement that the RI30 does not run at 48 V (all 10 CubeMars passes go); a thermal duty that loads the single RI30 above its pooled value; a sourced motor_peak limit lower than the datasheet peak (D1's T_mom is the datasheet peak, with no stated duration).

## Result 1: the trade table at the basis

"Best" is the lowest worst-row u in the box; at the basis nothing passes, so these are the closest. Length includes the 8 mm allowance. Elbow room is the largest cylinder `yaw_elbow_room.json` leaves the elbow drive below the concept's lower end (Ø × length in mm, free volume).

| Box (Ø × L mm) | Best concept | Worst row, u | Length | Mass | Total price | Elbow room |
|---|---|---|---|---|---|---|
| Ø30 × 113.7 | none fits (no motor + reducer + 8 mm) | | | | | |
| Ø32 × 112.7 | K032100 + GP 32 HP 79:1 | reducer speed (unloaded), 1.252 | 110.6 | 333 g | $357.35 + motor (no price) | Ø32 × 35, 0.117 l |
| Ø34 × 109.7 | K032050 + GP 32 HP 79:1 | motor cont (hold), 1.334 | 97.9 | 283 g | $357.35 + motor (no price) | Ø36 × 37, 0.144 l |
| Ø36 × 108.7 | K032050 + GP 32 HP 79:1 | motor cont, 1.334 | 97.9 | 283 g | as Ø34 | as Ø34 |
| Ø38 to Ø44 | RI30 pair + GP 32 HP 51:1 | motor cont, 1.087 | 93.0 | 293 g | $461.15 | Ø42 × 36, 0.174 l |

The best CubeMars concept is the same in every box from Ø38 to Ø44. RI20 is far off: closest 3.44 (RI20 + GP 32 HP 103:1, Ø32, the hold), 1.57 even under S-H.

## Result 2: the same table under S-H

| Box | Passing | Best concept | Worst row, u | Length (unused in box) | Mass | Total price | Elbow room |
|---|---|---|---|---|---|---|---|
| Ø30 | none fits | | | | | | |
| Ø32 | 1 | K032100 + GP 32 HP 51:1 | reducer peak, 0.939 | 110.6 (2.1) | 333 g | $357.35 + motor (none) | Ø32 × 35, 0.117 l |
| Ø34, Ø36 | 0 | K032050 + GP 32 HP 79:1 (closest) | reducer speed, 1.252 fails | 97.9 | 283 g | as above | Ø36 × 37 |
| Ø38, Ø40 | 2 | RI30 at 48 V + GP 32 HP 51:1 | reducer peak, 0.939 | 77.0 (28.7 / 27.7) | 253 g | $409.25 | Ø44 × 42, 0.204 l |
| Ø42, Ø44 | 3 | RI30 at 48 V + GP 42 C 53:1 | motor peak, 0.855 | 92.0 (9.7 / 8.7) | 500 g | $51.90 (reducer: no price at 53:1) | Ø42 × 36, 0.174 l |

The 11 passes: Ø32 K032100 + 51:1; RI30 at 48 V + GP 32 HP 51:1 in Ø38 to Ø44 (4); the RI30 pair at 48 V + GP 32 HP 51:1 in Ø38 to Ø44 (4); RI30 at 48 V + GP 42 C 53:1 in Ø42 and Ø44 (2). The pair passes at 0.939 on the reducer's peak, so the pair's extra torque buys nothing once the hold is gone. Under memo 82's basis (180 / 540) the same screen passes 0 with and without S-H.

The sensitivity S-D45 (Ø45 × 97.7 mm, the K044 stacks, 12 concepts) passes 0, with and without S-H. It is a block, not discussed.

## Result 3: K032100 + 51:1 and RI30 + 51:1 on every row

GP 32 HP 51:1: N 51.24, η 0.7 (cited), motor torque at the loaded peak 0.209 N·m, motor speed 3509 rpm loaded and 6468 rpm unloaded. u at each row; "thermal" is the pooled RMS row, "trial" the single-trial maximum beside it.

| Concept (box) | Row | Red. peak | Red. cont | Red. speed | Motor cont (hold) | Motor thermal | Motor peak | Motor speed | Thermal, single trial |
|---|---|---|---|---|---|---|---|---|---|
| K032100 (Ø32) | 180 / 1 kg | 0.939 | 0.741 | 0.439 | 1.376 | 0.502 | 0.748 | 0.286 | 1.201 |
| | 331.8 / none | 0.498 | 0.741 | 0.808 | 1.376 | 0.224 | 0.397 | 0.528 | 0.572 |
| RI30, 24 V (Ø38) | 180 / 1 kg | 0.939 | 0.741 | 0.439 | 2.173 | 0.793 | 0.911 | 0.562 | 1.897 |
| | 331.8 / none | 0.498 | 0.741 | 0.808 | 2.173 | 0.354 | 0.483 | **1.037** | 0.903 |
| RI30, 48 V | 180 / 1 kg | as 24 V | | | 2.173 | 0.793 | 0.911 | 0.281 | 1.897 |
| | 331.8 / none | as 24 V | | | 2.173 | 0.354 | 0.483 | 0.518 | 0.903 |
| RI30 pair, 24 V | 180 / 1 kg | 0.939 | 0.741 | 0.439 | 1.087 | 0.397 | 0.455 | 0.562 | 0.948 |
| | 331.8 / none | 0.498 | 0.741 | 0.808 | 1.087 | 0.177 | 0.242 | **1.037** | 0.451 |
| RI30 pair, 48 V | both rows | as 24 V | | | 1.087 | 0.397 / 0.177 | 0.455 / 0.242 | 0.281 / 0.518 | 0.948 / 0.451 |

The static hold on the motor (1.376, 2.173, 1.087) is what fails at the basis. Under S-H the worst row is the reducer's peak at 0.939 (loaded) or the reducer's speed at 0.808 (unloaded), plus the motor speed at 24 V.

## Result 4: the thermal row

Pooled RMS of axis 3's torque over the row's 94 trials, from the kept samples (every 4th sample, 101 per trial, trapezoid weights, each trial weighted by its duration), before the 1.25 factor and the map:

| Row | Pooled RMS | Single-trial maximum | demand.json's full-resolution pooled RMS |
|---|---|---|---|
| 180 deg/s, 1 kg | 1.7293 N·m | 4.1367 N·m | 1.7293 |
| 331.8 deg/s, none | 0.7713 N·m | 1.9686 N·m | 0.7713 |

The two pooled values agree with demand.json's to under 1e-6 N·m (G-A2 allows 2e-3 relative). The thermal row is 1.25 × pooled RMS / (N η T_cont). It is never the worst row at the basis (0 of 453), because the hold (5.92 N·m) is a larger continuous load than 1.25 × 1.73 N·m. Under S-H it is never the worst row of a passing concept either (0 of 453 bind). It is above 1 in 293 concepts at the basis, always behind the hold. The single-trial value is above 1 in 405. All thermal rows of frameless kits are marked `provisional (adr-0046 D3)`: the design's mounting is not the vendor's.

## Result 5: the RI30 at 24 V and at 48 V

Only the speed limit differs: 6240 rpm at 24 V (the entry's published no-load speed) and 12 480 rpm at 48 V (KV 260 × 48 [derived], tagged `source_needed: CubeMars has not stated 48 V operation`). The torque ratings are the entry's (published at 24 V) at both voltages; I applied them at 48 V unchanged, which is also not sourced. At the unloaded row (6468 rpm at the motor) 24 V gives u = 1.037 and 48 V gives 0.518. At 24 V no RI30 concept passes under S-H at any ratio; every one of the 10 CubeMars passes is at 48 V. G-A4 shows nothing else moves with the voltage.

## Gates

| Gate | Result |
|---|---|
| G-A1 adr-0046 rule | pass. A synthetic gearless motor that fails only its T_cont-based peak row (u 1.25) passes with T_mom (0.417); a geared one with the same numbers fails at 1.25, and nothing else differs. Setting the inputs file's rule to T_cont moves exactly the gearless `motor_peak` rows (and no other row) of the real screen; every motor of this screen is a frameless kit. |
| G-A2 pooled RMS | pass. A two-trial case equals its closed form to 1e-9, and the map is applied before the RMS (the mapped pooled value equals the closed form / (N η) to 1e-9). The committed rows equal a recomputation from the kept samples. |
| G-A3 fit rule | pass. A pair of parts whose lengths plus 8 mm equal the box admits; 0.1 mm longer refuses; a part wider than the box refuses. Allowance 8 to 12 mm changes the count and nothing in the fraction-rule block. |
| G-A4 pair | pass. Every pair value is 2 × the entry's, its length 2 × 14 + 2 = 30 mm; mutating the entry's rated torque moves the pair's and the single's rows and nothing else. |
| G-A5 price | pass. Every `price_usd` (30 or more) validates; six mutations fail the schema; every concept's total equals the sum of its parts; the pair counts its kit twice ($103.80); a mutated catalog price moves exactly its concepts. |
| G-A6 hashing | pass. Two builds are byte-identical and equal the committed file; unread edits leave the inputs hash, each read edit moves it. |

## Findings

1. **Every pass needs S-H, adr-0046 D1 and, for CubeMars, 48 V.** None passes at the basis. At T_cont the 11 passing concepts fail their motor peak at 1.75 (K032100), 2.76 (RI30) and 1.38 (pair). 10 of the 11 fit only by the new rule (they fail the retired fraction rule's fit); the K032100 concept fits both.
2. **The 48 V speed is derived, not sourced.** The 10 CubeMars passes rest on it. At 24 V the unloaded motor speed is 3.7 % over. I did not claim anything beyond the derived speed.
3. **The fit rule changes the candidate set more than the thermal rule does.** Entries as they are: 276 concepts against 195 under the fractions; the RI30's 48 V variant and the pair add 177 more. The thermal row binds in none.
4. **No frameless thermal row binds as the worst row,** at the basis or under S-H. The single-trial maximum exceeds 1 for the K032100 (1.20) and the single RI30 (1.90), and is 0.95 for the pair.
5. **A concept's price is often incomplete.** The six Parker windings and the CSF-8 have no public price; the GP 32 HP has none at 14:1 and some ratios, and the GP 42 C has one only at 3.5:1 and 15:1. The GP 42 C 53:1 concept's $51.90 is the motor alone.
6. **Prices come from one source each.** No unit has a vendor price and a distributor price, so a difference above 20 % cannot be reported. CubeMars prices are the vendor's page for one unit; maxon's are its US shop's price scale for 1 to 4 units, excluding shipping, in USD; both were read on 2026-12-03.
7. **Only a few motors fit any box.** RI20, RI30 (24 V, 48 V, pair), K032050 and K032100. K032200 (73 mm) fits no box; the K044s fit only the S-D45 box; every other frameless entry is wider than Ø44.
8. **The suite failed at first, for reasons outside this brief.** The first full run (at cc870b0) had 19 failures: `yaw_concepts.json` stale for its inputs hash (fixed in that commit), the rest browser-harness failures and timeouts under load. `tests/test_ui_browser.py::test_pages_share_one_browser_and_nothing_else` fails on a clean HEAD (e9988a5) too. Another session's uncommitted harness fix (two test files, not in my commits) clears them: the full run at 0816490 had 3140 passed, 0 failed, 6 errors.

## Tolerances, choices and my mistakes

- No tolerance of the screen was chosen. The 8 mm allowance, the 2 mm gap, the 1.25 factors and the two voltages are the inputs file's, from the brief. The test tolerance for the sampled RMS against demand.json (2e-3 relative) was set before I measured the difference; the measured difference is under 1e-6 N·m.
- The 24 V torque ratings are used at 48 V (finding 2 and Result 5). The brief asks only for the speed to be derived.
- Mistakes: my first price insertion script aborted on a stray assertion before writing anything (no harm; rerun for the reducers). I ran the full suite once before regenerating `yaw_concepts.json`, so it failed on the stale hash. The full run at 0816490 found 6 errors in `test_arm_speed_sources` that `--quick` does not cover (it read the retired `fraction` key); I fixed the script and its test and reran those two files, not the whole suite. My `--quick` run at 17:28 overlapped another session's UI run for about two minutes (its report), so that session's timings are slightly contaminated; the 1154 s suite at 0816490 ran with its harness fix in the tree and is the figure to use.

## Questions for Joe

1. Does CubeMars state 48 V operation for the RI30 (and the same torque ratings at 48 V)? Should I ask them, or do you want the 24 V screen only?
2. Is S-H the path for Group B (a brake or self-locking stage in the 7.7 to 28.7 mm the RI30 concepts leave; the K032100 concept leaves 2.1 mm)?
3. Do you want a second price source for the units, or a Bayside quote for the K032100?
4. Should the information rows (360 / 540 / 221.8) be dropped from the output, since nothing passes at any of them? They are kept.

Group B (the shoulder rerun) starts only after you sign off.
