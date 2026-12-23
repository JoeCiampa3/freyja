# Body plans brief 1 (for Claude Code): fit-outs, splits and the level 0 budget check

Architecture track. Written 2026-12-10 from Joe's review of memo 103 in the thread "Review the four research results". One session, one
checkpoint. Tags: Delegate. Runs in the cloud or on the PC: it is pure Python over tracked files and needs no envelope cache, no Fusion and
no gait data.

Read `CLAUDE.md`, `CONVENTIONS.md` (sections 2, 3, 4 and 7), `docs/STATE.md`, `docs/schemas/envelope-oracle.md` (shapes and the
`components/1` fields), `data/envelope/README.md`, then `tools/thread/` for how a validate / build / show tool is laid out here.

## Why

Every packaging result so far placed one kind of part in an otherwise empty body. The trunk run (memo 103) put the three spine modules
where Joe's CAD has the compute. The hip run (memo 101) fits by 4.1 mm only with an empty pelvis and no transmission placed. Nothing in
the repo says what else must live in a segment, so each run "fits" by using room another part needs, and an architecture accepted for one
joint can make a neighbour impossible months later.

Joe's answer (2026-12-10): keep several alternatives alive per segment and per joint, describe each well enough to check, let the repo
combine them into whole arrangements, screen every arrangement cheaply, and spend effort only on the promising ones. Nothing is deleted:
an arrangement that fails a screen is parked with its numbers, and the least-full parked ones are the next attempt if the leaders die.

This brief builds the file formats, the combiner, the cheapest screen (level 0: volume and mass bookkeeping) and a board. Placement
(level 1, the envelope oracle on all of a segment's parts at once) is the next brief and is out of scope here.

## Terms (new; add them to `CONVENTIONS.md`)

"Version", "variant", "layout", "option", "candidate", "arrangement" and "map" already mean something in this repo. The new terms:

- **Tenant.** One thing that takes room or mass in a segment: a motor, a battery pack, a frame, a fall-stroke reservation, padding.
- **Subject.** Something whose hardware can be divided between segments in more than one way: a joint (a `jnt.` record) or a shared
  system (`sys.<slug>`: the battery, the compute, the reserved spine modules).
- **Split.** One way to divide a subject: which segments are involved and which tenants each of them then hosts. Example for the
  shoulder: "pitch and roll driven from the thorax, yaw in the upper arm". Id `sp.<subject tail>.<slug>`.
- **Fit-out.** One alternative for one segment: the tenants that are the segment's own (its structure concept, anything not owned by a
  subject) and the list of splits it can host. Id `fo.<segment>.<slug>`.
- **Allowance.** A tenant every fit-out of a segment carries, so that a thinly described fit-out does not look roomier than a detailed
  one: shell and skin mass, harness, padding, fall-stroke reservations.
- **Body plan.** One fit-out for every segment in scope and one split for every subject in play, where every involved segment's fit-out
  lists the chosen split. Derived by the tool, never written by hand. Id `bp.<12 hex>` of the sorted fit-out and split ids.
- **Scope.** The segments that have at least one fit-out that is not retired. Today that will be the trunk. A subject that also involves
  a segment outside the scope is an **open port**: reported, not an error.

## Files

A new top-level directory `bodyplan/`, a library `tools/bodyplan/`, a command `fy bodyplan`. Add the rows to `CONVENTIONS.md` section 2 and
the id forms to section 3 in the same commit that creates them, and say so in the commit message (rule 7).

| Path | Kind | Holds |
|---|---|---|
| `bodyplan/policy.yaml` | authored, Joe's | `fill_clear: 0.75`, `fill_tight: 0.85`, `shell: t5`, `clearance_mm: 5.0`, `max_plans: 200000` |
| `bodyplan/allowances.yaml` | authored | per segment, the tenants every body plan carries (`allowances/1`) |
| `bodyplan/splits/<subject>.yaml` | authored | one file per subject, its splits (`split-set/1`) |
| `bodyplan/fitouts/<fit-out id>.yaml` | authored | one fit-out (`fitout/1`) |
| `bodyplan/derived/level0.json` | generated, tracked | every body plan with its level 0 numbers, ranked |
| `bodyplan/STATUS.md` | generated, tracked | the board (below) |

