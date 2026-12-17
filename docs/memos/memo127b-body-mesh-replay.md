# Memo 127b: a stride to play (body mesh brief 1, Part B, Checkpoint B)

STATE: base 5157ffc9ff20 | brief architecture sha256:0253aa703783, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4190/4215 | dirty yes (this memo)

## Decision summary

- **The spine model does not interfere with Part B. Part B is done.**
  - The spine branch (`claude/spine-model`, memo 130) is built on Part A: it merged `claude/body-mesh` at memo 127. Part B changes nothing the spine work reads: not `skin.py`, the skin file, the bone map, the weights or the model.
  - A test merge (`git merge-tree`) of this branch against `claude/spine-model` gives **one conflict**, in `CONVENTIONS.md`'s `tools/ui/` row. Both branches add a clause to that one line, so whoever merges second keeps both clauses. Every other shared file merges cleanly: `tools/fy/cli.py`, `tests/test_workbench.py`, and `tools/ui/server.py`, after I dropped a comment-only change to it.
- **What you get:**
  - `fy gait replay walk_treadmill --speed 1.4` writes a 3-stride walk in 2.0 s.
  - The sim pane lists it under "Gait replays", marked "gait replay: kinematics only, no contact forces", and plays it round and round.
  - The Mesh view walks; the four frames are below.
- **The stride:** AB16's stride 18, 0.922 s. Its sagittal angles are the closest of 469 strides at 1.4 m/s to the speed's mean: 2.02° RMS.
- **G-B1:** the replay matches the pipeline's cycle within 1e-9 (the brief's tolerance), on a synthetic dataset.
- **The root:** it walks on at exactly 1.400 m/s. Mid-stance, the stance foot moves 0.09 m/s RMS, so the added walking speed has the right sign and size.
- **The feet float:** through stance the right sole is 36 to 53 mm above the floor (mesh), and the foot box's lowest corner 27 to 40 mm.
  - This is the gait pipeline's own known float: the record reports a stance float of 51.9 mm and a slip of 0.34 m/s RMS (`GAIT-1p4.md`).
  - The replay shows exactly the motion the loads were computed on, so it does not hide the float.
