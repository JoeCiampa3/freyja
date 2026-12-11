STATE: base 4128395400b2 | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:933100a9c2a0 | tests not run | dirty yes (cloud; dirty: this memo and the roadmap files `fy state` regenerates)

**Tests, stated plainly.** `fy test` on this branch did not finish: the cloud container restarted twice during the full 211-file rerun
(the zones base invalidated every record), and `fy test` writes its records only at the end, so `fy state` was run with `--no-run`. What
did run on the final tree, untraced: every body plan file, `test_ui_harmonia.py` and the conventions tests, 151 passed; every other
`tests/test_ui_*.py` file (the app imports `harmoniaview`), 301 passed and 8 failed, the same 8 that fail on main in the cloud (ui_graph 3,
ui_impact 2, ui_library 1, ui_why 2). The cloud baseline on main c0f019e: 3658 passed, 17 failed (known cloud reds, 12 files). A full
`fy test` on Joe's PC before merging is the check still owed.

# Memo 110: Harmonia on every segment

Thread "Expand Harmonia to every segment" (Joe, 2026-12-10). No brief file: the dispatch note is the scope. Joe asked for the full picture
before any placement is committed ("expand harmonia to include every segment, so we can see the consequences of committing to roll in the
shoulder"). Nothing here accepts, retires or prefers a fit-out or split. Planned with a Fable read of the code (its plan is summarised in
"How it was built"), coded by Opus.

## Decision summary

- **What it means for Freyja.** Harmonia now scores all ten segments, not just the trunk: 10 fit-outs, 18 splits in 9 joints and
  systems, 288 body plans. The arms and legs are roomy by volume, so the chest still decides everything. The new board has a "what each
  choice costs" table: for every joint, what each option adds to each segment it touches, whatever else is chosen.
- **The shoulder is the answer to your question.** The shoulder that the research actually found (memo 86: pitch AK10-9 and roll AKE90-8
  in the chest, both by Bowden; yaw in the arm) costs the chest **21.3 points** of fill. The placeholder Harmonia used until now (adr-0025's
  "AK80-9 class") cost **13.4**. With the real shoulder the best chest is **83.6 %** full, tight, **1.4 points** under the 85 % parked
  line. Today's leader (75.7 %) only looked that good because the placeholder was small.
- **Inside or outside the cage** (with memo 109's zones): with the real shoulder, the units that have no zone yet (pitch and roll pairs
  and the three neck units, 3.46 l) do not fit in either zone alone: all inside the cage would fill it to **104 %**, all outside to
  **112 %**. They fit only if they are divided between the two (room left: 3.17 l inside, 2.81 l outside).
