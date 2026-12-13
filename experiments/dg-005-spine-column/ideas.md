# dg-005-spine-column: ideas outside the goal

One paragraph each. Never pursued.

**A second back tendon that ends part-way up.** One tension times one lever cannot match a moment profile whose ratio runs from 0.40 to
0.80 (C13). A second tendon pair ending on L1 would give the lumbar levels and the junction their own tensions, and would also remove the
lost motion at a load reversal (C21). It is a second drive on the bending axis, which crosses the frozen "one actuator per axis", so it
was not scored. If Joe ever relaxes that item for the bending axis only, this is the first thing to try.

**Rerun the spine loads with the column's real range.** Record 0049's governing pose bends the model's spine 90 deg; the column from
T9/10 down gives 57.1 deg (C28). The missing 33 deg has to come from the hips, which changes the pose and so the moment. The 142.7 N m
was used as written here. A rerun of the bending rows with the trunk limited to the column's range would say whether the governing load
goes up or down. It belongs to the spine-loads work, not to this goal.

**Synthetic tendons.** A 4 mm steel 7x19 cable allows no pulley under 50 mm radius (25 d), which sets the input shaft torques in C31.
Vectran or Dyneema of the same strength bends tighter and would allow smaller pulleys and smaller flares, at the cost of creep and a
re-tension routine. Out of scope because it changes the actuation trade, which Harmonia owns.

**Crossed-cylinder crowns.** A crown with three radii, hardened and held to about 0.02 mm at the junction, is the hardest part to make
in the column. Two hardened dowel-like cylinders crossed at right angles (one sets bend, one sets side bend) would give two independent
radii from ground stock, with a rolling line contact in each. Different fore and aft radii would need a stepped or eccentric cylinder.
Not scored: it is a manufacturing route for the same mechanics, for the crown-manufacture question in the spec's open list.

**The column's shape as a load sensor.** Under load the split between the junction and the lumbar levels moves with the moment profile
(C13). With IMUs on the block and on L1, that split is measured, and with the tendon tension it gives an estimate of the load's size and
height without a force sensor. A controls idea; out of scope.

**Stops as the shape-setter, on purpose.** Since the stops set the shape under load anyway, their order of engagement could be designed:
choose strap slacks so the levels come onto their stops in a chosen sequence as the lean deepens, giving a repeatable curve at each
load. The ticket fixes the stop angles at the in-vivo ranges, so this was not explored.

**Pin geometry by commit in every design goal.** This run's level shapes came from mesh copies in the project files that turned out to be
older than the committed fit (C27). A design goal's ticket should name the commit and the generating command for any geometry it uses,
not a file copy. A process note for whoever writes the next ticket.
