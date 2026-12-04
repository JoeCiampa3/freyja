STATE: base 0b762c5aee3e | brief architecture sha256:cbb8d3e98538, ariadne sha256:5cc20d538148 | snapshot sha256:492fe816e6d8 | tests 3193/3199 | dirty yes

**About this line.**
- **Dirty:** this memo, untracked when `fy state` ran, and `docs/STATE.md`.
- **The test count:** `fy state` reused T7's full-suite run, because the tree key is unchanged; on your instruction there was one full run for T6 and T7. Its 2 failures were `tests/test_ui_schemas.py`'s two schema-listing tests. The run had T7's new `brake-spec-1.schema.json` untracked: the app lists tracked files, the test globs the disk.
- **On the committed tree:** that file passes (6 in 29.54 s), as do `--quick` and `--ui` (see "My mistakes"). The full suite has not been run on the committed tree. `fy state --rerun` would do it in about 33 min.

# Memo 86: shoulder rerun brief, Group B and T7: pitch and roll at the sourced basis, and the yaw brake

Brief: `docs/briefs/ariadne/shoulder-rerun-brief.md`, Amendment 1 (Group B, then T7), Checkpoint B. The prompt gave no hash prefix, so I checked none.

**What did not change.** None of these moved:
- the model, the sheet, the template, `pre_processor` or `tools/envelope/`;
- any registry, decision record, roadmap node or thread record;
- any catalog rating.

No dependency was added and nothing is stamped. The actuator entries gained only a cited `price_usd`. `catalog/brakes/` is new.

**Commits:**
- **dbbf7b2, T4.** The speed rows are 180 deg/s with 1 kg (loaded) and 331.8 deg/s (unloaded). 360/540 and 360/720 stay as information rows. Gate G-B1.
- **2bd6161, T5.** adr-0046 applied to the frameless pitch and roll options, with a pooled-RMS thermal row. Gates G-B1 to G-B3.
- **487d0b2, T6.** Prices for the 11 entries that make some option's top three.
- **0b762c5, T7.** `catalog/brakes/` (`brake-spec/v1`: three entries, the schema, `_SCHEMA.md`, `_INDEX.md`), and the `brake` block in `yaw_concepts.json` (`yaw-concepts/4`).
- **Then this memo with `docs/STATE.md`.**

## Decision summary

**Pitch and roll both pass at the sourced basis, from the chest by Bowden, with reservations on.** Memo 75 found no pitch candidate at 360/720. Now the screen places the pair at both conduit friction values (μ 0.10 and 0.20):
- roll: the AKE90-8, placed first;
- pitch: the AK10-9, placed against the roll unit.

The pair is 4.68 kg on the chest for both sides (5.6 kg ceiling) and $1182.80 per side.

**Yaw: under the static-hold ruling (S-H), only the RI30 (48 V) + GP 32 HP 51:1 takes a brake.** Two of the three brakes fit and turn in every box from Ø38 to Ø44. The pair, the GP 42 C 53:1 and the K032100 take none.

| Number | Value | Reference |
|---|---|---|
| Roll, AKE90-8, placed | worst u 0.3446 (μ 0.10), 0.3989 (μ 0.20); fit margin 6.03 mm | memo 75: 0.85 at μ 0.10 and a fail at μ 0.20 (1.14), at 360/720 |
| Pitch, AK10-9, placed after roll | worst u 0.6624 (μ 0.10), 0.8092 (μ 0.20); fit margin **0.917 mm** | memo 75: no candidate (best 1.13); memo 75's 360/540 recommendation: 0.79 |
| Chest mass, pair, both sides | **4.68 kg** with AK10-9 V3 (4.72 kg with V2) | the 5.6 kg ceiling (four AKE90-8s): 0.92 kg under |
| Price per side | **$1182.80** (AKE90-8 $483.90 + AK10-9 $698.90) | no earlier figure |
| Yaw + brake, RI30 + GP 32 HP 51:1 | 94.0 mm, 373 g (Kendrion) | 77.0 mm, 253 g, $409.25 without a brake (memo 85) |
| Brake hold use | u 0.385 (Kendrion), 0.361 (Ogura), 0.771 (SG) | 1.25 × the static hold / 51 = 0.1156 N·m at the motor |

