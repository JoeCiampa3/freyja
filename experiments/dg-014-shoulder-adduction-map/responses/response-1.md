# Response to review 1 (dg-014-shoulder-adduction-map)

Review 1: 8 upheld, 11 weakened, 2 refuted. Every finding is taken; none is argued. Claim ids are unchanged.

## The two refuted claims

- C17 (the model's own contact). Athena is right: `upper_arm_right`'s parent is the thorax, MuJoCo filters parent and child, and the
  pair that sets the free line up to fe 145 is never tested. The claim was written from the forearm's contacts and called it the arm's.
  Restated around that fact. `treatments.py` now records `model_primitive_pairs` (the parent, the filter flag, and that there is no arm
  contact at fe 90, aa 47) and `adduction_map.py` gives the primitive line against the sculpt's forearm line (-11.3 to +48.5 degrees)
  beside the old comparison against the free line. T3a stays disproven, for a stronger reason.
- C20 (T2). Athena is right: T2 is T1's model and nothing reads the map, so `rom_sweep` still goes 96.9 mm into the body. The claim
  that T2 passes both disproof criteria is withdrawn. Restated: T2 is not cleared of the second criterion without a reader. Two readers
  are costed in `adduction_map.json#/treatments/rom_sweep_adduction_leg` and the draft record (D5): cap `rom_sweep` at the free line (the
  existing `check.sim.rom_reachable` would then fail for `shoulder_aa` unless changed), or leave `rom_sweep` and name that leg in a
  check. Neither was run on the repo's runner; that is said. The choice is Joe's; the draft takes the second.

## The weakened claims

| claim | finding | what changed |
|---|---|---|
| C1 | G1 not met as written: fetch-tool extraction, no start position, paper not checkable | Says "not met as written". A second separate fetch gave the same row; the Methods are silent on the zero and on passive or active; the "less 90" is stated as an assumption with its reason. Joe confirms the row on the page. The publisher's hosts are barred from this machine. |
| C2 | JARM 75 degree anchors omitted; Klopcar number rests on a wrong order | Anchors added (aa 74.0 at fe 20, 68.5 at fe 45, `#/joint/away_from_fe_90`). The Klopcar "at most 10" is dropped. |
| C3 | quoted the with-hand line at shared angles only | `contact_map.py` now runs the convergence test for three arms; the claim tabulates all three with the two misses (1.33 at fe -12.5 with the hand; 7.87 at fe 127.5 forearm) and says why a step cannot converge. |
| C4 | rule hinges on 0.04 mm; 38 mm peak in the wrong bin; "before any map" unverifiable | All three stated. "Before any map" is replaced by what the script does: the rule reads the zero pose and is called before any sweep. |
| C8 | constant 47.1 is an untagged extrapolation | Tagged [design]; C2's anchors cited as saying it is low at low flexion; both steps named. |
| C10 | numbers from the 4 mm with-hand run | Recomputed for the reference arm at 2 mm (`#/sensitivity_ier_elbow_reference_arm`). The 4 mm file is kept only as the failed-convergence record. |
| C11 | hard table up to 17 degrees under inside the step | Stated as "G3 not met" inside the one step interval, with the bound 17.6 (29.2 less 11.6), safe side, 2.5 degrees wide. |
| C12 | straight-arm depths; two tasks free at keep-out 145 | Keep-out grids at 120 and 145 mm added (`data/keepout120`, `data/keepout145`, `#/keepout_sensitivity`); the two tasks that become free are named; the straight-arm point is answered from C10 (upper arm touches first at fe 52 to 62). |
| C13 | depends on the keep-out | Same grids: 70 points and 13.2 mm at 120; 46 and 7.9 mm at 145. |
| C19 | measured against its own input; contacts off not stated | Now also against the computed line (0.66 static, 1.13 in the sweep); contacts off stated. |
| C21 | label printed over the caption | Label moved; figure regenerated. |

C14 was upheld; it gains the keep-out numbers too (30.9 and 27.9 degrees), because Athena computed them and they belong with the claim.

## Missing from the package

Athena noted that the package had no draft of record 0043, no sheet edit and no recommendation, so the goal's own deliverable could
not be checked. `package/0043-shoulder-adduction.md` is the draft (status proposed). The report with costs is P4's and stays outside
the package by the charter.

## Not changed

- The keep-out stays at 95 mm. Moving it because the dip below zero looks odd would be tuning toward a result. The sensitivity is
  carried instead.
- The hand stays out of the reference arm (C5 upheld).
- No gate was loosened. G1 and G3 are reported as not met where they are not met.

## Reruns

`contact_map.py`: spacing2, fine, finer regenerated with the three-arm convergence and reference-arm sensitivity blocks; keepout120 and
keepout145 are new. `adduction_map.py` and `treatments.py` rerun. Tests: 18 passed.
