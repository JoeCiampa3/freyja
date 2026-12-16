# Response to review 1 (dg-007-spine-column-r3)

Review 1: 15 upheld, 17 weakened, 0 refuted, 44 untested.

1. **Reruns impossible (44 untested).** Accepted; my packaging fault. The referee's export drops other goals' files, and every script
   imported round 2's `spinelib` and `column` in place. Fixed: 15 round 2 files are vendored byte for byte under `package/r2/` with a
   manifest of source and copy hashes (`r2/MANIFEST.json`, `tests/test_r2_vendor.py`); every script goes through `scripts/r2path.py`.
   Proof: with every other goal's directory absent, the goal's tests pass on the system Python (1047 passed, 15 skipped: the
   source-hash half of the vendor test). No number in any data file changed. Claim C77 added.
2. **"In-vivo" basis partly in vitro (C2, C3, C13, C14, C65, C66).** Accepted. White and Panjabi's junction forward/back totals are now
   tagged `compilation` (representative, mostly in vitro), never `primary`; the basis is labelled "literature shares" with what each
   part rests on. The stop floor's size is stated as a range over the table's printed limits (0.95 to 11.79 deg at 75 deg lean); its
   direction holds on every basis.
3. **Twist G4 narrowed (C73, C75).** Accepted. G4 as the ticket writes it fails (housing 10.5 mm outside the bone outline; shaft inside
   the bodies for 7.0 of 77 mm; 12.25 mm into the canal). The reshaped-block reading passes and crosses the Negotiable item on fitted
   shapes; it is costed. Promising for the twist joint is now "not met as written".
4. **Bearing rating not sourced (C34).** Accepted; no maker PDF could be fetched. Stated in C73 and C75 and in the spec's open list.
5. **C41 label, C40 pad allowable, C55 guessed tolerance, C29 unsourced leaf limit.** Fixed in the scripts and claims as the review asked.
6. **Missing spec, comparison, report.** The spec and comparison are in the package now. The report is written after the last round.
7. **Levers not in `docs/levers.md` (C11).** They are added with the report (P4), as round 2 did; C11 states that.

Not answered: nothing is priced (C57), and spring life is not shown; both stay as stated.
