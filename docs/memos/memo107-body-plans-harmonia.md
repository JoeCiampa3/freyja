STATE: base 99b27e7c7473 | brief architecture sha256:3b7929affb81, ariadne sha256:80f142218342 | snapshot sha256:933100a9c2a0 | tests 3647/3737 | dirty yes (cloud, 3 workers; dirty: this memo)

# Memo 107: Harmonia, the body plan system (body plans brief 1)

## Decision summary

- **What it means for Freyja.** The repo can now hold several alternatives for each part of the trunk at once, combine them into whole arrangements ("body plans") and check every arrangement in one go, instead of fitting one part into an empty segment. The first check is bookkeeping: does each segment's hardware add up to more than the room inside its shell? The trunk seed (your tenant list) gives 12 body plans.
  - **One plan is clear:** spine modules all in the chest, battery in the belly, Thor on a compact carrier. Chest 73.9 % full, belly 59.8 %, pelvis 65.7 %.
  - **It is clear by a hair:** 0.17 l (about half a soda can) under the 75 % line in the chest. An 11 % bigger chest frame estimate would tip it to tight.
  - **Today's arrangement** (battery in the chest) is tight at 84.9 %, 8 ml from parked.
  - **All three spine modules in the pelvis is dead** in every combination: the pelvis is 117.6 % full.
  - The app has a new **Harmonia** tab that shows all of this with fill bars and clickable plans.
- **Numbers that matter**, each beside its reference:
  - body plans **12: 1 clear, 5 tight, 6 over, 0 blocked** (brief's gate G2: the same).
  - leader's chest fill **73.854 %** (brief's hand-computed table: 73.854; every fill the table gives matches to 0.001 %, gate G3).
  - leader's belly mass **4.90 kg** against the sheet's **2.665 kg** (the battery moves 3.3 kg down). Moving the battery from chest to belly lowers the whole-body centre of mass by **11.1 mm** (plan 6 to plan 1).
  - estimates make up **67 %** of the chest's counted volume and **100 %** of the belly's, so the ranking is only as good as the tenant list.
  - new tests: **107** in 5 files, all green, 4.3 s together. Editing a fit-out reruns them in seconds, but also reruns 15 existing app test files that read every Markdown file in the repo, including the board (finding 9).
- **Decisions for you:**
  1. Keep the names: `bodyplan/`, `fy bodyplan`, ids `fo.` `sp.` `sys.` `bp.`, and "Harmonia" as the tab and system name (recommended: they are unused elsewhere and read plainly).
  2. Add a roadmap node `rm.v1-ariadne-body-plans` under the Ariadne sector, beside the body envelope, and make the torso structure node wait on it (recommended).
  3. Replace these estimates first, biggest effect on the ranking first: the chest frame (1.5 l), the pelvis torque box (0.8 l), the hip cable stages (0.6 l), the battery pack (1.6 l), the neck units' class, the breast padding (0.8 l). Detail in finding 5.
  4. Accept that editing the board reruns about 15 fast app test files (about a minute), as any memo commit already does (recommended; finding 9).
- **What would change this:** a better chest frame or battery estimate (either one can flip the leader to tight); level 1 placement (the next brief) finding that a clear plan's parts do not physically fit together; or counting the hip unit in the thigh and the shoulder yaw in the upper arm once those segments get fit-outs (today they are not counted at all).

## Findings

