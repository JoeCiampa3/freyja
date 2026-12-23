# Memo 130c: shape or placement? Surface distance, matched chest and silhouettes for the spine model (spine-model brief 1, after memo 130b)

STATE: base 40dd1cc52249 | brief architecture sha256:0e614c5f7cfa, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4296/4325 | dirty yes (this memo)

`fy state` at 40dd1cc: 33 files run, 581 passed, 1 skipped; 3748 tests in 205 files reused; 133.6 s with 8 workers.

## Decision summary

- **Joe's question (2026-12-18):** how much of the machine-against-human skin difference is visible shape, and how much is the upper body
  sitting somewhere else, which the hips could make up?
- **In the bends, most of it is placement.** It is visible with the pelvis held fixed, and a rigid move of the whole body removes most of
  it. Forward 40, back max:

  | Set | Vertex (memo 130) | Surface | Silhouette (side) | Surface after the matched chest | The move |
  |---|---|---|---|---|---|
  | Ideal sharing (rigid T1–T8 only) | 41.3 | 37.7 | 35.1 | **6.3** | 26.9 mm, 5.8° |
  | Balanced units | 58.8 | 52.3 | 52.1 | **12.5** | 42.4 mm, 7.0° |
  | No springs | 98.4 | 89.7 | 86.2 | **31.1** | 73.6 mm, 9.7° |

  The surface distance is 8 to 11 % below the vertex metric here, so very little of the difference is skin sliding along an outline that
  matches.
- **Twist is shape, not placement.** Ideal sharing at twist 20 left: surface 13.0 mm, and 13.2 after the matched chest. At twist 30.9
  left: 26.8, then 21.3. The rigid block takes the whole twist at T8/9, and no rigid move of the body hides that.
- **Side bends lie between the two.** Ideal sharing at side 30 right: surface 26.4 mm, 10.3 after the matched chest. From the side the
  outline is 8.1 mm off; from behind the flank is 29.3 mm off.
- **Even with the chest matched, ideal sharing stays over 3 mm at every bent pose.** The smallest are hang lean 30 and reach lean 30
  (3.06 mm), then forward 20 (3.19); upright is 0.0.
- **"The hips could make it up" needs a qualifier.** For ideal sharing the fitted turn is about a point at L5/S1 height, about 100 mm above
  the hip joint centre. A hip flexion through the same angle therefore leaves about 10 mm at forward 40 (0.101 rad × 100 mm), for the
  knees or ankles to make up. With balanced units the centre is 29 mm from the hip, which leaves about 3.5 mm.
- **Silhouette line, ideal sharing.** From the side, the back outline is more than 3 mm off at 16 of 20 poses: all but upright (0.0),
  side 15 right (1.8), side 15 left (1.7) and walking peak (2.1). From behind (the flanks below the armpit) it is over at 14 of 20, and
  on either view at 19 of 20, every pose but upright.
- **Memo 130's and 130b's numbers are unchanged:** all 12946 values of `spine-diff/2`, walked leaf by leaf against the new file.
- **Decisions for Joe:**
  1. Accept the three silhouette rules I set after seeing first results (Rules, below)? Recommended: yes. They changed no side-view verdict
     and no 3 mm verdict at the six drawn poses.
  2. Add a matched-chest silhouette, that is, the outline after the rigid move, as the visible form of measure 2? Recommended: yes. It
     adds about 1 minute to the build.
  3. Is the pelvis allowed to lean differently from the human's in bends (5.8° at forward 40 with ideal sharing, 7.0° with balanced
     units)? It is a controller and gait question, not a geometry one. If yes, the bend poses' remaining shape is 3 to 10 mm with ideal
     sharing; twist stays 7 to 21 mm whatever the pelvis does.
- **What would change this:**
  - The fit uses all 1173 thorax vertices, the lower ribs included, and those move with the machine's pivots. An upper-thorax-only fit
    would give other transforms and residuals.
  - A matched-chest silhouette (decision 2) that did not follow the matched surface numbers.

Branch `claude/spine-model`: commit 40dd1cc, on top of memo 130b's 241aa3d. Memo number 130c: the third memo on this branch.

## The table: four measures, back max, mm

Each cell gives **vertex / surface / matched-chest surface / silhouette**:

