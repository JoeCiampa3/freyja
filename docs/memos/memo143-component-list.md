# Memo 143: what has to go in each body segment (Daedalus dg-012-component-list)

STATE: base 766d75cd5533 | brief architecture sha256:1b95d98f2eda, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests not run | dirty no

## Decision summary

Freyja now has one list of every part each segment must hold, and for each driven joint a short list of whole drive sets. It is a
much better guess than the stand-ins Harmonia uses today, but it is not finished, and it says the chest and pelvis are fuller than
the body-plan runs assumed. Nothing was placed and nothing in Harmonia was changed.

| number | this run | reference |
|---|---|---|
| Parts with a size from a real source | 40 to 43 % of 375 | 60 % was this run's bar for "promising" |
| Drive options that carry their load at 48 V | 31 of 42 | 3 of those known to fit, 10 known not to fit |
| Spine bend drive sets, the pair | 2.54 to 3.44 l, 5.7 to 8.0 kg | Harmonia stand-ins 1.04 l, 2.8 kg |
| Power distribution parts | 1.26 l, 1.07 kg | Harmonia 0.4 l, 0.5 kg |
| Battery, 702 Wh | 1.91 l, 3.27 kg | Harmonia 1.6 l |
| Options on a board a full 13-cell pack exceeds | 14 of 42 | board limits 50 to 52 V against 54.6 V |
| Knee heat row, stairs as continuous | 1.68 and 1.77 | must be 1.0 or less |

Decisions for Joe, each with my recommendation:

1. **Is the neck rigid in v1?** Yes. It removes three motors and their boards (0.82 l) from the chest, and the neck has no load
   figure or drive concept to size against.
2. **Fix the bus voltage window (record 0028, 12 or 13 cells) before any drive is chosen?** Yes, first. It decides which boards can
   be used and whether the hips work at a low battery.
3. **Spine bends: gear on the shaft or cable stage?** Carry both in Harmonia and do not choose yet. The gear set is smaller, but it
   has four open risks (below).

What would change the conclusion: maker data sheets read directly (every maker number here came through a summarising fetch); a
review of the hip, knee, ankle and spine-drive studies this builds on, none of which is accepted; a measured stairs duty for the
knee; a placement run on the 18 load-passing options that were never placed.

Pictures: `experiments/dg-012-component-list/package/figures/build_body_state.png` (state of the list by segment) and
`build_margins.png` (every drive option against its limit). Full report: `experiments/dg-012-component-list/report.md`.

## Findings

1. **Harmonia's stand-ins for the chest and pelvis are too small.** The two spine bend drive sets are 2.4 to 3.3 times the stand-in
   volume, power distribution 3 times, the battery 1.2 times. Memo 136 found the chest 9.2 mm short with the stand-ins, so the real
   gap is larger. Proposed replacement rows are in `package/harmonia-rows.proposed.yaml`; `bodyplan/` is untouched.
2. **The bus voltage decides which drives exist.** A full 13-cell pack is 54.6 V. 14 of 42 options use a board limited below that
   (10 of the 14 on a 52 V limit I assumed for built-in boards, with no maker figure). Five boards are rated above it. At 43.2 V
   the hip axes are at 5.69 and 1.21 times their limits, the chest shoulder pitch option at 2.05 and the gear spine option at 1.59.
3. **Knee, upper-arm twist and elbow have no option that carries the load and fits.** The knee's two-screw option passes the peak
   row (0.75 to 0.85) and fails the heat row (1.68 / 1.77) because stairs count as a continuous load; it would pass if the stairs
   RMS is under 56.5 to 60 % of peak. The shortest twist and elbow pair that carries the load is 264.8 mm, 77.2 mm too long.
4. **The hip closes at 1.4 m/s only with new cable ratios.** Record 0010's ratios leave the peak row open (up to 1.225). Ratios 3.35
   and 4.20 close it at 48 V (worst 0.997), with rope strength at 0.92 on two 3 mm ropes, one of 17 leave-one-subject-out folds
   failing on the second axis, and wheels of 50 and 63 mm radius that have no room check.
