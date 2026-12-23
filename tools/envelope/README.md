# tools/envelope

The body-envelope library (volume-extractor brief 1 onward). Authored. `fy envelope` calls it; `tools/envelope/cli.py` documents each command. The schemas of the shapes, poses, registry and free ledger are in `docs/schemas/envelope-oracle.md`. What the library writes is listed in `data/envelope/README.md`.

This list was one cell of the layout table in `CONVENTIONS.md` section 2 until 2026-11-11 (memo 61). The wording is that cell's; each module's own docstring is the detail.

- Landmarks schema (`landmarks.py`), MakeHuman mesh and frame map (`meshio.py`), ANSUR heights (`anthro.py`), mesh features (`features.py`).
- Registration to the sheet's nodes (`register.py`): piecewise axial stretch plus horizontal shear. At the hip the shear keeps the sculpt's lateral place (adr-0039 D2) and puts the model's HJC 21 mm anterior of the hip-plane section centroid (adr-0048 D1, `HIP_AP_OFFSET_MM`).
- Voxel signed-distance field (`field.py`), section ledger (`ledger.py`), clearance oracle (`oracle.py`).
- Mass cuts (`cuts.py`): the Dumas 2015 Table 1 landmarks scaled to the sheet's abdomen. The mass base (`masses.py`).
- The region split of a mesh's volume (`decompose.py`).
- The trunk registration (`trunk.py`): the sheet's LJC, TJC, CJC and vertex nodes against the mesh, CJC anchor candidates, stretch per sub-segment.
- The trunk bodies (`bodies.py`): the trunk map above the hip, the axilla from the layer topology, the cell accounting with joint zones and shoulder planes, the voxel bodies, design numbers, closure. `bodies_report.py`: the assembled result and the oracle examples.
- The oracle's union query (`oracle.clearance_union`).
- The model body frames of every segment and the computed mesh-to-model trunk shift (`frames.py`): the oracle takes poses and registries in the model frames, pelvis origin at the lumbosacral joint (brief 7).
- The offset of the sim's trunk stack from the mesh centre line (`offsets.py`).
- Foreign components' poses from the MuJoCo model and joint-angle samples (`foreign.py`).
- Hinge-chain poses (`joint_poses.py`, upper-arm characterization T7): an owner body's pose in a host body's frame over the hinges between them, read from the model, signed by `checks/joint_polarity.yaml` and checked against its probe, never clamped to the model's limits; it imports `foreign.py`'s convention and frame helpers.
- The component registry (`registry.py`): `components/1`, the ISB to segment rotation, the STL reader.
- The occupancy of a segment (`occupancy.py`): margin to the registry's components, the exact mesh distance of the binding pair, the free field.
- The arm bodies (`arms.py`, `arms_report.py`, brief 8): each arm segment is the mesh rotated rigidly about its proximal joint centre onto the zero-pose axis, anterior preserved, and stretched along it, on the adr-0042 nodes (the proximal segment's section centre line at the joint station), gate 8%; the hand rotated with the forearm, no stretch; the closure with every body built, the final share table.
- The spine column (`column.py`, memo 115): `data/skeleton/spine_column.json`'s cylinders carried by the live trunk map into each trunk body's model frame, cut at the body planes; the reserved registries. It replaced `reserve.py` (the pinned modules).
- The hip registration check (`hipcheck.py`, report only). The corridor sweep (`corridor.py`) was deleted in memo 116.
- Gates (`gates.py`).
- The body skin (`skin.py`, body mesh brief 1, T3; `fy envelope skin`): MakeHuman's rig weights summed per model body through `data/makehuman/skin_map.yaml`, the v3 mesh baked from its posture into the model's zero pose (one rest map per body from the joint centres of `cad/workbench/params.json`; the thorax with the shoulder ramp of memo 127), written to `sim/models/freyja_skin.json` for the sim pane. Display only. Its spine split (spine-model brief 1, T2; `fy skeleton spine-model`) binds the same mesh in the sculpt posture to the fitted vertebrae T1 .. L5 and the pelvis: spine bones split by height between the body centres, ribcage vertices on their rib's level, limbs, head and pelvis riding T1 or the pelvis; written to `data/skeleton/spine_skin.json` (indices and weights only) for the spine model.
- The live registration against the caches and the hip report that the `analysis/` generators read beside it (`liveorigin.py`: the origin the live registration gives each segment, and the check that raises `StopAndAsk` when a cache's `origin_xyz` differs by more than 1e-6 mm; pipeline guards brief 1, T1).
- Moving the cache between machines (`cachepub.py`, `fy envelope cache key | push | pull`): a GitHub release keyed by the committed ledgers' bytes (memo 116; before, their inputs hashes), every file checked by sha256.
- Not named in the old cell: the leg trial (`trial.py`), the sheet inputs (`sheet.py`), the Ruler measures (`ruler.py`), the inspect bundle (`bundle.py`), silhouette plots (`plots.py`), synthetic test meshes (`synthetic.py`).

`corridor` and `hip` are brief 8's commands; `column` is memo 115's (it replaced brief 8's `reserve`).
