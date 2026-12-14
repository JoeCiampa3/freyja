# levels.json (round 2): how the meshes were made and what changed

## Summary

- **Regeneration worked.** The fit ran from the BodyParts3D source and reproduced the committed `data/skeleton/torso_fit.json`
  exactly: 0 numeric differences. The only text changes were four signed zeros (`-0.0` against `0.0`). The inputs hash is the
  same (`b5ed461f5c5d`), and all four mesh hashes match the ones the committed file records. `analysis/ribcage_fit.py`
  also reproduced `data/skeleton/ribcage_fit.json` exactly, with the spine mesh sha `f9aa755e34b4` as recorded. Both json
  files were restored with `git checkout -- data/skeleton/` (the two PNGs differed and were restored too). No tracked file
  is left modified.
- **Both sets of mesh copies in /mnt/project-files are stale.** The lumbar copies are 3.2 to 19.1 mm off at L2 to L5, as
  round 1 found. The ribcage spine copy is also stale: it is 1.5 to 2.5 mm off at T7 to L1, and its sha `12a9a3f4e97a`
  is not the committed one.
- **Centre check.** At full resolution every body centre from T7 to L5 sits within 0.01 mm of `spine_column.json`, and
  every spinous tip within 0.01 mm. On the 2 mm decimated meshes that levels.py measures, the offsets are 0.16 to 1.05 mm.
  T7 fails the 1 mm criterion by 0.05 mm. T9 to L5 pass, with a worst case of 0.90 mm at T9. Decimation is the whole
  residual.
- **Round 1's numbers in the level frame barely move at T7 to L3.** The level frame is attached to the disc, so a rigid
  shift of the bones cancels out. The changes are in the lumbar posterior elements:
  - The lumbar spinous tips sit 2.6 to 7.9 mm closer to the disc centre.
  - The L1/2 spinous gap changes sign, from -2.6 mm (overlap) to +3.4 mm.
  - The L5/S1 disc depth grows from 39.5 to 41.2 mm.
- **The canal is now measured at L4/5 and L5/S1.** L5 uses a projected-slab fallback. L5/S1's lower canal is the sacral
  canal, taken 15 mm below the disc centre.

## 1. Mesh regeneration (exact commands)

Source: BodyParts3D, `https://github.com/Kevin-Mattheus-Moerman/BodyParts3D`, commit `2c83c698788cff57f6317bddcf712e7acfbea7d8`.
It was sparse-checked out under `/tmp/bp3d/repo`, outside the repo: 91 STL files, `assets/BodyParts3D_data/stl/<FMA id>.stl`,
which are the ids in `fit.PARTS`, `torso.PARTS` and `torso._DISCS`. The pelvis comes from
`/mnt/project-files/skeleton/source/vh_f_pelvis_NIH3D.stl`, copied to `/tmp` (sha12 `abaa3fd10d74`, as `torso_fit.json`
records).

```
git clone --filter=blob:none --no-checkout https://github.com/Kevin-Mattheus-Moerman/BodyParts3D /tmp/bp3d/repo
cd /tmp/bp3d/repo && git sparse-checkout init --no-cone && git sparse-checkout set --no-cone --stdin < ids.txt && git checkout HEAD
cd <repo>
.venv/bin/python analysis/torso_skeleton_fit.py --source /tmp/bp3d/repo/assets/BodyParts3D_data/stl --pelvis-source /tmp/vh_f_pelvis_NIH3D.stl
.venv/bin/python analysis/ribcage_fit.py --source /tmp/bp3d/repo/assets/BodyParts3D_data/stl
git checkout -- data/skeleton/
cp cad/workbench/mesh/skeleton/freyja-skeleton-{discs,lumbar,pelvis}.obj cad/workbench/mesh/ribcage/freyja-ribcage-spine.obj \
   experiments/dg-006-spine-column-r2/inputs/meshes/
.venv/bin/python experiments/dg-006-spine-column-r2/package/scripts/levels.py
.venv/bin/python experiments/dg-006-spine-column-r2/package/scripts/fullres_check.py --source <stl dir> --pelvis-source <pelvis stl>
```