1. **G2 and G3 pass exactly.** The seed gives 12 body plans, 1 clear, 5 tight, 6 over, 0 blocked, and every thorax, abdomen and pelvis fill in the brief's appendix matches the build to 0.001 % (tolerance 0.01 percentage points, the brief's). The masses for rows 1 and 6 match (thorax 14.86 / 18.16 kg, abdomen 4.90 / 1.60, pelvis 6.45 / 6.45). The ledgers are the ones the appendix used (thorax 14.4257 l / 17.095 kg, abdomen 4.0163 / 2.665, pelvis 5.1156 / 9.49; inputs `6d12bde747a3`). The Fable referee recomputed rows 1 and 7 by its own arithmetic and the leader's centre-of-mass shift from the model, and got the same numbers.
2. **The leader is clear by 0.165 l.** The chest's clear line (75 % of 14.4257 l) is 10.819 l; the leader puts 10.654 l there. The chest frame allowance (1.5 l, estimate) alone moves the chest fill 10.4 percentage points per litre-and-a-half; at +50 % it flips 6 of the 12 plans' bands. Treat "clear" as "the only plan not already over a line", not as room to spare.
3. **What decides the ranking** (the board's section 4): the battery in the belly reaches clear, in the chest at best tight (79.96 %); the carrier-board Thor reaches clear, the dev kit at best tight (79.03 %); spine all-chest reaches clear, two-chest-one-pelvis at best tight (pelvis 79.7 %), all-pelvis only over (117.6 %).
4. **The mass and centre-of-mass numbers mean less than they look.** Every plan's pelvis is 3.04 kg under its sheet mass because the tenant list is thinner there than the sheet (the pelvis sheet 9.49 kg includes structure and skin the list does not yet hold). So the absolute shift (leader: 1.48 mm forward, 7.54 mm down) is mostly that. Compare plans with each other: battery chest to belly is -11.1 mm in height. The board and the tab now say this in words (the referee flagged the first wording as misleading).
5. **Which estimates move the ranking most** (question 3). For each estimate tenant: the fill it adds to its segment, and how many of the 12 plans change band if it is 50 % smaller or larger.

   | Tenant | Segment | Fill it adds | Plans whose band flips at ±50 % |
   |---|---|---|---|
   | Thorax frame (allowance, 1.5 l) | chest | 10.4 pp | 6 |
   | Two-ring torque box (allowance, 0.8 l) | pelvis | 15.6 pp | 5 |
   | Hip cable stages (record 0010, 0.6 l) | pelvis | 11.7 pp | 5 |
   | Thor dev kit (size known, counted as estimate because its mass is) | chest | 14.4 pp | 4 |
   | Battery pack in the chest (1.6 l) | chest | 11.1 pp | 4 |
   | Neck units, AK60-6 class (0.99 l) | chest | 6.9 pp | 3 |
   | Breast padding (0.8 l) | chest | 5.5 pp | 3 |
   | Chest and back fall zones, shoulder fall sweep (0.6 l each) | chest | 4.2 pp each | 3 each |
   | Battery pack in the belly (1.6 l) | belly | 39.8 pp | 1 |

   The belly's numbers are large because its usable volume is small (4.0 l), but only one plan changes band, because the belly is never the worst segment in a plan that is not over for another reason.
6. **Open ports.** The shoulder split hosts nothing listed in the upper arm, the neck split nothing in the head and neck, and the hip split's second AKE90-8 sits in the thigh. None of those segments has a fit-out, so none of that is counted. The ranking section of the board and the tab now say so above the table, because a split that moves hardware out of the trunk would otherwise always look roomier (the referee showed this on the fixture).
7. **What the single-part screen cannot catch.** It compares each part's three sizes, sorted, with the segment's widest bounding box, sorted. It passes a part that fits the box but not the body's shape (the box is the widest left-right by the widest front-back over all stations, so a part long in the narrow neck end of the chest passes), a part that fits only in an orientation the segment's taper forbids, and any two parts that fit alone but not together. None of the seed's parts comes near its box (largest: the dev kit 243 x 112 x 57 mm in a 376 x 330 x 190 mm chest box). Real fit is level 1 (the next brief).
8. **The Harmonia tab** (your addition at dispatch, so it is in this PR even though the brief lists an app tab as out of scope): `#/harmonia` shows what the system is in five plain lines, the counts, every plan ranked with a fill bar per segment drawn against the 75 % and 85 % lines, the leading plan's segment tables, what decides the ranking, the fit-outs and the open ports; clicking a plan, fit-out or split opens its page. It reads the committed `level0.json`, says when it is stale (any input changed since the build), and builds nothing. Rendered in headless Chromium with no console errors.
9. **G5: a board edit reruns the app's tests.** The brief wants an edited fit-out to rerun only the new files. It reruns the two Harmonia files that read the seed plus 15 app test files (`test_ui_home`, `_search`, `_repo`, `_files` and 11 more), because the app indexes every tracked Markdown file and the board is one. Each of those is fast (under 26 s; the 15 together add about a minute on 3 workers), and the same thing already happens for any memo commit. Fixing it means changing `tools/ui`'s test economy or not writing the board as Markdown, both outside this brief; I recommend leaving it and saying so here. Decision 4.

## How it works (for reference)

- Authored files under `bodyplan/`: `policy.yaml` (your numbers: 75 %, 85 %, shell t5, 5 mm clearance, 200,000 plans at most), `allowances.yaml` (per segment, what every plan carries), one split set per subject in `splits/` (six: spine modules, battery, compute, shoulder, neck, hip) and one file per fit-out in `fitouts/` (three, one per trunk segment). All `proposed`.
- `fy bodyplan validate | build | show <id>`. `build` writes `bodyplan/derived/level0.json` (every plan with its numbers) and `bodyplan/STATUS.md` (the board) in 0.36 s.
- Library `tools/bodyplan/` (load, validate, level0, com, render, cli). It reads only `bodyplan/`, the thread records, the envelope ledgers and section tables, and the model through `checks/checklib.py`; mujoco only in `com.py`. Nothing from `tools/envelope`, no `.npz` (a test checks this on the code).
- `CONVENTIONS.md`: section 2 rows (`bodyplan/`, `tools/bodyplan/`, the Harmonia tab in `tools/ui/`), a kinds-table row, section 3 ids (`sys.`, `sp.`, `fo.`, `bp.`), a "Body plan terms" paragraph. `CLAUDE.md`: one `fy bodyplan` command line, and the current architecture brief line now names this brief.

## Gates

- **G1** pass: `fy bodyplan validate` passes on the seed; 39 validation tests, almost all breaking one fixture and finding the file and the key.
- **G2** pass (finding 1). **G3** pass (finding 1).
- **G4** pass here: two builds in a row write identical bytes (`cmp`). Not run on Windows (cloud only); the currency test compares `level0.json` within the repo's float noise, so the PC can confirm it with `python tools/fy test`. `STATUS.md` is compared byte for byte (see choices, 3).
- **G5** partly met (finding 9). Wall time of each new file in `fy test` (cloud, 3 workers): `test_bodyplan_validate.py` 1.1 s, `_level0` 0.9 s, `_board` 0.9 s, `_seed` 0.7 s, `test_ui_harmonia.py` 0.7 s. When the two commits landed, `fy test` reran 52 of 207 files in 236 s: 5 new files (no record), 13 files that already fail on main (a failed file always reruns), 6 the tracer cannot follow in this container (Chrome, `fc-list`, `sh`, `python -I`), 11 whose `git ls-files` output changed (new tracked files), 3 that read `tools/fy/cli.py`, 2 `CONVENTIONS.md` / `CLAUDE.md`, and the rest git state that moved with the new commits (HEAD, log, config). None of them is slower than before. Editing one fit-out and rebuilding the board reran 34 files in 202 s: `test_bodyplan_seed.py` and `test_ui_harmonia.py`, the same 13 reds and 4 untraceable files, `test_state.py` (it reads `git diff`), and **15 app test files** that index every tracked Markdown file and so read `bodyplan/STATUS.md`. The three fixture-based Harmonia files did not rerun.

- **The rest of the suite:** `fy test` on the committed tree ends with 17 failed tests in 12 files, each of which also fails on a clean checkout of main in this container (stale stamps waiting on you, `shoulder_packaging`'s known r_c red, `yaw_room` G-A2, and app tests that behave differently in the cloud; the PC's count on main is 15). No new red.

## Choices I made (the brief left them open or was ambiguous)

1. **Tenant ids are unique within their list, not their file.** The brief says "unique within its file", but its own seed reuses `spine-module` in three splits of one file. I read it as the list (one segment's allowances, one fit-out's tenants, what one split hosts in one segment). A finding under rule 4 in form; I followed the seed because the other reading makes the brief's seed invalid.
2. **Bands compare the fill as written (0.001 %).** A raw 75.0004 % is clear. This keeps the band the same on both platforms; the brief's rounding rule makes it the natural reading of "a fill exactly on a line".
3. **The currency test compares the board text exactly**, the JSON within float noise. The board prints rounded numbers, so a difference needs a last-digit rounding flip; if the PC ever shows one, the fix is to compare the board through the JSON.
4. **`inside_fraction` also scales a `volume_l` tenant** (the tenant definition says the share counts for volume and mass). No seed tenant has both.
5. **Limb ledgers have medial/lateral columns**, not left/right; the screen box uses `hw_med + hw_lat` there. No limb is in scope yet.
6. **Segment to ledger uses the record id**, not the model body: `seg.head_neck` is `head_neck.yaml` though its body is `head_and_neck`.
7. **A build with a validation problem still writes both files**, with no plans and the problems listed, and exits 1, so the board never silently shows old plans for new inputs.
8. **The model's input hash is the model file's sha256** (not values read through mujoco), so the app can tell a stale board without mujoco.

## My mistakes

- I wrote all five tasks before the first commit (the 60-minute baseline test run had to finish first), so T1 to T5 are one commit, not five. `CLAUDE.md` rule 10 forbids rebuilding per-task commits after the fact. The app tab is a second commit because its files are separate.
- For T2 I wrote the tests first but first ran them after the implementation existed, so I did not see them fail. T1 and T3 I did watch fail (import error, then 14 failures).
- My first version had five crash paths on malformed inputs (hosts not a mapping, an empty scope, a date in a record, a zero or missing usable volume, an empty section table) and counted past `max_plans` by enumeration. The Fable referee found them; all fixed, each with a test.

## Questions for Joe

The three decisions in the summary. Nothing else needs you before brief 2 (level 1 placement).

## Process

Built in the cloud on Opus (Hephaestus); one independent referee pass on Fable (read-only, 3.7 min) whose findings are folded in above. No Opus subagents: the work was small enough that hand-overs would have cost more than they saved.
