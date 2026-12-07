STATE: base f0881b266d11 | brief architecture sha256:686e416885e1, ariadne sha256:5120f9bec732 | snapshot sha256:830c0525744a | tests 3245/3263 | dirty yes

`fy state` ran 27 files (450 passed, 8 failed, 1 skipped) and reused 2805 tests in 156 files, 167.2 s; over the whole suite 3245 passed, 8 failed, 10 skipped. The 8 failures are the rework queue, which waits on Joe's stamp (T4). Dirty: this memo, untracked when `fy state` ran, and `docs/STATE.md`, both committed with it.

# Memo 91: snapshot propagation (hip joint centre 87.8 mm, elbow flexion 157)

Brief: `docs/briefs/ariadne/snapshot-hip-elbow-propagation-brief.md`, sha256 5120f9bec732 (checked), on `claude/project-thread-kmadfb` (PR 82), on Joe's Windows machine, 6 logical CPUs.

## Decision summary

**Every stale output the brief named is regenerated, and so are nine envelope products it missed (finding 8); two historical files stay stale. The hip move changes almost nothing that matters, except where it should.** The two snapshot moves are adr-0039's HJC lateral, 92.43 → 87.8 mm (−4.63 mm per side), and elbow flexion 150 → 157.
- The shoulder, yaw, demand, packaging and flexion-clearance results are unchanged; only their hashes moved.
- The hip move shows where geometry says it should:
  - the hip's lateral skin distance in the pelvis frame: 71.22 → 75.85 mm (adr-0039 predicted 75.8);
  - the fall room to the HJC node: 66.22 → 70.85 mm;
  - the feet's spot distance: 134.86 → 125.60 mm;
  - gait hip ab/adduction torque p95: −3.9 to −4.2% (1.4 m/s right 90.4 → 86.6 N m; adr-0039 estimated about 5%).
- The elbow move changes the characterization's anatomical range (150 → 157) and the ROM sweep's elbow rows (speed 0.420 → 0.440 rad/s).

**Three generators mixed two registrations on the old envelope, and one did so silently.** That is the main finding. `shoulder_room`, `shoulder_fall_arc` and `fall_room` rerun the registration live from the snapshot but read envelope caches and reports built on the old one. On the old caches:
- shoulder_room moved 1054 room values by about 4.6 mm, and its gate G-B1 caught it;
- fall_room moved its stations by 4.63 mm, and nothing caught it. The cloud's "expected" fall-room changes (0.51 → −4.12, −3.44 → −8.07) were this artefact, not the hip.