JSON Schemas go in `docs/schemas/` like the others. Generated files follow section 4 (banner or `generated_by` / `inputs` keys, sorted
keys, LF, no timestamps, no absolute paths).

**A tenant** (the same shape in all three authored kinds):

```yaml
- id: spine-module            # unique within its file
  name: Spine module, AKH70-48
  primitive: {type: cylinder, diameter: 90, length: 81.5}   # the components/1 shapes: cylinder | capsule | box (half: [hx, hy, hz])
  # or, where no shape is known yet:  volume_l: 0.6          # taken as already including its clearance
  count: 3                    # default 1
  inside_fraction: 1.0        # default 1; a part that straddles the segment's boundary counts this share of volume and mass
  clearance_mm: 5.0           # default policy.clearance_mm; ignored with volume_l
  mass_kg: 1.4                # each
  heat_w: null                # optional, steady dissipation, each
  confidence: known           # known (a datasheet or a repo record) | estimate
  source: data/envelope/reservations.yaml spine_v2
```

Exactly one of `primitive` and `volume_l`. In a midline segment `count` is the total for both sides. In a bilateral segment (a `seg.`
record with `sides`) it is per side, and the segment is scored once (the right).

**A split set** (`bodyplan/splits/sys.battery.yaml`):

```yaml
schema: split-set/1
subject: sys.battery          # or a jnt. record id
summary: Where the main battery pack sits.
splits:
  - id: sp.battery.thorax
    status: proposed          # proposed | accepted | retired (a retired split keeps its file entry and a `retired_because`)
    summary: One pack in the chest.
    source: Joe, 13S P50B choice; pack size an estimate
    answers: null             # optional: the finding or problem this split was written to get around
    hosts:
      seg.thorax:
        - {id: battery-pack, name: Battery 13S3P P50B, volume_l: 1.6, mass_kg: 3.3, confidence: estimate, source: ...}
```

The segments named under `hosts` are the split's involved segments. A split may involve a segment that hosts nothing for it (a cable
passing through): list it with an empty list. For a joint subject, each split may carry `drives`, a mapping from each of the record's
hinges to `proximal`, `distal`, `remote`, `passive` or `locked`; brief 1 validates the hinge names and the values and does nothing else
with them.

**A fit-out** (`bodyplan/fitouts/fo.thorax.frame-a.yaml`):

```yaml
schema: fitout/1
id: fo.thorax.frame-a
segment: seg.thorax
status: proposed
summary: Backbone frame with shoulder and sternal mounts.
source: tenant list, 2026-12-10
answers: null
supports:                     # for every subject in play that involves this segment: the splits this fit-out can host
  sys.battery: [sp.battery.thorax, sp.battery.abdomen]
tenants:
  - {id: frame, name: Thorax frame, volume_l: 1.5, mass_kg: 2.5, confidence: estimate, source: ...}
```

`status` is authored and is Joe's: Code creates fit-outs and splits only as `proposed` and never sets one `accepted` or `retired`.
Whether a body plan is clear, tight, over or blocked is computed, never authored.

## Rules the tool enforces

**Validation** (`fy bodyplan validate`, and before every build). Each failure names the file and the key.

1. Schemas pass. Ids are unique and match their filenames. `segment` is a `seg.` thread record; a `jnt.` subject is a thread record and
   its `drives` keys are that record's hinges.
2. Every segment named under `hosts`, in `allowances.yaml` or by a fit-out resolves to an envelope ledger `data/envelope/<body>.yaml`
   through one function (`seg.thigh` to `thigh_R`, `seg.thorax` to `thorax`). A segment with no ledger is an error.
