# dg-013 resume note

State: FINISHED. Three referee rounds done (cap), report.md and docs/memos/memo144-spine-construction.md written, status.json at j2-awaiting-joe, everything pushed on `claude/project-thread-zmmssi`. No pull request (overnight rules). The one page for Joe is /mnt/project-files/holiday-window/review-shelf/memo144.md.

If picked up again: the open items are in report.md under "Limits" and in responses/response-3.md (corrections stated but not refereed; claims.md is as review 3 saw it).

Environment after a container restart:
- `pip install --ignore-installed pyparsing -r requirements.txt` (system Python 3.13, no .venv).
- Meshes are git-ignored. Rebuild: sparse-checkout BodyParts3D (commit 2c83c698, the BPnn STL ids named in `tools/skeleton/*.py`), run the `tools/skeleton` fit scripts, copy the four skeleton OBJ files and the body OBJ into `package/inputs/meshes/`, then `git checkout -- data/skeleton/`. `conlib.check_meshes()` checks the hashes (5c7ab4dc7df0, 4bdb437b0b77, b5572660f204, f9aa755e34b4).
- Run order and times: `package/README.md`.

## After Joe's answers (2026-12-23)

State: pull request 178 is open from this branch (merged with main). Memo 144 holds Joe's answers; `decisions/0059-spine-cable-positions.md` is proposed; `docs/levers.md` has the run's rows. All committed and pushed.

Left to do:
1. Run `python tools/fy test` to the end (after the merge of main it runs the long envelope files; allow over an hour in the cloud, in the foreground or with checks every 10 minutes) and put the result in the pull request's Tests section. It was interrupted when usage ran out.
2. Nothing else. The next spine round waits on dg-015; the coordinator says when.
3. Renumber the new record: 0059 to 0063 are reserved for Brisingamen. Use 0064 or the next free number above it after checking main and the open branches; update the file name, its id, memo 144, `docs/levers.md` and the pull request text.
4. Phase B squeeze set point: write 2847 N into the record as the coordinator's pick (not Joe's own word yet).
