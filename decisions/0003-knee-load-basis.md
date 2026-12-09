---
id: adr-0003
status: proposed
date: 2026-12-09
links: [adr-0009, adr-0019, adr-0035, adr-0037, adr-0044, adr-0046, adr-0014]
---
## Context

The knee has two walking torque series and no record that says which one sizes it. Basis A is method A_filtered's knee torque on Freyja's model. Basis D is the dataset's own inverse-dynamics moment scaled to Freyja (the dataset-direct column of `sim/runs/ENVELOPE.md`). Memo 12 left the choice open, and `sim/runs/ENVELOPE.md` says that until the ankle gain is explained the sizing basis for the sagittal hip, knee and ankle is the dataset-direct column. adr-0009 puts confidence in the demand in the load-basis record's hands: "No factor covers confidence in the demand, in either direction; that is the load-basis record's business."

This record is the product of the research goal dg-002-knee (`experiments/dg-002-knee/`, memo 102). Its numbers come from the goal's package: 2570 stride-limbs (594, 938 and 1038 at 0.5, 1.4 and 1.6 m/s, 17 subjects, Camargo et al. 2021 through the repo's gait pipeline) in `experiments/dg-002-knee/package/data/`, which reproduce the tracked envelope rows (claim C1). Claim numbers below are that package's `claims.md`; a referee checked them over four rounds (19 upheld, 1 weakened, none refuted; the weakened one, C15, is not used here).

What the data says (claims C2, C3, C17):

| | 1.4 m/s | 1.6 m/s |
|---|---|---|
| Extension moment, 95th percentile / maximum of per-stride peaks, basis A | 94.9 / 159.0 N m | 114.3 / 174.9 N m |
| The same, basis D | 67.3 / 82.8 N m | 80.6 / 96.5 N m |
| Peak speed, 95th percentile / maximum | 7.12 / 7.86 rad/s | 7.53 / 8.75 rad/s |
| Pooled RMS torque, A and D | 25.5 and 20.3 N m | 29.6 and 23.4 N m |

Basis A is 1.41 to 1.42 times basis D on the 95th-percentile peak. The excess is broad, not a few bad strides: at 1.6 m/s 18.6 % of stride-limbs from 11 of 17 subjects exceed D's maximum. The extreme tail is one subject (AB15, left). One independent measurement was found: Lerner et al. 2013 (10 adults) give a mean peak knee extension moment that, interpolated to 1.4 m/s at Freyja's mass, is 44.8 N m (standard error 5.2 to 6.5 N m). The mean of subject means here is 45.8 N m on basis D (0.2 standard errors above it) and 65.9 N m on basis A (3.2 to 4.1 above it). That is one paper at one speed, read through a text extraction, and it shows which basis agrees with human data, not what Freyja's own limbs will load the knee with.

Walking uses -4.2 to 77.8 degrees of knee flexion. The extension peak falls at 22 to 44 degrees and the fastest samples in the 20 to 45 degree band, so torque and speed peak at the same angles.

## Decision

**D1 The basis.** The knee is sized on basis D. Basis A is computed and reported beside every row as a sensitivity and never as a pass criterion [design; evidence: C3, C17, memo 12]. This holds until the gap between A and D is explained; D7 says what reopens it.

**D2 The trial and the statistics.** A trial is one limb's knee over one stride (a stride-limb), 100 frames. Statistics and rows are adr-0009 D3 and D4 as written, for a balance joint, taken after the map (adr-0035), with adr-0046 for gearless elements. Nothing in adr-0009 is changed here.

**D3 Walking cases.** Walking at 1.4 m/s and at 1.6 m/s are two recurring, continuous cases, and every row holds for each (adr-0009 D4). Walking's share of powered time is adr-0019's 50 %. Walking at 0.5 m/s is the acceptance speed and does not size (`sim/runs/ENVELOPE.md`). Standing is the remainder of powered time at 0.78 and 0.79 N m per knee (`sim/runs/DIGEST.md`, stand_static) and sizes nothing.