- **Vertex:** memo 130's metric, the same skin vertex on both bodies.
- **Surface:** the larger of the two one-way maxima, machine vertex to the nearest point on the human's surface and the reverse.
- **Matched-chest surface:** the same after the whole machine is moved by the least-squares fit of its thorax skin onto the human's.
- **Silhouette:** the largest gap along the back outline seen from the side, with the pelvis where it is.

Twist 30.9 compares the machine with the human at 27.397 deg, as in memo 130.

| Pose | No springs | Stock | Balanced | Ideal sharing |
|---|---|---|---|---|
| upright | 25.5 / 24.8 / 16.6 / 21.9 | 5.9 / 3.5 / 4.2 / 3.5 | 0.0 / 0.0 / 0.0 / 0.0 | 0.0 / 0.0 / 0.0 / 0.0 |
| forward 20 | 49.8 / 45.9 / 18.3 / 38.4 | 51.9 / 49.6 / 21.1 / 49.2 | 29.5 / 27.4 / 6.1 / 26.6 | 20.7 / 18.8 / 3.2 / 18.2 |
| forward 40 | 98.4 / 89.7 / 31.1 / 86.2 | 85.1 / 78.7 / 26.9 / 78.5 | 58.8 / 52.3 / 12.5 / 52.1 | 41.3 / 37.7 / 6.3 / 35.1 |
| forward 60 (machine at 57.07) | 71.4 / 64.8 / 21.5 / 63.7 | 71.2 / 63.9 / 20.8 / 63.6 | 71.2 / 63.9 / 20.8 / 63.6 | 46.3 / 43.4 / 10.3 / 39.8 |
| extension 15 | 22.2 / 19.7 / 8.6 / 17.7 | 34.3 / 32.8 / 6.1 / 32.3 | 27.2 / 25.7 / 4.4 / 25.3 | 19.0 / 17.5 / 5.1 / 17.2 |
| side 15 right | 42.0 / 40.8 / 19.3 / 27.0 | 22.5 / 19.5 / 5.7 / 6.5 | 20.3 / 17.4 / 5.6 / 3.4 | 17.3 / 13.4 / 5.1 / 1.8 |
| side 15 left | 29.8 / 29.7 / 17.0 / 24.8 | 22.8 / 19.6 / 5.8 / 6.2 | 20.3 / 17.5 / 5.6 / 3.3 | 17.3 / 13.4 / 5.2 / 1.7 |
| side 30 right | 45.0 / 42.5 / 18.3 / 24.4 | 39.2 / 30.9 / 10.9 / 9.9 | 36.9 / 29.4 / 10.6 / 8.8 | 34.6 / 26.4 / 10.3 / 8.1 |
| side 30 left | 44.9 / 42.6 / 18.2 / 24.2 | 39.6 / 30.9 / 10.9 / 9.4 | 36.9 / 29.6 / 10.7 / 8.5 | 34.6 / 26.5 / 10.3 / 7.9 |
| twist 10 left | 33.8 / 25.7 / 17.9 / 24.1 | 13.6 / 8.8 / 6.9 / 8.7 | 10.4 / 6.3 / 6.9 / 5.8 | 10.4 / 6.3 / 6.9 / 5.8 |
| twist 10 right | 34.3 / 29.8 / 16.5 / 23.6 | 13.2 / 8.7 / 7.0 / 8.6 | 10.4 / 6.6 / 7.0 / 5.5 | 10.4 / 6.6 / 7.0 / 5.5 |
| twist 20 left | 43.6 / 29.7 / 19.2 / 26.7 | 23.8 / 14.5 / 13.2 / 12.7 | 20.9 / 13.0 / 13.2 / 9.9 | 20.9 / 13.0 / 13.2 / 9.9 |
| twist 20 right | 44.5 / 35.1 / 17.5 / 26.4 | 23.4 / 14.2 / 12.9 / 12.2 | 21.0 / 13.6 / 12.9 / 9.2 | 21.0 / 13.6 / 12.9 / 9.2 |
| twist 30.9 left | 54.1 / 36.3 / 23.6 / 28.7 | 36.3 / 25.2 / 21.3 / 20.0 | 36.9 / 26.8 / 21.3 / 17.3 | 36.9 / 26.8 / 21.3 / 17.3 |
| twist 30.9 right | 59.9 / 43.7 / 22.8 / 28.6 | 36.9 / 26.3 / 20.7 / 19.5 | 36.6 / 27.8 / 20.7 / 16.8 | 36.6 / 27.8 / 20.7 / 16.8 |
| hang lean 30 | 77.2 / 73.8 / 34.2 / 69.7 | 55.6 / 53.4 / 24.6 / 53.1 | 39.0 / 37.0 / 10.6 / 36.4 | 19.7 / 17.9 / 3.1 / 17.4 |
| hang lean 60 | 97.7 / 89.2 / 31.8 / 85.4 | 83.9 / 77.8 / 27.4 / 77.7 | 72.1 / 65.9 / 19.4 / 65.8 | 39.3 / 35.8 / 6.0 / 33.4 |
| side lean 45 | 90.7 / 84.2 / 34.1 / 79.3 | 70.7 / 66.5 / 26.3 / 66.4 | 57.0 / 52.9 / 15.7 / 52.7 | 29.6 / 26.7 / 4.4 / 25.7 |
| reach lean 30 | 77.2 / 73.8 / 34.2 / 69.7 | 53.9 / 51.7 / 23.8 / 51.4 | 35.9 / 33.9 / 8.9 / 33.3 | 19.7 / 17.9 / 3.1 / 17.4 |
| walking peak | 41.5 / 41.4 / 20.1 / 31.3 | 13.5 / 12.8 / 5.0 / 3.5 | 12.3 / 11.4 / 4.8 / 4.1 | 9.5 / 6.6 / 4.3 / 2.1 |