5. **Spine bend drives all need a second stage.** One AKH70-48 direct on the shaft fails by 3.43 times. Nine options close with a
   further stage (0.30 to 0.99); none is placed. Gear on both shafts is 2.68 l / 7.41 kg; cable on both is 3.16 to 3.91 l / 6.62 to
   8.58 kg, so the form is worth 0.47 to 1.23 l. The gear option's risks: 1.59 at 43.2 V; 1.01 to 1.15 on the strict reading of the
   heat rule; a motor peak of 1200 N m against the gear's 433 N m repeated-peak rating, unchecked, and 1.68 times the 0053 ceiling;
   no seller or price. The spine column's 4 mm tendons fail at motor peak (2.3 to 8.6).
6. **Ankle and chest-mounted shoulder close on load.** Three RO60 kits at the ankle (0.881 / 0.955; 1.042 at 39 V), AK10-9 pitch
   (0.96) and AKE90-8 or AK60-39 roll (0.67, 0.93) by cable from the chest.
7. **Structure is light, and incomplete.** 7075 femur 34 x 8 mm (0.73 kg), tibia 34 x 7.5, humerus and forearm 22 x 4.5; pelvis box
   0.27 kg (0.47 at the hip motor peak), waist link 0.21 to 0.26 kg (0.43 at the spine motor peak), against Harmonia's 1.5 and
   0.5 kg. Bone size as a range by arrangement: a casing around the knee motor adds 0.16 l (7075, 1.5 mm wall) to 0.20 l (CFRP,
   2 mm); a separate bone beside the actuator adds more; 2.02 l over the whole body between the extremes. At a stress concentration
   of 2 the tibia has no passing section. Leg deflection is 4.6 / 2.2 mm against the advisory 1 mm. Fall, stumble and CFRP fatigue
   loads are missing. The shortlisted hip, spine, shoulder and RI30 elbow motors exceed the 0053 ceiling (a redesign flag).
8. **What each open answer is worth in the chest and pelvis:** shoulder concept 1.67 l (0.66 l among live options), spine bend form
   0.47 to 1.23 l, neck 0.82 l, computer form 0.43 l, 12 or 13 cells 0.13 l; battery energy 1.36 l between two and four cells in
   parallel. There is no power budget in the repo, so run time cannot be turned into watt-hours.

## Referee

Athena (Sonnet) reran every script in each of three rounds; outputs reproduced with no difference. Final table: 22 claims upheld,
4 weakened (C1, C4, C24, C25), 1 refuted (C3), in `report.md` unedited. The round cap was reached, so the corrections she asked for
in round 3 are made in the report, this memo and the one page, and listed in `responses/response-3.md`, but are not refereed.

## Tolerances and assumptions I chose

- 60 % sourced share as the "promising" gate (proposal, before any data). Not met; not moved.
- 52 V as the limit of built-in driver boards with no maker figure (10 options).
- 10 mm of width per rope strand on capstans; clavicle absorber diameter; spine shaft lengths; the hand mass dummy as aluminium.
  Athena counts all of these as estimates. I agree.
- Stress concentration 1 and 2 both reported for bones; 6.54 N m as a neck stand-in load.
- Every load case continuous on the heat row, as adr-0009 D5(a) requires without a thermal model.

## My mistakes

- The first claims counted a row as sourced when its size came from this package's own assumption; after two corrections 12 such
  rows still carry the label in the data, so `score.md` prints 43.2 % where 40.0 % is right.
- Claim C3 said seven rows are settled. Six are, and one of those (`thorax.frame`) should not be.
- The first knee and hip shortlists left stairs and sit-to-stand out of the heat row and had no voltage margin. Round 1 refuted both.
- The one page first said the gear-or-cable choice was worth 1.23 l (it is 0.47 to 1.23 l) and recommended the gear without its
  risks. It also cited a report that did not exist yet.
- The first body picture marked every segment "Blocked".
- 83 of 320 rows in the six segments the ticket wanted exact have a volume and no shape.
- I used shell heredocs for some edits against rule 1; each was checked afterwards.

## Questions for Joe

The three decisions above, plus: (4) may a Hephaestus brief copy the proposed rows into Harmonia in place of the stand-ins
(recommended yes); (5) how long must a battery charge last (needs a power budget first).

## Testing

No `fy test` or `fy state` run: the Daedalus charter forbids them on a goal's files, and nothing outside
`experiments/dg-012-component-list/`, the ticket copy and this memo was changed. No pull request, by the overnight rules.
