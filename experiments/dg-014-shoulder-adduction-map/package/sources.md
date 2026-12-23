# Sources: shoulder horizontal adduction

Values, quotes and routes are in `data/sources.yaml`. Pages were read through a fetch tool that extracts text with a small model, so spot-check a number on the original page before it enters the sheet. "Past sagittal" means degrees of horizontal adduction beyond the sagittal plane.

**Moromizato 2016** (full text, PMC and Springer PDF). Table 1, 36 females aged 20-29 (passive in one read of the paper; a second read of its Methods found no statement of passive or active, so this is unresolved): horizontal flexion 137.1 (SD 9.2), horizontal extension 58.3 (SD 8.5). Males (n = 42): horizontal flexion 130.7 (SD 8.6). The check rows match the repo (external rotation 94.5 / 8.2, internal rotation 67.4 / 9.2). The table has no adduction row. The paper states neither the start position nor the zero for horizontal flexion; its Introduction cites the AAOS method.

**Boone and Azen 1979** (not found). No table row was read, directly or second-hand. The age group of the sheet's 182.7, 57.3, 99.6 and 67.1 is still unverified. A secondary page confirms only the cohort: 109 males, 53 under 19 and 56 over 19.

**JOA/JARM standard** (2022 revision, jarm.or.jp; the 1995 edition was not read). Horizontal flexion is 135 and horizontal extension 30, measured from 90 degrees of abduction. The JARM table extracts scrambled, so the row assignment rests on two reprints (Igaku-Shoin, Shijonawate Gakuen). Adduction is 0 in the main table. A supplementary test, standing with the shoulder flexed 20 or 45 degrees, gives 75 from the vertical.

**AAOS 1965** (secondary, weak). A handout title gives horizontal adduction 0-135. For plain adduction, pages crediting AAOS disagree: 0, 30 and 40. No AMA Guides value was found.

**Klopcar 2004 and 2007** (full text). Both restate the Lenarcic and Umek 1994 limits; the 1994 paper itself was not read. The 810 denominators in the rotation limits extracted the same way from both papers, but should be checked on the PDF image. The healthy adduction limit in the 2004 paper is -10, from one shoulder.

**Engin and Chen 1986, Wang 1998** (not found). No sinus cone values or coefficients were read.

**Haering 2014** (abstract only). It gives a range-of-motion volume, 3.46 (SD 0.89) million cubic degrees for 16 participants, and no boundary angles. Its normalised hull is the most promising lead for a measured map.

**Sheikhzadeh 2008** (full text). Eight adults, 6 male. Plane of elevation and elevation are given together for each static touch task.

**Gates 2016** (full text). Fifteen adults, 7 female. Two tasks exceed a plane angle of 90. Plane and elevation are separate peaks and may not coincide in time.

**Namdari 2012** (abstract, paraphrased by the fetch tool). About 116 degrees of cross-body adduction. The SD, the zero and the elevation were not read.

**Doorenbosch 2003** (full text). One male subject; contralateral axilla at a plane angle of 101.

**Stretching studies and PMC3785041** (mixed). Howell 2022 measured patients with the scapula blocked and found -25 and -21, short of the sagittal plane. The volleyball abstract (62, SD 14) and the PMC3785041 adduction rows do not state a zero in what was read. None of these is a norm for this question.

## What this supports

### (a) Candidate sheet value

| Source | Horizontal flexion | Past sagittal |
|---|---|---|
| Moromizato, female | 137.1 (SD 9.2) | **47.1 (SD 9.2)** |
| Moromizato, male | 130.7 (SD 8.6) | 40.7 (SD 8.6) |
| JOA/JARM reference | 135 | 45 |
| AAOS, secondary | 135 | 45 |

The best candidate is 47.1, on the assumption that Moromizato's zero is 90 degrees of abduction. That is the JARM definition, but the paper does not say so. The spread across the table is 40.7 to 47.1. These are thorax-relative values with the scapula free, as far as the sources say.

### (b) How adduction changes with flexion

No paper read here tabulates maximum adduction against flexion. The following is what exists.

The coupled limits (Klopcar 2007, A.1 to A.4, credited to Lenarcic and Umek 1994; F flexion, A abduction, R rotation, degrees):

- A in [Amin, Amax], constant
- F in [Fmin + A/3, Fmax - A/6]
- R in [Rmin + 7A/9 - F/9 + 2AF/810, Rmax + 4A/9 - 5F/9 + 5AF/810]
- elevation = arccos(cos A cos F)

These do not give the map wanted: the adduction limit is constant, and flexion is what varies. In the 2007 product RA RF RR, abduction is the outer hinge, so at F = 90 it does not move the humerus axis sideways at all. In a flexion-first model, a constant -10 would allow only 10 degrees past sagittal, against 47 measured. Either way, these limits do not reproduce the measured horizontal adduction.

The JARM values give three reference anchors for a flexion-first hinge. The conversions are this helper's calculation, not the standard's:

| Flexion | JARM value | Second-hinge adduction |
|---|---|---|
| 0 | 0 from vertical | 0 |
| 20 | 75 from vertical | 74 |
| 45 | 75 from vertical | 69 |
| 90 | 135 horizontal flexion | 45 |

The 20 and 45 rows hold within 1 degree whether the 75 is a frontal-plane projection or a true angle from vertical. The standard gives one value for "20 or 45", so the difference between those rows is geometry, not data. These are reference values, not measurements. They suggest that the limit is set near zero by the trunk with the arm hanging, is largest at low flexion, and falls towards 90. Nothing was found above 90.

### (c) Functional demand

Second-hinge flexion and adduction are this helper's conversion from plane and elevation, for a flexion-first hinge.

| Task | Plane | Elevation | Flexion | Adduction |
|---|---|---|---|---|
| Touch contralateral shoulder (Sheikhzadeh) | 111 (SD 8) | 54 (SD 9) | 52 | 17 |
| Touch contralateral ear (Sheikhzadeh) | 102 (SD 12) | 62 (SD 3) | 62 | 11 |
| Perineal care, contralateral limb (Gates) | 105 [96, 115] | 63 [48, 77] | 62 | 13 |
| Deodorant, ipsilateral limb (Gates) | 100 [95, 104] | 55 [50, 60] | 55 | 8 |

Brackets are 95% confidence intervals. The Gates conversions assume that the two peaks coincide. Namdari's 116 would be 26 past sagittal if its zero is 90 degrees of abduction. The mean demand in these tasks is therefore about 8 to 26, below the 47 limit; it occurs at 52 to 62 degrees of flexion where that is known.
