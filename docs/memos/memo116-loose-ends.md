STATE: base 150ad1a1b8aa | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3820/3892 | dirty no (cloud, 4 CPUs; fy state ran with this memo staged)

# Memo 116: the loose-ends bundle

Prompt: the coordinator's loose-ends dispatch of 2026-12-13 (Hephaestus, Architecture and Ariadne, cloud, Opus), the item list Joe keeps in
project memory. Branch `claude/project-thread-jefp3w` from main at cb71ca9. One `fy test` for the whole bundle, as Joe asked for loose ends.

## Decision summary

- **What it means for Freyja.** Housekeeping only: no design number moved except one contact point that was being chosen by computer
  rounding. Nine of the ten queued items are done; one (the envelope files' missing hash keys) is deferred with a reason.
- **What changed, in plain words.**
  - Your clone path is out of the workbench README (the repo is public).
  - Five tests that compared a fresh build with the committed file byte for byte now accept float noise, as demand g7 already did.
  - A clean `fy test --all` now clears the old trace-holes file.
  - The envelope cache's release name now changes when the build writes different ledger values, not only when inputs change. That
    fixes memo 106b's refused push.
  - The elbow's binding point at 0 deg no longer depends on which computer builds it.
  - Harmonia's spine subject is `sys.spine`; the old corridor command and its files are deleted.
  - CLAUDE.md lists `fy thread index-check` and memo 99b's measured memo-only time.
- **Numbers that matter**, each beside its reference:
  - `fy test`: **0 failed** after one fix; the full pass ran all 219 files, **3819 passed, 1 failed**, 4949 s (memo 115's cloud state:
    3819/3891, 0 failed). The one red was a stale hash in a generated file my elbow fix moved; rebuilt, then green.
  - Elbow row 0 binding point: **[-47.9, -17.91, -256.42] mm** (main [-39.9, -5.91, -268.42]); inner separation still **50.0 mm**.
  - Cache key on main: **a7afe1727753** (was 4d0cae31273a); cache bytes unchanged (266.8 MB, 10 files).
  - Harmonia board: **288 plans, 0 clear / 88 tight / 200 over** (unchanged); every plan id moves, no value moves.
- **Decisions for you.**
  1. After merging: run the PC prompt (`/mnt/project-files/loose-ends/pc-prompt-memo116b.md`): push the cache under the new name, check the
     elbow point on Windows, `fy test`. Recommended: yes, soon, because a fresh cloud session cannot pull the cache on main until the push.
  2. The two "Current brief" lines in CLAUDE.md still name finished briefs. Recommended: name the next brief when you write one, and
     until then leave them (a "none" would break `fy state`).
  3. Your username is still in git history and in three old docs (finding 9). Recommended: leave it; removing it from the tip does not
     remove it from the public history.
  4. The seven envelope JSONs without hash keys. Recommended: one small brief later, run on the PC (finding 8).
- **What would change this.** The PC build of the elbow file giving a different row 0 point (the tie-break would then not be
  platform-proof), or a yaw room file failing its float-noise comparison on Windows (finding 3).

## Findings

1. **The envelope cache key is the ledgers' bytes now; main's key moves and must be pushed from the PC.**
   - `tools/envelope/cachepub.py`: the key hashes each committed ledger's sha256 (CRLF read as LF), not only its `inputs_sha256_12`.
     The ledger holds its inputs hash, so the key moves whenever the old one did, and also when build code changes a ledger value.
     Memo 106's 38 mm top moved upper_arm_R.yaml's `length_mm` 291.81 to 293.81 and 6 radii under unchanged inputs: the new key would
     have moved there, and push would not have refused.
   - Limit: a build change that moves the cache and leaves every ledger byte-identical still keeps the key. The analyses' own check of
     each cache file's sha256 catches that one loudly.
   - Main's key: 4d0cae31273a to **a7afe1727753**, with the cache unchanged. I tried `fy envelope cache push` from the cloud; auto mode
     blocked it (a public release). The PC prompt pushes it. The old release must stay: older commits pull it.
2. **The elbow clearance's binding point is no longer chosen by rounding (memo 106b finding 2).**
   - `measure()` took `np.argmax` over many voxels that tie at 0 deg, so last-bit noise picked the point and Linux and Windows differed
     by whole voxels. It now takes the lowest index among values within float noise of the maximum, using attest's existing bounds
     (NOISE_REL 1e-9 relative, NOISE_ABS 1e-12 mm). **No new tolerance.**
   - Rebuilt on Linux: only `/hardware_clearance/rows/0/binding_point_upper_arm_mm` moves, [-39.9, -5.91, -268.42] to
     **[-47.9, -17.91, -256.42]**. `inner_separation_mm` stays 50.0; every other row is equal. The old code on Linux rebuilt main's file
     byte for byte, so the move is the tie-break alone. The point is arbitrary inside the tie (any of the tied voxels binds equally);
     what matters is that both machines now pick the same one. The PC prompt checks that.
   - Reader: the thread's `work.upper-arm-characterization` consumes `/hardware_clearance/rows`, so its rework hash moves once more.
   - Memo 106b finding 3 (the drive map's power-balance residual) was already fixed by memo 111 (`mapper.decade` writes 1e-12). One
     residue: the same field's `at` names the worst sample of a round-off residual and can still differ between machines (it was
     unloaded/52 at memo 106b, unloaded/53 now). Not fixed; reported.
3. **Five determinism tests now compare with the committed file within float noise (memo 99b decision 1).**
   - shoulder_rerun ga6, yaw_concepts gb4, yaw_elbow_room, yaw_room ga5 (all `--all` only), and fall_room g3's committed-output test.
     Two builds are still compared byte for byte. The committed file goes through the new `testkit.differences_from_committed`
     (attest.json_differences). **No new tolerance.**
   - Evidence: with one float bumped in its last digit in the committed yaw_concepts.json (12253.11389781743 to ...44) and room.json
     (192.470091884 to ...885), the tests passed; the old `a == committed` could not have.
   - **Limit:** yaw_room.json and yaw_elbow_room.json round to 6 decimals (e.g. 268.422126). A cross-platform flip of that last digit is
     about 4e-9 relative, beyond NOISE_REL, so those two can still fail on a file written on the other OS. I did not widen the bound
     (rule 3). The PC prompt runs them on Windows against the committed files.
4. **A clean `fy test --all` removes `.fy-cache/trace-holes.txt` as it starts (memo 99b decision 2).** Written again only when that run
   finds a hole. CONVENTIONS section 7 says so.
5. **Harmonia: `sys.spine-modules` is `sys.spine`, its splits `sp.spine.*` (memo 115 decision 2).** `fy bodyplan build`: 288 plans,
   0 clear / 88 tight / 200 over / 0 blocked, as before. Plan ids hash the split ids, so all move; no plan's values move. Eight plans
   (ranks 237 to 244) swap places with an exact-tie partner, because a tie is ordered by id. No other file names a plan id.
6. **The spine corridor is deleted (memo 115 decision 3).** `fy envelope corridor`, `tools/envelope/corridor.py`,
   `data/envelope/corridor/` (4 files), `corridor_result.json` and its test file. Its one remaining reader, `fy envelope trunk-joints`,
   quoted the sweep's best d (-25 mm): that key is dropped from `trunk_joints.json` (one line, nothing else moved) and from the trunk
   view. `sculpt_stance_statics.json` hashes trunk_joints.json, so its inputs hash moved (a295e3fddb50 to 2e8aba751404), no value.
   Left as history: decision 0040 and roadmap node `rm.v1-trunk-offset-decided` cite `corridor_result.json`.
7. **Audit 2 carry-overs done:** the absolute path (rank 5, first, as asked); the workbench's own model-to-ISB turn now uses
   `registry.ISB_TO_SEGMENT` (rank 10; `fy cad workbench` rewrote nothing, 15 points within 3.41e-13 mm); `DEG` in
   arm_speed_sources is `units.RAD_PER_DEG` (rank 12; output byte-identical); CLAUDE.md's memo-only timing is memo 99b's measured
   33 files / 160.2 s (rank 8). `fy thread index-check` is in CLAUDE.md's command list.
8. **Deferred: the envelope JSONs without `inputs` or `generated_by` (audit ranks 1 and 2).** Seven files now (corridor_result and
   reservations_result are gone; column_result.json, new in memo 115, joins): hip_registration, trunk_offsets, column_result (no
   `inputs`); leg_R_trial, v2_prediction (neither); v2_check, sculpt_attribution (no `generated_by`). A correct `inputs` needs each
   writer's read set declared (the `thread.inputs` pattern), and four cannot be rebuilt here: leg_R_trial is a gates product that
   differs by platform, and the three MakeHuman files need the targets cache, which is not in the repo. A hash that misses a read is
   worse than none, so I did not guess. Recommended: one small brief, PC side.
9. **Not done: the "Current brief" lines (audit rank 9).** `fy state`, the home page and the library parse a backticked path on them,
   so "none" would fail `fy state` (tests/test_state.py). Left for Joe.
10. **The username in tracked files.** Fixed in `cad/workbench/README.md`. Still present: git history (the README since 43438cc),
    `docs/audits/audit2-open-carryovers.md` (it quotes the line), `docs/memos/memo98b-agent-team-part-b.md:59`,
    `docs/memos/memo46-rerun-plan-and-xfail-listing.md:20` and `docs/briefs/ariadne/shoulder-fall-arc-brief.md:177` (briefs are yours
    to edit). Memos are records, so I left them.

## Tests

- The bundle changed `tools/testkit/`, which is in every record's shared key, so nothing could be reused: the one `fy test` ran all 219
  files fresh (cloud, 4 CPUs, 2 at a time, FY_SHARE_DIR set): **3819 passed, 1 failed, 72 skipped, 5 xfailed; 4949.1 s.**
- The red: `test_characterization_file::test_gf2_the_committed_file_equals_a_fresh_build`. `data/characterization/upper_arm.json`
  hashes the elbow clearance file, so finding 2 left it stale. `fy characterize upper_arm` moved only its `inputs`
  (98cb88c666dc to 4251fe99363e); committed.
- The second `fy test`: **36 files ran, 558 passed, 3 skipped, 2 xfailed, 0 failed; 3334 tests in 183 files reused; 358.5 s.**
- The `--all`-only tests changed in finding 3 were run untraced with FY_TEST_ALL=1: yaw_room ga5, yaw_elbow_room, shoulder_rerun ga6
  passed (124.9 s); yaw_concepts gb4 and the four fall_room g3 tests passed against perturbed committed files (6.8 s, 10.0 s).
- Each commit names its own test file run (test first: each new test failed before its change).
- `fy state` with this memo staged: 29 files ran (434 passed, 1 skipped, 0 failed) and 3462 tests in 190 files were reused; 119.4 s. Its first run red only on
  `test_ui_library` g_c3, because this memo's STATE line was still a placeholder; fixed, and the rerun is the line above.

## Tolerances

None chosen. The tie bound in finding 2 and the noise comparison in finding 3 are attest's NOISE_REL 1e-9 and NOISE_ABS 1e-12, set at
memo 91 and already used by `rebuild_or_attest`.

## My own mistakes

- I first wrote "none" into the two "Current brief" lines, then found that `fy state` parses a backticked path there and reverted it
  before committing.
- My first noise demonstration bumped a 6-decimal value in yaw_room.json (268.422126 to ...127): that is beyond the noise bound, not
  noise. It is what showed me finding 3's limit; the evidence quoted uses only files that print 12 or more digits.
- I committed each item with its own test file run and ran `fy test` once at the end, not before every commit (CLAUDE.md rule 1), because
  Joe asked for one test pass for the bundle. The testkit change resets every record, so per-commit runs would each have been full runs.

## Questions for Joe

1. Run the PC prompt after merging (cache push, elbow point, yaw rooms, `fy test`)?
2. Leave the "Current brief" lines until you name a brief?
3. Leave the username in history and the three old docs?
4. A small PC brief for the seven envelope JSONs' hash keys, later?
