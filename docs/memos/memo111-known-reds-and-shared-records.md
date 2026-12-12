STATE: base b8346a6a73b9 | brief architecture sha256:3b7929affb81, ariadne sha256:80f142218342 | snapshot sha256:933100a9c2a0 | tests 3692/3764 | dirty yes (cloud, 3 workers; dirty: this memo)

# Memo 111: the known red tests fixed or parked, and test results shared between cloud sessions

No brief: Joe asked for this in the project thread on 2026-12-11 ("fixing the causes behind those tests failing and sharing cache with
the cloud"), coming out of the "Shorten test timing" discussion. He chose on a decision card to park the design reds and fix the
stamp-state tests.

## Decision summary

- **What it means for the work.** `fy test` on this branch is green: 3692 passed, 0 failed, 7 parked. A red now means something new
  broke. On main, 17 tests in 12 files failed every run for reasons already known, and every one of those files reran on every pass.
- **A fresh cloud session now takes about 2 minutes to test, down from about 60.** In a brand-new clone of this branch, `fy test`
  reused 165 of 209 files from results an earlier cloud session had shared, and ran in **127 s**. A full run takes **3646 s** on the
  same 4-CPU machine. Everything heavy was reused: the arm-independence, shoulder and envelope files.
  The 44 files that still ran are small (408 s between them in a full run). They read git state that differs per clone, or they start a
  browser or a shell the tracer can't follow.
- **Where the 17 reds went** (full cloud run of main: 3306 s):
  - **9 tests in 6 files** failed only because `work.upper-arm-cad` and `work.upper-arm-characterization` haven't been restamped since
    the 38 mm and HJC changes. They now test the app and the thread on the real repo with those two items restamped in memory, or check
    the stamps against the rework queue. The queue itself is still reported where it was: "rework 2" in STATE and in `thread/STATUS.md`.
  - **5 design results are now strict xfails**, each naming you as owner, its removal condition and a review date of 2027-01-11, and
    all listed in STATE:
    - shoulder packaging r_c 13.36 mm against adr-0025's 8.68
    - roll preload: 284.01 N needed against the 280 N set
    - the yaw-room pinhole at 130 mm (22.32 against 24.49 mm)
    - the station-40 ray at exactly 34.00 mm
    - the agents toy cylinder 0.37 mm over
  - **1 cloud-only float red:** the drive map's power-balance residual is 4.4e-12 on Linux and 1.25e-12 on Windows. The map now writes
    its order of magnitude, 1e-11, which both machines reach.
  - **1 cloud environment red:** the cloud clones the repo shallow, so a memo's first-commit date comes out wrong. `fy test` now says so,
    and `git fetch --unshallow` fixes it.
- **Decisions for you:**
  1. Set `FY_SHARE_DIR=/mnt/project-files/fy-records` for cloud sessions (recommended). Without it nothing is shared. It can go in the
     cloud environment's variables (one line), or the coordinator can put it in each code thread's prompt.
  2. Add `git fetch --unshallow` to the cloud setup script, or to each code prompt (recommended).
  3. Stamp the two upper-arm work items once you've checked the moved values. Nothing fails until you do, but the rework queue stays at 2.
- **What would change this:** a cloud machine whose floating point differs from the one that recorded, such as a different CPU family.
  A byte-compare test could then pass on a borrowed result while it would fail fresh. Your PC's nightly `--all` doesn't cover the cloud.
  An occasional `fy test --all` in the cloud would.

## Findings

1. **The known reds came from four causes. None was a new fault.**
   - Measured on main, cloud, 3 workers: 208 files, 3306 s; 3657 passed, 17 failed in 12 files.
   - **Stamp state (9 tests, 6 files):** `test_characterization_file` gf5, `test_thread_csv` gs5, `test_thread_hook` (state line),
     `test_ui_graph` (3), `test_ui_impact` (2), `test_ui_why` (2). Each asserted that the live repo's work items are current. Every sheet
     propagation that moves an upper-arm address turns them red until you restamp. It has happened twice since memo 76.
   - **Design results (5):** the five strict xfails above. Memo 106 named all five.
   - **Platform float (1):** `test_drives_shoulder` g10, cloud only.
   - **Shallow clone (1):** `test_ui_library` memo date. It passed after `git fetch --unshallow`.
   - Cost: a red file reran on every pass. In the cloud with no attestations, `test_shoulder_packaging` alone took 1531 s of each pass,
     and `test_agents_toy` took 218 s.
2. **The stamp-state tests now test the code, not whether you've stamped.**
   - `tests/thread_help.py` `restamped()` loads the real thread with every stale work item restamped in memory, as `build.write_stamp`
     would write it, and serves the app's generated files from that build. Nothing is written.
   - The app tests use it, so they check the real thread in a known state.
   - `gs5` checks that every stamp mismatch is exactly a stale item's moved addresses, and that every other item is current.
   - The state-line test checks that the line reports the build's own rework count.
   - Once you stamp, `restamped()` has nothing to do and the tests read the repo as it is.
3. **The 5 design reds are strict xfails, as CONVENTIONS section 7 prescribes for a known failure.**
   - Each reason gives the measured number, the memo, the owner, what removes it and the review date.
   - Strict means that when the cause is fixed, the test passes, the suite fails, and the marker has to come off.
   - Parked tests count as reusable results, so `test_shoulder_packaging` no longer reruns on every pass.
4. **The drive map writes its power-balance residual as a decade.**
   - `mapper.decade()` gives the power of ten at or above the residual: 4.4e-12 and 1.25e-12 both give 1e-11.
   - `data/drives/jnt.shoulder.json` was regenerated. Only that field and its inputs hash changed.
   - G1 still compares it against 1e-9.
5. **Shared results (tools/testkit/share.py, CONVENTIONS section 7).**
   - With `FY_SHARE_DIR` set, `fy test` and `fy state` work in three steps.
     - First they adopt the shared attestations that still hold here.
     - Then, for each file their own records would run, they adopt the newest shared result that holds on this tree. That is the same
       rule a local result has to meet.
     - After a recorded run, they publish every passing result the tracer followed whole, and every attestation.
   - How the folder works:
     - One folder per platform and Python version (`linux-py3.13.18`).
     - Each file gzipped and stored under its own key, the 8 newest kept per test file.
     - 212 entries come to 6.0 MB.
   - A failing file is never published, so it runs in every clone.
   - The runner removes `FY_SHARE_DIR` from the test processes, so a test that starts its own runner can't reach the real folder.
6. **Three live trials, each a fresh clone with its own venv, found four portability gaps, all fixed.**
   - **Trial 1 adopted 0 of 201.** PATH resolved `python` to each clone's own venv, and listings held run litter (MuJoCo's log,
     bytecode caches). Fixed: an executable under the running Python's prefix is now keyed by its place in that prefix, and listings
     leave the litter out (`deps.RUN_LITTER`).
   - **Trial 2 adopted 152 of 209.** The checks' `last_run.json` showed up in listings, the attestation files weren't in place yet when
     the results were checked, and the shared attestations carried litter. Fixed: `LISTING_LITTER`, attestations adopted first, and a
     shared result leaves out the clone's own `.fy-cache/`.
   - **Trial 3 adopted 165 of 209 and ran in 127 s.** The 44 files that still ran:
     - 18 probe `.git/packed-refs`, which a `git clone` writes and the producing clone lacked. A clone the cloud harness makes may match.
     - 11 read or probe `checks/last_run.json`, which is written during the run.
     - 7 hit git state that differs per clone: HEAD, config, remote branches.
     - 8 are untraceable here: a browser, `fc-list`, `sh`, `python -I`.
   - Changing `tools/testkit` invalidates every result, by design. Each fix therefore cost a full 55 to 60 minute run, so the
     producing clone ran fy test four times.
