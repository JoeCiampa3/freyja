# dg-014-shoulder-adduction-map: ledger

Daedalus's attempt log. Athena never reads it.

| # | attempt | number | cost |
|---|---|---|---|
| 1 | P1: ticket, proposal, J1 answered under the standing rule | 3 approaches, 3 pruned | 35 min |
| 2 | Opus helper: contact map from the envelope cache (contact_map.py), 4 mm default | fails spacing convergence, 1.35 deg at fe 140 | 14 min wall, 201k tokens |
| 3 | same, 2 mm | passes: 0.21 (angle step), 0.38 (spacing) | in 2 |
| 4 | Opus helper: literature (sources.yaml) | Moromizato F 137.1 (9.2); Boone and Azen not found; no envelope readable | 6 min wall, 132k tokens |
| 5 | my own fetch of PMC5045662 Table 1 | same row, same numbers; Methods name no standard and no passive/active | 1 fetch |
| 6 | helper ran without mujoco/scipy (not installed); installed requirements.txt, reran its tests | 10 passed, including the joint_poses comparison | 3 min |
| 7 | fine grid 2.5/0.5 deg (reference) and 1.25/0.5 deg (check) | 93 and 185 flexion angles | 5 + 9 min CPU |
| 8 | adduction_map.py: first table on the 5 degree grid | hard line fails G3 (2.15) and steps misread as slopes | rebuilt on the fine grid: 25 rows, 0.79 / 1.37 |
| 9 | treatments.py first harness (PD hold of every joint) | unstable (QACC NaN at 10 ms) | replaced by prescribed coordinates, only shoulder_aa dynamic |
| 10 | T3b tendons | not simulated: convexity argument, cut at -4.1 deg at fe -20 | 0 |
| 11 | Athena round 1 (Sonnet) | 8 upheld, 11 weakened, 2 refuted (C17, C20) | 105 min wall |
| 12 | answer to round 1: three-arm convergence, reference-arm sensitivity, keep-out grids at 120 and 145 mm, primitive pair filter, computed-line comparison for T3c | reference arm 0.05 / 0.50 / 0.38; fe 90 free line 22.8 and 30.5; two of four tasks free at 145 | 35 min, 5 reruns |
| 13 | draft record 0043 added to the package; rom_sweep left alone (a cap would fail check.sim.rom_reachable) | D5b | 0 |
| 14 | claims rewrite script asserted on the last claim before saving | nothing saved; regex fixed and rerun | 5 min lost |

In-run questions answered here (no card to Joe):
- Is the hand part of the reference arm? No: thumb 23.7 mm in the thigh at the zero pose is a mesh hand-pose artefact; reported as C5 and costed.
- Which grid is the reference? 2 mm skin spacing, 2.5 degree flexion step (the 4 mm default fails G2).
- Is the upper-arm contact a hard limit? No: it is set by the keep-out edge (C7); the map carries a free line and a hard line and calls the zone between them pressing.
- Is the joint's end a constant? Yes: no source gives its shape over flexion (A2 gave nothing).
- Move the keep-out because the dip below 0 looks odd? No: that would be tuning toward a result. The sensitivity is carried instead.
- Cap rom_sweep at the free line? No: it would fail the existing check.sim.rom_reachable. Left alone; a new check names that leg. Joe decides.
- Ask Joe to open the paper's hosts for this machine? No: two fetches agree, and Joe reads the row on the page when he types the value.
