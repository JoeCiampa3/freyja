# dg-002-knee: claims

Numbered claims, one per line, `C<n>:` first. Each names the script in this directory that reproduces it and the number it produces.

How to run: from the repo root, `python experiments/dg-002-knee/package/<script>.py` with the repo's `requirements.txt` installed (numpy, scipy,
pyyaml). The scripts a3, a4 and the two geometry tests need `data/envelope/cache/thigh_R.npz` and `shank_R.npz` (shipped beside this package by
`--include`, or `fy envelope cache pull`). Order: a1, a2 (about 7 minutes), a3, a4_lever (about 4 minutes), a4_thigh_fit (about 3 minutes),
a5_a6_checks. Each writes `out/<name>.json` and prints the numbers below. Tests: `python -m pytest experiments/dg-002-knee/tests -q`.
Sources for every number that is not the repo's are in `sources.md`, with how each was read. Conventions: "basis A" is method A_filtered's knee
torque on Freyja's model, "basis D" the dataset's own moment scaled to Freyja (sim/runs/ENVELOPE.md's dataset-direct column); u is adr-0009's
utilization (pass at u <= 1); rows are the worse of the two sizing speeds, 1.4 and 1.6 m/s.

C1: The trial arrays are 594, 938 and 1038 stride-limbs at 0.5, 1.4 and 1.6 m/s from 17 subjects and reproduce sim/runs/ENVELOPE.md's knee_right rows (1.4 m/s A 89.3 / 120.9 N m; 1.6 m/s A 111.7 / 133.8, dataset-direct 81.8 / 94.7). Script: tests/test_knee_package.py (test_trials_reproduce_the_tracked_envelope_rows, test_trial_counts); a1_demand.py.

C2: Walking knee demand at the joint, both limbs pooled, 95th percentile / maximum of per-stride peaks: extension moment at 1.4 m/s 94.9 / 159.0 N m (A) and 67.3 / 82.8 (D); at 1.6 m/s 114.3 / 174.9 (A) and 80.6 / 96.5 (D); speed 7.12 / 7.86 and 7.53 / 8.75 rad/s; pooled RMS torque 25.5 and 29.6 N m (A), 20.3 and 23.4 (D). Walking uses -4.2 to 77.8 degrees of flexion; the extension peak falls at 22 to 44 degrees (5th to 95th percentile, D, 1.6 m/s) and the fastest samples (8.75 rad/s) in the 20 to 45 degree band. Script: a1_demand.py.

C3: Basis A exceeds basis D by a factor 1.41 (1.4 m/s) and 1.42 (1.6 m/s) on the 95th-percentile extension peak, and the excess is not a few bad strides: at 1.6 m/s 193 of 1038 stride-limbs (18.6 %) from 11 of 17 subjects exceed D's maximum; the five largest A peaks at 1.6 m/s are all one subject's (AB15, left). Script: a1_demand.py.

C4: With adr-0009 as written (T_rep = T_cont for an entry with a gear stage), every integrated geared actuator in the catalog fails a closable walking row on both bases at every fixed external ratio from 0.2 to 150: the best is the AKE90-8 at 2.5:1 with u = 2.14 (A) and 1.24 (D), 2.00 and 1.15 with a lossless stage; the AKH70-48 has 9.42 and 5.32, the AKH70-16 9.07 and 5.12. A ratio that may vary with knee angle (any one-degree-of-freedom linkage), lossless and with the inertia torque left out, still leaves the AKE90-8 at 1.86 (A) and 1.06 (D) and the AKH70s above 4.4. Script: a2_screen.py (columns u_real, u_ideal, link).

C5: That result rests on the T_rep default, not on torque-speed physics, for one entry only: with T_rep set to the datasheet peak (a sensitivity, not adr-0009's rule) the AKE90-8 with a 2.5:1 stage has u = 0.98 (A) and 0.57 (D), and the AK10-9 V3 0.83 on D; the AKH70-48 and AKH70-16 still fail (3.14 / 1.77 and 3.02 / 1.71). Script: a2_screen.py (column Trep=peak).

C6: Frameless kits that pass every closable walking row at one fixed ratio with a 0.90-efficient stage: on basis A the RI115-PH (u 0.85 at N 21.9), the RO100 lite (0.90 at 29.5) and the RO100 standard (0.97 at 29.5); on basis D those and the RI100 (0.69 at 50.8), the RI85-PH (0.72 at 47.8) and the RO80 lite (0.95 at 53.9). The binding row is the envelope row in every case. The RI70 fails at its best ratio (2.36 A, 1.32 D). Script: a2_screen.py.

C7: The legacy knee drive (RI70, 2 mm lead, 25 mm crank, N = 78.5) cannot follow walking on a 48 V bus: it needs 591 (p95) to 687 rad/s at the motor against a no-load speed of 410 rad/s. Script: a5_a6_checks.py (legacy line).

C8: No catalog body that passes the walking rows fits on the knee axis at t = 5 mm, even bare (no housing, bearing or reducer): RI85-PH margin 4.14 mm, RO80 lite 2.99, RI100 -4.95, RO100 lite -7.13, RI115-PH -11.33; the integrated modules: AKH70-48 -11.70, AKH70-16 -4.95, AKE90-8 -8.36, AK10-9 -8.19, AKE80-8 +3.15. The largest bare disc about the knee axis at t = 5 mm is 39.5 mm in radius at 40 mm width and 30.5 mm at 60 mm width. Only the RI70 (9.00 mm) fits, and it fails C6. Script: a3_knee_fit.py (oracle union of thigh_R and shank_R at the zero pose).

C9: The knee's fall stroke leaves little room for a hard part on the axis. Over the contact fan (30 degrees above the front of the knee to 30 degrees past the shank's front, at flexions 0 to 140 degrees) the room from the knee axis to the 5 mm inner shell is 49.75 mm on the centre ray and 45.0 mm for a 20 mm wide band, so with adr-0037's strokes the hard core's radius in the fan is at most 21.8 mm (17.0 band) at a 20 kN cap and 35.8 mm (31.0) at 40 kN, and no stroke fits at 10 kN (-5.2). A coaxial body that passes C6 has a radius of at least 42.5 mm, so approach A3 has no stroke home at any cap. The flexed-knee part of this rests on the stated swept-section rule in kneegeom.py, which is an assumption [est.]; at the zero pose the anterior ray reads 50.64 mm against 51.03 mm in data/falls/room.json. Script: a3_knee_fit.py.

C10: A screw in the thigh on a crank behind the knee passes on basis D with a catalog motor that fits: RI85-PH, housed 91 x 56 mm [est. allowances] on a trunnion 160 mm above the knee and 20 mm forward of the hip-knee line, 16 mm screw with a 4 mm lead, 34 mm crank at theta0 = 130 degrees: envelope 0.72, recurring peak 0.64, tail 0.48, thermal 0.44, screw life 0.81 over 5e7 strides, stairs 0.72 and sit-to-stand 0.48 (both [design] rows from literature); motor margin 9.1 mm with the housing's top at station 212 (92 mm below a 120 mm hip reserve); the screw tube keeps 7.2 mm and the rod end 12.5 mm at five flexions; nut force 2497 (p95) / 3079 N (max) against a static rating of 11.4 kN; stroke 63 mm; no part of it lies in C9's contact fan. The same drive fails basis A (envelope 1.37). Scripts: a4_lever.py, a4_thigh_fit.py.

C11: One crank does not hold its ratio over the whole joint range: in the C10 geometry N is 24.5 at full extension, 53.4 at 69 degrees, 29.8 at 120 degrees and 8.4 at 140 degrees, so the torque at T_rep falls from 237 N m at 60 degrees to 134 at 120 and 38 at 140, and the continuous torque at 140 degrees is 15 N m. Script: a4_lever.py.

C12: On basis A no screw-and-lever drive on the grid passes with a motor that fits in line: the best worst-row is 1.37 (RI85-PH), 1.35 (RI100) and 1.51 (RO80 lite); the RO100 lite and the RI115-PH, which pass A at a fixed ratio (C6), do not keep 5 mm in line anywhere on the grid (best 2.0 and 0.4 mm), and with the top 120 mm of the thigh reserved the RO100 lite fits only lying across the thigh at stations 180 to 190 and the RI115-PH nowhere. Scripts: a4_lever.py, a4_thigh_fit.py.

C13: Where a motor fits in the thigh with the top 120 mm reserved (centre stations, 5 mm kept): RI85-PH in line 150 to 320 mm, RI100 in line 150 to 200 and across 180 to 240, AKE90-8 across 180 to 260, AKH70-48 in line 170 to 310. Script: a4_thigh_fit.py.

C14: A tendon over a round knee pulley (A5) puts the loaded cable and pulley in the contact fan, so C9 bounds the pulley radius: at a 20 kN cap 21.8 mm, which makes the cable tension 5.6 kN (D) or 7.9 kN (A) at 1.5 x p95 before any preload; at a 40 kN cap 35.8 mm and 3.4 kN (D) or 4.8 kN (A). Script: a5_a6_checks.py.

C15: A strain-wave reducer of the knee's class (A6; one cited unit, CSG-25-50, stands in because the repo's reducer catalog has none) passes its repeated-peak limit on basis D only (u 0.95; 1.35 on A) and weighs 1.1 kg, so motor plus reducer is 1.51 kg before any housing, against 1.36 kg for the C10 drive's roll-up (0.70 kg of which is [est.]). Script: a5_a6_checks.py.
