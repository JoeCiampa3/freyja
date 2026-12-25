# Athena review 2: dg-014-shoulder-adduction-map, commit 4da5da04

## Result in brief

The package reproduces. No claim is wholly false at the reference settings. The weak point is robustness to the keep-out: C12, C13 and C14 draw
conclusions from "every keep-out tried" or from 120/145 mm only, while the package's own data holds a further keep-out (195 mm, `s0_plus_100`,
quoted in C7) where those conclusions fail or reverse.

## Reruns (scratch copy, envelope cache present under `data/envelope/cache`)

| run | result |
|---|---|
| `contact_map.py` fine and finer, 2 mm, `--map-only` | JSON byte-identical, grids differ by 0.0 mm |
| `contact_map.py --spacing-mm 2` with extras | JSON byte-identical |
| keep-out +25 and +50 | JSON byte-identical |
| `adduction_map.py` | identical; 47.1, 25 rows, 0.786 / 1.372 |
| `treatments.py` | identical apart from timing |
| `pytest tests` | 18 passed |

The default 4 mm run was not rerun.

## Added checks

**Keep-out 195 mm** (`contact_map.py --keepout-offset-mm 100 --map-only`, 2 mm, 5 deg grid, same functions as `adduction_map.py`):

| quantity | 95 (reference) | 195 |
|---|---|---|
| free line at fe 90 | 13.6 | 47.0 |
| B1 edge points past free, of 109 | 92 | 8 |
| B1 largest depth, mm | 17.0 | 5.3 |
| B1 largest shortfall, deg | 9.7 | 0.6 |
| task depths, mm (shoulder, ear, perineal, deodorant) | 25.3 / 12.0 / 16.4 / 9.6 | 10.8 / -12.0 / -9.9 / -12.0 |
| singular end to free zone, deg (adr-0025: 25.98) | 34.7 | 22.9 |

195 mm leaves out most of the upper arm and may well be implausible. The package neither says so nor excludes it; it ran it and quotes it.

**Convergence on all angles**, not only the 47 of the 5 deg grid: spacing 2 to 1 mm at all 93 angles of the 2.5 deg grid moves the free line by
at most 0.44 and the forearm by 0.14; 2.5 deg interpolation against the 1.25 deg grid gives 0.32 (free), 10.3 (forearm, fe 126.25). C3 holds.

**Elbow and rotation over the model's ranges** (elbow to 145, rotation -99.6 to 67.1, reference arm, fe 20 to 100): bent, rotated arms are never
clear at fe 20 to 40 over the scanned -40 to 90, and the limit is -37.8 at fe 50 and -9.9 at fe 90 (elbow 145, rotation 67.1; forearm on thorax),
against 13.6 straight. At rotation 0 the elbow changes nothing at fe 30, 60, 90 up to 135.

**Task poses with a bent elbow.** At "touch the other shoulder", elbow 135 and rotation 60, the forearm is 26.6 mm in (upper arm 22.8); at
elbow 120 it is 18.2. C12's "same as a bent one's" holds at rotation 0, and for the limit, not for depth at a rotated task pose.

**Model contacts.** contype/conaffinity all 1, nexclude 0. First contacts over fe: forearm on thorax, pelvis, head, abdomen; hand on thigh;
upper arm on head only. C17 as restated is right.

## Ticket, judged as written

- G1: not met (C1 says so). G2: the zero pose collides with the hand (23.7 mm); the hard line does not converge at its steps. G3: not met inside
  (-17.5, -15), under by up to 17.6 deg. The ticket's "promising" requires G3.
- The draft record takes option (b), leaving `rom_sweep` driving 96.9 mm into the body. The ticket's second disproof criterion ("lets the arm pass
  through the body in a run the repo already makes") disproves that option as written. C20 says no option clears it without changing `rom_sweep`
  and the check; option (a) does change both and was not run.
- "Costed in the report" (C5, hand left out): no report and no cost in the package. For reference, hand against no hand differs by up to about
  4 deg near fe -5 and by nothing over most of the range.
- Not a claim, but check against the frozen list: D5(a)'s 2.0 deg advisory threshold was chosen after the map existed, and it happens to clear the
  -1.5 dip at fe 17.5. The ticket forbids choosing a contact tolerance by looking at the map. D4 ("10 to 25 mm of give") and the record's gimbal
  paragraph carry no keep-out caveat beyond the one line on the 90 deg value.
