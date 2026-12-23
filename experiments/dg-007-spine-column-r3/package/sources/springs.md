# Stock springs for the posterior cartridges: sources, ratings, fatigue and the two-way unit

Written by the spring-room worker for dg-007. Every number here is a key in `package/data/spring_catalogue.json` (the catalogue) or
`package/data/spring_room.json` (the room and the join; script `package/scripts/spring_room.py`). Tags follow the goal conventions.

## Findings first

- **No tag here is primary.** Every maker table came through a summarising web tool (WebFetch), because curl to the maker hosts was refused
  by the proxy (spirol.com, shop.hpceurope.com, misumi-ec.com: HTTP 403). All 164 catalogue rows are `fetch-summary` (`n_rows`). The ISO 10243
  and DIN 2093 tables are reproduced from those maker pages, not from the standards; no recalled standard value is in the catalogue.
- **The midline between the spinous processes has no room.** d_max for a 20 mm long cartridge is 0 to 3.4 mm at every level
  (`levels[*].sites.midline.d_max_for_len.20`). The ticket's "one spring between neighbouring spinous processes" does not fit the fitted bones.
- **At T_full 1200 N a stock spring fits forward/back bend at T9/10, T10/11 and T11/12 only** (`summary_by_t_full.1200.levels_fe_fit`).
  Side bend fits at T10/11, T12/L1, L1/2, L2/3, L3/4 and L4/5 (`levels_lb_fit`). No T_full in 300 to 2000 N gives every level and axis a
  fit (`largest_t_full_all_levels_fit` = null).
- **The lumbar forward/back spring is short of room by 3.9 to 8.4 mm of diameter at 1200 N** (`join[t_full_n=1200, axis=fe].shortfall_mm`:
  L1/2 7.9, L2/3 6.9, L3/4 8.4, L4/5 6.0, L5/S1 3.9; T12/L1 4.8). The cause is stored energy: each lumbar gutter spring must reach 648 to
  798 N over a 6.0 to 11.8 mm stroke (`join[L*, 1200, fe].sites[gutter_pair].force_req_n`, `stroke_mm`), and the stock springs that do
  that within their long-life deflection are 19 to 22 mm across in cartridge form against 11 to 21 mm of room.
- **Fatigue at walking life is not shown.** No maker page read rates any spring at 10^7 cycles (gate `G5_life_at_1e7_shown` = false).

## Sources read (6 fetches, 3 searches)

| # | Source | What was read | Tag |
|---|---|---|---|
| S1 | HPC Europe catalogue "Die spring ISO 10243", Tome 2025, pp. 300 to 307, https://shop.hpceurope.com/pdf/gbPDFauto/R204%2Epdf | Two fetches: red and yellow rows; green and blue rows; hole 10 to 25 mm, free length 25 to 76 mm: part number, hole, rod, free length, rate, deflection at the "Long life" column, max deflection, load at max, price. The page labels its columns "Optimum life", "Long life", "Max working" and "Max deflection"; it gives **no cycle counts**. Prices are listed without a currency (French catalogue). | fetch-summary |
| S2 | SPIROL disc springs catalogue (DIN EN 16983, formerly DIN 2093 tables), https://www.spirol.com/assets/files/SPIROL-Disc-Springs-us.pdf | All rows with De 12.5 to 31.5 mm: De, Di, t, l0, h0, force and deflection at 0.75 h0; fatigue bands; preload rule; stacking rules. No separate part numbers: the order code is built from the maker's format. | fetch-summary |
| S3 | Century Spring, "Select die spring", https://www.centuryspring.com/resources/select-die-spring | Cycle-life guidance as % of free length per class, US colour code (not ISO): light 25 to 35 % high-cycle, 50 % max; medium 20 to 25 %, 37 %; heavy 15 to 20 %, 30 %; extra heavy 15 %, 25 %. No cycle counts. Not used in the join. | fetch-summary |
| S4 | Barnes / Raymond ISO die spring catalogue via directindustry, https://pdf.directindustry.com/pdf/barnes-group/iso-die-springs/89659-634085.html | Only column labels came through (optimum 25 %, long life 30 %, max operating 35 % for one class); load tables and the life matrix plot were not in the text. Maker says "preload springs to prevent shock loading" with no figure. Not used in the join. | fetch-summary |
| S5 | accu-components ISO die spring colour chart, https://accu-components.com/us/p/496-die-spring-color-chart | Only JIS cycle figures came through (light duty 32 / 36 / 40 % of free length for 10^6 / 5x10^5 / 3x10^5 cycles); the ISO part was truncated. Not used. | fetch-summary |

