STATE: base 43438cc95ae0 | brief architecture sha256:4919c5693a8f, ariadne sha256:80f142218342 | snapshot sha256:a5b1487ee863 | tests 3467/3585 | dirty yes

# Memo 100: the CAD workbench (Fusion parameter set and auto-sync add-in)

Branch `claude/project-thread-0fimk7`. A cloud session, run from Joe's project thread with no brief file: Joe's request (2026-12-08) was a repo
workbench of Freyja's numbers in Fusion's parameter format, with clean names, that pushes to a new scratch assembly whenever the repo changes, for
his spine-actuator placement session. The coordinator assigned memo 100. Track: architecture (repo tooling), with a CAD convention added.

## Decision summary

**Built.** `cad/workbench/` now holds 106 Fusion user parameters with short names (`hjc_x`, `tjc_z`, `thigh_len`, `rom_ls_flex`, ...), and a
Fusion add-in, run on Joe's PC, keeps a document named **Freyja Workbench** in step with them. When the repo changes (`git pull`, or `fy build` after
a sheet edit), the add-in applies the new values within about 2 s. Joe chose the model's zero pose for the joint centres (decision card,
2026-12-08).

| Item | Result | Reference |
|---|---|---|
| Parameters | 106: 61 scalars (2 whole-body, 6 offsets, 3 root, 10 lengths, 10 masses, 4 stance tilts, 26 ROM) and 15 points x 3 axes, 6 of the points mirrored for the left side | Joe's screenshot: 8 `_Ref` parameters, typed by hand |
| Points against the model | all 15 within 2.27e-13 mm of their joints in `sim/models/freyja.xml` at q = 0 | tolerance 0.001 mm |
| Mutation | knee placed one shank length below the hip: refused | must refuse |
| HJC lateral | `hjc_y` = -87.8 mm (right side, y is left) | screenshot `HJC_lateral_Ref` 87.8 mm |
| Add-in sync plan | 8 offline cases (create, update, keep, conflict x2, orphan, idempotent on the real file, document match) | |
| `fy test` | fresh container, 200 files run, 0 reused, 3424 s: 3465 passed, 16 failed. 2 were `test_ui_schemas` on the then-untracked schema (pass once tracked); of the other 14, 12 fail the same way on `origin/main` here, and `test_bias` (2) and `test_shoulder_packaging` (1) read no file this branch changes (not rerun on main). `fy state` after the commit: 38 files run, 162 reused, 3467 passed, 14 failed | main: 15 red per STATE at memo 98b |

Decisions for Joe:
1. **Install the add-in and try it** (`cad/workbench/README.md`, three steps). The Fusion calls are written against the API documentation and have
   **not been run in Fusion**: this cloud session cannot reach Fusion. The first run on the PC is the test. If something fails, the Text Commands
   palette says which call failed. Recommended: try it before the spine session, then tell me what the palette printed.
2. **The workbench document is a new kind of Fusion document** (CONVENTIONS section 3, CAD workbench, and an exception in rule 12): no class prefixes,
   no binding, and an add-in that writes parameters without Claude Code in the loop. Recommended: accept. The add-in owns only parameters whose comment
   starts `fy:`, sets them only by expression, and never saves or deletes anything.
3. **Design-stance spine stack.** Joe chose the zero pose. The design stance from `data/envelope/trunk_joints.json` (LJC, TJC, CJC with the spine
   tilted) can be added later as a `ds_` set if the spine layout needs it. Recommended: wait until the D4 design-posture flip is settled.
4. **Next data to add**: the trunk envelope's section outline (to sketch the skin around the spine actuators) and the actuator map's drive
   parameters once a spine drive file exists. Recommended: add them when the spine session shows which numbers it reaches for.

What would change this: a body rotation (`quat` or `euler`) added to the template. The joint-centre chain would then no longer be plain sums, and
the build refuses on a rotated body rather than producing wrong points.

## What was built

- `cad/workbench/workbench.yaml` (`cad-workbench/1`, schema `docs/schemas/cad-workbench-1.schema.json`), authored. It lists scalars, each from an
  address (the snapshot, through `tools/thread/inputs.py`'s resolver, so the `inputs` hash follows the thread's rules) or an expression of earlier
  names, and points, each three expressions naming the model joint they stand for. Expressions accept names, `+ - * /`, parentheses and numbers only
  as factors of `*` or `/`. A bare number added to a length would be read in the Fusion document's default units, so it is refused.
