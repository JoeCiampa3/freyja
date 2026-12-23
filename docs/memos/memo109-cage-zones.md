STATE: base fcb599debc45 | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:933100a9c2a0 | tests 3690/3780 | dirty yes (cloud, 2 workers; dirty: this memo)

# Memo 109: the space inside the ribcage (body plans brief 1b), the skin over the ribs, and CFRP ribs

Brief: `docs/briefs/architecture/cage-zones-brief1.md` (body plans brief 1b; sha256 892d421ea68b, committed verbatim from the draft Joe approved on 2026-12-10; named `cage-zones-brief1.md` because the housekeeping test wants `-brief<N>.md`). Joe's
same message added two things, folded in here: source a real number for the skin over the ribcage (he thinks the cage can move nearer the
skin and free room), and note that CFRP ribs could stay at bone size instead of growing 3 mm. He chose the wide fit, and asked that nothing
decide where the shoulder roll units or the neck units go until Harmonia covers every segment.

## Decision summary

- **What it means for Freyja.** Harmonia now checks the chest in two rooms: **inside the ribcage** (7.35 l) and **between the ribcage and
  the shell** (5.46 l). In the leading plan both rooms are about 57 % full with what is already placed. The 1.88 l still unplaced (the
  shoulder roll units and the neck units, which Joe has not placed) would take the inside to **82.5 %** or the outer band to **91.1 %**.
  The board shows both numbers; no band changed, and no plan changed rank.
- **The skin over the ribs really is thin in a slim woman.** Published numbers for normal-weight women: about **10 mm** from skin to rib
  over the upper front of the chest (9.9 ± 2.7 mm, ultrasound, 13 women), **7 to 11 mm** at the side under the arm (3 lean women,
  ultrasound), 15 to 20 mm on the back, and **13 mm** over the sternum (13.0 ± 6.0 mm, CT, 21 women). Her fitted cage sits 23 mm under the
  skin at the side (median), 27 mm at the upper front, and 6 mm at the sternum. So the sides and upper front can move out; the sternum
  cannot (it is already nearer the skin than average).
- **Moving the cage out moves room; it does not create it.** At a 10 mm cover the inside grows by **1.24 l** (7.35 to 8.15 l at +3 mm)
  and the outer band shrinks by exactly that much (5.46 to 4.22 l). The bigger cage also needs more rib: **+0.44 l of frame** at +3 mm
  (0.19 l at bone size), so the chest as a whole gets fuller (leading plan 75.7 % to 78.7 %). It pays only if the unplaced units go inside:
  then the inside is **74.4 %** (clear) instead of 82.5 %, with the outer band at 73.3 %.
- **Bone-sized ribs are the bigger lever.** A frame at bone size (CFRP, or anything as slim as bone) is 0.84 l instead of 1.76 l. The leading
  plan's chest goes from **75.7 % (tight) to 69.3 % (clear)** without moving anything, and the inside grows to 8.14 l (unplaced units inside:
  74.5 %). Bone size plus a 10 mm cover: chest 70.6 %, inside 66.0 % with everything inside, outer band 73.3 %.
- **A catch: the fall stroke.** The chest fall zone needs about 57 mm of crush depth at 40 kN (adr-0044 D1: 113 / 57 / 29 mm). Today it is
  booked in the outer band, but at a 10 mm cover there is no 57 mm anywhere outside the ribs (and at the sternum there never was). Either
  the ribcage itself is the crush element, or the stroke happens inside it; then the 1.2 l of chest and back fall zones count inside, and
  the leading plan's inside is 73 % before the unplaced units (99 % with them at the fitted cage, 89 % at a 10 mm cover).
