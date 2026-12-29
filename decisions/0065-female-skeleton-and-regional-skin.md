---
id: adr-0065
status: proposed
date: 2026-12-29
links: [adr-0007, adr-0025, adr-0040, adr-0042]
---
## Context

The mesh's shoulder joint is computed from the sheet's shoulder cells (record 0025 D5, record 0040), which put it 24 mm outside the ball of a skeleton that fits her skin (memos 154, 167f, 172). The old fitted bones also stuck
out through the inner skin, and the inner skin was a flat 5 mm (adr-0007 D4).

Joe, 2026-12-29: the bones stay inside the inner skin; skin depth goes by region everywhere; the joint is set from the bones in all three directions with the arm length checked in the same step; the upper arm
is 270 mm with the shoulder joint where the bones put it, and the forearm keeps its length. 280 mm is kept on file (`docs/levers.md`).

## Decision

**D1. The inner skin is by region.** `data/envelope/skin_depth/skin-depths.csv` replaces the flat 5 mm of adr-0007 D4 wherever room is counted. The ribs keep 7 mm. The buttocks, hip sides and lower belly are held at 5 mm for now
(Joe, 2026-12-29, `set_mm` in the table), because the pelvis is over full; the recommended depths stay beside them for a later attempt. Fat and deeper tissue get no room.

**D2. The mesh's shoulder joint, elbow and wrist come from the bones.** They are read from `data/skeleton/skeleton_refit.json`, not from the sheet. This amends record 0025 D5 and record 0040 for the shoulder, and
record 0042 D1 for where the upper arm's axis starts and ends. The sheet's shoulder and upper arm length are then typed to agree with it.

**D3. The upper arm is 270 mm.** The body's arm slider is set for it (`analysis/makehuman_v4.py`), in place of record 0042's October stretch.

**D4. The chest's lean comes from the placed joints:** the line from the placed TJC to the placed CJC, 1.0 degrees, not 3.8 (memo 154).

**D5. The skeleton is female from C7 to L1, in the shoulders and the upper arms** (Visible Human Female CT, CC BY 4.0). L2 to L5 stay a blend, since the scanned woman has six lumbar vertebrae.

## Consequences

- Joint centres, envelope, skeleton, body plans, CAD workbench, standing runs and controller gates are regenerated once the sheet is edited.
- Pitch and roll loads rise about 3 % walking with 1 kg, against the 255 mm arm; twist does not (memo 172b).
- The shoulder layouts were fitted with the joint at 176 mm and today's height, and need to be run again.

## Rejected options, and why each one died

- *Keep 255 mm.* 5 % short of the average, with the hands 17 mm higher than on the body Joe picked.
- *Keep 280 mm.* 6 % more pitch and roll load for room no part needs yet. It stays on file.
- *Move the ball outward or down until the sheet's 255 mm fits.* It would leave the joint outside the bones again.