Decisions for you, each with my recommendation:
1. **Pitch's 0.917 mm fit margin.** It is the least margin of any placed part, and below the 1 mm sampling memo 75's G4 verified the fit test to. Recommend: carry the pair into CAD, but treat the pitch placement as unconfirmed until the CAD check.
2. **A lighter roll.** AK10-9 V3 + AK60-39 V3 would be 3.38 kg and $1147.80 per side. Each passes both μ alone (roll 0.7621 and 0.8788). But the screen places pitch only against the AKE90-8, so this pair has never been placed together. Recommend: one scratch placement run with the AK60-39 as roll before choosing. The committed script always places the first passing roll unit, so that is a script change, and it is yours to ask for.
3. **The yaw brake.** Recommend the Kendrion Servo Slim Line size 04:
   - it holds at u 0.385, fits Ø38 at Ø38 and turns at u 0.81 on the unloaded row;
   - it adds 17 mm and 120 g;
   - it leaves 0.174 L of elbow room, against 0.204 L without a brake.

   The Ogura MCNB-3T holds and fits, but its 6000 rpm limit fails the unloaded row (u 1.078). None of the three publishes a price, so ask Kendrion for one.
4. **The RI30's other windings.** CubeMars lists none but KV260, so nothing was screened at 24 V. Your question to CubeMars (48 V operation, or a faster winding) still gates the CubeMars yaw route.

What would change the conclusion:
- a sourced conduit μ above 0.20 (pitch is at 0.81 at 0.20);
- a CAD fit that loses pitch's 0.9 mm;
- a brake price far above the motor's;
- CubeMars declining both 48 V and a faster winding: yaw then falls back to the K032100, which no brake fits (2.1 mm unused).

## Result 1: pitch and roll from the chest

The screen places one axis at a time, each in the fixed set of those placed before it: roll (R1), then pitch (P3), then yaw (Y3). The placement uses the screen's μ 0.10 table at r_cap 29.33 mm. Its candidate is the first passing entry, in screen order, whose best placement fits with the reservations on. Each candidate is then screened again at its placement's own bend at P.

| Axis | Placed | OD × L (mm) | Mass | Price | Fit margin (on) | Rescreen u at μ 0.10 / 0.20 |
|---|---|---|---|---|---|---|
| Roll | AKE90-8 KV35 | 107.5 × 43.5 | 1400 g | $483.90 | 6.03 mm | 0.3446 / 0.3989 |
| Pitch | AK10-9 V2 KV60 (V3 identical in geometry and rescreen, 20 g lighter) | | 960 g (V3 940 g) | $698.90 | 0.917 mm | 0.6624 / 0.8092 |
| Yaw | none placed after roll and pitch | | | | | |

Pitch candidates that fail, after roll is placed:
- **AKE90-8:** −11.24 mm. It is the best pitch unit on the screen (0.4388 at μ 0.10) but does not fit beside the roll unit.
- **AKA10-9:** −0.458 mm.

The screen picks the V2 because it comes first in screen order. V2 and V3 tie on every row, and the V3 is lighter. I recommend the V3.

**Pairs.** The figures below are each axis's own candidate row with reservations on, read off together. Only the AKE90-8 + AK10-9 pair is placed together; the others are not.

| Pitch + roll | Both sides | Per side | Passes at |
|---|---|---|---|
| AK10-9 V3 + AKE90-8 (placed) | 4.68 kg | $1182.80 | μ 0.10 and 0.20 |
| AK10-9 V3 + AK80-64 | 3.58 kg | $1588.80 | μ 0.10 and 0.20 (not placed together) |
| AK10-9 V3 + AK60-39 V3 | 3.38 kg | $1147.80 | μ 0.10 and 0.20 (not placed together) |
| AK80-9 V3 + AK60-39 V3 | 2.48 kg | $928.80 | μ 0.10 only: pitch 0.9582 / 1.4293 (not placed together) |
| AK80-9 V3 + AKE80-8 | 2.12 kg | AKE80-8 unpriced | μ 0.10 only: 0.9582 and 0.9773 (not placed together) |

