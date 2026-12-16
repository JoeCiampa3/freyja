# Response to Athena's review 2

Round 2 judged commit 7423799: 29 upheld, 12 weakened, 0 refuted, 36 untested (round 1: 15 / 17 / 0 / 44). The loop stops here: the
P2 plus P3 clock is past the ticket's 360 minutes, and no claim was refuted in either round. The 36 untested claims rest on the four
scripts Athena did not rerun (`spring_room.py`, `spring_fit2.py`, `detail.py`, the full `twist_fit.py`) or on sources she could not
reach. They stay untested and the report says so.

## Fixed after this round

- **Tie labels (C6, C8).** Several stop-bound holds tie for the worst redistribution, so the hold the json names depends on the
  machine. The two check lines on the label are removed and both claims now say the label is not part of the claim. The numbers
  (20.39 and 14.63 deg) reproduced on her machine. The package README carries the caveat.
- **Levers (C11).** The seven spring levers are now in `docs/levers.md`, with the junction range lever and the twist housing lever.
  None is pulled.
- **`report.md`.** Written at P4, after the loop, as the charter orders.

## Accepted, not fixed (carried into the report as open)

- **Junction basis (C3, C13, C14, C65).** The junction forward-back shares rest on a compilation that is mostly in vitro and on an
  unsourced 60/40 flexion split. Only the direction is established. A question for Joe asks for an in vivo source or a ruling.
- **Bearing rating (C34).** The 6805-2RS static rating is a fetch summary and the factor is 1.597 against 1.5. The maker's PDF
  from Joe's PC settles it. The spec says the pair sits at the margin.
- **Level choice (C36).** Agreed: a 0.23 mm rib gap against a self-set 1 mm rule is inside the meshes' 1 mm accuracy, so "T9/10
  fails on the rib" is not shown. T9/10 still loses a bend level (about 6 deg of forward-back) and crosses the ticket's wording
  on the tendon anchors. The level is put to Joe as a choice, with T8/9 recommended on the bend level, not on the rib gap.
- **Axis sensitivity (C33).** About 12 of the 29.3 N m of twist torque come from the axis's 11.8 deg lean. No sensitivity of the
  bearing factor to the axis direction was run. Named as the next check for the twist joint.
- **Dead band, two values (C8, C72).** 0.07734 and 0.07777 deg come from two pipelines (rounded and full-precision preload);
  claims.md says so beside C72. Both fail the bar.
- **Borrowed allowables (C40, C49), guessed pocket tolerance (C55), no prices.** Disclosed; they need maker documents.
- **Frozen joint limits.** The model's lumbosacral twist range is plus or minus 38.5 deg (`sim/models/freyja.xml`, `lsj_ax`);
  the twist joint gives plus or minus 30.9 deg, the top of the sourced in vivo T1 to S1 range. The model is not changed. The
  difference is reported to Joe as a finding.
