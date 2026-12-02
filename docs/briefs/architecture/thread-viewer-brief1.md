# Thread viewer brief 1 (for Claude Code): the repo made visible

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives, then the newest memo in `docs/memos/`, then `roadmap/README.md` sections 6 and 11, `docs/briefs/architecture/roadmap-brief1.md` and `roadmap-brief2.md` (the server and viewer this builds on), `docs/briefs/ariadne/stage3a-brief.md` (the thread, its dossiers and graph) and `docs/briefs/ariadne/thread-sources-brief.md`. Then read the code you will reuse, not copy: `tools/roadmap/server.py`, `tools/roadmap/viewer/app.js` (Part 1, the logic), `tools/roadmap/refs.py`, `tools/thread/cli.py`, `tools/thread/impact.py`, `tools/thread/render.py`, `tools/thread/edges.py`, `tools/thread/store.py`, and `tests/test_roadmap_viewer.py` with `tests/test_roadmap_viewer_ui.py` (the headless-browser harness).

This brief belongs to the Architecture track. It specifies the leaves under `rm.v1-thread-viewer`, in three parts with a checkpoint each. Each checkpoint ends a session and closes its leaves when Joe signs off the memo's gate table:

- **Part A, the front door:** `rm.v1-thread-viewer-api`, `rm.v1-thread-viewer-home`, `rm.v1-thread-viewer-files`.
- **Part B, the thread:** `rm.v1-thread-viewer-graph`, `rm.v1-thread-viewer-record`, `rm.v1-thread-viewer-stale`, `rm.v1-thread-viewer-impact`.
- **Part C, the library and the body:** `rm.v1-thread-viewer-library`, `rm.v1-thread-viewer-data`, `rm.v1-thread-viewer-body`, `rm.v1-thread-viewer-linked`.

`rm.v1-thread-viewer-proved` is Joe's walkthrough after Part C, not Code's.

Tags: Delegate, except T7 (home), T9 (graph) and T18 (body page), which are Pair: layout and legibility are judged by eye, so show Joe a screenshot or the running page before you commit the look. End each session with a few lines for Joe (the `CLAUDE.md` rule 6 decision summary, kept short); the full memo is for the next Code session.

## Purpose

The repo is about 1,260 tracked files: 77 memos, 46 briefs, 14 decision records, 36 thread records with their dossiers, 204 roadmap nodes, a 280 KB characterization file, CAD sidecars, envelope ledgers, run records and schemas. It is machine-readable everywhere and human-readable almost nowhere. The roadmap viewer solved this for one directory. Today Joe finds a number by knowing which file holds it, and follows a relation by opening the record, finding the id and opening the next file.

This brief builds one local app that makes the whole repo visible to a person. Its rules:

1. **Every id is a link and every address resolves.** An `rm.` node, an `adr-` record, a thread record, `memoNN`, a repo path or a `source#pointer` address, wherever it appears (Markdown, YAML, JSON, a table cell), is a link with a hover preview. An address also shows its value and hash. Nothing is a dead string.
2. **The repo is the only home.** The app holds no data. It reads tracked files and the libraries that own them, and it writes nothing to the repo. It never re-derives what a library already derives: status from `tools/roadmap`, everything about records from `tools/thread`, frames through `tools/envelope/registry`.
3. **Authored and generated are never blurred.** Every file and every view says which it is, and for generated output, by which tool, from which inputs, and whether it is behind its inputs.
4. **A front door.** The first page answers the question Joe asks when he sits down: what changed, what needs me, and where things stand.

The thread viewer the roadmap node names (dependency graph, relationship documentation, impact preview, stale trace, every dossier one click away) is Part B. Parts A and C are what make it worth opening.

## The app

One server, one port (8765), one process, built by composing the roadmap viewer's app rather than editing it.

