# Memo 126: the workbench window (workbench brief 1, Checkpoint A)

STATE: base 3a0f94a46d71 | brief architecture sha256:69f54eaa77cb, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4014/4039 | dirty no

## Decision summary

- **Part A is done and every gate passes.** `python tools/fy workbench` opens one desktop window on the app. Closing it ends its server. The window has room for the four new panes, and the app can start `fy` commands from a fixed list, with their output in a log pane.
- **Start-up: 1.1 s against the 10 s gate.** Across three launches, the page loaded 1105, 1119 and 1347 ms after start, with the server ready at 1025 to 1249 ms. The first release build took 99 s; later launches need no build.
- **Closing leaves nothing behind.** One window runs 3 processes: the shell, the venv's Python launcher and the interpreter running `fy ui`. A second `fy workbench` brings the window forward and starts no second server: the same three PIDs remain. After closing the window, or killing the shell outright, none are left.
- **The action gate held in every case tried.** 24 refused requests (no or wrong token, wrong or missing Origin, names outside the list, paths, `..`, flags, untracked files, missing confirmation) each started 0 processes. In the window, on the real repo, `roadmap.validate`, `thread.validate` and `cad.status` each exited 0 in 0.4 to 0.7 s, with `git status` identical before and after.
- **The existing app tests pass unchanged:** no existing `tests/test_ui_*` or `tests/test_roadmap_viewer*` file was edited, and with the new files 400 passed, 1 skipped.
- **One measured finding matters beyond this brief.** The venv's `python.exe` is a launcher that holds the real interpreter in a job of its own. Ending "the process you started" therefore does not end Python's children. The shell's job object and the Stop button's tree walk both rest on this, and both are tested.
- **Decisions for you:**
  1. Continue to Part B (the Claude tab, sim, CAD and pickers panes): recommended. Fusion is needed only at G-B7.
  2. Let `tests/test_workbench.py` be traced: it now reruns on every `fy test` because its headless browser is not on the testkit's allow-list. Adding it reruns every file once (about 20 min). Recommended: yes, as the last commit before a nightly run.
  3. Keys for the panes: CAD `g c`, Sim `g s`, Claude `g k` (`c` was CAD's), Pickers `g p`. Recommended: keep.
  4. Below 1100 CSS px the top bar overflows when the rework pill shows (by 47 px at 1024). Before this brief it fitted to about 1000. Recommended: accept; the window opens at 1440.
- **What would change this:** a launch over 10 s on a cold PC, or an action that writes something its row does not say.

## Gate table

| Gate | Result | Evidence |
|---|---|---|
| G-A1 | pass; Joe to confirm by eye | Page loaded 1347, 1119 and 1105 ms after launch (server line at 1249, 1026, 1025 ms), from the shell's launch log. `test_t1_g_a1_the_server_line_is_the_form_the_shell_parses` starts `fy ui --port 0 --no-browser` on a fixture and checks its line against the constant the shell parses (`SERVER_LINE` in `src/server.rs`). |
| G-A2 | pass; Joe to confirm | Process lists below. Second `fy workbench`: same three PIDs, window brought forward. After closing (WM_CLOSE): 0 workbench, 0 `fy ui`. After `Stop-Process -Force` on the shell (T1): 0 `fy ui` (the job object, kill-on-close). |
| G-A3 | pass (tests); Joe to try every tab and key | `git diff e7d7a32 HEAD` touches no existing `tests/test_ui_*` or `tests/test_roadmap_viewer*` file (one new: `test_ui_actions.py`). Those files, `test_ui_actions.py` and `test_workbench.py`: 400 passed, 1 skipped. In the window I checked `g k`, `2` and the roadmap's `m`. |
| G-A4 | pass | `test_t2_g_a4_…` (browser and shell): in a browser the Claude tab shows one line naming `python tools/fy workbench`; CAD, Sim and Pickers show none; in the shell, none. `fy ui` alone is unchanged. |
| G-A5 | pass | `tests/test_ui_actions.py`: 24 refused cases (403: no token, wrong token, wrong Origin, no Origin, three names outside the list; 400: 17 argument and body cases), each with 0 spawns; Stop needs the token and Origin; an id this server did not start gives 404. |
| G-A6 | pass | Lines arrive on the stream while the action runs; then `exit {code, stopped}`; `Last-Event-ID` resumes; past 20000 lines the stream says how many it dropped. 409 for a second action of a running group, 200 for another group. Stop on a real tree (the launcher, the interpreter, its child and the child's interpreter): all gone. The page side: lines appear one by one, then Stop, then the exit. |
| G-A7 | pass | Throwaway repo with its own `tools/`: after `roadmap.validate` and `thread.validate`, `git status --porcelain` is empty, as before; after `runs.digest`, only `sim/runs/DIGEST.md` differs. Real repo, from the window: both validates and `cad.status`, identical `git status`. |

G-A2 process lists (paths relative to the repo; parents are PIDs):

```
before launch:               0 workbench, 0 fy ui
one window open:             1 workbench, 2 fy ui
  freyja-workbench.exe  pid 43648  parent 50900  tools/workbench/target/release/freyja-workbench.exe --root <repo>
  python.exe            pid 54908  parent 43648  tools/fy ui --port 0 --no-browser      (the venv's launcher)
  python.exe            pid 38800  parent 54908  tools/fy ui --port 0 --no-browser      (the interpreter)
after a second fy workbench: the same three
after closing the window:    0 workbench, 0 fy ui
```

## Findings

1. **The venv's `python.exe` is a launcher, and the interpreter runs in the launcher's own job.** `fy ui` started by the shell is its grandchild (list above). Ending the launcher ends the interpreter at once, but not the interpreter's children. Measured with a script that starts a sleeping child: ending the launcher first, then walking the tree, left the child running, because its parent was already gone when the walk began. Consequences, both in place and tested:
   - the shell puts `fy ui` in a Windows job object with kill-on-close (`src/job.rs`);
   - Stop (`tools/ui/actions.py`, `kill_tree`) reads the whole tree from one Toolhelp snapshot before ending anything.

   Any later tool that stops a `fy` command on this PC needs the same care.
2. **The existing tests decided where the panes sit.** `test_ui_static.py` pins exactly eight `<a href data-sec>Name</a>` tabs. `test_ui_linked.py` makes the roadmap page's `#appbar nav a` mirror the app's `#nav`, each titled `: <digit> or g <letter>`. G-A3 keeps both unchanged, so the panes are a second group, `<div id="panes" role="navigation" aria-label="Workbench">`, after the Tools menu in both bars, with `g` keys and no digit. It reads as two groups (repo views, then workbench panes), but the placement follows from the pins, not from a design choice.
3. **The two hook tests copied all of `tools/`, now including the shell's build output.** `tools/workbench/target/` held 3.2 GB in 6983 files, with paths past Windows' 260 characters. `tests/test_roadmap_cli.py` and `tests/test_thread_hook.py` failed with 8 errors (WinError 3). Both now skip `tools/workbench/target` and `gen` as well as `__pycache__`. These two files are outside G-A3's set. Any future test that copies `tools/` must skip them too.
4. **`tests/test_workbench.py` is untraceable.** Its headless browser, PowerShell and taskkill children are admitted only for the files listed in `tools/testkit/allow.py`. So it reruns on every `fy test` (4 to 8 s now; it will grow in Part B), and the STATE file counts 6 untraceable files (was 5). The fix is one line in `allow.py`, but that file is in every record's base key, so the next `fy test` reruns every file (1165 s with 12 workers at memo 99b). Decision 2. `tests/test_ui_actions.py` stays traceable because Stop ends the tree with `ctypes` instead of starting `taskkill`.
5. **Name clash.** The pre-commit hook prints `workbench: 162 parameters for 'Freyja Workbench'`: that is the Fusion document of `cad/workbench` (`fy cad workbench`). The shell's `productName` is also "Freyja Workbench"; its window title is "Freyja". Nothing breaks. Recommendation: leave it, since the brief names the command `fy workbench`, unless the two get confused in use.
6. **Top bar width (T2).** Measured headless with the rework pill showing: no overflow at 1100, 1180, 1200, 1280, 1440 and 1920 CSS px, with the search box at 135, 215, 150, 227, 281 and 380 px. At 1024 the bar overflows by 47 px; without the pill it fits. Before T2 the search box was fixed at `min(380px, 34vw)` and the bar fitted to about 1000 px. Decision 4.
7. **Not caused by this brief:** with the log pane docked right, the home page's first card is about 880 px wide, and the long brief path in it runs past the card's edge. The home page does the same in any window that narrow.
8. **Where I read or went beyond the brief's text** (none needs a decision unless you disagree):
   - `.gitignore` also gains `tools/workbench/gen/`, the ACL schemas tauri-build writes on every build (T0 named only `target/`).
   - `envelope.landmarks` is not in the action list yet: its command does not exist until T10, and T10 adds it with its `landmarks/1` body.
   - "`test`, `state` (confirm)" is read as both asking for confirmation.
   - An action POST with no Origin header is refused. The existing gate admits a missing Origin for reads.
   - The window is single-instance per repo root, so a worktree gets its own window.
   - Links leaving the server's origin open in the system browser, and the window never navigates away from the app.
   - The CONVENTIONS row amends `tools/ui` and adds `tools/workbench/` (T4, landed with T3). The `tools/ui` row keeps "writes nothing to the repo", which `test_ui_server.py` pins.

## Tolerances and limits I chose

| What | Value | Why |
|---|---|---|
| Shell: wait for the server line | 90 s | A generous ceiling for a cold Python start; measured 1.0 to 1.25 s. Past it the splash shows the server's last 60 lines. Not tuned to a result. |
| Shell: wait for the splash before starting the server | 10 s | The splash was ready 0.41 to 0.42 s after launch (the server's start in the launch log); past 10 s the server starts anyway. |
| Second launch: retry the focus signal | 3 s | Covers a first window still starting. |
| Window: first size, minimum | 1440 x 900, 640 x 420 CSS px | 1440 is a common laptop width; the minimum keeps the splash readable. |
| Top bar: breakpoints | 1400, 1180 px | Below 1400 the tabs' padding goes 9 to 6 px and the gap 14 to 10 px; below 1180 the brand's word and the live label give way to the mark and the dot. Chosen from the widths measured above. |
| Search box floor | 150 px (120 below 1180) | It keeps "Search ids…" legible; the measured widths are above. |
| Actions: kept output | last 20000 lines per run, 50 runs | A full `fy test` prints a few hundred lines. The stream says how many lines it dropped. |
| Actions: stream heartbeat | 15 s | The roadmap server's `HEARTBEAT_SECONDS`. |
| Log pane | 260 px at the bottom, 520 px at the right; at least 120 and 300 px | Room for about 11 lines of output at the bottom, or 80-column lines at the right. |

## My mistakes

- My T1 change broke 8 existing hook tests (finding 3). `fy test` caught it before the commit; I fixed the copy rather than move cargo's output out of the repo, which the brief's "`target/` is gitignored" implies stays put.
- My first `kill_tree` ended the launcher before reading the tree (finding 1). The Stop test caught it.
- The log pane's run header showed a literal "null" after a run ended. No test caught it; I saw it in the window. It is fixed, and the page test now checks the header's parts.
- The T3 page test was written after the pane's code, against rule 1, and passed on its first run. I checked that it can fail by breaking the line append: it failed at the first line, and I reverted. The server-side tests (`test_ui_actions.py`) were written first and watched fail.
- Tooling only, no effect on the repo: PowerShell 5.1 strips inner double quotes from native arguments, which broke my first window-driving run. The steps now go through files.

## Commits

`3d355f6` T0 (crate, lock, vendored xterm 5.5.0 and fit addon 0.10.0, icons) · `99b03fa` T1 (the window, `fy workbench`, the hook-test copy fix) · `9e1617a` T2 (the panes group) · `3a0f94a` T3 and T4 (actions, the log pane, CONVENTIONS).

## Tests

- `cargo test --offline` (tools/workbench): 11 passed. Stubs first: 0 passed, 11 failed.
- `fy test` before each commit, 8 workers, `FY_BUILD_WORKERS=4`:
  - T0: 765 passed, 1 skipped in 38 files; 3223 reused; 155.4 s.
  - T1: 589 passed, 1 skipped in 30 files; 3409 reused; 136.2 s.
  - T2: 696 passed, 1 skipped in 42 files; 3311 reused; 151.5 s.
  - T3 and T4: 579 passed, 1 skipped in 29 files; 3464 reused; 141.2 s.
- `fy state` at `3a0f94a`: 510 passed, 1 skipped in 30 files; 3533 reused; 125.6 s; 4014 passed, 0 failed, 25 skipped in all.
- How I checked the window: three launches for G-A1 and G-A2; screenshots of the front door, the Claude tab, the roadmap's map, and the log pane docked bottom and right, all shown to Joe in the session. The real-repo actions were driven through WebView2's DevTools port, opened for that launch only. The window was closed after each check.

## Questions for Joe

1. Continue to Part B in this session? (Recommended: yes.)
2. Add `tests/test_workbench.py` to `tools/testkit/allow.py`'s browser files, accepting one full rerun? (Recommended: yes, as the last commit before a nightly run.)
3. Keep the pane keys `g c`, `g s`, `g k`, `g p`?
4. Accept that the top bar overflows below 1100 px with the rework pill showing, or have the panes collapse to icons there?
