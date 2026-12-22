# dg-013-spine-construction: Athena review 3 (commit 25104b27)

## Bottom line

- The arithmetic reproduces exactly. Three conclusions do not survive.
- **C20 is false.** The head-nod bar is max(sealed, unsealed) walking p95 <= 1.0 deg. Round 3's worst is 5.33 deg (unsealed), not 1.78. Every pick's worst is 2.63 to 3.77 deg. Moving the cables in improves the governing nod; it does not worsen it. The claim reports only the sealed column.
- **C8 and C9 are false again, for a new reason.** `spacing.py` (and `round2.py`) force `layouts.zigzag_cap` (1.0 mm, [design], added to reduce flare kinks) on every join. It is not a ticket bar, and `claims.md` never mentions it. Remove it, keep the package's own functions, and: `bush50r` (round ear, 1.0 mm wall) passes at **10 mm** (reach 9.99, canal 1.01, cable factor 4.04, skin 16.4); `bush55r` (round ear, 1.5 mm wall) passes at **11 mm** (10.91, 1.04, 4.17). The claims say 11 and 12. These layouts are much worse on flares (12 and 11 short) and pads (3 and 2 overlaps). On the approved scorer nothing passes either way.
- **C27's "12 mm for what does not fit in 10" is false** (bush55r passes at 11; C8 itself puts bush55 at 11).

## What I ran

All in a copy inside the scratch directory, removed afterwards (probe scripts included).

- `search, layouts, mouths, final, loadpath, ears, extras, round2, spacing, frontier`, cache deleted first: all ten JSON files match the committed ones (0 differences over 1e-3). `tests/`: 149 passed.
- Join without the cap: `floor_spacing`, `search.solve_group`, `layouts.RHO_GRID`, exact `reach`, `canal_gap`, `colsolve.solve`, `mouths.one`, `conlib.skin`.

| kind, allowance | cap 1.0: admissible / best factor | no cap: admissible / best factor | reach / canal, mm |
|---|---|---|---|
| bush50r, 10 | 0 / - | 7 / **4.04** | 9.99 / 1.01 |
| bush55, 10 (trimmed) | 6 / 3.80 | 8 / 3.97 | 9.96 / 1.03 |
| print55, 10 | 0 / - | 5 / 3.48 | 9.98 / 1.03 |
| print55, 11 | 0 / - | 9 / 3.97 | 10.84 / 1.03 |
| bush55r, 11 | 0 / - | 8 / **4.17** | 10.91 / 1.04 |

- Preload (front 1200 to 1400 N, side 200 or 300 N) moves the cable factor by under 0.01. The 3.97 rows are not rescued by preload.
- Bare cable across the discs, which `skin()` and `reach()` do not measure (ticket problem 3 names the cable): on all five picks the liner surface stays within 10.01 mm of bone at rest, and the least skin gap over all poses is 20.9 mm or more. Round 3: 15.2 mm reach, 14.7 mm skin. C5's conclusion extends to the cables.
- Exact four-M3 search on `sturdy_12`: 11 faces short, the same ones C24 lists.
- Back pair spacing on round 3's levers: 9 mm 8 pads overlap, 11 mm 6 (0.09 mm), 13 mm 0.
- `loadpath.one` on the five picks with their real back spacing: worst 39.3 to 42.9 N m (factored 58.9 to 64.3), at L1, with net mouth force up to 821 N.

## Not in any claim, and a decision would rest on it

- **Front cable tension.** Peak front-group tension goes from 2339 N (round 3) to 3333 to 3691 N on the picks (+43 to +58 %). Peak pivot load goes from 3695 to 3753 to 3890 N. L4/5 standing squeeze drops from 2941 to 2807 to 2853 N. This reaches terminals, anchors, the drive, the mouths and record 0056 D4's preload. The bench's 4040 N A3 load still covers the new peak.
- **Twist.** Record 0049's twist row (16.9 N m) is in no load check; `colsolve` solves forward/back and side only.

## Ticket items the claims do not deliver

Not verdicts on claims.

- Disproven output: smallest allowance level by level with Harmonia litres. Only column-wide numbers; C13 and C14 give one layout's reach per vertebra, which is not a per-level minimum.
- Approved approach A4 (free front-to-back ratio per level) was not run: every join uses one ratio for the column. The ticket names "a different front-to-back ratio" and different upper and lower layouts.
- "More, thinner cables" and "thinner cable" are untested with real walls (C10 says so).
- Problem 4 (stiffness trade per level): per-level values are in the data; claims give only the worst level.
- Problem 6: mouth creep (94 %) is in no claim. Problem 7: side-cable angle and bearing load not given (C25 says so).
- Frozen: every moved-in layout changes accepted record 0056 D2. C26 says so. `frozen.md` says a crossing candidate is excluded, not traded, so these are options only if Joe supersedes D2.

