# dg-013: response to review 2

Review 2: 17 upheld, 6 weakened, 3 refuted. Accepted in full.

The cause of the two main refutations was a bug in my own selection: `round2.py` solved three back spacings and joined only the one with the largest least lever, before any joined check. `scripts/spacing.py` replaces it for allowances 10 to 12 mm: every feasible back spacing (per-level, uniform 9, 11, 13 mm) is joined on the whole ratio grid, and the pick among layouts passing reach, canal and cable factor is by fewest flares short, then fewest pad overlaps, then stiffness. It reproduces review 2's finding (bush with a 1.0 mm wall at 10 mm: reach 9.90, canal 1.13, factor 4.035, pads 0).

The ear at the canal (review 2's second check): both conventions are now scored as separate kinds, trimmed (canal from the bush) and round (canal from the ear's outer face, suffix `r`), and the claims say which each number uses.

| review 2 | verdict | response | now |
|---|---|---|---|
| C1 to C7 | upheld | C4 reworded (L5/S1 is the exception; per-level reach as a share of the body added, ticket problem 2) | C1 to C7 |
| C8 | refuted | accepted: rewritten on spacing.json with both ear conventions | C8 |
| C9 | weakened | accepted: restated per wall and convention | C9 |
| C10 | upheld | folded into C9 | C9 |
| C11 | weakened | accepted: now says thinner cable was not tested with real walls | C10 |
| C12 | weakened | accepted: the trimmed convention is named; the picks are new | C11 to C14 |
| C13 | weakened | accepted: "the only construction" dropped | C11, C12 |
| C14, C15 | upheld | C14 on the new pick; C15 says which rows it uses | C14, C15 |
| C16, C17 | upheld | restated on the five picks | C16, C17 |
| C18 | refuted | accepted: the overlap is the 9 mm back spacing; every pick has 0 | C18 |
| C19 | upheld | rerun on the sturdy 12 mm pick with the arm reach tied to its allowance | C19 |
| C20 | weakened | accepted: T10 to L5 only, said so | C21 |
| C21 | weakened | accepted: L5 exception stated, 0.22 called a pass bar | C22 |
| C22 to C24 | upheld | exact screw count cited | C23 to C25 |
| C25 | upheld | now says the change crosses accepted record 0056 D2 | C26 |
| C26 | refuted | accepted: the verdict no longer says Disproven for every bushed boss | C27 |

Ticket gaps review 2 listed: per-level smallest allowance is in C13 and C14 (range) and `frontier.json :: picks.*.reach_by_vertebra_mm` (every vertebra); head nod is C20; record 0056 is C26; problem 7's side angle and bearing load remain not done (C25 says so); the cable breaking load's tag is in C11.

Not done, and said in the claims: a ring-stress and bearing check of the 1.0 mm ear (review 2's third check); a joint search of spacing and ratio beyond the four spacings; the load path on the picks.
