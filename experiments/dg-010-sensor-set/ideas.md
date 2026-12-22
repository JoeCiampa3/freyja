# dg-010-sensor-set: ideas outside the goal

One paragraph each. Never pursued.

**Drive boards against the battery.** The catalogue's small CAN FD drive boards top out near 44 to 51 V while the 13S pack is 54.6 V
full. Whoever picks the drives (rm.v1-joint-controllers) meets that first; it also decides which motor-side encoder Q2 really has.

**The 5 mm support margin.** The controller's CoP margin was chosen for a simulator with perfect state. This run suggests asking the
controller thread what the walk loses at 10 or 15 mm, which would make the encoder choice comfortable instead of marginal.

**I2C load cells without a converter.** The FX29's digital version might do without the converter boards if its update rate is
enough; the rate was not read.

**A five-port CAN FD interface for the Thor.** Needed by any set here; not surveyed.
