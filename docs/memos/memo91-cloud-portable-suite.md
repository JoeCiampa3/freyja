STATE: base ea3666b03ac6 | brief architecture sha256:686e416885e1, ariadne sha256:5cc20d538148 | snapshot sha256:492fe816e6d8 | tests 3192/3286 | dirty yes

Dirty: this memo, untracked when `fy state` ran, and `docs/STATE.md`, both committed with it. The 2 failing tests are demand.json's staleness (finding 1).

# Memo 91: the suite in the Linux cloud, and moving the envelope cache

No brief: Joe asked in chat (2026-12-06) for `fy test` and output regeneration to give the same verdicts in the Linux cloud as on his
Windows PC, so a propagation run like PR 82's need not use his machine. Branch `claude/project-thread-v22jfa`, based on main 59cddbe.

## Decision summary

On main, the cloud failed 9 test files that pass on Windows (or fail there too). After this branch, a fresh cloud clone fails only
the 2 that are genuinely stale on main on any platform. The rest were Windows assumptions in tests, one Linux-only tracer gap, and
byte-for-byte JSON comparisons that float rounding breaks across platforms. The envelope cache cannot be rebuilt across platforms
(finding 2), so it now moves between machines as a GitHub release: whoever builds the envelope runs `fy envelope cache push`, and the
other machine runs `pull`.

| Number | Now | Reference |
|---|---|---|
| Cloud `fy test`, fresh clone, all 182 files | 3177 passed, 2 failed, 92 skipped, 2893.8 s at 2 workers | main in the cloud: 9 files failing (this session), 7 to 8 (PR 83) |
| The 2 failures | `data/shoulder/demand.json` stale (inputs hash) | stale since e369cc9 on every platform; PR 82 regenerates it |
| Largest cross-platform JSON difference seen | 3.8e-13 absolute (demand), 1.8e-16 (axis_search) | the tolerances: 1e-12 absolute, 1e-9 relative |
| Envelope inputs hash, same inputs, Linux vs committed | 81b797069ae9 vs 00fcb645ad2c (legs); trunk and arms differ too | every ledger value equal |
| Cache rebuild in the cloud | 19 min (contended), 266 MB of .npz, 354 MB with `inspect/` | — |

Decisions for Joe:
1. The first live `fy envelope cache push` is yours. This session could not create a public release (its permission guard refused),
   so the upload has run only against a fake. Recommended: after your next `fy envelope build`, run `push`. If it fails, send me the
   error text.
2. The envelope inputs hash depends on the platform (finding 2). Recommended: leave it. The cache transport makes it harmless. Making
   it stable would mean rounding the ruler statistics in `trial.inputs_hash`, which changes every ledger's hash and every output
   downstream of the envelope. That is a regeneration in its own right, so it is not worth doing during PR 82.

What would change the conclusion: a JSON output whose cross-platform difference exceeds the tolerance, or one that records a hash of
float data (for example a samples hash). A string comparison cannot absorb that, so it would fail across platforms even with this
change. None appeared in the cloud run, but only outputs whose inputs did not need the cache were rebuilt (finding 3).

## Findings

1. **Failing on main in the cloud (fresh clone, no envelope cache, no Camargo arrays), and the cause of each.**
   - `test_analysis_inputs_hash[shoulder_demand]`, `test_shoulder_demand` G7: `demand.json`'s inputs hash covers its own source.
     e369cc9 (T12) edited `analysis/shoulder_demand.py`'s `__main__` without regenerating it, so it reads stale everywhere:
     committed `d371976feae1`, now `5b1f346b8e75`. Not platform, and not fixed here, because PR 82 regenerates the file. With
     the tolerance, the only other differences are 8 numbers in their last bits.
   - `test_shoulder_axis_search` V6: one number, `max_error`, 1.31363359814e-15 committed against 1.1322097734e-15 in the cloud.
     Float noise. Passes now (commit da6c8ca).
   - `test_foot_split` (old-box regression) and `test_retarget` (held joints): both load the gitignored
     `data/camargo2021/processed/AB06.npz` without the `data_needed` skip the rest of `test_retarget` carries. Fixed (974dbfb).
   - `test_testkit` and `test_testkit_untraceable`: they start `cmd`, which Linux does not have. They now start `sh -c` off
     Windows (c073889). The `test_a_multiprocessing_child_traces_itself` failure exposed finding 4.
   - `test_state` (2 setup errors): the test writes its hook without the executable bit. Git on Linux skips such a hook (c073889).
   - `test_yaw_room` and `test_yaw_elbow_room`: these failed only once a cloud-built cache existed. The cause is finding 2.
2. **The envelope cache and its inputs hash depend on the platform.** I ran `fy envelope build --out /tmp/envout` in the cloud and
   compared its 38 tracked outputs with the committed ones. In every `.yaml` and `.csv`, the only difference is the inputs hash; the
   PNGs differ in bytes (font rendering). `trial.inputs_hash` hashes `json.dumps` of the ruler statistics at full precision (for
   example `length_mm: 191.49546217993702`), and those floats differ in their last bits across platforms. The .npz voxel fields are
   floats as well. The analysis generators record each cache file's sha256 and refuse a different one (shoulder-room brief, decision
   3), so a rebuilt cache can never stand in for another machine's cache. Joe chose to move caches in either direction
   (ea3666b): `fy envelope cache key | push | pull`, a prerelease `envelope-cache-<key>` keyed by the committed ledgers' inputs
   hashes. A pull checks every file's sha256 before writing anything. Main's ledgers need `envelope-cache-741178d48b8d`, which
   does not exist yet. The caches hold numeric arrays and a metadata block of hashes, segment names, mm offsets and a note. They
   hold no path, user name or key (checked on the cloud build), and `push` refuses metadata that names an absolute path.
3. **Rebuild comparisons now accept float noise in JSON (da6c8ca).** When the bytes differ, a `.json` output is parsed and compared
   with `attest.json_differences`. Strings, booleans, nulls, keys and list lengths must match exactly. Numbers must agree within
   1e-9 relative or 1e-12 absolute. I set both bounds from their reasons before measuring anything. The relative bound is the noise
   class Joe's PR 82 brief already uses, and a last-digit flip at the 12 significant digits the outputs write is 1e-11. The absolute
   floor covers residuals at machine epsilon, and every written quantity is in mm, deg, N m, kg, s or a ratio. The tests that build
   twice on one machine (`--all` only) still compare bytes, and non-JSON outputs are still compared byte for byte. Limit: only
   axis_search and demand were rebuilt in the cloud. The cache-reading outputs (room, fall arc, packaging, yaw, clearance) have not
   been compared across platforms, because no cache matching the committed ledgers exists in the cloud until a push.
4. **Linux-only tracer gap (a5e2754).** On Linux, multiprocessing forks, and a forked child starts no shim. It kept the parent's
   open trace files and its set of already-seen events, so it wrote into the parent's file and dropped any read the parent had
   already recorded. On Windows every child is spawned, so Joe's records were not affected. Now `os.register_at_fork` gives each
   forked child a file and a dedupe set of its own.

## Mistakes

- I started the cloud cache build while the baseline `fy test` was running, so files that ran after the cache appeared used a
  Linux cache. That run was a baseline only. The full run on this branch moved the cache aside first, which matches a fresh clone.
- The cache transport tests were written alongside the code, not before it (rule 1). A mutation that drops pull's sha256 check
  fails the tampered-asset test.

## Questions for Joe

- The two decisions above.
- `CLAUDE.md`'s Commands section does not list `fy envelope cache`. I left that file alone, as its own text asks; add the command
  there if you want it listed.
