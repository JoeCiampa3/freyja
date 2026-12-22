# Memo 145: Opus's own CAD of the L4/5 bench rig

STATE: not run. This is an experiment on a side branch (`claude/project-thread-n36n2e`); neither `fy state` nor `fy test` was run on it, and CONVENTIONS has no row for `cad/spine_bench_opus/`. Both are due before any merge.

## Decision summary

- Opus designed the rig from the brief, record 0056 and the layout, without Joe's model. It is built and saved in Fusion as "Freyja L45 Bench (Opus)" and can be bent in the [3D view](https://claude.ai/artifact/X1Hc26MDnTT2DnVT63ZqeS).
- 160 parts: 40 of our own as sketches and features, 120 bought ones as plain bodies. Every part is one body in Fusion and within 0.012 % of the offline volume.
- No unintended contact in 23 poses over the range. Straps and ropes were left out of the moving check.
- The sketches are not dimensioned and no user parameters drive them. To change the design, edit `design.py` and rebuild (about 12 minutes).
- For Joe: compare the two by eye and say which ideas to carry into his. Nothing here replaces his model.

![The whole rig](memo145-assets/whole.png)
![The joint from behind](memo145-assets/joint.png)

## Findings on the shared layout

1. **The facet pads jam as laid out.** At the forward stop (12.74 deg) the oblique faces close by 0.58 mm (left) and 0.38 mm (right) at the pad centre; the gap is 0.10 mm. Here the faces are sagittal and L4's pad is crowned about the pivot: the gap stays at 0.08 to 0.09 mm. That assumes side bend is taken in L4's frame, then forward bend; the reverse order differs by up to 0.95 deg of twist.
2. **A load cell under the base cannot read the squeeze.** Tendons and tie both close their load between L4 and L5. Here the cell is in line with the centre tie, which works in phase A only. Phase B's squeeze has to come from the six tendon tensions, or from a different anchor arrangement.
3. **The accepted spinous pad touches L5 in side bend.** At 4.3 deg it moves 1.26 mm sideways at y = -16.8; its clearance is 0.96 mm. Here the pad is 6.0 x 16.4 mm in a 9.4 mm slot, and 0.45 mm is left. L5's two back bush flanges need a filed flat.
4. **Parallel spinous pads stop early.** They meet at the rear edge at about 1.64 deg, 0.31 deg before the 1.955 deg range, against B3's 0.3 deg. Here L5's pad is faced to the stop angle.
5. **The cup thins to almost nothing.** With a 24 mm outside diameter and a 5.4 deg pre-tilt, the wall at the back of the mouth is about 0.02 mm. A metal rim level with the mouth clears the dome by 0.05 mm, so here the rim stops 1.5 mm lower (0.19 mm least over the range).

## Weak points of this design

- L4's printed pedicles: about 44 MPa at the forward stop and 13.5 MPa standing. This is a beam formula on the real sections with rope and strap forces only, no stress concentration and no print direction. It is close to PETG's strength (about 45 to 50 MPa, from memory, unsourced), and the standing figure invites creep.
- The vertebrae follow the fitted bones but are not the meshes. The fitted meshes on file predate the layout and were re-aligned by a shear to within a few mm, so they guided shape only.
- The load cell, disc springs, swaged fittings and screws are generic envelopes. Heat-set inserts are holes only.
- Contact stress on the crowned facet pad was estimated by hand (Hertz, about 44 MPa on Ertalyte at the factored twist).

## Choices made here

Overlaps under 0.6 mm3 in the collision check count as tessellation of touching faces. The Fusion volume check passes within 1 % or 5 mm3. Neither was tuned to a result.

## Independence

Joe's model and its notes were not opened. One file name in the shared folder, "u-bridge-twin-cheek", was seen before the design was made. A thumbnail of his bench on Fusion's Home page was captured after the design was finished.
