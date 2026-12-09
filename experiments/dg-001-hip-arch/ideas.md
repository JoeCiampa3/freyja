# dg-001-hip-arch: ideas outside the goal

One paragraph each. Never pursued.

**A hip load-basis record.** adr-0009 D1 leaves "which cases a joint has, from what source, and which rows are admissible" to a load-basis record per joint; the elbow has one (0008), the
hip has none, and this goal's ticket stood in for it. The envelope row is set by the single largest stride of 988 (flexion 138.7 N m against a 95th percentile of 70.7 to 78.3), so
whether those strides are walking or artefacts of method A_filtered is worth a factor of about 1.8 in hip hardware. A record that screens the trials (or says they stand) would settle it.

**A gearbox of our own on a frameless kit.** The catalog's RI and RO kits have no output rating, so the scorer cannot see them. A purpose-built unit (a 100 mm class stator with a
roughly 20:1 two-stage or cycloidal reduction) is how a hip gets a unit shaped for its own torque-speed corner (about 210 N m at up to 6.2 rad/s at the hinge with adr-0009's factors).
That is a design project with its own bench, not a catalog selection.

**Bench T_rep for the AKE90-8.** Every two-unit layout in this goal closes or fails on the ratio T_rep / T_cont of that one unit. A fixture that cycles it at a hip-like duty and logs
winding and gear temperature and backlash growth is the cheapest experiment in the project per kilogram it could remove.

**The same sweep for the knee and the ankle.** `study_load.py sweep` reads any hinge of the export; the trials already hold the knee and ankle channels.
