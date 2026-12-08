STATE: base 8427ca9ff309 | brief architecture sha256:4919c5693a8f, ariadne sha256:80f142218342 | snapshot sha256:a5b1487ee863 | tests 3520/3554 | dirty no

# Memo 99: tracer probes brief 1 (two trace holes closed in tools/testkit)

Branch `claude/tracer-probes`, from main at 00e7ab6. Hephaestus, in a VS Code session on Joe's PC (Joes-Mega-Comp: Ryzen 9 5950X,
32 logical CPUs). It ran in Joe's main checkout on a branch, not in a worktree, because Joe started it there. Python 3.13.17 is in the repo
`.venv`. Brief: `docs/briefs/architecture/tracer-probes-brief1.md`, sha256 `4919c5693a8f`, checked against the prompt's prefix (LF, it
matched). Every heavy run started after `tools/agents/wait-idle.ps1` exited 0, and every suite run used 20 workers
(`PYTEST_XDIST_AUTO_NUM_WORKERS=20`).

## Decision summary

**Both holes are closed.** The tracer now records `os.path`'s isfile, isdir, exists, lexists, islink and isjunction on Windows. Since
Python 3.12 they skip `os.stat`, so it lost them before. `git for-each-ref` is also a keyed git subcommand now. The red test from memo
98b, finding 1, passes on the PC. The one `TRACE HOLE` that `fy test --all` reported is **not** a tracer hole. It is a byte-for-byte test
against a file that was built on another machine (finding 1), and it fails the same way under main's tracer.

| Item | Result | Reference |
|---|---|---|
| Probes, all 199 files, same tree | 709,708 with the new tracer; 1,174 added, 2,448 lost, **0 changed value** | 710,982 with main's tracer |
| Probe test (memo 98b, finding 1) | passes | red on main on this PC |
| `fy test --all`, new tracer | 3521 passed, 15 failed, 18 skipped; **1223.1 s** | main's tracer, same tree: 3518 / 18 / 18, 1236.1 s |
| The 15 failures | main's 14, plus the demand g7 byte test (finding 1), which runs only under `--all` | main's tracer fails the same 15, plus the 3 probe tests |
| Tracer cost | one file alone: 37 and 40 s new, against 41 and 39 s old; summed file wall 12,764 s new, against 13,712 s old | no measurable cost |
| `--all` wall clock | 1223 s at 20 workers; the critical path is `test_shoulder_packaging.py`, 1220 s on its own | CLAUDE.md said about 50 min (2957 s, 6 CPUs) |

Decisions for Joe:
1. **The demand g7 byte test (finding 1).** Recommended: make `test_g7_two_builds_are_byte_identical_and_equal_the_committed_file`
   compare the committed file within float noise, through `attest.json_differences`, as CONVENTIONS section 7 allows across platforms.
   Keep the two-build comparison byte for byte. That changes a test's expectation, so it is yours (the brief's stop-and-ask).
2. **The runner's trace-hole check counts an `all_only` test as having "passed" when its record shows `skipped`** (finding 2).
   Recommended: compare only the tests that passed in the held record, so this case stops reading as a hole. That is a small
   `runner.py` change for a later brief.
3. **The `for-each-ref` key leaves out the config** that `%(upstream)` and `%(push)` read. Nothing in the repo uses them.
   Recommended: leave it, as now noted in `deps.py`.

What would change this: a `TRACE HOLE` in a nightly `--all` on a test that is not `all_only`. That would be a real hole, and these probes
would be the first suspect.

## Findings

