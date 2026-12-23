STATE: not run (the full fy test was still running in the cloud when this PR opened; see Tests); base origin/main after PR 101

# Memo 100c: the workbench add-in builds the joint sketches

Branch `claude/workbench-sketches-*` from main after PR 101. Joe asked for this on 2026-12-09: he was placing the joint centres by hand (an offset
plane per joint, sketch lines, then a construction point). He asked whether the add-in could do that for him.

## Decision summary

**Built, not yet run in Fusion.** A second button, **Build Joint Sketches**, makes three sketches:
- the spine stack on the XY plane (the midline);
- the right leg on a plane offset from XY by `hjc_z`;
- the right arm on a plane offset by `sjc_z`.

Every joint is a sketch point with two dimensions from the origin, `<point>_x` and `<point>_y`. So the joints move with the repo on every sync, and
nobody has to click anything to place them. Three planes are enough because each limb's points share one lateral value in the model:
`hjc_z = kjc_z = ajc_z` = 87.8 mm, and `sjc_z = ejc_z = wjc_z` = 193.07 mm. The build refuses a sketch whose points are not on its plane.

| Item | Result |
|---|---|
| Sketches | 3 (midline 3 points, leg 3, arm 3); the left side is mirrored, not sketched |
| Point off its plane (mutation: `sjc` in the leg sketch) | refused |
| Zero coordinates | the spine's `_x` = 0 at the zero pose: a coincident constraint on the projected Y axis, since Fusion refuses a zero dimension |
| Negative in-plane coordinates | none today; `abs(name)` with the point on the negative side if one appears |
| Tests | `test_cad_workbench` 44 passed (8 new tests failed first) |

Decisions for Joe:
1. **Try it** in the Freyja Workbench document: Utilities > Add-Ins > Build Joint Sketches. The Fusion calls (offset plane, `modelToSketchSpace`,
   `addDistanceDimension`, `project`) follow the API documentation and have not been run. The message box reports each sketch, or the traceback.
2. **Spine stance.** At the zero pose the LJC, TJC and CJC are collinear. That is by construction: the model applies the standing posture as joint
   angles, and every trunk body's `pos_x` is 0. Recommended: add a stance set computed from the model in the design stance (the sheet's tilts), plus
   a `stance` sketch, before you place spine actuators. That is one more small PR; say the word.

What would change this: a model change that puts the knee or ankle off the hip's lateral plane (or the elbow or wrist off the shoulder's). The
build then refuses, and that sketch needs its own plane per point.

## What changed

- `workbench.yaml` gains `sketches` (schema: `name`, optional `offset`, `points`, `comment`). `check` refuses an unknown point or offset and a
  duplicate sketch. `build` writes `sketches` into `params.json`: each point's `_x`/`_y` names, its values in mm, and its starting position in cm
  (through `units.mm_to_fusion_length`, so the add-in carries no unit factor). `PARAMS.md` lists the sketches.
- `wbsync.py`: `dimension_expression` (the name, `abs(name)` for a negative, None for zero) and `sketch_plan` (build what is missing, skip what
  exists). Both are tested offline.
- `FreyjaWorkbench.py`: `build_sketches` and the second button. It checks that each new sketch's axes are world X and Y, and places nothing when
  they are not. It never edits or deletes an existing sketch: to rebuild, delete `fy joints <name>` and press the button again.
- CONVENTIONS section 3 (CAD workbench) and section 9 rule 12: the add-in may add the listed sketches on Joe's button press and nothing else
  (rule 7, same commit). README: the joint-sketch section, plus a CAD-only worktree so Code sessions in the main clone never change what Fusion sees.

## Tests

Related files on this branch, 255 passed: `test_cad_workbench`, `test_cad_lib`, `test_cad_static`, `test_cad_ops`, `test_ui_schemas`,
`test_conventions`, `test_fy`, `test_roadmap_cli`. `fy cad workbench --check`: fresh. A full `fy test` (all 202 files, no records in this
container) was started before the commit. Container restarts cut off the last three such runs, so its result is reported in the thread, not
here.
