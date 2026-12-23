# Response to review 1

Every finding is accepted. The review was right on the four refuted claims, and its finding 3 was a real error in my geometry.

| finding | what changed |
|---|---|
| 1. C1 to C3 on an undeclared floor | Restated on the declared midline-strip floor. `slots.json` regenerated (the "floor perineum" entries were made before the strip went from 25 to 30 mm). A check of whether two motors fit at once was added: two plated AKE90-8 never do. |
| 2. Shaft map left out the best forms | In-line motor and 40/50 and 35/45 mm arcs added, then a fine search round the best places. |
| 3. Screw overlaps its own wheel by about 19 mm | Screw redrawn clear of shaft, wheel and bearings, and every layout checked for it (`cases.self_gap`). The +2.06 mm layout does not survive this: the best forward-back figure is now -1.7 mm (yours was -1.1 with a simpler shift). |
| 4. Only a 4 mm lead | Rows for 2.5 and 2 mm added. Your 0.991 reproduces. Life is given as the rating such a screw would need, because no 2 mm screw in the project's sources has one. |
| 5. C18 is a search step | Fine search added: +0.85 mm, the same as yours. |
| 6. Against the ticket | C24 lists the smallest changes in order. C22 says plainly that the hip transmission and the rest of the thigh's row are not drawn and that `fitlib.check()` was never run. |
| 7. Smaller points | C7 limited to the forward-back stage and to about 2 mm. |

New since round 1: C23 (both spine drives together, shafts free), C24 (smallest changes), joint rooms of 56 and 62 mm, because the hip thread
now finds that the joint's own bearings need more than 53.3 mm under today's rules.

Not done: a drawn hip joint and its linkage, and a retest of the thigh's row. Both are stated as open, not as fitting.
