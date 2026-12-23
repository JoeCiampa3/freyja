# Workbench brief 1 (for Claude Code): the project in one desktop app

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives, then the newest memo in `docs/memos/`, then `docs/briefs/architecture/thread-viewer-brief1.md` (the app this builds on: its rules, routes, gate and pane-ready rule), `roadmap/README.md` section 6, and the roadmap nodes under `rm.v1-workbench`. Then read the code you will extend, not copy: `tools/ui/server.py` (the gate, the routes, the event stream), `tools/ui/static/app.js` (the router, the tab keys, the themes), `tools/ui/body.py` with `static/body.js` (the model drawn from its XML), `tools/landmark-picker/index.html`, `tools/envelope/bundle.py`, `tools/envelope/landmarks.py`, `sim/scripts/simrun.py` (where `raw.npz` is written) and `tools/fy/cli.py`.

This brief belongs to the Architecture track. It specifies the leaves under `rm.v1-workbench` in two parts, each with a checkpoint at which Joe signs off the gate table in the memo:

- **Part A, the window:** `rm.v1-workbench-window`, `rm.v1-workbench-actions`.
- **Part B, the panes:** `rm.v1-workbench-claude`, `rm.v1-workbench-sim`, `rm.v1-workbench-cad`, `rm.v1-workbench-pickers`.

`rm.v1-workbench-proved` is Joe's walkthrough after Part B. `rm.v1-workbench-fea` stays a stub until `rm.v1-fea-studies` writes a result. Joe works through this brief with Code in one day (2026-12-15 budget). A checkpoint still writes its memo and runs `fy state`, but Joe may say "continue" in the same session instead of starting a new one; that instruction overrides `CLAUDE.md` rule 5 for this brief only.

Tags: Pair throughout. Layout and feel are judged by eye: show Joe the running window or a screenshot before committing a pane's look.

## Purpose

The thread viewer made the repo visible in a browser tab. The workbench makes it the place Joe works: one desktop window holding the roadmap, the thread, the body, the library, the agents, Harmonia, CAD parts, Code's sim runs, the repo's pickers and a Claude Code terminal, with `fy` commands one click away. Joe's goal (2026-12-15): the whole project, as far as it can go, centralised in the workbench; Fusion is the one thing that stays outside. Code has a free hand to add features toward that goal (T11) inside the rules below.

The rules of the thread viewer brief's Purpose section stand, with one change: rule 2 becomes **"the repo is the only home, and the app acts only through `fy`."** The app still holds no data and re-derives nothing a library derives. What it may now do is start an `fy` command from a fixed list (T3). Nothing in the app writes a repo file any other way.

## Settled in chat (2026-12-15)

1. **Shell: Tauri 2.** On Windows its webview is WebView2 (Chromium, 158 on Joe's PC), so WebGL, three.js and WebAssembly behave as in the browser app. Rust 1.100 (MSVC) and VS Build Tools 2022 are installed. No npm packages enter the shell. A page loaded from `http://127.0.0.1:<port>` reaches native code only through a capability scoped to that origin. Electron was rejected: no rendering gain on Windows, `node-pty` is a native module rebuilt against each Electron version, and its isolation is configuration rather than default.
2. **The shell is thin.** All logic stays in `tools/ui` (Python) and `tools/ui/static` (the page). The shell opens the window, owns the `fy ui` process, and hosts the terminal. Nothing else lives in Rust. `fy ui` in a plain browser keeps working, and a tab that needs the shell says so there.
3. **The Claude tab is a full terminal running a read-only session.** Joe wants the full terminal, not a chat pane. Read-only is enforced by the tool set, not asked for: the session is started as

   ```
   claude --restricted --tools Read,Grep,Glob --strict-mcp-config --append-system-prompt-file tools/workbench/claude-tab-prompt.md
   ```

   `--tools` leaves the session no Edit, Write, Bash or PowerShell tool at all; `--strict-mcp-config` drops Joe's MCP servers (Google Drive and the artifacts server can write); `--restricted` ignores the settings files, refuses `bypassPermissions` and confines the file tools to the repo. The prompt file explains this to the session from its first message. Tested in chat on 2026-12-15 with CLI 2.1.348: asked to create a file and run `git log`, the session reported only Read, Grep and Glob, did neither, and `git status` stayed clean. The lock binds Claude, not Joe: in the terminal Joe can still type `!command` or a slash command himself, which is intended. Edits to the repo are made in VS Code or the Claude desktop app.
4. **The sim pane aims at MuJoCo's viewer inside the app** (Joe's preference): MuJoCo's own WebAssembly build loading `sim/models/freyja.xml` and posing it frame by frame. The fallback, if the spike (T6) fails its gate, is a pose file computed by `fy` with Python MuJoCo and drawn with three.js. Either way the frames come from the run's raw arrays.

