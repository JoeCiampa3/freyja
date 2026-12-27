# dg-017-human-shoulder: claims (round 3)

How to run: `python <script>.py <args>` in `package/scripts/`, from the repository's `requirements.txt`. Inputs: `package/data/`, `package/vendor/` (code and data copied from memos 164 and 166), and three
tracked repository files, `data/shoulder/room.json`, `data/shoulder/axis_search.json`, `sim/models/freyja.xml`. `build_room.py`, `build_cage.py`, `extract_recordings.py`, `render_body.py` and `ball_moving.py` need more (named in each) and
their outputs are in `package/data/` and `package/figures/`. Times on one CPU: fits 60 to 150 s each, hinge 60 s, checks 60 to 110 s, motor searches 30 to 110 s, the rest seconds.

Frame: thorax, right side, x forward, y left, z up, mm, from the shoulder centre. `skin out` = how far a part stands past the room under the skin (5 mm shell included). `rib dent` = how far the ribs must come in, 2 mm gap included.
`Off a human` = distance of the arm's top end from where a human's goes: first number the 12-person average path, second one recorded man. Joe's own picture of the anatomy and the ranked requirements are in `requirements.md`. The chosen layout is `data/fit/hinge-free-10-0-40x52x26-2.json`.

## The human numbers

C1: In 18 recordings of one man (raising forward, sideways, shrugging; empty and 2 kg) the distance from the breastbone joint to the shoulder's centre stays between 153 and 164 mm. His bones are rigid in the
model that read the recordings, so this is one man's geometry and not a law; the 12-person path needs 141 to 176 mm about a fixed point. `joint_centre.py`.
C2: Freyja's shoulder joint is 192.5 mm from her midline, 6.7 mm outside her own sculpt's shoulder tip (memo 38, one picked point) and about 2 mm outside an average woman's tip at her height (recalled ANSUR II
number, unchecked). A human's joint sits inside the tip. The body mesh's own rig has it at 158.9. So it looks too far out; how far is not settled. `joint_centre.py`.
C3: Moving a collarbone and the joint on it the way a human does takes, over the seven strokes run, up to 26 N m, 64 deg/s and 15 W empty (222 deg/s arm), and 31 N m, 52 deg/s and 17 W with 1 kg (180 deg/s arm), with 1 kg
of parts riding on it. The referee's wider set of strokes gave 5 to 10 % more (33 N m, 68 deg/s, 20 W). Held in neutral with 1 kg in the hand it must hold 20 N m; the work done is nil, and with a brake so is the power. `girdle_loads.py`, `worst`.
C4: `data/human_shoulder.yaml` tags every outside number used here with its source and how it was read; those marked `fetch-summary` or `recalled` were not checked in the paper itself.
## What a human-like shoulder needs

C5: A collarbone turning on two hinges at the breastbone brings the shoulder's centre to 23, 26 and 36 mm (12 people) and 1, 7 and 7 mm (one man) off a human's, reaching, out to the side and overhead, against 46, 74, 101 and 25, 44, 59
today. One tilted hinge there gives 23, 31, 36 and 11, 16, 11. Best angle in every pose. `paths.py`.
C6: One hinge behind the ribs does better on the 12-person path: axis (0.73, 0.68, -0.08), passing 84 mm from the shoulder's centre through the point (-58, 61, -2), gives 9, 16 and 6 mm (12 people) and 13, 15 and 14 mm (one man) with
the best angle in every pose. The search was free to put the hinge anywhere within 110 mm; two of three seeds end there. `hinge.py 110`.
C7: Driven by one fixed rule of where the arm points (three fitted numbers, fitted on the same two paths it is scored on), the same hinge gives 17, 25 and 17 mm, and 19, 23 and 40 mm. The rule has no jump over the 799 required
directions: at most 1.14 degrees of hinge per degree of arm (the referee's figure; 1.06 between neighbours 4 to 9 degrees apart). (Round 1's rule jumped with the arm straight up.) `rhythm.py`.
C8: Turning the arm's base as the recorded man's shoulder blade turns narrows the cone the arm must swing through from 96 to 82 degrees either side; a two-hinge collarbone only to 94. The required set includes the arm behind the body, where
neither source has data and the base is left still. `cone.py`.

## The layout

