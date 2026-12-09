STATE_LINE_PLACEHOLDER

# Memo 100b: the CAD workbench moves to ISB axes (Y up)

Branch `claude/project-thread-0fimk7` (restarted from main after PR 98 merged). Joe's decision on 2026-12-09 (decision card): switch the
workbench from the model's world axes (x anterior, y left, z up; Z-up document) to ISB axes on the same origin.

## Decision summary

**Done.** The workbench now uses the same axes as every part's CAD frame: x anterior, y up, z right, mm, with the origin still on the floor
under the lumbosacral joint. A part designed in its ISB segment frame now drops into the scratch assembly by translation alone, with no
rotation. The document stays at Fusion's default Y up.

| Item | Before (memo 100) | Now |
|---|---|---|
| Right HJC lateral | `hjc_y` = -87.8 mm | `hjc_z` = +87.8 mm (screenshot `HJC_lateral_Ref` 87.8) |
| HJC height | `hjc_z` = 874.174 mm | `hjc_y` = 874.174 mm |
| Left mirror | `hjc_l_y = -hjc_y` | `hjc_l_z = -hjc_z` |
| Chain | `kjc_z = hjc_z - thigh_len` | `kjc_y = hjc_y - thigh_len` |
| Points against the model | 15 within 2.27e-13 mm | 15 within 2.27e-13 mm (model joints mapped by `to_isb`: (x, z, -y)) |
| Parameter count | 106 | 106 (names unchanged, axes changed) |

Decisions for Joe:
1. **If you already built anything in a Z-up workbench document,** start a fresh Y-up one. The add-in would rewrite every point's expression in
   the old one, and sketches placed on the old axes would land rotated. Recommended: a new document, since nothing important is in the old one yet.
2. **The trunk research hand-over (PR 100)** quotes a workbench offset in the old axes. I sent that thread the new mapping: workbench x = env x +
   hjc_x, workbench y = env z + cjc_y, workbench z = minus env y. Recommended: let that thread update its `HANDOVER.md` before you open it in Fusion.

What would change this: nothing in the model. The axes are a fixed map from the model's world frame, checked on every build.

## What changed

- `tools/cad/workbench.py`: `to_isb(v) = [x, z, -y]`. Each point is checked against `to_isb` of its model joint. The mirror is now `(x, y, -z)`. A
  scalar may carry `negate: true` (address only), which takes minus the address's value: a model y (positive left) becomes an ISB z (positive right).
  The source column records this as `-snapshot#/...`. A negated zero is written as 0, not -0.
- `cad/workbench/workbench.yaml`: the root and the hip and shoulder offsets are re-addressed. `*_y` now reads the model's `*_pos_z`, and `*_z` reads
  minus the model's `*_pos_y`. The points' chains now run along y.
- `docs/schemas/cad-workbench-1.schema.json`: `negate`, allowed only with an address.
- CONVENTIONS section 3, CAD workbench: the frame sentence (rule 7, same commit). `cad/workbench/README.md`: step 2 (keep Y up) and the example.

## Tests

`test_cad_workbench.py`: the known-value test and a new `to_isb` test were changed first and failed (2 failed, 33 passed). After the change: 35
passed. FYTEST_PLACEHOLDER

## Mistakes

Memo 100 chose the model's world axes because they match MuJoCo one for one. I didn't weigh that every part is designed in ISB axes. Joe's
question exposed that, and it cost a second PR.