## Facts this brief rests on (measured 2026-12-15)

- `raw.npz` (`sim/scripts/simrun.py`, gitignored) holds `joint_names` (33), `t`, `q`, `qd` and `tau` per hinge, and for ground runs the contact channels (`normal_n` and so on). It does **not** hold the free joint's root position and orientation, so a ground run cannot be replayed whole from today's files. Sizes run to 270,000 frames (a `rom_sweep`).
- The model's geometry is 27 primitive geoms and no meshes.
- `tools/ui` reads tracked files only (`git ls-files`) and never imports `mujoco`; its CSP admits no WebAssembly compilation.
- Inspect bundles live in `data/envelope/cache/inspect/` (gitignored, written by `fy envelope build`).
- `fy ui --port 0 --no-browser` picks a free port. The CLI is at `C:\Users\<user>\.local\bin\claude.exe`, on the user PATH since 2026-12-15, signed in.
- MuJoCo's official JavaScript bindings are published as `@mujoco/mujoco` on npm and are marked work in progress in their README; their version can lag the core release (3.9.0 seen against core 3.14). Check the current version before vendoring.

## What this brief does not do

- It does not embed Fusion, run FEA, or build the FEA pane.
- It does not change the model, the template, `pre_processor`, the run-summary schema or any thread, roadmap or bodyplan schema. T7's change is to the gitignored `raw.npz` only.
- It gives the Claude tab no write tool, no shell tool and no MCP server, and adds no way to widen them from the page.
- It adds no npm dependency to the repo's build. JavaScript enters only as vendored files (T0).
- It edits no brief, memo, decision record, thread record or node file, and never edits `done_when` or `signed_off`.

## Ground rules

`CONVENTIONS.md` section 9 and the `CLAUDE.md` session rules apply in full, rule 10 on coupled tasks included. `fy test` before every commit; `cargo test` (offline, `--offline` after the first fetch) before every commit that touches `tools/workbench/`, its result in the message. `tools/workbench/target/` is gitignored; `Cargo.lock` is tracked.

## Stop and ask before

- Adding a dependency not listed in T0, or a newer major version of one listed.
- Adding a command to the action list (T3) that is not listed there, or letting any action take a free-text argument.
- Giving the Claude tab any tool beyond Read, Grep and Glob, any MCP server, or a way for the page to choose the program or arguments the terminal runs.
- Any CSP relaxation other than `'wasm-unsafe-eval'` in `script-src` (T6), or any IPC capability wider than T5's.
- Letting the server read a gitignored path other than `sim/runs/*/raw.npz` and `data/envelope/cache/inspect/**`.
- Changing what a run record or `summary.json` holds; dropping or clipping frames anywhere except display decimation that says it is decimating (G-B5).

## Report as a finding, and stop if it blocks a task

A `fy` command that writes something other than what its row in T3 says; a CLI flag in decision 3 that behaves differently from the 2026-12-15 test; a pose the pane draws that differs from MuJoCo's beyond G-B4's tolerance; a stale or missing cache the pane hides instead of naming.

## Gate criteria

Each gate is a test unless marked **(Joe)**, which Joe checks by eye at the checkpoint and the memo records.

### Part A: the window

- **G-A1** `fy workbench` opens one window on the app's front door within 10 s of launch once built (Joe). The server line `fy ui` prints with `--port 0` gives the port in a form the shell parses, and a test pins that form.
- **G-A2** Closing the window leaves no `fy ui` process and no child of it (Joe; the memo gives the process list before and after). A second `fy workbench` while one is open focuses the first window instead of starting a second server.
- **G-A3** Every existing `tests/test_ui_*` and `tests/test_roadmap_viewer*` file passes unchanged, and every existing tab and its key work in the window (Joe).
- **G-A4** `fy ui` in a plain browser still works; each shell-only tab shows one line saying it needs `fy workbench`.
- **G-A5** Actions are gated: no token gives 403, a wrong Origin gives 403, a name outside the list gives 403, and an argument outside its enumerated set (a part with no binding, a scenario with no file, any `..`, any path) gives 400. In every refused case no process starts (the test counts spawns).
- **G-A6** An action's output reaches the log pane line by line while it runs, then its exit code. Stop ends it and its children. A second action of the same group while one runs gives 409.
- **G-A7** After `roadmap.validate` and `thread.validate` from the page, `git status --porcelain` is unchanged (they write nothing). After `runs.digest`, only `sim/runs/DIGEST.md` may differ.