## Checks that would settle the open points

1. Rerun `spacing.py` with the cap as a searched variable (none included), and report flares and pads beside each pass.
2. Run A4 per level on `bush55` at 10 mm and `print55` at 11 mm; both are within 1 % of the cable bar.
3. Recompute the load-path mouth forces on the posed geometry of each hold, with the pivot shear couple.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun: canal -1.17 mm, cable factor 4.63, pivot load 3695 N. |
| C2 | upheld | Rerun: 18.5 mm; the 0.6 mm gap to 17.9 is stated as unexplained. |
| C3 | upheld | Rerun: 5 flares, 8 of 9 pads, 2.09 mm. |
| C4 | upheld | 33.55 / 48.8 mm, shares 1.14 / 1.39 / 1.29, L2 18.5 (0.58), T9 13.4 (0.44, share of width) reproduce. |
| C5 | upheld | 11.3, 5.4, 11.8 mm reproduce; bare disc spans, unmeasured by the package, are 14.7 mm or more from the skin. |
| C6 | upheld | 0.031, 0.136, 0.273 L reproduce. |
| C7 | upheld | 17.0 mm reproduces. |
| C8 | refuted | Without the undisclosed zigzag cap, `bush50r` passes at 10 mm (claim: 11; factor 4.04) and `bush55r` at 11 mm (claim: 12; factor 4.17). "Every admissible ratio" is admissible only under the cap. |
| C9 | refuted | "Neither bushed ear has any admissible layout at 10 mm" (round) is false: bush50r has 7. "Printed boss has none at 10 or 11" is false: 5 and 9. The 3.80 becomes 3.97 without the cap. |
| C10 | upheld | 0.44 / 3.96 and 0.52 / 4.34 reproduce; stated as inconclusive. |
| C11 | upheld | 9.90, 1.13, 4.035, 15.7, 0.57, 0.72 reproduce. 0.9 % cable margin on a fetch-summary breaking load; 3 flares short. |
| C12 | upheld | 9.95, 1.00, 4.07, 15.9, 0.64, 0.75 reproduce; zero canal margin from the ear face. |
| C13 | weakened | The pick's numbers reproduce. "Per vertebra it needs 11.0 to 12.0 mm" is not a need: the same ear passes at 11 mm (10.91, factor 4.17) with more flares short. |
| C14 | weakened | The pick's numbers reproduce. "Needs 11.1 to 12.0 mm" is this layout's reach; without the cap the printed boss at 11 mm has 9 admissible ratios and factor 3.97, 0.8 % under the bar. |
| C15 | weakened | Numbers reproduce, but all three round2 rows overlap the stop pads at 8 of 9 levels (9 mm back pair), so the stiffness bought is on layouts that fail problem 5; not said. |
| C16 | upheld | All five picks 3 flares short; round 3 5. |
| C17 | upheld | 4.7, 13.7, 13.1, 15.3, 13.0 mm reproduce; stated as an overestimate. |
| C18 | upheld | All picks 0 overlaps; on round 3's levers 13 mm spacing alone clears all 8 (11 mm leaves 6 at 0.09 mm). |
| C19 | upheld | 8.9 mm / 166 MPa; with 2 mm spare 6.3 mm, two back arms at 392 MPa. Reproduces. |
| C20 | refuted | Round 3's governing walking nod is 5.33 deg unsealed, not 1.78; picks' worst are 3.31, 3.18, 2.74, 2.74, 3.77. All improve. Only the sealed case worsens. |
| C21 | weakened | 39.2 / 58.8 reproduce, but the mouth-force term uses rest geometry against bent-pose hold tensions (not stated) and omits the shear couple with net mouth force up to 726 N, so "at most" is not a bound. |
| C22 | upheld | Friction 16.7 to 22.0 N m; stops 17.0 against 16.7 at L5. |
| C23 | upheld | 50 (cited), 19, 27 N m against 39.2 / 58.8. The 50 covering the unfactored sum is subject to C21's missing terms. |
| C24 | upheld | 12 greedy reproduces; my exact search on this pick gives 11, the listed faces. |
| C25 | upheld | 19.4, 39.6, 31.6 mm, 1.33, 4.9 reproduce; a scaling only, as stated. |
| C26 | upheld | Levers match 0056 D2 and the picks; phase A has no cables. Omits that front tension and preload change too. |
| C27 | refuted | "Smallest allowance 12 mm" for constructions not fitting in 10 is false (bush55r 11; C8 gives bush55 11); a third construction (bush50r, round) also meets the ticket's words at 10; "head nod open" rests partly on C20. "Nothing passes the fuller scorer" does hold. |
