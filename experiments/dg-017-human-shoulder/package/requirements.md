# dg-017: what a human shoulder does, and what a machine must copy

## Joe's picture of it, checked

Sources are in `data/human_shoulder.yaml`.

| Joe's picture | Holds? | What the sources say |
|---|---|---|
| A ball in a very shallow socket, for wide range | Yes | Ball radius 24 mm; the socket is 39 x 29 mm and 2 to 5 mm deep with its rim. |
| The main muscles sit on the back over the shoulder blade and pull the socket around | Half | The muscles on the blade (the cuff) run from the blade to the ball: they turn the ball and squeeze it into the socket. Other muscles, from the spine and ribs to the blade (trapezius, serratus, rhomboids), move the socket. |
| The socket rolls on the ball, so the joint's centre moves | True, but small | The ball slides 2.5 to 6 mm. The shoulder's centre travels 65 to 100 mm, and nearly all of that is the blade and collarbone moving. |
| The shoulder sits on a hinge on the collarbone | Yes | The collarbone is the arm's only bony link to the trunk. |
| The deltoid and other groups move it around | Half | The deltoid mostly lifts the arm on the blade. |
| Hold it in neutral for something heavy | Works for a machine; people don't | Load changes a person's blade by 2 to 4 degrees. For her it costs 20 N m of holding and no power if a brake holds it. |

## What to copy, ranked by the motion each part buys

The rank is by the 12-person path. On the one recorded man the two-hinge collarbone wins (1 / 7 / 7 against 13 / 15 / 14), so ranks 1 and 2 are close; the blade hinge does it with one drive instead of two.

Millimetres off a human's shoulder centre, 12-person path, reaching / to the side / overhead, best angle in every pose (`paths.py`, `hinge.py`).

| Part | Off a human with it | Drives it adds | Rank |
|---|---|---|---|
| Nothing: today's fixed joint | 46 / 74 / 101 | 0 | - |
| The blade's travel over the ribs, as one hinge behind them | 9 / 16 / 6 | 1 | 1 |
| The collarbone on two hinges | 23 / 26 / 36 | 2 | 2 |
| The collarbone on one tilted hinge | 23 / 31 / 36 | 1 | 3 |
| Pitch and roll axes set off from the centre (memo 166) | 36 / 53 / 77 | 0 | 4 |
| The socket sliding on the ball | under 6 mm in all | 1 or more | not worth copying |

A second use of the blade: turning the arm's base with it narrows the cone the arm must swing through from 96 to 82 degrees either side (`cone.py`). That lets the pitch axis point where its wheel fits. The collarbone does not (94).

## Requirements for her

1. Carry the shoulder's centre 65 to 100 mm up, in and back as the arm rises, by a rule that depends only on where the arm points.
2. Turn the arm's base with it, about 60 degrees at 150 degrees of raise.
3. Do it at 222 deg/s of arm speed empty and 180 with 1 kg; the torque, speed and power are C3 (at the breastbone) and C15 (behind the ribs).
4. Hold still at 20 N m without power, for heavy work.
5. Leave the ball joint itself plain: no rolling or sliding socket.
6. Survive a side fall by a part made for it. A human's collarbone is not one: a fall on the shoulder is the usual way it breaks.
