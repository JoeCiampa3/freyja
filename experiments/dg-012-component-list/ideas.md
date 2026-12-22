# dg-012-component-list: ideas outside the goal

One paragraph each. Never pursued.

**A power budget for the robot.** The repo has no table of what each consumer draws (drives by task, computer, sensors, converters).
Without it the battery size, the converter sizes and the power distribution rows are all estimates, and "how long must a charge last"
cannot be turned into watt-hours. A small Hephaestus brief could build it from the gait trials and the data sheets.

**One upper-arm concept for twist and elbow together.** The upper arm cannot hold a twist drive and an elbow drive in line. The two
were always sized separately. A Daedalus goal that treats them as one package (elbow motor in the forearm, twist in the chest by
cable, or a differential) would close the one segment where no option both carries the load and fits.

**Knee duty from the stairs trials.** The knee fails only because stairs are treated as a continuous load. A bounded-duration case
with a thermal model (adr-0009 D5(a) allows it) needs the stairs RMS under 56.5 to 60 % of peak to pass. The trials to measure that
are on Joe's PC.

**The fall and stumble loads.** Bone, pelvis and shoulder-mount sizes here use walking and motor-peak loads only. The fall caps
(hip, buttock, knee), a stumble case and a fatigue method for CFRP are missing and could move every section.

**A neck load basis.** If the neck moves in v1, it needs head mass, centre of mass and a motion case before any drive can be chosen;
the stand-in here is 6.54 N m.