- **`tools/ui/`**, a new package and a new row in CONVENTIONS section 2. It holds `server.py` (the composed app), the repo index, the file reader, the library parsers, search, lineage, the body poses, and `static/` (the page and its scripts). It imports `tools/roadmap`, `tools/thread` and `tools/envelope/registry`. It never imports `mujoco` or `adsk`; tests may import `mujoco`.
- **`fy ui [--port N] [--open QUERY] [--no-browser]`** starts it at the front door. `--open` takes an id, a path or an address and opens its page. `fy roadmap serve` starts the same composed server and opens the roadmap page, so the two can never disagree about the port. `fy ui` is the command name unless Joe renames it before committing this brief (`fy view` is taken by the MuJoCo viewer).
- **Pages.** `/` is the app (index.html with the token meta, as the roadmap's). `/roadmap/` is the roadmap page, served by the roadmap `App` with the prefix stripped, so its own tests keep passing at `/` against its own `App`. The roadmap's API routes (`/api/state`, `/api/node/`, `/api/events`, `/api/open/`, `/api/pins`, `/api/pin/`, `/api/unpin/`) pass through unchanged.
- **The gate** is the roadmap server's, reused: 127.0.0.1 only, Host and Origin checks, the token on every POST, the same Content-Security-Policy and security headers. No new header relaxes the CSP.
- **Routes in the app** are hash routes, so back and forward work and every view has a URL Joe can paste: `#/home`, `#/search?q=…`, `#/files/<path>`, `#/files/<path>?at=<pointer>`, `#/address/<address>`, `#/thread`, `#/thread/<record id>`, `#/thread/<work id>/why`, `#/impact?a=…&edit=…`, `#/lineage/<path>`, `#/body`, `#/library/decisions`, `#/library/decision/<adr id>`, `#/library/memos`, `#/library/memo/<n>`, `#/library/briefs`, `#/library/schemas`, `#/library/schema/<id>`, `#/library/checks`. Encode path and address segments; the router has a round-trip test for every route.
- **Pane-ready for `rm.v1-workbench`.** Each section mounts into an element it is given and owns nothing of the window beyond it. State lives in the hash. No global CSS leaks out of a section's root class.

### The server's routes

Data routes, all GET, all read-only, all JSON unless said otherwise:

| Route | Answers |
|---|---|
| `/api/ui/index` | Every tracked file: path, size, kind (`generated`, `authored`, `unmarked`), for generated files the banner's tool and inputs hash, the declared schema id if any, dirty (uncommitted changes), and each directory's description from CONVENTIONS section 2. |
| `/api/ui/file?path=P` | A text file's content with the same metadata, or, for a binary file, name, size and sha256. `&raw=1` serves PNG, SVG and STL bytes with their MIME type, for images and the body page only. |
| `/api/ui/history?path=P` | The commits that touched P (`git log --follow`): short hash, ISO date, author, subject. At most 50, newest first. |
| `/api/ui/commits?n=N` | The newest N commits (at most 100), each with the files it touched grouped by top directory. |
| `/api/ui/status` | `git status`: the dirty and untracked-but-not-ignored files, and HEAD. |
| `/api/ui/address?a=A` | The address resolved through `tools/thread`'s resolver, the one used by `fy thread`: value, hash, the file it lives in and its pointer, or the reason it does not resolve. |
| `/api/ui/search?q=Q` | Search results (T6). |
| `/api/ui/home` | The front-door digest (T7). |
| `/api/ui/peek?id=X` | The hover preview of any id: kind, title or purpose, status, and up to three key facts. |
| `/api/ui/events` | Server-sent events: `repo-changed` (HEAD, the git index or a tracked file's mtime or size changed) and `thread-changed` (a generated thread output changed). |
| `/api/thread/...` | Part B (T8). |
| `/api/library/...` | Part C (T14, T15). |
| `/api/body` | Part C (T17). |

Two POST routes, token required, neither writes to the repo. `/api/ui/open` asks the editor to open a tracked file, using the roadmap's `editor` module with a path the index supplies, never the request's own string. `/api/thread/impact` is described in T12.

### What the file reader serves

Tracked files only, the set `git ls-files` gives, read from the working tree (so an uncommitted edit shows, marked dirty). Nothing gitignored, nothing untracked, never `local_config.json`, whatever the request says. Paths are matched against the index, never joined onto the root from the request. Text is served up to 5 MB and binary up to 25 MB; anything larger gets its metadata and a 413. A root that is not a git repository yields an empty index and a problem the page shows: "not a git repository: the file views need git".

### The look

Joe values beauty and elegance, and this app commemorates Ariadne, so it should look like it does. The direction:

- Calm, dense and typographic. Reuse the roadmap viewer's palette, status colours, themes and chip style, so the two pages read as one app.
- Reading views (memos, decisions, briefs, dossiers) at about 72 characters a line with a table of contents from the headings.
- Monospace for ids, paths and addresses.
- Colour never carries meaning alone: status has a glyph and a word, as in the roadmap.
- One top bar on every page: Home, Roadmap, Thread, Body, Library, Files, the search box, the live indicator and the theme switch.
- Keys: `/` search, `g` then `h t b r l f` for the six sections, Esc closes, `?` lists the keys.
- Peek cards: hovering any id or address shows its preview after 300 ms; clicking navigates.
- A copy button beside every id, path, address and `fy` command shown.

## What this brief does not do

- It writes nothing to the repo. No endpoint stamps, pins a stamp, signs off, edits a record or node, or runs a build, a test, a simulation or `pre_processor`. Where an action belongs to Joe (stamping, signing off, rebuilding), the page shows the exact command with a copy button.
- It changes no thread schema, edge type, generated output, address grammar or hashing rule, and no roadmap schema or status rule. The one change to `tools/thread` is T17's additive model fields, which change no output.
- It does not teach `fy thread impact` to edit tracked files in memory (memo 76, decision 2). That is a separate tooling brief; T12 shows what the library can do today.
- It does not embed Fusion or MuJoCo, and does not render FEA. Those belong to `rm.v1-workbench`.
- It adds no dependency, Python or JavaScript, and no new vendored file. d3 and marked are served from `tools/roadmap/viewer/` and three.js r160 from `tools/landmark-picker/vendor/`, each from its one home (T1).
- It edits no brief, memo, decision record or node file, and never edits `done_when` or `signed_off`.

## Ground rules

`CONVENTIONS.md` section 9 and the `CLAUDE.md` session rules apply in full, rule 10 on coupled tasks included, except for the test-run waiver below.

**Test-run waiver (overrides `CLAUDE.md` rule 1 for this brief only, on Joe's instruction).** Before every commit run, in order: `python tools/fy roadmap build`, `python tools/fy thread build`, `python tools/fy test --quick`, then `python -m pytest checks/test_thread_checks.py`, which must report its tests passed (zero collected is a failure). T1 adds `test_ui_*.py` to `QUICK_GLOBS`. Each commit message names this waiver and gives the four results with their times. Every checkpoint runs `fy state`, which runs the full suite. The waiver holds while a commit touches only `tools/ui/`, `tests/test_ui_*`, `tools/roadmap/` (T1's composition hook and T19), `tools/fy/`, `CONVENTIONS.md` and `docs/memos/`. A commit touching anything else, `tools/thread/` in T17 included, loses the waiver: rule 1 applies, and its message says so.

Determinism: every JSON the server returns is sorted and stable for the same tree, so a test can compare it byte for byte. Timings are printed in the memo, never put in a response that a test compares.

JavaScript:

- No build step and no framework, as the roadmap viewer.
- Pure logic (routing, the id linker, layouts, the address grammar's display, tree shaping, chart scales, mesh parsing, pose composition on the client) lives in functions that touch no DOM, exposed on `window.FreyjaLogic`, so the headless tests run them against values Python computes independently.
- HTML is built from data only through the one safe Markdown renderer and DOM construction (`textContent`, `createElement`), never `innerHTML` with data. A test enforces this, as `tests/test_roadmap_viewer.py` does for `app.js`.
- Browser storage is used only for per-viewer conveniences (the last commit seen, the theme, a layout choice). Every access is in try/catch, and the page works with storage unavailable.

## Stop and ask before

- Adding any dependency or vendored file, or loading anything from outside the server.
- Any endpoint or code path that writes inside the repo, other than the roadmap's existing pins file.
- Any change to a thread or roadmap schema, an edge type, a generated output, the address grammar or the hashing rule.
- Importing `tools/envelope/registry` if it pulls in `mujoco` (T0 checks this). The body page's frame conversion then needs Joe's ruling.
- Changing a roadmap viewer test other than T19's additions. If extracting the shared Markdown renderer (T4) would change an existing roadmap test beyond a file name, stop.
- Serving any file outside `git ls-files`.
- Parsing a memo, brief or decision record by anything other than the conventions this brief names. A file that does not follow them is shown whole and listed as unparsed, never guessed at.

## Report as a finding, and stop if it blocks a task

- A tracked file that looks like a secret (a key, a token, a credential file name).
- A thread or roadmap library function that answers differently through the app than through its CLI on the same tree.
- Any address in a committed record, stamp or sidecar that resolves through the app to a different hash than the thread build computes.
- A broken relative link in a generated dossier. Broken links in authored Markdown are listed in the memo for Joe, not fixed.
- The model's body poses at q = 0 from the XML disagreeing with MuJoCo's by more than T17's tolerance.

## Gate criteria

Authored before the work (roadmap README section 8). Each is reported in its part's memo as pass or fail with its numbers, and Joe signs off the gate table. Do not change a criterion to make a result pass; a criterion that looks wrong is a finding. Times are measured on Joe's machine, warm unless said otherwise, and reported with the CPU count.

### Part A: the front door

- **G-A1. Composition.** The roadmap viewer's existing tests pass unchanged (report the count). Through the composed app, `/api/state`, `/api/node/<id>` and `/api/pins` answer byte-identically to the roadmap `App` on the same fixture root. A UI test loads `/roadmap/` through the composed app and passes the roadmap UI test's boot checks.
- **G-A2. Read-only.** A scripted session calls every GET route with valid and hostile inputs and the POST open route with a stub opener. Afterwards the root is byte-identical: the sha256 of every tracked file, the list of untracked files and `.git/index`.
- **G-A3. The whitelist holds.** On a fixture root with `git init`, each of the following answers 404 or 413 with no content: `..`, `%2e%2e`, a backslash, an absolute path, a drive letter, a UNC path, a symlink pointing outside the root, a gitignored file, an untracked file, `local_config.json` (even if tracked in the fixture), and an oversize file.
- **G-A4. Kinds.** Every file whose first line carries `GENERATED by` (in any comment syntax) or whose JSON has top-level `generated_by` is `generated`. Every file in a directory that CONVENTIONS section 2 marks authored, with no banner, is `authored`. Everything else is `unmarked`. On the real repo, report the counts by top directory and list the `unmarked` files for Joe.
- **G-A5. Directory descriptions.** Every row of CONVENTIONS section 2's layout table maps to an existing path or is reported, and every top-level directory shows its row's text. The text is read from CONVENTIONS at request time, never copied into `tools/ui`.
- **G-A6. Addresses agree.** For every address in every real record's `consumes`, every stamp and every sidecar's `consumes`, `/api/ui/address` returns the hash the thread build computes. Report the count; zero mismatches. An address that does not resolve returns the resolver's reason.
- **G-A7. The id linker.**
  - It uses the token rule of `tools/roadmap/refs.token_re`: ids inside longer tokens are not linked, and a sentence-ending full stop does not extend an id.
  - Ids in fenced code are not linked; ids in inline code are.
  - An id that names nothing is shown plain with a dotted underline and a "not found" peek.
  - A table of cases is the unit test. On the real repo, linking every Markdown file under `docs/`, `decisions/` and `roadmap/` finds the same id occurrences as Python's `token_re` over the same text, with zero difference.
- **G-A8. Links resolve.** Every relative link in every committed dossier resolves to an app route or a tracked file: zero broken. Broken relative links in authored Markdown are counted and listed, not failed.
- **G-A9. Search.** Cold index build at most 5 s on the real repo. p95 query time at most 150 ms over a fixed list of 50 queries (ids, paths, words; the list is committed with the test). For every id in that list, the first result is that id's own page.
- **G-A10. The front door agrees with its sources.** Every number on the home digest equals what Python computes from `docs/STATE.md`, `tools/roadmap` (counts, frontier, active, problems) and `tools/thread` (rework, unsourced consumption, budgets over, problems) on the real repo and on a fixture.
- **G-A11. Cost.** The tests Part A adds run in at most 60 s within `--quick`. The home page's first paint is at most 1 s after the request with the server warm, measured in the headless browser. The change poll costs at most 50 ms per cycle on the real repo at a 2 s interval.

### Part B: the thread

- **G-B1. Graph completeness.** The graph's nodes are exactly the records. Its edges are exactly `thread/graph.json`'s: authored only by default, all with the toggle. Counts and sets are equal on the real store and on the `general`, `reallocation` and `sources` fixtures.
- **G-B2. The registry is the documentation.** Every edge type's panel shows its `edge_types[].doc` from the graph file. A test asserts that no edge type's doc text appears in any file under `tools/ui/static/`.
- **G-B3. Layouts.** Both layouts (T9) are pure functions, and the same graph gives the same positions. At 300 records no two node boxes overlap. In the body layout, segments sit in the model's vertical order at q = 0, as Python computes it from the model.
- **G-B4. Record pages.** Every real record's page renders with no script error. Every chip resolves. The authored panel equals the record file's bytes, and the generated banner is shown.
- **G-B5. The stale trace agrees with `fy thread why`.** After the reallocation fixture's move, each stale item's page lists exactly the moved addresses `fy thread why --json` gives, with the stamped and current values and both hashes. The rework count equals T11's definition computed by Python.
- **G-B6. Impact agrees with `fy thread impact`.**
  - For 10 committed addresses and 5 committed edits on the `general` and `sources` fixtures and on the real store, the response equals `fy thread impact --json` field for field.
  - The root is byte-identical after every request, including the thread-sources brief's G5 case: `lc.src-adr#/evidence=[]` with `work.a-src-adr` stamped.
  - A second request while one runs answers 429, and a request past 30 s answers 504.
- **G-B7. Lineage agrees with the records.**
  - Upstream of `data/characterization/upper_arm.json`: the set of sources is exactly the sources of `work.upper-arm-characterization`'s `consumes`.
  - Downstream of `cad/sidecars/part.arm.upper_member.json`: it includes `part.arm.upper_member`'s mass address and the budgets and outputs built from it.
  - Both are checked by equality against Python.
- **G-B8. Scale.** On the 300-record fixture the graph page paints in at most 1 s, and a pan or zoom frame takes at most 50 ms.

### Part C: the library and the body

- **G-C1. Decisions.**
  - Every file in `decisions/` is listed with its front matter as `tools/thread/store` parses it (the same parser, imported).
  - Every `D<n>` label that the evidence resolver accepts gets an anchor.
  - Every evidence entry in the real records links to an existing anchor. Report the count.
- **G-C2. Cited-by.** For each decision, the cited-by list equals the union of:
  - records whose evidence cites it;
  - nodes whose `done_when.record` is its path;
  - token mentions of its id in `roadmap/nodes/`, `docs/memos/`, `docs/briefs/`, `decisions/` and `thread/records/`.

  It is checked against an independent Python scan.
- **G-C3. Memos.** Every memo is listed. For every memo with a `## Decision summary` heading, the summary shown is that section exactly. The STATE line is parsed where present. Report the counts with a summary, with a STATE line, and unparsed.
- **G-C4. Briefs.** The current brief of each track is the one `CLAUDE.md` names. Its sha256 (LF-normalised) equals `docs/STATE.md`'s. Each brief lists the memos that cite its path.
- **G-C5. Schemas.** Every `docs/schemas/*.json` renders. The files that declare each schema are listed. Report the counts.
- **G-C6. Data views tell the truth.** On the characterization file, the sidecar and every run summary, every number shown links to a pointer, and that pointer resolves to the number shown. An automated walk over each rendered page checks this.
- **G-C7. Body poses.** Each body's world position and orientation at q = 0, composed from the XML, equals MuJoCo's `xpos` and `xquat` at `qpos0` within 1e-9 m and 1e-9. Each hinge anchor equals `xanchor` within the same tolerance. The test imports `mujoco`; `tools/ui` and `tools/thread` do not.
- **G-C8. Parts in place.** Each CAD part's mesh, placed by its owner body's pose, has the world bounds that Python computes from `tools/envelope/registry`'s STL reader and the same pose, within 1e-6 m. The left copy is that mirrored in world y.
- **G-C9. One rotation.** Interface frames are converted from the CAD frame only through `registry.isb_to_segment`, called by the server. A test asserts that `tools/ui` holds no rotation literal for it and that the frames shown equal the function's output.
- **G-C10. Roadmap links.** The roadmap viewer's tests pass with only T19's added assertions. Every leaf whose `done_when` is `work` links to its work item. Every `decision` criterion links to the decision's library page.
- **G-C11. No blank pages.** An unbuilt thread, a record that fails validation, a missing `graph.json`, a non-git root and a server that stops each yield a visible problem banner, never a blank page. There is one UI test per case.

## Tasks

### Part A: the front door (Checkpoint A)

**T0. Baseline and inventory.** Nothing is committed; the findings go in the memo.

- Run `fy roadmap build`, `fy thread build` and `fy test --quick`, and record the counts and times.
- Count tracked files by top directory, and survey banners (how many files by each generating tool, and how many unmarked).
- Measure a warm `fy thread build` and one `impact.whatif` on the real store.
- Confirm the version of `tools/landmark-picker/vendor/three.min.js` from its header and record its sha256.
- Check whether `import tools.envelope.registry` pulls in `mujoco` (stop rule above).
- Check that the headless browser the roadmap UI tests use is present.
- Parse CONVENTIONS section 2's table in a dry run and list rows that name no existing path.

**T1. Package and composition.**

- `tools/ui/server.py`: an `App` with the roadmap `App` inside it, serving the routes above. It is tested through `handle()` without a socket, as the roadmap's is.
- `tools/ui/static/VENDORED.md` records the three files served from their homes, with versions, licences and sha256, and a test checks the hashes.
- Add `fy ui`, and make `fy roadmap serve` start the composed server at `/roadmap/` (the CLI calls `tools/ui`; the roadmap library does not import it). Add `test_ui_*.py` to `QUICK_GLOBS`.
- Amend CONVENTIONS section 2 (the `tools/ui/` row, and the `tools/roadmap/` row's "the local viewer's server" now composed by it).
- Gates: G-A1, G-A3 (static part).

**T2. The repo index, file reader and history.** `git ls-files -z` at start and on `repo-changed`; banner and schema detection; dirty marks from `git status --porcelain=v1 -z`; CONVENTIONS layout descriptions; `history`, `commits`, `status` and `open`. The schema map is built from each `docs/schemas/*.json`'s `$id`, so `schema: segment-characterization/1` in a file finds its schema with no hand-kept table. Gates: G-A2, G-A3, G-A4, G-A5.

**T3. Addresses and peeks.** `/api/ui/address` through the thread's own resolver: a store and build cached on the thread inputs' signature, as the roadmap backend caches on its watched files. Then `/api/ui/peek` for every kind of id: node, decision, record, memo, brief, schema, check, path and address. Gate: G-A6.

**T4. The shell.**

- `static/index.html`, the top bar, the router, themes and keys.
- The safe Markdown renderer: extract the roadmap's into one file both pages load, if the roadmap tests allow it (stop rule above).
- The id linker and the address link. Every rendered Markdown page gets a table of contents and heading anchors.
- Peek cards and copy buttons.
- Gates: G-A7, and the CSP and `innerHTML` tests.

**T5. The Files section (`rm.v1-thread-viewer-files`).**

- A directory tree with each directory's description, sizes, kind badges, a dirty mark, "changed in the last 10 commits" marks and a "hide generated" filter.
- A file page with a side panel: kind and banner, schema, history, the files and records that mention its path (search), and links to lineage (Part B) and "open in editor".
- Renderers by type:
  - Markdown: rendered, with front matter as a key-value panel.
  - YAML and JSON: a collapsible tree. Each node shows its JSON pointer, copyable as an address (`path#/pointer`). The field's `description` from the declared schema is shown on hover. Long arrays show their first 20 items and "and k more", expandable. Numbers are shown at full precision.
  - CSV: a table under CONVENTIONS section 3's rule (first column the key, `#` lines skipped), so a CSV address opens with its cell marked.
  - Images: inline.
  - STL: name, size, sha256, triangle count and bounds, plus "view on the body" (Part C).
  - Anything else: plain text with line numbers.
- `?at=<pointer>` scrolls to and highlights the value.
- A file carrying `consumes: [{address, hash}]` (sidecars, the characterization file) shows each consumed address with "unchanged" or "moved since written", against the current hash.
- Gate: G-A8.

**T6. Search.**

- An in-memory index over tracked text files under 2 MB, rebuilt on `repo-changed`.
- Results in groups, ids first: exact id and kind-prefixed id, then roadmap nodes, records, decisions, memos, briefs and schemas by title, then paths, then full text with line snippets. Generated files rank below authored ones.
- Filters by group and by top directory. `memo 76` and `memo76` both find the memo.
- Gate: G-A9.

**T7. Home (Pair; `rm.v1-thread-viewer-home` with T4 and T6).** One screen, four panels:

1. **Where things stand.**
   - `docs/STATE.md`'s STATE line, split into its fields, with the age of the last `fy state` and whether the tree has changed since.
   - Each track's current brief, linked.
   - The newest memo, linked.
   - Roadmap counts, the frontier size and active leaves, linked into the roadmap.
   - Thread counts.
2. **Needs Joe.**
   - The newest memo's decision summary, rendered.
   - Proposed decision records, with the node whose `done_when` cites each.
   - Manual leaves that are ready or active (sign-off candidates).
   - Leaves whose `work` criterion is `awaiting` (a stamp outstanding), each with its `fy thread stamp` or `fy cad stamp` command.
   - The rework queue, `unsourced-consumption` warnings, budgets OVER, waivers past `review_by`, and roadmap and thread problems.
   - Each line links to its page. An empty panel says so.
3. **What changed.**
   - The last 15 commits, with their files grouped by area (records, nodes, decisions, memos, briefs, data, CAD, tools).
   - Commits since this browser last looked are marked; the last-seen HEAD is kept in browser storage.
   - Uncommitted changes, if any.
4. **Pinned.** The roadmap's pins, then the records, files and decisions Joe stars in this app. App stars are browser storage only; roadmap pins stay the roadmap's file.

Gates: G-A10, G-A11.

**Checkpoint A.** Write the memo (rule 6), with the gate table G-A1 to G-A11, the T0 inventory, the unmarked-file and broken-link lists, the timings and a screenshot of each Part A page in both themes saved under `docs/memos/memoN-assets/`. Run `fy state` and stop. Part A alone must leave Joe a working app: home, files, search and every id clickable.

### Part B: the thread (Checkpoint B)

**T8. The thread API.**

- `/api/thread/graph`: `graph.json` as written, plus the staleness note below.
- `/api/thread/record/<id>`: the derived document, the authored YAML text, the dossier Markdown and, for a work item, every stamp newest first with the baseline and pins marked.
- `/api/thread/status`: STATUS.md's content as structured data from the build, not parsed back out of the Markdown.
- `/api/thread/why/<work id>`: what `fy thread why --json` gives.
- Every response says when a thread input (records, stamps, decisions, the snapshot, the model) is newer than `graph.json`: "the generated thread is behind its inputs: run `python tools/fy thread build`". The page shows that as a banner and keeps working.
- Gate: part of G-B1.

**T9. The graph page (Pair; `rm.v1-thread-viewer-graph` with T8).** Two layouts, chosen with a toggle and remembered.

- **Body.** Segments sit at their right-side body origins at q = 0 in a front view, with the robot's right on the viewer's left, and joints at their hinge anchors, so the graph is drawn over the body. Parts cluster beside the segment that houses them, load cases beside their `contact_in` or `zone_in` segment, work items beside the record they are `of`, and interfaces between their two ends. Positions come from T17's poses through `/api/body`, so Part B's body layout lands in Part C. Until then, Body falls back to a fixed vertical order from the model's parent chain.
- **Layers.** One column per kind: load cases, segments and joints in body order, parts, interfaces, work items.

Node marks:

- Kind is shown by shape and status by fill.
- A work item carries its work-status glyph.
- OVER (any budget) and unsourced marks are drawn on the node, never by colour alone.

Edges:

- Authored edges only by default; a toggle shows derived edges.
- Filter checkboxes per edge type are built from the registry.
- Hovering an edge shows its type's doc; clicking opens the edge panel: the registry doc, both ends, and the instance's data (the claim arithmetic on `housed_in`, the consumed addresses into that record with hashes on `consumes`, the evidence entries on a load case's links).

Focus:

- Clicking a node focuses its neighbourhood, capped at 25 nodes as the dossier is, and shows its peek panel. Double-click opens the record page.
- Arrows move across edges, Enter opens, and `f` fits.
- The focus and the open edge are in the URL.

A "work item lens" highlights, for one work item, every record whose addresses it consumes, with a count of addresses per record. `work.upper-arm-characterization`'s 111 addresses become a picture.

Gates: G-B1, G-B2, G-B3, G-B8.

**T10. The record page (`rm.v1-thread-viewer-record`).**

- The dossier rendered with its links rewritten to app routes, relation values as chips and the Mermaid fence replaced by a small focused graph.
- The generated view and the authored YAML side by side, each labelled, with the generated banner visible.
- For a segment:
  - the snapshot values with their sheet sources;
  - its envelope, from `data/envelope/<name>_R.yaml` for a bilateral segment and `<name>.yaml` otherwise, with the coronal and sagittal silhouettes where those PNGs exist (the naming rule is stated in the page's code once);
  - its characterization file, if `data/characterization/<name>.json` exists, linked to its data view.
- For a load case: evidence with its admissibility, each citation linking to the decision clause or the literature row.
- For a work item: its output file and the consumed addresses grouped by source with current hashes.

Gate: G-B4.

**T11. The stale trace (`rm.v1-thread-viewer-stale`).**

The rework count shown in the top bar is the sum of:

- stale, drifted and unknown work items;
- `unsourced-consumption` warnings;
- budgets OVER;
- proposed records that an active work item consumes;
- thread errors.

The `#/thread/<work id>/why` page shows:

- each moved address with its stamped and current values side by side, whole (not clipped), with both hashes and a link to the address;
- the commits that touched the address's source file since the baseline stamp's time (stamp ids encode it);
- the baseline stamp, whether it is pinned, and the full stamp history with notes and authors;
- the `fy thread stamp` or `fy cad stamp` command for the item, with a copy button. The page never stamps.

Gate: G-B5.

**T12. Impact and what-if (`rm.v1-thread-viewer-impact` with T13).**

- `POST /api/thread/impact {address?, edits?}` calls `impact.impact` and `impact.whatif` in process on a fresh store. One request runs at a time, with a 30 s limit.
- The page is reached from any address popover ("what depends on this?") and from an edit box that takes `address=YAML value` lines, parsed by the library's own parser.
- It shows the work items and outputs an address touches and, for edits, the outputs that would change, status changes as before-and-after chips, new warnings, and errors in a banner. "Nothing is written" is stated on the page.
- Gate: G-B6.

**T13. Lineage.** `#/lineage/<path>` for any file.

- Upstream: the work item whose `output` is the file, with its consumed addresses grouped by source file, recursively through each source that is itself a work item's output, to depth 4. Where the file is generated without a work item, show its banner's tool and inputs text and say the lineage there is the banner's prose, not addresses.
- Downstream: the work items consuming addresses into it, and the generated outputs the thread build records as built from it (`Build.sources`).
- It is drawn as a left-to-right fan with d3, and every box is a link. The record page and the file page both link here.
- Gate: G-B7.

**Checkpoint B.** Write the memo with G-B1 to G-B8, timings, screenshots of each Part B page in both themes, and the 300-record fixture graph. Run `fy state` and stop.

### Part C: the library and the body (Checkpoint C)

**T14. Decisions, memos and briefs (`rm.v1-thread-viewer-library` with T15).**

Decisions:

- The index shows id, title (first heading), status, date, clause count, amendment count and cited-by count, with a status filter.
- A decision page renders the record with a front-matter panel, its `links` as chips, an anchor per `D<n>` clause (bold run or heading, as the evidence resolver defines it), Amendments set apart, the superseded chain both ways, and cited-by grouped by kind with line references.
- Gates: G-C1, G-C2.

Memos:

- A timeline, newest first: number, title, the brief it names (its `Brief:` line), its date (the date of the first commit adding it) and its STATE line's fields.
- A memo page puts the decision summary first in its own panel, then the whole memo with every id linked, and lists the roadmap nodes and records it mentions.
- Gate: G-C3.

Briefs:

- Grouped by track (directory), with each track's current brief marked, its LF-normalised sha256, the memos citing its path and the roadmap nodes mentioning it.
- Gate: G-C4.

**T15. Schemas, checks, catalog and requirements.**

- **Schemas:** each `docs/schemas/*.json` shown as documentation: properties as a nested table of name, type, required, constraints and description, `oneOf` branches as tabs, and the files that declare it. Gate: G-C5.
- **Checks:** every check id with its tier and last result (from `docs/STATE.md`), the file and line defining it (found by the `@pytest.mark.check("<id>"` marker), its waivers from `checks/waivers.yaml`, and any node whose `done_when` names it.
- **Catalog and requirements:** generic lists of their files with front matter. `requirements/` shows "none yet" until a `req.` file exists.

**T16. Data views (`rm.v1-thread-viewer-data`).** Views chosen by the file's declared schema, each falling back to the generic tree. Each is read from the schema and the file, never from a field list typed into the JavaScript where the schema can supply it.

- `segment-characterization/1`, one view the whole Ariadne loop will reuse per segment:
  - anchors with their error bars;
  - interface frames;
  - the governing loads per interface, as a table with each fall case's direction family and governing row marked;
  - ROM;
  - volume;
  - the static sweep as line charts, hinge torque against joint angle, one line per row;
  - the swing loads.
- `cad-sidecar/1`: parameters coloured by class (`in_`, `dv_`, `dr_`) with their addresses, mass properties, exports, drift, timeline health and the `consumes` freshness of T5.
- `run-summary/1`: the joints table (peak torque, speed, power, ROM used against limit, limit-hit fraction), contacts, balance and checks; `DIGEST.md`, `ENVELOPE.md` and `GAIT*.md` rendered.

Every number shown links to its pointer. Gate: G-C6.

**T17. Body poses and the body API (`rm.v1-thread-viewer-body` with T18).**

- In `tools/thread/store.Model`, add `pos` and `quat` per body as written in the XML. This is the one change to `tools/thread`. It is additive, and the thread's generated outputs stay byte-identical: assert it, and report the thread build's output hashes before and after. Any orientation form other than `quat` is reported, not converted, and T0 says which forms the model uses.
- In `tools/ui/body.py`, compose each body's world pose at q = 0, and each hinge anchor in the world.
- `/api/body` answers:
  - the bodies with poses and parent links;
  - the segment records bound to them;
  - the hinge anchors per joint record;
  - each CAD part with its mesh path, owner body, sides and component entry, from the sidecars;
  - each characterization file's anchors and interface frames, converted to the owner body frame through `registry.isb_to_segment`;
  - each segment's mass budget, work statuses and fall contacts.
- Gates: G-C7, G-C9.

**T18. The body page (Pair).** three.js r160, with a small orbit control written here; three's examples are not vendored. The page shows:

- The skeleton: each body origin linked to its parent's, with hinge anchors as joint markers, both sides. Each segment is a pickable shape along its parent-to-child axis. Hover shows its peek; click opens its record.
- **Section rings.** Where a segment's envelope ledger and section CSV carry enough to place each station's section in the model body frame (station, centre and half-widths), the body is drawn as translucent elliptical rings per station. If they do not, the page ships without rings and the memo says what is missing. No skin mesh is loaded: the registered MakeHuman mesh is not a tracked output, and loading `data/makehuman/` unregistered would put the skin in the wrong place.
- CAD parts at their places from their canonical STL, the left side mirrored. The STL parser is a pure function (binary and ASCII), tested against the registry's reader.
- Interface frames as axis triads with their error bars as spheres, from the characterization file.
- Colour by work status, by mass budget used, or by the count of fall cases that strike the segment, with a legend.
- Camera presets front, side, top and fit.
- Every part and frame links to its sidecar or characterization view.
- Gate: G-C8.

**T19. The roadmap and the app link both ways (`rm.v1-thread-viewer-linked`).** This is the one task that edits `tools/roadmap/viewer/`.

- The shared top bar on the roadmap page.
- A leaf whose `done_when` is `work` shows the work item's status and links to its record page.
- A `decision` criterion links to the decision page.
- An `artifact` criterion links to the file.
- Node bodies get the id linker.
- A record's References section links its nodes to `/roadmap/#/node/<id>`.
- `fy roadmap serve --focus` keeps working.
- Gates: G-C10, G-C11.

**Checkpoint C.** Write the memo with G-C1 to G-C11, timings, screenshots of each Part C page in both themes, and the body page from the front and the side. Run `fy state` and stop. Then Joe walks `rm.v1-thread-viewer-proved`.

## Budget

This is a large brief by design. Each part is one session if it goes well. If a part runs past two sessions, stop at the end of the second, report what is done, and let Joe decide whether to cut the rest of that part. Each checkpoint leaves a working app, so cutting is safe: after Part A, Joe has the front door, files, search and every id clickable.

## Amendments to CONVENTIONS (each lands with its task)

1. **Section 2 (T1).** A `tools/ui/` row: "the local app over the repo (thread viewer brief 1): composes the roadmap viewer's server; the repo index, file reader, address and peek service, search, the library parsers, lineage and the body poses; static files in `static/`; reads tracked files through `git ls-files` and writes nothing to the repo; imports neither `mujoco` nor `adsk`; `fy ui` calls it." The `tools/roadmap/` row's viewer clause gains "served inside `tools/ui`".
2. **Section 2 (T17).** The `tools/thread/` row: the model reader also carries each body's `pos` and `quat` as written, read by `tools/ui` for the body poses and by nothing in the build.

## Decisions this brief makes (Joe approves them by committing it)

1. One app, one server, one port. `tools/ui` composes the roadmap viewer. `/` is the front door and `/roadmap/` the roadmap. `fy ui` and `fy roadmap serve` start the same server.
2. Read-only toward the repo. The only writes are the roadmap's existing pins file and the editor launch. What-if is a token-gated POST that writes nothing. Stamping, signing off and building stay Joe's, shown as commands.
3. Tracked files only, through `git ls-files`, with size caps. Gitignored and untracked files are never served.
4. Every id is a link under the roadmap's token rule. Every address resolves through the thread's own resolver. Hover previews everywhere.
5. Authored, generated or unmarked is shown on every file, decided by the CONVENTIONS section 4 banner and the section 2 table, never by a list kept in `tools/ui`.
6. No new dependency or vendored file. d3, marked and three.js are served from their existing homes, with their hashes recorded in `tools/ui/static/VENDORED.md`.
7. Python in `tools/ui` imports no `mujoco`. Body poses are composed from the XML through an additive model field in `tools/thread`, and checked against MuJoCo in a test.
8. Frames are converted only through `registry.isb_to_segment`, and meshes are placed in the model body frame as CONVENTIONS section 8 defines the canonical STL.
9. Memos, briefs and decisions are parsed only by the conventions named here (the `## Decision summary` heading, the STATE line, the `Brief:` line, decision front matter and `D<n>` labels). Anything else is shown whole and listed as unparsed.
10. Browser storage only for per-viewer conveniences (last seen, theme, layout, app stars).
11. The command is `fy ui`.

## Prerequisites for Joe

- Commit this brief with the roadmap edits that accompany it (`roadmap/nodes/rm.v1-thread-viewer*.md`). Committing approves the decisions and amendments above.
- When Code should start, point the "Current architecture brief" line in `CLAUDE.md` at this file, and prompt Code with its path, its `sha256sum` prefix and "Part A".

## Amendment 1 (2026-12-01, after memo 77)

Joe's rulings on memo 77 and the follow-ups from it. Where this amendment and the text above differ, the amendment wins. Group AF runs first in the Part B session, before T8. Each AF task is its own commit, and its results open the Part B memo.

**Rulings.**

1. Part A's gate table is signed off. G-A11's test cost means wall time added to `--quick`, so it passed.
2. One Markdown renderer: at T19, `tools/ui/static/logic.js`'s `renderMarkdown` becomes the renderer of both pages. T19 may change the roadmap viewer's script list and test harness for that, and nothing else of its tests beyond T19's link assertions.
3. Decision titles come from the filename's slug (`0045-upper-arm-characterization-contract.md` gives "upper arm characterization contract"). An optional front-matter `title:` wins where a record has one. No decision record is edited for this. T14's "title (first heading)" is replaced by this rule.
4. The test-run waiver's commit run is `fy test --ui` in place of `fy test --quick` (Joe's ruling in the Part A session). The roadmap and thread builds still run first, and `checks/test_thread_checks.py` still runs when a commit touches `tools/thread/`.
5. The home page's look stays provisional until Joe has used the app. Do not restyle it unasked.
6. Number memo findings consecutively.

**AF1. One browser per test module.** The browser tests launch headless Edge once per module (or once per pytest-xdist worker), and each test reuses it with a fresh page or a reset document. Move Part A's browser tests to this first and report `fy test --ui` wall time before and after. Budgets for the cumulative wall time of `fy test --ui` on 6 logical CPUs: at most 70 s at Checkpoint B and at most 90 s at Checkpoint C. They are gates G-B9 and G-C12, and they replace G-A11's per-part test cost from Part B on.

**AF2. Timing assertions in the suite.**

- A timing test in the regular suite asserts a ceiling of three times its gate (search p95 450 ms, first paint 3 s, change poll 150 ms, and the same for every later timing gate).
- The gate numbers themselves are measured standalone at each checkpoint, with no other test running, and reported in the memo as memo 77 did.
- A test that fails under machine load says nothing about the app.

**AF3. `fy state` names failing tests.**

- When the suite fails, `fy state` prints the id of every failing and erroring test and writes them to `.fy-cache/last-failures.txt` (gitignored).
- Do this in `tools/state` or `tools/fy`, never in `tools/testkit`: a testkit change re-runs every `inputs` test. If it cannot be done outside `tools/testkit`, stop and ask.
- The commit loses the waiver (rule 1 applies) and says so.
- Test: a deliberately failing test in a fixture run is named in the output and the file.

**AF4. Kinds from CONVENTIONS.** CONVENTIONS section 2 now carries a "Kinds of tracked file" table (Joe, 2026-12-01). It adds the kinds `event` and `imported` and the order: banner, then the table, then the directory row, then unmarked.

- Replace G-A4's rule with that order. Read the table from `CONVENTIONS.md` at request time, as T2 reads the layout table.
- Show all four kinds and unmarked on the Files page, with each pattern row's "Made by" text in the file's side panel.
- A banner on a file the table calls anything but generated is a problem shown on the page and listed in the memo.
- Gate G-AF4:
  - every pattern row matches at least one tracked file, or is reported;
  - the counts per kind by top directory are reported;
  - the remaining unmarked files are listed in full.

  Joe expects 15 to remain: the 9 files of `sim/archive/`, `data/envelope/leg_R_trial.json`, `sculpt_attribution.json`, `v2_check.json` and `v2_prediction.json`, `sim/runs/MUJOCO_LOG.TXT` and `tools/run_viewer.py`. They are for him to classify or untrack, not for Code.

**AF5. The `ENVELOPE` inputs split, only with proof.** For every test file whose `inputs` marker uses `ENVELOPE`, check two things:

- statically, that it imports nothing under `tools/fy` and starts no subprocess that runs `fy`;
- at runtime, under a run of that file alone, that no module from `tools/fy` is in `sys.modules` and no subprocess's argv names `fy`.

Record the result per file in the commit message. If every file except `tests/test_envelope_leg.py` is clean, give that file its own list (`ENVELOPE` plus `tools/fy`) and drop `tools/fy` from the shared `ENVELOPE`. Then amend `tests/input_sets.py`'s header to: "Widen a list when a test starts reading something new. Narrow one only with a recorded proof, in the commit that narrows it, that the test does not read the path removed; never to get more skips without that proof." If any other file reads `fy`, change nothing and report it. The commit loses the waiver.

**AF6. `CLAUDE.md` Commands.** Add these two lines to the Commands section, after the `fy test --quick` line, exactly as written. Joe approves them by committing this amendment.

```
- `python tools/fy test --ui` (the app's and the roadmap viewer's tests, about 50 s). Under the thread viewer brief's waiver it replaces `--quick` before each commit.
- App: `python tools/fy ui [--port N] [--open QUERY]`: the local app over the repo (home, files, search, thread, library, body; the roadmap at `/roadmap/`). It writes nothing to the repo; `fy roadmap serve` starts the same server.
```

**T11 addition.** A file that is a work item's `output` shows, on its file page, the item's work status and a link to its stale trace. Its per-address freshness is read from the item's baseline stamp, which records a hash per address. This replaces memo 77 finding 3's whole-file comparison through the `inputs` banner as the primary view; that comparison stays as a secondary line.

## Amendment 2 (2026-12-01): the graph's two views and its look

Joe rejected the first graph page ("sterile and utilitarian, not easy to look at or read"). In chat he chose two views of the same records and approved a look from a prototype.

The prototype is committed at `docs/briefs/architecture/thread-viewer-assets/prototype-2026-12-01.html`. Open it in a browser before starting T9. `V` toggles the views, `W` runs a sample what-if, hovering shows a card and clicking focuses a record. It is the reference for every visual decision below. Where this amendment is silent, match the prototype. Where you depart from it, list the departure in the memo with the reason.

The prototype's coordinates are placed by hand and its health, stations and relations are typed in. The app computes all of them from the records.

This amendment replaces T9 (its Body and Layers layouts are dropped) and gates G-B3 and G-B8. It adds gates G-B10 to G-B14, and splits the graph work into two leaves:

- `rm.v1-thread-viewer-graph`: T9a, the layouts, the health rule, interaction and the API.
- `rm.v1-thread-viewer-render`: T9b, drawing to the look.

T12 gains a "show on graph" step.

### The two views

One graph page, two views of the same records. `v` toggles between them. Records glide between their positions in about 1.2 s, eased, with nothing popping in or out except the stage markers. The view and the focused record live in the URL hash (`#/thread?view=orrery&focus=<id>`). The shared top bar, the hover card, focus and the edge panel work identically in both.

**Orrery.** The body tree laid out as spiral arms.

- **Arms.** The model's root body is at the centre. Each chain of the body tree is an arm: where a body has several children, each child starts its own arm.
  - A bilateral segment is drawn once, on its right body. The left limbs are repeated as a faint mirrored ghost, which is decoration only: not clickable, not counted.
  - Each arm leaves its parent at its own base angle and curls in one direction as it goes outward. Segments sit on the arm and joints sit between them, at the hinge's place in the chain.
  - The arm curves are gold, with a faint underglow.
- **Moons.** Parts housed in a segment, and work items that are `of` a segment or of a part housed in it, orbit that segment on a dashed ring. The ring grows outward in tiers of six.
- **Meteors.** Energy-defined load cases come in from outside, aimed at their contact segment (`contact_in`, else `zone_in`), along the outward direction from the root. Head and tail width scale with `energy_j`. The tails are live: a flickering, breathing streak with particles streaming back and a light pulse running down it, as the prototype draws them.
- **The belt.** Every other load case sits on a dashed elliptical belt around the whole figure.
- **Interfaces and harness runs.** None exist yet. An interface is drawn as a short gold link between its two ends, and a harness run as a thin line following its path along the arms. Both are tested on fixtures.
- **Consumes edges** carry slow blue particles, flowing from the consumed record to the consumer. Every other relation is drawn only while one of its ends is focused, with its edge-type name on it.
- Faint engraved astrolabe rings, with graduations, sit around the root.

**Thread.** Ariadne's pipeline as one spiral from the centre outward, through nine stations in this order: sheet, snapshot, model, envelope, load cases, characterization, requirements, CAD, validation.

- **Records.** Every record sits as a bead in a rosette around its station. A station with more than 12 beads shows them collapsed, with a count, and fans them out into an arc when clicked.
- **Stations** are armillary markers. An empty station is a dashed, unlit ring.
- **The spiral.** A stretch between two consecutive stations is lit only when both are non-empty. This is why the stretch into CAD is dark today: nothing in requirements feeds it.
  - A lit stretch is blue, with dashes flowing outward.
  - It is amber where it lies between the station of a moved address's source and the station of a stale work item that consumes it, and red on the same rule for an `unknown` item.
  - A travelling spark runs along each amber stretch.

The station of a record or an address source comes from this table. It lives in one module of `tools/ui`, with a test of every row.

| Station | Records | Address sources |
|---|---|---|
| sheet | none | none: the origin, lit when `params/snapshot.meta.json` exists |
| snapshot | none | `snapshot`, `params/` |
| model | `seg.`, `jnt.` | `sim/models/`, `checks/joint_polarity.yaml`, the `seg.` and `jnt.` records and their derived files |
| envelope | none | `data/envelope/`, `data/shoulder/`, `data/makehuman/`, `data/ansur2/` |
| load cases | `lc.` | `lc.` records and derived files, `data/falls/`, `sim/runs/`, `sim/gait/`, `sim/benchmarks/` |
| characterization | work items whose `output` is under `data/characterization/` | `data/characterization/` |
| requirements | `req.` | `requirements/` |
| CAD | `part.`, `if.`, `hn.`; work items whose `output` is under `cad/` | `cad/`, the `part.`, `if.` and `hn.` records |
| validation | work items whose `output` is under `fea/` or `bench/` | `fea/`, `bench/` |

A work item with no `output` path takes the station of the record it is `of`. Any record or source the table does not place is listed in the memo, never guessed at.

### Light: the health rule

Every record has one light, in this order of precedence: red, amber, violet, blue, none. Colours as in the prototype: blue `#62b6ff`, amber `#ffb238`, red `#ff5a4f`, violet `#b59cff`.

- **Work item:**
  - blue for `current` or `reverified`;
  - amber for `stale`, and amber with a different glyph for `drifted`;
  - red for `unknown`;
  - violet for `unstamped`.
- **Every other record** takes the worst light of the work items that are `of` it, `of` a part housed in it, or that consume an address in it. Then:
  - **Red** overrides when:
    - a load case is unsourced and consumed;
    - a segment's mass budget is OVER;
    - the record carries a validation error.
  - **Violet** applies to a `proposed` record unless red or amber applies.
  - **No light** applies to an `active` record that no work touches: a neutral ring, never blue. Blue always means "checked and current", never "nothing to check".
- **A station** takes the worst light of its records.

Light is a breathing nimbus of additive glow. Colour is never the only signal: work items carry their glyph (✓, !, ≈, ?, ∅), and the hover card states the light in words with its reason.

### Rendering

As the prototype:

- **Two canvases.** A WebGL fragment shader draws the night sky (a drifting nebula, and stars on jittered cells, so they read as random) at half resolution. A 2D canvas draws the scene, with additive blending for glow, particles and the thread.
- **No library for the graph.** three.js is not needed here. It moves in only if G-B8 fails, and then only for the glow and particle layers, with the reason in the memo.
- **Forms.** Segments are engraved medallions: a gold ring with graduations and a gem in their region colour from `roadmap/tags.yaml`, lifted where a colour is too dark on the night ground, with the lift recorded. Joints are gold rings. Load cases are stars. Parts are gems. Work items are diamonds carrying their glyph. Stations are armillaries.
- **Fonts.** Vendor Cormorant Garamond (500, 600, 500 italic) and IBM Plex Mono (400) as woff2 under `tools/ui/static/fonts/`, each with its OFL licence and its sha256 in `tools/ui/static/VENDORED.md`. Joe approves these two new vendored fonts by committing this amendment. They are available app-wide; only the graph uses them until Joe asks for more (ruling 5).
- **The scene is always night.** It is the same in both themes; the chrome around it follows the theme.
- **Labels** are placed by a pure function that avoids collisions. A label that cannot be placed without overlap is hidden and shown on hover.
- **Accessibility.** An accessible list of the records (links, keyboard-navigable, focus synced with the canvas) sits beside the canvas for screen readers and keyboard use.
- **Motion.** `prefers-reduced-motion` stops all motion except the morph, which becomes a fade. Animation pauses while the tab is hidden.
- **No WebGL.** Without it, the sky falls back to the prototype's CSS gradient and everything else works.

### T12 addition: show on graph

The impact page's result has a "show on graph" button. It opens the graph with the what-if's lights applied: its status changes and its moved addresses drive the rule above. Pulse rings rise from the edited record, or from the edited source's station. A banner reads "what-if, nothing written" until it is dismissed.

### Gates (replacing G-B3 and G-B8; new G-B10 to G-B14)

- **G-B3. Layouts.**
  - Both layouts are pure functions in `FreyjaLogic`: the same graph gives the same positions.
  - In the orrery, no two discs overlap (centre distance at least the two radii plus 4 px) at fit, at 1400 × 900, on the real store, the `general` fixture and a 300-record fixture.
  - Each arm's order equals the body tree as Python reads it from `sim/models/freyja.xml`.
  - In the thread view, every record has exactly one station by the table, checked against Python. Unplaced records and sources are listed.
- **G-B8. Frame budget.** On the 300-record fixture, in both views and during the morph, at 1400 × 900 in Edge, measured standalone: median frame at most 16.7 ms and p95 at most 33 ms. The suite's timing tests assert three times that, per AF2.
- **G-B10. Light.**
  - A table of fixture cases gives the specified light: each work status, unsourced consumption, OVER, proposed, a validation error, an untouched active record, and a station.
  - On the real store, every record's light equals Python's computation of the rule.
- **G-B11. Labels.** In both views, at 1400 × 900 and at 900 × 700, no two drawn labels' boxes overlap and no label overlaps a disc. Report the count of hidden labels.
- **G-B12. The look (Pair).** Capture both views, on the real store and with a what-if shown on the graph, at 1400 × 900, beside the reference prototype captured at the same size. Joe approves or returns them. Departures from the reference are listed.
- **G-B13. Fallbacks.** These are UI tests:
  - with WebGL unavailable, the page works on the gradient sky;
  - with reduced motion, nothing moves except the fade;
  - with the tab hidden, the frame loop stops.
- **G-B14. Keyboard and list.** The accessible list holds every record. Moving through it with the keyboard moves the canvas focus, and the reverse. `v`, `Esc` and `f` work in both views.

## Amendment 3 (2026-12-01, after memo 78)

Joe's rulings on memo 78. Where this amendment and the text above differ, the amendment wins.

1. **Part B is signed off.** G-B9's budget is raised to 85 s at Checkpoint B, which memo 78's standalone 77.1 and 81.3 s meet, and to 100 s at Checkpoint C (G-C12). `--ui` keeps its scope. Part A and Part B's leaves carry `signed_off: true`, set on Joe's word on 2026-12-01.
2. **Region on records: not in this brief.** An optional `region` field on segment and joint records (a value of the `region` namespace in `roadmap/tags.yaml`) lands with the next thread-record schema change, on the Ariadne track. When it lands, the viewer reads it and drops its copied region table. Until then the table stays, and a segment or joint missing from it draws grey.
3. **The what-if halo stays as built:** on the changed work items in the orrery when the edited source is not a record, and on the source's station in the thread view.
4. **d3 stays on every page.** Load it only on the lineage page if first paint ever passes 1 s.
5. **Drop the stash** "T9 old graph page (pre-Amendment 2)", and delete Code's scratch copy of it. The current graph supersedes it.

## Amendment 4 (2026-12-01): the body page

Joe returned the first body page (T18, Pair). Its content is right: the skeleton, the CAD tube in both upper arms, the interface frames and the section rings. Its presentation is not. Where this amendment and T17 or T18 differ, the amendment wins. Ring density stays as built: every station.

1. **The rings are the body; the capsules go.**
   - A segment with section rings is drawn as its rings, with a faint translucent surface lofted through them. No capsule is drawn for it.
   - A segment without rings is drawn as a thin gold bone line from its body origin to its child's, plainly schematic, with its medallion at the midpoint. Never as a solid of invented radius.
   - Picking still works: each segment keeps an invisible capsule as its hit target.
   - The legend says which segments are drawn from ledgers and which are schematic.
2. **Check the flared thigh sections.** The top thigh sections spread sideways into a flat skirt.
   - Check each drawn section's rays against the ledger: a ray that ends on a cut plane is not skin (memo 59, finding 7).
   - Draw a cut-plane end as a dotted gold arc, or omit it, and never as skin.
   - Report per segment how many sections and rays end on cut planes.
   - If the flare is real skin, say so with the numbers.
3. **Draw the trunk and head.** The memo states exactly why they were skipped.
   - If the cause is the trunk stack offset (the mesh-to-model trunk shift that `rm.v1-trunk-offset-decided` will settle), draw them with the shift `tools/envelope/frames.py` already computes, through that function and never a copy. Label them "placed by the provisional trunk offset (rm.v1-trunk-offset-decided open)", and make the label a link to the node.
   - If the cause is anything else, stop and report it before drawing.
   - The head and neck follow the same rule.
   - Gate G-C13: every segment with a tracked ledger is drawn from it, and every segment without one is listed with the reason.
4. **One visual language with the graph.**
   - The body page uses the graph's night sky (the same shader and the same fallback), its gold engraving, its region gems from `roadmap/tags.yaml` with the same lift, and its light rule and colours exactly. Blue is current, amber stale, red broken, violet proposed, and no light means untouched. A segment's light is the graph's light for that record, computed by the same `FreyjaLogic` function, never a second rule.
   - Green is not used for health anywhere in the app.
   - Light is a soft additive nimbus around the segment's surface.
   - The colour-by control (light, mass budget used, fall cases) keeps the same palette family. Budget and fall counts use a single gold-to-amber ramp, with its scale in the legend.
   - CAD parts are drawn as polished metal (a light environment shading in the three.js material, no texture files), so they read as hardware against the translucent body.
   - Interface frames are gold triads with their error-bar spheres faintly lit.
   - Labels, hover cards and the records list match the graph's.
   - The camera opens on a slow three-quarter view and settles there. Presets are front, side, top, three-quarter and fit. Reduced motion skips the opening move.
   - Gate G-C14 (Pair): captures of the body page in three-quarter, front and side views, beside the graph's orrery at the same size. Joe approves them, as G-B12 did for the graph.

