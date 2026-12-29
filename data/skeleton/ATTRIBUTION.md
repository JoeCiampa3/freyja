# Skeleton sources and attribution

The bones fitted by `analysis/ribcage_fit.py` and `analysis/torso_skeleton_fit.py`, and every mesh they write under `cad/workbench/mesh/ribcage/` and
`cad/workbench/mesh/skeleton/`, are derived from:

BodyParts3D, (c) The Database Center for Life Science, licensed under CC Attribution-Share Alike 2.1 Japan
(https://creativecommons.org/licenses/by-sa/2.1/jp/deed.en). Version 3.0 (20110915), one adult male; the binary STL conversion of
the `BodyParts3D_3.0_obj_95` set mirrored at https://github.com/Kevin-Mattheus-Moerman/BodyParts3D.

Mitsuhashi N, Fujieda K, Tamura T, Kawamoto S, Takagi T, Okubo K. BodyParts3D: 3D structure database for anatomical concepts.
Nucleic Acids Res. 2009;37(Database issue):D782-5. doi:10.1093/nar/gkn613. Data archive: doi:10.18908/lsdba.nbdc00837-000.

What the licence asks of us: credit the source (this file, and the header of every exported mesh), and share any redistributed adaptation
of the meshes under the same licence. The fitted meshes stay out of git and out of anything published. A frame designed in CAD with
these meshes as a reference is likely new work rather than an adaptation of them, but that is a reading, not legal advice: check with
Joe before anything here is published or sent outside the project.

The raw STL files stay outside the repo (CLAUDE.md rule 8): pass their folder to `analysis/ribcage_fit.py --source` (and to
`analysis/torso_skeleton_fit.py --source`). The first reads the 67 parts listed in `tools/skeleton/fit.py` (`PARTS`), skin included; the second
reads those and the 22 more listed in `tools/skeleton/torso.py` (`PARTS`: L2 to L5 and 18 intervertebral discs; the hip bones, sacrum and femurs
are already in the first list).

## The pelvis: NIH 3D female pelvis (memo 112c)

Since memo 112c the hip bones, sacrum and coccyx in `cad/workbench/mesh/skeleton/freyja-skeleton-pelvis.obj` come from the NIH 3D model
`vh_f_pelvis` (the Visible Human Project female pelvis, NIH 3D, https://3d.nih.gov), which Joe downloaded and uploaded on 2026-12-12 (one ASCII
STL, four pieces). The file stays outside the repo: pass it to `analysis/torso_skeleton_fit.py --pelvis-source`. Its licence is not yet
recorded here: NIH 3D states one per entry (often public domain or a Creative Commons licence). Joe to confirm it from the entry page before
anything derived from it is published or sent outside the project. BodyParts3D's male hip bones and sacrum are still read, for the comparison
and to place the lumbar column.

## The female torso, shoulder and upper-arm bones (memo 172)

`analysis/skeleton_refit.py` reads a set of STLs made for memo 172 from two sources, and every mesh it writes (`cad/workbench/mesh/skeleton/freyja-refit-*.obj`)
derives from both:

- Shape: the whole-body CT of the Visible Human Female, "Aligned CT DICOM", Center for Orthopaedic Biomechanics, University of Denver, CC BY 4.0
  (https://digitalcommons.du.edu/visiblehuman/1/). Andreassen TE, Hume DR, Hamilton LD, Walker KE, Higinbotham SE, Shelburne KB. Three-dimensional lower
  extremity musculoskeletal geometry of the Visible Human Female and Male. Sci Data 2023;10:34. doi:10.1038/s41597-022-01905-2.
- Triangles and part names: BodyParts3D, as above. Each part was moved onto her CT bones, so the set carries BodyParts3D's share-alike terms.

She is the same woman as the NIH pelvis. The set, its fit figures and the scripts that made it stay outside the repo (CLAUDE.md rule 8); pass the folder as
`--source`. The left ribs, cartilage, collarbone, shoulder blade and humerus are mirrored from the right. Cartilage barely shows in CT and is carried between the
ribs and the breastbone. The humerus has the template's proportions below the shaft, since her elbows lie at the edge of the scan.