Rebuilding the envelope (Joe's ruling) changed no geometry (7630 section cells, 0 changed; fields within 1.1e-13 mm) and made them consistent.

| Number | Now | Reference |
|---|---|---|
| Pelvis-frame lateral skin distance at the HJC plane | 75.85 mm | 71.22 before; adr-0039: 75.8 |
| Pelvis to thigh step at the hip (model-placed) | 11.97 mm, flag on | 16.60 before; adr-0039: 11.8; limit 5 |
| Right foot spot to left foot polygon | 0.125600 m | 0.134861 before (pin 0.1343) |
| Elbow ROM sweep reach | 155.43° | 148.5° before; limit 157 |
| Gait hip_aa torque p95, 1.4 m/s right | 86.6 N m (−4.2%) | 90.4 before; adr-0039: about −5% |
| `fy test` before push | 8 failed in 6 files, all the rework queue (41 files run, 2544 tests reused) | T0 `--all`: 20 files failing |

Decisions for Joe:
1. **Stamp `work.upper-arm-characterization`?** It is stale on 4 addresses: elbow_flexion 150 → 157, two arm-ledger hashes, and the fall room's shoulder sources (hashes only). The file's only value change is the anatomical range max 150 → 157. Recommend stamping. The 8 failing tests in 6 files go green when you do.
2. **adr-0045 D4 no longer matches the snapshot** (finding 5). It says the anatomical range is −4.7 to 150 (Soucie) and the mechanism reaches 7° past it. The sheet now gives 157 for both. Recommend an Amendments line, or restoring G91 to 150 if the edit was meant only for the mechanism.
3. **Merge PR 82** once 1 is decided. Until the stamp, 8 tests in 6 files fail on the rework queue alone; nothing else fails.
4. **The live-registration hazard** (finding 2): recommend a brief that makes each generator check that the cache's frame origin equals the live registration's, not only cache hash against ledger hash.

What would change the conclusion: a nonzero geometry difference in a future envelope rebuild, or a gait hip ab/adduction change far from adr-0039's ~5%.

## Findings

1. **The T0 trace hole is fixed by PR 83, and the records confirm it.** After this session's `fy test --all` (on 425c148 plus the CLAUDE.md line):
   - `tests/test_double_support.py`'s record in `.fy-cache/deps.json` lists `sim/models/freyja.xml` among its reads;
   - 81 of 183 records list the model;
   - 26 test files under `tests/` and `checks/` contain `from_xml_path`, and 24 of them record `sim/models/freyja.xml`. The other two load other models: test_foot_split a fixture built from the template, which it records, and test_testkit a temporary model outside the repo.

   No record from before PR 83 could hold on this tree, because PR 83 changed `tools/testkit/`, which is in every record's shared key. So this run could not have reported a hole through an old record. See finding 3 for why its TRACE HOLE output was lost anyway.
2. **Three generators mixed two registrations, and one did so silently.**
   - `shoulder_room`, `shoulder_fall_arc` and `fall_room` rerun the envelope registration live from `params/snapshot.csv` (`trial.make_registration` → `bodies.trunk_map`). They then combine its trunk shear with envelope caches, or with `hip_registration.json`, built on the old snapshot.
   - Their consistency check compares each cache's `inputs_sha256_12` with its ledger's. Both were old and equal, so the check passed.
   - On the old caches:
     - **shoulder_room** moved 1054 room values by +3.9 to +5.1 mm. G-B1 failed: the SJC's y against the ledger, −0.001 → +4.630 mm.
     - **fall_room** moved every station by +4.63 mm and `vertex_minus_ledger_mm` by −4.63 mm (hip 0.51 → −4.12, shoulder −3.44 → −8.07) with no test failing on the values. The brief's "expected, from the cloud run, so a match is not a finding" quoted exactly these numbers. They were this artefact, not the hip. (The brief also calls them the hip and knee rows; the second is the shoulder row.)
   - Neither result was committed. After the envelope rebuild (c062c07) and the hip report (d535d94), the stations and `vertex_minus_ledger_mm` are unchanged, and the room results are unchanged except the one real hip row.
   - Recommendation for a later brief: each generator that reruns the registration should check that the cache's `origin_xyz` (and the hip report's `origins_conformed_mm`) equals the live registration's. That check would have failed here at once.
3. **`fy test` crashes after the run when its stdout is redirected on Windows** (CONVENTIONS section 9 rule 9: a path Joe uses).
   - The child pytest writes `±` in cp1252 (byte 0xb1) to its log. `runner._report` reads the log as UTF-8 with `errors="replace"` and prints U+FFFD, and the redirected cp1252 stdout raises `UnicodeEncodeError`.
   - The records and `last-all.json` are written before `_report`, so they survive. The failure dump, the summary line, every `TRACE HOLE` line and `trace-holes.txt` are lost, and the exit code is 1 whatever the result.
   - It happened at T0, triggered by test_double_support's and test_envelope_joint_poses's `approx` messages. The nightly writes to `nightly.log` the same way and is exposed whenever a failure message holds a non-cp1252 character.
   - Workaround used for the final run: `PYTHONIOENCODING=utf-8`. Not fixed here; it belongs to the test-economy track.
