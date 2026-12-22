# Beyer et al. 2017: sternal and sternocostal kinematics during breathing, in vivo

Source file: `data/literature/Beyer 2014.pdf` (9 PDF pages). The file name says 2014, but the paper is Beyer et al. 2017
(J Biomech 64:32-40). It cites Beyer et al. 2014 and 2015 (costovertebral joint kinematics), which are not in this folder.

Citation: Beyer B, Feipel V, Sholukha V, Cheze L, Van Sint Jan S. In-vivo analysis of sternal angle, sternal and sternocostal
kinematics in supine humans during breathing. Journal of Biomechanics 2017;64:32-40. PDF p 1-9 = p 32-40.

Topics covered: 5 (rib motion with breathing: ribs 1-7 relative to the sternum, sternum relative to T7). Breathing only, no
trunk twist. Helical axis directions are for the sternocostal joints, not the spine (topic 3 does not apply).

## Conditions (p 32-34)

- In vivo, 12 asymptomatic adults, mean age 31 +- 6 years (anthropometrics in an "Annex 1" that is not in this PDF; sex split
  not stated in the text read; "No gender difference in ROM was found").
- Supine; retrospective spiral CT (0.5 mm slices) at three lung volumes held against a closed airway with respiratory muscles
  relaxed: functional residual capacity (FRC), mid inspiratory capacity (MIC = FRC + 50% of IC) and total lung capacity (TLC).
  These are static breath-holds, not dynamic breathing.
- Kinematics: rigid-body transformations of landmark clouds; finite helical axes (FHA) with joint pivot points (JPP); mean
  helical axis (MHA) per rib level; mean pivot point (MPP).
- Frames: rib landmarks registered in the T7 ("Th7") frame at FRC. Sternum frame: y along the sternal body (S4 to S3),
  z lateral to the right (S2 to S1), x normal to both and pointing forward (ventral). Rib ROMs are relative to the sternum.
- Statistics (p 34, Results): "All results are given as mean +- standard errors." So every +- below is a standard error, not an
  SD.

## Sternum relative to T7 (p 34, Results 3.1; Fig. 2)

Mean displacement of the sternum over the inspiratory capacity (FRC to TLC), mean +- SE:

| Axis | Displacement (mm) |
|---|---|
| x (dorso-ventral, + anterior) | 9.6 +- 7.1 |
| y (cephalo-caudal, + cephalic) | 17.8 +- 5.9 |
| z (lateral) | 0.8 +- 2.3 |

The text says "relative to vertebra Th1", but the methods (p 34) and the Fig. 2 caption say the Th7 frame; Th1 is most likely a
typo. Abstract (p 32): "sternum cephalic displacement ranged between 17.8 and 19.2 mm over the IC" (19.2 is not located
elsewhere in the text read; possibly the sum of the FRC-MIC and MIC-TLC steps).

## Sternal angle (p 35, Results 3.2; Fig. 3)

Manubrium-to-sternal-body angle change over the IC: 4.4 deg +- 2.7 deg; 1.9 deg +- 1.2 deg and 2.5 deg +- 2.1 deg in the two
halves of the IC (the text says "above and below MIC with respectively"; which number goes with which half follows that order).

## Sternocostal joint ROM, ribs relative to the sternum (p 35, Results 3.3; Fig. 4)

Only Rib 1 and Rib 7 are given as numbers; Ribs 2-6 are plotted in Fig. 4 (bars, SE) and are not extracted.

| Range | Rib 1 (deg) | Rib 7 (deg) |
|---|---|---|
| Total, FRC to TLC | 15.5 +- 1.7 | 7.6 +- 0.8 |
| Above MIC (MIC to TLC) | 4.7 +- 0.9 | 3.9 +- 0.7 |
| Below MIC (FRC to MIC) | 10.9 +- 1.8 | 3.7 +- 0.9 |

Text: total ROMs "gradually decreased" from Rib 1 to Rib 7; lung volume, rib level and their interaction all significant
(p < 0.001). Above MIC, no significant difference between rib levels. Ribs 1-3 differed significantly between above and below MIC;
Ribs 4-7 did not.

## Helical axes and pivot points (p 35-36, Results 3.4-3.5; Figs. 5-7)

- Dispersion angle between FHAs: 14.7 deg +- 1.3 deg to 18.5 deg +- 1.5 deg, not altered by rib level (p > 0.05).
- Dispersion of the JPP: 28.9 mm +- 3.8 at Rib 2 to 151.3 mm +- 10.6 at Rib 7 (increasing with rib number, p < 0.001).
- MHA direction cosines in the sternum frame, ranges across Ribs 1-7 (side had no effect, p = 0.864; no rib-level effect,
  p = 0.587): x -0.52 to -0.31; y 0.49 to 0.53; z 0.35 to 0.56. "The axes were oriented obliquely caudally, ventrally and
  medially at all rib levels."
- MPP: close to 0 mm on the dorso-ventral (x) axis, i.e. near the sternum's frontal plane, lateral to the sternal body, and
  progressively more caudal with rib level (Fig. 7; plotted, not extracted). Side had no effect (p = 0.701); rib level did
  (p < 0.001).

## Rib rotation against sternum displacement (p 36-37, Results 3.6; Fig. 9)

Per-subject linear regressions, rib ROM (deg) against sternum cephalo-caudal displacement x (mm), 12 subjects:

| Joint | Equation as printed | R2 | p (as printed) | r (text) |
|---|---|---|---|---|
| Costovertebral, rib 1 (CVJ1) | y = 0.8109x + 1.933 | 0.897 | < 0.001 | 0.95, p < 0.001 |
| Costovertebral, rib 7 (CVJ7) | y = 0.2217x + 5.4519 | 0.6593 | = 0.001 | 0.81, p < 0.01 |
| Sternocostal, rib 1 (SCJ1) | see note | | | 0.92, p < 0.001 |
| Sternocostal, rib 7 (SCJ7) | see note | | | 0.74, p = 0.006 |

The CVJ ROMs are from the authors' earlier study (Beyer et al. 2015) on the same subjects.

Note on the SCJ equations (Fig. 9B, read at 200 dpi): the label "y = 0.2275x + 3.8034, R2 = 0.5075; p<0.001" is printed beside
the SCJ1 (upper) line, and "y = 0.6348x + 3.3277, R2 = 0.8419; p<0.01" beside the SCJ7 (lower) line. The plotted lines do not
fit those placements: the upper line runs from about 9.5 deg at 10 mm to about 28.5 deg at 39 mm (slope about 0.65), the lower
from about 6 deg to about 12.5 deg (slope about 0.22). R2 0.8419 gives r = 0.92, the text's SCJ1 value. By slope, intercept and
r, SCJ1 is y = 0.6348x + 3.3277 (R2 0.8419) and SCJ7 is y = 0.2275x + 3.8034 (R2 0.5075, r = 0.71 against the text's 0.74). This
is a reading of the figure, not a statement in the paper.

## Discussion numbers (p 37-38)

"ROMs were systematically smaller at SCJ than at CVJ levels." No new numbers beyond those above. Costal cartilage is discussed
as a one-degree-of-freedom torsion spring; no stiffness values given.