**On the silhouette measure, ideal sharing (the rigid block alone) puts the back outline more than 3 mm from the human's at 16 of 20
poses. The four exceptions are upright (0.0 mm), side 15 right (1.8), side 15 left (1.7) and walking peak (2.1).** From behind, along the
flanks, 14 of 20 are over 3 mm. The six under 3 mm are upright 0.0, forward 20 1.2, extension 15 2.8, hang lean 30 1.1, side lean 45
3.0 (2.97) and reach lean 30 1.1. On either view, 19 of 20 are over, every pose but upright. Two of these sit within the silhouette's
0.5 mm tolerance of 3 mm: extension 15 from behind (2.80) and side lean 45 from behind (2.97). The memo 130 summary line is unchanged:
the back's vertex metric is over 3 mm at all 20 poses with no springs.

The ring set is in the file, but not in this table. It is within 3.4 mm of balanced units on every measure at every pose. The largest
differences are at walking peak: 10.5 / 8.5 / 4.5 / 3.2 against 12.3 / 11.4 / 4.8 / 4.1, and 7.6 against 11.0 from behind.

### The outlines

Trunk outlines (with head and neck) from the side, human orange and machine blue. The measured back outline is heavy, and the black bar
marks the largest gap. The number in each panel title is the file's.

![Outlines from the side](memo130c-assets/outline-side.png)

From behind. The measured outline is the flanks below the armpit, facing sideways:

![Outlines from behind](memo130c-assets/outline-behind.png)

### The silhouette from behind: largest flank gap, mm

| Pose | No springs | Stock | Balanced | Ring | Ideal |
|---|---|---|---|---|---|
| upright | 7.0 | 0.5 | 0.0 | 0.0 | 0.0 |
| forward 20 | 8.0 | 4.6 | 1.8 | 1.8 | 1.2 |
| forward 40 | 17.4 | 11.3 | 8.6 | 8.6 | 5.7 |
| forward 60 | 17.8 | 14.5 | 14.5 | 14.5 | 9.9 |
| extension 15 | 9.7 | 4.0 | 3.6 | 3.5 | 2.8 |
| side 15 right | 28.3 | 20.5 | 18.7 | 16.6 | 14.5 |
| side 15 left | 13.0 | 20.8 | 18.8 | 16.6 | 14.5 |
| side 30 right | 37.2 | 34.7 | 32.7 | 33.7 | 29.3 |
| side 30 left | 37.4 | 35.0 | 32.8 | 33.8 | 29.3 |
| twist 10 left | 7.0 | 4.9 | 4.5 | 4.5 | 4.5 |
| twist 10 right | 10.1 | 4.8 | 4.6 | 4.6 | 4.6 |
| twist 20 left | 7.5 | 11.0 | 11.4 | 11.4 | 11.4 |
| twist 20 right | 17.7 | 11.4 | 11.8 | 11.8 | 11.8 |
| twist 30.9 left | 13.9 | 17.5 | 17.8 | 17.8 | 17.8 |
| twist 30.9 right | 24.2 | 18.0 | 18.4 | 18.4 | 18.4 |
| hang lean 30 | 12.2 | 5.2 | 2.7 | 2.7 | 1.1 |
| hang lean 60 | 17.0 | 10.9 | 8.9 | 8.9 | 5.2 |
| side lean 45 | 14.5 | 7.6 | 5.5 | 5.5 | 3.0 |
| reach lean 30 | 12.2 | 5.1 | 2.5 | 2.4 | 1.1 |
| walking peak | 22.5 | 12.8 | 11.0 | 7.6 | 6.4 |

