# dg-017-human-shoulder: claims (round 1)

How to run: `python <script>.py <args>` in `package/scripts/`, from the repository's `requirements.txt`. Inputs: `package/data/`, `package/vendor/` (code and data copied from memos 164 and 166), and three
tracked repository files, `data/shoulder/room.json`, `data/shoulder/axis_search.json`, `sim/models/freyja.xml`. `build_room.py`, `extract_recordings.py`, `render_body.py` and `ball_moving.py` need more (named in each) and
their outputs are in `package/data/` and `package/figures/`. Times on one CPU: fits 60 to 150 s each, hinge 60 s, checks 60 to 110 s, motor searches 30 to 110 s, the rest seconds.

Frame: thorax, right side, x forward, y left, z up, mm, from the shoulder centre. `skin out` = how far a part stands past the room under the skin (5 mm shell included). `rib dent` = how far the ribs must come in, 2 mm gap included.
`Off a human` = distance of the arm's top end from where a human's goes: first number the 12-person average path, second one recorded man. The chosen layout is `data/fit/hinge-free-10-0-40x52x26-2.json`.

## The human numbers

C1: In 18 recordings of one man (raising forward, sideways, shrugging; empty and 2 kg) the distance from the breastbone joint to the shoulder's centre stays between 153 and 164 mm: the centre rides on a sphere. `joint_centre.py`.
C2: Freyja's shoulder joint is 192.5 mm from her midline. The body mesh's own rig puts it at 158.9 mm, and women's measured shoulder width scaled to her height puts it near 174 mm (17 mm of it is one man's joint-to-edge
distance, an assumption). So it probably sits 19 to 34 mm too far out. `joint_centre.py`.
C3: Moving a collarbone and the joint on it the way a human does takes at most 26 N m and 64 deg/s empty (222 deg/s arm), 31 N m and 52 deg/s with 1 kg (180 deg/s arm), at most 15 and 17 W, with 1 kg of parts riding on it. Held in
neutral with 1 kg in the hand, it must hold 20 N m and needs no power. `girdle_loads.py`, `worst`.
C4: `data/human_shoulder.yaml` tags every outside number with how it was read; those marked `fetch-summary` were not checked in the paper itself.

## What a human-like shoulder needs

C5: A collarbone turning on two hinges at the breastbone brings the shoulder's centre to 23, 26 and 36 mm (12 people) and 1, 7 and 7 mm (one man) off a human's, reaching, out to the side and overhead, against 46, 74, 101 and 25, 44, 59
today. One tilted hinge there gives 23, 31, 36 and 11, 16, 11. Best angle in every pose. `paths.py`.
C6: One hinge behind the ribs does better on the 12-person path: axis (0.73, 0.68, -0.08), passing 84 mm from the shoulder's centre through the point (-58, 61, -2), gives 9, 16 and 6 mm (12 people) and 13, 15 and 14 mm (one man) with
the best angle in every pose. The search was free to put the hinge anywhere within 110 mm; two of three seeds end there. `hinge.py 110`.
C7: Driven by one fixed rule of arm height and direction (three fitted numbers, fitted on the same two paths it is scored on), the same hinge gives 14, 28 and 17 mm, and 22, 20 and 40 mm. `rhythm.py`.
C8: Turning the arm's base as the recorded man's shoulder blade turns narrows the cone the arm must swing through from 96 to 82 degrees either side; a two-hinge collarbone only to 94. The required set includes the arm behind the body, where
neither source has data and the base is left still. `cone.py`.

## The layout

C9: On that hinge, with rhythm.py's rule, memo 166's own pitch and roll parts fit with the skin out 2.3 mm at worst and 2.2 with the arm hanging, no arm direction lost of the 72 tested, 36 degrees or more between arm and pitch axis, and
the arm's top end 10, 29 and 16 mm (12 people) and 25, 19 and 42 mm (one man) off a human's. The same search with a fixed base and today's pitch axis gives 8.2 mm of skin, 26 degrees, and 33, 47, 80 and 17, 22, 40 mm.
Both use memo 166's
full-length 48 mm wheels; memo 166b's stepped ones bring the fixed base to 6.3 mm and were not tried on the hinge. `fit.py hinge free 10 0 40x52x26 2`, `fit.py fixed u1 25 0 none 1`.
C10: Three seeds of the hinge layout give 2.3 to 4.6 mm of skin at worst and a 12 to 19 mm rib dent. `data/fit/hinge-free-10-*`.
C11: The gain in skin comes from the moving base, not from a freer pitch axis: with a fixed base, a free axis and no charge for motion the best found is 8.3 mm. `fit.py fixed free 25 0 none 1 0`.
C12: A second method (2 mm lattice, distance transform) gives 2.8 mm of skin at worst, no overlap of the arm with the parts and an 18.4 mm rib dent. `check_fit.py`.
C13: The ribs must come in 18.5 mm where the pitch wheel sits. `fit.py`, `check_fit.py`.
C14: The hinge's 40 mm tube touches none of the parts that ride round it, and its line crosses the pitch wheel's plane 4.7 mm along, between skin and ribs, so pitch's ropes can come out of a hollow hinge and go straight to the wheel over
one pair of turning wheels. Roll's ropes need more, and are not drawn. `check_hinge.py`.

## Its costs

C15: It needs a third motor: the hinge asks for up to 24 N m, 205 deg/s and 40 W, as much as roll. Pitch and roll ask for as much as they do on today's fixed joint (hold with 1 kg 8.7 and 12.1 N m today). `gimbal_loads.py`.
C16: Three AKE80-8 motors carry it within their rated torque and speed (at most 83 % and 86 %) with ropes at 2:1, 2:1 and 3.3:1, on assumed rope path efficiencies of 0.84 to 0.92. `drive_check.py`.
C17: No motor found a place on the moving part: a 69 mm flat one needs the ribs in by 48 mm (three seeds), a long thin drive laid like a muscle 42 mm or more. The thin drive's size is an estimate. `motors.py`, `muscles.py`.
C18: The three AKE80-8 and the hinge's rope wheel fit inside one side of an otherwise EMPTY rib cage, within 0.4 mm; two of four seeds find it. What else has to live there is not in the test. `cage_motors.py BBB 2`.
C19: A side fall is worse than with a fixed joint: 45 mm of travel needs the ribs in by 57 mm against 38 (memo 166b's
slimmer fixed layout: 31). No stop is designed for either. `check_fit.py`.
C20: With the hinge locked in neutral the arm still reaches every required direction up to 89 degrees of raise within the wheels' travel, and 87 % of all of them,
but in the worst of these the arm comes within 3 degrees of the pitch axis, where it cannot be steered quickly. `check_fit.py`, `hinge_locked`.
C21: If her joint really sits 25 mm further in (C2), the hinge layout is still nearer to a human than the fixed one: 13, 37, 19 mm against 58, 67, 113 (12 people), and its skin goes to 7.7 mm. `fit.py ... 1 1.5 25`.

## The ball and socket

C22: A cable-driven ball and socket does not improve when its socket rides on the same hinge: the best of six cable layouts per carrier holds 81 % of poses at 2000 N of rope, against 83 % fixed. `ball_moving.py`.
