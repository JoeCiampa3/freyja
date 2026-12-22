# dg-013 resume note

State (update at each push): P2 done, P3 (Athena rounds) next. All scripts, data, claims (25) and tests (105 pass) are pushed on `claude/project-thread-zmmssi`.

Left to do, in order:
1. `python tools/fy agents package dg-013-spine-construction --include <the five mesh files>`; pass the printed prompt verbatim to a fresh Sonnet subagent; `fy agents collect --round N`; write `responses/response-N.md`; `fy agents verdicts`. Up to 3 rounds.
2. `report.md`, `docs/memos/memo144-spine-construction.md`, status.json phase `j2-awaiting-joe`, `fy agents status-check`, push. No pull request.
3. One page for Joe: `/mnt/project-files/holiday-window/review-shelf/memo144.md` with `package/figures/column_views.png`. Write it only after the last referee round.
4. Cancel the self wake-up (trigger id in the thread), post the result, save the memory note `/channel_private/spine-construction.md`.

Result so far: see `package/claims.md` C25.

Environment after a container restart:
- `pip install --ignore-installed pyparsing -r requirements.txt` (system Python 3.13, no .venv).
- Meshes are git-ignored. Rebuild: sparse-checkout BodyParts3D (commit 2c83c698, the BPnn STL ids named in `tools/skeleton/*.py`), run the `tools/skeleton` fit scripts, copy the four skeleton OBJ files and the body OBJ into `package/inputs/meshes/`, then `git checkout -- data/skeleton/`. `conlib.check_meshes()` checks the hashes (5c7ab4dc7df0, 4bdb437b0b77, b5572660f204, f9aa755e34b4).
- Run order and times: `package/README.md`.