Not reached: Misumi (Joe's usual supplier; its PDF host is refused by the proxy), McMaster-Carr, Lee Spring, Associated Spring Raymond's
own tables, Danly, Schnorr, Mubea, Smalley. Misumi and McMaster stock ISO 10243 die springs and DIN 2093 discs in these sizes
(`unsourced`, recalled); their part numbers must be looked up before ordering. HPC Europe and SPIROL both sell single pieces through
their shops or distributors (`unsourced` for SPIROL single-piece sale).

## What the catalogue holds

- 93 ISO 10243 die springs (S1): 23 green (light), 22 blue (medium), 24 red (heavy), 24 yellow (extra heavy); hole 10, 12.5, 16, 20, 25
  mm; free length 25 to 76 mm. Rates 3.2 to 375 N/mm. `life_defl_mm` is the maker's "Long life" column: green 30 %, blue 25 %, red 20 %,
  yellow 17 % of free length (from the rows, e.g. R205104 5.0 of 25 mm). `od_mm` is the hole size (the spring fits it), `id_mm` the rod.
- 71 disc springs (S2), De 12.5 to 31.5 mm, series A, B, C and non-standard sizes. `rate_n_mm` is the secant F(0.75 h0)/s per disc
  (308.9 to 11023 N/mm); the real curve softens with deflection, more so as h0/t rises (series C), so the join's linear rate is an
  approximation that understates the stiffness near zero. `life_defl_mm` = 0.75 h0, the maker's design maximum.
- Consistency check run by the test: rate x max deflection = load at max within 3 % on every die row. One row looks out of line with its
  neighbours: R206506 (yellow 25 x 38) at 346 N/mm against 374 at 32 mm and 244 at 44 mm; rate x length is 13148 against about 11000 for
  the rest of that size. It is kept as fetched and flagged here; check the maker's sheet before ordering it.

## Ratings and rules used

- Die springs: working range = preload + stroke within `life_defl_mm` (maker "Long life"); preload 1.0 mm `[design]` (keeps the spring
  captive against the +-0.3 mm ISO 2768-m length tolerance of the tube, adr-0024 D1).
- Disc springs (S2): force and deflection at 0.75 h0 is the design maximum. **Preload about 15 to 20 % of the max load**, else the disc
  can crack at the top inner edge from stress reversal; the join uses 20 % `[design]`, the upper end, for life. **Series adds travel,
  parallel adds force** (combination: travel x series count, force x parallel count). Friction 2 to 3 % of force per sliding surface,
  more on loading. **Parallel sets of at most 4, lubricated; parallel stacking greatly reduces fatigue life.** The fatigue charts are valid
  for series stacks of **10 discs or fewer**; the join flags longer stacks (`life_chart_valid` = false) and prefers valid ones.
- Fatigue bands in S2: N = 10^5, 5 x 10^5 and >= 2 x 10^6 cycles at 99 % survival, read off the maker's Goodman-type charts by the stress
  range between preload and working deflection. The chart values themselves did not come through the fetch.

## Fatigue at walking cycles

- Walking: about 1 Hz stride, 2 Hz step (brief). Target **10^7 cycles** `[design]` (brief): about 1400 hours of walking at 2 Hz.
- What the makers rate, as read: HPC gives "Optimum life" and "Long life" columns with no counts (S1); Century gives high-cycle ranges
  with no counts (S3); the only counts read are SPIROL's >= 2 x 10^6 band for discs (S2) and JIS light-duty die springs at 10^6 for 32 %
  of free length (S5). **Nothing read reaches 10^7.** A spring is "within its fatigue rating at walking cycles" (G5) only once a maker's
  10^7 figure, or an endurance-limit (infinite life) chart, is in hand.
- The walking stroke is far smaller than the full-range stroke used here (walking bends each level a fraction of its range), so the
  fatigue check should use the walking amplitude from `sim/benchmarks/spine_gait*.json` against the preload; this worker did not do it.
- Die springs at "Long life" deflection are commonly quoted at about 10^6 cycles by makers (`unsourced`, recalled). Disc springs designed
  below the endurance limit are commonly treated as infinite-life (`unsourced`). Both need a sourced figure before G5 can pass.

## Other spring types (all `unsourced`, not in the catalogue)

- Urethane die springs: high rate in a small size, but they creep under a standing preload; round 2 already ruled urethane out under
  preload. Not pursued.
- Gas springs: one-way, seal friction and a force that changes with temperature; no two-way action. Not pursued.
- Machined (slotted) springs: can be two-way in one piece (tension and compression), custom-made to order by specialist makers, priced per
  design. A real candidate where stock fails (the lumbar), but not stock and not orderable singly from a catalogue.
- Wave springs: short and flat, but low force for their size at these strokes. Not pursued.
- No ready-made two-way spring cartridge in this size range was found by search (not a fetch; `unsourced`).

## The two-way unit

The spring must resist forward and back bend (and left and right for the side springs). The script dimensions each unit from the spring
chosen (`units` in `spring_room.json`; formulas there; tube wall 1.5 mm, washers 3 mm, caps 2 mm, all `[design]`).

| Unit | How it works | Breakaway | Size from the spring | Bought / custom (G1) | Attach without glue (G3) | Service |
|---|---|---|---|---|---|---|
| 1. Captured centring cartridge | One spring (or disc stack) between two sliding washers in a tube, through rod; pull and push both compress it from its preload | Yes: force steps by the preload at zero. In the join's chosen units 17 to 29 % of the full-range force across T_full 300 to 1200 N (`join[*].chosen.breakaway_frac`). A stiffness step, not lost motion (G2), but it spoils the share at small bends | OD = spring hole + 3 mm (discs + 4 mm); length = free length - preload + 10 mm | Spring bought; tube, washers, caps, rod milled on the DMC2 (bores interpolated or reamed 5 mm, adr-0024 D2), retaining rings and shoulder bolts bought | Eye at each end on a shoulder bolt into a printed boss with a metal insert | Two bolts out, unit out whole; spring swapped by one retaining ring |
| 2. Opposed pair | Two springs preloaded against each other by at least the stroke | None; rate doubles and stays linear through zero | OD as 1; length about twice | As 1, one more spring | As 1 | As 1 |
| 3. Disc stack on a shoulder bolt | Discs guided on a bolt through Di; for two-way use it sits inside unit 1 or as two opposed stacks (unit 2) | As 1 or 2 | OD = De + 4 mm housed; stack 9 to 12 discs about 9 to 12 mm long at the junction | Discs and bolt bought, cups milled | As 1 | Stack replaced as a set |
| 4. Tension link + spinous bumper | A cable or rod to one spring for flexion; extension stops on the spinous bumper pad | No spring in extension: a hard step at contact | Spring can sit off the level | Spring and cable bought; pad cast urethane in a printed mould or cut UHMW | Swaged cable on a pin; pad screwed or dovetailed | Pad and cable are wear parts |

Recommendation from the numbers:
- **Junction (T9/10 to T12/L1): disc stacks, either in a centring cartridge (unit 1 + 3) or as two opposed stacks (unit 2 + 3).** At 1200 N
  the chosen forward/back units are three centring disc cartridges of SPIROL 12.5 x 6.2 x 0.7 in 9 or 10 discs, 16.5 mm across and 19 to
  20 mm long (`chosen_units_at_1200_by_zone_axis.junction_fe`; `join[T10/11, 1200, fe].chosen`), with 0.4 to 1.4 mm of room
  (`room_mm`). Prefer the opposed stacks where they fit (no breakaway): they do at T10/11 side bend (`junction_lb`).
- **Lumbar (L1/2 to L5/S1): side springs are stock die springs in a centring cartridge** (`lumbar_lb`: 4 levels, e.g. L4/5 HPC R203404,
  23 mm x 34 mm). **The lumbar forward/back spring has no stock fit at 600 N or more**: it needs either the departure (a slotted spinous
  row, `midline_hollowed`, is still short by 6.9 mm at L2/3 and 7.9 mm at L1/2), a machined two-way spring, or a different principle (round 3's leaf strip,
  A2). Unit 4 (tension link plus bumper) would halve the spring's job in the lumbar (flexion only) but puts a hard stop in extension.

## What a cartridge costs in the look and the build

- Gutter cartridges sit 10 to 19 mm from bone at their ends (`levels[*].sites.gutter_*.attach_reach_mm`): each needs a printed arm or
  boss of that length on the lamina or spinous process. That is a departure from the fitted shape not counted in `departure_mm`.
- The gutter is where round 2 runs the back tendon pair (|ml| = 9 mm at the back lever). The script keeps a 3 mm radius round each tendon
  clear (`design_constants.tendon_keep_r_mm`); at T12/L1 that and the spinous tip line leave 11.6 mm (`T12/L1.sites.gutter_left.d_max_for_len.30`).
- Axis swing over the range is under 3 deg at T9/10 to L2/3 and up to 5.1, 10.1 and 7.0 deg at L3/4, L4/5 and L5/S1 (`axis_swing_deg`, worst site): the lower lumbar
  units need ball ends (`needs_ball_ends`).
- A slotted spinous row (`midline_hollowed`) widens the row seen from behind by 4.9 to 12.6 mm (`departure_mm`) over native processes 3.0
  to 8.8 mm wide (`info.native_spinous_width_mm`). That is visible under the skin.