3. A fit-out must list `supports` for every subject in play that involves its segment. A missing subject is an error, not "supports
   nothing" and not "supports everything". An empty list is allowed and means it can host none of them.
4. Every split id under `supports` exists, belongs to that subject and involves that segment.

**Body plans.** Scope and subjects in play are as defined in Terms. Build plans by walking the scoped segments and joining on the splits;
do not rely on the full product being small. If the count passes `policy.max_plans`, stop and report the count as a finding; never
truncate silently.

**Level 0 for one body plan.** A segment's contents are its allowances, its fit-out's tenants and what each chosen split hosts in it.

- *Volume.* A primitive is grown by its clearance on every face (a cylinder of diameter D and length L counts as diameter D + 2c and
  length L + 2c; a box grows 2c on each edge; a capsule's radius grows by c), times `count`, times `inside_fraction`. `volume_l` counts as
  written, times `count`. Usable volume is the ledger's `inner_volume_l[policy.shell]`. Fill is contents over usable.
- *Band.* A segment is `clear` at fill <= `fill_clear`, `tight` at fill <= `fill_tight`, else `over`. A body plan takes its worst
  segment's band.
- *Single-part screen.* A necessary test only: each primitive tenant with `inside_fraction` 1, without clearance, must fit the segment's
  inner bounding box, comparing the part's three extents, sorted, with the box's three, sorted. The box is `length_mm` by the largest
  `hw_left_mm + hw_right_mm` by the largest `hw_ant_mm + hw_post_mm` over the stations of `<body>_sections.csv`, the two widths each less
  twice the shell. A failure marks the body plan `blocked` and names the tenant. Say in the memo what this screen cannot catch.
- *Mass.* Per segment: contents against the ledger's `sheet_mass_kg`, and the difference. Mass never changes a band or the rank (Joe:
  moving mass between segments is the first lever to pull and costs little if the whole-body centre of mass barely moves). Report the
  whole-body centre-of-mass shift it implies: each scoped segment's mass difference placed at that segment's centre of mass in the model's
  zero pose, every other segment at its sheet mass, as dx and dz in mm plus the total mass difference. Read the model through the loader
  the checks already use; keep any `mujoco` import in one function.
- *Also reported:* the share of each segment's volume that comes from `estimate` tenants, and the summed `heat_w`.

**Rank.** `clear` first, then `tight`, then `over`, then `blocked`; inside a band by worst-segment fill ascending, then mean fill, then
id. Every body plan is kept in `level0.json` whatever its band.

**Rounding.** Write litres to 0.0001, kilograms to 0.001, fills to 0.001 %, millimetres to 0.01, so the generated files are stable
across platforms. The currency test compares with the repo's float-noise helper (`tools/testkit/attest`), not byte for byte.

## The board (`bodyplan/STATUS.md`)

Joe reads this page and not the JSON. Plain words, in this order:

1. One line: scope, how many fit-outs, splits and body plans, how many in each band, and the policy numbers.
2. The ranked table: rank, body plan id, its splits and fit-outs by their short slugs, worst segment and its fill, band. All `clear` and
   `tight` plans; the `over` and `blocked` ones as a count plus the five least full ("parked, next to try").
3. For the leading plan: one table per segment listing its tenants with volume, mass, confidence and where each came from (allowance,
   fit-out or which split), then fill, mass against the sheet and the centre-of-mass shift.
4. What decides the ranking: for each subject, the best worst-segment fill reachable with each of its splits.
5. Open ports, and the validation problems if any.

`fy bodyplan show <id>` prints section 3 for any body plan, or the definition and the plans that use it for a fit-out or split id.

## Tasks

Tests first, one commit per task (rule 1).

**T1. Schemas, loader, validation.** The three authored schemas, `policy.yaml`, the loader, the segment-to-ledger function,
`fy bodyplan validate`. Tests on a synthetic fixture under a temporary root (two or three made-up segments with tiny ledgers and section
tables), one test per validation rule above.