### The matched-chest transform per pose

Each cell gives the shift of the machine's thorax centroid onto the human's (mm) and the turn about it (deg). The file holds both as vectors
in workbench axes (`shift_mm`; `rotation_vector_deg` about x, the lateral bend axis, y, the twist axis, and z, the flexion axis). The
turn is mostly about z in the sagittal poses and about x in the side bends.

| Pose | No springs | Stock | Balanced | Ideal |
|---|---|---|---|---|
| upright | 20.6, 2.27 | 3.4, 0.07 | 0.0, 0.00 | 0.0, 0.00 |
| forward 20 | 33.3, 5.51 | 42.2, 4.39 | 21.3, 3.48 | 13.6, 2.88 |
| forward 40 | 73.6, 9.72 | 66.2, 8.53 | 42.4, 6.96 | 26.9, 5.77 |
| forward 60 | 53.4, 7.67 | 53.4, 7.63 | 53.4, 7.63 | 31.6, 5.95 |
| extension 15 | 13.1, 3.31 | 25.8, 3.78 | 19.3, 3.36 | 12.0, 2.81 |
| side 15 right | 30.5, 5.89 | 16.8, 2.75 | 14.9, 2.56 | 10.3, 2.34 |
| side 15 left | 21.8, 3.58 | 17.0, 2.74 | 14.9, 2.56 | 10.3, 2.34 |
| side 30 right | 33.8, 6.77 | 26.0, 4.99 | 24.0, 4.79 | 20.5, 4.69 |
| side 30 left | 33.9, 6.46 | 26.1, 5.01 | 24.0, 4.79 | 20.5, 4.69 |
| twist 10 left | 20.1, 1.66 | 5.3, 1.38 | 3.7, 1.42 | 3.7, 1.42 |
| twist 10 right | 21.3, 3.34 | 5.0, 1.47 | 3.7, 1.43 | 3.7, 1.43 |
| twist 20 left | 19.6, 2.03 | 8.6, 2.80 | 7.3, 2.85 | 7.3, 2.85 |
| twist 20 right | 22.0, 4.57 | 8.3, 2.90 | 7.3, 2.86 | 7.3, 2.86 |
| twist 30.9 left | 19.2, 5.41 | 14.0, 6.55 | 12.7, 6.60 | 12.7, 6.60 |
| twist 30.9 right | 23.2, 7.95 | 13.7, 6.67 | 12.7, 6.62 | 12.7, 6.62 |
| hang lean 30 | 62.3, 6.05 | 46.1, 4.38 | 30.3, 3.93 | 12.9, 2.74 |
| hang lean 60 | 73.3, 9.45 | 65.7, 8.26 | 55.0, 7.56 | 25.6, 5.49 |
| side lean 45 | 69.8, 7.94 | 56.8, 6.36 | 44.1, 5.81 | 19.3, 4.11 |
| reach lean 30 | 62.3, 6.05 | 44.6, 4.24 | 27.6, 3.71 | 12.9, 2.74 |
| walking peak | 29.3, 4.84 | 10.8, 1.46 | 9.4, 1.20 | 4.4, 1.12 |

Where the sagittal turn is centred, against the hip joint centre (workbench `hjc` x 42, y 874 mm). Computed for this memo with the
module's own functions; not in the file.

