# tools/workbench: the workbench's desktop shell

Authored. Workbench brief 1 (`docs/briefs/architecture/workbench-brief1.md`). A thin Tauri 2 shell: it opens one window, starts and stops `fy ui` (the app in `tools/ui`, where all the logic lives) and, from Part B, hosts the Claude tab's terminal. Nothing else lives in Rust.

Start it with `python tools/fy workbench` (`--build` rebuilds first; `--port N` gives the server a fixed port instead of a free one). The first start builds it; a build takes a few minutes.

## Layout

| Path | What |
|---|---|
| `Cargo.toml`, `Cargo.lock` | the crate and its pinned dependencies: exactly T0's list (`tests/test_workbench.py` holds it) |
| `build.rs`, `tauri.conf.json` | Tauri's build step and configuration |
| `src/` | the shell; `src/splash/` is the one local page, shown while `fy ui` starts or when it fails |
| `icons/` | `icon.svg`, the app's brand mark, rendered to `icon.png` (1024 px, headless Edge: `msedge --headless --default-background-color=00000000 --window-size=1024,1024 --screenshot=icon.png icon.svg`) and turned into `icon.ico` by `cargo tauri icon icon.png` (only `icon.ico` and `icon.png` are kept) |
| `vendor/` | files the app's panes load, copied from their published packages, with `VENDORED.md` |
| `target/`, `gen/` | cargo's build output and the schemas `tauri-build` writes; both gitignored |

## Tools on the PC

Rust (MSVC) with the VS Build Tools, WebView2 (Windows ships it), and `tauri-cli` 2, installed once with `cargo install --locked tauri-cli --version ^2` (a tool on the PC, not in the repo). `cargo test --offline` in this directory runs the shell's own tests.
