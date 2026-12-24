# walk_1p4_hip.npz: where it comes from

The 1.4 m/s strides of the December hip study's export, cut to the hip. Imported, not generated on `main`: the export it is cut from lives on
the experiment branch, so no script here can rebuild it.

- Source: `experiments/dg-001-hip-arch/package/data/trials_walk_treadmill.npy` and its `.json`, branch `exp/daedalus-dg-001-hip-arch` at
  `c0eda4c` (npy sha256 `de6058753aaa6275504f4630f1781fb7465146582b18544895a237e9badd9907`), written by that package's `export_trials.py`
  from `fy gait walk_treadmill` at repo commit `76c9d85d57`, model sha256 `d27c0791439b`, method A_filtered, trunk mode rigid.
- Cut: the 469 strides whose `speed` is `1.4` (17 subjects), in the export's order; values unchanged, float32.
- This file's sha256: `a818eed98d4361282d953dda8bb2c75a46256e1c54a28d3126ffe0642764918c`.
- Arrays: `q_rad`, `qd_rad_s`, `tau_nm` (stride, frame, leg, hinge), legs in the order right, left, hinges in the order `hip_fe`, `hip_aa`,
  `hip_ier`; `tau_dataset_fe_nm_per_kg` (stride, frame, leg), the dataset's own flexion moment per kg of the subject; `stance`
  (stride, frame, leg), 1 while that foot is on the plate; `duration_s` and `leg_length_ratio` (stride).
- The model has changed since (records 0047 and 0048 moved the hip joint centres). `sim/benchmarks/gait_extract.json` on the current model
  (model sha256 `a13a1de34867`) gives hip peaks at 1.4 m/s within 0.3 % of this export's: flexion 138.4 against 138.7 N m, side 122.5
  against 122.6, rotation 56.8 against 57.0.

Data: Camargo, Ramanathan, Flanagan & Young (2021), J. Biomech. 119:110320, Mendeley Data v2 (10.17632/fcgm3chfff.2, k9kvm5tn3f.2,
jj3r5f9pnf.2), CC BY 4.0. Processed here; the authors have not endorsed this work.
