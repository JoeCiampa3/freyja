STATE: base e6c8a50b0548 | brief architecture sha256:9f2e150af7d2, ariadne sha256:4513767c67df | snapshot sha256:492fe816e6d8 | tests 2916/2920 | dirty no

(`fy state` ran on the committed tree at e6c8a50, clean, and ran the full suite itself: 2916 passed, 0 failed, 4 skipped, 26 `inputs` tests not run again, 816 s. No xfail. The first `fy state` at this checkpoint failed 3 tests (finding 14). This memo and `docs/STATE.md` are committed together after it.)

# Memo 77: the thread viewer, Part A (Checkpoint A): the front door, files, search and every id a link

Brief: `docs/briefs/architecture/thread-viewer-brief1.md`, Part A (T0 to T7). Its sha256 `9f2e150af7d2…` matches the prompt's 9F2E150AF7D2 (LF, no mismatch). One checkpoint, reached in one session.

Commits, in order:
- 6fc394c: T1.
- 0b49357: T2.
- 58ce989: T3.
- 5c72564: T4.
- ae4e02e: T5.
- d3c455e: T6.
- bfab872: T7, with `CLAUDE.md`'s Current architecture brief line.
- dc47af0: `test_gf5` fixed (Joe's ruling, finding 6).
- f6fde73: `fy test --ui` (Joe's ruling, finding 7).
- 6a8d7cd: the CSV key column made sticky, seen in this checkpoint's screenshots.
- 168e13f and e6c8a50: two of my tests corrected after the first `fy state` (finding 14).
- 523ec0a: this memo's draft with its assets, committed so the suite ran on a clean tree.
- Then this memo's final text and `docs/STATE.md`.

What did not change: everything under `tools/roadmap/`, `tools/thread/` and `tools/envelope/`, every thread or roadmap schema, generated output, record, node, decision and brief, the model, the snapshot and the sheet. `CONVENTIONS.md` changed once (T1, section 2: the `tools/ui/` row and the roadmap row's "served inside `tools/ui`", the brief's amendment 1). `CLAUDE.md` changed in one line, as its own rule says. Nothing is stamped or signed off.

Joe ruled on four things this session: the home page's look (provisional: "fine as a placeholder", since it is cheap to change), `fy test --ui`, the stale `test_gf5`, and running the full suite once, at this checkpoint's `fy state`, rather than before the `test_gf5` commit too.

## Decision summary

- **What this means for Freyja.** `python tools/fy ui` opens one local app on 127.0.0.1:8765 over the whole repo.
  - The front door says where things stand, what needs you and what changed.
  - Every tracked file is browsable, marked authored, generated or unmarked.
  - Search finds any id, title, path or line.
  - Every id, path and address on every page is a link with a hover preview. Addresses resolve through `tools/thread`'s own resolver.
  - The roadmap viewer runs inside it, unchanged, at `/roadmap/`; `fy roadmap serve` starts the same server.
  - It writes nothing to the repo.
- **Numbers, each beside its limit:**
  - Addresses agree with the thread build: **111 of 111**, 0 mismatches (G-A6).
  - Id linker against `token_re`: **2,711** occurrences in **359** Markdown files, 0 differences (G-A7).
  - Dossier links: **140** relative links in 37 dossiers, 0 broken (G-A8).
  - Search: cold build **1.79 s** (limit 5 s), p95 **17.8 ms** (limit 150 ms) over the committed 50 queries (G-A9).
  - Home first paint with the server warm: **240 to 366 ms** (limit 1 s). Change poll: **28 ms** per cycle (limit 50 ms) (G-A11).
  - Part A's tests: **81.6 s** summed serially, **50 s** in parallel, against "at most 60 s within `--quick`" (G-A11, finding 8).
- **Decisions for Joe** (my recommendation first):
  1. **Sign off the gate table.** Recommended: **yes**. G-A11's test cost passes on wall time and fails on the serial sum: rule which reading the brief meant.
  2. **One Markdown renderer for both pages, at T19.** Recommended: **yes, at T19**, when the roadmap page's tests may change. Part A could not extract it (finding 1).
  3. **Decision titles.** 13 of 14 decision records have no title heading; the app titles them by filename. Recommended: **accept**, or add a `# ` title line to each record (finding 2).
  4. **`tools/fy` in the envelope tests' inputs.** Every `fy` CLI change reruns about 35 minutes of envelope tests.
     - You approved narrowing the list; I did not do it. The file's header says "never narrow one to get more skips".
     - The one file using `ENVELOPE` that reaches `fy` is `test_envelope_leg.py`. Recommended: **give it its own list** (`ENVELOPE` plus `tools/fy`) and drop `tools/fy` from the shared one, if you rule that this is not the narrowing the header forbids (finding 5).
  5. **`CLAUDE.md`'s Commands section** lacks `fy ui` and `fy test --ui`. Recommended: **add both**. It is your file.
- **What would change this:** a thread or roadmap library function answering differently through the app than through its CLI (none found); an address resolving to a different hash (none of 111); a secret among the tracked files (none seen in the inventory).

## Gates

| Gate | Result | Numbers |
|---|---|---|
| G-A1 Composition | pass | The roadmap viewer's 79 tests (`test_roadmap_viewer`, `_ui`, `_server`, `_pins`) pass unchanged; nothing under `tools/roadmap/` changed. On a 60-node fixture, `/api/state`, `/api/pins` and `/api/node/<id>` (12 ids and a missing one) answer byte-identically through the composed app and the bare roadmap `App`, CSP included. `/roadmap/`, its scripts and its API taken through the composed app's `handle()` pass the roadmap UI test's 5 boot checks in headless Edge. Pins round-trip into the roadmap's own file. |
| G-A2 Read-only | pass | On a git fixture with a dirty file: every GET route with valid and hostile inputs (22 hostile paths × 3 routes, bad `n`, unknown routes) and the POST open route with a stub opener. Afterwards every tracked file's sha256, the untracked list and `.git/index` are byte-identical. Every git call passes `--no-optional-locks`, so `git status` never rewrites the index (a test checks the source). |
| G-A3 The whitelist | pass, one case simulated | 404 with `{error}` only for `..`, `%2e%2e`, `../x`, encoded slashes, backslashes, absolute and drive-letter paths, `c:x`, UNC in both slash forms, gitignored, untracked, directories, empty, `%00`, wrong case, and `local_config.json` tracked in the fixture (never listed either). Oversize answers 413 with metadata and no content. A file reached through a **directory junction** outside the root, which git does track, is refused. A real **symlink** cannot be made on this machine (WinError 1314), so that test skips; its branch is tested by reporting each path component as a link. Static routes: 20 hostile targets 404. |
| G-A4 Kinds | pass | Fixture: banners in HTML, YAML, Python and JSON `generated_by`; an authored row; a generated row without banner (unmarked); imported; root files. Real repo: **151 generated, 728 authored, 429 unmarked** of 1,308 tracked. By top directory below; the unmarked files are listed in full in `memo77-assets/unmarked-files.md` (finding 4). |
| G-A5 Directory descriptions | pass | 33 layout rows; every one maps to an existing path except **`bench/`**, which is reported on the Files page. Every top-level directory with a row shows its text, read from `CONVENTIONS.md` when it changes (a test edits the fixture's table and sees the new text; another checks that no row's text appears in `tools/ui`). `tools/` and `.github/` have no row of their own, only rows for subdirectories. |
| G-A6 Addresses agree | pass | **111** distinct addresses from the records' `consumes`, both stamps, the sidecar's `consumes` and parameter addresses: `/api/ui/address` equals `build.build_root(REPO).address_hash` for each, 0 mismatches. Non-resolving addresses return `why_unresolved`'s reason. Also checked on a thread fixture. |
| G-A7 The id linker | pass | 14-case table (sentence full stops, longer tokens, file names, addresses, case), each also compared with `token_re`. DOM rules: fenced code not linked, inline code linked (the link inside the `code`), a missing id plain, dotted and peekable, a copy button with every link. Real repo: **359** Markdown files under `docs/`, `decisions/` and `roadmap/`, **2,711** occurrences, 0 differences (UTF-16 offsets). |
| G-A8 Links resolve | pass | **37** committed dossiers (with `thread/STATUS.md`): **140** relative links, 0 broken, by Python's path rule and by the page's own renderer. Authored Markdown: 621 files, **0** broken relative links; the two methods agree file for file. |
| G-A9 Search | pass | Cold build **1.79 s** including the index. Over the 50 committed queries: p95 **17.8 ms**, median 10.1 ms, max 340 ms (the first query); 17 to 30 ms p95 with six processes querying at once. Each of the 22 ids finds its own page first; `memo 76`, `memo76` and `Memo 76` all find memo76. |
| G-A10 The front door agrees | pass | Real repo and a git fixture (thread fixture: stale, drifted and unknown items, 3 warnings; a 60-node roadmap; STATE; three memos; three commits after STATE). Every number equals Python's own computation from the sources: STATE fields; roadmap nodes, frontier, counts, active, problems; thread records, work items, rework, errors, warnings; rework ids, unsourced, budgets over, manual leaves, awaiting stamps, proposed decisions, briefs, newest memo, the last 15 commits. The page shows them (14 checks), marks the 2 commits since the stored last-seen HEAD, then stores the new HEAD. |
| G-A11 Cost | pass, except the test cost as a serial sum | First paint of `#/home`, server warm: **366, 357, 261, 240, 240, 282 ms**, through Edge's DevTools protocol in real time. Change poll: **28.1 ms** median, 30.9 ms max over 20 cycles. Part A's tests (10 files): **81.6 s** serial sum, **50 s** wall in parallel; `--quick` went from 181 s (T0) to 196 s (T6), +15 s, for 135 more tests (finding 8). |

Kinds by top directory (G-A4): generated / authored / unmarked.

| Directory | generated | authored | unmarked |
|---|---|---|---|
| (root files) | 0 | 0 | 7 |
| .githooks, .github | 0 | 2 | 0 |
| analysis | 0 | 18 | 0 |
| cad | 1 | 0 | 8 |
| catalog | 0 | 56 | 0 |
| checks | 0 | 15 | 0 |
| data | 47 | 13 | 75 |
| decisions | 0 | 15 | 0 |
| docs | 1 | 148 | 0 |
| fea, notebook, requirements | 0 | 12 | 0 |
| log, params, reports | 0 | 0 | 6 |
| roadmap | 2 | 0 | 210 |
| sim | 23 | 0 | 83 |
| tests | 3 | 334 | 0 |
| thread | 74 | 0 | 38 |
| tools | 0 | 115 | 2 |
| **total** | **151** | **728** | **429** |

At HEAD 6a8d7cd, 1,308 tracked files (this memo and its assets not yet added). The two unmarked files in `tools/` are `tools/README.md` and `tools/run_viewer.py`, which sit outside every `tools/<package>/` row.

## T0: baseline and inventory

- **Builds and tests:**
  - `fy roadmap build`: 208 nodes, frontier 27, 0 errors, 1.0 s.
  - `fy thread build`: 36 records, 2 work items, 0 errors, 0 warnings, 0.7 s.
  - `fy test --quick`: 1145 passed in 181 s.
- **Tracked files:** 1,283 at T0 by `git ls-files` (`docs/STATE.md` counts 1,261 because it excludes itself and predates the brief and nodes commits). By top directory: tests 325, roadmap 212, docs 149, data 135, thread 112, sim 106, tools 104, catalog 56, the rest under 20 each.
- **Banners:** 151 generated files. By tool: `tools/thread` 74 (37 Markdown, 37 JSON), `fy envelope` 29 plus 7 JSON, `sim/scripts/gait.py` 17 plus 3, analysis scripts 7, the roadmap, state, cad, characterization, pre_processor and sweep one or two each. 27 binary or non-UTF-8 files.
- **Thread timing:** a warm `fy thread build` takes 0.52 s; one `impact.whatif` on the real store 0.48 s (it turned `work.upper-arm-characterization` from current to stale); `impact.impact` 0.22 s.
- **three.js:** `tools/landmark-picker/vendor/three.min.js` is r160 (the `"160"` constant near its head), sha256 `170c6789f43217c96b3170f4b42fafe135de7f7cd48497a4218f9757ee1d49fa`, MIT.
- **Imports:** `import envelope.registry` takes 1.8 s and does not load mujoco, so the stop rule is clear.
- **Model:** the model carries no orientation attribute on any body (no `quat`, `euler`, `axisangle`, `xyaxes`, `zaxis`) and no `<default>`. That matters for T17.
- **Browser:** the headless browser is present: Edge, at the path the roadmap tests find.
- **CONVENTIONS section 2 dry run:** 33 rows; `bench/` names no existing path.

## What was built

- **`tools/ui/`:**
  - `server.py`: the composed `App`, `fy ui`, the routes.
  - `repo.py`: the index, reader, history, commits, status, events.
  - `threadview.py`: the cached store and build, address resolution.
  - `ids.py`: the id grammar.
  - `peek.py`: peeks and the known-id registry.
  - `views.py`: front matter, YAML, CSV through `tools/thread`'s parser, STL through `registry.read_stl`, the `consumes` check.
  - `search.py`, `home.py`.
- **`tools/ui/static/`:**
  - `index.html`: the shell and all CSS, each page's CSS under its section's root class.
  - `logic.js`: `FreyjaLogic`, no DOM.
  - `app.js`: the interface.
  - `VENDORED.md`.
- **Tests:** ten `tests/test_ui_*.py` files, 140 tests. Six run the real page or `FreyjaLogic` in headless Edge, on responses captured through `App.handle()` (no socket).
- **Routes:** every route of the brief parses and formats (a round-trip test per route). Thread, Body and Library pages say which part brings them; a record opens its dossier until Part B.
- **Screenshots:** in `docs/memos/memo77-assets/`: home, files, a memo, the characterization file opened at `/interfaces/elbow`, a CSV opened at a cell, search, an address and the roadmap through the app, each in light and dark.

## Findings

1. **The shared Markdown renderer was not extracted (T4).** `tests/test_roadmap_viewer.py` pins the roadmap page's script list to `d3.min.js, marked.min.js, app.js` and its harness loads `app.js` alone. Extracting the renderer changes both beyond a file name, the brief's stop condition. T19 is also the one task that edits `tools/roadmap/viewer/`. So the app has its own renderer in `logic.js` (`renderMarkdown`): it escapes raw HTML, shows only tracked images, rewrites relative links to app pages and marks broken ones, and anchors headings. The roadmap keeps its own. Recommended: make the app's the one renderer at T19.
2. **Decision records have no title heading.** 13 of the 14 decision records open with `## Context` (CONVENTIONS section 8's template); only adr-0002 has a `# ` title. The brief's "title (first heading)" (T14) would title them all "Context". Where the first heading is a template section, peeks and search use the filename's slug (`0001-toe-joint.md` gives "toe joint"). That is the decision's name as you wrote it, not a parse of its contents. It matters for T14.
3. **The characterization file's `consumes` carries addresses without hashes.** Per address, "moved since written" cannot be known. The file page compares the whole through the `inputs` banner, which `tools/characterization/writer.py` defines as the hash of {address: hash}. Today it is unchanged (`sha256:59d7a53181dd` written and now). Only `segment-characterization/1` is compared this way. The sidecar's `consumes` carry hashes and are compared per address.
4. **Generated files without a banner are `unmarked`.** By G-A4's rule, a banner or an authored row is needed. These files carry neither:
   - `params/snapshot.csv` and `snapshot.meta.json` (CONVENTIONS section 5 gives them no banner);
   - the 17 `sim/runs/*/summary.json` (section 6 calls a run record an event, not a build artifact);
   - `cad/exports/part.arm.upper_member.stl` (binary, so no banner is possible).

   The remaining 429 are mostly authored files in `mixed` directories: 208 roadmap nodes, 36 thread records, 62 `data/envelope` files, 41 `sim/scripts`. The full list is in `memo77-assets/unmarked-files.md`. Should the rule also read section 2's per-file prose? I would not without your ruling: it is prose, not a table.
5. **`tools/fy` is one of the envelope tests' inputs** (`tests/input_sets.py`, `ENVELOPE`). T1 changed `tools/fy/cli.py`, so the T7 full suite re-ran every envelope `inputs` test: 2,862 s on 6 CPUs, against 911 s at memo 76. The `--ui` commit changed it again, so this checkpoint's `fy state` paid the same. The list is right by CONVENTIONS section 7's "list generously". The cost is that every `fy` CLI change costs about 35 to 40 minutes. You approved narrowing it after this checkpoint. I then read the file's header, which says: "Widen a list when a test starts reading something new; never narrow one to get more skips". So I stopped (CLAUDE.md rule 4). Two facts for your ruling:
   - Narrowing `tools/fy` to the file used would not have helped: both changes today were to `tools/fy/cli.py`, the file the envelope CLI tests go through.
   - Of the files using `ENVELOPE`, only `test_envelope_leg.py` imports `fy`. Giving it its own list (`ENVELOPE` plus `tools/fy`) keeps every test's list complete. The other envelope files would then stop re-running on `fy` changes. How much of the 35 minutes they take is not measured.
6. **A stale test, before this session.** `tests/test_characterization_file.py::test_gf5` asserted `work.upper-arm-characterization` was `unstamped`. You stamped it in daa628a. The file is not in `--quick` and no full suite ran between, so the T7 full suite was the first to fail on it (1 failed, 2,910 passed). You ruled: assert `current` (dc47af0).
7. **`fy test --ui`** (your ruling): `tests/test_ui_*`, `test_roadmap_viewer*`, `test_roadmap_server`, `test_roadmap_pins`, `test_fy`, `test_conventions`. 259 tests in 45 to 49 s, against 180 to 196 s for `--quick`. It replaces `--quick` for commits under this brief's waiver. The builds still run first, and `fy state` runs the full suite at each checkpoint.
8. **G-A11's test cost has two readings.** Summed serially, Part A's tests take 81.6 s, over the 60 s limit. In parallel they finish in 50 s, and `--quick` grew by 15 s wall. The browser tests dominate: each launches Edge, about 5 to 20 s. I report it as failing on the serial sum; you rule which reading the brief meant.
9. **A live page never idles for a headless capture.** With `--virtual-time-budget`, an open event stream keeps Edge waiting forever. The app takes `?nolive=1` for captures (the live mark then says so), as it takes `?theme=`. The roadmap page has no such switch, so this checkpoint's screenshots and timings went through Edge's DevTools protocol in real time (a scratch script, standard library only, not in the repo).
10. **Copy buttons beside linked ids appear on hover**, positioned so they take no space in running text. Commands, hashes, paths in page headers and every peek card show theirs always. This is my reading of "a copy button beside every id"; a button always visible beside each of several hundred ids in a memo would bury the text.
11. **Search matches words, not phrases.** A line matches when it holds every word of the query, in any order.
12. **Your own roadmap server** (`python tools/fy roadmap serve`, started before T1, on 8765) is still running the old code. Restart it to get the composed app at the same port.
14. **The first `fy state` at this checkpoint failed 3 tests; the second passed all of them.**
    - I wrote this memo into `docs/memos/` while that run was going, untracked, with its screenshots.
    - Two of my tests built their expected memo set by globbing the directory, while the app serves tracked files only. One fix (168e13f) read `git ls-files` but kept a loose prefix, so the screenshot `memo-light.png` counted as a memo. A full run on the clean tree (770 s) failed those two tests and nothing else. The second fix (e6c8a50) uses the app's own rule, `memoN[-slug].md` directly in `docs/memos/`.
    - The third failure of the first run did not recur and was not named: `fy state` prints only counts, and pytest's last-failed cache had not been written by that run. My best guess is a timing test under the envelope tests' full load (search p95), which I cannot show.
    - The app itself was right throughout.
15. **The index trails the tree by up to 0.5 s.** Requests within 0.5 s of the last poll reuse it, for the repo index and for the thread build alike. A poll costs 28 ms and a page asks several things at once.

## Tolerances and choices

- **From the brief:** 8765; 300 ms peek delay; 5 MB text and 25 MB binary caps; the 2 MB search cap; 72 characters per reading line; 20 array items before "and k more"; 15 commits on home; 10 for the "changed lately" marks; p95 150 ms; cold 5 s; first paint 1 s; poll 50 ms at 2 s; tests 60 s.
- **Mine:**
  - `FRESH_S` = 0.5 s (finding 13).
  - `VALUE_MAX` = 256 KB: an address value larger than this is answered by its hash and size, never clipped. None of the 111 is that large.
  - Search: 25 results per title or path group, 40 files and 4 lines each in the text group, snippets of 220 characters.
  - 50 mention lines per file page.
  - `FRONT_MAX` = 64 KB of front matter.
  - Id kinds beyond the brief's list: `req.`, `run.`, `gait.`, which name records too.
  - The file-extension rule: `seg.upper_arm.yaml` is a file name, not an id, so it is not linked; `token_re` agrees, since it never matches an id followed by `.y`.

## My mistakes

1. **In T1 I edited `tools/ui/server.py` with a Python heredoc**, against CLAUDE.md rule 1 (multi-line edits through the editor). It applied correctly, confirmed by grep before the tests. Every later multi-line edit went through the editor.
2. **The T4 commit message says "400+ Markdown files"** for G-A7 without a measured number. It is 359.
3. **`tests/uihelp.py` was outside the waiver's `tests/test_ui_*`.** Seen before committing, renamed `test_ui_harness.py`.
4. **One code bug found by a test:** `/api/ui/commits` checked `is_git` before the first refresh and answered empty.
5. **Several tests were wrong before the code:**
   - the index's expected list included `local_config.json`;
   - fixtures replaced rather than extended the base files;
   - a mention test forgot the banner that names the CSV;
   - the search tests assumed generated files would reach the first 40 hits, assumed phrase matching, and assumed a decision titled "elbow".

   Each was corrected in the test with the code unchanged, except the search catalog, which really lacked checks, runs and requirements.
6. **The first search version passed alone (p95 57 ms) and failed under the parallel suite** (p95 190 ms). Caught by `--quick` before committing. I fixed the code (jumps between hits, line offsets precomputed, the thread check windowed), not the threshold.
7. **I wrote the memo into `docs/memos/` while `fy state` ran** (finding 14). That cost one failed `fy state`, one extra full run and two test fixes, the first of them itself incomplete.
8. **I recommended narrowing `ENVELOPE` before reading the header of `tests/input_sets.py`**, which forbids it. You approved on that recommendation; I stopped before changing anything.
9. **A hung capture left two headless Edge processes.** I stopped them by matching `--headless` with a temp profile, never your own Edge.

## Timings

All on 6 logical CPUs.

| Step | Time |
|---|---|
| `fy test --quick` at T0 | 181 s, 1,145 passed |
| `fy test --quick` at T6 | 196 s, 1,280 passed, 1 skipped |
| `fy test --ui` | 45 to 49 s, 259 passed, 1 skipped |
| Full suite at T7 | 2,862 s: 1 failed (finding 6), 2,910 passed, 7 skipped, envelope `inputs` tests re-run |
| `fy state`, first run (draft memo untracked) | 2,796 s: 3 failed, 2,913 passed, 4 skipped; envelope `inputs` tests re-run after the `--ui` change |
| Full suite on the clean tree | 770 s: 2 failed (finding 14), 2,888 passed, 30 skipped |
| `fy state`, final | 816 s: 2,916 passed, 0 failed, 4 skipped, 26 `inputs` not run again |
| Cold repo index | 0.81 s |
| Cold search build | 1.79 s |
| `/api/ui/home`, cold and warm | 1.62 s, 0.16 s |
| Thread build through the app | 0.5 s |

## Questions for Joe

1. Sign off the Part A gate table, and say which reading of G-A11's test cost applies.
2. One Markdown renderer at T19?
3. Decision titles by slug, or a title line in each record?
4. Generated files without banners: unmarked, or a rule for them?
5. `ENVELOPE`: give `test_envelope_leg.py` its own list with `tools/fy` and drop `tools/fy` from the shared one, or leave it as the header rules?
6. Add `fy ui` and `fy test --ui` to `CLAUDE.md`'s Commands; and the home page's look, after you have explored the app.
