STATE: base d3710c444fef | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3866/3892 | dirty no (Joe's PC, 8 workers, FY_BUILD_WORKERS=4; fy state ran with this memo staged; docs/STATE.md not committed, as the prompt asks for the memo alone)

# Memo 116b: PC pass for the loose-ends PR: cache pushed as a7afe1727753, the elbow point and yaw rooms hold on Windows, one Windows-only red in memo 116's new cache test

Prompt: memo 116b (Hephaestus, Joe's PC), memo 116's decision 1. Main at d3710c4 (PR 119 merged), in Joe's clone as the prompt's step 1
says. `tools/agents/wait-idle.ps1` before steps 3, 4 and 5: CPU 3 % each time, no `fy test --all` running. Opus.

## Decision summary

- **What it means for Freyja.** No design number moved and no file changed but this memo. Main's envelope cache is published under its
  new name, so a fresh cloud session or worktree can pull it again. The elbow's binding point comes out the same on Windows as on Linux,
  so memo 116's tie-break holds on both machines. The two yaw room files built on Windows match the committed (Linux-built) files.
- **One red, in a test, not in the code.** A cache-key test that memo 116 added fails on Windows only: its fixture already writes Windows
  line endings, and the test then adds a second carriage return. The real key code is right (the PC computed the cloud's key).
- **Numbers**, each beside its reference:
  - Cache: **envelope-cache-a7afe1727753, 10 files, 266.8 MB**, the prompt's expected line exactly; pulled back, **byte for byte**.
  - Elbow row 0 binding point on Windows: **[-47.9, -17.91, -256.42] mm**, equal to memo 116's Linux build; file diff **0 bytes**.
  - Yaw rooms, two builds against the committed file: **2 passed** (101.5 s).
  - `fy test`: **219 files run, 0 reused; 3866 passed, 1 failed, 25 skipped, 5 xfailed; 993.8 s** (memo 116, cloud: 3819 passed,
    1 failed on its first full pass, then 0 failed).
- **Decisions for you.**
  1. Fix the test's fixture (finding 1). Recommended: yes, in the next small PR. Until then every `fy test` and nightly on the PC is red.
  2. Make `fy envelope cache push` recover from its own failed upload (finding 2). Recommended: yes, same PR, with a test.
- **What would change this.** A cloud `fy envelope cache pull` of a7afe1727753 failing its sha256 check, or a Windows nightly
  `fy test --all` that reds the elbow or yaw room rebuild tests (`--all` builds them fresh).

## Findings

### 1. `test_envelope_cachepub.py`: memo 116's new key test fails on Windows (new)

`test_the_key_moves_when_the_build_code_changes_a_ledger_value_under_the_same_inputs_hash` fails at line 85:
`assert 'c3f5d7b5d21c' == '6eb268f75574'`. The other 15 tests in the file pass.
- Cause: `make_root` writes the fixture ledgers with `Path.write_text`, which on Windows writes `\r\n`. The test then does
  `read_bytes().replace(b"\n", b"\r\n")` to make a CRLF copy, which turns each `\r\n` into `\r\r\n`. `ledger_digests` reads `\r\n` as
  `\n` and leaves `\r\n`, so the digest and the key move. Shown outside the repo with the same three operations: written
  `b'segment: x\r\n...'`, after the replace `b'segment: x\r\r\n...'`, after CRLF-to-LF `b'segment: x\r\n...'`, not the LF original.
- `tools/envelope/cachepub.py` is not at fault: on the PC `fy envelope cache key` gave a7afe1727753, the key memo 116 computed on
  Linux, and the committed ledgers are LF in the working tree.
- On Linux `write_text` writes `\n`, so the cloud run could not see it.
- Fix, for a brief or the next loose-ends PR (I changed nothing, as the prompt says): write the fixture as bytes, or build the CRLF copy
  from LF bytes (`replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")`). A failed file reruns on every `fy test`, so until then the PC's
  `fy test`, `fy state` and nightly each show this red, and it can hide a new one.

### 2. The cache is published; `push` cannot recover from its own failed upload (new)

- `fy envelope cache key`: `envelope-cache-a7afe1727753: the local cache matches the committed ledgers` (10 files, 266,834,742 bytes).
- `fy envelope cache push` took three tries:
  1. `gh api -X: Post ".../assets?name=envelope-cache.tar": remote error: tls: bad record MAC`. The release had been created, with no
     asset.
  2. `gh api -X: gh: Upload body timed out due to inactivity (HTTP 408)`, after about 5 minutes. It left an asset named
     `envelope-cache.tar` in GitHub's `starter` state (an upload that never finished: 266,854,400 bytes declared, no digest,
     0 downloads).
  3. After I deleted that one `starter` asset (`gh api -X DELETE .../releases/assets/<id>`; the release itself and the old release
     untouched): `fy envelope cache: pushed 10 files, 266.8 MB, as envelope-cache-a7afe1727753`, 27.7 s. The asset is now `uploaded`,
     266,854,400 bytes.
- Check: `fy envelope cache pull` then said "the local cache is envelope-cache-a7afe1727753's, byte for byte; nothing written" (23.8 s).
- envelope-cache-4d0cae31273a still has its 1 asset, `uploaded`, 266,854,400 bytes. Not deleted, as the prompt says.
- The defect, in a path Joe uses: `push` (`cachepub.py:225-237`) finds any asset of its name and downloads it to compare. It never checks
  the asset's state, and the download call is outside its `try`. After a failed upload like try 2, the next push would download a
  `starter` asset and stop with an error, and the release has to be fixed by hand. I did not run push against the `starter` asset, so
  that is from reading the code. `tests/test_envelope_cachepub.py`'s FakeGh has no partial asset. Recommended fix: `push` deletes an asset
  of its own name whose state is not `uploaded` before uploading, with a FakeGh test.
- The two network failures look like this machine's connection that hour (one TLS record corrupted, one stalled body), not the code.
  The third try moved the same 267 MB in under 30 s.

### 3. The elbow contact point is the same on Windows (memo 106b finding 2, fixed in memo 116)

`python analysis/elbow_flexion_clearance.py`: 47.5 s, wrote the file and its attestation. `git diff --stat
data/characterization/upper_arm_flexion_clearance.json`: empty. Row 0's `binding_point_upper_arm_mm` is [-47.9, -17.91, -256.42],
`inner_separation_mm` 50.0, 42 rows. Nothing to commit.

### 4. The yaw rooms' committed files hold against a Windows build (memo 116 finding 3)

`FY_TEST_ALL=1`, `fy test tests/test_yaw_room.py tests/test_yaw_elbow_room.py -k two_builds`: 2 selected, **2 passed** in 101.5 s:
- `test_yaw_room.py::test_ga5_two_builds_are_byte_identical_and_match_the_committed_file_within_float_noise`
- `test_yaw_elbow_room.py::test_two_builds_are_byte_identical_and_match_the_committed_file_within_float_noise`

Memo 116's limit still stands: these files round to 6 decimals, so a last-digit flip between platforms would be outside the noise bound.
On today's inputs no value flipped. `FY_TEST_ALL` was removed after the run, and the tree stayed clean.

### 5. `fy test`

`PYTEST_XDIST_AUTO_NUM_WORKERS=8`, `FY_BUILD_WORKERS=4` (memo 115b finding 3). Memo 116 changed `tools/testkit/`, which is in every
record's shared key, so nothing was reused: **219 files run; 3866 passed, 1 failed (finding 1), 25 skipped, 5 xfailed; 993.8 s**.
- Fewer skips than the cloud's 72 because the PC has what the cloud skips for. The 5 xfailed are STATE's four strict ones and
  `test_bias.py`'s.
- No `TRACE HOLE`. Untraceable, run every time: `test_roadmap_refs_query`, `test_testkit_share`, `test_testkit_untraceable`,
  `test_thread_validate`.
- Longest files: `test_shoulder_packaging_rebuild` 716.4 s, `test_envelope_labels` 657.6 s, `test_analysis_inputs_hash` 579.1 s,
  `test_shoulder_rerun` 536.7 s, the two arm independence files 394.9 and 393.1 s. This is not a `--all` time: rebuild tests that
  could attest did not build. I did not change CLAUDE.md's timing figures.
- No memory errors at 8/4 with every file selected, the case memo 115b's run 2 ran out of memory on at 12 / uncapped.
- `.fy-cache/trace-holes.txt` (2026-12-08, 322 lines) is still there. The last `--all` (`.fy-cache/last-all.json`) ran on cb71ca9,
  before memo 116's code that removes the file when an `--all` starts. The next nightly on main removes it. Not a finding.
- `fy test`'s builds rewrote nothing (thread: 74 files, 0 changed). The tree was clean after the run.

`fy state` with this memo staged (8 / 4): **30 files run; 481 passed, 1 failed (finding 1), 1 skipped; 3414 tests in 189 files
reused; 115.0 s**. Its STATE line is this memo's first line.

## Tolerances and choices I made

- No tolerance chosen.
- Worked in Joe's clone on main, as the prompt's step 1 says, not in a separate worktree (Hephaestus charter). Nothing heavy ran
  alongside: the gate passed before each step.
- 8 test workers and `FY_BUILD_WORKERS=4`, not a bare `fy test`: to fit the 32 GB (memo 115b). Neither is keyed by the records, and
  `tools/parallel` makes a build's bytes independent of its worker count.
- Deleted the `starter` asset that my own second push left, so the third could upload. It was unusable and had no downloads. I deleted
  nothing else.
- `docs/STATE.md`: `fy state` rewrote it, and I restored the committed copy so that this commit is the memo alone, as the prompt asks.
  Main's `docs/STATE.md` still describes memo 116's branch until the next `fy state` is committed.

## My mistakes

- None that moved a result. My log watch for step 5 matched "xfailed" as a failure, so five green files raised false alarms in the
  session. The memo's counts come from the run's summary line, not from the watch.

## Questions for Joe

1. Fix finding 1's fixture (bytes, not `write_text`) in the next small PR? Recommended: yes, soon, so the PC's runs go green again.
2. Make `push` delete a partial asset of its own name before uploading (finding 2)? Recommended: yes, same PR.