**T2. Body plans and level 0.** The join, the level 0 numbers, the rank, `level0.json`. Tests on the synthetic fixture: the volume
arithmetic for each primitive type, `count` and `inside_fraction`, both band edges (a fill exactly on a line is in the lower band), the
single-part screen pass and fail, an open port, an incompatible pair producing no plan, the `max_plans` stop, a deterministic order.

**T3. The board and `show`.** `fy bodyplan build` writes both generated files; `fy bodyplan show`. A test that the committed generated
files match a fresh build within float noise.

**T4. Seed the trunk** from the appendix: `allowances.yaml`, six split sets, three fit-outs, all `proposed`. Then build and commit the
generated files. The seed is data for the tool. It decides nothing: every number marked estimate is a first guess from the tenant list,
and Joe replaces them.

**T5. `CONVENTIONS.md` and `CLAUDE.md`.** The section 2 rows, the section 3 id forms, a "Body plan terms" paragraph beside the thread
terms. Add one `fy bodyplan` line to the Commands list in `CLAUDE.md` (this brief asks for it).

**Checkpoint.** A memo, numbered at dispatch, then `fy state`, then stop. The memo's decision summary must be readable without the code:
what the board says about the trunk, in plain words, before anything about the tool.

## Gates

- **G1.** `fy bodyplan validate` passes on the seed and fails, naming file and key, on each broken fixture of T1.
- **G2.** The seed gives 12 body plans: 1 `clear`, 5 `tight`, 6 `over`, 0 `blocked`.
- **G3.** The seed's numbers match the appendix's expected table to 0.01 percentage points of fill. A mismatch is a finding: report both
  numbers and stop; do not adjust the seed or the arithmetic to agree (rule 4).
- **G4.** Two builds in a row write identical files, and a build on the other platform matches within float noise if you can run one.
- **G5.** Test cost, measured and reported: the wall time of each new test file, how many existing test files `fy test` reran when the
  new files landed and why, and that editing one fit-out reruns only the new files.

## Test cost rules

`fy test` must not get slower for work that does not touch body plans.

- `tools/bodyplan` reads only `bodyplan/`, the thread records, `data/envelope/<body>.yaml`, `data/envelope/<body>_sections.csv` and the
  model through the checks' loader. It does not import `tools/envelope`'s cache code and reads no `.npz`.
- Unit tests run on the synthetic fixture. Only the currency test and G2/G3 read the real seed.
- Do not add `fy bodyplan build` to what `fy test` and `fy state` build first. The currency test catches a stale board.
- For the next brief, recorded here so the design allows it: placement results will be stored runs keyed by a hash of their inputs,
  like the sim runs, recomputed only when a fit-out or split they used changes. No test will rebuild a placement.

## Out of scope

Level 1 placement; generating `data/envelope/reserved/` or changing `reservations.yaml`; anything in `tools/envelope`, `tools/thread` or
the thread records; a workbench or app tab; roadmap nodes; fit-outs outside the trunk; accepting, retiring or preferring any split or
fit-out; the proposed research records (0003, 0005, 0010, 0014, 0016, 0041), which stay as they are on their PRs.

## Stop and ask before

Adding a dependency; changing a number in `policy.yaml`; changing a seed number, a rounding or a rule so that G2 or G3 passes; adding a
build step to `fy test` or `fy state`; editing any file listed under Out of scope.

## Questions the memo should put to Joe

1. Are `bodyplan/`, `fy bodyplan` and the id prefixes `fo.`, `sp.`, `sys.`, `bp.` the names he wants?
2. Should the roadmap get a node for this system, and where?
3. Which seed estimates does he want replaced first (the memo lists them by how much each moves the ranking)?

## Appendix: the trunk seed

