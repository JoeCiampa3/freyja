# Memo 135: loose-ends bundle 2

STATE: base 882a9d0b3f2d | brief architecture sha256:1b95d98f2eda, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4328/4407 | dirty no

## Decision summary

- **What this is.** Thirteen small fixes in one pull request, most of them in the test runner. No model, sheet, tolerance or geometry value changed, and no result moved. For Freyja it means a cloud session that restarts, or is stopped halfway, keeps the test results it already has.
- **A restarted session** now runs 10 files and reuses 232, in **42 s**. Before, it ran every file again: 4910 s in this session's full run, 4949 s at memo 116.
- **A run stopped halfway** keeps every file that had finished. Before, it kept none (memo 122 lost two 1480 s files that way).
- **The full run**: 4328 passed, 2 failed, 77 skipped, 5 expected failures, in 242 files and 4910 s (82 minutes, 4 CPUs). The 2 failures are the known top-bar width test, which fails on the cloud's fonts (4 and 8 pixels over) and is not from this change.
- **Three envelope files** (`trunk_offsets`, `column_result`, `hip_registration`) now name their inputs. All three were rebuilt in the cloud and every number came out identical to the committed one.
- **One stale label found.** `column_result.json` quoted an older spine column (`3836b301d981` against today's `5598ec087255`). The space it reserves was already right, so nothing built on it is wrong.
- **Your list.** The bundle left these alone. My pick for each:
  1. *`bodyplan/allowances.yaml` has out-of-date skin volumes for 5 of 7 body segments.* Recommended: let the next Harmonia thread compute the skin mass from the ledgers, so it cannot go stale again.
  2. *Your Windows username is in three old files.* The repository is public, so anyone can read it. Recommended: replace it in the three files and accept that the git history still has it.
  3. *`CONVENTIONS.md` says experiments never sit on main, but three spine goals (281 files) do, and the spine model is built from one.* Recommended: change the rule to "read-only once the goal's pull request merges".
  4. *Six scripts that nothing refers to* (last touched October 2026). Recommended: delete them; git keeps them.
  5. *The "Current Ariadne brief" line in `CLAUDE.md` names the actuator map brief, finished at PR 88.* Recommended: point it at the next Ariadne brief when you pick one. "none" breaks `fy state` today.
  6. *Memo 134 holds two folder paths from your PC, and memo 131's summary has a heading the app does not read.* Recommended: allow a one-line fix to each.
- **What would change this.** The hang fix is a watchdog, not a cure: I could not reproduce the Windows hang in the cloud, so its cause is not proven. If a run on your PC still hangs for more than about 10 s after a worker dies, the fix is wrong.

## What was fixed

| Item | What was wrong | Now | Saves |
|---|---|---|---|
| 1 | A run wrote its records once, at the end | Each file's record is written to `.fy-cache/deps.d/` (and to the shared folder) as it finishes, and merged at the end | every finished file of a stopped run |
| 2 | Records were keyed on `PATH`, which holds a random folder per cloud session | That folder (`/.claude/rm-guard/`) is left out of the key | a full run per new session |
| 3 | Records were keyed on the time stamp of `/dev/null`, new at every container start | A device is keyed by its type and number, `/proc` and `/sys` files by the word "kernel" | a full run per restart |
| 4 | A test file killed from outside read "ok ... no tests" | "FAILED ... ended without a report (exit N)", and it runs again next time | a false green |
| 5 | A dead worker process could hang `tools/parallel` for good | The map ends with an error within about 10 s (finding 2) | a hung night |
| 6 | `fy test --help` ran the suite | It prints help | a full run by accident |
| 7 | One testkit test used Python 3.12 functions | Guarded, so the secondary PC's 3.11 passes | a known red |
| 8 | `fy state` listed 4 of the 5 expected failures | It follows named markers and lists 5 | |
| 9 | `yaw_room.py` and `shoulder_fall_arc.py` held typed copies of ledger lengths | They read the ledger. Values unchanged (185.9, 176.4, 166.9 mm) | |
| 10 | `ankle_gain.py` held its own copy of the axis turn | It uses `registry.ISB_TO_SEGMENT`; bit for bit equal on 200 random vectors | |
| 11 | `reference_densities.json` said its edition and page were blank | The note matches the file | |
| 12 | Three envelope reports did not name their inputs | `inputs` and `input_files`, by `tools/envelope/provenance.py` | |
| 13 | `CLAUDE.md`'s timings and untraceable count were old | Updated from memos 126c, 132, 134 and this run; nothing else in the file changed | |
| extra | With shared results on, the runner read up to 8 old records per file before its first test | It reads the newest, and stops at the first that holds | from over 120 s to 41 s (222 files) |

## Findings

1. **`/dev/null` was not the only restart trap.** Of the newest shared records, 226 were keyed on one `/dev/null` time stamp and 76 also on `/proc/cpuinfo`'s, which changes the same way. Fixing only the reported one would have left those 76 files running again after every restart.
2. **The hang does not reproduce on Linux.** In 12 trials with a killed worker, Python's own pool raised its error every time. So `tools/parallel` now watches from outside: when a worker process is gone and the pool has not said so within `LOST_GRACE_S`, it gives up with the same error. The scripts under `sim/scripts/` that use Python's pool directly were left alone.
3. **`column_result.json` was stale in one field**, the `spine_column` hash above. `reserved/thorax.yaml` and `reserved/abdomen.yaml` are byte-identical after the rebuild. A test now compares the two hashes.
4. **The envelope builds match across machines here.** `trunk_offsets.json` and `hip_registration.json`, committed from Windows, rebuilt byte for byte in the cloud, new keys aside. The hip report takes about 12 minutes on 4 CPUs.
5. **The change resets every record once.** `tools/testkit/` is an input of all of them, so each machine's first `fy test` after the merge runs every file.

6. **The restart, measured.** After the full run I gave `/dev/null` a new time stamp and swapped the session's random `PATH` folder, which is what a restart does, and ran `fy test` on an unchanged tree. It reused 232 files (4185 tests, 14190 s of test time) and ran 10: the 9 it can never reuse and the known red. This was a simulation; the container itself did not restart during the work.
7. **The cloud cannot trace 9 files, the PC 7.** The nine: `test_landmark_picker`, `test_roadmap_viewer`, `test_roadmap_viewer_ui`, `test_spine_machine`, `test_spine_view`, `test_testkit_share`, `test_testkit_untraceable`, `test_thread_validate`, `test_ui_harmonia`. Most start a browser or Node. They cost seconds.
8. **The full cloud run is bound by three files.** `test_envelope_arm_independence*` took about 2850 s each, side by side, before most other files could start. That is where any further speed-up is.

## Values chosen

- `POLL_S` = 1.0 s: how often `tools/parallel` looks for a lost worker. Its cost is one process check per second.
- `LOST_GRACE_S` = 10 s: how long the pool may take to report a lost worker itself. The pool answered at once in all 12 trials, so 10 s only has to be clearly longer than a loaded machine's delay. It is a guess, not a measurement.

## My mistakes

- I started the full run before noticing it sat silent for two minutes. I stopped it before any test ran, found the slow shared-record reading, fixed it and started again.
- My first `fy state` ran with the system Python instead of the repo's, so some test files failed for missing packages (11 failures and 25 errors in all). The second run, with the right Python, is the one in `docs/STATE.md`.
- I first left the snapshot out of the new freshness test, which would have let a report go stale after a sheet edit without a failure. It is in now, as in `test_envelope_product_hashes.py`.
- I started the hip rebuild once before the code that stamps it existed, and had to run it again.

## Left open

- **PC pass** (prompt `loose-ends/pc-prompt-memo135b.md` in the project files, memo 135b): the last four envelope files without input keys (`leg_R_trial`, `v2_prediction`, `v2_check`, `sculpt_attribution`), whose generators need the MakeHuman targets, and a stop-and-restart check of the runner on Windows. Not urgent.
- Not checked: the shared records on Windows, and Python 3.11 beyond the four testkit tests that touch the changed code.