| Pose | Set | Turn, deg | Centre x, y, mm | Centre to hip, mm |
|---|---|---|---|---|
| forward 20 | no springs / balanced / ideal | 5.51 / 3.48 / 2.88 | (23, 873) / (46, 899) / (55, 980) | 18 / 25 / 107 |
| forward 40 | no springs / balanced / ideal | 9.72 / 6.96 / 5.77 | (−25, 812) / (21, 895) / (43, 975) | 91 / 29 / 100 |
| hang lean 60 | no springs / balanced / ideal | 9.45 / 7.56 / 5.49 | (−28, 801) / (−2, 832) / (45, 975) | 101 / 60 / 101 |
| extension 15 | no springs / balanced / ideal | 3.31 / 3.36 / 2.81 | (91, 1015) / (74, 938) / (64, 1023) | 149 / 72 / 151 |

The ideal-sharing centres all sit at y 975 to 1023, which is L5/S1's height (`ljc` y 979): the ideal machine's lumbar column turns the
thorax about its own base. A pure hip flexion is a turn about the hip, about 100 mm lower, so it reproduces the angle but leaves a shift
of the turn times that distance.

## Findings

1. **The vertex metric was not hiding a matching outline in the bends.** With the pelvis held fixed, the surface distance is 4 to 11 %
   below the vertex metric at the forward bends, extension and holds (3.9 % at hang lean 30 with stock springs, 11.4 % at extension 15
   with none), and the side-view silhouette is a few mm lower again:
   - forward 40, ideal: 41.3, 37.7, 35.1;
   - hang lean 60, ideal: 39.3, 35.8, 33.4.

   The machine's back really is in another place.
2. **Placement accounts for most of the bend difference.** The matched-chest surface keeps this share of the surface number (ideal
   sharing / balanced units / no springs):
   - forward 40: 17 % / 24 % / 35 %;
   - hang lean 60: 17 % / 29 % / 36 %;
   - forward 20: 17 % / 22 % / 40 %.

   Springs move the machine towards the ideal, and the ideal's remaining shape at forward 40 is 6.3 mm.
3. **The twist difference is shape.**
   - **Surface vs vertex:** the surface distance is well below the vertex metric at the twists (twist 20 left, no springs: 43.6 → 29.7),
     because twisted skin slides along the trunk's own surface.
   - **The matched chest gains nothing:** with ideal sharing or balanced units, twist 10 6.3 → 6.9, twist 20 13.0 → 13.2, twist 30.9
     26.8 → 21.3.
   - **Why:** the machine twists only at T8/9, the human over T1 to L5, so the thorax turns against an untwisted lumbar. Fitting the
     thorax moves the error to the waist (twist 20 left, ideal: matched waist max 23.5 mm).
4. **Side bends show from behind, not from the side.** Ideal sharing at side 30:
   - side-view back gap 8.1 mm;
   - flank gap from behind 29.3 mm, at the top of the left flank under the armpit (the outline sheet);
   - after the matched chest, a back surface of 10.3 mm.
5. **Without springs, upright is shape too:** vertex 25.5 mm, surface 24.8, matched chest 16.6, silhouette 21.9. The zigzag (memo 130,
   finding 1) bends the outline itself. Stock springs at upright: 5.9 / 3.5 / 4.2 / 3.5.
6. **Stock springs at extension 15** are 34.3 mm on the vertex metric (memo 130b, finding 2) but 6.1 mm after the matched chest. The
   bend crowds into the spring-free lower lumbar, which puts the thorax somewhere else more than it changes the shape.
7. **The surface target does not matter.** I took the human's trunk plus one ring of quads. Against the whole skin (arms, head and legs
   included), no region's maximum moves at any pose, for no springs or ideal sharing: the largest drop is 0.000 mm.
8. **The pose table's cost:**
   - build 3 min 49 s, against about 103 s at memo 130b;
   - file 697 KB, against 386 KB; the Spine pane loads it whole;
   - `test_spine_diff.py` and `test_spine_shape.py` together 270 s, mostly G8's fresh build.

   Most of the cost is the silhouettes: 1.1 s per body for both views, six bodies per pose. The raster spans head to hip (about
   3000 × 1500 px at 0.25 mm), and the blur and contour trace on that image dominate.

## Rules [set before results unless marked]

