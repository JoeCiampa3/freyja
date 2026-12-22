# dg-012-component-list: Athena review 3 (commit e950f50a)

## What was run

- Copy of the export; reran the leg maps, `leg_build`, `arm_entries`, `arm_map`, `arm_build`, the trunk scripts, `struct_sections`,
  `struct_bearings`, `struct_build`, `margins.py` per shortlist, `r1_cable_strength`, `score.py`, the four `build_*.py`. All exit 0;
  `diff -rq` of `experiments/` (reviews and caches excluded): no difference. The numbers reproduce. Scratch copy removed afterwards.
- Recounted settled rows and S1 from the component YAML; read `score.py`, `SCHEMA.md`, `drivers.yaml`, the decision-value, structure,
  bearing, voltage, cable and ankle JSON, the one page and the body figure.
- Not checked: maker numbers against maker pages (all `fetch-summary`), memo 137 `constants.json`, conduit packing, drawing figures.

## Findings, largest first

1. **C3 count is wrong.** Six rows are `settled`, not seven (`abdomen.spine-column-lumbar`, `abdomen.lower-ribs`, `thorax.frame`,
   `thorax.spine-column-block`, `-junction`, `-lumbar`). `score.json` and `score.md` agree: abdomen 2, thorax 4. `thorax.frame` is
   `settled` while its own note says its 2.5 kg is not.
2. **S1 still counts sizes built on the package's own assumptions**, against C1's stated rule. At least 12 sourced rows: six
   `*.capstan` (width "10 mm a strand assumed"), two clavicle absorbers (diameter "mine"), `pelvis.spine-fe-shaft` and
   `-lat-shaft` (`derived`; "Length is mine"), `hand.mass-dummy` (volume worked out by the package from a mass budget, as aluminium),
   `thorax.compute-module` (45 mm height is "Harmonia's estimate", which C1 says counts as `estimate`). Without them: all rows
   0.432 -> 0.400, rows of no option 0.330 -> 0.278, chest 48.4 -> 41.0 %, pelvis 34.3 -> 31.3 %, hand 25 -> 0 %. Bearing picks that
   rest on an assumed spacing were left in.
3. **The spine "1.23 l" is not the worth of the gear-or-cable answer.** It is max minus min over all nine forward-back x side pairs
   (`build_decision_value.json#spine-bend`), mixed pairs and motor choice included. Gear on both shafts is 2.68 l / 7.41 kg; cable on
   both is 3.16 to 3.91 l / 6.62 to 8.58 kg. The form is worth 0.47 to 1.23 l, and gear on the shaft is 0.79 kg heavier than the
   lightest cable pair. The one page says "It is worth 1.23 l in the pelvis" for gear against cable.
4. **The one page recommends the gear option without its main risks.** `spine-fe.ro100-csg32` is at u 1.59 at 43.2 V (the page's
   decision 2 cites exactly this failure mode for other options), 1.01 to 1.15 on the strict thermal reading, and its 1200 N m motor
   peak is 2.8 x the strain wave's 433 N m repeated-peak rating, unchecked (C7(c)), and 1.68 x the 0053 ceiling. Only the missing
   seller and price are stated.
5. **The one page cites something that does not exist in this commit:** "A referee model ... over three rounds; her last table is in
   `report.md`". There is no `report.md`, and the third round had not run when it was written.
6. **C4 first sentence is false.** 14 of 42 options use a board a full 13S pack exceeds, so it is not "the boards most options use".
   26 options are on 13S-rated boards, 2 on 24 V units, 10 on built-in boards, 4 on 50 V boards. The CubeMars external, moteus and S1
   boards are in no option's 13S set.
7. **C24 attributes the pelvis mass to the wrong load.** The 0.47 kg 60 x 60 box is governed by "hip at the largest shortlisted motor
   peak" (`struct_sections.json#members/pelvis_frame/at_motor_peak`), not by the spine motor peaks. 0.43 kg for the waist link is spine.
8. Smaller. The RI30 elbow option's motor peak (26.0 N m) is over the 25.4 ceiling; C22 lists neither way. 6008 at the hip is 0.49 to
   0.54 at motor peak (claim gives the ceiling figures 0.68 to 0.78 only). `voltage_sensitivity.json` gives `ankle.ro60x3` 0.947 at
   39 V (dataset basis) while `leg_ankle.json` gives 1.042 (model basis); the hip entries take the worse basis, the ankle's do not.

## Against the ticket, outside the claims

