Vendored from `origin/claude/project-thread-he1d85`, commit e6f0b06b0319496b7b526d679a2f186202e94071,
`experiments/dg-008-spine-drive/package/` (memo 137, unreviewed). Unchanged copies, same paths below this folder. `data/loads.json`,
`data/interface.json` and `data/twist_loads.json` were vendored first by the trunk helper (then in `vendor/dg-008/`); helper r2 moved them
here and added `data/constants.json`, `scripts/loads.py`, `scripts/interface.py`, `sources/parts.md` and `claims.md`.
Where the 1.5 sits: `data/constants.json#load_factor` is 1.5 (adr-0009 D4). `scripts/loads.py` `run()` multiplies the load profile by it
and solves the friction again (`x1_5`); `scripts/interface.py` turns that into `modules.A1.fe.torque_nm.x1_5_move_bound` = 252.8 N m,
and multiplies the twist hold by it (`twist.rated_nm`). The two scripts are here to be read, not run: they import `drivelib.py`, not copied.
