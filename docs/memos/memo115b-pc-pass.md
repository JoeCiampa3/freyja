STATE: base 1b651cd8d6f3 | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3821/3891 | dirty no (Joe's PC, 8 workers, FY_BUILD_WORKERS=4; fy state ran with this memo staged, so it and docs/STATE.md are the uncommitted change)

# Memo 115b: PC pass for PR 118: torso_fit.json moves only its hashes; fy test green on Joe's PC

Prompt: memo 115b (Hephaestus, Ariadne, Joe's PC). Branch `claude/project-thread-ooxs5y` (PR 118), at 2b8f535, in its own worktree after
`tools/agents/wait-idle.ps1` (CPU 3.4 %). Joe approved memo 115's four recommendations on 2026-12-13; this is the fourth. Opus.

## Decision summary

- **What it means for Freyja.** Nothing moved. The PC rerun of the torso fit puts every bone, landmark, depth and volume exactly where
  memo 115's branch has them: 0 numbers differ, not even a sign of zero. The spine column, Harmonia, fall room and shoulder files that read
  the skeleton stand as memo 115 reported them. From the PC side PR 118 can merge.
- **torso_fit.json.** Only the inputs hash moved (3bbf1438644a to b5ed461f5c5d), and with it the four mesh sha12s (each OBJ header carries
  that hash). Both PNGs byte-identical, not committed. Expected (memo 115, finding 7): inputs, mesh sha12s and three -0.0 flips; the flips
  were the cloud against the PC, so PC against PC has none.
- **fy test.** Green: **tests 3821/3891, 0 failed** (memo 115's cloud state: 3819/3891, 0 failed). The last `fy test` before the
  torso_fit commit: **8 run, 212 reused (3716 tests); 179 passed, 0 failed, 1 xfailed**, 323 s. `fy state` with this memo: **29 run,
  191 reused (3429 tests); 466 passed, 1 skipped, 0 failed**, 76.7 s. The shoulder room, fall arc and packaging rebuild tests built fresh
  on the PC and matched memo 115's cloud-built files byte for byte, so no analysis output changed.
- **It took three runs**, and two of the reds were mine or the machine's, not the branch's (finding 2): my fresh worktree had no envelope
  cache (13 reds), then three pooled builds at up to 12 processes each, beside 12 test files, ran out of the 32 GB (4 reds).
- **Decision for Joe.** Cap the build pools when `fy test` runs them side by side: recommend `FY_BUILD_WORKERS=4` in the nightly task
  (finding 3). Memo 114's decision 2 (nightly at 20 workers) would make this worse; I would hold it until the cap is in.
- **What would change this.** A nightly `fy test --all` on main after the merge that reds on any of the four files of finding 3 with the
  cap set; or memo 114's PC timing, still unmeasured (finding 4).

## Findings

### 1. torso_fit.json

`python analysis/torso_skeleton_fit.py --source <bp3d>/assets/BodyParts3D_data/stl --pelvis-source <NIH>/vh_f_pelvis_NIH3D.stl`, 52.6 s.
- BodyParts3D at 2c83c69 (clean), as memo 113b. The NIH pelvis was in Joe's Downloads folder, not a clone root as the prompt said; its
  sha256_12 is abaa3fd10d74, the value torso_fit.json records under `pelvis_source.file_sha256_12`, so it is the same file. No helper file
  was put in the repo.
- Compared value by value (every key, every list element, numbers by value and by sign) against the branch's copy: 5 differences, none
  numeric. `inputs`; `meshes.{discs,femurs,lumbar,pelvis}.sha256_12`. The 0.01 mm / 0.0001 l stop threshold was not approached: the largest
  numeric difference is 0.
- The mesh sha12s move with `inputs` alone: `export_meshes` writes the inputs hash into each OBJ's header line. The OBJs are gitignored.
- `data/skeleton/torso_fit.png` and `torso_fit_views.png`: byte-identical (git saw no change).
- Committed with torso_fit.json: `roadmap/STATUS.md` and `roadmap/state.json`, generated banner only (inputs acead3bf7376 to
  6641195beeda), because node `rm.v1-torso-skeleton-fit` reads torso_fit.json and `fy test` rebuilds the roadmap first. Commit 1b651cd.

### 2. fy test: three runs to green

| Run | Test workers / build workers | Ran | Reused (tests) | Passed | Failed + errors | Skipped | Wall, s |
|---|---|---|---|---|---|---|---|
| 1 | 12 / unset (up to 12) | 220 | 0 | 3777 | 4 + 9 | 102 | 656.7 |
| 2 | 12 / unset (up to 12) | 49 | 171 (2991) | | 4 files red | | |
| 3 | 8 / 4 | 8 | 212 (3716) | 179 | 0 | 0 (1 xfailed) | 323.2 |
| fy state, this memo staged | 8 / 4 | 29 | 191 (3429) | 466 | 0 | 1 | 76.7 |

- Run 1 ran everything: I seeded the worktree's `.fy-cache` with main's `deps.json` and `attest/`, but those records predate memo 114's
  change to `tools/testkit`, so every one failed "the base changed". All 13 reds (`test_fall_room` 9 tests, `test_analysis_inputs_hash`
  3 for fall_room, `test_envelope_arm_bodies` 1) were `FileNotFoundError` on `data/envelope/cache/*.npz`: the cache is gitignored and a new
  worktree has none. The cloud run had it. `fy envelope cache pull`: envelope-cache-4d0cae31273a, 10 files, 266.8 MB, then `fy envelope
  cache key` reports the local cache matches the committed ledgers.
- Run 2: the tracer reselected every file that had probed the missing cache (".npz appeared"), 49 in all. Four were red, all out of
  memory: `test_agents_toy` (ArrayMemoryError, 331 KiB), `test_shoulder_room` gb5 (ArrayMemoryError, 26 MiB), `test_shoulder_fall_arc` g6
  (BrokenProcessPool), `test_shoulder_packaging_rebuild` g6 (OSError 22 writing to a spawned pool worker). None was a byte mismatch.
- Run 3 (8 test workers, as the PC memory note advises for reruns; `FY_BUILD_WORKERS=4`, which no record keys and which `tools/parallel`
  guarantees cannot change an output's bytes): the four plus the four untraceable files, all green. The three rebuild tests are the
  "a test asks for a rebuild" case of the prompt: each built the file fresh and found it byte-identical to the committed one, so no file
  changed. I ran no analysis and no `fy envelope column` by hand.

### 3. The build pools and `fy test`'s workers multiply on the PC (new)

`tools/parallel` (memo 114) gives each long build up to `MAX_WORKERS` = 12 spawned processes; `fy test` runs up to 12 test files beside
each other. Its docstring budgets about 0.2 GB per packaging worker. Three builds use it: the fall arc, the packaging and the agents toy
grid. In run 2 all three were built at once (`test_shoulder_fall_arc` g6, `test_shoulder_packaging_rebuild` g6, `test_agents_toy`'s grid),
up to 36 spawned processes, beside 12 test files that included the shoulder room build (not pooled, 26 MiB arrays), shoulder packaging,
rerun and axis search; the 32 GB ran out. I did not log memory, so I cannot say which file tipped it. It will recur whenever those files are
selected together: the nightly `--all`, and any change to the thorax cache or the shoulder inputs.
Options, Joe's to choose:
- (a) `FY_BUILD_WORKERS=4` in the nightly task's environment (`tools/testkit/register-nightly.ps1`). Recommended: no code change, and run 3
  showed 4 enough (the packaging rebuild took 305.9 s at 4).
- (b) Lower `tools/parallel.MAX_WORKERS`, or make it scale down with `testkit.workers()`. Better for every session; it is a change to memo
  114's machinery, so it belongs to a brief.
I have not added a lever row: this is test economy, not a design constraint.

### 4. Memo 114's PC timing is still unmeasured

Run 1's 656.7 s is not the PC's full-suite time: with no envelope cache, the rebuild tests skipped their builds (`test_shoulder_packaging_rebuild`
1 skipped in 4.9 s). Its longest files, beside memo 114's PC projections: `test_envelope_labels` 630.4 s (584),
`test_shoulder_rerun` 590.6 s (623), `test_analysis_inputs_hash` 558.7 s with its 3 fall-room reds (about 490). The three arm independence
files, two leg builds each, took 470.8, 507.6 and 511.4 s; the one file of five builds they replaced took 654 s on the PC. I did not update
CLAUDE.md's timing figures.

## Tolerances and choices I made

- None chosen. The 0.01 mm / 0.0001 l stop threshold is the prompt's.
- Reused main's test records as a seed (they are keyed by file content relative to the repo root, and a record is reused only where it
  holds on this tree); they held nowhere, so the choice changed nothing.
- `FY_BUILD_WORKERS=4` and 8 test workers for run 3, and for `fy state`: to fit the 32 GB, not to change a result.

## My mistakes

- I did not pull the envelope cache before the first run, so run 1 (11 minutes) tested the cache-dependent files against nothing.
  A PC worktree needs `fy envelope cache pull` before `fy test`.
- I ran run 2 at 12 test workers with the build pools uncapped, after memo 114 had made the builds parallel. It cost one more run.

## Questions for Joe

1. Cap the build pools in the nightly (`FY_BUILD_WORKERS=4`, option (a) of finding 3)? Recommend yes, before the first nightly after this
   merge; and hold memo 114's 20-worker nightly until one night has run with the cap.