**Yaw from the chest.** Nothing is placed once roll and pitch are in. Memo 75 placed the AK10-9 for yaw with 0.9 mm, but that was with roll alone. Yaw from the chest is now closed. Since Checkpoint A the yaw route is the in-arm concepts under S-H, so this closes nothing that was open.

## Result 2: the screen, top three per axis and option

Each cell gives worst u, worst row, mass and price. A table's top three are the entries at or below its third-lowest worst u. The AK10-9 V2 and V3 tie on every row and are printed once as "AK10-9". "Basis" is μ 0 at r_cap 29.33 mm.

| Axis, option | Basis | μ 0.10 | μ 0.20 |
|---|---|---|---|
| Pitch, Bowden | AKE90-8 0.3851 speed; AK10-9 0.5436 speed | AKE90-8 0.4388 speed; AK10-9 0.6200 envelope | AKE90-8 0.4994 envelope; AK10-9 0.7080 speed |
| Pitch, direct | AKE90-8 0.5966 speed; AK10-9 0.7135 envelope | | |
| Pitch, stage | RI115-PH KV40, connector and welded, 0.5193 thermal; AK10-9 0.5442 speed | | |
| Roll, Bowden | AKE90-8 0.2972 speed; AK10-9 0.4866 envelope | AKE90-8 0.3138 speed; AK10-9 0.5419 envelope | AKE90-8 0.3309 envelope; AK80-64 0.5955 speed; AK10-9 0.6034 envelope |
| Yaw, Bowden | AKE90-8 0.2926 speed; AK10-9 0.3746 envelope | AKE90-8 0.2926 speed; AK10-9 0.3971 speed | AKE90-8 0.3140 speed; AK10-9 0.4429 speed |
| Yaw, direct | AK10-9 and AKA10-9 0.4174 envelope | | |
| Yaw, stage | RI115-PH KV40 0.2834 thermal; AK10-9 0.3741 envelope | | |

Pass counts:

| Axis | Bowden, r_cap 29.33: μ 0 / 0.10 / 0.20 | Direct | Stage |
|---|---|---|---|
| Pitch | 14 / 10 / 5 of 44 | 4 of 41 | 14 of 41 |
| Roll | 11 / 10 / 9 of 45 | | |
| Yaw | 18 / 18 / 16 of 44 | 9 of 41 | 21 of 41 |

Every table at r_cap 8 mm passes none. The cable's bend bound is 12.5 mm at μ 0.10 and 15 mm at μ 0.20.

Prices (USD, CubeMars product page, read 2026-12-03):
- AKE90-8: 483.90
- AK10-9 V2 and V3: 698.90 each
- AKA10-9: 798.90
- RI115-PH KV40, connector and welded: 199.90 each
- AK80-9 V3: 479.90
- AK80-64: 889.90
- AKH70-16: 598.90
- AKH70-48: 698.90
- AK60-39 V3: 448.90

Where checked, RobotShop US lists them 13 to 37 % higher; each entry's note gives that figure. On four product pages a driver-board YES/NO selector shows one price without saying which option it is; those notes say so.

The RI115 stage price covers the frameless kit only. The stage's gear, bearings and housing are not in the catalog and are not priced.

## Result 3: the yaw brake (T7)

