# Memo 132: roadmap pass 3, spine first and outside in

STATE: base 7979949ad790 | brief architecture sha256:1b95d98f2eda, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4329/4368 | dirty yes (this memo and CLAUDE.md, uncommitted)

## Decision summary

- **What changed.** The roadmap now builds outside in. First a rough component set for every segment, then Harmonia decides where things go. No segment is designed on its own ahead of that. The upper arm is no longer the first part through the loop. What it houses (shoulder yaw and roll, the elbow drive) is one of Harmonia's choices, so designing it first would close paths. The spine goes first instead. Anatomy fixes its size, shape and position, so building it now closes nothing, and a later design replaces it in the same volume. The ribcage frame is anatomical for the same reason.
- **What that does to the graph.** Eight segment structure stubs wait on Harmonia (`rm.v1-ariadne-body-plans`) and the provisional design rules, not on the upper arm. The first check of Ariadne's predictions against a built part moves to the single spine pivot (`rm.v1-spine-pivot-benchmark`). The hip, knee and ankle concept nodes, the shoulder design review and `rm.v1-upper-arm-designed` are parked behind Harmonia placement. The thorax splits into a ribcage frame and a mounts node. There are two new spine nodes: the column in final form, and the drive interface (record 0057, not written).
- **Counts, before → after:** ready 22 → 18 (the four concept and review nodes leave the frontier), blocked 119 → 126, not_started 21 → 22, superseded 15 → 16, nodes 265 → 269; done 73, in_progress 21 and expandable 9 are unchanged; frontier 31 → 27. **Every number matched the cloud dry run on `0a80fc5`.** Main had not moved. Validate gave 0 errors and 0 warnings. The patch hash matched (`8147de6ab9ce`) and the patch applied cleanly. All three spot checks matched.
- **Two findings about the roadmap (below).** `rm.v1-elbow-actuator-qualified` and `rm.v1-upper-arm-fabricated` do not wait on the spine pivot benchmark, but the amended "Loop first" rule in `roadmap/README.md` says they do. The patch is as the brief specified, and I changed neither node.
- **Decision for you:** add `rm.v1-spine-pivot-benchmark` to the `blocked_by` of those two nodes (recommended: two one-line edits in a later pass), or narrow the README sentence.
- **fy test: 12 failures, none from this change.** All 12 also failed in main's own nightly `fy test --all` at `0a80fc5`. Eleven are in the four spine files (finding 4). The twelfth, `test_ui_home`, passes once this memo is tracked (finding 3). The worktree was fresh, so the first run reused nothing: 240 files in 1443.6 s. The rerun before the commit ran 34 files and reused 206. The brief expected only the roadmap, thread and UI files to run. They did, plus the untraceable files, the five failing files and a few `__pycache__` and briefs-listing reruns.
- **What would change this.** Nothing in the counts. If you meant the elbow and the upper-arm fabrication to be exempt from the spine benchmark, findings 1 and 2 are wording only.

## What was done

| Step | Result |
|---|---|
| Idle gate | `wait-idle.ps1` exit 0 (CPU 2.4 %), again before `fy test` (4.9 %) |
| Memo number | no `memo132-*` on main or on any local or remote-tracking branch: 132 kept |
| Patch hash | `sha256sum roadmap-pass3-nodes.patch` = `8147de6ab9ce4d2b…`, matches |
| Worktree | `claude/roadmap-pass3` from `origin/main` = `0a80fc5` (main had not moved) |
| Main alone, before the patch | validate 0 errors, 0 warnings, 265 nodes; build: done 73, in_progress 21, ready 22, expandable 9, blocked 119, not_started 21, superseded 15. The rebuild left the committed `STATUS.md` and `state.json` unchanged |
| `git apply --check`, `git apply` | clean: 28 files modified (27 nodes and `roadmap/README.md`), 5 new nodes |
| `fy roadmap validate` | **0 errors, 0 warnings; 269 nodes** (expected the same) |
| `fy roadmap build` | done 73, in_progress 21, ready 18, expandable 9, blocked 126, not_started 22, superseded 16, nodes 269 (expected the same); frontier 27 |

