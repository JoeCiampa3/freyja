# Build helper notes (list, Harmonia rows, decision values, pictures)

State when written: no `struct-*.yaml` row was in `data/components/`, so bones, frames and main bearings are in none of the outputs. Rerun everything once they land.

## Rerun, in this order, from the repo root

`score.py` first (the others read `score.json`), then:

| Script | Reads | Writes |
|---|---|---|
| `build_list.py` | components, shortlists, `score.json` | `component-list.md` |
| `build_harmonia_rows.py` | components, shortlists, `bodyplan/allowances.yaml`, `bodyplan/splits/`, `bodyplan/derived/level0.json` | `harmonia-rows.proposed.yaml`, and prints litres against each inner volume |
| `build_decisions.py` | components, shortlists, `score.json`, `drivers.yaml` | `data/derived/build_decision_value.json`, `decision-value.md` |
| `build_figures.py` | components, shortlists | `figures/build_body_state` and `build_margins`, SVG and PNG |

`build_common.py` holds what they share and takes the volume rule from `score.py`. matplotlib is absent: the SVG is written by hand and headless Chrome draws the PNG.
Without Chrome the script says the PNG was not redrawn. Two runs gave identical files, PNGs included.

When the struct rows land: `waist-link` and `torque-box` look for ids starting `abdomen.waist-link`, `pelvis.frame` or `pelvis.torque-box`. Other names stay under `waiting:`
in the proposed file; fix `tenant_map()`. The bone decision reads only rows in `struct-*.yaml` files that have a `range`.

## Problems in the helpers' data (listed, not fixed)

**Counted twice**

| Rows | Extra | What I did |
|---|---|---|
| `thorax.shoulder-encoders` (6) and `thorax.joint-encoders` (9, six at the shoulders) | 0.009 l, 0.018 kg | both in the list's totals, with a note; first one left out of the Harmonia rows |
| `pelvis.hip-encoders` (6) and `pelvis.joint-encoders` (9, six at the hips) | 0.018 l, 0.072 kg | same |
| `thorax.spine-twist-sector` is a common row and also in all three twist sets | 0.085 l, 0.115 kg | do not add twist set litres to common litres; the Harmonia splits leave it out |
| `abdomen.spine-tendons` runs inside `abdomen.spine-column-lumbar` | 0.041 l | mass only in the Harmonia rows |
| `thorax.clavicle-fall-sweep` includes shoulder parts listed on their own | 0.19 l a side | noted; 2.9 l is also an upper value |
| `pelvis.fe-a-housing` and `pelvis.lat-a-housing` around `-motor` | 0.26 l each | known to the trunk helper; left in |

**Rotor sensor for the AKE90-8.** The leg helper adds one to each cable or rod option, because the unit has none. These AKE90-8 options have no such row: `hiprot.ake90-ple080`,
`pitch.ake90-bowden`, `pitch.ake90-direct`, `roll.ake90-bowden`, `spine-fe.ake90-cable5`, `spine-fe.2xake90-cable2.6`, `spine-lat.ake90-cable5`, `spine-twist.ake90-cable1.25`. 0.002 l and 3 g a motor.

**`range` means two things.** `shank.ankle3.driver` and `shank.ankle4.driver` give the total for all boards; every other row with a count gives one piece. My scripts detect it.

**`in_harmonia` disagrees with Harmonia.** The hip axis 1 drum, wheel, rope and bearing rows say "no", but Harmonia carries a 0.6 l, 0.6 kg `cable-stages` lump for them. The proposed `changes` treat them as replacing it.

**Shape against typed volume.** No row carries both, so no row disagrees with itself.

**24 V unit.** `yaw.ak45-36` says it needs a 24 V supply. `neck.ak45-36` uses the same motor and does not say so. Nobody checked three neck motors against the 200 W converter that also feeds the computer.

**Marked passing, with a note that doubts the fit or the life**

- `spine-fe.ake90-cable5`: 212 mm wheel, the trunk helper expects it not to fit; also a cable life warning.
- `spine-lat.ake90-cable5`: 204 mm wheel, not placed. `spine-lat.ak80-64-cable4` and `spine-fe.2xake90-cable2.6`: play over the proposed budget.
- `hip1.ake90-cable`, `hip2.ake90-cable`: wheel radius 50 and 63 mm; the earlier fit was already 1.9 mm short at 55. Load only.
- `hiprot.ake90-cable3`: fits only lying across the thigh with two idlers, not placed.
- `knee.ri85-screw5`: fit at the 36 mm crank not rerun.
- `roll.k044100-screw`, `roll.ro60-screw`: no home, and record 0025 D4(b) says cable.

`passes` therefore means load only in the leg and trunk files, load and room in the arm files.

**`worst_u` in `score.json` misses the arm's speed row.** Three options look fine there and fail on it: `roll.akh70-16-bowden` 1.027, `roll.ri60-screw` 1.029, `yaw.ri30-gp32` 1.037. My list and margin picture include that row.

## Choices of mine to check

- **Picture rule.** Any part with no size turns a segment orange. Forearm, hand and head are orange partly or only because of v2 motors, and the chest partly because of the parked ball-and-socket idea.
- **Harmonia adds 5 mm round every shaped row.** The new belly rows are 1.47 l bare and 2.40 l grown; the pelvis 0.81 and 1.64 l. Lump small parts before copying them in. Some of these rows replace a lump that is
  already there, so the printed share is not all new.
- **Harmonia picks one split per joint.** The proposed hip, shoulder and spine splits are one axis each and must be combined first. All splits and allowance rows pass Harmonia's tenant schema; I did not run its full validator.
- **Decision values count both sides of the body.** The spread uses every option, failing ones included, as asked; the "live" column leaves those out and is the fairer number. For the shoulder it falls from 1.36 to 0.35 l.
- **Battery rank.** Its rows sit in the belly, so it scores zero for chest and pelvis. In the chest its 1.36 l would tie for first.
- **Shoulder** pairs pitch and roll inside a concept only; mixed pairs (a chest cable for one, the joint for the other) are not computed.
- **Spine bends** include the bearings and guide pulleys that change with the drive form, from those rows' `range`.
- **12 against 13 cells** compares one reference set of drives. It swaps the ODrive Pro for the smaller moteus x1 with no heat check, and scales the pack by 12/13.
- The lists of rows waiting on each answer are my reading of the notes and blockers, not computed.
