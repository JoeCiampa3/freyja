# Memo 145c: L4 and L5 redrawn inside the body (version 3)

STATE: not run. Side branch (`claude/project-thread-n36n2e`), no pull request; `fy test` and `fy state` were not run.

## Decision summary

Version 2 came out through the back skin by 11 mm (memo 145b addendum). On 2026-12-23 Joe accepted memo 144's cable move (cable bosses to 12 mm, cables
closer in; decision 1 of memo 147) and suggested two 4 mm side cables a side. Version 3 redraws the level on those positions. It fits under the skin, and the
spinous processes fit as separate printed tips.

| | Version 2 | Version 3 | Reference |
|---|---|---|---|
| Nearest to the back skin | 11.1 mm outside | 5.4 mm inside (L4's tip) | fitted bone tips: L3 5.2 mm inside, L4 8.8 |
| Cable levers back / front / side | 48.8 / 27.8 / 31.3 mm | 41.2 / 20.2 / 29.3 mm | memo 144, 12 mm option |
| Stops, forward / side | 12.75 / 4.31 deg | 12.75 / 4.31 deg | 12.74 / 4.30 |
| Forward stop when fully side-bent | 11.74 deg | 11.97 deg | |
| Half width at the side stop straps | 54.5 mm | 49 mm | bone 40 to 42 at L4 |
| Least bolt edge | 1.5 d | 1.5 d | 1.5 |

Findings that need Joe:

1. **The second side cable fits at L4/5, and it needs its own tilting arm on each side.** The two cables sit 13 mm apart, fore and aft of the pivot, so
   forward bend slackens the front one and tightens the back one by 1.4 mm each at this level. Over the column's 57 deg of forward bend that is 6.5 mm each. An
   arm whose ends are 6.5 mm from its centre would have to stand almost on end; one with 13 mm ends tilts 30 deg (not drawn, and room for it is not checked). Back and front pairs already
   needed arms for side bend, so the count goes from two arms to four.
2. **It is only shown for L4/5.** At T9/10 the side cables sit about 20 mm out instead of 29, where memo 144 already found no room for four M3 screws. Not checked.
3. **The pivot plates change shape.** Memo 144's option puts the cable bushes in ears of the metal plates, so the dome plate and the cup plate carry the
   ears. A dome plate cut to the old outline would do for phase A but could not be reused for the cable phases. This corrects my advice of 2026-12-23
   03:27Z to make the pivot now.

What would change the conclusion: a different side cable arrangement (one cable, or thinner ones), or memo 144's next round moving L4/5 again.

## How it is built

- The dome plate (5 mm, side ears 8 mm) holds L4's cable mouths; the cup plate holds L5's front and side mouths on raised collars; L5's back block holds the back
  pair. Wall round each 8 mm bush 1.5 mm.
- L4's tail is one aluminium part: back stop fin and seat for the two forward stop straps. L5's back block carries the matching seat. The strap heads end below
  L4's top face; in version 2 they stood up into L3.
- The side stop straps run between the ears of the two pivot plates, level with the pivot.
- The spinous pads go back to their first height: with the back pair at 13 mm either side the 4.75 mm drop of record 0056 is not needed here.
- The facet pads moved 1.5 mm outward to clear the back ears. The round 3 spring tabs are dropped from the pivot plates: the front cables now take that room.
- The fixture is version 2's with new bolt positions, so the same parts still make the bench rig.

## Checks

- `check.py`: 23 poses, straps included. Nothing overlaps except the back stop pads at the back stop. Least gaps: facet pads 0.08 mm (design play), dome to cup plate
  0.19, L4 print to L5 back block 0.82, L4 tail to L5 block 1.76.
- `review_checks.py`: pass. 0.72 % of L4's print and 0.55 % of L5's is under 2 mm.
- `body_fit.py`: 135 parts, neutral pose. The skin does not bend in this check.
- `pair_travel.py`: back to front travel ratio 0.50 at full forward against memo 144's 0.49. Largest kink at a mouth 16.6 deg (a left side cable), 14.3 (back), 10.6 (front). The
  50 mm bend at the mouths is not drawn; memo 144 left that open.
- Hand estimates, no FEA: dome plate side ear at the side stop about 165 MPa where it joins the plate (851 N at 43 mm), 6061-T6 yields at about 276.

## Weak points

- The side straps still stand up to 27 mm outside the bone. Level with the pivot is what lets forward bend run its full range, and at that station the bone is narrow.
- The 10 mm outer plates exist because the bench ends the cables on them. In a column the cables run through and about 5 mm is available.
- The lower ends of the forward straps hang about 28 mm below L5's strap seat, behind the sacrum. They clear the skin; L5/S1 must leave room.
- The side ears took the cables' places from memo 144's L4/5 row only; the tubes aim at its L3/4 and L5/S1 rows.
- **L4 and L5 run into the fitted bones above and below** (surface samples, depth to the nearest bone surface). L4's frame plate, tail, back cable bushes and one
  M4 screw reach 2 to 4 mm into L3's spinous process; the Fusion check gave up to 7 mm by its own measure. L5's frame plate, two M3 screws and a side cable reach up to 4 mm
  into the top of the sacrum. These are bones, not Freyja's L3 and pelvis parts, so it is a space claim, not a clash.
  (The Fusion check also listed a forward strap nut against the sacrum; the offline samples have it 3.5 mm clear.) The overlap runs through the
  plate's whole 10 mm, so a thinner plate alone does not clear it; the outline has to change, or the neighbours do.

## Built in Fusion (2026-12-23)

"Freyja L45 Bench (Opus v3 in body)": 135 of 135 parts match, 6 min. "Freyja L45 Bench (Opus v3)": 200 of 200, 11 min. No timeline errors. The bone meshes
landed within 0.5 mm. Fusion peaked at 5.4 GB. Skin and bones were made more see-through (12 % and 35 %).

![Version 3 in the body](memo145-assets/body-fit-v3.png)

Bones in the picture: BodyParts3D, (c) The Database Center for Life Science, CC BY-SA 2.1 Japan; pelvis NIH 3D (Visible Human female); see `data/skeleton/ATTRIBUTION.md`.
