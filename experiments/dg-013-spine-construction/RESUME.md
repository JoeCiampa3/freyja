# Resume note (dg-013-spine-construction, memo 144)

Branch claude/project-thread-zmmssi. Ticket docs/briefs/daedalus/dg-013-spine-construction.md. Overnight rules:
/mnt/project-files/holiday-window/00-overnight-rules.md. No PR; finish with docs/memos/memo144-*.md, report.md and
/mnt/project-files/holiday-window/review-shelf/memo144.md.

Meshes (gitignored, package/inputs/meshes): regenerate per experiments/dg-006-spine-column-r2/package/data/levels_note.md section 1
(ids: FMA ids in tools/skeleton fit.PARTS, torso.PARTS, torso._DISCS plus the BPnn ids grep'd from tools/skeleton/*.py), then copy
cad/workbench/mesh/skeleton/freyja-skeleton-{discs,lumbar,pelvis}.obj, cad/workbench/mesh/ribcage/freyja-ribcage-spine.obj and
cad/workbench/mesh/freyja-body-v3-workbench.obj into package/inputs/meshes, and `git checkout -- data/skeleton/`.
Python: system python 3.13 after `pip install --ignore-installed pyparsing -r requirements.txt`.

## State
- P1 done: proposal.md (scorer S1-S8, approaches A0-A11, J1 self-answered).
- P2 next: package/scripts/conlib.py (shared engine), score.py, then the approaches in proposal order.
