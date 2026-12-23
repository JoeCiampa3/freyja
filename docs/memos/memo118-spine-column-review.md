STATE: base c5b33a26192b | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3820/3892 | dirty no (cloud, 4 CPUs; fy state ran with this memo staged)

# Memo 118: review of the spine column design (Daedalus dg-005-spine-column)

Prompt: the coordinator's dispatch of 2026-12-13 for Joe's request to hand the spine design doc to Daedalus: review it, pick holes in
it, verify it, tackle the unanswered parts, and write a report plus a spec Hephaestus can build the 3D spine model from. Daedalus on
Fable 5.2 in the cloud, Athena on Sonnet, three Opus subagents for the geometry script and the sourcing. Branch
`claude/project-thread-v3wjwm` from main at d3710c4. Ticket `docs/briefs/daedalus/dg-005-spine-column.md` (sha256 04957902058c).

Where things are: the spec is `experiments/dg-005-spine-column/package/spine-design-spec.md`; the full report with the referee's table is
`experiments/dg-005-spine-column/report.md`; the 31 numbered claims are `experiments/dg-005-spine-column/package/claims.md`.

## Decision summary

- **What it means for Freyja.** The idea of a spine made of separate vertebrae strung on cables, with one drive per axis and hard stops,
  holds up. Three things in the doc do not, and the spec replaces them. Nothing here is built or decided; it is a spec for the 3D model
  and a short list of calls for you.
- **Hole 1: the discs do not decide how the bend is shared along the spine once it carries load.** The doc assumed every level feels the
  same bending load. It does not: the top moving joint feels 40 % of what the bottom one feels. So the stops and the cable positions end
  up setting the curve. One level sits up to **4.7 deg** off its intended share (its whole range is 12.7 deg; the ticket's test allows a
  quarter of range, 3.2 deg), and the four upper joints together can end **8.9 deg** off on an 8.9 deg range.
- **Hole 2: rubber discs make the trunk nod.** Under the hardest forward bend the discs squash and the chest drops **7.3 to 7.8 deg**
  (the doc expected 2 to 3). The fix proposed: a small hardened steel dome rolling on a flat steel plate at each level in place of the
  rubber. Nod **2.0 to 2.4 deg**, and the cables need to squeeze the column with **1.2 kN** in place of 2.6 kN or more.
- **Hole 3: the forward-bend stops are in the wrong place.** A stop at the front rim of a vertebra would take up to **8.6 kN** through a
  gap of half a millimetre. A strap behind the joint does the same job at **1.07 kN** and is three times easier to adjust.
- **Other numbers that matter.**
  - Tendon force, back pair: **3100 N** (the doc: about 2900 N). Two 4 mm steel cables per tendon give a safety factor of 5.4; the doc's
    single 3 mm cable had 1.6.
  - The column bends forward **57 deg** in total; the load case we size against (record 0049) assumes the spine bends **90 deg**. The hips
    must supply the other 33 deg. The load was used as written.
  - With one drive for forward and back, there is **5.2 deg** of slack when the load changes direction, more than the 2.0 to 2.4 deg nod.
    This is not solved.
  - The lumbar mesh files in the project folder are up to **19.1 mm** out of date against the committed skeleton fit.
- **The referee.** Three rounds. Final: 26 of 31 claims upheld, 5 weakened, none refuted. The 5 rest on inputs I could not source.
- **Decisions for you**, each with my recommendation (detail in "Questions for Joe" below):
  1. Steel domes or rubber discs as the lead? **Domes in the model; try both on a one-level test rig.**
  2. Accept that the spine's curve changes with load, held inside limits by strap stops? **Yes.**
  3. Drive twist only at the upper three joints (6.6 deg each way)? **Yes for V1.** It means the twist input sits near the ribcage block.
  4. For walking, leave the bottom three joints free and let the upper three twist? **Yes**, and cap the gait's trunk twist to fit.
  5. Add a second tilt sensor (IMU) on L1? **Yes.**
