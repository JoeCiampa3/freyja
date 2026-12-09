# dg-004-ankle: sources

Every number in `claims.md` that is not computed from the repo, with how it was read.

## The walking trials (data/, a1 and every script that scores rows)

- Camargo, Ramanathan, Flanagan, Young 2021, J. Biomech. 119:110320, CC BY 4.0 (the repo's `data/camargo2021/ATTRIBUTION.md`). The per-stride
  arrays were exported from the repo's gait pipeline on Joe's PC by the hip goal (`experiments/dg-001-hip-arch/package/export_trials.py`, branch
  `exp/daedalus-dg-001-hip-arch`, commit 38013596ade61a933993807146d7bfa1112bd43f; file sha256 in `data/ankle_trials.json`) and cut to the ankle's
  channels by `extract_ankle_trials.py`. They cannot be regenerated in the cloud.

## Inversion-eversion moment in the literature (claim C4)

- Sun, Fekete, Mei, Gu 2018, "The effect of walking speed on the foot inter-segment kinematics, ground reaction forces and lower limb joint
  moments", PeerJ 6:e5517 (https://peerj.com/articles/5517/). Ten healthy men, 67.6 +/- 8.3 kg, at 1.01, 1.34 and 1.69 m/s. Table 4, N m/kg:
  ankle eversion moment 0.11 +/- 0.01, 0.11 +/- 0.02, 0.14 +/- 0.02; ankle plantarflexion moment 0.37 +/- 0.07, 0.41 +/- 0.08, 0.51 +/- 0.13.
  Read through an automated page summary, not from the PDF. Its plantarflexion values are about a third of what this dataset and the usual
  literature give per kg (this dataset: 134 N m / 64.9 kg = 2.1 N m/kg at the 95th percentile), so its absolute scale is not comparable; the claim
  quotes both its absolute eversion figure and its eversion-to-plantarflexion ratio and draws no conclusion from either.
- No second source was read. `[source needed]` for a frontal-plane ankle moment on an anteroposterior axis through the ankle centre.

## Stairs and other cases the gait data does not hold

- No source: no stair, ramp or sit-to-stand ankle moment was read in this run, so the package cites none and scales none to Freyja. (One
  table of stair moments, PMC7160724 table 8, was requested twice and not served.) The ankle's stair row is open; the drive's static
  capability is given instead (claim C17).

## The screw (a4_lever.py, a5_tandem.py, a7_slider.py)

- The knee goal's screw, reused unchanged (`experiments/dg-002-knee/package/sources.md`): Steinmeyer series 1416, 16 mm, single nut, 3 circuits:
  lead 4 mm Ca 8.9 kN, C0a 11.4 kN; lead 5 mm Ca 10.1 kN, C0a 12.0 kN. Read there through a text extraction with a warning on column assignment.
  Leads 8 and 10 mm have no cited rating: the scripts report the required rating and leave the life row open (`source needed`).
- Life: L10 = (Ca / F_m)^3 x 1e6 revolutions, F_m the cubic mean load weighted by revolutions (ISO 3408-5), stated from general knowledge as in
  the knee goal: `[source needed]`.

## Estimates and design values, each named where it is used

- `[est.]`: housing allowances (3 mm wall on an inrunner, 5 mm around an outrunner, 24 mm of length, 4 mm per extra kit in a tandem); screw
  efficiency 0.90 (sensitivity 0.85); stage efficiency 0.90 at a fixed ratio; screw tube 20 mm; nut 40 mm long; nut carrier envelope 30 mm; pin
  sphere radii 8 and 6 mm; rod 10 and 12 mm; every mass line that is not a catalog motor mass; the linear guide (0.15 kg, no part chosen).
- `[design]`: the knee keep-out (a 42 mm cylinder about the knee axis: adr-0014's 30 mm crank plus a 12 mm rod end); the bus sag (0.90 on both
  cited speeds); the 15 degree limit on the connecting rod's angle; the 20 % dead-centre rule; the tandem model (n kits on one shaft as one motor);
  the moved-foot union rule; the pose sets.