**Status changes, node by node (11).** These come from diffing `state.json` before and after.

- Ready → blocked: `rm.v1-ankle-concept`, `rm.v1-hip-architecture-adr`, `rm.v1-knee-concept-adr`, `rm.v1-shoulder-design-review`.
- New, blocked: `rm.v1-ribcage-frame`, `rm.v1-thorax-mounts`, `rm.v1-spine-structure`, `rm.v1-spine-drive-interface`, `rm.v1-spine-pivot-benchmark`.
- Changed kind: `rm.v1-thorax-structure`, blocked stub → `not_started` interior.
- Retired: `rm.v1-upper-arm-benchmark`, blocked → superseded (`superseded_by: rm.v1-spine-pivot-benchmark`).

The arithmetic closes: blocked 119 + 4 + 5 − 1 − 1 = 126.

**Spot checks.**

- `rm.v1-hip-architecture-adr`, `rm.v1-knee-concept-adr`, `rm.v1-ankle-concept`, `rm.v1-shoulder-design-review`: all `blocked`.
- `rm.v1-thorax-structure`: interior.
- `grep -l "rm.v1-upper-arm-validated" roadmap/nodes/*.md` lists exactly six files:
  - `rm.v1-upper-arm-validated` itself, and `rm.v1-upper-arm-fabricated`;
  - the three superseded nodes `rm.v1-lsj-actuators-qualified`, `rm.v1-torso-structure` and `rm.v1-upper-arm-benchmark`;
  - prose only: `rm.v1-provisional-design-rules`.

## Findings

1. **`rm.v1-elbow-actuator-qualified` does not wait on the spine pivot benchmark.** The amended "Loop first" bullet says fabrication of every functional part except the spine pivot test article waits on `rm.v1-spine-pivot-benchmark`, "and so is every bench-qualified actuator". I walked every live node's effective blockers transitively, descendants included. Four actuator-qualification nodes reach the benchmark (hip module, ankle, knee, shoulder), and so does `rm.v1-spine-actuators-qualified`. The elbow does not: its `blocked_by` is `[rm.v1-elbow-actuator-selected, rm.v1-actuator-bench, rm.v1-dmc2-qualified]`. Under the old order this was right, because the elbow drive was part of the upper arm, the benchmark part itself. The brief names exactly five nodes for the swap and the elbow is not one of them, so the patch is as specified. Recommended: add `rm.v1-spine-pivot-benchmark` to its `blocked_by`.
2. **`rm.v1-upper-arm-fabricated` does not wait on the spine pivot benchmark either.** It waits on `rm.v1-upper-arm-validated`, the mockup, `rm.v1-dmc2-qualified` and `rm.v1-design-rules`. None of these reaches the benchmark. The same README sentence covers it. The brief expected it in the grep list, which says the edge to `rm.v1-upper-arm-validated` is meant to stay. It does not say whether the benchmark edge was meant to be left off. Recommended: add the benchmark edge.
3. **The app's home page shows no decision summary for memo 131.** This is a defect in a path you use; it predates this change. `tools/ui/home.py` and `tools/ui/library.py` read the newest memo's `## Decision summary` section. Memo 131 headed it `## Summary for Joe`. So `test_ui_home.py::test_the_home_digest_agrees_with_its_sources_on_the_real_repo` fails with an `IndexError` on main at `0a80fc5`: in your nightly `--all` and in both runs here. The Library also shows no summary for that memo. This memo uses the heading the app reads. The app lists memos through `git ls-files`, so while this memo was untracked the newest was still memo 131, and `fy state` failed the test. With this memo staged, `fy test tests/test_ui_home.py` passes 5 of 5. That was a direct, untraced run, so it wrote no record and the next `fy test` reruns the file. Memo 131 itself is not touched. Recommended: have the next memo-writing brief name the heading.
4. **The spine model, skin and diff files are stale on this PC.** This also predates this change: 11 tests in `test_spine_model.py` (4), `test_spine_skin.py` (3), `test_spine_diff.py` (3) and `test_spine_view.py` (1) fail. The gitignored fitted meshes under `cad/workbench/mesh/skeleton/` do not hash as the committed `data/skeleton/spine_model.json`, `spine_skin.json` and `spine_diff.json` record. Examples: `freyja-skeleton-discs.obj` is `5740fbbb6fcd` here, against `5c7ab4dc7df0` committed; the femurs, lumbar and pelvis meshes also differ. `test_spine_view` serves three more mesh files than it expects, first `freyja-skeleton-discs.obj`. I copied the meshes from the main clone, which fails the same tests in its own nightly (`spine_diff` 4 there, including the outlines test). The likely cause is that memo 130's files were built from meshes made on another machine, or before a refit on this one. I did not rebuild them: that is out of scope and would change generated files that are not part of this brief. Recommended: one short session runs `fy skeleton spine-model` and `spine-diff` on this PC and commits the files only if the numbers do not move. If they move, that is a finding.

