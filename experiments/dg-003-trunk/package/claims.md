# dg-003-trunk: claims

Numbered claims, one per line, `C<n>:` first. Each names the script in this directory that reproduces it and the number it produces.

How to run (from the repo root, with the repo's `.venv`): the placement scripts need the three trunk caches `data/envelope/cache/{thorax,abdomen,pelvis}.npz`
(included in this package). `python experiments/dg-003-trunk/package/run_b1.py` takes 20 s. `search.py fields` (6 minutes) must run before `search.py s1`,
`search.py s2` (10 s each), `run_candidates.py` (8 minutes, 4 processes) and `run_tube.py` (2 minutes). `modes.py` takes 15 s and needs nothing else.
`python -m pytest experiments/dg-003-trunk/tests -q` runs the 14 tests in 10 s. Every number below is also in the named JSON file under `package/data/`.

Frame of every position: the "oracle" frame, x anterior from the mesh hip line, y left, z up from the zero-pose CJC plane, mm. Thorax band z 0 to -330.03,
abdomen to -457.61, pelvis to -555.67. A module is a cylinder of diameter 90 mm and length 81.5 mm (`data/envelope/reservations.yaml`), judged by
`tools/envelope/oracle.clearance_union` sampled at 1 mm.

## Spine reservation (ticket scorer B)

C1: The harness reproduces the committed numbers it must: inner volumes 14.4780 / 4.0228 / 5.1244 l (thorax / abdomen / pelvis), the corridor column 70.0 mm at d = -5 mm, and the committed placements' least skin distance 17.92 mm (pelvis; committed search margin 17.0) and 14.24 mm (thorax; 13.5). Script `run_b1.py`, file `data/b1_baseline.json`, key `checks`.

C2: The committed thorax placement (`data/envelope/reserved/thorax.yaml`) fails the ticket's gate 3: module 2 is 0.20 mm inside the shoulder's axial channel of adr-0025 D8(a) (the capsule from the SJC 60 mm medially along the clavicle member, radius R_B = 28.55 mm) and module 3 is 0.39 mm outside it; the gate asks 5 mm. The committed pelvis placement passes gates 1 to 3 (least skin margin 17.92 mm, least pair gap 6.75 mm). Script `run_b1.py`, file `data/b1_baseline.json`, key `placements`.

C3: With the axis direction free, three modules fit in the thorax with a least skin margin of 47.97 mm, against 14.24 mm for the committed thorax placement: one module on the midline at (28.44, 0, -227.5) and a mirrored pair at (3.94, +-43.57, -134.0), all three axes lateral (y). Least pair gap 5.64 mm, least distance to the shoulder channel 28.94 mm, clavicle member radius untouched (13.36 mm), rest density of the thorax 1.043 kg/l. Script `run_candidates.py`, file `data/candidates.json`, name `S1 thorax mid + thorax pair, axes y/y [g2_lumbar_tube]`.

C4: Every scored arrangement with a module in the pelvis leaves the rest of the pelvis between 1.695 and 1.844 kg/l, above the ticket's 1.5 kg/l [design]; the pelvis with no module at all is at 1.852 kg/l. So no arrangement that uses the pelvis is "promising" by the ticket, and the threshold cannot tell a pelvis with modules from one without. Script `run_candidates.py`, file `data/candidates.json`, key `s2_density` of each candidate.

C5: A free tube of 28 mm radius [design] along the whole sculpt-stance joint line (LJC to CJC, adr-0040) excludes every mirror-symmetric all-thorax arrangement in the search. The all-thorax best falls from 47.97 mm with no thorax tube to 25.65 mm (modules only clear of the line), 17.72 mm (8 mm tube), 13.72 mm (12 mm), 9.72 mm (16 mm), and nothing at 20 mm or more. Script `run_tube.py`, file `data/tube_trade.json`.

C6: With that 28 mm tube kept free over the whole line, the best arrangement found is a thorax pair either side of the line at (11.44, +-74.07, -136.5) and one module on the pelvis midline at (19.94, 0, -509.0), lateral axes: least skin margin 28.34 mm, 6.20 mm from the shoulder channel, free column 54.0 mm. Script `run_candidates.py`, file `data/candidates.json`, name `S1 pelvis mid + thorax pair, axes y/y [g3_full_tube]`.

C7: The shell alone limits a tube on the lumbar part of the joint line (LJC to TJC) to 28.33 mm radius, binding at the back of the waist at (-21.3, 0, -401.8); with the joint line predicted for adr-0047's HJC x (43.47 mm) it is 34.26 mm. `Trunk.stack_for` reproduces the committed line to 0.001 mm at the snapshot's HJC x. Script `run_b1.py` (`checks.tube_no_modules`), `trunkfit.Trunk.tube` and `stack_for`, test `test_stack_construction_reproduces_the_committed_sculpt_stance`.

C8: The abdomen can hold one module at most by mass (two weigh 2.8 kg against its sheet mass of 2.665 kg). One on the midline fits with 37.70 mm of margin but lies on the lumbar joint line (tube radius -0.7 mm); with the 28 mm lumbar tube kept, 12.16 mm. Script `run_candidates.py`, file `data/candidates.json`, names starting `S1 abdomen mid`.

C9: A module pair coaxial with the model's lateral axis through the sculpt-stance LJC does not fit: it passes 12.50 mm through the skin; with adr-0047's HJC x (predicted) it still passes 0.23 mm through, 5.23 mm short of the 5 mm shell. Script `run_candidates.py`, file `data/candidates.json`, names starting `joint-coaxial`.

C10: The breast cap [design] and the clavicle member radius never bind on a best arrangement: for every body family the search returns the same arrangement with and without those two gates (rows `[g0_ticket]` and `[g1_cap_member]` of `data/candidates.json` are equal), the largest cap excess of any polished module in that file is -18.8 mm (behind the cap), and one row alone loses member radius (12.43 mm, above the 8.68 mm floor). In the tube trade of C5 the cap comes closest, -4.8 mm at the 16 mm tube. Script `run_candidates.py`, `run_tube.py`.

C11: Three vertical modules fit in the pelvis clear of the lumbosacral joint by 28.71 mm with the side pair behind the hips: midline module at (41.94, 0, -498.5), pair at (-21.56, +-71.07, -514.5), least skin margin 17.89 mm (the committed pelvis placement: 17.92 mm, 20.95 mm from the joint line, its pair at x = +29.09, y = +-84). With adr-0047's joint line (predicted) the clearance to the line drops to 15.33 mm. Script `run_candidates.py`, file `data/candidates.json`, name `S1 pelvis mid + pelvis pair, axes z/z [g2_lumbar_tube]`.

## Trunk modes (ticket scorer A; all model results on the retargeted Camargo strides, method A_filtered)

C12: `modes.py` reproduces the pipeline: its rigid-mode torques match the exported pipeline torques to 1.3e-5 N m at most over 1285 strides x 100 frames x 5 hinges, and the hip goal's counter_rotate hinge angles run through it match the hip goal's exported torques to 0.0031 N m at most. Script `modes.py`, file `data/modes.json`, key `checks`.

C13: Peak lumbosacral torque (95th percentile over strides of the stride's peak, N m) at 1.6 m/s, flexion / lateral / axial: rigid 119.4 / 113.3 / 21.4; the pipeline's counter_rotate 120.0 / 22.1 / 2.0; sagittal (flexion hinge holds the trunk's pitch, the other two rigid) 55.4 / 113.8 / 21.5; level (all three hinges hold the trunk's orientation) 55.5 / 22.7 / 2.1. At 1.4 m/s: rigid 97.0 / 94.7 / 17.8; level 54.0 / 19.0 / 1.9. Script `modes.py`, file `data/modes.json`, key `modes.<mode>.<speed>.<hinge>.peak_p95_nm`.

C14: The rigid mode's flexion torque is mostly the trunk's reaction to pelvis motion: at 1.4 m/s the stride-peak p95 is 31.5 N m from gravity alone at each frame's orientation (mean 18.7 N m), 56.8 N m with the pelvis's linear acceleration added, 97.0 N m with its rotation added; at 1.6 m/s 29.8, 58.8 and 119.4 N m. Script `modes.py`, file `data/modes.json`, key `rigid_terms`.

C15: Against adr-0009 D4 with one AKH70-48 directly on each hinge and T_rep defaulted to the continuous rating (74 N m, adr-0009 D6), the recurring-peak utilisation u = 1.5 x p95 / 74 at 1.6 m/s is: rigid 2.42 / 2.30 / 0.43 (flexion / lateral / axial); counter_rotate 2.43 / 0.45 / 0.04; level 1.13 / 0.46 / 0.04. No mode passes on the flexion hinge. The tail row (maximum / 222 N m) is at most 0.77 and the thermal row (1.25 x RMS / 74) at most 0.74 in every mode. Script `modes.py`, file `data/modes.json`, key `modes.<mode>.1.6.<hinge>.akh70_48`.

C16: The ticket's own Promising A test (1.5 x p95 against the PEAK torque, 222 N m) is passed by every mode (largest 0.82 over all modes and speeds; 0.81 for rigid flexion at 1.6 m/s) and is looser than adr-0009's rule by the factor 3; the level mode's p95 hinge speeds at 1.6 m/s are 1.09 / 1.61 / 1.66 rad/s against the rated 2.93 rad/s. Script `modes.py`, keys `ticket_peak` and `speed_peak_p95_rad_s`.

C17: If flexion and lateral bending are shared by two equal actuators through a unit differential (each carries (tau_fe +- tau_lat) / 2; an illustration of adr-0009 D2, not adr-0035's map), each AKH70-48 sits at u = 0.68 and 0.65 in the level mode at 1.6 m/s (tail 0.24, thermal 0.20, p95 speed 2.14 rad/s), at 1.31 and 1.21 under counter_rotate, and at 2.02 and 2.08 rigid. Script `modes.py`, file `data/modes.json`, keys `modes.<mode>.1.6.diff_a` and `diff_b`.

C18: In the level mode the hinge angles stay inside the model's ranges on all 1285 strides: flexion -20.8 to -3.8 deg (range -40.0 to 69.9), lateral -8.4 to 10.6 (+-36.3), axial -17.1 to 13.5 (+-38.5). Script `modes.py`, keys `angle_min_deg`, `angle_max_deg`.

C19: The level mode's lateral RMS torque (7.4 N m at 1.4 m/s, 7.7 at 1.6) lies at the published human value and the rigid mode's (36.1 and 43.6 N m) is four to six times it: Sibson et al. 2024 (Sci. Rep. 14:234, Table 4, five adults, top-down inverse dynamics) give L5/S1 lateral-bending RMS moments of 0.007 and 0.009 body weight x height at 1.35 and 1.65 m/s, which is 7.6 and 9.7 N m at Freyja's 64.935 kg and 1.70 m. The same table's flexion RMS (0.011 and 0.012, 11.9 and 13.0 N m) compares with the level mode's 23.0 and 22.6 N m, of which 19.0 and 17.6 N m is the mean (the standing posture's offset). The source values were read through a web fetch of the PMC page and are not checked against the PDF. Script `modes.py` for the model side, keys `rms_nm`, `mean_nm`.

C20: The lumbosacral rows do not depend on the hip's anterior-posterior position (adr-0047): the inverse dynamics of the bodies above the joint reads only the pelvis's motion and the hinge angles. In the placement results only the clearances to the lumbar joint line depend on it (C7, C11), through the predicted line. Script `modes.py` (`stride_series` sets no hip quantity), `trunkfit.Trunk.stack_for`.
