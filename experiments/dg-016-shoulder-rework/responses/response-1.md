# Response to review 1

Review 1: 8 upheld, 14 weakened, 3 refuted. Every finding is accepted; none is contested. The negative result stands and the claims are
rewritten as round 2 (`package/claims.md`), with the same ids and six new claims (C26 to C31).

## Refuted

- **C20 (the roll motor overlapped its left-side mirror by 10.5 to 15.5 mm).** Accepted; my mistake: the inside-ribs search had no midline
  constraint. `layout.py` now keeps every motor with its mounts 2 mm on her own side of the midline plane (`MIDLINE_GAP`) and searches the
  two motors as a pair. One pair is found: pitch 160.5 mm from the joint (+0.1 mm), roll 142.0 mm (+0.3 mm); the mirror clears them by 16.6
  and 74.0 mm. The round 1 places (123.7 and 183.6 mm) are withdrawn.
- **C21 (the "paths" were a centre-to-centre line and a span ending at C16's infeasible idler; cables lengthen about 30 mm in rotation
  falls).** Accepted. The spans are now called lines of sight, `paths_worked_out` is false in the data, the roll line is reported as 2.2 mm
  into the arm's sweep, and the end-to-end change in the axial fall and the rotation falls is computed (C21). The claim no longer says the
  cables only go slack.
- **C23 (the wider-arm line was never computed).** Accepted. `layout.py` now reruns the pocket fit, the pole idler, the screw tube and both
  lines of sight with the arm column at 27 and 32 mm (`wider_upper_arm`), under the stated assumption that the hard column grows by half the
  added diameter. Nothing gets better; the lines of sight get worse.

## Weakened

- **C1.** The ball is not inside the 44.8 mm sphere (6.2 mm out); "the only pocket" was not tested. Reworded to both.
- **C2, C12, C15.** The comparison is now with 60 mm along the member (57 mm along the force): cap 26.3 kN (was 25.0), 74 and 182 kN (was
  70), rider 77.5 mm and 46.7 mm over (was 80.5 and 43.7).
- **C3.** 59.9 degrees is the medial half of the collarbone line only; said so.
- **C4.** Memo 148's 8.2 mm is marked as not checked here.
- **C6.** The conduit-bend reason is removed (memo 86 placed it); two reasons remain.
- **C11, C13.** "0 mm of travel" at today's ribs was an overlap at rest, not a measured travel. Reworded: the motor does not fit, so travel
  is not defined there. A further bug found while fixing this: `layout.py` read a travel of 0.0 as "no contact" in the best-direction search
  (`x or 80.0`) and printed 80 mm at today's ribs; fixed, the row is 0.0. The 15 and 30 mm rows did not change.
- **C17.** "Not diameter" was false: the 58 mm tube has no coaxial room in today's arm. Now "length first and diameter too", with the
  coaxial room at +0, +10 and +20 mm.
- **C19, C22.** "At most 86 %" was false: 86.5 to 88.3 % in the package's own JSON. Corrected. The 2802 W against 287 W comparison is
  marked as not like for like.
- **C24.** The roll shortfall was set by the 2:1 step. Now also run with a stepped idler as large as the motor (ratio 4.37): u 1.121.
- **C25.** Now says it was tested on the pocket only.

## Ticket points the review found missing

- Yaw on the card: C27 (unchanged from the baseline, not reworked, no script).
- The rotation mode of the fall: C28 (13.6 degrees against 15.3, 4 of 24 directions; the baseline too).
- What the motor and the joint take: C29.
- Pursue, park or drop for each candidate: C30.
- The smallest change that would close each miss: C31.
- The +10 and +20 mm line beyond the upper-arm ledger: C23.

## Added since round 1 (not from the review)

- C26: smaller pitch motors and what each costs in payload and speed, asked for by Joe on 2026-12-23 during the run. Reported apart; arm
  specifications are not changed (`smaller_pitch.py`).

## Not done

- The 42 mm question is still tested on the pocket only (C25 says so); a check of the mismatch itself runs in another thread.
- No chest part other than the two motors is placed; whole-body placement is out of this goal's scope.