1. **The one `TRACE HOLE` is a cross-machine byte test, not a tracer hole.** The test is
   `tests/test_shoulder_demand.py::test_g7_two_builds_are_byte_identical_and_equal_the_committed_file`.
   - Its two builds on this PC agree with each other byte for byte.
   - Both differ from the committed `data/shoulder/demand.json` in 6 numbers, all residuals near machine epsilon, for example
     `difference_Nm` 4.440892099e-16 here against 2.498001805e-16 committed. `attest.json_differences` finds none beyond float noise
     (1e-9 relative, 1e-12 absolute).
   - The file was last committed at a1f561d (memo 96c's session), not on this PC.
   - The sibling test `test_g7_the_committed_file_is_attested_or_a_fresh_build` passes, because it compares within float noise.
   - With main's `trace.py` swapped back in, on the same tree, `--all` fails this test identically. So it predates this branch and
     does not depend on the tracer.
   - CONVENTIONS section 7 promises byte identity on one platform and float-noise equality across platforms. This test demands byte
     identity with a file from another machine, so it contradicts that. I did not change it.
2. **The runner's hole report is too broad for `all_only` tests.** `runner.py` lines 235 to 239 flag any failure in a file whose
   record held. Before the run, the held record had this test as `skipped`, because outside `--all` it does not run. Yet
   `trace-holes.txt` says "it passed there". Every `all_only` build-twice test that fails under `--all` will be reported as a hole, and
   that dilutes the one signal `--all` exists for. I left it alone: it is outside the two holes.
3. **Where the new probes come from.** The same-tree comparison: main's tracer at 00e7ab6 swapped into this tree for one `--all`, then
   restored, with the new tracer's records put back. It covers all 199 files.

   | Added probes | Count | Source |
   |---|---|---|
   | `__pycache__` directories, True | 400 | `os.makedirs(d, exist_ok=True)` calls `os.path.isdir(d)` when `d` already exists; pytest's assertion rewriter does this for each package's cache directory |
   | `<name>.pkg`, False | 362 | `pkgutil.extend_path` tests each sys.path directory for a `.pkg` file |
   | `PATHEXT` variants, False | 144 | `shutil.which` with a test's own PATH (`secret-ish/chrome.BAT` and the like, in test_testkit) |
   | import candidates | 169 False, 23 True | `os.path.isfile` on `__init__.py` and the like, in 4 files (characterization_file, thread_hook, thread_csv, bias) |
   | other | 39 False, 37 True | directories tested with `isdir`: `sim/runs/<run>`, `cad/sidecars`, `docs/memos`, `docs/briefs`; and `matplotlibrc` in the repo root, False |

   - The `matplotlibrc` probe is a real dependency that main's tracer missed: a `matplotlibrc` in the root would change every plot.
   - The `__pycache__` probes were already recorded in the cloud, because on Linux `isdir` goes through `os.stat`. Windows now records
     the same.
   - They are True, so they can only cause a rerun, if someone deletes `__pycache__`, and never a stale reuse. On a fresh clone the
     first file creates the directory with no probe, so the records settle after one run.
   - The 2,448 lost probes are all False import candidates for `posix` and `posixpath`, 12 per file plus a few. The new tracer imports
     `posixpath` when it starts, before `sys.path` holds the repo's directories. A repo `posix.py` therefore could not shadow that
     import, so the probes are no longer real dependencies.
   - **0 probes changed value** on paths both tracers recorded.

## T1: the native os.path probes (commit a54201c)

- `trace.patch_os_path` wraps `isfile`, `isdir`, `exists`, `lexists`, `islink` and `isjunction` on `os.path`, `ntpath` and
  `posixpath`. It skips a function the module lacks (`isjunction` before 3.12) and one that is already wrapped. Each wrapper calls the
  real function and then `Recorder.path_probe`.
- **The reading: whether the path exists, not the function's answer.** The brief asked for this, and I chose it for the same reason:
  `deps.Tree.exists`, which checks records at selection, can only answer whether a name exists.
  - Suppose `isfile` on a directory were recorded as False. The selection would see the path exist and report "appeared" on every run,
    so the file would never be reused again.
  - All six functions answer True only for an existing path, so True is recorded as is. On False, the real `os.stat` decides for
    `isfile`, `isdir` and `exists`, which follow a link, and the real `os.lstat` for `lexists`, `islink` and `isjunction`.
  - The unwrapped functions are used, so nothing recurses.
- A file descriptor (`os.path.exists(fd)`) records nothing, as the stat probes already did.
- **The import probe goes in before the wrapper.** So the wrapper's own `import posixpath` is probed like any other import (the lost
  `posix` probes above).
- **Bound before installation.** Under the shim, the 75 modules loaded at start hold no unwrapped existence helper. The same holds for
  the 255 loaded after `import pytest`. The one exception is `ntpath`'s private `_path_isdevdrive`, behind `isdevdrive`, which is
  outside the list. A module that imports one of the six later (`from os.path import isfile`) gets the wrapper. No file under `tools`,
  `analysis`, `sim/scripts`, `tests` or `checks` imports from `os.path` by name, except the tracer itself.
- Tests, both written first and both failing before the change, in `tests/test_testkit.py`:
  - `test_the_os_path_and_pathlib_existence_functions_are_probes_recorded_with_whether_the_path_exists`. A traced child calls each of
    the six through `os.path`, and `exists`, `is_file`, `is_dir`, `is_symlink`, `is_junction` and `exists(follow_symlinks=False)` through
    `pathlib`. Each is called on a present file, a present directory and an absent path, 36 paths in all, each its own. The child also
    asserts that none of the 18 functions on `os.path`, `ntpath` and `posixpath` is left unwrapped. It failed with all 18 unwrapped.
  - `test_a_path_probe_through_a_descriptor_or_a_wrapped_function_called_twice_records_one_probe`.
  - The old test, `test_the_tracer_records_reads_writes_listings_and_existence_probes`, now passes.