**D4 Stairs and sit-to-stand.** No simulation of either exists. Until one does, two rows stand in, both [design]:
- stair descent: 102.6 N m (1.58 N m/kg, the mean plus 1.645 standard deviations of the higher of the two descent values in Whatling and Holt 2010), required anywhere in 40 to 90 degrees of flexion;
- sit-to-stand: 64.9 N m (1.0 N m/kg per knee, inside the 0.51 to 1.97 N m/kg range of Yoshioka et al. 2007), required anywhere in 85 to 100 degrees.

Both are recurring. They are checked on the recurring-peak row only (1.5 x the value against T_rep through the map at that angle). They have no time series, so their thermal and life rows are open, and their share of powered time is 2 % for stairs and none for sit-to-stand [design, no source]. Both values are scaled to Freyja's mass only; the sources' statures were not read, so no stature scaling was applied. The source values were read through a text extraction and are to be checked against the papers before this record is accepted (`experiments/dg-002-knee/package/sources.md`).

**D5 Deep flexion.** The joint's range stays -1.6 to 141.9 degrees. Above 120 degrees of flexion v1 requires the knee to move and to hold the limb's own weight, and does not require it to raise the body [design]. Rising from a full squat or from kneeling on the knee drive alone is not a v1 case. The reason is in adr-0014: a single crank's ratio falls toward the end of the range.

**D6 The fall case.** The knee's fall case is `lc.fall-knee-forward` (260 J, adr-0037 D3). Its cap, stroke home and mass claim belong to adr-0014 (adr-0044 D3). A 0.55 m drop (360 J, adr-0037 Consequences) is carried as a sensitivity in that record.

**D7 What reopens this record.** Any of: the A to D gap explained by a method fix or by a controller-in-the-loop simulation of Freyja walking; a second independent source that disagrees with C17; a stair or sit-to-stand simulation, which replaces D4's rows; a decision that Freyja must rise from deep flexion, which replaces D5.

## Consequences

- On basis D a catalog frameless motor with a screw drive passes every walking row and fits the thigh (adr-0014). On basis A the same drive misses the envelope row (1.52), and the only catalog motor that passes (RO100 lite) fits in line only if its housing takes about 2 mm of radius (claim C12). So D1 is a decision with a cost on one side: if basis A turns out to be right, the knee motor grows from the 85 mm class to the 108 mm class and its fit becomes marginal.
- D4's stair row (154 N m at the factor) is larger than basis D's walking peak row (121 N m). Stairs, not walking, set the knee's torque once D1 is taken; walking sets its speed.
- The speed margin is thin by design of adr-0009 (speed takes no factor). A split of the subjects shows the torque rows hold on subjects that had no part in picking a geometry, and the speed margin holds only if the fastest subjects are in the set (claim C20). A geometry is therefore picked on all 17.
- The trial arrays are a new file emitted on Joe's PC by `experiments/dg-002-knee/package/emit_knee_trials.py`; the committed gait extract holds summary statistics only. If this record is accepted, a Hephaestus brief should give the per-stride arrays a home in the pipeline.
- `rm.v1-knee-load-basis` is blocked by `rm.v1-bsip-reverified` on the roadmap; this record does not change that.

## Rejected options, and why each one died

- **Size on basis A.** It is 1.47 times the one independent measurement found, memo 12 traces its maxima to artefacts, and `sim/runs/ENVELOPE.md` already sets it aside for the sagittal joints. It is kept as a reported sensitivity because the gap is unexplained, not because it is believed.
- **Size on the larger of A and D row by row.** That is basis A under another name.
- **Size on 1.4 m/s only.** It would drop the envelope row's fastest samples (8.75 rad/s at 1.6 m/s against 7.86 at 1.4) and let a higher ratio through. Rejected because 1.6 m/s is in the tracked envelope as a sizing speed and nothing in the repo says Freyja does not walk briskly.
- **Leave stairs and sit-to-stand out until they are simulated.** The stair row is the largest torque row the knee has under D1; a concept chosen without it could not climb down a stair.
- **Require full torque to 141.9 degrees.** No single-crank geometry on the grid gives it (34 N m at T_rep at 140 degrees against 211 at 60, claim C11), and no source in the repo asks for it.
