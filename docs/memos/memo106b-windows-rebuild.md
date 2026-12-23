STATE: base 214d509b64af | brief architecture sha256:4919c5693a8f, ariadne sha256:80f142218342 | snapshot sha256:933100a9c2a0 | tests 3590/3630 | dirty yes

# Memo 106b: memo 106's envelope rebuilt on Joe's PC (Windows)

## Decision summary

- **What it means for Freyja.** The PC rebuild matches the cloud's memo 106 build. Every number that matters is equal, and the few others differ only by computer rounding. Memo 106's three fixes hold on Windows: the arm consistency check passes, the upper arm's top stays at 38 mm, and the chest modules keep their pinned layout. The rebuilt files are committed. Two small things could not be finished. The cache could not be published, and two files give slightly different answers depending on which computer builds them.
- **Numbers that matter**, each beside memo 106's cloud value:
  - envelope gates **35 of 35** pass (cloud 35 of 35). Arm consistency **-0.734%** against its 1% limit (cloud -0.734%). Closure **-0.187%** against 0.5% (cloud -0.187%).
  - upper-arm top **38 mm**, length **293.81 mm** (cloud 38 / 293.81).
  - chest modules **13.0 mm** skin margin, pelvis modules **17.0 mm** (cloud 13.0 / 17.0; 5 mm needed).
  - fall room behind the back **56.38 mm**, worst cap 40 kN (cloud 56.38 / 40).
  - upper-arm lateral fall worst moment **678.82 N m** (cloud 678.82).
  - shoulder roll cable preload needed **284.0 N** against your 280 (cloud 284.0): still short, as known.
- **Decisions you took in this session:** commit the full Windows rebuild; let the fall-room test fixture follow the new hashes (your standing ruling); delete the old cache release only after this PR merges.
- **Decisions still open:**
  1. After you merge this PR: delete the cache release named in finding 1 and let a PC session push the new cache (recommended; you chose this ordering).
  2. One small brief to fix the three causes behind findings 1 to 3 (recommended): put the build's own settings in the cache label; break the contact-point tie the same way on every computer; keep round-off residuals out of the cross-computer comparison.
- **What would change this:** a cloud session that rebuilds the elbow clearance or the shoulder drive map will flip findings 2 and 3 back. That is expected until the brief in decision 2 lands, and it does not mean the model moved.

## Findings