4. **The pre-commit hook builds the thread from the working tree, not the index.** d535d94 committed thread outputs (the work item's derived file and dossier) that already reflected an unstaged regenerated `data/falls/room.json`. The next commit, 79ce0e4, made the two agree. A commit made with an unstaged input in the tree commits generated outputs that disagree with the committed inputs. That was also my mistake (see below).
5. **adr-0045 D4 no longer matches the snapshot.**
   - D4 gives the anatomical range as −4.7° to 150° "[source: snapshot elbow_extension and elbow_flexion, Soucie]". It gives the mechanism travel to 157° (Magermans), "7° past the model's flexion limit".
   - Since 2a301b9 the snapshot's elbow_flexion is 157 ('MuJoCo Reference'!G91, Magermans). So the model's limit, the anatomical range and the mechanism end are now all 157, and the characterization file's `rom/anatomical/max_deg` follows the snapshot to 157.
   - adr-0045 Consequences also say "The mechanism's 157° lies beyond the model's hinge limit". `tests/test_envelope_joint_poses.py::test_157_degrees_is_past_the_models_limit_and_is_posed_there_not_at_150` still passes, but its premise is false: 157 is the limit.
   - Either G91's edit was meant (and adr-0045 needs an Amendments line), or it was meant for the mechanism row only (and G91 goes back to 150). Joe's call.
6. **`fy state --no-run` does not report stale run records.** T3 assumed it does. STATE.md lists the latest run per scenario with no staleness. I compared each latest `summary.json`'s `model_sha256` with `params/snapshot.meta.json`: all three runs and the gait record were on 1ceee2452e18, and the model is 49c985993b8d. `ENVELOPE.md` does detect it: it excluded the old gait record as "stale, recorded for another model".
7. **`shoulder_fall_arc`'s `seam/at_s_mm` is ill-defined on a flat seam.**
   - 20 rows moved by 19.7 to 52.1 mm after the rebuild, with every `path_min_mm` and `rest_mm` unchanged.
   - Instrumented on the sideways c = 25, i = 0 rows: in each changed path all 190 to 255 seam samples lie within 5.3e-15 mm of the minimum, so the argmin (strict `<`, first occurrence) is decided by the envelope's 1e-13 mm rounding.
   - Committed as noise. A tie tolerance would make the field stable; that is the generator owner's change, not this brief's.
8. **The brief's output list missed nine envelope products that embed the rebuilt caches' hashes or the sheet's lateral.** The final plain `fy test` found the first seven: test_envelope_foreign's and test_envelope_occupancy_cli's committed-output tests failed on the thigh cache hash in five worked-example `.out` files and two free ledgers. I then swept every tracked file under `data/envelope/` that carries an inputs hash, and ran each generator into scratch before touching the real file:
   - regenerated, hash lines only: the 7 example outputs and `free/thigh_R.yaml` (9a3e63c), `corridor/free/{abdomen,thorax}.yaml` (001fde6);
   - regenerated by `fy envelope gates` (f0881b2): `leg_R_trial.json`, whose `sheet_checks/lateral_y_minus_dumas_times_k_mm` goes 3.3e-10 → 4.6307 mm (the departure from Dumas × k that `tests/test_envelope_register.py:29` already pins as adr-0039's) plus 17 float leaves within 3.6e-12; `arm_bodies.json` and `trunk_bodies.json`, the `inputs` hash 3de20198d2be → 5082ffd500dc, plus 8 float leaves within 2.6e-13 relative in the trunk file;
   - checked and current: `trunk_registration.json` (its hash recomputes to the committed de2d44ddecec; it reads only heights, the tilt and the Dumas landmarks); `reservations_result.json` and `reserved/*.yaml` (float noise ≤ 4.2e-14 relative, no hash); `corridor_result.json` and `corridor/{abdomen,thorax}.yaml` (one float, one ulp);
   - still stale, not regenerated: `data/envelope/v2_check.json` (`analysis/makehuman_v2_check.py`, the historical v2 check), and `sim/benchmarks/walk_reference.json`, pinned to the old snapshot. `check.sim.walk_reference` is advisory and reports for information. I did not pass `--write-baseline`.

   No test covers the corridor or gates products' hashes against the caches, so they would have stayed stale silently. The brief's list came from the cloud run, which had no caches.
9. **Smaller items.**
   - `fy test --help` is not help: it ran a real selection and started the suite. See my mistakes.
   - The brief's double-support arithmetic ("fell by 8.7 mm") compared the pin 0.1343 with the new value. Old against new is 0.134861 → 0.125600, Δ 9.261 mm = 2 × 4.6307 mm.

## T0: baseline

`fy test --all` on 425c148 (plus the CLAUDE.md line, committed after as 0fc1301), 6 logical CPUs, 4 workers: 183 files run, 0 reused, 3213 passed, 38 failed, 8 errors, 4 skipped, 1 xfailed, 11594 s summed over the files' records, wall about 51 min (13:31 to 14:22; the summary line was lost, finding 3). 20 files failed:

| File | Windows `--all` | Cloud (42169c1) | Main, Windows (59cddbe) | Cause |
|---|---|---|---|---|
| test_analysis_inputs_hash | fail (9) | fail | `[shoulder_demand]` fails | stale outputs; shoulder_demand's already stale on main |
| test_characterization_file | fail (gf2, gf5) | fail | not run | elbow; rework item |
| test_double_support | fail | fail | not run | hip (pin) |
| test_elbow_flexion_clearance | fail | fail | not run | stale banner |
| test_envelope_foreign | fail | fail | not run | hip (hand-typed placement) |
| test_envelope_joint_poses | fail | fail | not run | elbow (pin) |
| test_fall_room | 8 errors | fail | not run | stale output |
| test_gait_extract | fail | fail | not run | stale envelope (memo 39's "known failure"; passes after T3) |
| test_retarget | fail | fail | **passes** | hip (pinned hash); this branch's |
| test_shoulder_axis_search | fail | fail | passes | stale banner |
| test_shoulder_demand | fail | fail | **fails** (g7) | stale on main already |
| test_shoulder_fall_arc | fail | not in cloud list | not run | stale room.json (StopAndAsk); the cloud had no caches |
| test_shoulder_room | fail | fail | not run | stale banner |
| test_thread_csv, test_thread_hook, test_ui_graph, test_ui_impact, test_ui_why | fail | fail | not run | rework queue not empty |
| test_yaw_elbow_room, test_yaw_room | fail | fail | not run | stale outputs |
| test_foot_split, test_state, test_testkit, test_testkit_untraceable | pass | fail | pass | Linux or cloud environment |

T0.2, `main` in a worktree with the envelope cache and Camargo processed data junctioned in (untraced pytest per file): test_foot_split 20 passed, test_retarget 36 passed, test_shoulder_axis_search 31 passed, test_state 48 passed, test_testkit 72 passed, test_testkit_untraceable 1 passed. test_shoulder_demand failed g7, and test_analysis_inputs_hash `[shoulder_demand]` failed: `data/shoulder/demand.json`'s inputs hash was stale on main. That one is main's; c4247d2 clears it here, since the regenerated file changed by its banner only.

## Per-output changes

Classes as the brief defines them; noise is |Δ| ≤ 1e-9 relative, or a hash, banner or `inputs` key. Nothing ended up unexplained. Two first regenerations were withheld as findings (finding 2) and redone after the envelope rebuild.

| Commit | File | Key | Old | New | Class |
|---|---|---|---|---|---|
| 6421fba | data/shoulder/axis_search.json | inputs (2264 leaves, 0 values) | 140ba477659d | 5cf8e5fc30d5 | noise |
| c4247d2 | data/shoulder/demand.json | inputs (637977 leaves, 0 values) | d371976feae1 | d8e0ac0d78a5 | noise |
| 15a371e, bf96cb0 | data/characterization/upper_arm_flexion_clearance.json | inputs; cache sha256 and bytes; ledger hashes (506 leaves, 0 values) | 1db3e90d6c93 | 4b60baf71617 | noise |
| 086f9e6 | examples/thigh_foreign/components/groin_poses.csv | header placement (14 pose rows byte-identical) | 101.7188,−62.4307,−72.6824 | 101.7188,−57.8,−72.6824 | hip (Joe's ruling) |
| 086f9e6 | examples/thigh_foreign/free/thigh_R.yaml | inputs_sha256_12 | 5c90feb39301 | f56bc9de68ff | noise |
| db20804 | tests/test_double_support.py | pin | 0.1343 | 0.1256 (measured 0.125600; was 0.134861) | hip (Joe's ruling) |
| db20804 | tests/test_envelope_joint_poses.py | elbow range | (−4.7, 150) | (−4.7, 157) | elbow (Joe's ruling) |
| 96153b2 | tests/test_retarget.py | whole-grid hash | 0a97e13ba9070cf1 | 1d8bdf9e30782a49 (root z +0.0277 mm, constant) | hip (Joe's ruling) |
| c062c07 | data/envelope/ 10 ledgers and section tables | inputs_sha256_12 (7630 cells, 0 changed) | legs 00fcb645ad2c, trunk 01a6e055b4a5, arms 770c1272e683 | 7b7577eedb0f, 85952f7b919e, f15d689ec839 | noise |
| c062c07 | caches (gitignored) | leg and trunk origin_xyz y | −92.43, −16.48 | −87.80, −11.85 | hip |
| c062c07 | caches | sd fields | | ≤ 1.1e-13 mm, no sign flip; arm caches bit-identical | noise |
| c062c07 | data/envelope/abdomen_coronal.png | 12 of 578864 pixels | | | noise |
| 7e35f1d | data/shoulder/room.json | G-B1 chain: conformed SJC y, shear above hip, thorax origin y | −208.81, −16.48, −16.48 | −204.18, −11.85, −11.85 (cancel in the thorax frame) | hip |
| 7e35f1d | data/shoulder/room.json | room values; G-B1 | | unchanged; passes | |
| dd31524 | data/shoulder/fall_arc.json | 20 × `seam/at_s_mm` (min unchanged) | e.g. 75.0 | 26.25 | noise (finding 7) |
| 098ca4e | data/shoulder/yaw_room.json | inputs, cache sha256 (3257 leaves, 0 values) | 5a1b34b6ec15 | 1bb921f8a0a9 | noise |
| 44d0ae1 | data/shoulder/yaw_elbow_room.json | inputs, cache sha256 (2349 leaves, 0 values) | 55de3fabb4b0 | 310ee226c065 | noise |
| d535d94 | data/envelope/hip_registration.json | pelvis-frame lateral skin at the HJC plane | 71.22 | 75.85 mm | hip |
| d535d94 | | model-placed step; hip spacing difference | −16.60; 16.48 | −11.97; 11.85 mm (flag still on, limit 5) | hip |
| d535d94 | | signed skin distance, pelvis frame | 70.26 | 74.78 mm | hip |
| 79ce0e4 | data/falls/room.json | hip variant 3 (to the HJC node, pelvis frame): skin_to_node, room | 71.22, 66.22 | 75.85, 70.85 mm | hip |
| 79ce0e4 | data/falls/room.json | 10 source ledger hashes | | | noise |
| 79ce0e4 | tests/fixtures/falls/room_pre_t1.json | the same 12 leaves | | | fixture, Joe's ruling |
| 586700b | data/characterization/upper_arm.json | rom/anatomical/max_deg | 150 | 157 | elbow |
| 5859afb | data/shoulder/packaging.json | inputs, cache sha256 (93832 leaves, 0 values) | 5e0c806dca45 | e0200840492a | noise |
| 9a3e63c | data/envelope/examples/ 5 `.out` files | `segment thigh_R (inputs …)` line | 00fcb645ad2c | 7b7577eedb0f | noise |
| 9a3e63c | data/envelope/free/thigh_R.yaml; examples/thigh_foreign/free/thigh_R.yaml | inputs_sha256_12 | ddbab632d3e1; f56bc9de68ff | b8684d22db73; cd117f15281d | noise |
| 001fde6 | data/envelope/corridor/free/abdomen.yaml, thorax.yaml | inputs_sha256_12 | c985414a857f, 08db7b4614f2 | 29cbaa3be237, d9365e2f8082 | noise |
| f0881b2 | data/envelope/leg_R_trial.json | sheet_checks/lateral_y_minus_dumas_times_k_mm | 3.3e-10 | 4.6307 mm | hip |
| f0881b2 | data/envelope/leg_R_trial.json | 17 float leaves | | ≤ 3.6e-12 absolute | noise |
| f0881b2 | data/envelope/arm_bodies.json, trunk_bodies.json | inputs; 8 trunk float leaves | 3de20198d2be | 5082ffd500dc; ≤ 2.6e-13 relative | noise |

The double-support model check behind the pin (scratch script, old model from `git show 2a301b9^:sim/models/freyja.xml`): the right ankle at y −92.43 → −87.80 mm, the left foot's inner edge 42.43 → 37.80 mm. So the distance is 2 × lateral − 50 mm half width, exactly. The retarget check: the old model, the new one, and the old one with only the elbow range at 157. The elbow-only model reproduces the old hash, so the change is all hip.

## T1: envelope caches

The caches were present and were the files every committed output records (sha256 equal). Their own inputs hash includes the sheet's HJC lateral, so all were stale by their own definition. A scratch build (`--out` and `--cache-dir` in a temporary folder; `git status` clean afterwards) took about 12 min and showed the result in the per-output table. On Joe's ruling the real `fy envelope build` (11 min 19 s) was run and committed. Its caches are byte-identical to the scratch build's. Registration code unchanged (adr-0039 D2 stays its own brief).

## T3: runs

Rerun on db20804, clean tree: stand_static (2 s), hold_pose (43 s) and rom_sweep (15 s), all completed, no failed checks. Then `fy gait walk_treadmill --write-extract --workers 6`: 48 min 48 s, 1285 subject-strides.

`sim/runs/ENVELOPE.md`, joint table (run-driven), old → new: only the elbow rows change. Peak speed 0.420 → 0.440 rad/s, power 0.79 → 0.83 W, ROM used −4.7..148.5 → −4.7..155.4, limit 150 → 157. Every other row is identical to the printed precision. Standing loads (stand_static): hip_fe ±0.02%, knee ±0.01%.

Gait section, torque p95, A_filtered, rigid, both sides and all three speeds:

| Joint | Change | Example, 1.4 m/s |
|---|---|---|
| hip_aa | −3.87 to −4.22% | right 90.4 → 86.6, left 91.1 → 87.4 N m |
| hip_ier | −2.98 to −7.27% | |
| knee | −0.39 to −0.80% | |
| hip_fe | −0.12 to +0.21% | |
| ankle_pdflex | −0.19 to +0.81% | |

adr-0039 estimated the hip ab/adduction demand would fall by "about 5%" (4.6 of about 90 mm). Measured: about 4%. RMS error against the dataset's own moment, as % of its peak-to-peak: hip_aa 19–20 → 16–17. hip_ier at 1.6 m/s 17 → 15, whose flag now reads "within band". The band is defined for the sagittal rows; the label is per row.

## T4: the rework item

`fy thread why work.upper-arm-characterization`: stale against the baseline stamp 20261130-1340, on four addresses:
- `snapshot#/elbow_flexion`: "150" → "157";
- `data/envelope/upper_arm_R.yaml#/inputs_sha256_12` and `forearm_R.yaml#/inputs_sha256_12`: 770c1272e683 → f15d689ec839 (the rebuild; no geometry);
- `data/falls/room.json#/zones/shoulder/sources`: the ledger hashes inside it.

`fy thread impact snapshot#/elbow_flexion`: that one work item, and 20 generated thread outputs (derived, dossiers, graph and STATUS for jnt.elbow, jnt.wrist, the three arm fall cases, seg.upper_arm, seg.forearm, seg.hand and the work item).

What the 7° changes in the file: one value, `rom/anatomical/max_deg` 150 → 157, of 13988 leaves. No load, gravity row, fall case, section or frame changes, because the gravity sweep and the mechanism travel already ran to 157. Its consumers: `analysis/yaw_room.py` reads only `load_cases/fall/0` (unchanged; yaw_room.json's values did not move), plus the UI tests. Not stamped.

The tests that expect an empty rework queue fail on that alone:
- test_characterization_file gf5: `assert 'stale' == 'current'`, the work item's status;
- test_thread_hook: the STATE line's rework count;
- test_thread_csv gs5: recorded hashes;
- test_ui_why, test_ui_graph, test_ui_impact: the stale item on the page.

The final plain `fy test` (on 001fde6 plus the gates outputs, which f0881b2 committed unchanged; `PYTHONIOENCODING=utf-8`, finding 3): 41 files run, 710 passed, 8 failed, 2 skipped; 2544 tests in 142 files reused; 812.1 s summed, 13 min 34 s wall, 4 at a time; no `TRACE HOLE`. The 8 failures are exactly the six files above: characterization_file gf5, thread_csv gs5, thread_hook, ui_graph ×2, ui_impact ×2, ui_why. Every T0 failure outside the rework queue now passes. An earlier plain `fy test` (12 min 16 s, 73 files run) also failed test_envelope_foreign and test_envelope_occupancy_cli on the committed example outputs (finding 8); 9a3e63c fixed those.

## Tolerances I chose

- Noise is |Δ| ≤ 1e-9 relative: the brief's.
- "Within 1e-9 of the minimum" for the seam plateau (finding 7). The measured spread was 5.3e-15, so any threshold from 1e-14 to 1e-3 gives the same answer.
- No test tolerance changed. The two pins kept ± 0.001 m and approx's default.

## My mistakes

- **I claimed the T2 generators' own checks were enough.** In my first envelope question to Joe I wrote that the generators' checks pass because cache equals ledger, and recommended no rebuild. That was wrong for three generators (finding 2). It cost a second question, a 6-minute discarded shoulder_room run and the rework of the clearance file (bf96cb0).
- **`python tools/fy test --help | head -40`.** I meant to read the options. It started a real `fy test`, which died when `head` closed the pipe. It rewrote the hash memo (`deps.json` mtime); I checked that all 183 records and their outcomes were unchanged.
- **d535d94 was committed with a regenerated but unstaged `data/falls/room.json` in the tree.** The hook built the thread from it (finding 4). The inconsistency lasted one commit.
- **After the envelope rebuild I regenerated only the brief's list, and did not sweep for other files that embed the cache hashes.** The plain `fy test` before push caught two of them (finding 8); the sweep that followed found seven more that no test covers. The sweep and its scratch runs cost about 20 minutes and should have followed c062c07 directly.
- **I told Joe the gait run would take about 25 minutes.** That was the record alone; with the extract it took 48 min 48 s.

## Questions for Joe

1. Stamp `work.upper-arm-characterization` (four addresses above)? Recommend yes; nothing in the file but the anatomical maximum changed.
2. adr-0045 D4 against G91 (finding 5): amend the record, or restore G91 to 150?
3. The live-registration consistency check (finding 2) and the runner's encoding crash (finding 3): briefs for the envelope and test-economy tracks?
