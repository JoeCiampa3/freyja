# Memo 135b: the last envelope files without input keys, and the spine files

STATE: base ad1620eb746f | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4787/4868 | dirty yes

## Decision summary

- **What this is.** The PC half of loose-ends bundle 2 (memo 135), run on the secondary PC. No model, sheet, tolerance or geometry value changed, and no committed number moved.
- **Two of the four envelope files now name their inputs**: `leg_R_trial.json` (29 files) and `v2_prediction.json` (4 files and 61 MakeHuman targets). Both rebuilt byte for byte before the change, and only the new keys differ after it.
- **The other two no longer rebuild to their committed numbers, so I left them alone.** `v2_check.json` moves in 69 numbers and `sculpt_attribution.json` in 26. The cause is proven for both: the sheet and the envelope code have changed since October 2026. They describe the old v2 and v1 sculpts, and nothing I found sizes a part from them.
- **The spine files were not stale.** The fitted meshes from the primary PC match every hash the committed files record. `spine_model.json` and `spine_skin.json` rebuild byte for byte. `spine_diff.json` moves in 2 numbers, the place of a gap that is 0.0 mm wide.
- **The stopped-run fix works on Windows.** Ctrl+C after 112 finished files ended the run in 0.2 s; the restart reused 105. The other 7 were due to run again: 6 had failed, and 1 had a new input file.
- **Tests**: of 257 files, 256 pass. The one failure is `test_spine_diff`'s byte comparison, on that 0.0 mm mark.
- **This PC runs out of memory with Fusion open.** It has 15.9 GB and a 19.9 GB commit limit, and Fusion held 3.8 GB. That is the likely cause of today's failed nightly.
- **Your decisions**, with my pick:
  1. *`v2_check.json` and `sculpt_attribution.json`: keep as history, or rebuild?* Recommended: keep, and list both in `data/envelope/README.md` as historical, so the audits stop raising them. A rebuild would mix October's sculpts with today's sheet.
  2. *`spine_diff.json`: a gap of 0.0 mm still gets a location.* Recommended: write no location when the rounded gap is 0. It is a small code change, and the test then passes on every PC.
  3. *The leg build asks for 15 million distance answers at once.* Recommended: ask in slices of 1 million. I did that outside the repo and `leg_R_trial.json` came out byte for byte the same. The nightly could then run beside Fusion.
  4. *`cloudpickle` is needed by `joblib` but is not pinned in `requirements.txt`.* Recommended: pin 3.1.3, the version pip chose here.
- **What would change this.** A reader of `v2_check.json` or `sculpt_attribution.json` that sizes something. I found one reader, `tests/test_makehuman_v2_check.py`.

## 1. The four envelope files

Each generator ran unchanged into a scratch folder first, and the result was compared with the committed file.

| File | Before the change | After |
|---|---|---|
| `leg_R_trial.json` | byte-identical | 3 new keys, no other difference |
| `v2_prediction.json` | byte-identical | 3 new keys, no other difference |
| `v2_check.json` | 69 numbers and 2 file hashes differ | not changed |
| `sculpt_attribution.json` | 26 numbers differ | not changed |

**`v2_check.json`.** October's code (`d15e26c`) with October's sheet gives every committed number. Today's code with October's sheet already differs in 60, and today's sheet moves 21 on top of that. Largest changes:

| Pointer | Committed | Now |
|---|---|---|
| `/arm_vertices` | 4082 | 4071 |
| `/planes_mesh_mm/v1_posed/neck` | 1475.0 mm | 1471.0 mm |
| `/planes_mesh_mm/v2/neck` | 1475.0 mm | 1473.0 mm |
| `/decomposition_l/slider_effect (v1 rest -> v2)/head` | -0.0068 l | 0.0090 l |

No region volume moves by more than 0.039 l, and the Blender volume check (`gate6_v2`) does not move. The two file hashes differ only because October's were taken with Windows line endings; I checked that by hashing both forms. Commits `fb7dd8a` (arm labels) and `3c868f8` (raster origins) changed this code after October's build. I did not separate their shares.

**`sculpt_attribution.json`.** Given October's two sheet fractions, today's code gives the committed file exactly, apart from the count of target files in the folder (414 then, 165 now). So the sheet is the whole cause: the knee fraction went from 0.27823 to 0.27840 and the hip fraction from 0.51239 to 0.51274. Largest changes:

