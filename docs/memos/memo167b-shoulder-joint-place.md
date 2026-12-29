STATE: base 4225ac303e60 (memo 167) | asked for by Joe 2026-12-28, no pull request | tests: none run, experiment files only | nothing in the sheet or model changed

# Memo 167b: her shoulder joint is about 16 mm too far out

**Corrected by memo 167f:** the 185.8 mm "shoulder tip" below is a point on the skin, not the bone, which is at 176.5. The sideways estimate becomes about 172 mm, and the joint is also too low.

![Slice through her right shoulder](memo167b-assets/section.png)

## Decision summary

- **Joe's suspicion holds.** The model's joint is 192.5 mm from her midline. A woman her size has it at about **176 mm, likely 165 to 185**. All six checks land inside today's value, by 9 to 34 mm.
- **Why.** The sheet scales Dumas's table for women. That table puts the joint straight below the bony tip of the shoulder: both are printed at 181 mm. In a real shoulder the tip overhangs the joint by about 7 mm (women's scans) to 15 mm (one recorded man).
- **What it buys.** At 17 mm further in, the nearest skin is 41 mm away instead of 31.
- **What it costs.** The ribs get closer, 53 mm instead of 69. A straight hanging arm would press into her side: it needs to hang about 8 degrees out, or the flesh there has to give.
- **It does not make every layout easier.** One rough run of memo 167's hinge at the new place still fits, but pushes the skin out 6 mm instead of 2.

| | Today | 17 mm further in |
|---|---|---|
| Joint from the midline | 192.5 mm | 175.5 mm |
| Nearest chest skin | 31 mm | 41 mm |
| Nearest rib | 69 mm | 53 mm |
| Gap to her side, arm straight down | +2 mm | -15 mm |

**Decision for Joe.** Make the move part of the one rebuild already planned after the remodel (memo 154), which also fixes the joint being 42 mm too far forward. Until then shoulder studies use 176 mm. *Recommended: yes.*

**What would change this:** a scan-based joint position for women of about 170 cm, measured from the midline. I found none.

## Findings

**1. Six checks, all further in than today.**

| Check | Joint from the midline |
|---|---|
| Women's scans, from her sculpt's own shoulder tip (185.8) | 178 mm |
| Women's scans, from an average woman's tip at 170 cm (190.8, SD 9.9) | 183 mm |
| Recorded man's proportions, from her own tip | 170 mm |
| Recorded man's proportions, from an average woman's tip | 174 mm |
| Male skeleton fitted to her chest (memo 108) | 165 mm |
| Her body mesh's own rig, arms raised about 40 degrees | 159 mm |

- 176 is the mean of the first four. They are not independent: two tips times two overhangs. The last two are left out of the mean because one is a man fitted to her ribs and the other has the arms raised.
- 165 to 185 is my judgement of the likely range, not a statistical interval.
- The scan route takes its overhang from averages of different women, in a plane turned about 35 degrees from straight on. Those numbers were read from page summaries, not the papers.
- Raising the arm 43 degrees to the side moves a human's joint inward, by 4 mm (one man) to 16 mm (12 people). That brings the rig's 159 to about 163 to 175 for a hanging arm. By the same token her sculpt's tip may sit a little further out with the arms down, which would push the answer outward.

**2. The cell.** `'MuJoCo Positions '!C9` (`upper_arm_right_pos_y`, -0.19247) holds the right side; the left side must match. Joe owns the sheet.

**3. What a change touches.**
- `tools/envelope/bodies.py` takes the mesh's joint from the same sheet value, so retyping the cell moves the mesh's joint too. Memo 154 found the same trap front to back. The mesh's joint has to be pinned first.
- The sculpt's arms are raised, and a human's joint sits further in and higher in that pose. The mesh needs its own raised-arm joint, separate from the model's hanging one.
- The plane that splits chest from arm moves, so the masses, envelopes and loads must be rebuilt.
- With the elbow left where it is, the mesh's upper arm becomes 266 mm against the sheet's 255. That is inside the 8 % gate, but the arm length should be looked at in the same rebuild.
- Memos 164 to 167 were fitted at today's place and need rerunning.

**4. The hinge at the new place, one search only.** Skin out 5.7 mm (2 before), ribs in 17 mm (19). Distance from a human reaching / side / overhead: 17 / 34 / 24 mm (12 / 25 / 15 before). The same single search for a fixed joint ended at 14.5 mm of skin. I don't trust that as its best, so there is no fair comparison yet.

## Limits

- The hanging-arm gap uses stiff skin and the sculpt's armpit web, which would fold, so it is pessimistic.
- No second model reviewed this memo.
- Memo 38's shoulder tip is one picked point on the mesh.

Scripts: `experiments/dg-017-human-shoulder/package/scripts/` `joint_place.py`, `acromion_marker.py`, `hanging_arm_gap.py`. Sources: `package/data/human_shoulder.yaml`, section `joint_place_across_the_body`.