Usable volume and sheet mass are read from the ledgers, never typed. At the time of writing (main `ca212b1`, ledger inputs
`6d12bde747a3`): thorax 14.4257 l and 17.095 kg, abdomen 4.0163 l and 2.665 kg, pelvis 5.1156 l and 9.49 kg. If the ledgers have moved,
G3's expected fills move with them: recompute the expected table from the rules above by hand for two rows, report it, and carry on.

Clearance is 5 mm on every primitive. `e` = estimate, `k` = known.

**Allowances**

| Segment | Tenant | Volume (l) | Mass (kg) | | Source |
|---|---|---|---|---|---|
| seg.thorax | frame: backbone, shoulder and sternal mounts | 1.5 | 2.5 | e | tenant list |
| seg.thorax | breast padding (silicone, holds no hardware) | 0.8 | 0.8 | e | Joe, 2026-11-28 |
| seg.thorax | shell and skin | 0 | 1.5 | e | outside the inner volume |
| seg.thorax | harness | 0.15 | 0.3 | e | |
| seg.thorax | comms hubs and IMU | 0.05 | 0.05 | e | |
| seg.thorax | chest fall zone stroke | 0.6 | 0.4 | e (mass k) | adr-0044 D1, D6 |
| seg.thorax | back fall zone stroke | 0.6 | 0.4 | e | adr-0044 |
| seg.thorax | catch-rig hardpoint | 0.05 | 0.1 | e | rm.v1-trial-rig-concept |
| seg.abdomen | link from the waist joint to the thorax | 0.3 | 0.5 | e | |
| seg.abdomen | harness | 0.1 | 0.2 | e | |
| seg.abdomen | power distribution: contactor, e-stop path, fuses, DC-DC, brake resistor | 0.4 | 0.5 | e | rm.v1-power-architecture |
| seg.abdomen | shell and skin | 0 | 0.4 | e | |
| seg.pelvis | two-ring torque box | 0.8 | 1.5 | e | Joe's earlier hip work |
| seg.pelvis | fall zones: buttock backward, hip lateral | 0.4 | 0.4 | e | lc.fall-buttock-backward, lc.fall-hip-lateral |
| seg.pelvis | harness | 0.05 | 0.1 | e | |
| seg.pelvis | comms hubs and IMU | 0.05 | 0.05 | e | |
| seg.pelvis | shell and skin | 0 | 0.6 | e | |

**Split sets**