The rule, from `inputs/yaw_concepts.yaml#/brake` (the brief's numbers, no new allowance):
- **Hold:** the brake must hold 1.25 × the static hold / N at the motor shaft, with no efficiency credit.
- **Fit:** the brake's OD must be at most the box D, and its length at most the concept's unused length.
- **Speed:** the motor speed at each basis row against the brake's maximum is reported beside the two checks, not judged.

The three brakes:

| Brake | Hold (N·m) | Release | OD × L (mm) | Mass | J (g·cm²) | Max rpm | Price |
|---|---|---|---|---|---|---|---|
| Kendrion Servo Slim Line 04 (spring-applied) | 0.30 | 24 V, 7.1 W | 38 × 17 | 120 g | 5 | 8000 | not published |
| Ogura MCNB-3T (spring-applied) | 0.32 | 12 V, 3.3 W | 35 × 20.5 | 100 g | 2 | 6000 | not published |
| SG Transmission Type 56-03 (permanent magnet) | 0.15 | 24 V, 5.1 W | 35 × 19.3 | 250 g | not published | 8000 | not published |

Eleven concepts pass under S-H; the brake block pairs each with each brake:
- **K032100 + GP 32 HP 51:1 in Ø32:** 2.1 mm unused. No brake fits.
- **RI30 pair + GP 32 HP 51:1, Ø38 to Ø44:** 7.7 to 12.7 mm unused. No brake fits. The shortest is 17 mm.
- **RI30 + GP 42 C 53:1, Ø42 and Ø44:** 9.7 and 8.7 mm unused. No brake fits.
- **RI30 + GP 32 HP 51:1, Ø38, Ø40, Ø42 and Ø44:** 28.7, 27.7, 24.7 and 23.7 mm unused. All three brakes fit in every box. The Kendrion and the SG also turn. The Ogura is at u 1.078 on the unloaded row: the motor turns at 1.078 × 6000 = 6468 rpm. That is the yaw joint's own D1 peak speed (7.17 rad/s on the loaded row, scaled to the unloaded) × 51, against the Ogura's 6000 rpm.

The RI30 + GP 32 HP 51:1 with each brake (the same in every box but for the unused length):

| | Length | Mass | Price | Unused, Ø38 / Ø44 | Elbow room left | Reflected J / arm max | Speed u, loaded / unloaded |
|---|---|---|---|---|---|---|---|
| No brake (memo 85) | 77.0 mm | 253 g | $409.25 | 28.7 / 23.7 mm | 0.204 L | | |
| + Kendrion | 94.0 mm | 373 g | $409.25 + brake | 11.7 / 6.7 mm | 0.174 L (best cylinder Ø42 × 36) | 0.0187 | 0.44 / 0.81 |
| + Ogura | 97.5 mm | 353 g | $409.25 + brake | 8.2 / 3.2 mm | 0.144 L (Ø36 × 37) | 0.0135 | 0.58 / **1.078** |
| + SG | 96.3 mm | 503 g | $409.25 + brake | 9.4 / 4.4 mm | 0.144 L (Ø36 × 37) | not computable (J unpublished) | 0.44 / 0.81 |

**Finding: no brake fits the pair concepts, the GP 42 C or the K032100.** If you want a fallback for the K032100, the brake must go elsewhere: on the output side, or outside the box.

**RI30 windings.** CubeMars's RI30 page and RI-series pages, read 2026-12-03, list only KV260. Nothing was entered or screened. A test (`test_t7_the_ri30_has_one_winding_in_the_catalog`) fails if a second RI30 entry is added, so the 24 V screen falls due then.

## Gates

| Gate | Result | Numbers |
|---|---|---|
| G-B1 | pass | The committed 180/331.8 column, and a recomputed 180/540 column, reproduce memo 84's scratch table to its 4 printed decimals, entry by entry: 7 rows, 12 entries (T4). After T5, the frameless rows are compared on a build with memo 84's rule and still reproduce. |
| G-B2 | pass | Synthetic gearless and geared entries behave as the rule says. The pooled RMS matches its closed form to 1e-9. Mutating the rule moves exactly the frameless rows of all 22 basis tables and both information screens. The categories read are exactly the frameless kits. |
| G-B3 | pass | Unread edits leave the hash. The rule, the categories, the information rows, a trial's duration and a price (T6) move it. Two builds are byte-identical to the committed file (test_shoulder_packaging G6 and the GA6 test). |
| T7 | pass | Hold: 1.25 × static / N, not divided by η. Fit: at the boundary, and fails at 0.1 mm over. Mass, price and reflected inertia add the brake's. The committed block equals its parts for every S-H concept × brake. A read brake value moves the hash and a note does not. |

## Findings

1. **The suite is about 2.4 × CLAUDE.md's figure.** 1954 s at T5, 2105 s at T4 and 1946 s at T7, against "about 14 minutes". About 17 minutes of it is G6's byte-identical rebuild of `packaging.json`. Since T4 the build itself takes 16.6 to 17.5 min, against memo 84's 4 min: more candidates pass at the lower basis, and each passing one adds chest placements to search. The test economy brief (Checkpoint C, cheaper heavy tests) is where this belongs; I changed nothing. I did not update CLAUDE.md's timing figure. A CLAUDE.md edit changes the tree key, so `fy state` would rerun the 35-minute suite. The test economy brief's T0 table measures it anyway.
2. **Only one pair is placed together.** The placement loop places roll first and pitch against it, so lighter roll units have no joint placement (Result 1).
3. **Yaw from the chest closed** once pitch was placed (Result 1).
4. **No brake fits 7 of the 11 S-H concepts** (Result 3).
5. **No brake price is published.** Kendrion, Ogura and SG all quote on request. Every price in the brake block is the concept's price with the brake named missing.
6. **Two entries in the chest-pair results have no price.** They are the AKE80-8 and the AK80-8, which are not in any option's top three, so T6 did not price them.

## Tolerances I chose

None. The brake rule is the brief's: 1.25 from `factors/thermal`, no η, no allowance on fit. The fit boundary in the code compares `length ≤ unused + 1e-9 mm` (float equality, not a tolerance on the result).

## My mistakes

- **A heredoc.** In the previous session I wrote the G-B1 test additions with a shell heredoc, against rule 1. They landed intact (the T4 commit's tests pass), but the rule exists because heredocs have been dropped silently. Every later edit used the editor tool.
- **The T6 hash test.** My draft expected a note in `price_usd` to leave the hash. `yaw_concepts.py`, committed in Group A, already hashes the whole cited price, and the packaging script reads it the same way. I changed the test to match the precedent before committing. A note edit now forces a rebuild, which is harmless.
- **The price script.** `add_prices.py` assumed every entry ended in `extra: {}`. The AKA10-9 has a filled `extra`, so the script stopped there with an assertion after pricing three entries. I finished the other eight with the same blocks, inserted before `extra:`. Nothing was written twice.
- **The test runs (on Joe's instruction).** T6's commit ran its own tests, the catalog and yaw tests, and `--quick`, not the full suite. T7's one full suite covered both: 3168 passed, 2 failed, 29 skipped, 1 xfailed in 1946.11 s. CLAUDE.md rule 1 as committed would have run it twice.
- **I ran that suite with T7's new files untracked.** That caused both failures, in `tests/test_ui_schemas.py`: the app lists the tracked schema files, while the test globs `docs/schemas/`. With the files staged, the same file passed (6 in 29.54 s), and so did `--quick` (1428 passed in 240.86 s) and `--ui` (399 passed in 105.86 s). The full suite was not rerun on the committed tree. Next time I stage the new files before the run.
- **Earlier in Group B:**
  - a rounding slip in a scratch comparison (0.7198 against 0.7199), fixed by computing the Bowden row the way the script does;
  - the Ogura entry's inertia unit was converted wrongly in my first draft of the entry and corrected before T7's commit.

## Questions for Joe

1. Carry AKE90-8 (roll) + AK10-9 V3 (pitch) into CAD, given pitch's 0.917 mm margin? Recommended: yes, with the CAD fit as the check.
2. Run one placement with the AK60-39 V3 as roll, for the 3.38 kg pair? Recommended: yes.
3. Take the Kendrion 04 as the yaw brake, and ask Kendrion for a price? Recommended: yes.
4. The suite's time: accept 33 to 35 min until the test economy brief lands, or skip G6's rebuild in per-commit runs now? Recommended: wait for the brief; it already plans for this.