C9: On that hinge, with rhythm.py's rule, memo 166's own pitch and roll parts fit with the skin out 2.1 mm at worst and 1.9 with the arm hanging (2.4 if the skin over the blade is not let move with it, which is the like-for-like
number for a fixed base), no arm direction lost of all 799, 28.7 degrees or more between arm and pitch axis, and the arm's top end 12, 25 and 15 mm (12 people) and 24, 21 and 43 mm (one man) off a human's. The same search with a fixed base
and today's pitch axis gives 8.3 mm of skin, 26 degrees, and 33, 47, 80 and 17, 22, 40 mm: against the one man, the fixed base is as good reaching and overhead. Both use memo 166's full-length 48 mm wheels; memo 166b's stepped
ones bring the fixed base to 6.3 mm and were not tried on the hinge. `fit.py hinge free 10 0 40x52x26 2`, `fit.py fixed u1 25 0 none 1`, `check_all.py`.
C10: Four seeds of the hinge layout give 2.1, 2.3, 2.3 and 5.5 mm of skin on all 799 directions (2.4 to 6.0 like for like), a 16 to 19 mm rib dent and no direction lost. `check_all.py`.
C11: With a fixed base, a free pitch axis and no charge for motion, the best found is 6.0 mm (axes free to move 60 mm). The hinge layout's own axes with the base locked give 3.3 to 5.9 mm, but then bring the arm within 4 to 8
degrees of the pitch axis. So the skin comes from where the pitch axis points, and the moving base is what keeps the arm 26 degrees clear of it. `check_all.py`.
C12: A second method (2 mm lattice, distance transform, same room fields, 42 directions) gives 2.8 mm of skin at worst, no overlap of the arm with the parts and an 18.0 mm rib dent. `check_fit.py`.
C13: The ribs must come in 18.6 mm, where roll's turning wheels pass at the inner end of the pitch axis. `fit.py`, `check_fit.py`, `check_all.py`.
C14: The hinge's 40 mm tube touches none of the parts that ride round it, and its line crosses the pitch wheel's plane 10.7 mm along, between skin and ribs, so a straight 54 mm run from there to the pitch wheel is clear of the parts. The
turning wheels at that crossing, the ropes' twist over 64 degrees of hinge, roll's whole path and the hinge's bearings are NOT designed. `check_hinge.py`.
## Its costs

C15: It needs a third motor. Over 400 strokes of 80 to 175 degrees between any of the 799 required directions the hinge asks for up to 24 N m, 206 deg/s and 39 W: more torque and power than the other two axes, less speed (roll 18 N m and
236 deg/s, pitch 11 and 389). The harness puts both axes
through the shoulder's centre; the referee's run with their real places and more strokes gives 24 to 25 N m on the hinge, 18 to 19 on roll and 12 to 14 on pitch, against 15 and 17 for the fixed layout. `gimbal_loads.py`.
C16: Three AKE80-8 motors carry strokes of 80 degrees and more within rated torque and speed (at most 91 % on roll in this sample, 96 % in the referee's; the hinge 65 and 76 %) with ropes at 2:1, 2:1 and 3.3:1, on assumed rope path
efficiencies of 0.80 to 0.92 and without rotor inertia. In 40 to 80 degree strokes at the same peak speed roll reaches 116 % of rated and under half of its peak rating; today's joint does the same (117 %). `drive_check.py`.
C17: No place was found on the moving part for motors that can carry the loads. One AKE80-8 needs the ribs in by 46 mm (best of four seeds), and two did not go in without 75 mm or an overlap. The 69 mm AKE60-8 goes in with 25 mm (one) or 40 mm
(two, the referee's seed), but its 5 N m rating is under what either axis asks at 2:1. A long thin drive laid like a muscle, its size an estimate, needs 34 mm or more. All of this is without room for a side fall:
with 45 mm of travel the referee gets 39 mm for one AKE60-8 and 55 for one AKE80-8. These are the best a random search found, not floors. `motors.py ... 80`, `muscles.py`.
C18: The three AKE80-8 and the hinge's rope wheel fit inside one side of an otherwise EMPTY rib cage, within 0.4 mm; five of eight seeds find it, on a rib and spine map that now covers 330 mm under the shoulder. What else has to live there
and the ropes from motor to hinge are not in the test. `cage_motors.py BBB 1` to `8`, `build_cage.py`.
C19: A side fall is worse than with a fixed joint: 45 mm of travel needs the ribs in by 59 mm against 37 (memo 166b's slimmer fixed layout: 31). No stop is designed for either. `check_fit.py`.
C20: With the hinge locked in neutral the arm still reaches every required direction up to 94 degrees of raise within the wheels' travel, and about nine tenths of all of them (89 % thinned, 92 % on all 799 by the referee), but in the worst of
these the arm comes within 4 degrees of the pitch axis, where it cannot be steered quickly. `check_fit.py`, `hinge_locked`.
C21: If her joint really sits 25 mm further in (C2), a hinge layout searched again for that stays nearer to a human than the fixed one: 22 to 26, 43 to 48 and 34 to 41 mm against 58, 67 to 70 and 113 (12 people, three seeds each, two of them the
referee's). It pays in skin: 8 to 13 mm like for like against about 7, and it loses 0.5 % of directions in two seeds. `fit.py ... 1 1.5 25`, `check_all.py`.
## The ball and socket

C22: A cable-driven ball and socket does not come near passing when its socket rides on the same hinge: at 2000 N of rope it holds 23 to 85 % of poses over six runs, against 25 to 83 % over the same six with a fixed socket. The kill line was 95 %.
It needs dg-016's code beside it. `ball_moving.py`.