`torso_skeleton_fit.py` takes 68 s; `ribcage_fit.py` 99 s; `levels.py` 85 s.

Meshes used (`inputs/meshes/`, not committed; sha256):

| file | sha256 | committed record |
|---|---|---|
| freyja-skeleton-discs.obj | 5c7ab4dc7df0635f99635f85de401f27bf10a8c2c9c89506e54597ec003adc02 | torso_fit.json 5c7ab4dc7df0 |
| freyja-skeleton-lumbar.obj | 4bdb437b0b77fd390be039ce8ca55744af1998c9299b4c7365e3f8ed7d8a4d48 | torso_fit.json 4bdb437b0b77 |
| freyja-skeleton-pelvis.obj | b5572660f204f98e3e0c6251b2a4f60b83f3918a392f2e235b1b3ea63ce1c9cb | torso_fit.json b5572660f204 |
| freyja-ribcage-spine.obj | f9aa755e34b4504d7d8636e6a224450b5bf3e9cf40b1248ad4bb6880f46c0676 | ribcage_fit.json f9aa755e34b4 |

The round 1 copies under /mnt/project-files have these hashes, which differ from the ones above: lumbar `9b146307ba06`,
discs `40220e10178f`, pelvis `5db1a0536e72` and ribcage spine `12a9a3f4e97a`.

## 2. Checks against data/skeleton/spine_column.json

These use the same rules as `fit.body_centre` (the front 35 %, |z| < 25 mm) and the tip rule (the most posterior vertex).
Each value is |offset| in mm.

