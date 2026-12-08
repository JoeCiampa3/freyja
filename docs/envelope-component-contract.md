# Envelope component contract

Status: agreed with the CAD bridge (Ariadne Stage 3b, `docs/briefs/ariadne/stage3b-brief.md`; first written as a draft in volume-extractor brief 7, item 3). The connector is the bridge:
`fy cad pull` writes the sidecar `cad/sidecars/<part id>.json` (`cad-sidecar/1`, CONVENTIONS section 8), whose `component` entry is the record below, and regenerates
`data/envelope/components/cad/<segment>.yaml` from every sidecar of that segment. The envelope's registry loader reads that file beside the authored `components/<segment>.yaml`.
Nothing here changes the oracle's behaviour: the oracle sees one registry.

## What the connector emits

One record per component, per owner segment. The envelope reads them as a component registry (`data/envelope/components/<segment>.yaml`, schema `components/1`, documented in
`docs/schemas/envelope-oracle.md`); the connector writes that file, or a file that converts to it without loss.

| Field | Rule | Registry field |
|---|---|---|
| `id` | the Ariadne identifier of the part, `part.<assembly>.<name>` (CONVENTIONS section 3; the revision is a field, not part of the id). Permanent, never reused | `id` (a part id when the file is the bridge's; free text in an authored file) |
| `revision` | the part's revision, a string (the binding's) | `revision` |
| `name` | unique within the segment file; what reports call the component | `name` |
| owner segment | the thread segment record, `seg.<name>` (`seg.pelvis`, `seg.abdomen`, `seg.thorax`, `seg.head_neck`, `seg.thigh`, `seg.shank`, `seg.foot`), and the side for the limbs. The registry's `segment` / `owner` are the oracle's names (`pelvis`, ..., `thigh_R`) | `owner`, `segment` |
| frame | the **model body frame of the owner** (next section), axes parallel to the world at q = 0: x anterior, y left, z up. Not the oracle's own frame and not an ISB/CAD frame; a CAD frame in ISB axes is converted by the connector (`registry.isb_to_segment`, right side: (a, b, c) -> (a, -c, b)) | `pose`, `poses_file`, `primitive`, `mesh` |
| bounding primitive | required: `cylinder`, `capsule` or `box` (with optional `offset`, `rpy_deg`) enclosing the part; it is what the oracle checks when no mesh is given | `primitive` |
| mesh | optional: a watertight STL, millimetres, vertices already in the owner's frame (identity pose), consistent winding, no self-intersection. Used instead of the primitive. A flexible part (cable, hose) is a polyline with `radius_mm` and `bend_radius_mm` instead | `mesh`, `kind: flexible` |
| `status` | `designed`, `reserved` (both take space), `candidate` (a proposal, takes no space), `foreign` (belongs to another segment; needs its poses in this segment's frame) | `status` |
| `clearance_mm` | the margin kept around the part, default 0 | `clearance_mm` |
| `mass_kg` | the part's mass | `mass_kg` |
| `sha256` | the canonical hash of the component's mesh (the sidecar's `exports.stl.sha256`: vertices rounded to 1e-4 mm, faces sorted; it does not depend on Fusion's order). 64 hex | `sha256` |
| `parameter_inputs` | 12 hex: the hash of the sorted `{address, hash}` list the CAD state consumed (the sidecar's `consumes`). A moved address makes the work item stale (`fy thread impact`), and the hash no longer matches a fresh `fy cad pull` | `parameter_inputs` |
| `source` | where the geometry came from (CAD file and revision) | `source` |

The registry holds `revision`, `sha256` and `parameter_inputs` (optional in an authored file, required per component in the bridge's file) and carries them through `to_dict`, so they are hashed
into the free-space ledger's inputs hash with the rest of the registry. The bridge's file also records `source`, the sidecar the entry came from. The geometry is a **box** around the mesh in
the owner's model body frame (the required bounding primitive) with the mesh itself beside it; the box and the mesh come from a tessellation that lies inside a convex surface by up to the
sidecar's `chord_bound_mm`, and `chord_guarantee` is false when a face has no analytic radius (see "How the envelope should consume the chord bound" in the Stage 3b memo; nothing consumes it yet).

## Frames: where each owner's origin is

Model body frames (brief 7, item 1), origins as in `sim/models/freyja.xml`:

| Owner | Origin | Body extends |
|---|---|---|
| pelvis | the lumbosacral joint (LSJ), on the midline | below the origin, to the hip-centre plane |
| abdomen | the TJC | below, to the LJC plane |
| thorax | the CJC | below, to the TJC plane |
| head_neck | the CJC | above, to the vertex |
| thigh (R) | the hip joint centre | below, to the knee |
| shank (R) | the knee joint centre | below, to the ankle |
| foot (R) | the ankle joint centre | as the model's foot |
| upper arm (R) | the shoulder joint centre (SJC) | below, to the elbow joint centre; it also reaches 36 mm above the SJC (the shoulder girdle beyond the SJC plane) |
| forearm (R) | the elbow joint centre | below, to the wrist joint centre |
| hand (R) | the wrist joint centre | below, to the fingertips (the whole hand; the sheet's 74.6 mm is the SCS length) |

The trunk examples and every trunk registry are in these frames. The oracle's built trunk body has its own origin (on the vertical through the hip joint centre at the body's upper plane, the
head and neck at the vertex); the oracle converts with the **mesh-to-model trunk shift**, a computed parameter (the mesh hip line x less the model's hip joint centre x relative to the pelvis
origin, `thigh_right_pos_x` in the snapshot), applied inside the oracle and printed in every trunk result (`frames:` line). The connector does not apply it.

**Arms (brief 8).** The model's arms hang straight down in the zero pose; the mesh is in an A-pose. Each arm segment is the mesh rotated rigidly about its proximal joint centre so that the segment's
axis (proximal to distal node) points down, with the mesh's anterior kept as +x, then stretched along that axis to the sheet's length (adr-0042: the v3 sculpt is at the sheet's lengths, so both stretches are 1.000 against the 8% gate; the hand takes
the forearm's rotation and no stretch). Sections are unchanged. The arm bodies are in these model frames with **no offset** (`model_to_segment` is zero, as for a leg). The
cache's `origin_xyz` of an arm is its position in a model-frame stack of the arm (upper arm 0, forearm -L_upper arm, hand -(L_upper arm + L_forearm)), which the oracle's union query uses; no
assembled arm exists. The elbow is cut on the bisector plane of the two axes (a cell goes to exactly one body); the upper arm's field starts at the top of the shoulder girdle, so its stations are
measured from there (`stations.joint_station_mm` in its ledger header is the SJC). **The elbow and wrist nodes are the proximal segment's section centre line at the joint
station (adr-0042 D1)**, so a part placed on the model's axis is on the arm's centre line; the elbow node carries an error bar of 7 mm, mostly anteroposterior, and the wrist node 5 mm (D2).

**The shoulder interface (reported, not fixed).** The arm's frame origin is the mesh's own SJC (the sheet's SJC carried through the trunk registration: its x is the mesh thorax's centre line at
the CJC plus the sheet's 13.81 mm, its y the plane's 192.33 mm, its z the sheet's 77.57 mm below the CJC). The model's SJC is `upper_arm_right_pos` from the stack axis, which in the zero pose
is 56.7 mm behind the hip line. In the conformed mesh frame, relative to the hip line, the mesh's own SJC is at x = -5.05 mm and the model's at -42.91 mm (zero pose), -21.36 mm (design stance),
-6.01 mm (stance with the ankle lean): the mesh's SJC is 37.9, 16.3 and 1.0 mm ahead of the model's, y and z agree. That is the trunk's x offset (memo 37) seen at the shoulder. A part that
crosses the shoulder between the thorax body and the upper arm body is placed in two frames that disagree by that amount in the zero pose.

**The hip.** Registration at the hip is mesh-native (adr-0039 D2, memo 97): the conform does not move the sculpt sideways at the hip, and the thigh frame's origin is the model's HJC, 87.8 mm
from the midline (adr-0039 D1), placed in the unmoved sculpt. The hip-plane section centroid, 75.95 mm from the midline, is a soft-tissue centroid and not a joint centre (D3). The pelvis and
thigh frames now read the same hip: the model's HJC is 74.7 mm inside the skin in the thigh frame and 74.8 mm in the pelvis frame, and the two sections meet at the hip plane to 0.4 mm
(`data/envelope/hip_registration.json`). A part near the hip can be placed against either frame.

The model's trunk stack and the mesh's trunk centre line are not the same line: memo 37 reports the offset at the LJC, TJC, CJC and SJC planes in the zero pose and in the design stance. A
trunk part placed in the model frame is where the simulation puts it; whether the mesh's soft tissue is there is what the oracle's margin says.

## Sides

The **right** side is authoritative. The left is the mirror in the sagittal plane: y negated. For a pose that is `ty -> -ty`, `rx -> -rx`, `rz -> -rz` (`ry` unchanged); for a primitive its
`offset` and `rpy_deg` transform the same way; for a mesh, vertices `y -> -y` and the triangle winding reversed. The trunk bodies are whole-width (they hold both sides): a trunk part is placed
at its signed y, and a bilateral pair is two records, the left the mirror of the right. The oracle builds the right legs only today and refuses a left-side frame helper
(`registry.isb_to_segment("left")` raises) until Joe defines the left CAD frames (brief 6, open item; ADR 0007 D11).

## What the oracle can and cannot say (accuracy limits)

* **Voxel size.** The skin is a signed-distance field on a 2 mm grid (`trial.VOXEL_MM`), sampled trilinearly. A margin is exact to about the voxel; a candidate whose binding slack is smaller than
  the segment's voxel size is reported `confidence: marginal`, otherwise `clear` (`slack` = the margin less what is required: `--required` for the skin, 0 for a component).
* **Component margins.** Analytic parts are sampled at 1 mm on their surfaces (`oracle.SAMPLE_MM`; about 0.5 mm on curved faces); a mesh part is voxelised at 1 mm (`occupancy.MESH_VOXEL_MM`) and
  the exact triangle-to-triangle distance is computed for the binding pair only; a candidate cylinder has 96 facets (0.02 mm short at 35 mm radius).
* **Sweeps are rows.** A foreign part's travel is the list of poses given (the default hip sampling is 590 distinct poses); nothing is interpolated between rows, so the free field between rows is
  optimistic. Linkage-driven parts enter only as a poses file from the connector's own solver.
* **The skin is a sculpt, not a person.** The envelope is the v2 sculpt registered to the sheet by a piecewise axial stretch (stretch gate 8%; the thorax and the head and neck are known to about
  +-4%; the arms' upper arm and forearm are stretched 12%, inside their gate of 13%, because the sculpt's arms are about 11% shorter than the sheet's). Against the reference women the sculpt (BMI 18) carries about 9% less volume share in the abdomen-to-thigh region (ADR 0007 D7, memo 32). Single-sculpt shape and the anchor
  uncertainty are not in a margin; a tight fit needs the Monte Carlo ranges or a margin of a few millimetres on top.
* **Planes are accounting.** A part may straddle a joint-centre plane; the union query holds a part in the adjacent bodies in the neutral pose. Interference across the range of motion belongs
  to the simulation, not to the oracle (ADR 0007 D5).
* **Fine fits belong to CAD.** The oracle answers "does it fit, where does it bind"; it does not replace a CAD interference check, and it is not a structural check.
* **A mesh component trusts its frame.** The registry trusts the STL it is given; a mesh exported in the wrong frame is a wrong answer, not an error. The component's own `inside_skin_mm` (a
  component sticking out of the skin is a registry fault, reported as a warning) is the only guard.

## The four open questions, answered (Stage 3b)

1. **The format** is the Stage 3b brief's: the sidecar's `component` entry and the generated `components/cad/<segment>.yaml`, with `id`, `revision`, `sha256` and `parameter_inputs` in the registry.
2. **The left side is mirrored, never modelled.** A bilateral part is designed once on the right and carries `sides: [left, right]` in its thread record; the bridge refuses `side: left`, and the
   mirror rule is "Sides" above.
3. **Joint-angle-dependent poses stay with `poses_file` and the simulation.** The registry holds a static pose; a swept part's poses are built from the MuJoCo model by `fy envelope foreign`.
4. **The bridge regenerates a component on pull,** and staleness after a snapshot change is the work item's status: `fy thread impact` names the stale `work.*` item, `fy cad pull` rewrites the
   sidecar and the generated registry, `fy cad stamp` records the new baseline.