- **Regions:** memo 130's back, waist and front masks, unchanged.
- **Surface:**
  - point-to-triangle, exact (Ericson's closest point by Voronoi region);
  - candidates pruned by the nearest vertex distance plus the largest centroid-to-corner radius, which provably contains the nearest
    triangle;
  - target: the other body's trunk and one ring of quads, each quad split on its first diagonal;
  - both directions reported per region; the table takes the larger.
- **Matched chest:**
  - Kabsch over the 1173 thorax vertices (largest body weight the thorax's), which correspond one to one;
  - the whole machine skin moved by that fit;
  - transform: p → R (p − c_machine) + c_human, reported as the centroid shift and R's rotation vector.
- **Silhouette:**
  - orthographic, from her right (along z) and from behind (along x);
  - raster at 0.25 mm by an exact pixel-centre-in-triangle test, edges inclusive;
  - one-pixel Gaussian, traced at the half level, outer contour only; curves resampled at 1 mm for drawing;
  - measured points every 0.25 mm; targets the other outline at 0.05 mm;
  - an outline point takes the label of the nearest projected silhouette vertex of its own body;
  - gap: the larger of the two one-way maxima, from each body's measured points to the other's whole outline.
- **Changed after seeing body results** (each a definition of which part of the outline counts):
  1. **Head and neck in the silhouette mesh,** never measured from. With the trunk cut at the neck, the back outline's largest gaps sat on
     that false end: walking peak and side 30 put the maximum at the neck cut.
  2. **Behind view, the outline must face sideways** (outward normal within 45° of horizontal, the tangent over a 2 mm chord). The flank
     sector alone took in the shoulder tops, so at forward 40 the "side" gap was the upper back curling over the top (40.2 mm).
  3. **Behind view, below the armpit only** (the lowest arm-hole cut vertex at rest, y 1291.39 mm). With rule 2 alone, forward 40's and
     hang lean 60's maxima were the sides of the neck's base (40.0, 37.8 mm).

  The six drawn poses under each rule (no springs / stock / balanced / ideal), mm:

  | Pose | Side, first rule | Side, final | Behind, first rule | Behind, rule 2 | Behind, final |
  |---|---|---|---|---|---|
  | forward 20 | 38.4 / 49.2 / 26.7 / 18.2 | 38.4 / 49.2 / 26.6 / 18.2 | 9.7 / 10.5 / 3.5 / 2.3 | 8.0 / 4.6 / 1.8 / 1.2 | 8.0 / 4.6 / 1.8 / 1.2 |
  | forward 40 | 86.2 / 78.5 / 52.1 / 35.1 | unchanged | 40.2 / 33.9 / 21.1 / 14.8 | 40.0 / 11.3 / 8.6 / 5.7 | 17.4 / 11.3 / 8.6 / 5.7 |
  | side 30 right | 24.4 / 9.9 / 9.5 / 8.9 | 24.4 / 9.9 / 8.8 / 8.1 | 37.2 / 34.7 / 32.8 / 29.3 | 37.2 / 34.7 / 32.7 / 29.3 | as rule 2 |
  | twist 20 left | 26.7 / 12.7 / 9.9 / 9.9 | unchanged | 8.4 / 11.0 / 11.4 / 11.4 | 7.5 / 11.0 / 11.4 / 11.4 | as rule 2 |
  | hang lean 60 | 85.4 / 77.7 / 65.8 / 33.4 | unchanged | 38.2 / 32.0 / 25.8 / 13.2 | 37.8 / 31.3 / 25.2 / 12.9 | 17.0 / 10.9 / 8.9 / 5.2 |
  | walking peak | 31.3 / 3.5 / 4.1 / 2.1 | unchanged | 22.5 / 12.8 / 11.0 / 6.4 | unchanged | unchanged |

  The side view moved by at most 0.8 mm. The ideal column's over/under-3 mm verdict is the same under all three rules at these six
  poses; the closest case, forward 20 from behind, moves 2.3 → 1.2 and is under 3 mm in both.

## Tolerances and why

| Value | Set | Why | Measured |
|---|---|---|---|
| Surface distance against the closed form and against brute force: 1e-9 mm | before | the computation is exact; only float rounding is left | within it in all six Voronoi zones of one triangle, and over 400 random points on a closed sphere |
| Kabsch: a known motion recovered to 1e-9 | before | exact in exact arithmetic | within it |
| Silhouette gap: 0.5 mm | before | a 0.25 mm raster places each outline within half a pixel (0.125 mm), plus the 0.05 mm target spacing, plus margin | a sphere moved 0.3, 1, 3 and 5 mm reads back 0.300, 1.000, 3.000, 5.000; its rim lies at 99.885 to 100.084 mm for radius 100 (the polygon's inner radius is 99.966) |
| Facing rule's edge in the test: 1° | after a test failure, not a body result | the 2 mm chord places the 45° edge within a degree on a 100 mm circle | 45.67° (0.67° over); a sphere moved up 5 mm reads 5 sin 45° = 3.54 within 0.5 mm |
| 3 mm line | memo 130 | Joe's display threshold, not a gate | unchanged |
| The file against memo 130's and 130b's printed numbers: 0.05 mm | before | half the printed 0.1 mm | all 80 back maxima, 80 sharing parts and 20 ideal values within it |

Three method changes followed test failures on the sphere, before any body result was read:

- PIL's polygon fill rounds corners to whole pixels and fills inclusively, which put the rim 0.54 mm outside its true radius. I replaced it
  with my own exact rasteriser.
- The binary image's staircase made the curve 5.5 % long (663 mm against 628). The one-pixel blur fixes it: 632 mm.
- A ±0.25 mm tangent wobbled by a few degrees at the 45° edge (3 mm at radius 100). The 2 mm chord fixes it.

## What was built

- **40dd1cc.** `tools/skeleton/spine_shape.py` (new):
  - the measures, their rules (docstring) and the `measures` block the file carries;
  - `surface_distance`, `closest_points`, `rigid_fit`, `fit_numbers`, `fill`, `raster_outline`, `Outline`, `silhouette_gap`, `Trunk`.

  `spine_diff.py`:
  - schema `spine-diff/3`;
  - `flank`, and the shared `_around` under memo 130's `regions`, which is unchanged;
  - the trunk built in `Scene`;
  - `machine_block` adds `surface`, `matched_chest` and `silhouette`; `ideal_block` puts memo 130's ideal column in the file with all
    four measures;
  - `outline_sheets` and `fy skeleton spine-outlines --out DIR`.

  The file's top level gains `measures` and `trunk` (the counts: 11148 silhouette triangles, 2852 target triangles, 124 cut vertices,
  1173 thorax, 4301 head and neck, 354 flank vertices below the armpit). CONVENTIONS: the `spine_diff.json` row (`spine-diff/3`, and the
  two PNGs as generated files) and the `tools/skeleton/` row (`spine_shape.py`), in the same commit. `test_spine_view.py`'s schema pin
  moved from /2 to /3.
- **This memo.**

## Checks

- **Tests:**
  - `test_spine_shape.py`, 12 tests: closed forms and brute force.
  - `test_spine_diff.py`, 25 tests, including:
    - memo 130's and 130b's 180 printed numbers pinned;
    - every set reaches the same totals (so one ideal machine serves them all);
    - surface ≤ vertex on every region, set and pose;
    - the thorax RMS falls with the fit;
    - the overlay command writes both sheets.
  - Together: 37 passed in 270 s. Red first, for an ImportError, the missing `ideal` key and the schema.
- **Unchanged numbers:** all 12946 leaves of `spine-diff/2` equal in the new file; the same 34 input files.
- **Determinism:** G8's fresh build equals the committed bytes. The two PNGs from two runs are byte-identical.
- **`fy test`:**
  - first run: 1075 passed, 1 failed (`test_spine_view`'s schema pin), 1 skipped in 49 files; 3253 reused in 189; 331.4 s;
  - after the fix: 619 passed, 1 skipped in 29 files; 3710 reused in 209; 136.2 s;
  - `fy state`: as at the top.

## My mistakes

- **I set three silhouette rules after seeing body results** (Rules, changed). Each one narrows the measured outline to what Joe named,
  the back and the side. Each also changes numbers, and the order was wrong: I wrote the first rules without drawing an outline. The table
  above gives the numbers under every rule.
- **I used PIL's polygon fill without checking its pixel convention.** The sphere test caught a 0.54 mm outward bias before any body
  number was taken.
- **I bumped the schema without searching for other pins of it.** The first `fy test` failed on `test_spine_view.py`'s `spine-diff/2`.

## Questions for Joe

1. Accept the three silhouette rules set after the first results? Recommended: yes.
2. A matched-chest silhouette, the outline after the rigid move, as a fifth column? Recommended: yes.
3. In bends, may the pelvis lean differently from the human's (5.8° more at forward 40 with ideal sharing)? That decides whether
   placement counts against the machine at all.
4. Still open from memo 130b: Checkpoint B's spring sets, the pane's default set (no springs or stock), and whether this branch goes to its
   PR first.
