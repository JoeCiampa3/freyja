# Athena review 1: dg-008-spine-drive (commit e5a73b0c483a09df6ceab13f906119ef3e522ddd)

## What was rerun

- `vendor.py --check` ok. `loads.py`, `twist_loads.py`, `interface.py`, `routes.py`, `score.py`: all outputs and `score.md` byte-identical. 16 tests pass.
- `room.py` cannot run from the package: `trimesh` absent, `inputs/meshes/` absent, and it imports `meshlib` and reads `detail.json` / `twist_choice.json` from `experiments/dg-007-spine-column-r3/`, which the export does not contain. The ticket says to vendor other-goal code before this round. No bone, rib or hip clearance in C11 or C22 was reproduced.
- What I could check of room: `room.py`'s analytic solids (with a stub `meshlib`), S1 frame and the skin OBJ. My module-to-module clearance is 3.0 / 2.1 mm against the package's 2.9 / 2.1 mm, so the reconstruction matches.

## Findings that matter most

1. **The side shaft that was fitted is not the side shaft that is specified.** `room.py` K: `side_shaft_d` 20, length 60, "no bearing size given, so none modelled". `interface.py` checks a 25 x 16 shaft on two 6905 (42 OD) at 30 mm span, and draft D2 says side = "same". Adding that pair to the D3 pose (fb 0/65 span 30, side 20/125): clearance to the forward-back module -0.0 mm, to the inner envelope -2.3 mm (outside). With a 12 mm span: 8.9 and 0.9 mm (below the package's own 2 mm criterion). No input sector, clamp hub or locking pin is in the room model. A 12 mm disc of R 47.4 on the fb shaft just outboard of a bearing (my placement) overlaps the side module by 5.1 mm.
2. **The link's own pull is missing from shaft and bearings.** C17 puts two strands of 1934 N (3.87 kN) on an input sector of the same shaft. Added to 6307 N (90 deg to aligned): 7.4 to 10.2 kN, 6905 static factor 1.23 to 0.89, not 1.44. At the rated load the taut strand is 5.57 kN: 1.08 to 0.77. The shaft stays under allowable (about 0.8) on the package's mid-span model; an outboard input sector would add a cantilever that was not analysed.
3. **Side axis: the tendon is the fuse.** One side tendon, 8340 N x 33.35 mm = 278 N m. The hub "slips" at 390 N m. S7 was computed for forward-back only; D6 ("the tendon is never the fuse") is false for side.
4. **S3 as the ticket words it is not done.** "Cable life at walking cycles": no walking cycle count exists anywhere in the package, and `data/duty.json`, which the proposal's S3 bar cites, does not exist. Link-cable and idler life are not assessed at all.
5. **S1(a) was never scored.** The bar is "no strand slack over every recurring sample". Frictionless recurring holds and moves already slacken the opposite side tendon in 16 of 52 rows, including 4 of 6 walk rows (walk p95 918 N against 2 x 300 N preload). `score.py` hardcodes `no_strand_slack_by_preload_rule: True` (that flag is about the link only) and, for twist, `carries_loads_x1_5: True`. At bound pivot friction the link strands go slack too: F/2 1965 N against P 1934 (fb), 2037 against 1718 (side).
6. **Compliance is excluded from "lost motion".** The L_max formula counts friction windup only (hence "no limit" at zero idlers). Elastic give F L / (2 EA): about 0.54 mm at 223 mm forward-back (bar 0.029 mm); about 3 mm, several degrees of twist, at 2687 mm (bar 0.20 deg). This follows the proposal's S1(b) definition, fixed up front, but "open cable to 2.7 m" must not be read as a stiffness result. The budget is also fully spent by the link: zero is left for reducer backlash and coupling.
7. **Frozen item.** The ticket freezes the twist joint as two 6905 on 25 x 16. The twist room study used dg-007's two 6805 in a 43 mm sleeve (`room.json` `twist.notes`), and no claim or the draft record says so.

## Other checks

- C7: `twist_loads.json` also holds the as-built case (`carry = joint`, twist made at T8/9): all holds 26.2 N m (box), 25.3 (line). The headline 30.2 uses `carry = thorax`, which the script's own docstring says is not the built spine.
- C9: record 0049 peak speeds (2.29 fb, 1.19 side rad/s; in `constants.json`, unused by any script) give about 2.23 and 0.90 rad/s at the shafts, against 1.81 and 0.78.
- C21: the links are Dyneema DM20; the creep rate applied is SK78 (0.033 %/month). `sources.json` `dyneema_creep_dm20`: under 0.3 % total, equated to 25 years at room temperature (load not captured). The preload strain is about 0.34 %.
- C23: `shaft_at_allowable` divides the rated torque 252.8 N m by a stress ratio computed at 240.3 N m. Correct value about 326 N m, not 343.
- C22: "The measured chest run is 319 mm" is the route from the pelvis shaft (`motor_zones.from_mm` = [-6, 917.7, 0]) up to a chest point. No chest-motor-to-T8/9 route was measured. Draft D2 "50 (30 to 60 fits)": R 60 overlaps the indicative chest roll unit by 0.7 mm.
- C18: links use nominal pivot friction even in the "bound" column. Rescaled to bound pivot friction (approximate, L proportional to 1/F), 4 idlers: 209 mm fb, 128.0 mm side, against 128.6 mm needed for the abdomen.
- Not verifiable here: adr-0056's 24.99 mm friction radius and 0.05 / 0.20 deg bars (branch not in the export); every `fetch-summary` value.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun identical: 3148 / 3675 / 3931 N, x1.5 5292 / 5569; F = T_back - 0.57 T_front form checked. |
| C2 | upheld | Rerun identical: 66.5 N m and 65.7 N m cases, all six forces. |
| C3 | weakened | 17 % and 63 % reproduce; the friction arm exceeds the side lever at six levels (T9/10 to L2/3), not five. |
| C4 | upheld | Rerun identical; total 58.8 mm matches round 3's 38.4 deg at 87.7 mm (the split differs by the stretch offset). |
| C5 | weakened | 152 rows confirmed left out, but bending with a T8/9 twist, which the built column can do, is then in no bend load case. The 10157 N artefact is not reproducible from the package. |
| C6 | upheld | Rerun identical: 1893 / 2390 N, 918 / 1080 N, shaft torques 86 / 109 and 31 / 36 N m. No cycle count, though. |
| C7 | weakened | 30.2 reproduces (mujoco rerun identical) but is the thorax-carried axis; the as-built joint-carried holds give 26.2 N m. |
| C8 | upheld | Rerun identical: 1.26 rad/s, 9.24 N m, 12.0 W; walking 8.13 / 9.91 labelled a bound. |
| C9 | weakened | Torques and strokes reproduce; shaft speeds are about 19 % and 13 % under record 0049's peak speeds, and power uses the empty-handed unfactored force only. |
| C10 | upheld | Rerun identical: 322 / 489, 163 / 268 N m. |
| C11 | refuted | Side shaft fitted as 20 x 60 with no bearings; with the specified 25 shaft and two 6905 at 30 mm it touches the fb module and is 2.3 mm outside the envelope. No input sector or hub modelled; room.py not rerunnable. |
| C12 | refuted | Arithmetic reproduces, but omits the 3.87 kN link preload on the same shaft: 6905 factor 0.89 to 1.23, not 1.44, so "needs C0 4730 N" is wrong for the linked design D4 requires. |
| C13 | upheld | Rerun identical: 3.76 (3.60), 2.56 (2.05), 4.15, 4.49; cable counts 3 / 2 check. |
| C14 | weakened | Numbers reproduce, but set A's fC 0.905 is dropped, the worse front step (D/d 12.9, 7550 to 25900 bends) is omitted from the claim, only two radii pairs were fitted, and walking cycles are absent. |
| C15 | upheld | r(1 - cos) gives 19.65 and 10.78 mm; even with the offset split both exceed 1 mm. |
| C16 | upheld | 0.0293/45.4 and 0.0186/33.35 rad give 2.2 and 1.9 arcmin. |
| C17 | weakened | Holds at nominal friction only: at bound recurring load strands slacken and factors are 3.98 and 3.84 (< 4); at rated load about 2.8. |
| C18 | weakened | Table reproduces, but a 45 deg conduit at expected friction (145 mm) does reach 129 mm forward-back; at bound pivot friction side reaches 128.0 against 128.6 mm; compliance excluded; idlers not placed or cleared. |
| C19 | weakened | 8.85 is the bound at 90 deg; nominal is 4.4, and an R 75 input at 45 deg nominal (397 mm) passes. The bound-case failure holds. A route on the pivot line changes length under 0.5 mm, so "must be a conduit" is not shown. |
| C20 | upheld | Rerun identical: 0.995/0.973, 0.990/0.948, 0.849/0.722; idler loss extrapolated from 33 N or less, conduit mu unsourced. |
| C21 | refuted | SK78 creep rate applied to DM20 links; the package's own DM20 entry (< 0.3 % in about 25 years) is below the 0.34 % preload strain. D5's "ruled out by creep" falls with it. |
| C22 | weakened | Forces and reach reproduce; "measured chest run 319 mm" is false (pelvis-to-chest route); clearances not rerunnable and built on 6805 bearings against the frozen 6905. |
| C23 | refuted | Shaft reaches allowable at about 326 N m, not 343; the side tendon breaks at 278 N m, below the 390 N m hub, so the tendon is the weak point on side. |
| C24 | refuted | Bearings (1.44, or lower with the link) and tendons fail at x1.5, twist "carries" is hardcoded with parts unsized, side strands go slack (S1a unscored), side fall order fails. The ticket's Promising wording is not met. |
