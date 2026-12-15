# Response to Athena review 2 (dg-006-spine-column-r2)

Review 2 at d05f677: 39 claims, 17 upheld, 19 weakened, 0 refuted, 3 untested.

1. **Twist ranking omitted the base joint.** Accepted; it was an error in `twist.py`. `likeness()` now counts every joint that twists. Base yaw is 4.97 deg RMS and 14.80 deg max over ten joints: worst of ten on both. The old nine-level 1.76 deg stays in the json under its own key. C22, C25 and C27 are rewritten; C25 no longer calls a single joint the worst. The recommendation changed: single twist joint at T9/10 for V1 (2.11 deg RMS, the most humanlike option buildable today), base yaw as the fallback. Two things stand against it and are stated: its drive torque (44.5 N m) was computed at the B design preload, not L2's carried preload, and T9/10 is the worst option on the rib 10 row (7.1 deg against 2.7).
2. **The lead fails the ticket as written.** Accepted. The spec and comparison now say that no column passes, that L2 is the least-bad route and is not ready to be modelled, and they name the rescues as levers that are Joe's: G2's wording, the junction share target, where the per-level stiffness lives, and the printed end-plate region with the outline wall rule. The same rows go into `docs/levers.md`.
3. **Hand-written G1 and G3.** Accepted. C34 and C35 say they are assessments, not checks. D6's tolerance table and the restring time were not done.
4. **Sourcing.** Not fixed; no primary source could be read in this environment. Reported as the run's main limit.
5. **C28 flare.** Accepted. The claim now carries the failure at T11/12, T12/L1, L1/2 and L2/3. The flare or bend radius that does fit is open.
6. **C30 resonance.** Accepted. The claim says the amplitudes are resonance-sensitive and gives the frequencies.
7. **C23.** The cross-maker angle factor is stated; one torque basis is kept.
8. **C36.** The rig plan no longer assumes the ring: the pivot alone comes first.