- **What would change this.** The one-level rig (two printed vertebrae, one dome, about a day). If the dome's stiffness is not within
  20 % of the prediction, or it creeps sideways under 300 N, the lead goes back to rubber discs or to ball joints.

## Findings

1. **Under load, the stops and the cable positions set the spine's curve, not the discs.** The doc's sentence "through-cables put the
   same moment on every level" is true of the cable and not of the load. In record 0049's governing bend the moment is 57.7 N m at T9/10
   and 142.9 N m at L5/S1. I solved the column's shape in each of the record's single-axis holds with the drive holding the pose. Best
   layout found (back tendons just behind the lamina, 32.0 mm at the top to 43.4 mm at the bottom): worst level 4.69 deg off (L4/5,
   leaning 45 deg, arms hanging), junction up to 8.9 deg off, a level resting on a stop in 13 of 18 mid-range holds. With rubber discs
   matched for share: 6.15 to 6.37 deg. Five tendon layouts and three preloads were tried; none passes. Not an exhaustive search. Claims
   C2, C13.

2. **The doc's rubber discs cost 7.3 deg of nod and 2.6 kN of constant squeeze.** A disc soft enough to tilt squashes 6.33 mm under the
   tendon force. A disc hard enough not to must be squeezed with 2.6 to 3.9 kN at all times to stay in contact, which puts about 6.2 MPa
   on the printed vertebrae (PETG holds about 3.4 MPa long term; PA12-CF about 13). A set of hard discs that passes the ticket's tests
   does exist and is in the spec as the alternative (section 3.4). Claims C1, C3, C29.

3. **A hardened dome rolling on a flat plate does the disc's job without rubber.** Its stiffness is squeeze times dome radius: geometry,
   not material. Radii of 37 to 277 mm give each level its share. Nod 2.01 deg (PA12-CF) or 2.36 deg (PETG). Costs: nine hardened steel
   domes with three radii each, the upper four held to about 0.02 mm; contact pressure up to 1752 MPa (bearing steel's limit is 4200); it
   needs something to stop it sliding sideways (the facet pads). Claims C11, C12, C16, C17, C18.

4. **Flexion stops should be straps behind the joint.** Front rim: up to 8601 N, gap 0.41 to 0.54 mm at the upper joints. Strap: up to
   1070 N, slack 1.4 to 1.6 mm. Extension stops at the spinous processes work (up to 1306 N) but the fitted bones have gaps of 3 to 14 mm
   where 0.7 to 3.9 mm is needed, so 8 to 13 mm of fill goes between the processes at the upper four joints. That fill is 17 to 31 mm
   under the skin where the tips are 7 to 13 mm under it; the tips do not move. Claims C14, C30.

5. **Cables: six tendons and one looped spring cable, eight tubes per vertebra.** Two 4 mm 7x19 steel cables each at the back and front,
   one each side; the spring cable makes the 1.2 kN squeeze from one spring and one screw without loading any drive. Your 4-cable and
   2+2 patterns were checked: 4 leaves one back cable at a factor of 2.7; 2 on each side cannot bend the column (14.7 mm lever). Tube
   mouths: flare at most 8.3 mm long and 0.70 mm deep. Claims C15, C19, C20, C22.

6. **One universal joint per disc does not fit; drive twist at the upper three joints only (T9/10 to T11/12).** The smallest joint that carries the torque
   is 34 mm long and the smallest level pitch is 27.6 mm. Two joints and a slider fit the T9 to T12 run and drive 6.6 deg each way. The
   lower joints then pass the twist through their facets (377 to 1050 N each). Claims C6, C23.

7. **One drive for forward and back leaves slack when the load reverses.** A plain two-step pulley leaves 12 deg of lost motion. A
   shaped pulley and a sprung take-up leave 5.2 deg. Not solved; the spec proposes a standing bias tension and a rig test. Claim C21.

8. **Walking.** Three free joints at the bottom are needed (two give 6.9 deg of side bend; the gait model uses 7.8 to 8.9). The gait
   model also twists its base joint to a peak of 12.7 to 13.9 deg each way (p95 of strides; the median stride is 7.5 to 8.0), and the free
   lumbar joints are not driven in twist. With the upper three joints left free to twist under their drive, the column gives 6.6 deg each
   way under control, 12.1 deg counting all the slack in the lower joints: enough for the median stride, not for the widest ones. The sealed part must be held by
   the powered drives: clip-in blocks alone resist about 18 N m against 54.5 N m (p95) in walking. Claim C7.

9. **Sensing.** Three shaft encoders and one IMU on the block cannot tell where along the column the bend is; that moves the block 45 mm
   per 10 deg. Claim C8.

10. **The skeleton mesh copies in `/mnt/project-files/skeleton` are stale below L1**: 3.0, 7.6, 13.9 and 19.1 mm behind the committed
    `data/skeleton/spine_column.json` at L2 to L5. Level sizes in the spec are right; lumbar positions are first cuts. Hephaestus must
    regenerate the meshes from the committed fit before building. Claim C27.

## The numbers behind the claims

Everything is reproduced by three scripts under `experiments/dg-005-spine-column/package/scripts/` (`levels.py`, `audit.py`,
`candidates.py`) into `package/data/`; `package/data/tables.md` has the per-level tables. 24 tests under
`experiments/dg-005-spine-column/tests/` pass, including checks of the rolling-dome stiffness against exact geometry. The referee reran
the scripts in a clean copy each round and got byte-identical data.

Method limits: first-order statics, one axis at a time, rigid parts, small-angle rolling. The moment at each level is interpolated
between the model's two trunk joints. No dynamics, no combined axes (record 0049's corners add up to 12 %), no fall loads.