| Pointer | Committed | Now |
|---|---|---|
| `/combined_slider_solution/changes/Height` | 0.00198 | 0.00078 |
| `/combined_slider_solution/unknowns/measure lowerleg-height` | -0.5154 | -0.5017 |
| `/combined_slider_solution/unknowns/measure upperleg-height` | 0.2689 | 0.2758 |

**How the lists were made.** I read the scripts. For the leg file I also recorded every data file the run opened: 29 named, 29 read, the same set. The MakeHuman targets are gitignored, so the test holds their hashes to the pins in `data/makehuman/mhm_sources.json` and works in the cloud. The test failed for both files before the change.

**The leg rebuild used a scratch wrapper.** `fy envelope gates` as written ran out of memory here (see 4). The wrapper only splits one distance query into slices of 1 million points, and each point's answer is independent. `trunk_bodies.json` and `arm_bodies.json`, which the same command writes, came out with two numbers different in the last bits (1.4e-14 relative at most). I left the committed ones.

## 2. The spine files

The prompt expected stale files, from memo 132 finding 4. That finding was about the secondary PC's older meshes. With the primary PC's nine meshes, checked by sha256, every recorded input hash holds.

- `spine_model.json` and `spine_skin.json`: byte-identical.
- `spine_diff.json`: `/poses/0/ideal/silhouette/side/at_mm` moves from (-23.2576, 1459.9659) to (-55.0141, 1210.0393). The pose is upright, where the human and machine outlines are the same, so `gap_mm` is 0.0. The code marks the largest gap even then, and float noise picks the point. I committed nothing.
- The four test files: model, skin and view pass; diff fails only `test_g8_a_fresh_build_is_the_committed_bytes`.

## 3. Stop and restart on Windows

A real Ctrl+C was sent to the run's console after 112 files. The run ended 0.2 s later, with 112 records on disk and none of its Python processes left. The restart said "105 files, 1797 tests reused (saves 1160 s); 152 files to run". The 7 others: 5 files that had failed, 1 that had ended without a report, and `test_bias`, because `checks/last_run.json` had appeared. This does not test the watchdog for a dead worker (memo 135, item 5).

## 4. Tests and memory

| Run | Workers | Ran | Reused | Result | Time |
|---|---|---|---|---|---|
| 1, stopped by Ctrl+C | 2 | 112 files | 0 | 6 files failed, Fusion open | 813 s |
| 2, restarted | 2 | 152 files | 105 | 2956 passed, 71 failed, 4 errors | 3934 s |
| 3, after the install | 1 | 37 files | 220 | 776 passed, 1 failed | 3289 s |
| 4, `fy state`, with this memo | 2 | 36 files | 221 | 639 passed, 1 failed | 774 s |

- **Run 1's failures** came with Fusion open. The logs I read show memory errors, and all six files pass now.
- **Run 2**: 73 of the 75 were `osqp` missing from this PC's `.venv`; it was added to `requirements.txt` for the controller. The other 2 were two leg builds side by side, out of memory.
- **The install.** With Joe's yes, the five pinned packages this PC lacked: osqp, Jinja2, joblib, MarkupSafe, setuptools. pip also brought `cloudpickle` 3.1.3, which `joblib` needs.
- **Memory.** The leg builds need this PC nearly to themselves: 4.8 GB at the peak with one worker. Today's nightly log in the main clone stops after 9 failed files, among them the three arm-independence files. I did not read its tracebacks.

## Values chosen

- Memory cap on the test runs: 3.3 GB with Fusion open, 8 GB after it closed, set just under what was free so that a test fails instead of Fusion. It lives outside the repo.
- Slice size in the scratch wrapper: 1 million points. Any size gives the same numbers.

## My mistakes

- I started all four generators at once with Fusion open, and later two `v2_check` rebuilds beside each other. Both times this PC ran out of memory. Fusion was still responding after the second time. From then on I ran one heavy job at a time, under a cap.
- I asked Joe for the `skeleton` folder and only then found that the spine files also read `ribcage`, which cost a second copy.

## Left open

- The four decisions above. Nothing else from the prompt is left.
