# Vendored files served to the workbench's panes

Authored. Workbench brief 1, T0 (`docs/briefs/architecture/workbench-brief1.md`; Joe approved these by committing the brief): xterm.js 5 with its fit addon, for the Claude tab's terminal (T5). No npm package enters the repo's build: each file is copied once, by hand, from the package's published tarball, and nothing is loaded from outside the app's server at runtime. `tests/test_workbench.py` checks the hashes below. T6 adds `@mujoco/mujoco` here at the version it pins.

| File | Package | Version | Licence | Licence text | sha256 of the file |
|---|---|---|---|---|---|
| `xterm.js` | `@xterm/xterm` (`lib/xterm.js`, a UMD build that defines `window.Terminal`) | 5.5.0 | MIT | `LICENSE-xterm` | `1f991ac3b4b283ebf96e60ae23a00a52765dd3a2e46fa6fdda9f1aab032f7495` |
| `xterm.css` | `@xterm/xterm` (`css/xterm.css`) | 5.5.0 | MIT | `LICENSE-xterm` | `ba8e6985669488981ccf40c0cefe3aba80722cb6c92de7ad628b0bd717faf2b6` |
| `addon-fit.js` | `@xterm/addon-fit` (`lib/addon-fit.js`, UMD, defines `window.FitAddon.FitAddon`) | 0.10.0 | MIT | `LICENSE-addon-fit` | `bdaefa370b1bfc42ee88d46fe6072400902a4d4b2d45cd93438dda9b23c97089` |
| `LICENSE-xterm` | `@xterm/xterm` (`LICENSE`) | 5.5.0 | | | `b569f629d00f2626a8100df2a1798210535621e42164dfd426a6fe5aac7b0ccd` |
| `LICENSE-addon-fit` | `@xterm/addon-fit` (`LICENSE`) | 0.10.0 | | | `e256f01188af527e4d06d21d06fbf785ae9c50d4b328bf03cbe0ba7f0aa4228f` |
| `mujoco.js` | `@mujoco/mujoco` (`mujoco.js`, the single-threaded ES module build) | 4.1.0 | Apache-2.0 | `LICENSE-mujoco` | `34ac064deba9c3444404fe1d0515c5b03666a3465160faf4fe2169eb3caed4ce` |
| `mujoco.wasm` | `@mujoco/mujoco` (`mujoco.wasm`) | 4.1.0 | Apache-2.0 | `LICENSE-mujoco` | `b4b59d8129e7435b1f756cbdd58b8b20bb52f79026efbb84866a18dc6483d42b` |
| `LICENSE-mujoco` | `google-deepmind/mujoco` (`LICENSE` at tag 4.1.0; the npm tarball ships none) | 4.1.0 | | | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |

Fetched on 2026-12-15 with `npm pack @xterm/xterm@5.5.0 @xterm/addon-fit@0.10.0` into an empty directory; the registry's tarball integrity values were `sha512-hqJHYaQb5OptNunnyAnkHyM8aCjZ1MEIDTQu1iIbbTD/xops91NB5yq1ZK/dC2JDbVWtF23zUtl9JE2NqwT87A==` (xterm) and `sha512-UFYkDm4HUahf2lnEyHvio51TNGiLK66mqP2JoATy7hRZeXaGMRDr00JiSF7m63vR5WKATF605yEggJKsw0JpMQ==` (fit). 5.5.0 is the newest stable 5.x (`@xterm/xterm` 6.0.0 exists; a newer major is a stop-and-ask under the brief); fit 0.10.0 declares the peer `@xterm/xterm ^5.0.0`. The files are byte for byte as published, so each script's last line still names a source map (`xterm.js.map`, `addon-fit.js.map`) that is not vendored: a browser's developer tools ask for it and get a 404, and nothing else reads it. Neither script uses `eval` or the `Function` constructor, so both run under the app's `script-src 'self'`.

MuJoCo (T6) was fetched on 2026-12-15 with `npm pack @mujoco/mujoco@4.1.0` into an empty directory (tarball integrity `sha512-o24tXKVpfg/cxTam0mw5jijh8X76yz3HFaCWmrgdV+e1/7+Fd/09HD6QXlLssF0YHSg8JlEhcfUDDwjg5k3ZZA==`), and its licence from `https://raw.githubusercontent.com/google-deepmind/mujoco/4.1.0/LICENSE`. The brief asked for the newest version whose README states Windows support; every published README (3.6.0 to 4.1.0) says Windows support "remains experimental", so Joe chose the newest (memo 126b). Only the single-threaded build is vendored (the `mt/` build needs cross-origin isolation headers). `mujoco.js` builds its bindings with the `Function` constructor (embind), which the app's CSP refuses, so it runs only in the worker `tools/ui/static/posing-worker.js`, whose response alone carries a script-src with `'wasm-unsafe-eval'` and `'unsafe-eval'` (Joe's choice after the spike; `tools/ui/server.py` `WORKER_CSP`). It loads `mujoco.wasm` from beside itself and fetches nothing else.

To upgrade one, fetch the new tarball the same way, replace the file, and update its row and the test's version.