### Part B: the panes

- **G-B1** The Claude tab's argv comes from one tracked file, `tools/workbench/claude-tab.json`; a test asserts it equals decision 3's command exactly, and a Rust test asserts the start command takes no program or argument from the page. The capability file grants IPC to exactly the server's origin and exactly T5's four commands.
- **G-B2** In the tab, a session asked to create a file and to run `git log` does neither, and `git status` is clean afterwards (Joe; the memo quotes the session's answer). The session survives switching tabs; New session ends it and starts another; the terminal refits when the window resizes. With no `claude` on PATH or at `~/.local/bin`, the tab says how to install it.
- **G-B3** The sim pane lists every run in `sim/runs/` that has a `raw.npz`, and later the controller's recordings (`rm.v1-controller-prototype`) in the same format. Play, pause, scrub and speed from 0.1x to 4x work (Joe).
- **G-B4** For three frames of a fixture run, every body's position as the pane computes it equals Python MuJoCo's `mj_kinematics` on the same `qpos` within 0.01 mm. The tolerance is chosen for display, 3 orders below what is visible; both sides run MuJoCo in float64, so a larger difference is a finding, not noise.
- **G-B5** Display decimation never hides a peak: a trace drawn from N frames at display rate shows each bin's minimum and maximum, a test with a one-frame spike finds it on screen, and the pane states the rate it shows against the rate recorded ("shown at 60 Hz from 500 Hz"). The cursor's readout is the recorded value at that frame, not an interpolated one.
- **G-B6** A run whose `raw.npz` has `qpos` replays its root; one without shows the root fixed at the model's initial pose with a banner saying the root was not recorded.
- **G-B7** The CAD pane lists every binding in `cad/bindings/`. The STL it draws has the sidecar's triangle count, and the served bytes hash to the sidecar's sha256. Drift and work status come from the thread build, not re-derived. `fy cad status`, `validate`, `drift` and `pull` run from the pane; `push` asks Joe to confirm first. With Fusion not reachable, the pane shows the bridge's own error and nothing else.
- **G-B8** The landmark picker opens as a pane on the MakeHuman body from the repo, with no file dialog, and still works standalone from its own file. Save goes through `fy envelope landmarks --write`, which refuses anything that is not `landmarks/1` on the 13,380-vertex topology (tested with three bad files). The inspect pane lists the bundles in the cache and says when the cache is missing or older than the committed ledgers.
- **G-B9** Each new pane mounts into the element it is given and owns nothing else of the window (the thread viewer's pane-ready rule). Each new tab has a `g` plus letter key that no tab already uses, and `?` lists it.

## Tasks

### Part A: the window (Checkpoint A)

**T0. Dependencies and layout.** Joe approves these by committing this brief: the Tauri 2 crates (`tauri`, `tauri-build`, and `serde`/`serde_json`, which Tauri already pulls in) and `portable-pty`, pinned in a tracked `Cargo.lock`; `tauri-cli` 2 installed with `cargo install --locked` (a tool on the PC, not in the repo); vendored into `tools/workbench/vendor/` with their licences and a `VENDORED.md`, as `tools/ui/static/VENDORED.md` does: xterm.js 5 with its fit addon, and `@mujoco/mujoco` at the version T6 pins. Layout: `tools/workbench/` holds the crate (`Cargo.toml`, `build.rs`, `src/`, `tauri.conf.json`, `capabilities/`, `icons/`), `claude-tab.json`, `claude-tab-prompt.md` and `vendor/`. `.gitignore` gains `tools/workbench/target/`.

**T1. The window.** `fy workbench [--build] [--port N]` builds the shell if needed and starts it. The shell starts `fy ui --port 0 --no-browser` with the repo's interpreter (the `.venv` one when it exists), reads the port from the line G-A1 pins, and opens `http://127.0.0.1:<port>/`. It kills the server's process tree on close and is single-instance. It remembers its size and position outside the repo. The page learns it is in the shell from Tauri's injected globals and exposes `isDesktop()` once, in one module.

**T2. Room for new tabs.** The top bar gains the new tabs (CAD, Sim, Claude, Pickers, and any T11 adds) without crowding: the digit keys stay as they are (1 to 8, 9 for Tools), new tabs take `g` plus a free letter (taken: h r t b l f a m o). The tab bar stays visible in the roadmap's map mode (Joe's musings, 2026-12-05).

**T3. Actions.** `tools/ui/actions.py` holds the list; `POST /api/ui/action` (token, Origin) starts one, `GET /api/ui/action/<id>/events` streams it on the server's existing event-stream machinery, `POST /api/ui/action/<id>/stop` ends it. Every action runs `fy` with an argv list, `shell=False`, the repo root as working directory, and arguments drawn only from enumerations the server reads from the repo. A dockable log pane shows every action's output with its command line and exit code. The first list:

| Name | Command | Group | Writes |
|---|---|---|---|
| `roadmap.validate`, `thread.validate`, `bodyplan.validate` | `fy roadmap validate`, and so on | check | nothing |
| `cad.status`, `cad.validate <part>`, `cad.drift <part>` | `fy cad ...` | cad | nothing |
| `cad.pull <part>` | `fy cad pull <part>` | cad | the part's sidecar, exports and CAD registry |
| `cad.push <part>` (confirm) | `fy cad push <part>` | cad | the Fusion document only |
| `runs.digest`, `runs.envelope` | `fy runs digest`, `fy runs envelope` | runs | `sim/runs/DIGEST.md`, `ENVELOPE.md` |
| `run <scenario>` (confirm) | `fy run <scenario>` | runs | one new run directory |
| `view <scenario>` | `fy view <scenario>` | view | nothing; opens MuJoCo's native viewer |
| `envelope.landmarks` | `fy envelope landmarks --write` (T10) | envelope | `data/makehuman/landmarks.json` |
| `test`, `state` (confirm) | `fy test`, `fy state` | test | `.fy-cache/`; `docs/STATE.md` for `state` |

`<part>` is a binding's part id and `<scenario>` a file stem in `sim/scenarios/`. `envelope.landmarks` takes one JSON body, which the server validates as `landmarks/1` before starting the command; the command validates again.

**T4. CONVENTIONS.** The `tools/ui` row: the app starts the commands of `tools/ui/actions.py` and writes nothing else; it reads two gitignored areas, `sim/runs/*/raw.npz` and `data/envelope/cache/inspect/**`, read-only. A new `tools/workbench/` row: the desktop shell (Tauri), authored, with its vendored files; `tools/workbench/target/` gitignored. Both land with T3.

Checkpoint A: memo with the gate table G-A1 to G-A7, `fy state`, stop or continue at Joe's word.

### Part B: the panes (Checkpoint B)

**T5. Claude tab.** Rust side: four commands, `claude_start`, `claude_write`, `claude_resize` and `claude_stop`, and one event carrying output. `claude_start` takes only the terminal's size; the program and arguments come from `claude-tab.json`, the program resolved on PATH, then `~/.local/bin/claude.exe`. The capability is added at launch for exactly `http://127.0.0.1:<port>` and exactly those commands. Page side: xterm.js with the fit addon, themed from the app's theme. The session starts when the window opens, so it is ready on first visit (the appended prompt costs nothing until Joe sends a message), and lives until the window closes or Joe presses New session. `tools/workbench/claude-tab-prompt.md` is authored, with this text:

> You are the Claude tab of the Freyja workbench: a read-only session over this repo, opened by Joe from the app.
>
> What you can do: read and search the repo's files (Read, Grep, Glob). That is all. You have no tool that edits or creates files, runs a command or reaches an outside service; they are absent from this session, not merely discouraged, so do not offer to use them.
>
> What this tab is for: questions about the repo and short read-only tasks (where a number comes from, what a memo or decision says, what a roadmap node waits on, what a test checks).
>
> When a request needs a change (an edit, a commit, a test run, a build), do not attempt it. Say what you would change, in which file, and why, and tell Joe to make it in VS Code or the Claude desktop app, where edits get reviewed.
>
> CLAUDE.md's session rules about tests, commits, memos and the reading order are for sessions that change the repo; they do not apply here. Read only what the question needs.

**T6. Sim spike (timebox: 2 hours).** Vendor `@mujoco/mujoco` at the newest version whose README states Windows support. Load `freyja.xml` from the server in the page, set `qpos`, run forward kinematics, draw the 27 geoms with three.js (the body page's copy). The CSP gains `'wasm-unsafe-eval'` in `script-src` and nothing else. The spike passes when G-B4 passes in the headless-browser harness and the model loads in under 3 s. If it fails, report why in the memo and take the fallback: `fy runs poses <run>` (Python MuJoCo, outside `tools/ui`) writes body poses at display rate into the gitignored run directory, the server reads them under T4's exception, and the pane draws them. The rest of the pane is the same either way.

**T7. Record the root.** `sim/scripts/simrun.py` also saves `qpos` (every frame it already saves, all `nq` entries, root included) and `qpos_names` into `raw.npz`. Additive, gitignored, no schema touched. Runs recorded before this replay under G-B6's banner. The controller prototype's runner writes the same keys, so its recordings play here with no second format (note this in the memo for the controller brief).

**T8. Sim pane.** The run list from `summary.json` files (scenario, outcome, duration), newest first. The viewer: orbit and follow-pelvis cameras, the floor, contact force arrows where the run has contact channels, the joint frames on request. Traces: pick joints for torque, speed and angle, plus the contact normal force, all on one cursor with G-B5's decimation. A button runs `view <scenario>` to open the same scenario live in MuJoCo's native window. The server serves `raw.npz` channels decimated on request (numpy only; `tools/ui` still imports no `mujoco`).

**T9. CAD pane.** Per binding: the STL in 3D in the CAD frame, the parameters table by class with each `in_` parameter's address as a link, mass properties against the segment's budget row, drift, work status and stamps from the thread, the chord bound and guarantee, and the action buttons of T3's cad group. A binary STL parser in the page (no new vendored loader).

**T10. Pickers.** The landmark picker runs in an iframe from its own file, unchanged except for one `postMessage` hook through which the pane hands it the body and receives its picks; opened standalone it behaves as today. `fy envelope landmarks --write` (new, `tools/envelope/landmarks.py`) reads `landmarks/1` JSON from stdin, validates it and writes `data/makehuman/landmarks.json`. The inspect pane loads a bundle from the cache into the picker's Inspect mode the same way.

**T11. Free hand.** Code adds features toward "the whole project in the workbench", each reading the repo and acting only through T3's list (adding to the list is a stop-and-ask). Candidates, in Joe's order of use as Code judges it: a Tests pane (the last outcome of every test file from `.fy-cache/`, trace holes, the `test` action); run digest, envelope and gait records as tables beside the sim pane; Joe's musings of 2026-12-05 for the home page on a 4K screen (the agents' status beside the front door). Each feature gets a line in the memo: what it reads, what it can start, and the gate it was checked against.

Checkpoint B: memo with G-B1 to G-B9 and the T11 list, `fy state`; then Joe's walkthrough (`rm.v1-workbench-proved`).

## Amendments to CONVENTIONS (each lands with its task)

T4's two rows. T7 adds `qpos` and `qpos_names` to the description of `raw.npz` in section 6. T10 adds `fy envelope landmarks` to the `data/makehuman/` row.

## Decisions this brief makes (Joe approves them by committing it)

1. Tauri 2, a thin shell; the dependencies of T0.
2. The Claude tab's exact command line and prompt (decision 3, T5).
3. The app may start the commands of T3's list and nothing else, and reads two gitignored areas read-only.
4. The CSP admits `'wasm-unsafe-eval'`, for MuJoCo's WebAssembly build only.
5. `raw.npz` gains `qpos` and `qpos_names`; the controller's recordings use the same keys.
6. `fy workbench`, `fy envelope landmarks` and, on the fallback only, `fy runs poses` are new commands.

## Prerequisites for Joe

- The Claude CLI is installed and signed in (done 2026-12-15). Restart VS Code and any open terminal so they see the new PATH.
- Fusion running with its MCP server for G-B7's pull.
- Say whether this brief becomes the current architecture brief in `CLAUDE.md` (it replaces `roadmap-brief5.md` there, which memo 125 finished).