- C1 says the paper does not say whether the motion was passive or active. `data/sources.yaml` records `active_or_passive: passive` on the
  Moromizato rows and `sources.md` says "passive". One of the two is wrong; G1 names this field.
- Sources: no paper was opened (I stayed inside the scratch copy). Source values are checked only against the package's own extraction.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | weakened | 137.1 - 90 = 47.1, but G1 is not met as written, the zero is assumed, the paper was not read directly, and "passive/active not stated" contradicts `passive` in sources.yaml and sources.md. |
| C2 | weakened | 45.0, 40.7, 74.0, 68.5 follow from the recorded values; the 135 is a reference value whose table row extracted scrambled and rests on reprints; nothing external could be checked here. |
| C3 | upheld | Reruns identical; my all-angle check gives 0.44 (spacing, 93 angles) and 0.32 (flexion, 185 angles) on the free line; the stated misses are as stated. |
| C4 | upheld | Profile gives 1.47 mm inside at 90 and -0.044 at 95, peak 37.5 at bin 25; code picks the keep-out before any sweep; fragility is disclosed. |
| C5 | upheld | 23.7 mm hand on thigh at station 590 and -2.48 with hand reproduce; the promised cost of leaving the hand out is nowhere in the package. |
| C6 | upheld | 13.6 / 0.02 / -1.5 / 28.1 / 17.2, sign change at 2.5 to 32.5 and switch to forearm-on-head at 147.5 match the rerun map. |
| C7 | upheld | 22.8 / 30.5 / 47.0, forearm 60.4, 10.5 with 5 mm clearance and 19.7 with 10 mm give all match. |
| C8 | upheld | Binding intervals, values and both steps match the rows; the 47.1 extrapolation is now tagged [design] with the contrary anchors stated. |
| C9 | upheld | 52.4 mm reproduces; the shoulder-blade and soft-tissue explanation is uncited. |
| C10 | weakened | The 15-combination numbers reproduce, but the grid stops at elbow 90 and rotation 60; within model ranges the limit at fe 90 falls to -9.9 and at fe 20 to 40 the arm is never clear, so "bending the elbow costs nothing there" does not hold. |
| C11 | upheld | 25 rows, 0.79 and 1.37 reproduce; step-interval error 17.6 and the G3 failure are stated. |
| C12 | weakened | Depths at 95 reproduce, but "needs 20 mm or more at every keep-out tried" is false: 10.8 mm at 195 mm, a keep-out the package ran, where the other three tasks are free. |
| C13 | weakened | 92 / 9.7 / 17.0 / 9 reproduce, but "at every keep-out tried ... 8 to 17 mm" is false: at 195 mm it is 8 points, 0.6 deg, 5.3 mm. |
| C14 | weakened | 72.8 mm and 34.7 reproduce, but at 195 mm the free zone is 22.9 deg from the singular end, inside the required set's 25.98, reversing the conclusion. |
| C15 | upheld | Margin 0.0 and a box ending at 0 excluding free poses up to 28.1 follow from the map. |
| C16 | upheld | 46.6 deg at fe 0, 96.9 mm (with or without hand), box past free everywhere and past hard at 60.2 percent; `rom_sweep.py` confirmed. |
| C17 | upheld | Parent filter confirmed, no upper-arm/thorax contact; my scan shows upper arm contacting only the head; -11.3 to 48.5 and 45.5 reproduce. |
| C18 | upheld | Intersected linear cuts are convex and the region is not; -4.1 reproduces, but the data's slope is 0.204, not the 0.21 quoted. |
| C19 | upheld | 0.04 table, 0.66 computed, 0.41 and 1.13 in the sweep reproduce; contacts-off is stated; no cost resolved (my ratio 0.91). |
| C20 | upheld | `rom_sweep` prescribes 0.99 of range and `check.sim.rom_reachable` demands 99 percent of the sheet value, so both readers behave as said; neither was run. |
| C21 | weakened | The figure labels the central grey "hip, belly and thigh in the way", but the forearm meets the thorax from fe -27.5 to -17.5 and 22.5 to 62.5 (the package's own rows); it also does not say the hand is excluded from "nothing touches". |
