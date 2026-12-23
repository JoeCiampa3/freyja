# dg-015 resume note

Where the run stands, for whoever picks it up (written at the usage pause, during P3).

## Done

- P1 and P2: `proposal.md` (J1 answered by Daedalus), `ledger.md`, `ideas.md`, `package/claims.md` (C1 to C22), scripts and data in `package/`.
- Referee round 1: `reviews/review-1.md`. 11 upheld, 7 weakened, 4 refuted. No response written yet.

## What round 1 found, and what I accept

1. C1, C2, C3 quote the "floor plane" keys of `data/slots.json` while `claims.md` declares the midline-strip floor ("perineum"). Under the
   declared floor one AKE90-8 with its plate fits across the body on the midline (67 places, +4.8 mm). Accepted. The committed
   "floor perineum" entries were stale (made before the strip went from 25 to 30 mm).
2. C14: `shaftmap.py` left out the in-line motor and the small arcs. The referee finds the forward-back screw at +2.06 mm with the shaft at
   (-50, 0, -76), arc 40 mm, motor in line; the side screw at about -3 mm at (-10, 0, -42). Accepted, to be rerun.
3. Every tangent-screw layout has the screw box (40 x 40) centred 4 mm outside the band's line, so it overlaps its own arc and the shaft
   wheel by about 19 mm. A real error in `cases.fe_band` and `cases.side_band`. With the screw moved along the shaft clear of the wheel the
   referee's best forward-back figure is -1.1 mm.
4. Only a 4 mm screw lead was tried. On a 2 mm lead two RO60 lite in line pass loads (0.991 at 43.2 V); screw life on a 2 mm lead has no
   sourced rating.
5. C18: the -0.3 mm of the flexion motor in the thigh is the 4 mm search step; a fine search gives +0.85 mm.
6. Against the ticket: no "smallest change" list, no hip transmission drawn, only the flexion motor placed of the thigh row,
   `fitlib.check()` never called.

## Next steps, in order

1. `package/scripts/roomfield.py` is edited (uncommitted results): more floor variants on the declared floor, a two-at-once check, pictures on
   the declared floor. Rerun it (about 15 minutes) to regenerate `data/slots.json` and `figures/slots-pelvis-*.png`.
2. `cases.py`: give the screw box a real place (radially outside its arc and the wheel, or beside the wheel along the shaft), add a check of
   the gap between the screw, motor and belt and the shaft set, and state the moment the offset puts on the nut. Then `refine.py` and
   `shaftmap.py` with the in-line motor, arcs of 30 to 50 mm and a fine search round the best shaft place.
3. `spineloads.py`: rows for 2.0 and 2.5 mm leads with no belt for the in-line form; life with the rating tagged `unsourced`.
4. `refine.thigh()`: a fine step round its best point.
5. Rewrite `claims.md` (restate C1 to C3, C11 to C15, C18, C20 to C22; add the "smallest change" list in the order Joe would mind least),
   write `responses/response-1.md`, commit, `python tools/fy agents package dg-015-hips-spine-base --round 2`, referee on Sonnet.
6. P4: `report.md`, `docs/memos/memo151-*.md`, the one page at the project's review shelf, project memory, final reply.

## Coordinator's additions (2026-12-23)

- Score the whole path from each motor to its joint as part of fit (scorer line 4 in `proposal.md`).
- Joe wants to keep the option of a bend motor in the chest at the top of the spine: do not write it off.
- Show how the result changes with the size of the room kept free at each hip joint (the hip thread, memo 153, will send a size).
- The outside shape stays frozen (a wider waist would be for looks only).

## Budget

P1 45 of 45 min. P2 and P3 began together at about 16:46 UTC with 240 minutes; the referee's first round took 76 of them. Paused for the
usage limit at about 19:35 UTC with about 70 minutes left and two referee rounds unused.
