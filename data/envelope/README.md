# data/envelope

The body envelope's inputs and results. Mixed: each entry says whether it is authored or generated and by what. Generated files are never edited by hand (`CONVENTIONS.md` sections 1 and 4). The library is `tools/envelope/`.

This list was one cell of the layout table in `CONVENTIONS.md` section 2 until 2026-11-11 (memo 61). The wording is that cell's.

## Authored

- `examples/`: the worked clearance example. Also the worked examples `pelvis_box_*`, `thorax_box_*` and `trunk_union_*` (poses in the model body frames since brief 7); brief 6: `thigh_components_*`, a candidate against the thigh's registry, with the committed `.out` of `fy envelope check`; `thigh_foreign/`, the same with a pelvis-fixed part swept over hip flexion; the arm examples `upper_arm_cylinder_*`, `forearm_box_*` and `arm_union_*`.
- `body_density.json` (authored by Joe): body fat fraction and lung volume with sources, the Blender volumes of v1, v2 and v3.
- `reference_densities.json`: Winter Table 4.1 length fractions and densities as Joe transcribed them, with the edition and page he read them from.
- `dumas2015_table1_female.json`: the Dumas 2015 Table 1 abdomen and thorax landmarks, reference lengths and the uniform-density statement; the mass cuts read it.
- `components/<segment>.yaml`: the component registry, `components/1`; only `thigh_R.yaml`, a worked example of hand-typed primitives, exists.
- `reservations.yaml` (authored by Joe): notes on the hands and face; schema `reservations/1`. The spine left it in memo 115 (Joe's choice of 2026-12-12).

## Generated

- `trunk_registration.json`, by `fy envelope trunk`: brief 5 item 1.
- The trunk bodies' ledgers, silhouettes and result: `<pelvis|abdomen|thorax|head_neck>.yaml`, `_sections.csv`, `_sagittal.png`, `_coronal.png`, by `fy envelope build`; `trunk_bodies.json`, by `fy envelope gates`; `trunk_offsets.json`, by `fy envelope offsets`.
- `components/cad/<segment>.yaml`, by `fy cad pull` from the CAD sidecars, tracked; the registry loader reads it beside the authored file.
- `free/<segment>.yaml`, by `fy envelope free`: the free-space ledger at 10 mm stations.
- The arm bodies' ledgers, silhouettes and result: `<upper_arm_R|forearm_R|hand_R>.yaml`, `_sections.csv`, `_sagittal.png`, `_coronal.png`, by `fy envelope build`; `arm_bodies.json`, by `fy envelope gates`: registration, design numbers, closure and the share table.
- `column_result.json` and `reserved/<body>.yaml`, by `fy envelope column` (memo 115): the spine column (`data/skeleton/spine_column.json`, one cylinder per vertebra T1 to L5) cut at the body planes, a reserved registry per trunk body that holds part of it (thorax, abdomen). It replaced `fy envelope reserve`'s pinned AKH70 modules.
- `corridor_result.json` and `corridor/` (`fy envelope corridor`, the spine corridor sweep) were deleted in memo 116, with the command: a report no analysis read after memo 115's spine column (Joe, memo 115 decision 3). Its last best d was -25 mm; `git show` before memo 116 has the files.
- `hip_registration.json`, by `fy envelope hip`.
- `trunk_offsets.json`, `column_result.json`, `hip_registration.json`, `leg_R_trial.json` and `v2_prediction.json` carry `inputs` and `input_files` (`tools/envelope/provenance.py`, memos 135, 135b): each file read with its sha256, and each built body with the inputs hash of its ledger.
- `trunk_joints.json`, by `fy envelope trunk-joints`: the trunk joint centres placed in the unmoved sculpt from surface landmarks, the segment tilts, the sculpt stance and its gates (record 0040, proposed).
- `sculpt_stance_statics.json`, by `python analysis/sculpt_stance_statics.py`: standing statics in the design stance and in the sculpt stance (record 0040, proposed).
- `v2_check.json`, by `analysis/makehuman_v2_check.py`: v2 against the rebuild, the volume attribution by region, the Ruler readouts. Historical: it records the v2 sculpt with the code and sheet of October 2026 (`d15e26c`), rebuilds to other numbers since (memo 135b), and is kept as built, without `generated_by` and `input_files`. Nothing sizes a part from it.
- The thigh, shank and foot ledgers (`<seg>_R.yaml`, `<seg>_R_sections.csv`, silhouette PNGs), `leg_R_trial.json` and `sculpt_attribution.json`, by `fy envelope build` and `gates` and by `analysis/makehuman_attribution.py` (which needs MakeHuman's base.obj and targets, kept outside the repo).
- `sculpt_attribution.json` is historical in the same way: the v1 sculpt against the sheet of October 2026 (`e2eb3cc`; memo 135b).

## Not tracked

- `cache/` (gitignored): voxel fields and `inspect/`, the bundle `tools/landmark-picker` Inspect mode loads.
  A clone that did not build the envelope (the Linux cloud, or Joe's PC after a cloud build) runs `python tools/fy envelope cache pull`
  to get the exact `.npz` files the committed ledgers were built from; the machine that built them runs `python tools/fy envelope cache push`
  (needs the GitHub CLI, signed in). `fy envelope cache key` names the release the committed ledgers need and says whether the local cache
  matches them. A rebuild on another platform gives other bytes and other inputs hashes, which the generators refuse.

## Elsewhere

- `data/ansur2/ratios.json`, generated by `fy envelope ratios` from the raw ANSUR II female CSV, holds the landmark height ratios and girths.