| vertebra | full resolution (fullres_check.json) | decimated, regenerated (levels.json) | stale /mnt copy (round 1's input) |
|---|---|---|---|
| T7 | 0.00 | 1.05 | 2.38 |
| T8 | 0.00 | 0.68 | 2.12 |
| T9 | 0.01 | 0.90 | 2.24 |
| T10 | 0.00 | 0.75 | 2.54 |
| T11 | 0.01 | 0.46 | 2.16 |
| T12 | 0.00 | 0.59 | 2.12 |
| L1 | 0.01 | 0.88 | 1.46 |
| L2 | 0.00 | 0.64 | 3.19 |
| L3 | 0.00 | 0.16 | 7.57 |
| L4 | 0.01 | 0.74 | 13.95 |
| L5 | 0.01 | 0.72 | 19.09 |

Spinous tips: 0.00 to 0.01 mm at full resolution and 0.00 to 0.75 mm decimated. The stale copies were off by 1.55 to
2.81 mm above L2 and by 9.3 to 18.0 mm at L2 to L5.

The pass criterion was a body centre within 1 mm at every vertebra. In `column` it reads:

- `spine_column_check_pass` is false, because T7 is 1.05 mm off.
- `spine_column_check_pass_t9_to_l5` is true.
- `spine_column_check_max_mm` is 1.0 after rounding.

I did not loosen the criterion. The full-resolution column shows that the miss comes from decimation, not from the fit.

**T10 to L1 copy check:** the copy is stale, so I used the regenerated `freyja-ribcage-spine.obj` instead.
`ribcage_fit.py` ran cheaply (99 s) from the same source.

## 3. Round 1 against round 2, per level

Every value below is read through round 1's own `spinelib.levels()`, run unchanged on the new file
(`package/scripts/compare_r1.py`). All values are in the level frame, in mm. "n/m" means not measured.

| level | disc depth (r1 / r2) | disc width (r1 / r2) | disc thickness (r1 / r2) | canal centre ap (r1 / r2) | canal inscribed d (r1 / r2) | lamina back ap (r1 / r2) | spinous tip ap (r1 / r2) | spinous gap (r1 / r2) | facet ap (r1 / r2) | facet ml (r1 / r2) |
|---|---|---|---|---|---|---|---|---|---|---|
| T7/8 | 30.1 / 30.1 | 32.3 / 31.7 | 6.5 / 6.4 | -19.6 / -19.6 | 14.6 / 14.6 | -31.6 / -31.5 | -45.7 / -46.4 | 3.0 / 3.1 | -25.2 / -25.1 | 12.7 / 12.5 |
| T8/9 | 29.1 / 29.2 | 32.1 / 31.7 | 6.2 / 6.2 | -20.1 / -20.1 | 13.7 / 13.6 | -33.7 / -34.0 | -47.9 / -47.8 | 4.7 / 4.7 | -25.1 / -25.0 | 12.2 / 12.3 |
| T9/10 | 29.5 / 29.5 | 30.7 / 30.7 | 5.9 / 5.9 | -20.3 / -20.4 | 13.8 / 13.8 | -34.0 / -34.3 | -51.6 / -51.3 | 10.0 / 10.0 | -25.8 / -25.7 | 13.2 / 13.3 |
| T10/11 | 29.3 / 29.4 | 31.4 / 31.3 | 6.5 / 6.5 | -19.8 / -19.9 | 13.6 / 13.6 | -34.3 / -34.4 | -49.9 / -49.9 | 9.1 / 9.1 | -25.9 / -25.9 | 10.2 / 10.4 |
| T11/12 | 31.0 / 30.9 | 31.7 / 31.9 | 7.0 / 6.9 | -18.6 / -18.7 | 14.0 / 14.2 | -34.8 / -33.8 | -49.4 / -49.5 | 12.1 / 12.3 | -26.3 / -26.4 | 10.7 / 11.1 |
| T12/L1 | 30.0 / 30.4 | 33.3 / 33.4 | 7.4 / 7.5 | -17.3 / -17.5 | 12.7 / 12.7 | -30.0 / -29.8 | -51.9 / -51.7 | 13.8 / 14.3 | -28.4 / -28.4 | 9.2 / 9.1 |
| L1/2 | 30.7 / 29.5 | 31.3 / 31.4 | 6.4 / 6.7 | -19.1 / -18.8 | 14.5 / 14.0 | -36.8 / -35.5 | -75.0 / -67.1 | -2.6 / 3.4 | -26.1 / -25.7 | 8.1 / 8.1 |
| L2/3 | 32.2 / 31.9 | 36.1 / 36.1 | 6.0 / 6.3 | -20.8 / -20.8 | 14.8 / 14.8 | -36.0 / -33.5 | -74.9 / -68.6 | 5.2 / 5.4 | -34.2 / -33.2 | 11.7 / 11.8 |
| L3/4 | 35.0 / 34.1 | 41.0 / 41.1 | 6.3 / 6.5 | -23.1 / -23.7 | 16.6 / 17.0 | -39.1 / -39.3 | -70.4 / -65.5 | 4.5 / 4.8 | -34.3 / -34.2 | 16.7 / 16.6 |
| L4/5 | 37.2 / 37.9 | 50.7 / 50.6 | 8.5 / 8.5 | n/m / -26.7 | n/m / 17.2 | n/m / -42.2 * | -63.4 / -60.8 | 4.7 / 4.8 | -32.1 / -33.2 | 21.9 / 22.0 |
| L5/S1 | 39.5 / 41.2 | 54.7 / 54.7 | 11.5 / 11.2 | n/m / -24.1 | n/m / 12.5 | n/m / -47.6 | -55.4 / -58.4 | 3.3 / 3.6 | -30.0 / -30.6 | 22.4 / 23.0 |

The canal and lamina columns are the lower vertebra's canal, as spinelib reads them. At L4/5 that is L5, through the
projected fallback. At L5/S1 it is the sacrum.

\* At L4/5 the lamina back is measured at the tendon line, |ml| = 9 mm, not on the mid-line. In the projection the
spinous process covers the mid-line, so a mid-line value cannot be read there.

The largest changes from round 1 are at L1/2 to L5/S1:

- Spinous tip: 7.9 mm closer to the disc centre at L1/2, 6.3 at L2/3, 4.9 at L3/4 and 2.6 at L4/5. At L5/S1 it is 3.0 mm
  further back.
- Spinous gap at L1/2: from -2.6 to +3.4 mm. Round 1 had an overlap there; the new meshes show a gap.
- Lamina back at L2/3: 2.5 mm closer to the disc centre.
- Disc depth: +1.7 mm at L5/S1 and -1.2 mm at L1/2.
- Facet ap: -1.1 mm at L4/5.

Everything else moves by 1 mm or less. The disc centres and frames barely change because the discs, like the bones, are
measured in the disc's own frame.

## 4. New measurements

### Per vertebra: body sections, centre passage and canal

Values are in mm. The sections are perpendicular to the local axis at mid-height, and parallel to each disc 3 mm inside the
endplate face. The inscribed-circle centre ap is measured from the disc-centre line. The passage is the straight bore along
the line between the two disc centres, keeping 5 mm of bone to every wall [design].

| vertebra | mid depth / width / inscribed (centre ap) | upper endplate d / w / insc | lower endplate d / w / insc (dimple mm2) | passage clear / max (5 mm wall) | limited by | canal: mid section insc / projected insc | lamina back at ml 9 |
|---|---|---|---|---|---|---|---|
| T7 | 26.0 / 29.2 / 25.7 (2.0) | 25.8 / 33.2 / 25.5 | 27.0 / 31.2 / 26.6 (0.0) | 21.0 / 11.0 | canal front, at 20 mm | 14.3 / 13.2 | -29.9 |
| T8 | 27.0 / 29.2 / 27.0 (1.2) | 27.8 / 32.5 / 27.6 | 28.2 / 31.2 / 28.1 (0.0) | 24.5 / 14.5 | canal front, at 11 mm | 14.6 / 13.7 | -30.5 |
| T9 | 28.2 / 28.0 / 27.6 (1.0) | 29.5 / 31.5 / 29.2 | 28.2 / 31.5 / 28.4 (0.0) | 24.5 / 14.5 | canal front, at 5 mm | 13.6 / 12.8 | -32.0 |
| T10 | 27.5 / 28.0 / 27.2 (0.5) | 28.8 / 31.5 / 28.5 | 29.2 / 31.2 / 29.1 (0.0) | 26.5 / 16.5 | canal front, at 13 mm | 13.8 / 12.7 | -31.1 |
| T11 | 28.0 / 28.8 / 27.3 (0.5) | 29.5 / 31.5 / 29.5 | 29.0 / 31.5 / 28.5 (0.0) | 26.5 / 16.5 | canal front, at 6 mm | 13.6 / 12.8 | -32.1 |
| T12 | 26.8 / 29.5 / 26.2 (1.8) | 29.8 / 32.8 / 29.1 | 27.8 / 33.2 / 27.7 (0.0) | 22.5 / 12.5 | canal front, at 17 mm | 14.2 / 12.6 | -32.1 |
| L1 | 26.2 / 30.5 / 26.0 (1.5) | 28.8 / 34.0 / 28.5 | 27.0 / 32.8 / 27.0 (0.0) | 22.5 / 12.5 | canal front, at 6 mm | 12.7 / 11.7 | -30.6 |
| L2 | 28.5 / 31.2 / 27.2 (1.5) | 30.2 / 33.0 / 30.0 | 29.5 / 37.5 / 29.1 (0.0) | 24.5 / 14.5 | canal front, at 11 mm | 14.0 / 10.7 | -40.6 |
| L3 | 31.5 / 34.8 / 31.5 (1.8) | 32.0 / 37.8 / 32.0 | 34.0 / 40.0 / 34.0 (0.0) | 27.5 / 17.5 | canal front, at 17 mm | 14.8 / 11.7 | -43.2 |
| L4 | 34.0 / 42.5 / 33.4 (0.5) | 35.0 / 43.5 / 35.0 | 36.5 / 50.8 / 36.5 (38.4) | 30.0 / 20.0 | canal front, at 30 mm | 17.0 / 14.5 | -45.5 |
| L5 | 39.8 / 54.8 / 39.5 (0.8) | 39.5 / 54.0 / 39.5 | 43.0 / 55.0 / 43.0 (61.7) | 37.5 / 27.5 | canal front, at 22 mm | n/m (projected used) / 17.2 | -42.2 |
| S1 | 36.5 / 110.0 † / 30.0 (15 mm below face) | 36.5 / 109.5 † / 27.2 | - | 16 mm of bone on the line, then it leaves through the front; a 10 mm blind bore takes at most 2.7 mm | front | 12.5 (section 15 mm below the disc centre) | - |

The centre passage is limited at every vertebra by the 5 mm wall kept to the canal's front. Its largest diameter is
therefore about twice the disc-centre-to-wall distance, minus 10 mm.

† The S1 width includes the alae and does not measure the body.

The sacrum's S1 surface is tilted -26.7 deg. Along the L5/S1 disc normal, the line runs through about 16 mm of S1 body and
then leaves through the front surface. S1 has no room for a centre bore along the disc normal.

### Per level: canal, canal front and windows

Values are in mm. The windows follow round 1's `candidates.py` definitions:

- Back lever window: from |lamina back| - 2 to |spinous tip| - 12.
- Front tendon: at the rim + 6.
- Side tendon: at the edge + 6.

| level | canal U insc / L insc | canal centre at disc plane [ap, ml] | plan distance disc to canal | disc centre to canal front (endplates) | canal front U / L section | back lever window (mid-line lamina) | window at tendon line ml 9 | spinous tip ap | spinous signed gap | facet ap / ml | transverse ml | front rim ap | side edge ml |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T7/8 | 14.3 / 14.6 | [-18.2, -0.4] | 18.2 | 12.6 | -10.1 / -11.0 | 29.5 to 34.4 | 27.4 to 34.4 | -46.4 | 3.1 | -25.2 / 12.5 | 31.9 | 14.8 | 15.9 |
| T8/9 | 14.6 / 13.6 | [-19.8, -1.2] | 19.8 | 13.1 | -12.2 / -12.9 | 32.0 to 35.8 | 29.6 to 35.8 | -47.8 | 4.7 | -25.1 / 12.3 | 29.9 | 15.4 | 15.9 |
| T9/10 | 13.6 / 13.8 | [-19.8, 0.3] | 19.8 | 13.9 | -12.7 / -12.4 | 32.3 to 39.3 | 28.8 to 39.3 | -51.3 | 10.0 | -25.7 / 13.3 | 28.8 | 15.2 | 15.3 |
| T10/11 | 13.8 / 13.6 | [-20.4, 0.2] | 20.4 | 14.2 | -13.2 / -13.0 | 32.4 to 37.9 | 30.2 to 37.9 | -49.9 | 9.1 | -25.8 / 10.3 | 21.9 | 14.7 | 15.7 |
| T11/12 | 13.6 / 14.2 | [-19.1, 0.0] | 19.1 | 13.6 | -12.8 / -10.8 | 31.8 to 37.5 | 29.8 to 37.5 | -49.5 | 12.3 | -26.5 / 11.1 | 17.9 | 15.2 | 15.9 |
| T12/L1 | 14.2 / 12.7 | [-18.2, 0.2] | 18.2 | 13.2 | -10.8 / -11.6 | 27.8 to 39.7 | 29.0 to 39.7 | -51.7 | 14.3 | -28.4 / 9.1 | 17.2 | 15.3 | 16.7 |
| L1/2 | 12.7 / 14.0 | [-20.4, -0.1] | 20.4 | 12.8 | -11.8 / -15.8 | 33.5 to 55.1 | 42.3 to 55.1 | -67.1 | 3.4 | -25.7 / 8.0 | 26.1 | 15.1 | 15.7 |
| L2/3 | 14.0 / 14.8 | [-20.7, 0.0] | 20.7 | 14.0 | -11.0 / -16.7 | 31.5 to 56.6 | 44.3 to 56.6 | -68.6 | 5.4 | -33.2 / 11.7 | 29.9 | 16.5 | 18.1 |
| L3/4 | 14.8 / 17.0 | [-23.2, -0.2] | 23.2 | 15.7 | -12.4 / -19.2 | 37.3 to 53.5 | 46.3 to 53.5 | -65.5 | 4.8 | -34.3 / 16.6 | 33.9 | 16.7 | 20.6 |
| L4/5 | 17.0 / 17.2 | [-25.5, 0.5] | 25.5 | 17.7 | -15.9 / -20.4 | 40.2 to 48.8 | 41.2 to 48.8 | -60.8 | 4.8 | -33.2 / 22.1 | 40.0 | 18.6 | 25.3 |
| L5/S1 | 17.2 / 12.5 | [-26.6, 0.9] | 26.6 | 17.9 | -21.9 / -21.1 | 45.6 to 46.4 | 42.7 to 46.4 | -58.4 | 3.6 | -30.6 / 22.9 | 51.1 | 16.6 | 27.3 |

The chord path is in `column.chord_path`. It holds the disc centre, the canal point (where the line between the two
neighbouring canal centres crosses the disc plane) and the unit axes n, ap and ml for each level. From T9/10 to L5/S1 the
polyline through the disc centres is 263.4 mm long, and the one through the canal points is 249.1 mm.

## 5. What failed, was approximated or chosen

- **T7's body centre misses by 1.05 mm** on the decimated mesh, against a 1 mm criterion. It is 0.00 mm at full resolution,
  so this comes from decimation. It is reported as a fail, not hidden.
- **L5's canal is not closed in any single section** between -14 and +14 mm from the disc mid-point. At L5 the pedicles
  and the lamina sit at different heights. Its canal therefore comes from the projection of the whole vertebra between the
  two disc centres (`canal_projected`):
  - Inscribed diameter: 17.2 mm.
  - Lamina back: taken at the tendon line, |ml| = 9 mm.
  - Centre ap: -26.7 mm in the vertebra's section frame.

  A projected canal is the passage that is clear over the whole height, so it is never larger than a section canal. At
  the other lumbar levels the projected value is 1.0 to 3.3 mm smaller than the section value.
- **The sacral canal is taken in a plane 15 mm below the L5/S1 disc centre,** parallel to the disc. That is the first
  closed section between 2 and 35 mm. Its inscribed diameter is 12.5 mm, its ml width 30.8 mm (V-shaped) and its lamina
  back -47.6 mm. Planes in the sacrum's own S1 endplate frame found no canal that passes round 1's rules, so the disc frame was used.
  The likely cause is that the S1 endplate centroid sits 4 mm off the mid-line (z = -4.0), which breaks the |ml| < 4 mm
  centring rule; I did not verify this.
- **In the lumbar spine the tendon-line lamina (|ml| = 9 mm) is the back of the articular pillar,** because the facets sit
  at ml 8 to 23 mm. It lies 9 to 13 mm further back than the mid-line lamina at L1/2 to L3/4. A back tendon at 9 mm from
  the mid-line must clear the pillar: at those levels the window's lower bound is 42 to 46 mm, not 31 to 37 mm.
- **Chosen values, all [design]:**
  - 5 mm wall around the passage (from the brief).
  - Endplate sections 3 mm inside the face.
  - Passage stations within 2 mm of an endplate left out of the minimum. There the plane cuts the curved endplate and
    gives a ragged partial outline. Without this rule the minimum was 1.5 to 1.8 mm at the first station.
  - Body width taken over the front two thirds of the depth. Over the full depth, L5's width read 79.5 mm because the
    transverse roots joined in.
  - S1 passage: 25 mm long, and the blind bore 10 mm deep.

  None of these was tuned toward a result.
- **The solid sections carry a bias.** The 0.25 mm raster draws a one-pixel wall, which makes depths about 0.5 mm larger
  and holes about 0.5 mm smaller. The meshes are not closed (20 to 75 boundary edges per vertebra), so bone and void are
  told apart by an 8-ray parity vote, not by an exact inside test.
- **The `vertebrae[].canal` for L5 now holds the projected fallback.** Round 1 held a not-measured note there.
  `levels[].local.canal.lower` at L5/S1 now holds the sacral canal instead of round 1's "sacrum: skipped". Because the
  lamina line now includes the sacrum, the L5/S1 spinous gap region moves slightly: the gap goes from 3.3 to 3.6 mm.
- **Regenerated files outside this folder:** the fit scripts wrote gitignored meshes under `cad/workbench/mesh/skeleton/`
  and `cad/workbench/mesh/ribcage/`. They are left there and are identical to the copies in `inputs/meshes/`.

Reproduce:

- `levels.py`: run it with no arguments, about 85 s.
- `fullres_check.py`: needs the BodyParts3D STL folder and the NIH pelvis.
- Tests: `tests/test_levels.py`, 12 tests. The last one recomputes levels.json from the meshes and is skipped when they are
  absent.
