# Fix helper notes

Every change was made in the generator script, then rerun. No margin number changed (all 42 options compared before and after).

## Findings to carry on

- **34 of 42 options pass on load, but only 4 of those have a checked fit:** `pitch.ak10v3-bowden`, `pitch.ake90-bowden`, `roll.ake90-bowden`, `knee.ri85-screw4`. 12 options do not fit; 10 of the 12 pass on load.
- **"Checked" covers the motor and its cables or housing only**, not drums, mounts or driver boards. Each `fit_source` says so.
- **The score's coverage now reads 15 of 15 files with a passing option because `passes` is load only.** No elbow option and no yaw option has both load and room.
- The leg notes say no joint contact force was vendored. The struct helper found the ground force in the vendored data (`vendor/dg-002-knee/data/knee_trials_1p4.npy`): 985 N peak, 1.55 body weights. Joint contact force itself is still missing.
- **Large spine wheels, not decided here.** `bodyplan/derived/level0.json` gives the pelvis an inner box of 97.75 mm high, 318.43 and 194.62 mm wide. A full 212 mm disc (`spine-fe.ake90-cable5`) is larger than both the height and the depth;
  a full 204 mm disc (`spine-lat.ake90-cable5`) is larger than the height. That is a bounding box outside this package, and a sector could replace the disc, so both stay `not-placed`. A real room check should come next.

## Changes by item

1. **Load and room split** (`arm_build.py`, `leg_build.py`, `trunk_rows.py`). Every option has `fit_state`; `fits-checked` has `fit_source`, `does-not-fit` has `fit_miss`; `miss` now holds load misses only.
   - `passes` false to true, `does-not-fit`: `elbow.ri30-screw`, `elbow.k044050-screw`, `elbow.eci30-gp32s`, `pitch.ak10v3-direct`, `pitch.ake90-direct`, `yaw.k032100-gp32`; and, because load only applies everywhere, the leg's
     `hip1.2xake90-cable`, `hip2.ake90-cable-turn15`, `hiprot.ake90-ple080`, `hiprot.ak10v3-cable6`.
   - `does-not-fit` and still failing on load: `pitch.ake80-direct`, `yaw.ak45-36`.
   - `fits-checked`: `pitch.ak10v3-bowden`, `pitch.ake90-bowden`, `pitch.ak80-8-bowden` (fails load), `roll.ake90-bowden` (`data/shoulder/packaging.json`); `yaw.ri30-gp32` (fails speed; `arm_checks.json`, 12.1 mm to spare); `knee.ri85-screw4` (vendored `a4_lever.json`, 14.4 mm).
   - `hip2.ake90-cable-turn15` is `does-not-fit` through its partner: it exists only beside the two-unit axis 1, which is 4.4 mm short.
   - `thorax.pitch.ak80-8-bowden.motor` note: said no search placed it; `packaging.json` does. Corrected.
   - `roll.ak60-39-bowden` and `roll.akh70-16-bowden` stay `not-placed`: each has a place alone, but pitch was only searched beside the AKE90-8.
   - `knee.ri85-screw5` and both ankles stay `not-placed`: crank, nut or carrier changed since the earlier fit.
   - Everything else is `not-placed`.
2. **Encoders.** `thorax.joint-encoders` 9 to 3 (locked thoracic joint); `pelvis.joint-encoders` 9 to 3 (lumbosacral joint). Shoulder and hip rows kept. `DOUBLE_COUNTED` in `build_common.py` emptied, so the Harmonia rows now include the shoulder and hip rows.
3. **Twist sector.** `thorax.spine-twist-sector` taken out of the three twist sets; each drivetrain text says it is common.
4. `abdomen.spine-tendons`: volume 0.041 l to 0, mass kept; the source now points at the mass. `build_list.py` prints zero volume as "no room of its own".
5. `thorax.clavicle-fall-sweep`: note names the 0.19 l a side overlap. Number unchanged.
6. **Rotor sensor rows added**, 0.0015 l and 3 g each, in each option's `driver` list: `thigh.hiprotple.rotor-encoder`, `thorax.pitch.ake90-bowden.rotor-encoder` (2), `thorax.pitch.ake90-direct.rotor-encoder` (2), `thorax.roll.ake90-bowden.rotor-encoder` (2),
   `pelvis.fe-b-rotor-encoder`, `pelvis.fe-c-rotor-encoder` (2), `pelvis.lat-c-rotor-encoder`, `thorax.twist-c-rotor-encoder`.
7. `shank.ankle3.driver`, `shank.ankle4.driver`: `range` is per board; the shared-board case gives each kit's share.
8. `foot.frame` removed; its blocker text is in `foot.struct-frame`'s note. `foot.toe-hinge` and `foot.load-cells` now point at `foot.struct-frame`.
9. `pelvis.hip1.*` and `pelvis.hip1x2.*` drum, wheel, rope, drum-bearing: `in_harmonia` "no" to "volume-only", with a note naming the 0.6 l `cable-stages` lump.
10. `neck.ak45-36`: note says it is a 24 V unit and that the supply for three neck motors is not sized. The yaw option has no converter row to copy.
11. See the ground force line above.
12. `tenant_map()`: `waist-link` maps to `abdomen.struct-waist-link`, `torque-box` to `pelvis.struct-frame`. Nothing is left under `waiting`.

## Build scripts

- `build_list.py`: load and room are separate columns.
- `build_figures.py`: striped bars do not fit; a room column was added. In the body picture, rooms kept for v2 and the parked ball-and-socket row are "set aside": out of the part count, the share and the colour. The legend says so.
- `build_decisions.py`: "live" now means passes on load and is not `does-not-fit`, because `passes` lost its room meaning.

## Now out of date in the other notes (not edited)

- `notes/arm.md` and `notes/build.md`: `passes` as load and room. `notes/build.md`: the double counts, the missing rotor sensors, the `range` and `in_harmonia` remarks, the missing struct rows.
- `notes/trunk.md`: twist set totals (each 0.085 l and 0.115 kg lower without the sector) and the encoder and tendon shares in "What Harmonia does not carry".
