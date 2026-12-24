# dg-015-hips-spine-base: ledger

Daedalus's attempt log. Athena never reads it.

| # | Attempt | Result | Kept |
|---|---|---|---|
| 1 | Two Opus helpers extract hip, thigh and spine drive facts (read only) | `helper-notes/*.md`; memo 148's numbers confirmed from stored runs, four corrections | yes |
| 2 | `fitlib.py`: parts, links, column poses, picture | used for parts, pictures and pair gaps; its own `check()` was never run on a full concept (the room field replaced it) | partly |
| 3 | Probe 1 and 2 (scratch, Nelder-Mead): one AKE90-8 stack alone in pelvis and belly | -1.5 (can and plate), -1.9 (25 mm drum), -6.3 (memo 143 stack) at a 45 mm joint room; -5.7, -10.1 at 53.3; no floor rule | superseded by the slot scan |
| 4 | `hiploads.py`: stride demand remapped to turn, side swing, flexion | ran clean after loading 48 V and scaling the boundary for 43.2 V | yes |
| 5 | Hand design of crank and screw drives for the spine and of a strut pair for the hip | every in-line or folded screw unit is 157 to 230 mm long; none has the length; dropped before scripting | no |
| 6 | `roomfield.py`: one field for every rule that does not depend on other parts; slot scan | first pass had no pelvis floor and let pelvis parts sit in the thighs' volume; second pass adds the hip plane | yes |
| 7 | `cases.py` cable stages with levers | all miss by 19 to 26 mm alone, joint rooms irrelevant | yes |
| 8 | `cases.py` tangent screws, memo 148's wide shaft set | -16.5 / -15.7 alone | superseded |
| 9 | Slim shaft set, in-line motor option, finer search (`refine.py`) | forward-back -1.4 (loads fail) or -12.8 (loads pass); side -13.6 | yes |
| 10 | `shaftmap.py` | 0 of 108 shaft points for any of the four drives | yes |

Mistakes, stated plainly:
- I spent the first hour of P2 on hand estimates of screw units and hip linkages before building the slot scan. The ticket says scripts, not hand
  estimates; the scan showed in ten minutes what the estimates circled.
- The first room field treated the pelvis grid's 40 mm margin below the hip plane as pelvis. Parts fixed to the pelvis could sit where the thigh moves.
  Caught when the slot scan put AKE90-8 cans at z -108. Fixed with the floor rule; the first slot table was discarded.
- The floor's midline strip (30 mm) is my own number. Memo 137's tendon disc crosses the hip plane, so some strip is needed; its width is not sourced.
- `fitlib.check()` (pair gaps over hip poses) was written and not used for a verdict. Gaps inside one drive are not checked anywhere.
- The pair search in `cases.py` joins only the best 40 layouts of each drive, so "both together" (-22.4) is a weak number; the bound that matters is
  the side drive alone.

## After referee round 1

- 11: screw boxes redrawn clear of their own shaft set. My first drawings overlapped the wheel by about 19 mm and I had noted "gaps inside a drive not checked" without looking. Best forward-back went from -1.4 (wrong) to -1.7, side to -3.2, both at moved shafts.
- 12: slot scan rerun on the floor rule the claims state. Quoting the other rule's numbers was my mistake.
- 13: both drives joined with the shafts free (`pairs.py`). I had been reporting each drive alone at places that nearly coincide.
- 14: a first draft of C21 said smaller joint rooms close neither drive. My own fine search says 35 mm closes the forward-back one. Corrected before the package went out.

## After referee round 2

- 15: hip motor drawn as can, plate and drum: +0.93 in the pelvis at 53.3 mm, none at 55 and up; +10.35 in the thigh. Not refereed.
- 16: spine drives alone by a climb over every parameter: -3.8 and -5.3 on the sourced screw. Not refereed.
- 17: both together by a climb: -14.6 to -16.3; the referee's own search reached -13.2. Not refereed.
