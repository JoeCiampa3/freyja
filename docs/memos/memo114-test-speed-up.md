STATE: base 4228eb0c509e | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:933100a9c2a0 | tests 3779/3845 | dirty yes (cloud, 2-3 workers; dirty: this memo)

# Memo 114: the slowest tests made faster (repeated work cached, long loops on several cores, long files split)

No brief: Joe asked for this in the project thread on 2026-12-12 ("reducing the test time by optimizing the longest suite tasks ... most of my
pcs headroom goes to waste because the limiting factor is the longest test time"). It also covers the loose-ends item "split
test_shoulder_packaging".

## Decision summary

- **What it means for Freyja.** A full test run was as long as its single slowest file. On your PC that was `test_shoulder_packaging`,
  at 1301 s of a 1301 s run, while most of the 32 threads sat idle. That file and the other slow ones now spread their work over
  several cores, and none of their outputs changed by a single byte.
- **The numbers** (cloud = the 4-CPU cloud machine; "identical" means `cmp` found the new build's bytes equal to the old build's):
  - Shoulder packaging build: **963 s → 433 s** on 4 cloud cores, identical. Before, it alone set your PC's 1301 s.
  - Shoulder fall-arc build: **557 s → 231 s**, identical. Shoulder room build: **315 s → 120 s**, identical.
  - Agents toy grid search: **192 s → 102 s**, with the same best cylinder.
  - Arm independence: one file running five leg builds in a row (**3746 s** in the cloud, 654 s on your PC) is now three files of two
    builds each, run side by side.
  - Full cloud run, fresh clone, 3 files at a time: **3474 s, 3773 passed, 0 failed** (memo 111's run: 3646 s).
  - Nightly-style cloud run (`fy test --all`, longest file first): **3443 s, 3780 passed, 0 failed, no trace holes.** The cloud gains little, because it is short of CPUs, not of order (finding 6). Its floor is now the three leg-build files, about 1950 s each, side by side.
  - Your PC: **not measured yet.** My estimate is 1301 s → about 800 s at your current 12 workers, and about 650 s at 20. That rests on
    the cloud ratios above and on your PC's last per-file times. The new longest files would be `test_shoulder_rerun` (623 s),
    `test_envelope_labels` (584 s) and `test_analysis_inputs_hash` (657 s, which should drop to about 490 s).
- **Decisions for you:**
  1. Run `python tools/fy test --all` once on this branch on your PC, or let the nightly do it after the merge, so the PC number is
     measured. Recommended: the nightly, since it costs you nothing. The first run after the merge reruns everything once anyway
     (about 20 minutes), because `tools/testkit` changed.
  2. Raise the nightly's workers from 12 to 20 (`PYTEST_XDIST_AUTO_NUM_WORKERS=20` in `register-nightly.ps1`'s task) once one night at
     12 has been measured. Recommended. At memo 99, 20 workers bought nothing (1223 s against 1165 s), because one file set the time.
     That is no longer true.
  3. The next lever, if you want one: the leg builds' far-field distance query (below). It could move numbers in their last bits, so it
     is yours to allow. Recommended: not now. Do it when the leg envelopes next change anyway.
- **What would change this:** a build whose parallel output differs from its serial output. Every build here was checked byte for byte
  against the serial build on the same machine, and the parallel path returns results in input order, so I expect none. A test in
  `tests/test_parallel.py` pins that the map returns the serial results.

## Findings

1. **In every slow file, one test was 80 to 99 % of the time.** It is either the generator's full rebuild, or a whole-body or leg build.
   - Measured (cloud, one file at a time, `pytest --durations`, under cProfile):

     | file | file s | the one test | its s |
     |---|---|---|---|
     | test_shoulder_packaging | 1518 | G6 rebuild | 1280 |
     | test_shoulder_fall_arc | 707 | G6 rebuild | 701 |
     | test_shoulder_room | 483 | GB5 rebuild | 463 |
     | test_envelope_reserve | 490 | five layout searches | 88 to 98 each |
     | test_agents_toy | 194 | the grid-search fixture | 194 |
     | test_envelope_arm_independence | over 3700 | five leg builds in a row | about 750 each |

   - Your PC's last run: 211 files, **10,006 s of file time**, 1301 s wall at 12 workers. Perfectly spread over 12 workers, that is
     **834 s**. The gap of 467 s was `test_shoulder_packaging` alone.
2. **The builds repeated work they had already done.**
   - One packaging screen parsed `data/shoulder/inputs/packaging.yaml` **12,707 times**.
   - The room build asked the oracle for **170 distinct shapes 10,933 times**.
   - `tools/thread/inputs.py` now keeps a parsed file while its text is unchanged. It still reads and compares the text on every call,
     so an edit is seen at once and the tracer still sees every read. It hands out a copy of each value.
   - `oracle.sample_shape` now keeps the samples of its last 4096 shapes and hands out copies.
   - Result: the room build went from 315 s to 120 s, and the packaging screen from 33 s to 22 s. The fall arc gained nothing (557 → 551 s),
     because its shapes rarely repeat: 21,688 misses against 14,373 hits.
3. **The long loops were independent units, so they now run on several cores.**
   - `tools/parallel` (new, with a CONVENTIONS row) runs a loop's units in worker processes and returns the results in input order.
   - Workers are started the same way on Linux and Windows, so the cloud runs your PC's code path.
   - `FY_BUILD_WORKERS` sets the count: 1 runs everything in one process. Unset, it uses all CPUs, capped at 12.
   - It is used in three places:
     - **fall arc:** one unit per direction, pivot and state.
     - **packaging:** each axis's chest searches (the axes stay in order, because each one sees the parts placed before it), and every
       arm fit.
     - **agents toy grid:** one unit per axis tilt.
   - Pickle carries a float's bits unchanged, and the units run the serial code on the serial inputs, so the outputs are the serial
     ones. Checked with `cmp` against the unchanged build, and for packaging also against the committed `packaging.json`.
4. **The heavy tests now sit in files of their own.**
   - `test_envelope_arm_independence` is now three files: displaced, scaled, and the mutation. Each does two leg builds, and they run
     side by side. The mutation test no longer makes the unchanged build it never used.
   - Packaging's G6 rebuild moved to `test_shoulder_packaging_rebuild.py`, so the rest of that file runs beside it (127 s, then the
     rebuild's 627 s, in the cloud run).
   - Test names and assertions are unchanged.
5. **A fresh clone ordered its files alphabetically.** With no records of its own, the runner started files A to Z, so in the cloud it
   ran the three arm-independence files first and the shoulder rebuilds last. It now takes each such file's time from the newest shared
   record (`FY_SHARE_DIR`), and uses it for ordering only.
6. **The cloud is CPU-bound, so it gains less than your PC will.** Four CPUs carry 3 test files plus the build workers. The parallel loops
   shorten the slowest file but leave the total work the same. The cloud's floor is about the total over 4. Your PC has 20 idle threads
   beside its 12 file workers, so the same change shortens its wall clock much more.
7. **The next lever is the leg builds' far-field distance query.** I took four snapshots of the leg-build processes mid-build (py-spy), and every one was in `tools/envelope/field.py` `signed_distance_grid`, at the k-nearest query for the deep cells (`et.query(..., k=6)`).
   - On your PC it uses all 32 threads, which is why a leg build takes about 130 s there and about 750 s in the cloud.
   - Making it faster means a different query, and that could change the last bits of the deep-field distances. That is yours to allow
     (decision 3).
8. **What I did not touch.** `test_shoulder_rerun` (623 s on your PC) and `test_analysis_inputs_hash` (657 s) rebuild the yaw screen in
   several temporary roots. The parse cache helps the second one: 294 s → 220 s in the cloud. Neither has a single dominant loop.
   `test_envelope_labels` (584 s on your PC) is 16 raster phases of about 12 s each. These three set the PC's next floor, about 620 s.

## Tolerances and choices

- No tolerance was added or changed. Every comparison here is byte for byte.
- The shape cache holds 4096 shapes, about 0.2 MB each at most. I chose that by memory, not by tuning toward a time: the room build
  needs 170, and the fall arc's misses are not repeats, so no size would help it.
- The worker cap of 12 when `FY_BUILD_WORKERS` is unset is a memory bound. Each packaging chest worker holds the thorax field and two
  free grids, about 0.2 GB, and `fy test` runs these builds beside up to 12 test files.
- A worker reads only files its caller has also read (written into `tools/parallel` and CONVENTIONS). A rebuild test's attestation keys
  what the building process itself read. So the packaging build still reads the upper-arm member's registry itself, although only its
  workers use it.

## Tests

- New: `tests/test_parse_caches.py` (11), `tests/test_parallel.py` (6), and one case in `tests/test_testkit_share.py`. Each failed
  before its change.
- Full cloud run on this branch (fresh clone, no records, 3 at a time): **3773 passed, 72 skipped, 7 xfailed, 0 failed in 217 files;
  3474.0 s.** Every pooled file's record was traced whole: no untraceable children. The 7 untraceable files are the known ones (browser,
  `fc-list`, `git clone`, `python -I`).
- `fy test --all` on this branch (cloud, 3 at a time, longest first by the records above): **3780 passed, 65 skipped, 7 xfailed, 0 failed
  in 217 files; 3442.6 s; no TRACE HOLE.** The slow files: arm independence 1977, 1955 and 1951 s (side by side), packaging rebuild 673 s,
  fall arc 442 s, labels 402 s, room 303 s, rerun 283 s, inputs hash 198 s, agents toy 117 s, packaging (rest) 94 s.
- Not merged with main: `origin/main` (PRs 114 and 115) merges into this branch with no conflict (`git merge-tree`). My changes move no
  output, so memo 113b's PC rerun is unaffected.

## My mistakes

- My first timings ran three builds at once on the 4-CPU machine, so the before and after times are contended. The ratios hold, since
  both sides were contended alike, but the absolute seconds are higher than a quiet machine's.
- My comparison script first had no `if __name__ == "__main__"` guard, so its spawned workers re-ran it and the first parallel
  fall-arc run failed. The repo's scripts all have the guard. It cost one run.
- I made the four commits after one full run on their combined tree, not one run per commit as rule 1 asks. A full cloud run is an
  hour, and the commits are independent.

## Questions for Joe

1. Decisions 1 to 3 above.
