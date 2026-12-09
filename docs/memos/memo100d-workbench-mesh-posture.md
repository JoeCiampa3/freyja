STATE: not run (cloud container; see Tests). Base: PR 105's commit 501afd6 on main 3c8838b.

# Memo 100d: the workbench in the mesh's posture, with the mesh ready to overlay

Joe asked on 2026-12-09 for the workbench joints in the mesh's posture. He will overlay the MakeHuman sculpt in Fusion, and he wanted a reference point
on the mesh so it lines up with the joints without guessing.

## Decision summary

**Built.** The unprefixed joint names (`hjc_x`, `tjc_y` and so on) now sit where the repo's own registrations put each joint inside the sculpt. The
repo also writes the sculpt itself in workbench coordinates (`cad/workbench/mesh/freyja-body-v3-workbench.obj`: mm, Y up, z to the right). Insert
Mesh with units mm at the origin lands it on the joints, with no move and no snap. `mesh_ref_x/y/z` = (0, 9.96, 0) mm is where the original OBJ's own
origin lands, for any other mesh exported from the same MakeHuman file. The zero-pose set stays, renamed `zp_*`.

| Item | Mesh posture | Reference |
|---|---|---|
| Spine (LJC, TJC, CJC), x / height, mm | (-14.68, 981.98), (22.35, 1104.08), (44.33, 1433.37) | zero pose: one vertical line |
| Spine segment lengths | 127.58 and 330.02 mm | model 127.58 and 330.03 (a rigid model posed; json keeps 3 decimals) |
| HJC / KJC / AJC lateral | 87.8 / 138.3 / 185.3 mm | zero pose 87.8 for all three (the sculpt's legs splay) |
| Thigh, HJC to KJC | 405.75 mm | model 399.62 (+6.1 mm: the registration's axial stretch plus its 58.4 mm shear) |
| **SJC relative to the CJC** | (-28.8, -84.0) mm, x and height | zero pose (+13.9, -77.9); **42.6 mm further back** (finding 1) |
| Checks | legs conform onto the model's leg line to 1e-6 mm; spine equals the model's forward kinematics in the sculpt stance to 0.01 mm; arms equal the arm registration's nodes | |

**Finding 1 (for Joe).** The arm registration's SJC is 37.4 mm behind (x) and 5.4 mm below the SJC of the model posed in the sculpt stance:
(15.56, 1349.36) against (52.98, 1354.75) in the mesh frame. These are the two placements behind the open adr-0007 D9 against adr-0040 D5
question: the arm registration places the shoulder relative to a translated trunk, and the sculpt stance tilts the trunk. In the overlay, the
arm joints sit on the mesh's arm, and the spine sits on the mesh's spine. The model's thorax-to-shoulder offset does not hold between the two,
so do not dimension a part from the CJC to the SJC across them. This changes nothing for the spine actuators.

Decisions for Joe:
1. **Accept the mesh-posture names as the default** (`zp_*` for the zero pose). Recommended: yes. They are what you build on with the mesh overlaid.
2. **Finding 1 waits on the D9/D5 decision.** Recommended: leave it until you rule on that, because it decides which shoulder the model keeps.

What would change this: a new sculpt or a re-run registration. Both regenerate the files, and the add-in follows.

## What changed

- `workbench.yaml`: 30 new address scalars. They come from `trunk_joints.json` (the sculpt-stance stack and the trunk frame constants),
  `leg_R_trial.json` (the section centroids and node heights) and `arm_bodies.json` (the arm registration's nodes), plus `mesh_ref_*`. The nine
  mesh-posture points carry a `basis` instead of a model joint. The zero-pose points are renamed `zp_*` and keep their model check. Sketches: the
  midline (LJC, TJC, CJC on the XY plane) and one plane per limb joint, because the limbs splay in the sculpt.
- `tools/cad/workbench.py`: the literal `0` is allowed as a whole expression (it becomes `0 mm`). A point may have a `basis` and no model check.
  `render_mesh` writes the converted OBJ (vertices and faces). `tools/cad/units.py`: `dm_to_mm`. Schema: `basis`, exclusive with `joint` and `mirror`.
- The leg HJC's lateral is the model's (`hip_off_z`), not the hip section's centroid (75.95 mm). The registration does not shear the hip
  laterally (adr-0039 D2, hip target "section"), so the inverse of the conform puts the model's HJC at its own lateral. The test checks this by
  conforming the three leg points with the registration itself.
- CONVENTIONS section 3 (CAD workbench), the `.githooks/` row and the pre-commit hook (it stages the mesh) are edited in this commit (rule 7).
  README: the overlay section.

## Tests

`test_cad_workbench`: 48 passed. Its 4 new tests check the mesh-posture points against the leg registration (run live), against the model's
forward kinematics in the sculpt pose, and against the arm registration's nodes; they also check the converted mesh vertex for vertex against the
envelope's mesh frame. Related files: 259 passed (`cad_workbench`, `cad_lib`, `cad_static`, `cad_ops`, `ui_schemas`, `conventions`, `fy`,
`roadmap_cli`). No full `fy test` on this branch: container restarts have cut off most full runs here.

## Mistakes

- I wrote the code before the new tests again (rule 1). The tests came next and passed on the first run.
- While reading registration code I ran `git checkout origin/main -- .` in the clone where PR 105's full `fy test` was running. That swapped the
  files under the run. I restored the branch, stopped that run, and restarted it in a separate worktree. No commit was affected.