7. **Windows results are never used on Linux, or the reverse.** The platform decides some outcomes and no key carries it, so sharing is
   between clones of one platform. Your PC keeps its own `.fy-cache` as before. The first `fy test` on the PC after this merge reruns
   everything once (about 20 minutes), because `tools/testkit` and the PATH key changed.

## Tests

- main, before: cloud, 3 workers, 3306 s; 3657 passed, 17 failed in 12 files, 73 skipped, 2 xfailed.
- This branch, final producing run (cloud, 3 workers, `FY_SHARE_DIR` set): ran 209 files, reused 0 (the base changed); 3692 passed,
  0 failed, 72 skipped, 7 xfailed; 3646 s.
- Trial 3 (fresh clone, `FY_SHARE_DIR` set): ran 44 files, reused 3158 tests in 165 files; 609 passed, 1 skipped, 3 xfailed; 127 s.
- `tests/test_testkit_share.py`: 16 cases, all passing; `test_testkit.py` and `test_testkit_untraceable.py`: 98 passed.
- `fy state` after merging main (the audit 2 file): ran 31 files, reused 3307 tests in 178 files; 463 passed, 1 skipped; 73 s.

## My mistakes

- My first producing run published results from the throwaway repositories that `test_testkit.py` and `test_state.py` build. Their
  runners inherited `FY_SHARE_DIR`, adopted from the real folder and wrote into it, and 3 tests failed. Fixed: the runner removes the
  variable from test processes, and a test pins that. I emptied the folder and published again. Cost: one 55-minute run.
- I tested sharing only in unit tests before the first live trial. Trial 1 adopted nothing. A live trial of a small subset first would
  have found the PATH and litter gaps an hour sooner.
- I wrote the listing-litter test after its fix, not before.
- One launch of a producing run started twice in the same clone. I killed both after 20 minutes and started again clean.
- The cloud machine restarted once and killed a run 40 minutes in.

## Questions for Joe

1. Set `FY_SHARE_DIR=/mnt/project-files/fy-records` for cloud sessions, in the environment or in each code prompt (recommended)?
2. Add `git fetch --unshallow` to the cloud setup script or the code prompts (recommended)?
3. Not in this PR, as the coordinator relayed: memo 99b's float-noise checks for five more byte-compare tests, and clearing the stale
   `trace-holes.txt`. Both are held for the loose-ends PR.