## Observations (not findings)

- **`rm.v1-thorax-structure` reads `not_started`, not `blocked`.** Nothing under it can start: both children are blocked. This is section 3's rule. An interior node reads `blocked` only on its own effective blockers, and the old thorax blockers moved to `rm.v1-thorax-mounts`. The map will show the thorax as not started rather than blocked.
- **Ten stubs carry no benchmark edge yet:** the eight segment structure stubs, `rm.v1-ribcage-frame` and `rm.v1-spine-structure`. Their titles include fabrication. The README says why: "a stub that mixes design and fabrication gets them on the right child when it is expanded". The nodes' prose says the same. Until those stubs are expanded, the graph does not enforce the fabrication-after-benchmark rule for them.
- `rm.v1-ribcage-frame` is blocked only by `rm.v1-spine-design-answers` (`rm.v1-provisional-design-rules` is done). It waits on neither Harmonia nor the upper arm, as the brief says.

## fy test

Run from PowerShell with `PYTEST_XDIST_AUTO_NUM_WORKERS=4` and `FY_BUILD_WORKERS=2`. Fusion was open and free commit was 7.7 GB, below memo 119's roughly 12 GB, where 4 workers passed. Neither setting is keyed by the records. The gitignored data caches were copied from the main clone; `sim/local_config.json` was not.

| Run | Ran | Reused | Result | Time |
|---|---|---|---|---|
| 1: the patched tree, no records (fresh worktree) | 240 files | 0 | 4329 passed, 12 failed, 27 skipped, 5 xfailed | 1443.6 s |
| 2: with the brief added (commit `7979949`'s tree) | 34 files | 3645 tests in 206 files | 714 passed, 12 failed, 1 skipped, 1 xfailed | 400.3 s |
| 3: `fy state` (this memo untracked, CLAUDE.md edited) | 38 files | 3652 tests in 202 files | 708 passed, 12 failed, 1 skipped | 398.3 s |

Run 2 ran these 34 files:

- 20 files because the listing of `docs/briefs/architecture` changed: 17 `test_ui_*` files, `test_workbench`, `test_state` and `test_thread_hook`.
- 6 untraceable files, which run every time: `test_roadmap_refs_query`, `test_spine_machine`, `test_testkit_share`, `test_testkit_untraceable`, `test_thread_validate` and `test_ui_harmonia`.
- 5 files that failed last time.
- 3 others: `test_bias` (`checks/last_run.json` appeared), and `test_testkit` and `test_ui_server` (`__pycache__` listings).

The 12 failures (findings 3 and 4) are the same in both runs, and they are a subset of the 32 failures in main's nightly `--all` at `0a80fc5`. That run used 12 workers; its other 20 failures did not recur here at 4 workers. No test or tolerance was changed.

## Scope kept

No node beyond the patch, no decision record (0057 included), no `signed_off` change, no stamp, no run. The patch file was deleted from the clone root after it was applied.
