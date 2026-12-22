# dg-012 helpers: common brief (read all of it first)

You are a helper of the Daedalus research run `dg-012-component-list` in the repo at `/home/user/freyja` (a humanoid robot, Freyja, 170 cm).
The run builds the list of every component each body segment must hold, with real sizes and sources, and a shortlist of at most three
actuator options per driven joint. It places nothing and designs no new joint concept. Read first, in this order:
`docs/briefs/daedalus/dg-012-component-list.md` (the ticket), `experiments/dg-012-component-list/proposal.md`,
`experiments/dg-012-component-list/package/SCHEMA.md`, `package/scripts/score.py`, `package/scripts/margins.py`, then `CONVENTIONS.md`
sections on sources if you need them. `CLAUDE.md` rules 2 and 3 hold.

## Hard rules
- Write ONLY under `experiments/dg-012-component-list/package/`, and only files whose name starts with your helper name (given in your
  prompt), plus `package/notes/<helper>.md`. Never edit SCHEMA.md, score.py, margins.py, another helper's file, or anything else in the repo.
  If the shared scripts have a bug or lack something you need, say so in your notes and work around it in your own script.
- No git command that changes state (no add, commit, checkout, stash, reset, pull). Read other branches only with
  `git show origin/<branch>:<path>` or `git archive origin/<branch> <path> | tar -x -C <your vendor dir>`.
- No new dependency: Python with numpy and PyYAML only (check `python -c "import scipy"` before using anything else; if absent, do without).
  Scripts take no absolute path and print no timestamp. Run everything from the repo root.
- 4 CPU cores are shared with two other helpers. No job longer than about 10 minutes.
- Web: the three helpers share a cap of about 100 page fetches an hour. Use at most 25 fetches. Prefer the repo's own catalog
  (`catalog/`), `data/maker-extracts/`, `data/literature-extracts/` and the earlier goals' `sources.md` first. Record every page you use in
  `package/sources/<helper>-sources.md`: URL, date 2026-12-22, the numbers taken, and whether you read the maker's text yourself (`maker`)
  or through a summarising fetch (`fetch-summary`; WebFetch is a summarising fetch). Never invent a part number, size or price. A number
  with no source is `estimate` and says what it was scaled from.
- Frozen (never cross; a candidate that crosses is excluded and listed as excluded): accepted decision records; the body's shape; the
  1.4 m/s sizing walk (record 0050: 1.6 m/s is retired from sizing); spine loads (0049); the actuator torque ceiling (0053, 4 x peak demand
  for structure); T_rep = T_cont for every geared unit, no assumed repeated-peak rating, no CubeMars number beyond its data sheet;
  no outsourced custom parts (Joe machines aluminium on a small CNC mill and prints parts in house; `in-house` means that).
- Proposed, NOT settled (candidates only; they live on unmerged branches): hip record 0010 (`origin/claude/project-thread-tvkasd`, scripts
  and trial data on `origin/exp/daedalus-dg-001-hip-arch` under `experiments/dg-001-hip-arch/`), knee 0003 and 0014 and ankle 0016
  (`origin/claude/project-thread-tpodhk`, `experiments/dg-002-knee/`, `experiments/dg-004-ankle/`), spine drive memo 137
  (`origin/claude/project-thread-he1d85`, `experiments/dg-008-spine-drive/`, `docs/memos/memo137-spine-drive.md`), sensors memo 139
  (`origin/claude/project-thread-gw7nuv`, `experiments/dg-010-sensor-set/package/sensor-allowances.yaml` and `sensor-list.md`).
  Every row that leans on memo 137 or 139 carries `depends_unreviewed`.
- Whole set, not bare motor: each shortlist option lists motor, drive train, driver board, mount, bearings as component rows with size
  and mass (`option_of` set). A mount with no design is an estimate scaled from something stated (say what). The driver catalogue is
  `package/data/drivers.yaml`, written by the trunk helper in its first 20 minutes; if it is not there yet, do other work first, then read it.
- Margins come only from `scripts/margins.py` (constant ratio) or your own mapping script feeding it (`premapped`). Never type a margin
  from a memo. Where an earlier goal's scripts and trial arrays exist, vendor them into `package/vendor/<goal>/` (note the branch and
  commit in a README there) and rerun at 1.4 m/s only.
- Joe's view on bones (2026-12-22): their size is flexible and depends on the architecture (a CFRP tube with a linear actuator inside adds
  almost no volume). Wherever a size depends on the arrangement, give `range` entries and say what each assumes. A fourth helper sizes limb
  bones, clavicle, pelvis frame, waist link and the main joint bearings by script afterwards: do NOT size those; add no row for them.
  Do add drivetrain-internal bearings (a screw's support bearing, a pulley's bearing).
- Status words: `settled` only with Joe's decision on record AND a sourced size. Most rows will be `estimated`. `unknown` needs a `blocker`.
- Two answers are open and both cases are carried, never assumed: does the neck move in v1; how long a battery charge lasts.

## What to hand back
1. `package/data/components/<helper>-<segment>.yaml` rows; `package/data/shortlists/<helper>-<joint>[-<concept>].yaml`;
   `package/data/load_basis/<helper>.yaml`; your scripts in `package/scripts/<helper>_*.py`; trials in `package/data/trials/<helper>_*.npz`
   (keep each under 5 MB; subsample strides evenly if needed and say so); `package/sources/<helper>-sources.md`.
2. `package/notes/<helper>.md`: findings first with numbers; every miss with its number and the lever that would close it; every blocker;
   levers you found that are not in `docs/levers.md`; what you did not finish; your own doubts and mistakes, plainly.
3. Run `python experiments/dg-012-component-list/package/scripts/score.py` at the end and clear every problem line that names your rows.
4. Your final message: under 400 words, the facts only.
Budget: about 75 minutes. If you run short, finish segments in the order given in your prompt and stop at a segment boundary.