- **Decisions for you:**
  1. G-B4 by eye: does the 1.4 m/s stride walk naturally? Recommended: yes, with the float noted.
  2. Commit T6 as shown (this brief's Pair tag)? Recommended: yes.
  3. The float: leave it, or add a display-only offset that sets the sole on the floor? Recommended: leave it. An offset would make the replay differ from the kinematics the loads use, and the float is a gait-pipeline matter (root rule, leg scaling), not a display one.
  4. Merge order: merge `claude/body-mesh` first, then `claude/spine-model`, keeping both clauses of the `tools/ui/` row. Recommended: that order. The spine branch already contains Part A, so the reverse order also works, with the same one-line conflict.
- **Still open from memo 127:** your audit of the 42 mm shoulder mismatch.
- **What would change this:** a gait-pipeline fix to the stance float would change the replay with no change to Part B's code, since the replay calls the pipeline's own cycle.
- **Joe's answers (2026-12-17, at the checkpoint, before this memo was committed):**
  1. G-B4 passes: "visually yes". With the spine and the other joints rigid it looks strange, but the leg joints themselves are very believable.
  2. T6 is committed as shown (5157ffc).
  3. The float stays as the gait pipeline's. Joe hands it, with memo 127's shoulder mismatch, to the Claude coordinator as findings to log in project memory.
  4. Merge order: `claude/body-mesh` first, then `claude/spine-model`, keeping both clauses of the `tools/ui/` row. This branch is pushed and its PR opened.

## What was done

| Commit | What | Checked against | fy test |
|---|---|---|---|
| df334fe | Merge origin/main into `claude/body-mesh` (spine brief, round 3 and 4 extracts, memo 128). One conflict: the kinds-table row for `data/maker-extracts/` against `default_weights.mhw`. I kept both, in the order the spine branch's merge chose | full fresh run in a new worktree | 4162 passed, 25 skipped, 5 xfailed, 231 files, 0 reused, 1494.2 s |
| cc79225 | T5: `sim/scripts/gait_replay.py`, `fy gait replay`; `gait.stride_cycles` (run_stride's cycles, moved out unchanged); `.gitignore` `sim/gait/*/replay/`; CONVENTIONS `sim/` row | `test_gait_replay.py` 8 tests; the gait record tests unchanged | 1584 passed, 3 skipped, 1 xfailed, 87 files, 2612 reused, 424.8 s |
| 5157ffc | T6: replays in the sim pane (`simview.py`, `sim.js`); action rows `envelope.skin` and `gait.replay`; CONVENTIONS `tools/ui/` row | `test_ui_sim.py` 4 new, `test_ui_actions.py` 1 new and 7 refusals, `test_workbench.py` 2 new page tests | 774 passed, 1 skipped, 37 files, 3445 reused, 230.4 s |

Part B runs in its own worktree, `freyja-127b`. Other sessions switch branches in the main checkout (today it went from main to `claude/project-thread-qbsaf1` and back), so I left that checkout alone.

## Gates

| Gate | Result | Number |
|---|---|---|
| G-B1 replay = grid() | pass | the replay at the 101 phase points, less the added x, equals `Cycle.grid()` within 1e-9. Every sampled frame equals the replay's pose at its t, within 1e-9 |
| G-B2 no tracked file; says kinematics only | pass | file half: two files, both saying so, and `git check-ignore` covers the replay paths. Pane half: the list entry and a banner say it. Live: `git status --porcelain` identical before and after the real run |
| G-B3 listed, looped, no seam | pass | the pane lists the replay beside the runs and plays from its last frame round to its first. Largest root step at a stride boundary ≤ 2 × the largest inside a stride (synthetic, 3 strides) |
| G-B4 (Joe) | pass (Joe, 2026-12-17: the leg joints are very believable; the rigid spine and other joints look strange) | lowest sole through stance: mesh 36.1 to 53.1 mm (mean 40.5); foot and toe boxes 27.0 to 39.6 mm |
| G-B5 deterministic | pass | the same spec, speed and subject give identical arrays and an identical json |

## G-B4: the 1.4 m/s stride in Mesh view

AB16 stride 18 (walk_treadmill, record 20261212-1436). The events come from the dataset's own phases for this stride:
- right heel strike: phase 0;
- right toe off: phase 0.599;
- mid-stance: half of that, phase 0.299;
- mid-swing: halfway from toe off to the next strike, phase 0.799.

Each frame is the shown frame nearest the event; the pane shows every 8th recorded frame. The camera follows the pelvis. The side view is from the right, turned and zoomed with real mouse input.

| Event | Recorded frame | Side (from the right) | Oblique (the pane's default) |
|---|---|---|---|
| right heel strike | 0 | ![](memo127b-assets/walk-1p4-heel-strike-side.jpg) | ![](memo127b-assets/walk-1p4-heel-strike-oblique.jpg) |
| mid-stance | 136 | ![](memo127b-assets/walk-1p4-mid-stance-side.jpg) | ![](memo127b-assets/walk-1p4-mid-stance-oblique.jpg) |
| right toe off | 272 | ![](memo127b-assets/walk-1p4-toe-off-side.jpg) | ![](memo127b-assets/walk-1p4-toe-off-oblique.jpg) |
| mid-swing | 368 | ![](memo127b-assets/walk-1p4-mid-swing-side.jpg) | ![](memo127b-assets/walk-1p4-mid-swing-oblique.jpg) |

What I see:
- the legs swing and the knees flex in swing;
- the trunk stays upright, since the spec's trunk mode is rigid;
- the arms hang still, since the spec does not model arm swing;
- the feet clear the floor a little in stance (the float above).

To see it moving: `python tools/fy ui --open sim`, then pick it under Gait replays.

**The reported number (not a gate), lowest sole height through stance against the floor:** right stance of the first stride, 276 frames.
- The skinned mesh's vertices that ride mostly on the right foot or toe: 36.1 to 53.1 mm, mean 40.5 mm.
- The model's foot and toe boxes, by their lowest corner (the pipeline's rule): 27.0 to 39.6 mm.

## Findings

1. **The stance float is the gait pipeline's, now visible.**
   - The record's stance float is 51.9 mm and its slip 0.34 m/s RMS (`GAIT-1p4.md`, "Kinematics").
   - The replay shows the same motion: the feet 27 to 40 mm up (boxes) through stance. The foot slides near heel strike and toe off: the foot body moves 0.60 m/s RMS over all of stance, but 0.09 m/s mid-stance.
   - Nothing in Part B causes it, and nothing here should hide it. It belongs to the root rule and the leg scaling (decisions/0004). It is a candidate for `docs/levers.md` only if you want the gait kinematics revisited; I have not added it.
2. **No torques in a replay.** The pipeline computes method B's torques at the stride's 101 phase points, not at the 500 Hz samples. The brief adds `tau` only "when the pipeline gives method B's torques at those samples", so the replay has angle and speed traces only, and says why in its note.

## Choices I made (each within the brief's words; say if you want another)

- **Unit:**
  - The pipeline's unit is the subject-stride, so the default is the closest stride, not a subject.
  - The distance is RMS over the hip, knee and ankle sagittal angles of both sides at the 101 phase points, in degrees, against the mean of every stride the spec selects at that speed.
  - Ties go to the first in subject order.
  - `--subject` keeps the rule within that subject.
  - The file name gains the stride: `1p4-AB16-s18`, with the speed written as the repo's other files write it.
- **Where:** `sim/gait/<newest record of the spec>/replay/`. With no record of the spec, the command refuses and names `fy gait <spec>`. If the record was made from another spec or model, the replay says so in its note and follows today's.
- **Cycle settings:** the spec's first trunk mode (rigid), as a record's first, and the rolling toe that methods B and H use.
- **Replay ids:** `<record>.replay.<stem>`. Every existing route serves them; a replay has no scenario, so "Open in MuJoCo's viewer" stays off.
- **The `gait.replay` action:** its one argument is a member `<spec>@<speed>` of a set read from the tracked gait specs' `speeds_mps`, and it becomes `<spec> --speed <speed>`. The log pane's picker shows the member as written. `envelope.skin` takes no argument and writes only the skin file.
- **Loop:** only replays loop. A run still stops at its end, as before.

## Tolerances

- **G-B1 1e-9:** the brief's (same code, float64). It holds for both the phase points and every sampled frame.
- **G-B3's factor of 2:** the brief's.
- **0.05 m/s on the synthetic replay's mean advance:** mine, set before the run. The cycle's own pelvis x swings 0.01 m within a stride, and the average over exactly one stride removes it, so the margin only covers the spline.
- **The page test's loop:** "near the end" is within 4 shown frames of the last, and "round to the start" within the first 8. Both are display-frame counts, chosen for a 75-frame fixture at 4x, not tuned.

## My mistakes

1. **T5's module was written before its tests.** The tests then failed for the right reason: G-B2 failed with no `.gitignore` rule. One of my assertions failed on a float edge (3.028 + 0.002 against 3 × 1.01), and I fixed the assertion, not the code. Rule 1 asks for the test first.
2. **Adding `gait.replay` at the end of the list broke an existing test.** The log pane groups actions by group and expects each group's actions to sit together in ACTIONS. The test caught it before any commit; the row now sits in the runs group, after `run`.
3. **I first edited `tools/ui/server.py`'s docstring.** The test merge showed it would conflict with the spine branch's new lines there, so I reverted it: simview.py's docstring carries the same fact. I reran `fy test` after the revert.

## Questions for Joe

1. G-B4: does the stride walk naturally, float aside?
2. Commit T6 as shown (Pair)?
3. The float: leave it as the pipeline's, or open a gait item about it?
4. Merge order with `claude/spine-model`: this branch first? Once you confirm, I can push `claude/body-mesh` and open the PR.
5. Reminder: the shoulder audit (memo 127, finding 1) is still open.