- **Yaw in the chest too** (memo 75's Y3) adds another 6.2 points: **89.7 %**, parked. It also fails the clavicle corridor, so it is the
  weakest shoulder option on both counts.
- **The arms and legs, one side each:** upper arm 25 to 74 % (the placeholder puts half a 98 mm motor in an 81 mm wide arm), forearm 5 %,
  hand 8 %, thigh 34 to 36 %, shank 36 to 42 % (ankle 3 or 4 kits), foot 3 %, head 2 %. Low numbers mostly mean "not described yet": no
  limb has a structure allowance, the head has no hardware, and the wrist and hand have no drive.
- **Mass:** what is described weighs **47.5 kg** against the sheet's **64.9 kg** (−17.4 kg). The gap is the undescribed limb structure,
  flesh and head contents, not a saving.
- **Decisions for you** (my recommendation first):
  1. Keep the shoulder question open, but use the zone numbers above as its frame: something must go inside the cage and something
     outside, and the choice is which (neck inside and roll outside, as memo 108 suggested, is one way; level 1 placement decides it).
     No research result keeps roll out of the chest, and I did not invent one.
  2. Replace the limb placeholders first: a structure allowance per limb segment and the head's contents. Until then the limbs' "clear"
     means little.
  3. Accept the smaller board file (one line per plan; 183 KB instead of about 1.2 MB). Recommended.
  4. Talk about the ranked table with the app's presentation: 72 tight rows, most differing only in limb choices that change no band.
- **What would change this:** a bigger chest frame or fall-sweep estimate (either pushes the real shoulder over 85 %); a thinner rib
  cover (memo 109) moving room into the cage; level 1 placement (it already knows the spine "thorax pair + pelvis one" option starves the hip by 5.3 mm, which
  level 0 cannot see).

## Findings

1. **Gates.** `fy bodyplan validate` passes with 0 problems and no open ports. 288 plans = 12 trunk plans x 3 shoulder x 2 hip x 2 knee x
   2 ankle (neck and elbow have one split each), as counted by hand: G2 in `tests/test_bodyplan_seed.py`. The brief 1 appendix still holds
   to 0.01 points for every plan that keeps the brief's shoulder split (thorax, abdomen and pelvis fills and the two mass rows): the two hip
   splits put the same parts in the pelvis and no new split touches the trunk otherwise. Hand sums (independent of `level0.py`, in the same
   test file) match for the upper arm under each shoulder split, the chest difference between the memo 86 and adr-0025 splits, and the
   shank under each ankle split.

2. **What each shoulder option puts where** (board, "What each choice costs", shoulder):

   | Split | Chest adds | Best chest (spine all in chest, battery in belly, carrier Thor) | Upper arm, one side |
   |---|---|---|---|
   | pitch-roll-thorax (adr-0025 placeholder, AK80-9 class) | 1.93 l, +13.4 pts | 75.657 %, tight | 73.7 % |
   | chest-bowden (memo 86) | 3.07 l, +21.3 pts | 83.566 %, tight | 47.1 % |
   | chest-bowden-yaw-chest (memo 75 Y3) | 3.96 l, +27.5 pts | 89.726 %, over | 24.6 % |

   With chest-bowden the board's best plan is rank 9 at 79.7 % (pelvis), using the "thorax pair + pelvis one" spine split. Record 0010
   (PR 103) says that spine split leaves hip unit 1 5.3 mm short. Level 0 counts litres and cannot see it; read 83.6 % as the honest best
   for the real shoulder until level 1 exists.

3. **The adr-0025 split was half-described.** Its pitch unit sits at the joint, counted half in the chest (`inside_fraction` 0.5). With the
   upper arm out of scope the other half was simply not counted. Memo 110 lists that half and the yaw unit in the upper arm. The 98 mm
   unit is wider than the upper arm's 81 mm inner box, but the single-part screen skips straddling parts, so nothing flags it (finding 7).

4. **Legs.** Hip: the two hip splits differ only in the rotation unit in the thigh (AK10-9 V3 or an AKE90-8 can, record 0010 D3): thigh
   35.4 or 34.0 %. Knee: record 0014's RI85-PH screw drive adds 10.9 points to the thigh, its AKE90-8 fallback 11.3. Ankle: four RO60 kits
   put the shank at 42.3 %, three at 36.0 %. The leading plan takes three kits and the AKE90-8 hip rotation only because the tie-break is
   mean fill; level 0 knows nothing about load, and three kits fail basis A (1.05, memo 105).

5. **Mass.** Leader: 47.5 kg described against 64.9 kg on the sheet. By segment (one side for limbs): head 0.98 / 4.36, thigh 5.54 / 9.49,
   shank 2.54 / 2.93, upper arm 1.34 / 1.43, forearm 0.27 / 0.85, hand 0.17 / 0.33, foot 0.23 / 0.65. Centre-of-mass shift reported as
   0.83 mm forward, 7.54 mm up; it means little while 17 kg is undescribed.

6. **New allowances, all first guesses.** Shell and skin mass for each new segment is the ledger's 5 mm wall (skin volume less the t5
   inner volume) at 1.07 kg/l, the trunk's own guess (2.5 kg over 2.331 l of wall). Harness 0.01 to 0.05 l per segment. The knee fall zone
   in the thigh: 0.40 kg (adr-0037's 40 kN element claim) and 0.1 l (a guess). No structure allowance anywhere outside the chest.

7. **What level 0 cannot catch in a limb.** The single-part screen compares a part with the limb's widest width and widest depth, which
   may sit at different stations; it ignores taper (the shank narrows to about 39 mm of free circle near the ankle), stacks of parts, round
   sections, joint sweep at the ends, and every straddling part. A 75 % fill is a weaker promise in a thin tapered tube than in the chest.
   The inner boxes, less the shell: upper arm 294 x 81 x 75 mm, forearm 260 x 58 x 56, hand 174 x 52 x 27, thigh 399 x 196 x
   164, shank 408 x 97 x 89, foot 210 x 65 x 54 (its ledger length is the 65 mm height), head and neck 266 x 189 x 150.

8. **Not described, so missing from the picture:** the wrist and finger drives (no research; no wrist split), the elbow drive (only a
   reservation: the 44 x 71 mm room memo 82 leaves it, at the yaw unit's 3.5 kg/l), the head's contents, the passive toe and inversion
   hinges, limb structure. The toe has no segment record, so `jnt.toe` cannot be a subject.

## What changed

- `bodyplan/`: 7 new fit-outs (`fo.<segment>.bare-a`, no tenants of their own), allowances for the 7 segments, three new split sets
  (`jnt.elbow`, `jnt.knee`, `jnt.ankle`), two new shoulder splits and one new hip split. Two edits to existing splits, both outside the
  trunk: the adr-0025 shoulder split gains its upper-arm half (finding 3) and the record 0010 hip split gains its rotation unit in the
  thigh. The thorax and pelvis fit-outs list the new splits under `supports`. Every new item is `proposed`; every mass split between the
  tenants of one drive is mine, the totals are the records'.
- `tools/bodyplan/level0.py`: `reach[subject][split].segments` (what the split adds to each segment it involves and the fill range there),
  `segments[seg]` fill range, bands seen and distinct contents; the file is `bodyplan-level0/2`: each segment's distinct contents stored
  once under `local`, each plan one line that picks them (`compact`, `expand`, `read`). `CONVENTIONS.md` section 2 row updated (rule 7).
- `tools/bodyplan/render.py`: two new board sections before the ranked table, "Segments at a glance" and "What each choice costs"; `show`
  reads the compact file.
- `tools/ui/harmoniaview.py` expands the file, so the Harmonia tab works unchanged. It does not show the two new tables yet: that waits for
  the presentation talk (Joe, 2026-12-10). Checked in a browser: the tab loads all 288 plans with no console error, but ten fill bars
  per row run off a 1400 px window, so the ranked table needs that talk.
- Tests: `tests/test_bodyplan_wholebody.py` (14: 13 on a synthetic fixture with a limb pair, `add_limbs` in `tests/bodyplan_fixture.py`, and one round trip of the real seed with its zones); seed
  gates restated in `tests/test_bodyplan_seed.py`; the board section order in `tests/test_bodyplan_board.py`; the plan count in
  `tests/test_ui_harmonia.py`.

## How it was built

A Fable planning pass read brief 1, memo 107 and the code and proposed: keep brief 1's band and rank rules untouched; store each
segment's contents once because a segment's numbers depend only on its fit-out and the splits that involve it; add the two rank-free views
so a segment that is full everywhere does not hide the rest. I followed that, kept one PR instead of its suggested two, and left the
tie-break question (second-worst segment instead of mean fill) to you rather than change ranking now.

This branch is stacked on the cage-zones branch (memo 109, fcb599d), which also edits `tools/bodyplan`; that PR merges first. The merge
of the two: the zones code computes inside `_score`'s per-segment loop, so each segment's zones travel in its stored contents unchanged;
the plan-level `worst_zone` stays on the plan row (a test on the real seed checks the file round-trips with it). The new shoulder splits'
fall sweeps carry `zone: outside-cage` as the brief's split does; the AK10-9 and AKE90-8 units by Bowden carry no zone, like the brief's
roll unit, because where they sit in the chest is the open question.

## Mistakes

- A shell heredoc that rewrote `render.py` failed half-way and emptied the file; restored from git and redone with the editor tool, as
  CLAUDE.md rule 1 says to.

## Questions for Joe

0. Run `python tools/fy test` on the PC before merging (the cloud run was cut off twice; see the top).

1. Shoulder: keep it open, framed by the zone numbers (something goes inside the cage and something outside; level 1 decides which). Recommended.
2. Which placeholder to replace first: limb structure (recommended), the head's contents, or the elbow drive?
3. The compact board file (recommended yes).
4. Ranked table and tie-break: discuss with the app presentation.