1. **The new cache could not be published, because its label is the same as memo 104b's.**
   - `fy envelope cache push` refused (rc 1): "envelope-cache-3a4b5e4c3ca9 already holds a different cache for the same ledgers".
   - The key is built only from the ledgers' `inputs_sha256_12`, and they are byte-for-byte memo 104b's PC values (legs f269df2a27d2, trunk 6d12bde747a3, arms 797ac6f4cc83). Memo 106 changed build code (`arms.UPPER_ARM_TOP_MM`, `bodies.classify`), not inputs, so the key cannot move. Memo 104 finding 2 is the same class. The prompt expected a new tag.
   - I downloaded the release to scratch and compared it file by file. 9 of 10 files are byte-identical. `upper_arm_R.npz` differs: `region`, `sd` (72, 63, 186) → (72, 63, 187), `zweight` 186 → 187, `z_top` and `meta.joint_station_mm` 36 → 38, and a new `meta.girdle_highest_mm` 29.989. That is the 38 mm top and nothing else.
   - Main has memo 104b merged (PR #99), so main's committed ledgers point at this tag and its 36 mm content. Deleting it before this PR merges would leave main pulling a cache its outputs don't match. You chose to delete it after the merge. I did not touch the release.
   - Until then, a session on this branch that pulls the cache gets the 36 mm upper arm. The generators that record the upper-arm cache's sha256 stop on it (loudly, not silently).
2. **At 0 deg the elbow clearance's reported contact point depends on the computer; the clearance itself does not.**
   - `data/characterization/upper_arm_flexion_clearance.json` `/hardware_clearance/rows/0/binding_point_upper_arm_mm`: cloud (Linux) [-13.92, 8.09, -290.81], PC [-23.92, -7.91, -284.81]. `inner_separation_mm` is 50.0 in both. Every other row is equal.
   - Cause: `analysis/elbow_flexion_clearance.py` `measure()` takes `np.argmax` over the owner's voxels. At 0 deg the separation is exactly 2 × the 25 mm zone, so many voxels tie, and last-bit float noise in `map_coordinates` decides the index. The two answers differ by whole lattice steps (-10, -16, +6 mm).
   - Memo 104b (PC) has the same point as today, and memo 106 (cloud) has the other one. So memo 104b's "hardware binding points move up to 16 mm (row 0)", attributed there to tilt/k, was this platform flip.
   - Consequences: `test_elbow_flexion_clearance`'s rebuild test passes only on the platform that last wrote the file (the difference is beyond `attest.NOISE_REL`/`NOISE_ABS`). The thread's `work.upper-arm-characterization` consumes `/hardware_clearance/rows`, so its rework-queue hash flips with the platform too (18b5a9f82335 cloud → b11f1eee501a PC). The work item was already stale, so its status does not change.
   - Committed as the PC value (your decision).
3. **The shoulder drive map's power-balance residual depends on the computer.**
   - `data/drives/jnt.shoulder.json` `/checks/power_balance/max_relative`: cloud 1.25e-12, PC 4.4e-12 (same `at`: unloaded/52/roll_bowden/nominal). It is the worst round-off of the energy check, printed to 3 significant figures by `tools/drives/mapper.py`. The check's floor is 1e-12 W.
   - Nothing else in the file differs. Like finding 2, the difference (3.15e-12) is beyond `attest.NOISE_ABS` (1e-12), so `test_drives_shoulder`'s rebuild test passes only on the platform that wrote it. Committed as the PC value (your decision).
4. **One red outside the prompt's expected list: `test_fall_room::test_g5_every_other_value_is_unchanged`. Cause: hash leaves only, fixed by your standing ruling.**
   - `tests/fixtures/falls/room_pre_t1.json` held the cloud build's cache sha256 and ledger inputs hashes. 16 leaves differed: 12 `inputs_sha256_12`, 4 `sha256`, all in `zones/*/sources`. No number differed.
   - Your ruling (memos 96b and 97b D1, applied in 104b and 106) is that the fixture follows a regenerated `room.json` and keeps its own banner keys. With your go in this session I moved exactly those 16 leaves (editor, replace-all per hash, each hash's count checked first: 8 + 3 + 1 + 2 + 2). The banner `inputs` was left as it was. The test is green: 21 passed, 1 skipped.

## What changed, by class

Classes: **hash** (banner, inputs key, cache sha256 or byte count only), **noise** (a number within float noise: at most one unit of its last printed digit, or 1e-9 relative / 1e-12 absolute), **finding** (above).

| files | what moved | class |
|---|---|---|
| data/envelope/ ledgers, section tables (10 segments) | banner and `inputs_sha256_12` (Linux → Windows) | hash |
| data/envelope/ silhouettes (18 PNG) | bytes only; pixels identical (PIL difference empty) | hash |
| data/envelope/trunk_bodies.json, corridor/free/{abdomen,thorax}.yaml, free/thigh_R.yaml, examples/thigh_foreign/free/thigh_R.yaml | inputs hashes | hash |
| data/envelope/examples/*.out (5) | the `inputs` hash in the first line; LF (`git ls-files --eol`: i/lf w/lf) | hash |
| data/envelope/arm_bodies.json, leg_R_trial.json | 38 and 11 numbers, largest change 4.6e-13 | noise |
| data/shoulder/axis_search.json, demand.json, room.json, fall_arc.json | round-off residuals (largest 3.8e-13); thorax cache `bytes` 46061612 → 46061613 | noise, hash |
| data/falls/room.json, data/shoulder/packaging.json, yaw_room.json, yaw_elbow_room.json, data/characterization/upper_arm.json | cache sha256 and inputs hashes | hash |
| data/characterization/upper_arm_flexion_clearance.json | row 0 contact point | finding 2 |
| data/drives/jnt.shoulder.json | power-balance residual | finding 3 |
| tests/fixtures/falls/room_pre_t1.json | 16 hash leaves | finding 4 (your ruling) |
| thread/ derived, dossiers, graph.json, STATUS.md; roadmap/STATUS.md, state.json; docs/STATE.md | banners, hash prefixes in the rework queue; the state | hash; state |

Byte-identical to the cloud's files, so not in the commit: trunk_registration, trunk_joints, trunk_offsets, hip_registration, corridor_result and its registries, reservations_result and reserved/{pelvis,thorax}, sculpt_stance_statics, data/hip/hjc_lateral and hjc_ap, data/shoulder/yaw_concepts.

Not run, as the prompt says: `fy build`, `fy run`, `fy gait`, `fy sweep`, `fy runs`. The snapshot, model, runs and gait are untouched. Nothing was stamped and no record was set active.

## Tests (Joe's PC, 12 workers)

- `fy test`, before the fixture: ran 92 files; 1808 passed, 16 failed, 9 skipped; reused 1799 tests in 110 files; 401.7 s.
- `fy test`, after the fixture: ran 32 files; 526 passed, 15 failed, 4 skipped; reused 3087 tests in 170 files; 242.9 s.
- `fy state`: ran 14 files; 254 passed, 15 failed, 2 skipped; reused 3361 tests in 188 files; 234.8 s; tests 3590/3630.
- No trace hole. The untraceable files are the usual 3 (test_roadmap_refs_query, test_testkit_untraceable, test_thread_validate).

The 15 failures, in 11 files, are exactly the prompt's expected list:

| file | tests | class (memo 106) |
|---|---|---|
| test_yaw_room | 1 (G-A2 pinhole) | finding 5 |
| test_characterization_geometry | 1 (gg4 station 40) | finding 6 |
| test_agents_toy | 1 | k (the toy's fixed cylinder) |
| test_shoulder_packaging | 1 (g5, adr-0025 r_c 13.36) | known red |
| test_drives_shoulder | 1 (g6, 284.0 N against 280) | known red |
| test_characterization_file gf5, test_thread_csv, test_thread_hook, test_ui_graph, test_ui_impact, test_ui_why | 1, 1, 1, 3, 2, 2 | rework queue |

## Times (Joe's PC, 32 logical CPUs)

| step | s |
|---|---|
| wait-idle (once; CPU 4.5%) | 32.1 |
| envelope build / gates | 227.0 / 266.4 |
| trunk / trunk-joints / offsets / hip / corridor | 6.0 / 4.4 / 2.4 / 99.2 / 20.9 |
| free thigh_R / free thigh_foreign / reserve / the five .out examples | 33.7 / 35.0 / 24.4 / 5.2 |
| hjc_lateral / hjc_ap / sculpt_stance_statics / fall_room | 1.0 / 1.0 / 0.8 / 5.6 |
| shoulder axis_search / demand / room / fall_arc / packaging | 44.5 / 46.5 / 242.1 / 514.4 / 711.2 |
| elbow_flexion_clearance / yaw_room / yaw_elbow_room / yaw_concepts | 46.2 / 16.8 / 43.9 / 7.4 |
| characterize upper_arm / drive map jnt.shoulder | 1.9 / 1.5 |
| cache push (refused) / release download for finding 1 | 22.0 / 21 |
| fy test / fy test / fy state | 402.8 / 244.0 / 240.0 |

Envelope and analyses 2409 s (40 min); tests 887 s (15 min); 3371 s (about 56 minutes) of machine time in all, wait-idle, push and download included.

## My mistakes

- My first comparison script counted a cache file's byte count and a round-off residual as plain numbers. It flagged `room.json` as "moved by 1" until I listed the leaves: it was the thorax cache's `bytes`. I reclassified cache byte counts as hash-class before using its output. The residual in finding 3 stays a finding by the prompt's rule.
- The same script reads hex tokens of 8 or more characters as hashes. The thread's status lines print 6-character prefixes, so it flagged them. I read those diffs by hand: hash prefixes only.

## Questions for Joe

1. After merging this PR: delete the release `envelope-cache-3a4b5e4c3ca9` and run `fy envelope cache push` from the PC (recommended; your ordering)?
2. Brief one small fix for findings 1 to 3 (recommended): the cache key carries the build's own settings (at least `UPPER_ARM_TOP_MM` and the build code's hash); `measure()` breaks ties deterministically (for example the lowest index among values within 1e-9 of the maximum); and residual fields such as `power_balance.max_relative` are rounded to an order of magnitude or left out of the cross-platform comparison?