## Values I chose, and why

None was tuned toward a result; each is tagged `[design]` in the scripts.

| Value | Chosen | Why |
|---|---|---|
| Preload (constant squeeze) | 1200 N | A round first cut, about four times the weight carried above the column (287 N; 307 N with payload); 600 and 2400 N are reported beside it and move the worst level error to 5.65 and 4.09 deg |
| Dome insert diameter, flange | 18 mm, 24 mm | The largest that fits the smallest disc depth (29.3 mm) with a wall around it; sets the rolling travel (14 mm) and so the radii |
| Friction in the cable tubes | 0.1 | A lined tube; dry steel on steel (0.42, sourced) is reported beside it |
| Preload rise allowed over a full bend | 30 % | 10 % needs 92 mm of spring deflection; both are reported |
| Facet pad | 8 mm x 10 mm | Close to the facet patches in the fitted bones (7 x 8 to 7 x 11 mm) |
| Tube positions | 6 mm outside the disc edge (front, sides); 12 mm kept to the spinous tip | Room for a printed boss around a 4 mm cable; not optimised |
| Share test | +/-25 % of each level's range | The ticket's number, not mine |
| Rig pass bands | 20 % on stiffness, 0.5 deg on stops, 1.5 deg on level angles | My judgement of what a hand rig can read and a first-order model can promise; no source |

Unsourced inputs that a builder must confirm: the forward/back split of each lumbar level's range (Pearcy 1984, recalled, not read from
the paper); universal joint backlash (0.5 to 1.0 deg assumed) and the catalogue rows for joint sizes; the long-term strength of the
print (25 % of short-term assumed); the 4 mm cable's breaking load (scaled from the sourced 3 mm row).

## My mistakes

- Three hand estimates in the proposal were wrong: "about ten times" was 3.4 times; "about 10 deg of nod" was 7.25; one wall thickness.
  Corrected in the claims file.