| Subject | Split | Segment | Tenant | Shape or volume | Count | Mass each (kg) | |
|---|---|---|---|---|---|---|---|
| sys.spine-modules | sp.spine-modules.all-thorax (record 0041, proposed) | seg.thorax | spine module AKH70-48 | cylinder 90 x 81.5 | 3 | 1.4 | k |
| | | seg.thorax | spine drivetrain | 0.5 l | 1 | 0.5 | e |
| | sp.spine-modules.thorax-pair-pelvis-one (0041's `tp`) | seg.thorax | spine module | cylinder 90 x 81.5 | 2 | 1.4 | k |
| | | seg.thorax | spine drivetrain | 0.5 l | 1 | 0.5 | e |
| | | seg.pelvis | spine module | cylinder 90 x 81.5 | 1 | 1.4 | k |
| | sp.spine-modules.all-pelvis (main's pelvis placement) | seg.pelvis | spine module | cylinder 90 x 81.5 | 3 | 1.4 | k |
| | | seg.pelvis | spine drivetrain | 0.5 l | 1 | 0.5 | e |
| sys.battery | sp.battery.thorax | seg.thorax | pack 13S3P P50B, about 700 Wh | 1.6 l | 1 | 3.3 | e |
| | sp.battery.abdomen | seg.abdomen | the same pack | 1.6 l | 1 | 3.3 | e |
| sys.compute | sp.compute.carrier-thorax | seg.thorax | Jetson T5000 on a compact carrier with a cold plate (heat_w 130) | box 110 x 100 x 45 | 1 | 0.6 | e (module 100 x 87 mm k) |
| | | seg.thorax | cooling loop or heatsink and fan | 0.6 l | 1 | 0.5 | e |
| | sp.compute.devkit-thorax | seg.thorax | Jetson AGX Thor developer kit (heat_w 130) | box 243.19 x 112.40 x 56.88 | 1 | 1.6 | size k, mass e |
| jnt.shoulder | sp.shoulder.pitch-roll-thorax (adr-0025, accepted) | seg.thorax | pitch unit at the joint, AK80-9 class, inside_fraction 0.5 | cylinder 98 x 38.5 | 2 | 0.49 | class k |
| | | seg.thorax | roll unit, Bowden to the joint, AK80-9 class | cylinder 98 x 38.5 | 2 | 0.49 | class k |
| | | seg.thorax | swept volume of module and clavicle member over the fall strokes | 0.6 l | 1 | 0.4 | e |
| | | seg.upper_arm | (hosts nothing listed yet) | | | | |
| jnt.cervicothoracic | sp.cervicothoracic.three-units-thorax | seg.thorax | neck unit, AK60-6 class | cylinder 79 x 43 | 3 | 0.38 | e |
| | | seg.head_neck | (hosts nothing listed yet) | | | | |
| jnt.hip | sp.hip.two-ake90-turned (record 0010, proposed) | seg.pelvis | hip unit 1, AKE90-8 | cylinder 107.5 x 43.5 | 2 | 1.4 | k |
| | | seg.pelvis | cable stages, about 3:1 | 0.6 l | 1 | 0.6 | e |
| | | seg.pelvis | joint spheres with bearings | 0.3 l | 1 | 0.4 | e |
| | | seg.thigh | hip unit 2, AKE90-8 | cylinder 107.5 x 43.5 | 1 | 1.4 | k |

Box sizes are full extents; write them as half extents. Each split's `source` is the record or note named beside it. `drives` may be
left out of the seed.

**Fit-outs.** One per trunk segment, with no tenants of its own beyond the allowances, each supporting every seeded split that involves
its segment: `fo.thorax.frame-a`, `fo.abdomen.link-a`, `fo.pelvis.torque-box-a`. `seg.upper_arm`, `seg.head_neck` and `seg.thigh` have
no fit-out, so the shoulder, the neck and the hip are open ports.

**Expected level 0 result** (hand-computed from the rules above; fill of usable volume, %):

| Rank | Spine modules | Battery | Compute | Thorax | Abdomen | Pelvis | Band |
|---|---|---|---|---|---|---|---|
| 1 | all-thorax | abdomen | carrier | 73.854 | 59.756 | 65.686 | clear |
| 2 | all-thorax | abdomen | devkit | 79.030 | 59.756 | 65.686 | tight |
| 3 | thorax-pair-pelvis-one | abdomen | carrier | 68.873 | 59.756 | 79.734 | tight |
| 4 | thorax-pair-pelvis-one | abdomen | devkit | 74.048 | 59.756 | 79.734 | tight |
| 5 | thorax-pair-pelvis-one | thorax | carrier | 79.964 | 19.919 | 79.734 | tight |
| 6 | all-thorax | thorax | carrier | 84.946 | 19.919 | 65.686 | tight |
| 7 | thorax-pair-pelvis-one | thorax | devkit | 85.140 | 19.919 | 79.734 | over |
| 8 | all-thorax | thorax | devkit | 90.121 | 19.919 | 65.686 | over |
| 9 to 12 | all-pelvis | any | any | 55.4 to 71.7 | 19.9 or 59.8 | 117.604 | over |

Rows 3 and 4 tie on worst-segment fill and are ordered by mean fill. Segment masses for row 6, today's arrangement: thorax 18.16 kg
against 17.095, abdomen 1.60 against 2.665, pelvis 6.45 against 9.49. For row 1: thorax 14.86, abdomen 4.90, pelvis 6.45.
