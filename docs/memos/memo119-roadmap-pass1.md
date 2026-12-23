STATE: base a47aa850d99a | brief architecture sha256:a65d8252c141, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3916/3941 | dirty no (this memo and CLAUDE.md staged: diff hash 1b2bd92ee7f8; Joe's PC, 4 files at a time)

# Memo 119: roadmap pass 1 applied, and the upper-arm characterization restamped on Joe's ruling

Hephaestus, architecture track, `docs/briefs/architecture/roadmap-brief5.md` (sha256 a65d8252c141, matched). Joe's PC, worktree
`freyja-119`, branch `claude/roadmap-brief5` from `origin/main` `783775f` (PR 120 included). Opus 5.5, 2026-12-13.

## Decision summary

- **The roadmap now matches the work since memo 100.** The patch (sha256 7556cc36eb25, matched) applied cleanly: 19 new nodes, 27
  edited, `roadmap/README.md`. The changes: 1.6 m/s is out of sizing; the `lsj-*` nodes are now `spine-*`; the B2 hip branch and the v2
  spine reservation are retired; trunk modes wait on a Harmonia trunk placement; five new nodes record done work and two record decisions;
  Level 1 placement has five steps.
- **Counts.** Main: done 56, ready 18, blocked 100, 220 nodes, 13 warnings. After T1: done 63, ready 19, blocked 99, 227 nodes, 13 warnings.
  After T2: done 65, ready 20, blocked 96, 227 nodes, 0 warnings. **Every expected number in the brief matched**, T1's six status counts
  and superseded 12 included.
- **T2 stopped at its check, then went ahead on Joe's ruling.** One cause of the moved addresses was outside the brief's list: memo 96's k
  re-closure (adr-0040 D6, Joe's sheet edit of 2026-12-07). It moved all 34 of the moved snapshot keys. It is the largest single move:
  upper arm length +0.983 mm of a net +0.187 mm. The stamp was older than the brief assumed (memos 96 to 117, not 106 to 117). Joe ruled
  in the session: stamp, with the note "restamp after memos 96-117 (roadmap brief 5)". Done, stamp `20261213-1727`.
- **`rm.v1-upper-arm-char-file` and `rm.v1-upper-arm-characterized` are done.** The upper-arm requirements and thread-viewer-proved
  leaves are now ready. Only `work.upper-arm-cad` is stale.
- **fy test on the PC ran out of memory at 8 files at a time.** Every file was selected: 5 failed on allocations of 2 to 23 MiB, and one
  build deadlocked. At 4 at a time all 19 files that had to run passed. No result was wrong.
- **Decisions for Joe:**
  1. Enable the pre-commit hook in the PC clone. It is off, so commits made here skip `index-check` and the generated rebuild. Recommended: yes.
  2. How many files at a time on the PC. Recommended: 4 for any run that selects the heavy envelope and shoulder files while Fusion is
     open, or a larger page file.
  3. A small testkit brief for two defects: a killed test file is reported as passing with no tests, and `fy test --help` runs the
     suite. Recommended: yes.
- **What would change this:** a cause in the T2 table attributed wrongly. Every row comes from `git show` and can be checked.

## Findings

### 1. T2's check: memo 96's k re-closure also moved the stamped addresses (stopped, then ruled)

`fy thread why work.upper-arm-characterization`: stale on baseline `20261206-1856` (made at `04a25bc`, 2026-12-06 18:57 -0500). 46
addresses moved: 34 snapshot keys and 12 file addresses. I attributed each move to the commits since the stamp that changed its value
(`git show` of each commit and its parent, read-only; the scripts are not committed).

Snapshot (34 keys: `upper_arm_right_*`, `forearm_right_*`, `hand_right_*` lengths, positions, CoMs and inertias):

| Commit | Date | What | Stamped keys moved | `upper_arm_right_length`, mm |
|---|---|---|---|---|
| `b2ea456` | 12-07 | Joe's sheet edit: the trunk offset rebuild (adr-0040 D6; memo 96's k re-closure) | 34 | 255.2347 to 256.2179 (+0.983) |
| `9b35aa4` | 12-08 | adr-0047 D1 (the HJC 13.465 mm back) | 0 | |
| `bcf43db` | 12-09 | abdomen tilt 16.6 to 11.9 (memo 104b; adr-0040's amendment of 2026-12-09 says it follows from adr-0047) | 34 | 256.2179 to 255.8149 (-0.403) |
| `d3d573a` | 12-12 | abdomen tilt 11.9 to 3.4 (adr-0048 D3, memo 113b) | 34 | 255.8149 to 255.4221 (-0.393) |

Files (12 addresses):

| File | Addresses moved net | Commits that moved them |
|---|---|---|
| `data/envelope/upper_arm_R.yaml` | `inputs_sha256_12`, `length_mm` (291.23 to 293.42), `mesh_length_mm` (255.234 to 255.153), `stations/joint_station_mm` and `top_z_mm` (36 to 38) | `821d8b6` (memo 96's envelope build), `43162a6` (tilt 11.9), `214d509` and `4991ed8` (memo 106, the 38 mm top), `bde6080` (adr-0048) |
| `data/envelope/upper_arm_R_sections.csv` | `#`, `/40.0/hw_lat_mm` (34.3 to 34.21) | `821d8b6`, `43162a6`, `214d509`, `bde6080` |
| `data/envelope/forearm_R.yaml` | `inputs_sha256_12` | `821d8b6`, `43162a6`, `bde6080` |
| `data/characterization/upper_arm_flexion_clearance.json` | `hardware_clearance/rows`, `skin/rows` | `9667f0c` (memo 96's analyses), `43162a6`, `214d509`, `4991ed8`, `7183b64` (adr-0048), `8d0f86a` (memo 106b finding 2: the tie-break code fix) |
| `data/falls/room.json` | `zones/shoulder/sources`, `zones/shoulder/station` | `9667f0c`, `bf309ca` (memo 97 F2, code: only the thorax sections' `inputs_sha256_12` inside `sources` changed; `value_mm` 194.0 kept), `43162a6`, `214d509`, `4991ed8`, `7183b64` |

Against the brief's list, the 38 mm top is memo 106's, the 11.9 tilt follows 0047, and the 3.4 tilt and the hip line are 0048's. Memo
96's k re-closure (`b2ea456`, `821d8b6`, `9667f0c`) is in none of them, and it is the largest snapshot move. `bf309ca` is outside the list
too, but it moved only a provenance hash. `8d0f86a` is a code fix inside memos 106 to 117.

The brief says to stop on such a move. I stopped T2, committed T1, and asked Joe. Joe ruled: "yes, stamp it with the memos 96-117 note".
`fy thread stamp work.upper-arm-characterization --note "restamp after memos 96-117 (roadmap brief 5)" --by Joe` wrote
`thread/stamps/work.upper-arm-characterization/20261213-1727.json`: 111 addresses, `pinned: false`, no absolute path. The output itself
was already current: `data/characterization/upper_arm.json` was regenerated after the last input change (`a5f99eb`, 2026-12-13).

After `fy thread build` and `fy roadmap build`: done 65, in_progress 18, ready 20, expandable 9, blocked 96, not_started 19, superseded
12, 227 nodes, frontier 29, 0 errors, 0 warnings; thread rework 1 (`work.upper-arm-cad` only), 20 thread files changed. T2's status moves:
`rm.v1-upper-arm-char-file` ready to done, `rm.v1-upper-arm-characterized` in_progress to done, `rm.v1-upper-arm-requirements` and
`rm.v1-thread-viewer-proved` blocked to ready, `rm.v1-thread-viewer` blocked to in_progress.

### 2. The pre-commit hook is not enabled in the PC clone

`git config --get core.hooksPath` is empty in Joe's clone (the setting lives in the shared `.git/config`, so every worktree has the same),
and `.git/hooks/` holds only the samples. Commits made on this PC, Joe's own included, skip `fy thread index-check` and the rebuild and
staging of the roadmap, thread and workbench outputs. Memo 61 finding 1 saw the same on an earlier clone. I ran the hook's four steps by
hand before both commits and did not change the git config. Fix: `python tools/fy roadmap install-hooks` once in the main clone
(CONVENTIONS section 9, rule 9: reported, not fixed).

### 3. fy test on the PC: out of memory at 8 files at a time, a deadlocked build pool, and a killed file reported as a pass

- Run 1 (T1 only, 8 files at a time, `FY_BUILD_WORKERS=4`, as the PC note since memo 114 says): 221 files, 0 reused. 3910 passed, 5
  failed, 25 skipped, 5 xfailed; 1320.3 s. All 5 failures were `MemoryError`/`_ArrayMemoryError` or MuJoCo "Could not allocate memory",
  on 1.90 to 23.4 MiB: `test_envelope_labels`, `test_envelope_occupancy_cli`, `test_gait`, `test_shoulder_rerun`,
  `test_shoulder_room`. Windows' free commit was 12.2 of 46.5 GB at idle afterwards. Fusion held 6.3 GB private, and no process of this
  run was left over. Memo 116b ran 219 files at 8/4 with no memory error, so the margin depends on what else is open.
- `test_shoulder_packaging_rebuild.py` deadlocked: the pytest process at 0 CPU for over 10 minutes, two of its `ProcessPoolExecutor`
  workers idle after reading `thorax.npz`, and a third gone, its trace 261,604 bytes against 371,574 for each of the other eleven. My
  reading, not proved: that worker died out of memory and the pool hung instead of raising `BrokenProcessPool`. I stopped my own process
  tree (PID 3392) with `taskkill /T`.
- **Defect:** the runner then printed `ok tests/test_shoulder_packaging_rebuild.py no tests (1315.3 s)` and left it out of the failure
  list. A test file killed from outside is reported as passing with no tests. Its record was not overwritten (the old 716 s one stayed),
  so the next run selected it again, but a run in which it was the only problem would have looked clean.
- Run 2 (4 at a time): 19 files run (the 6 above, the 4 untraceable, 7 that probed the `MUJOCO_LOG.TXT` that `test_gait`'s crash wrote,
  2 on `__pycache__` listings), 202 files and 3432 tests reused: 507 passed, 0 failed, 6 skipped, 1 xfailed; 515.5 s. The rebuild test
  passed in 362.8 s.
- `MUJOCO_LOG.TXT` (gitignored) holds two "Nan, Inf or huge value in QACC at DOF 0" warnings at 17:10:51, inside run 1's
  out-of-memory window. Run 2 wrote none.

### 4. `fy test --help` runs the builds and the suite

`run_tests` (`tools/fy/cli.py`) has no help case. `--help` is not a narrowing option, so it runs `fy roadmap build` and `fy thread
build` and then the changed-mode suite, handing `--help` to every file's pytest. I ran it once in Joe's main clone by mistake (below).

### 5. A fresh worktree's first fy test is a full run

I seeded the worktree's `.fy-cache` with the main clone's `deps.json` and `attest/`, and copied the gitignored inputs the records read
(envelope cache, Camargo processed arrays, ANSUR raw, MakeHuman cache, two gait records, the workbench meshes, one STEP export,
`checks/last_run.json`; not `sim/local_config.json`, Joe's notebook musings or `.pins.json`). It saved nothing. Main's records were
older than `783775f` (37 files reselected on `sim/scripts/retarget.py`, 25 on `decisions/0019`). And 118 files had probed `.claude`, an
empty folder at the main clone's root (Claude Code's, 2026-12-08) that no worktree has. Not a defect by itself, but on this PC a worktree
session should expect a full run of about 22 minutes and the memory for it.

### 6. The memo 76 time-zone test passes on the PC

`tests/test_ui_library.py`: 9 passed (43.7 s). The cloud failure of `test_a_memos_date_is_its_first_commit...` on memo 76's date does
not happen here (Eastern time).

### 7. The patch, read for checking

The 12 retirements, the 19 new nodes and the edits are as the brief lists them. No node looked wrong to me. Two things Joe will meet:
`rm.v1-body-plans-every-segment` (manual) is ready and waits on his `signed_off`; `rm.v1-trunk-modes-decided` keeps its record path
`decisions/0005-trunk-modes.md` under its new title.

## fy test

| Run | Tree | At a time | Ran | Reused | Passed | Failed | Skipped | xfailed | Wall, s |
|---|---|---|---|---|---|---|---|---|---|
| 1 | T1 | 8 / 4 | 221 files | 0 | 3910 | 5 (memory) + 1 killed | 25 | 5 | 1320.3 |
| 2 | T1 | 4 / 4 | 19 files | 202 files, 3432 tests | 507 | 0 | 6 | 1 | 515.5 |
| 3 | T1 + stamp | 4 / 4 | 54 files | 167 files, 2898 tests | 1044 | 0 | 3 | 1 | 305.9 |
| fy state | + memo, CLAUDE.md | 4 / 4 | 31 files | 190 files, 3409 tests | 536 | 0 | 1 | 0 | 172.4 |

No `TRACE HOLE` in any run. Untraceable, run every time: `test_roadmap_refs_query`, `test_testkit_share`, `test_testkit_untraceable`,
`test_thread_validate`.

## Order, choices and tolerances

- The brief runs one `fy test` after T1 and T2 together, then commit 1, then a no-op `fy test` and commit 2. T2 stopped before the stamp,
  so I ran `fy test` on T1 alone and made commit 1 (`142537f`) with those numbers. After Joe's ruling I stamped, ran `fy test` again on
  the stamp and made commit 2 with its numbers. Running it once over both would have put an untracked stamp under commit 1's
  `index-check`, which refuses.
- I ran the hook's steps by hand: `fy thread index-check` with the commit staged (exit 0 both times), `fy roadmap build`, `fy thread
  build`, `fy cad workbench` (unchanged: 162 parameters, 15 points within 3.41e-13 mm).
- 4 files at a time after run 1 is a resource choice, not a tolerance. It cannot change an outcome: the records key neither it nor
  `FY_BUILD_WORKERS`.
- No tolerance was chosen or changed. No test was edited.

## Mistakes

- To read `fy test`'s options I ran `python tools/fy test --help` in Joe's main clone. It started a real run there (finding 4). It
  rebuilt the roadmap and thread byte-identically (the tree stayed clean apart from Joe's two untracked files), rewrote
  `.fy-cache/hashes.json` (a size and mtime memo) and left partial trace folders, which the runner deletes when it next starts those
  files. I ran it from Git Bash, whose PATH resolves `python` differently, so every file showed as "environment variable PATH changed".
  The run died on the closed pipe within seconds. `deps.json` was not touched.
- Seeding the worktree from the main clone's records cost the copy and saved no run (finding 5). I did not check the records' age first.
- I started run 1 at 8 files at a time with Fusion open, and it ran out of memory.
- For about a minute during run 1 my memo draft sat untracked in `docs/memos/`. No record mentions it.

## Questions for Joe

1. Enable the hook in the PC clone with `python tools/fy roadmap install-hooks`? Recommended: yes.
2. On the PC, run 4 files at a time when the heavy files are selected and Fusion is open, or raise the page file? Recommended: 4, with the
   page file as the fix if the nightly hits the same wall.
3. A testkit brief: report a test file that ends without a result as an error, and give `fy test` a help case? Recommended: yes.