- My first dome sizing rule ignored where the tendons sit, and my first scoring method could not tell one cable layout from another.
  Both were replaced before any claim was written; both are in the ledger.
- The referee caught that I had compared the dome against an unfairly weak disc set (round 1), and that one claim's text carried stale
  numbers. Fixed in round 1.
- The spec called the gait model's 12.7 deg walking twist a peak-to-peak figure; it is the peak each way. I found it while writing this
  memo, after the last referee round, and corrected the spec's section 9. The referee did not catch it and has not seen the fix.
- I logged times by hand and got them wrong twice; the report's clock is rebuilt from commit times.
- I started the repo test run once on the wrong Python (the system one, without the simulator) and had to restart it.
- CLAUDE.md rule 1 asks for `fy test` before every commit. I ran it once, before the pull request, as the dispatch asked. Each commit
  message says so.

## How the experiment went

You asked whether this could be a pattern for design work. Short answer: yes, with four changes. Detail in the report's last section.

- **Worked:** turning the doc into numbered claims with one script each; filling the gaps in the same run; parallel Opus agents for
  bounded jobs; a cheap, fast referee (three minutes a round, and it found real gaps each time); a spec that cites a claim for every
  value.
- **Did not:** hand estimates before scripts; sourcing through a fetch tool that summarises (three inputs stayed unsourced); stale
  geometry copies; hand-kept time logs.
- **Change next time:** pin geometry by commit; write a small script in the explore phase; score lost motion and hard-to-make parts
  explicitly in the ticket; give the run access to your literature folder for the source checks.
- **Cost:** about 1.6 hours of wall clock to the end of the referee loop (13 min exploring, 55 min executing, 25 min in review), against a
  budget of 7 hours. The single repo test run then took another 1.5 hours, for a change that touches no code the suite covers.

## Test run

`python tools/fy test`, once, as the dispatch asked, in the cloud (4 CPUs, 2 files at a time) on a fresh clone with the envelope cache
pulled (`envelope-cache-a7afe1727753`):

- **All 219 files ran, none reused** (a fresh clone has no records, and the shared records adopted none): **3820 passed, 0 failed**,
  72 skipped, 5 xfailed, in 5336.5 s. Reference: memo 116 on main, 3820 of 3892 with 0 failed.
- Then `fy state` with this memo staged: 32 files reran (the ones that read the changed documents), 470 passed, 0 failed; 187 files and
  3425 tests reused; 209.9 s.
- The experiment's own 24 tests (`experiments/dg-005-spine-column/tests/`) pass; they are not part of `fy test`'s selection.

The three slowest files took 2088, 2104 and 1977 s here (the arm-independence envelope files), which is most of the 89 minutes.

## Questions for Joe

1. **Steel domes or rubber discs as the lead build?** Recommended: domes in the 3D model, and both on the one-level rig (spec
   section 13, Rig A). The rig settles it.
2. **Is a curve that changes with load acceptable?** Recommended: yes, with strap stops setting the limits. The fixes I found (a second
   drive on the bending axis, or a drive per zone) break your "one actuator per axis" rule. A second bending drive would also remove the
   5.2 deg of slack in finding 7; if you would rather relax the rule for that one axis, say so and the spec changes little.
3. **Twist driven at the upper three joints only, 6.6 deg each way?** Recommended: yes for V1. It fixes the twist input near the block
   or T12, which Harmonia must know. The full-length shaft (12.1 deg) does not fit.
4. **Walking: bottom three joints free, upper three joints free to twist under their drive?** Recommended: yes, with the gait's trunk
   twist capped at what the column gives (6.6 deg each way under control), and the gait rows rerun that way in the spine-loads work.
5. **A second IMU on L1?** Recommended: yes.

After your answers: this thread ports the accepted parts of the spec back into the Claude Doc, and Hephaestus gets the spec as the brief
for the 3D spine model. Before that model starts, the lumbar meshes must be regenerated (finding 10).