- **Decisions for Joe:**
  1. Accept the zones as built: the file `bodyplan/zones.yaml`, the frame as the wall, and the zone of each seeded part (list in finding 2).
     Recommended: **accept**.
  2. The frame allowance: keep +3 mm (1.76 l) or go to bone size (0.84 l). Recommended: **keep +3 mm on the board** until a rib section is
     drawn, but treat bone-sized CFRP ribs as the cheapest route to a clear chest; it is a one-line change in `zones.yaml` and
     `allowances.yaml` (both Joe's).
  3. The cover: recommended **10 mm at the front and sides as the target for the rib design** (the published lean-woman value), with the
     board left on the fitted cage until the chest fall stroke has a home (decision 4).
  4. Where the chest and back fall strokes live if the ribs come near the skin: in the ribcage (a crushable cage) or inside it. Recommended:
     **ask this of the fall work** (adr-0044's owner, rm.v1-torso-structure) before moving the cage; I did not change their zone.
- **What would change this:** a real rib section (sets the frame volume), a female skeleton source, a breast and shoulder region drawn in
  CAD instead of my two angle ranges, or the fall work putting the chest stroke inside the cage.

The sensitivity figure: `data/skeleton/cage_cover.png` (six cross-sections: the fitted cage, the 10 mm cover and the published profile).

## Findings

1. **Gates.** G1: with no zones file, the new code rebuilds `level0.json` and `STATUS.md` byte for byte as main's (I built the seed with
   the new code before adding `zones.yaml`: `git diff` empty), and a fixture test checks that no key and no line mentions a zone. G2: the
   leading plan's inside fill if every unzoned tenant went there is 82.457 % = memo 108's hand sum 6.0597 / 7.3489 (exact; memo 108 printed
   82.5 %); its assigned inside fill 56.905 % = memo 108's "roll and neck out" sum, and the outer band 56.702 % = memo 108's 56.7 %
   (tolerance 0.1 % of the sum, the brief's). G3: a tenant naming a zone its segment does not declare is a validation error naming the file
   and key, and so is a zone on a tenant in a segment with no zones.
2. **The zones I proposed** (Joe's to accept; none decides a placement Joe kept open):

   | Inside the cage | Between cage and shell | No zone |
   |---|---|---|
   | spine modules, spine drivetrain, compute (carrier or dev kit), cooling, battery pack (when in the chest), harness, comms and IMU | breast padding, chest and back fall zones, shoulder pitch units, their fall sweep, catch-rig hardpoint | shoulder roll units and neck units (Joe: not yet), shell and skin (no volume) |

   The thorax frame is the zones' **wall**: both rooms already leave it out, so it counts against the chest only and is never "unplaced".
   That is a schema addition the brief did not name (`walls`); without it the frame's 1.76 l would sit in the unplaced pile and the
   "if every unzoned tenant went here" fill would read 106 %.
3. **Board.** 12 plans, 0 clear, 5 tight, 7 over, as before. Every plan's band is still its worst segment's (a test checks it): no zone of
   the seed is fuller than the chest as a whole. The fullest inside is the plan with the battery and the dev kit in the chest, 88.8 % (over),
   already over as a segment (91.9 %). The ranked table has a "Worst zone" column; the leader's chest table has a Zone column and a zones
   table; the app's Harmonia tab draws each zone's bar against the same lines.
4. **Published soft tissue over the ribs** (skin to the outer face of the rib or sternum, normal-weight women unless said):

   | Where | Published | Source | Her wide fit (memo 108) |
   |---|---|---|---|
   | Sternum (manubrium) | 13.0 ± 6.0 mm, n 21, BMI 18.5 to 25, CT | Sex-based differences at the sternal IO site (Wayne State student research, core.ac.uk 40508558) | 5.8 mm median, -0.2 min |
   | Upper front, over pectoralis | 9.9 ± 2.7 mm, n 13, BMI 21.3, ultrasound | Folli et al., J Clin Med 2020;9:1958 | 26.6 mm median at 30 deg (breast rows included) |
   | Side, under the arm | 7, 10, 11 mm, 3 women BMI 17.5 to 20.7, ultrasound on cadavers | PMC7185178, table 1 (axillary chest wall attenuation study) | 23.4 mm median, 13.1 min |
   | Upper back, rhomboid | 15.3 ± 3.7 mm | Folli 2020 | 14.9 mm at the midline |
   | Lower back, trapezius / iliocostalis | 20.4 ± 5.1 / 20.1 ± 6.4 mm | Folli 2020 | 28.3 mm median at 120 deg |
   | Lower side ribs 10 to 12 (waist) | 27 to 33 mm, n 83, BMI 24.2, CT | Manzaneda et al., PRS Global Open 2023;11:e5376 | (abdomen, not moved) |

   The side and upper-front numbers carry the weight. The side value rests on three cadavers; the upper-front value on 13 living women.
   Both agree that a slim woman's ribs sit about 10 mm under the skin there, which is Joe's observation. A woman's chest wall to the
   pleura at the 4th and 5th intercostal space (midclavicular) is 31 and 30 mm (n 268, Hsu 2020), which includes the rib and the
   intercostal muscle and is the wrong measure for this.
5. **Cover sweep** (wide fit; the leading plan's 4.18 l placed inside, 3.09 l placed outside, 1.88 l unplaced; chest fill counts the
   frame as it grows):

   | Cover | Frame | Inside (l) | Outer band (l) | Frame (l) | Inside fill, placed / all unplaced too | Outer band fill, placed | Chest fill |
   |---|---|---|---|---|---|---|---|
   | as fitted | +3 mm | 7.35 | 5.46 | 1.76 | 56.9 / 82.5 % | 56.7 % | 75.7 % |
   | as fitted | bone | 8.14 | 5.46 | 0.84 | 51.4 / 74.5 % | 56.7 % | 69.3 % |
   | 15 mm | +3 mm | 7.73 | 4.75 | 2.10 | 54.1 / 78.4 % | 65.2 % | 78.0 % |
   | 10 mm | +3 mm | 8.15 | 4.22 | 2.20 | 51.3 / 74.4 % | 73.3 % | 78.7 % |
   | 10 mm | bone | 9.18 | 4.22 | 1.04 | 45.5 / 66.0 % | 73.3 % | 70.6 % |
   | 8 mm | +3 mm | 8.34 | 3.99 | 2.25 | 50.2 / 72.7 % | 77.6 % | 79.0 % |
   | published profile (10 front, 10 side, 18 back) | +3 mm | 7.91 | 4.55 | 2.12 | 52.9 / 76.6 % | 68.0 % | 78.1 % |
   | published profile | bone | 8.89 | 4.55 | 1.00 | 47.0 / 68.1 % | 68.0 % | 70.4 % |

   All covers from 5 to 20 mm and both frames are in `data/skeleton/cage_cover.json`. At +3 mm the frame's outer face sits c - 3 mm under
   the skin: 7 mm at a 10 mm cover (2 mm inside the 5 mm shell line, so the frame is the shell there), 5 mm at 8 mm.
6. **What moves.** The wall moves out only where it lies deeper than the cover: the sides, the upper front above the breasts, and the back
   beside the spine. It stays as fitted at the sternum (already 6 mm), under the breasts (y 1180 to 1300 mm, 10 to 80 deg either side of
   the front: the breast padding lives there), at the shoulders above the axilla (45 to 135 deg), short of the shoulder blades and collar
   bones (5 mm), and at the vertebrae. Above the axilla the back gain is the space between the shoulder blades and the spine (figure, lower
   right), which is where memo 108 suggested the roll units could go: that room is counted once, inside, if the cage moves.

## How it works

- `bodyplan/zones.yaml` (`zones/1`, schema `docs/schemas/zones-1.schema.json`): per segment, the analysis file, `params`, `walls` and the
  zones, each with a usable address like `/fits/{rule}/volumes/thorax/cavity_t{frame_mm}_l`. Tenants in `allowances.yaml`, splits and
  fit-outs take an optional `zone`. Level 0 adds, only when the zones file exists, `zones` to the document, `zones` and `unzoned_l` to each
  zoned segment of each plan, and `worst_zone` to each plan; a plan's band is the worst of its segments and their zones; ranking is
  otherwise unchanged. The inputs hash covers the zones file's text and the values it reads, so a changed fit stales the board.
- `analysis/cage_cover.py` reads the fitted meshes `ribcage_fit.py` wrote (gitignored) and its JSON. Per 2 mm row, along rays every 1 deg
  from the row's cage hull centre, it moves the hull wall to (shell radius - (cover - 5 mm)) where that is further out, with the holds of
  finding 6. Room inside grows by the moved cells within the t5 shell, and the outer band loses the same cells. The frame is scaled by the
  hull perimeter ratio (+24 % at 10 mm), cage bones only; that is an estimate. Every volume is the fit's JSON value plus a difference
  measured on the decimated meshes, whose hull is within 0.07 % of the JSON's (8.974 against 8.968 l).

## Choices I made

- **`walls`**, not in the brief (finding 2): the frame is the boundary of both zones.
- **The zones read `ribcage_fit.json`, as the brief says**; the cover sweep is a separate file, so trying a cover is an edit of `file` and
  the two addresses in `zones.yaml` (the comment there says how). I did not make the cover a default.
- **Breast and shoulder holds as angle ranges** (y 1180 to 1300 mm and 10 to 80 deg; 45 to 135 deg above the axilla at 1294 mm), read off
  the skin sections (her skin stands more than 5 mm proud of the sternum line at 30 to 100 mm from the midline between 1190 and 1290 mm).
  Not tuned against a result. A wider breast hold lowers every gain.
- **5 mm gap to the girdle bones**, a printing and clearance allowance; the vertebrae stop the ray at the bone (the spine is already in the
  frame).
- **Published profile 10 / 10 / 18 mm**: front from Folli's pectoralis site, side from the three lean cadavers rounded up to 10, back the mean
  of Folli's three back sites (18.6, rounded down to 18). Front-to-side line at 45 deg, side-to-back at 120 deg.
- **Fall zones left outside.** Finding 5's tables keep them in the outer band, as memo 108 did; the summary's fall bullet gives the inside
  numbers if they move.

## My mistakes

- I wrote the cover analysis before its unit test, and the zone test of the seed (G2) after the zone code; the fixture tests for zones came
  first. The first cover run had no spine stop: it swallowed the spinous processes into the cage and overstated the gain by about 0.07 to
  0.15 l, which I caught on the section plot.
- My first zone build counted the frame as an unplaced tenant (106 % "if every unzoned went inside"); that is why `walls` exists.

## Process

- Branch `claude/project-thread-wrc23b` from main after PR 109 merged. The Harmonia expansion thread (memo 110) stacks on it. `CLAUDE.md`'s current architecture brief line now names brief 1b.
- `CONVENTIONS.md` (same commit as the schema change): the `bodyplan/` and authored-file rows name `zones.yaml`, a **zone** joins the body
  plan terms with the band rule, and the `analysis/` and `data/skeleton/` rows and a generated-file row name `cage_cover.py`, `.json`, `.png`.
- Tests: new `test_bodyplan_zones.py` (21) and `test_cage_cover.py` (9), two tests added to `test_bodyplan_seed.py` (G2 and no band
  change) and one to `test_ui_harmonia.py`. Fresh cloud container (4 CPUs, 2 workers): the first `fy test` ran all 208 files (2789 s) and
  showed two environment reds beyond memo 108's list: the brief's first file name (fixed by the rename) and `fall_room` / `envelope_arm_bodies`
  / `analysis_inputs_hash[fall_room]` without the envelope cache (fixed by `fy envelope cache pull`, envelope-cache-3a4b5e4c3ca9). Each
  commit's `fy test` then ended at the same **17 known cloud reds in 12 files** (agents_toy, characterization_file, characterization_geometry,
  drives_shoulder 2, shoulder_packaging g5, thread_csv, thread_hook, ui_graph 3, ui_impact 2, ui_library, ui_why 2, yaw_room): zones commit
  ran 35 files (528 passed), cover commit 44 files (860 passed). `ui_schemas` went red once because the new schema file was untracked; it
  passes once staged.
- Not done: the brief's out-of-scope items (placement, the narrow fit, the fit itself). Not checked on Windows.

## Questions for Joe

1. Decisions 1 to 4 above.
2. Should the next segment Harmonia covers be the shoulder (the roll units' other home) or the neck (the neck units' other home)? Either
   would turn one of the "unplaced" lines into a real choice.

Sources: [Folli 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7356170), [sternal soft tissue](https://core.ac.uk/works/40508558),
[axillary chest wall (PMC7185178)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7185178), [Manzaneda 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10653596),
[Hsu 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7609141/).
