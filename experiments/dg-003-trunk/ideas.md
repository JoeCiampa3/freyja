# dg-003-trunk: ideas outside the goal

One paragraph each. Never pursued.

**A pitch-holding trunk mode in the pipeline.** All three modes of `sim/scripts/retarget.py` leave `lsj_fe` constant, so the trunk pitches with the
pelvis and the flexion row is the rigid one. A fourth mode that holds the trunk's stride-mean pitch is a few lines beside `_counter_rotation`; its row
in the extract would settle the flexion sizing (this goal's model says 55 to 63 N m against 120).

**`fy envelope reserve` with authored poses.** The tool searches vertical modules at one height. A registry entry with a free axis per module (as
`trunkfit.Trunk.score` takes) would let the reservation on main be the one Joe places.

**The trunk frame conflict.** adr-0007 D9 places trunk parts by translating the zero-pose frames; adr-0040 D5 says they are placed in the frames posed
by the sculpt stance. The envelope tools and the workbench follow the first. One of the two records needs an amendment.

**The table's statistic in the extract.** `gait_extract.json` keeps stride-peak statistics only. A per-subject RMS of the mean curve per hinge would
make human comparisons (and adr-0009's thermal row) possible without an export.

**Arm swing.** The model's axial lumbosacral row is a tenth of the human value in the modes that cancel the pelvis's yaw, because the arms do not swing.
If the axial hinge is ever sized from gait, that has to be in.

**The JSON files hold `-Infinity`** (the cap excess of a module no cap covers), which strict JSON readers refuse. `trunkfit.dump` should write null.