- `fy test`: 199 files ran (the base key changed), 0 reused; 3514 passed, 14 failed, 25 skipped; 1218.8 s.

## T2: `git for-each-ref` (commit 0620685)

- `for-each-ref` is added to `deps.GIT_HEAD`. It is keyed like `rev-parse`, `log`, `show` and `rev-list`: HEAD, `symbolic-ref`,
  `show-ref` and the index.
- The fields it prints belong to objects that a ref's object id fixes, so `show-ref` covers them. The exceptions are `%(upstream)` and
  `%(push)`, which read the config. Nothing uses them, and `deps.py` says so (decision 3).
- CONVENTIONS section 7's list of keyed subcommands names it, in the same commit (rule 7).
- The test: the key ignores working-tree edits and an untracked file, and it moves for:
  - a new branch;
  - a commit;
  - a remote-tracking ref under `refs/remotes/origin/exp/`.
  Deleting that ref returns the key to its previous value, and a record of the command is traceable. The test failed on the old
  `deps.py` (key None).
- As the brief warned, the base key changed. `fy test` ran all 199 files: 3515 passed, 14 failed, 25 skipped; 1204.2 s.

## T3: `fy test --all` (commit 8427ca9 for CLAUDE.md)

- 3521 passed, 15 failed, 18 skipped in 199 files; 1223.1 s at 20 workers; one `TRACE HOLE` (finding 1).
- The 15 failures: main's 14 and the demand g7 test.
  - main's 14: test_bias ×2, characterization_file, drives_shoulder, shoulder_packaging, thread_csv, thread_hook, ui_graph ×3,
    ui_impact ×2, ui_why ×2.
  - Every one of them also failed under main's tracer.
- **The critical path is one file.** `test_shoulder_packaging.py` took 1219.6 s of the 1223.1 s at 20 workers; alone it takes far less.
  At 20 workers the suite's wall clock is that file's, so more workers would not shorten it.
- CLAUDE.md now gives "about 20 minutes on Joe's 32-logical-CPU PC with 20 workers (1223 s at memo 99)". The 6-CPU figure stays,
  labelled as the earlier machine.
- The commit's `fy test`: 31 files ran, of which 16 read CLAUDE.md, 12 failed at their last run and 3 are untraceable; 2983 tests in
  168 files were reused; 554 passed, 14 failed, 3 skipped; 191.5 s.

- `fy state`, with this memo staged: 33 files ran (539 tests) and 3015 tests in 166 files were reused; 3520 passed, 14 failed (main's
  14), 20 skipped; 196 s. The 3 untraceable files are unchanged: roadmap_refs_query, testkit_untraceable and thread_validate.

## Remaining holes

- **`os.access`, `os.path.ismount` and `os.path.isdevdrive`** are answered natively and are not wrapped. They were outside the brief's
  list. None is called anywhere in tools, analysis, sim/scripts, tests or checks (grep).
- **A path that changes type** (file to directory) at the same name keeps its existence, so a probe does not see it. That is inherent
  to `["p", path, exists]` and is the same for the stat probes. A read of the path is keyed by content (`dir` against a hash) and does
  see it.
- **A dangling symlink** is recorded as absent by `isfile`, `isdir` and `exists`, which follow it, but the selection sees its name in
  the directory listing. Such a file would rerun every time, never be reused stale. It is the same as before for the stat probes.
- **A function bound before the tracer starts.** None exists today (above). A `.pth` file that imported one early would keep the native
  function.
- **`for-each-ref --format=%(upstream)`/`%(push)`**: the config is not keyed (decision 3).

## My mistakes

- **My first T2 test expected the key to change when the remote-tracking ref was deleted.** Deleting it restores the earlier set of
  refs, so the key correctly returned to its earlier value. I corrected my own new test before committing, not an existing expectation.
  The test now asserts that the key returns to its earlier value.
- **My first old-against-new comparison**, on 5 files, put main's shim in the scratch directory. On `test_testkit.py` that inflated
  the differences, because the outer old tracer injects its own shim into the nested children. I replaced it with the same-tree `--all`
  comparison above, which cost a second `--all` of 1236 s.
- **This session ran in Joe's main checkout** on branch `claude/tracer-probes`, not a separate worktree. Joe started it there. Joe's
  `.fy-cache` holds the new tracer's records: I backed up the new tracer's records, ran `--all` with main's tracer, and restored them.

## Questions for Joe

1. Change the demand g7 byte test to compare the committed file within float noise (finding 1, decision 1)?
2. Brief the runner's trace-hole check to ignore tests skipped in the held record (finding 2)?
3. Merge `claude/tracer-probes`? `gh` is not logged in on this PC, so the branch is pushed only if you ask, and you open the PR.
