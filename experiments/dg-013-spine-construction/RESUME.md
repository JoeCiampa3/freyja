# dg-013 resume note

State: FINISHED. Three referee rounds done (cap), report.md and docs/memos/memo144-spine-construction.md written, status.json at j2-awaiting-joe, everything pushed on `claude/project-thread-zmmssi`. No pull request (overnight rules). The one page for Joe is /mnt/project-files/holiday-window/review-shelf/memo144.md.

If picked up again: the open items are in report.md under "Limits" and in responses/response-3.md (corrections stated but not refereed; claims.md is as review 3 saw it).

Environment after a container restart:
- `pip install --ignore-installed pyparsing -r requirements.txt` (system Python 3.13, no .venv).
- Meshes are git-ignored. Rebuild: sparse-checkout BodyParts3D (commit 2c83c698, the BPnn STL ids named in `tools/skeleton/*.py`), run the `tools/skeleton` fit scripts, copy the four skeleton OBJ files and the body OBJ into `package/inputs/meshes/`, then `git checkout -- data/skeleton/`. `conlib.check_meshes()` checks the hashes (5c7ab4dc7df0, 4bdb437b0b77, b5572660f204, f9aa755e34b4).
- Run order and times: `package/README.md`.
