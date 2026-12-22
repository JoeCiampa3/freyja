Vendored for dg-012 by helper leg from `origin/claude/project-thread-tpodhk`, commit 1d3f6da4fe91d09cc4f6d4b88b11c1c8868222b7,
`experiments/dg-004-ankle/package/`. `anklelib.py`, `sources.md`, `data/ankle_trials_1p4.npy` are byte copies; `data/ankle_trials.json`
keeps the 1.4 m/s entry only; `out/a7_slider_ro60.json` keeps the RO60 bodies of `out/a7_slider.json`. The slider-crank formulas are
copied into `scripts/leg_map_ankle.py` from `a7_slider.py` and `a4_lever.py` (they import the envelope cache, not in the cloud).
Data: Camargo et al. 2021, CC BY 4.0.