- `tools/cad/workbench.py` and `fy cad workbench [--check]` write `cad/workbench/params.json` (`cad-workbench-params/1`, banner keys, no
  timestamps) and `PARAMS.md` (the same list as a table). The build checks each point, and each mirror against the `_left` joint, against
  `sim/models/freyja.xml`. The check sums body `pos` and joint `pos` down the tree, and refuses a body that carries a rotation.
- Each point is an expression of its parent plus repo values (`kjc_z = hjc_z - thigh_len`, `sjc_x = cjc_x + sh_off_x`), so Fusion keeps the chain
  parametric. The left side is `hjc_l_y = -hjc_y` and so on. The model check also proves the model is mirror-symmetric at every mirrored joint.
- `fy build` regenerates `params.json` after a successful build. A workbench failure there is printed and does not fail the build. The pre-commit
  hook regenerates and stages both generated files. `test_cad_workbench.py` fails on a stale committed file.
- `cad/workbench/FreyjaWorkbench/`, the add-in. `wbsync.py` is standard library only and tested offline: it decides create, update, keep, conflict
  or orphan. `FreyjaWorkbench.py` does the Fusion calls: a background thread fires a custom event every 2 s, and the handler applies the file on
  Fusion's main thread when the file's sha256 changed or the workbench document became active. It stops at the first failed create or update, because
  later parameters may depend on it. A static test checks that it assigns only `expression` and `comment`, never calls `save`, and imports only
  `adsk`, the standard library and `wbsync`.
- `tools/cad/units.py` gained `kg` as a parameter unit with no factor, since Fusion holds mass in kg.
- CONVENTIONS edited in this commit (rule 7): the `cad/`, `tools/cad/` and `.githooks/` rows, the kinds table, a **CAD workbench** paragraph in
  section 3, and the workbench exception in section 9 rule 12.

## Frame and names

The model's world frame at q = 0, in mm: x anterior, y left, z up, origin on the floor under the lumbosacral joint. The Fusion document must be Z up.
This is not the bridge's CAD frame (the ISB segment frame, right side), which is per part; a whole-body layout needs one world frame, and the
model's world frame is the one the sims use. Points: `ljc tjc cjc` (spine; at the zero pose they sit on one vertical line through the pelvis origin),
`hjc kjc ajc`, `sjc ejc wjc`, unsuffixed for the right, `_l_` for the left. The TJC sits one abdomen length above the LJC, and the CJC one thorax
length above the TJC. The SJC is offset from the CJC (the thorax origin) by `sh_off_*`.

## Tolerances

`point_tolerance_mm: 0.001` (authored in `workbench.yaml`, not in code). The model file prints the snapshot's values, so a correct point agrees to
about 1e-9 mm; the largest error measured is 2.27e-13 mm. A wrong chain is off by a segment offset, tens of mm or more. 0.001 mm is six orders from
either; it was not tuned toward a result. It lives in the yaml because `test_cad_lib`'s rule forbids the literal 0.001 (a unit factor) in
`tools/cad/` outside `units.py`.

## My mistakes

- I wrote `tools/cad/workbench.py` before its test file, against rule 1's order. The tests were written and run before the generated files existed:
  33 passed and the freshness test failed, as it should have. The order of the two files was still wrong.
- The first version kept the tolerance as a code constant and tripped `test_no_unit_factor_appears_outside_the_conversion_module`. It moved to
  the yaml.

## Not done

- Not run in Fusion (decision 1).
- `CLAUDE.md`'s command list does not mention `fy cad workbench`. CLAUDE.md changes only on Joe's word. Recommended line, for his next edit:
  `CAD workbench: python tools/fy cad workbench [--check]; the Freyja Workbench add-in applies cad/workbench/params.json in Fusion`.
- The Claude Code terminal inside Fusion: not built. A design path is in `cad/workbench/README.md` (a palette in this add-in running Claude Code
  headless in the clone, with live Fusion context from a context file and the existing Fusion MCP server).
- No toe hinge point (`toe_right_pos` is computed by `pre_processor` and is not in the snapshot). Add it with an address into the model if needed.
