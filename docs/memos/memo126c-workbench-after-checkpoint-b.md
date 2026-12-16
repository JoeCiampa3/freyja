# Memo 126c: after Checkpoint B (workbench brief 1)

STATE: base 9f8164900a07 | brief architecture sha256:69f54eaa77cb, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4116/4141 | dirty no

## Decision summary

- **Your three answers to memo 126b are carried out:**
  1. The app now reads `.fy-cache/`, read-only. The Tests page is built: Tools > Tests.
  2. The inspect cache is left stale, as you asked. Note that `fy envelope build` also rewrites the tracked ledgers, not only the picker's cache.
  3. With Fusion closed, the `allow.py` line went in, and its full rerun passed.
- **The full rerun:** 4106 passed, 25 skipped, 5 xfailed in 228 files, 1329.8 s at 8 workers. That is close to memo 99b's 1165 s at 12 workers.
- **`tests/test_workbench.py` is traceable now.** It no longer reruns on every `fy test`. Untraceable files: 5 (were 6).
- **Three things the Tests page showed, all outside this brief:**
  1. `tests/test_ui_harmonia.py` is untraceable for the same three children test_workbench had (msedge, powershell, taskkill), so it reruns every time. It is not in `allow.py`'s browser list. The same one-line fix applies, at the cost of another full rerun.
  2. The last `fy test --all` in this clone ran at e591e856d780 (2026-12-14, `claude/spine-gait-signed`), not on this branch, and recorded 10 failures, listed below. This branch's full run today had none.
  3. `.fy-cache/nightly.log` ends in a `MemoryError` inside the testkit's file hashing (`deps.py`, line 89). That looks like memo 119's out-of-memory pattern, so a nightly on this PC did not finish.
- **Decisions for you:**
  1. Add `tests/test_ui_harmonia.py` to `allow.py`'s browser files? Recommended: yes, as the last commit before a nightly.
  2. The nightly's MemoryError: is a nightly now scheduled with fewer workers than the PC can hold alongside other work? Recommended: look at `register-nightly.ps1`'s worker count against memo 119's limit of 4 heavy files.

## What was done

| Commit | What | Checked against |
|---|---|---|
| 29aaac0 | `allow.py`: a `ui-browser-served` entry for `tests/test_workbench.py` (its own reason: its browser also loads pages a server in the traced process serves on 127.0.0.1); the profile and taskkill entries list it | `tests/test_testkit.py` 101 passed, 2 new (the three children leave the file traceable and name the entry; every `page_out` in the file goes to `http://127.0.0.1`, no file:// URI). Full rerun as above; the record: untraceable [], children taskkill-by-pid, ui-browser-served, ui-profile-processes |
| 9f81649 | T11b, the Tests page: reads `.fy-cache/deps.json`, `last-all.json`, `trace-holes.txt` only, and `git rev-parse HEAD`; starts `fy test` through the T3 list (asks first); failing files first, then untraceable with the reason, then the longest | G-B9: a Tools page, so no new tab or key. `tests/test_ui_testsview.py` 8 passed, test_workbench T11 2 passed. Window: 228 files, 4106 passed, 0 failed; says the last `--all` commit is not HEAD |

The T11 table of memo 126b now reads: T11a records (done), T11b Tests (done), home on 4K (not started).

## Findings

1. **The last full run's 10 failures (e591e856d780, another branch), by test:**
   - `test_agents_toy`: `test_the_grid_best_passes_the_oracle`, `test_the_toy_volume_is_within_5_percent_of_the_grid_best`.
   - `test_envelope_arm_independence`: `[displaced]`.
   - `test_envelope_foreign`: two tests.
   - `test_envelope_labels`: `[(0.5, 0.0, 0.0)]`.
   - `test_gait`: the three-speed record test.
   - The three fresh-build byte-identity tests: `test_shoulder_fall_arc`, `test_shoulder_packaging_rebuild`, `test_shoulder_room`.

   I have not looked into them. On this branch today all of these files passed.
2. **The nightly log's MemoryError** (see above). I did not change the nightly.
3. **A relaunch of the workbench right after closing it came up without the DevTools port** (no `--remote-debugging-port` in its browser's command line). The next relaunch had it. The likely cause is the closing window's WebView2 browser still holding the profile. This only affects my window checks, not the app.

## My mistakes

- None new in the code. One process slip: I first checked the new "not HEAD" line in a window whose server predated the edit, and read the old text. A relaunch showed the new one.

## Questions for Joe

1. Add `tests/test_ui_harmonia.py` to `allow.py`? (Recommended: yes, before a nightly.)
2. Shall someone look at the nightly's MemoryError and the 10 failures on `claude/spine-gait-signed`? They are outside this brief. (Recommended: a separate session on that branch.)
