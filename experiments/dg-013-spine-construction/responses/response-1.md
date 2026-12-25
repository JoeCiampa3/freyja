# dg-013: response to review 1

Review 1: 11 upheld, 6 weakened, 8 refuted. Accepted in full on the main point. The first lead layout does not exist as a part: kinds `ear40` and `ear40u` put an 8 mm bush in an ear of 4.0 mm radius, which is no wall. That was my error in `conlib.KINDS`, not a modelling choice, and every claim that rested on it is withdrawn.

What changed in the package (commit after this file):

- `scripts/round2.py` and `data/round2.json`: the search rerun with real walls (`bush55` 1.5 mm, `bush50` 1.0 mm, `liner40` bushless with 1.0 mm), the back pair's spacing free per level (exact dynamic programme for the floor, review 1 probe 2), the allowance swept 10 to 14 mm, joined, then cable factor, flares on the approved half rule, pads, and the reach measured again with a bell at each mouth (review 1 check 2). Review 1's three settling checks are this script.
- `scripts/frontier.py` and `data/frontier.json`: litres (whole shell per millimetre, and bosses only), skin on the picks with bells, ear arms and screw count on the bushed pick, round 3 with the bell.
- `claims.md` rewritten: 26 claims. The verdict is now Disproven at 10 mm for a bushed boss, with the smallest allowance (11 mm bushed ear, 12 mm printed) and its cost, as the ticket asks.
- `figures/column_views.png` now shows the bushed ear at 11 mm, with bosses over 10 mm in amber.

| review 1 | verdict | response | now |
|---|---|---|---|
| C1 | upheld | none | C1 |
| C2 | weakened | accepted: the sampling explanation is withdrawn, the 0.6 mm gap is stated as unexplained | C2 |
| C3 | upheld | none | C3 |
| C4 | weakened | accepted: reworded (levers do shrink bottom to top; the worst reach is at L2) | C4 |
| C5 | upheld | limit added | C5 |
| C6 | weakened | accepted: called solid boss volume; the whole-shell cost per millimetre added beside it | C6 |
| C7 | upheld | none | C7 |
| C8 | refuted | accepted: withdrawn. Per-level spacing is in round2.py; the floor for the printed boss is 8.8 mm, and what fails at 10 and 11 mm is the joined layout | C9, C10 |
| C9 | refuted | accepted: withdrawn with the wall-less ear | C8, C9 |
| C10 | refuted | accepted: withdrawn | C9 |
| C11 | weakened | accepted: kept as an indication only, said so | C11 |
| C12 | refuted | accepted: withdrawn. With a 1.5 mm wall the bushed ear passes at 11 mm, not 10 | C8, C12 |
| C13 | upheld | superseded by the round 2 layouts (factor 4.09 at 11 mm) | C12 |
| C14 | upheld | restated for the round 2 pick | C12 |
| C15 | upheld | restated for the bushed ear | C15 |
| C16 | refuted | accepted: the sum rule is withdrawn as a pass criterion; flares fail on the approved rule on every layout | C16 |
| C17 | refuted | accepted: with a real ear the pad overlap is round 3's 2.09 mm | C18 |
| C18 | weakened | accepted: "upper bound" dropped, the omitted terms listed | C20 |
| C19 | upheld | restated on round 3's rows | C21 |
| C20 | upheld | restated on round 3's row | C22 |
| C21 | weakened | accepted: called a lower bound, review 1's count cited | C23 |
| C22 | refuted | partly accepted: the 6 mm floor is the strap from the seat to the ear ring, and the ring (radius 5.5 mm) is in the reach measure; the claim now says that and no longer says the ears are makeable | C19 |
| C23 | upheld | rerun on the bushed pick | C19 |
| C24 | upheld | restated for the bushed pick; side angle and bearing load said to be not done | C24 |
| C25 | refuted | accepted: verdict changed to Disproven with the smallest allowance | C26 |

Ticket items review 1 found uncovered: the L4/5 bench is now C25; the Disproven output is C8, C6, C12 and C26; problem 7's side-cable angle and bearing load are not done and C24 says so.

Not accepted: none. One point of reading: review 1's probe 1 subtracts the whole ear radius from the canal distance and still asks for 1.0 mm. This package keeps round 3's rule (1.0 mm of material between the bush's 8 mm and the canal; the ear's wall is that material), stated in C8.