- "Size and shape, exact for chest, belly, pelvis, shoulder, upper arm and thigh": 83 of 320 rows in those segments have no shape, only
  a volume.
- The body figure colours all ten segments "Blocked", because its rule is "under 60 % sourced" or one unsizable part. It does not
  separate estimated from blocked, which is what the Finish asks the picture to show. It is at least not flattering. It gives the hand
  33 % (set-aside row removed) where `score.md` gives 0.25.
- At most three options per joint, at most three decisions, neck and battery both cases: met. Frozen items: T_rep = T_cont respected for
  geared units; 0053 exceedances are flags; I cannot verify "no accepted record edited" without history.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | weakened | 375 / 42 / 15, 43.2 / 33.0 % reproduce; at least 12 "sourced" rows rest on the package's own assumptions or a Harmonia estimate: 40.0 / 27.8 %. |
| C2 | upheld | Gate not met (34 to 48 %); every driven joint in the four segments has a passing option or a stated miss in `score.py`. |
| C3 | refuted | Six rows are `settled`, not seven (YAML count, `score.json`, `score.md`). |
| C4 | weakened | Limits, five boards above 54.6 V, 14 of 42 and 10 assumed reproduce; "the boards most options use" contradicts 14 of 42. |
| C5 | upheld | S3 = 1.0 over 42; driver counts match motor counts per side; built-in drivers stated. |
| C6 | upheld | 3.43, 1.72, 1.15, tail 0.84 reproduce. |
| C7 | upheld | Nine u values, seven cable stages with 2 or 3 strands, tendons 2.3 to 8.6, play figures, 1.59 at 43.2 V reproduce. |
| C8 | upheld | 1.01 and 1.15 reproduce; obtain `unknown`. |
| C9 | upheld | 2.54 to 3.44 l, 5.7 to 8.0 kg reproduce from `trunk_totals.json#options`. |
| C10 | upheld | 1.264 l and 1.07 kg against 0.4 l, 0.5 kg; three of five rows are estimates, as said. |
| C11 | upheld | 1.91 l, 3.27 kg, 702 Wh; 1.36 and 2.55 l reproduce. |
| C12 | upheld | 1.205/1.225, 1.070/1.223, 0.913/0.892, 0.873/0.997, rope 0.92, 1 of 17 folds reproduce; 48 V only and ratios fitted on judged strides, as said. |
| C13 | upheld | 5.69, 1.21, unbounded at 39 V, 1.048 at eta 0.90; all main-axis options `not-placed`. |
| C14 | upheld | 1.545, 0.589, rope 0.92, set 0.794 l / 2.162 kg reproduce; unplaced, as said. |
| C15 | upheld | 0.751/0.789, 0.805/0.849, thermal 1.68/1.77 and 1.17/1.20, model-basis 1.52/1.62, rod 1.27 reproduce. |
| C16 | upheld | 0.881/0.955, screw life 0.777/0.832, 1.042 at 39 V reproduce (`voltage_sensitivity.json` shows the dataset basis only). |
| C17 | upheld | 0.91, 0.84, 1.14 and the two pair lengths reproduce; no pair fits. |
| C18 | upheld | 1.037, long and wide misses reproduce; no yaw option has both. |
| C19 | upheld | 0.96, 0.92, 0.67, 0.93 reproduce at 48 V; same pitch option 2.05 at 43.2 V (in C26). |
| C20 | upheld | 6.54 N m stand-in, 1.513, 0.567; no speed row, as stated. |
| C21 | upheld | Sections, Kt 2 results, humerus 1.20, deflections 4.6 / 2.2, casing 0.203 l 0.34 kg and 0.158 l 0.42 kg reproduce. |
| C22 | upheld | Hip, spine, shoulder figures and femur 34 to 42 mm reproduce; omits that the RI30 elbow also exceeds (26.0 against 25.4). |
| C23 | upheld | 6008 0.68 / 0.77 / 0.78; needle and tapered picks, lowest 1.67, reproduce. |
| C24 | weakened | All four masses reproduce; the 0.47 kg pelvis box is set by the hip motor peak, not the spine motor peaks. |
| C25 | weakened | Figures reproduce, but the spine 1.23 l is the spread over nine motor pairs (form alone 0.47 to 1.23 l), and shoulder's live 0.66 l lies wholly inside one concept. |
| C26 | upheld | 31 of 42, 3 room-checked, 10 do not fit, 11 of 15, and the 43.2 V figures reproduce. |
| C27 | upheld | No file has more than three; pitch and roll have two files each. |
