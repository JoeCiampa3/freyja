# Anatomy and dynamics sources for dg-006 (spine column, round 2)

Date: 2026-12-14. Sourcing worker, builds on `experiments/dg-005-spine-column/package/sources/anatomy-prior-art.md`
(round 1, "R1"); R1 rows are not repeated unless rechecked.

How sources were read. curl was refused by the container allowlist for every host tried (PMC, Europe PMC, NCBI eutils,
arXiv, actaorthop.org, stacks.cdc.gov, core.ac.uk, uvm.edu), so no `pdf-text` or `html-verbatim` reads were possible. Every
row below is `fetch-summary`: read through the WebFetch tool, which summarises a page with a small model and caps quotes
at 125 characters. Where it returned a quote in quotation marks it is reproduced as "quote"; where it returned table rows
they are given as it gave them (it says when it paraphrased). Treat all as one step weaker than a direct read. The shared
fetch budget (100/hour across agents) ran out mid-task; topics 4b, 5, 8 are thinner because of it.
Tags: `fetch-summary`; `derived` (arithmetic shown on a sourced value); `unsourced` (not found; what was tried is
stated); `recalled, unsourced` (from memory, not checked). Angles in degrees per motion segment.
FE = flexion+extension, LB = lateral bend, AR = axial rotation. "each way" = one side; "L-R" = full left-to-right range.

## 1. Lumbar flexion vs extension from standing, per level

| quantity | value | subjects / conditions | source | how read |
|---|---|---|---|---|
| Pearcy split 8/5, 10/3, 12/1, 13/2, 9/5 (L1/2..L5/S1) | still not reproduced by any open source | | S1 (Pearcy 1985 thesis, the monograph version of Pearcy 1984) holds the per-level tables, but its OCR text is garbled; the tool could read only a partial header "LEVEL", "FLEXION", "EXTENSION", "LATERAL BENDING" and no numbers | `unsourced` (table exists, numbers unreadable) |
| Whole-lumbar flexion share of FE | 3/4 of FE is flexion from upright | 11 normal males, biplanar radiography | S1 | `fetch-summary` (quote) |
| FE per level, summary | "approximately 14" (deg) per lumbar joint, L4/5 slightly more mobile | as above | S1 | `fetch-summary` (quote) |
| Implied split if uniform | about 10.5 flex / 3.5 ext per level | | `derived`: 14 x 3/4, 14 x 1/4 | `derived` |
| Upright-MRI standing segmental angle (positive = extension, lordosis) | L1/2 1.7, L2/3 5.0, L3/4 8.7, L4/5 12.4, L5/S1 11.1 (SE 0.4-1.2) | 13 healthy (9 F), age 24.4, upright MRI | S2, Table 2 "Sagittal Standing" row | `fetch-summary` (table row) |
| Same, prone extension | 8.7, 8.7, 11.1, 15.4, 18.1 | prone, not standing | S2 Table 2 | `fetch-summary` |
| Same, sitting forward flexion | -1.1, -1.3, -1.1, -0.8, 3.0 | seated, not standing | S2 Table 2 (minus signs came through as a garbled glyph; sign inferred from the text "upper segments slightly flexed") | `fetch-summary` |
| Extension from standing (prone ext minus standing) | L1/2 7.0, L2/3 3.7, L3/4 2.4, L4/5 3.0, L5/S1 7.0 | | `derived` from S2 | `derived`; U-shaped like the quoted Pearcy extension 5/3/1/2/5 |
| Flexion from standing (seated flexion minus standing) | 2.8, 6.3, 9.8, 13.2, 8.1 | seated flexion, so hips flexed and pelvis posteriorly tilted | `derived` from S2 | `derived`; same rank order as quoted Pearcy flexion 8/10/12/13/9 except L1/2 low |
| Flexion from standing, continuous fluoroscopy | L2/3 9.5 (3.87), L3/4 10.6 (2.96), L4/5 10.4 (3.93), L5/S1 5.7 (5.60) | 127 asymptomatic (48.8 % F), age 38.6, standing 60 deg trunk flexion and return at 6 deg/s, measured from standing start | S3 Table 2 "RoM" rows | `fetch-summary` (table rows) |
| Flexed-to-upright extension during lifting | L2/3 9.9 (1.5), L3/4 10.7 (1.4), L4/5 12.1 (2.0), L5/S1 9.6 (2.1); L2-S1 43.6 (4.4) | 11 (7 M, 4 F), age 19-30, dynamic biplane radiography, lift 4.5-13.6 kg from flexed start to upright | S4 Table 2 (same rows in S5 Table 4) | `fetch-summary`; this is flexion range measured as the return to upright, not extension past upright |
| Li 2009 flexion range (standing to 45 deg flexion) | L2/3 5.4 (3.8), L3/4 4.3 (3.4), L4/5 1.9 (1.1) | 8 asymptomatic, dual fluoroscopy + MRI | S6 | `fetch-summary` (quote) |
| Xu 2022 FE per level (combined only) | L1/2 9.5, L2/3 7.6, L3/4 10.6, L4/5 9.7, L5/S1 14.1 | 26 asymptomatic, dual fluoroscopy | S7 | `fetch-summary`; no split |

Reading: no open source gives Pearcy's per-level flexion/extension split. Two independent in vivo sets (S2 upright MRI,
S3/S4 fluoroscopy) agree with its shape: extension from standing is small (2-4 deg) at L2/3-L4/5 and larger (about 7) at
L1/2 and L5/S1 in S2; flexion from standing is 9-13 deg mid-lumbar. S2's extension is prone (gravity unloaded) and its flexion
seated, so both are approximate.

## 2. Axial rotation per level, in vivo, pelvis to T9

| level | value | conditions | source | how read |
|---|---|---|---|---|
| T9/10, T10/11, T11/12, T12/L1 (Fujimori 2012) | each way 2.7 (0.6), 2.6 (0.8), 1.3 (0.7), 0.5 (0.4) | 13 healthy males, CT supine, maximum trunk rotation | S8 | `fetch-summary` (quote) - CONFIRMED |
| T1..T9 per level (same) | 1.2, 1.6, 1.4, 1.6, 1.8, 1.9, 2.3, 2.5 (T1/2..T8/9) | same | S8 | `fetch-summary` |
| T1 relative to L1 | 24.9 (4.9) each way | same | S8 | `fetch-summary` (quote) |
| Sum T9/10..T12/L1 | 7.1 each way | | `derived` S8 | `derived` |
| Fujii 2007, at 45 deg trunk rotation, each way | T12/L1 1.2 (0.4), L1/2 1.3 (0.5), L2/3 1.4 (0.3), L3/4 1.7 (0.6), L4/5 1.7 (0.6), L5/S1 1.6 (0.7) | 10 healthy (6 M, 4 F), age 26.4, supine MRI with trunk rotated; max trunk rotation 56.1 (7.5) | S9 | `fetch-summary` (quotes) |
| Fujii sum L1-S1 | 7.7 each way at 45 deg trunk rotation | | `derived` | `derived` |
| Fujii coupled LB at 45 deg | -1.6, -3.0, -3.4, -1.6 (L1/2..L4/5, opposite side); T12/L1 0.9, L5/S1 0.6 same side | | S9 | `fetch-summary` (quote) |
| Fujii coupled flexion at 45 deg | 0.8, 1.0, 1.3, 0.9, 1.9 (L1/2..L5/S1) | | S9 | `fetch-summary` (quote) |
| Li 2009 standing twist, "range" | L2/3 2.5 (2.3), L3/4 2.4 (2.6), L4/5 2.9 (2.1) | 8 asymptomatic, weight-bearing standing, dual fluoroscopy | S6 | `fetch-summary` (quote). Whether L-R or one side not confirmed; if L-R, each way about 1.2-1.5 |
| Shin 2013 dynamic standing twist, L-R | L2/3 6.7 (3.0), L3/4 4.4 (1.2), L4/5 6.4 (2.2), L5/S1 6.4 (2.6); L2-S1 23.9 (4.0) | 8 (7 M, 1 F), age 40-60, maximal L-R dynamic rotation standing | S10; methods: "to maximal left and then to maximal right in a standing position" | `fetch-summary` (quote) |
| Shin 2013 each way | 3.4, 2.2, 3.2, 3.2 | | `derived` /2 | `derived` |
| Pearcy 1985 summary | "approximately 2" (deg) per joint, L3/4 and L4/5 slightly more | 10 males | S1 | `fetch-summary` (quote; whether each way or total not confirmed) |
| Xu 2022 | predominant torsion rotation 14.82 (6.34) | | S7 | `fetch-summary`; outlier, as R1 noted |
| Regional (skin markers), max rotation each way | T9-T12 18-19, T12-L3 11-12, L3-S1 6-7 (n=11 men) | 3D motion capture | S11 Table 2 | `fetch-summary`; whether segment-relative or cumulative not confirmed; do not use per level |

Reading: pelvis-to-T9 twist each way at maximum voluntary rotation is about 7 deg in T9/10-T12/L1 (S8) plus about 7-8 deg
in L1-S1 (S9; S10 gives about 12 deg L2-S1 in older, dynamic standing). T9/10 and T10/11 carry the most (2.6-2.7);
T12/L1 the least (0.5-1.2: S8 0.5, S9 1.2).

## 3. Trunk twist in walking

| quantity | value | subjects / speed | source | how read |
|---|---|---|---|---|
| Trunk-pelvis transverse ROM (max minus min of relative angle) | 14.4 (3.9) at self-selected 1.41 m/s; 11.9 (2.7) at 1.0 m/s; 15.3 (4.3) at 1.4 m/s | 26 uninjured male controls | S12 Table 2 (CTR rows); definition: "the difference between the maximum and minimum relative trunk-pelvic angles" | `fetch-summary` (rows + quote); trunk marker set not stated |
| Same, frontal and sagittal | frontal 11.9 / 8.7 / 12.1; sagittal 2.9 / 2.7 / 2.8 | same | S12 | `fetch-summary` |
| Trunk ROM (thorax rel. pelvis), pelvis ROM, thorax ROM | 6.0 (2.2), 4.9 (1.6), 3.4 (1.0) | healthy controls, 1.06 m/s treadmill, unperturbed | S13 Table 2 | `fetch-summary`; n of controls not read |
| Huthwelker 2023 rotation ROM | T1 1.8, T7 14.6, T12 8.8, L1 7.8, L4 5.8, pelvis 5.2 | 201 (132 F), treadmill 5 km/h (1.39 m/s), surface topography | S14 Table 3 | `fetch-summary` - CONFIRMED (frame of reference assumed global) |
| Crosbie 1997 regional twist, p-p | lower thoracic 4.0, lumbar 4.5, pelvis 4.0 | 108, 1.3 m/s | as in design doc | not rechecked (no open copy found) |
| Speed effect (Yang 2013) | thorax and L1 angular displacement decreased with speed, pelvis and L5 increased; peak sequence pelvis, L5, L3, L1, thorax | 9 young females, 0.40, 0.93, 1.47 m/s | S15 abstract | `fetch-summary` (quotes); degrees not reached |
| Thorax-pelvis relative phase | "around minus 20 degrees in slow walking (1 km/h)" | | S16 intro | `fetch-summary` (quote) |
| C7-sacrum, T8-sacrum minimum transverse amplitude | 5.1, 2.8 | pooled 0.67-1.56 m/s, thoracic pain study | S17 | `fetch-summary`; pooled, weak |

Reading: thorax relative to pelvis twists 12-15 deg peak-to-peak (6-8 each way) at 1.0-1.4 m/s in S12 (male); 6 deg at 1.06 m/s
in S13. The spread (6 to 15) is larger than the speed effect. No source split the relative twist lumbar vs thoracic with
degrees, other than Crosbie and Huthwelker (already in the design doc).

## 4. Shock, wobble, cadence

| quantity | value | subjects / conditions | source | how read |
|---|---|---|---|---|
| (a) Peak shank vs L3 acceleration, walking | shank 1.58 (0.81) g, L3 0.48 (0.24) g shod; barefoot 2.87 (1.2) g vs 0.59 g | 27 (15 F), 1.21-1.23 m/s overground | S18 | `fetch-summary` (quotes) |
| L3 / shank peak ratio | 0.30 shod, 0.21 barefoot | | `derived` S18 | `derived` |
| Impact band | 12-25 Hz (introduction) | | S18 | `fetch-summary` |
| Head vs tibia, RUNNING | tibia impact peak 3.25-4.19 g; head impact peak 1.16-1.46 g; head/tibia about 0.36 at preferred stride (1.20/3.25 PSF: 0.37) | running, 5 stride-frequency conditions | S19 Table 1 | `fetch-summary`; running, not walking |
| Head/tibia transfer function | impact band 9-20 Hz: -87 to -107 dB integrated; active band 3-8 Hz: -8.7 to +2.3 dB | running | S19; "Transfer Function (dB) = 10 x log10(PSD_Head / PSD_Tibia)", integrated over band | `fetch-summary`; integrated-dB values are not a per-frequency attenuation; use only qualitatively: near-unity at 3-8 Hz, strong attenuation at 9-20 Hz |
| Heel-strike impulse | "less than five milliseconds"; "frequency components of up to 75 Hertz"; skin transducers lose only high-frequency content (Light 1980) | literature review in a 1988 thesis | S20 | `fetch-summary` (quotes) |
| Heel-strike impact duration | "about 5 ms" | | S21 abstract (Folman, Wosk, Voloshin 1986) | `fetch-summary` (quote) |
| Voloshin and Wosk 1982 tibia-to-head attenuation | not found | | searched; only citations without values | `unsourced` |
| Pelvis-to-head attenuation coefficients (walking, women) | defined CPH = (1 - RMS_H/RMS_P) x 100, values only in figures | 16 young women, 1.30 m/s | S22 | `fetch-summary`; numbers `unsourced` |
| (b) Standing whole-body vertical resonance | "A principal peak of the apparent mass of subjects standing normally was found in the 4 to 6 Hz frequency range"; falls about 1.5 Hz as vibration rises 0.125 to 2.0 m/s^2 rms | 32 subjects (apparent mass) | S23 (Matsumoto PhD 1999) | `fetch-summary` (quote) |
| Standing whole-body damping ratio | not reached (model chapter truncated) | | S23 | `unsourced`; `recalled, unsourced`: about 0.3-0.5 for single-DOF fits |
| Trunk sagittal, reflex model (standing, pelvis restrained, isometric extension 20-50 % MVE) | intrinsic stiffness 1280-2116 N/m; reflex loop natural frequency 8.7-9.5 Hz, damping ratio 0.53-0.66 | 11 healthy males | S24 | `fetch-summary`; these omega_n and zeta describe the fitted reflex filter, NOT the trunk's mechanical mode |
| Trunk effective rotational stiffness (quick release, semi-seated) | orthosis added 160 Nm/rad = 27 %, so baseline about 590 Nm/rad averaged over directions | 14 healthy (3 F) | S25 | `fetch-summary`; baseline `derived` |
| Trunk damping (same) | extension 33.4 (26.1), axial rotation 47.8 (36.0) Nms/rad | same | S25 | `fetch-summary`; flexion, LB in figures only |
| Apparent axial trunk stiffness, walking | 124 (54) Nm/rad (forward model), 101 (37) (inverse dynamics); damping not reported | 15 healthy males, 4 km/h | S16 | `fetch-summary` (quotes) |
| (c) Cadence, young women | 1.68, 1.94, 2.14 steps/s at 1.04, 1.32, 1.62 m/s (100.8, 116.4, 128.4 steps/min) | 20 active women, age 20 | S26 | `fetch-summary`; steps/min `derived` x60 |
| Cadence at 1.40 m/s, women | about 2.0 steps/s (119 steps/min); stride about 1.0 Hz | | `derived`, linear between S26 points | `derived` |
| Stride frequency, young women | 0.93 Hz at 1.30 m/s (1.86 steps/s, 112 steps/min) | 16 young women | S22 Table 1 | `fetch-summary` |
| Cadence, mixed | 111.85 (6.69) steps/min at preferred 1.32 m/s; 126.49 at 1.78 m/s | 13 (6 F), age 23 | S27 Table 1 | `fetch-summary` |

Reading: the reference for a robot trunk is a body whose lumbar level sees about 0.2-0.3 of the shank peak in walking,
whose head sees about 0.35-0.4 of the tibial peak even in running, with gait energy at 1-2 Hz (stride/step), the
impact transient at about 10-25 Hz and passing almost unattenuated below about 8 Hz. Whole-body standing vertical resonance
sits at 4-6 Hz. No source gave a mechanical trunk pitch/roll natural frequency with damping ratio; what exists is stiffness
(100-600 Nm/rad depending on task) and damping (33-48 Nms/rad).

## 5. In vitro stiffness and damping of lumbar segments

| quantity | value | conditions | source | how read |
|---|---|---|---|---|
| Rotational stiffness FE / LB / AR | 0.88/1.3/1.9; 0.92/1.9/2.7; 0.85/1.7/2.2 N m/deg at 0/250/500 N preload | R1 (Stokes and Gardner-Morse database) | R1 | not rechecked (uvm.edu refused) |
| Phase (loss) angle, vertebra-disc-vertebra | at 1 Hz: compression 5.7, LB 7.7, FE 5.4, AR 3.4 deg; at 0.01 Hz: 6.8, 6.3, 8.8, 5.4 | 9 specimens, 7 lumbar spines (2 F), age 41.9; 0.001-1 Hz | S28 Table 2 (Costi, Stokes, Gardner-Morse, Iatridis, Spine 2008;33:1731) | `fetch-summary` |
| Stiffness rise 0.001 to 1 Hz | compression 45 %, LB 29 %, flexion 51 %, extension 83 %, AR 26 % | same | S28 | `fetch-summary` |
| Loss factor eta = tan(phase) at 1 Hz | FE 0.095, AR 0.059, LB 0.135, compression 0.100 | | `derived` S28 | `derived` |
| Equivalent viscous damping ratio zeta about eta/2 | 0.03-0.07 | | `derived` | `derived`; the motion segment alone is lightly damped; trunk damping comes from muscle |
| Energy dissipated per cycle / peak stored, 2 pi eta | FE about 0.6, AR about 0.37 | | `derived` | `derived` |

## 6. Rib 10 and the costal cartilage

| quantity | value | conditions | source | how read |
|---|---|---|---|---|
| Ribs 8-10 attachment | "For ribs 8–10, the costal cartilages are attached to the cartilage of the next higher rib." Ribs 8-12 "do not attach directly to the sternum" | textbook | S29 | `fetch-summary` (quotes) |
| Ribs 11-12 | "short ribs that do not attach to the sternum at all" | | S29 | `fetch-summary` (quote) |
| Rib 10 floating as a variant | not quantified | search hit (painscience blog) only, not read | `unsourced` |
| AR ROM, intact cage vs monosegment (ribs removed), +/-5 N m | T7/8 3.2 -> 6.6; T9/10 2.9 -> 6.2; T11/12 2.7 -> 4.0 | 8 male thoracic spines C7-L1 with rib cage | S30 (Liebsch and Wilke 2020) | `fetch-summary` (whether ROM is total or each way not confirmed) |
| Stepwise increase at T9/10 | +22 % after cutting sternal/cartilage links, +62 % after separation, +9 % after rib removal | same | S30 | `fetch-summary`; the T11/12 changes were not significant |
| Rib cage share of AR restraint at T9/10 | about 53 % ((6.2 - 2.9)/6.2) | | `derived` S30 | `derived` |
| Anterior rib cage removal effect, whole thoracic | AR +94 %, FE +52 %, LB +42 % | | Liebsch 2017, already in design doc | not rechecked |
| Costovertebral joint rotation range; costal arch tolerance to twist between T10 and upper thorax | not found | | searched Liebsch 2019/2020, anatomy texts | `unsourced` |

Reading: rib 10 is a false rib that reaches the sternum only through rib 9's cartilage, so it is a compliant link; still,
cutting the sternal/cartilage connections raised T9/10 twist by 22 % in vitro, so the lower cage is not free. No number for
the twist the costal arch can absorb was found.

## 7. Visibility under the skin

No quantitative source found for the visible or palpable step between adjacent spinous processes in axial rotation.
Searches for palpation studies of segmental rotation returned nothing with a threshold. `unsourced`. Huthwelker 2023 (S14)
shows surface topography detects 1.8-14.6 deg vertebral-level rotation through skin during gait, which bounds detectability
of regional, not per-level, twist.

## 8. Prior art (short)

| mechanism | example | note | source | how read |
|---|---|---|---|---|
| (a) stacked spherical joints + elastic elements + tendons | Kotaro (JSK) | 5 spherical joints, silicone-rubber discs, tension springs as ligaments, >= 4 tendons per joint | R1 (core.ac.uk 322385987) | R1 |
| (a) | Kenshiro (JSK) | 11 spine DOF, 76 trunk muscles | R1 (IEEE Spectrum) | R1; twist handling and wiring not stated |
| (a) | Kengoro, Roboy, ECCE | search hits only (Roboy: archive.air.in.tum.de marques2010.pdf, ECCE) | not read (budget) | `unsourced` |
| (b) elastomer discs + cables | "Design and Performance Analysis of Robotic Vertebral-Disc Unit with Cable-Driven Mechanism", PMC11429531 | title from search only | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11429531/ | not read |
| (b) | Ali and Abdullah 2025 (TPU cords, rod-end bearings, AR +/-0.41 per vertebra) | | R1 | R1 |
| (c) single waist yaw + flexible spine above | Aldebaran WO2013178772A1 (flexible rod bends, does not twist; yaw elsewhere) | | R1 | R1; no other example sourced |

## Source list

- S1 Pearcy MJ. Stereo radiography of lumbar spine motion. Acta Orthop Scand Suppl 212, vol 56, 1985. https://actaorthop.org/actao/article/download/23296/27226/71829 . Quotes: "It was apparent that for the lumbar spine as a whole three quarters of the total range" / "of flexion plus extension consisted of flexion from the upright position."; "The range of flexion plus extension at each lumbar intervertebral joint is approximately 14"; "There are approximately 2" of axial rotation at each joint with L3/4 and L4/5 being slightly more"; "Lateral bending of approximately 10" occurs at the upper three levels while". Table 5 caption "Total voluntary movements at each intervertebral level. Values given in degrees. Mean SD (range)." Subjects: FE 11 males (age 25-36), AR 10, LB 10.
- S2 Berry DB, Hernandez A, Onodera K, Ingram N, Ward SR, Gombatto SP. Lumbar spine angles and intervertebral disc characteristics with end-range positions in three planes of motion in healthy people using upright MRI. J Biomech 2019;89:95-104. https://muscle.ucsd.edu/pubs/pdf/Berry_JB_2019.pdf . Rows: "Sagittal Standing 1.7(0.4) 5.0(0.7) 8.7(0.7) 12.4(1.0) 11.1(1.2)"; "Prone extension 8.7(0.8) 8.7(1.1) 11.1(0.8) 15.4(1.1) 18.1(1.6)"; "Sitting flexion [-]1.1(0.6) [-]1.3(0.4) [-]1.1(0.5) [-]0.8(0.7) 3.0(0.8)".
- S3 Breen A et al. A reference database of standardised continuous lumbar intervertebral motion analysis... Front Bioeng Biotechnol 2021;9:745837. https://pmc.ncbi.nlm.nih.gov/articles/PMC8503612 . Rows: "RoM L2-3 | 9.5 (3.87)", "RoM L3-4 | 10.6 (2.96)", "RoM L4-5 | 10.4 (3.93)", "RoM L5-S1 | 5.7 (5.60)".
- S4 Aiyangar A, Zheng L, Anderst W, Zhang X. Apportionment of lumbar L2-S1 rotation across individual motion segments during a dynamic lifting task. J Biomech 2015;48:3718-3724. https://stacks.cdc.gov/view/cdc/203201/cdc_203201_DS1.pdf . Table 2 "Maximum intervertebral extensions during the lifting task": "L2–L3 9.9 1.5", "L3–L4 10.7 1.4", "L4–L5 12.1 2.0", "L5–S1 9.6 2.1", "L2–S1 43.6 4.4".
- S5 Byrne RM et al. Segmental variations in facet joint translations during in vivo lumbar extension. J Biomech 2018;70:88-95. https://stacks.cdc.gov/view/cdc/210910/cdc_210910_DS1.pdf . Table 4 rows "L2-L3 1.9 ± 1.0 9.9 ± 1.5" etc. (coupled LB, sagittal extension).
- S6 Li G, Wang S, Passias P, Xia Q, Li G, Wood K. Segmental in vivo vertebral motion during functional human lumbar spine activities. Eur Spine J 2009;18:1013-1021. https://pmc.ncbi.nlm.nih.gov/articles/PMC2899583 . "The flexion ranges were 5.4 ± 3.8°, 4.3 ± 3.4°, and 1.9 ± 1.1° for L2-3, L3-4, and L4-5 levels, respectively."; "The twist rotation ranges were 2.5 ± 2.3° for L2-3, 2.4 ± 2.6° for L3-4, and 2.9 ± 2.1° for L4-5."
- S7 Xu F et al. The 6 degrees-of-freedom range of motion of the L1-S1 vertebrae in young and middle-aged asymptomatic people. Front Surg 2022;9:1002133. https://pmc.ncbi.nlm.nih.gov/articles/PMC9643460/ (values as summarised; no verbatim quote obtained).
- S8 Fujimori T, Iwasaki M, Nagamoto Y, et al. Kinematics of the thoracic spine in trunk rotation: in vivo 3-dimensional analysis. Spine 2012;37(21):E1318-E1328. https://www.researchgate.net/publication/228444320_Kinematics_of_the_Thoracic_Spine_in_Trunk_Rotation_In_Vivo_3-Dimensional_Analysis . "2.7° ± 0.6° at T9–T10, 2.6° ± 0.8° at T10–T11, 1.3° ± 0.7° at T11–T12, and 0.5° ± 0.4° at T12–L1."; "Mean (± SD) relative rotational angles of T1 with respect to L1 to 1 side were 24.9° ± 4.9° in maximum trunk rotation."
- S9 Fujii R et al. Kinematics of the lumbar spine in trunk rotation: in vivo three-dimensional analysis using magnetic resonance imaging. Eur Spine J 2007;16:1867-1874. https://pmc.ncbi.nlm.nih.gov/articles/PMC2223353 . "1.3 ± 0.5° at L1/2, 1.4 ± 0.3° at L2/3, 1.7 ± 0.6° at L3/4, 1.7 ± 0.6° at L4/5, and 1.6 ± 0.7° at L5/S1."; "1.2 ± 0.4° at T12/L1"; "Ten healthy volunteers (six men and four women)"; "The mean (±SD) angle of axial rotation of the trunk from neutral to maximum positions was 56.1 ± 7.5°." (journal pages `recalled, unsourced`.)
- S10 Shin JH, Wang S, Yao Q, Wood KB, Li G. Investigation of coupled bending of the lumbar spine during dynamic axial rotation of the body. Eur Spine J 2013;22:2671-2677. https://pmc.ncbi.nlm.nih.gov/articles/PMC3843802 . "The range of axial rotation of L2–S1 from maximal left to right axial rotation was 23.9° ± 4.0°."; "Eight asymptomatic subjects (M/F, 7/1; age, 40–60 years)."
- S11 Sugaya T, Sakamoto M, Nakazawa R, Wada N. Relationship between spinal range of motion and trunk muscle activity during trunk rotation. J Phys Ther Sci 2016;28:589-595. https://pmc.ncbi.nlm.nih.gov/articles/PMC4793016 .
- S12 Unnamed accepted manuscript (trunk-pelvis motion in amputees vs controls), J Biomech 2017 (online), 70:249-254, doi 10.1016/j.jbiomech.2017.11.026. https://pmc.ncbi.nlm.nih.gov/articles/PMC5844821/table/T2 . Rows "CTR, SSW (1.41 m/s) 2.9 (0.9) 11.9 (3.5) 14.4 (3.9)"; "CTR, Controlled Speed 1 2.7 (0.8) 8.7 (2.9) 11.9 (2.7)"; "CTR, Controlled Speed 2 2.8 (0.9) 12.1 (3.3) # 15.3 (4.3) #" (sagittal, frontal, transverse; speeds 1.0 and 1.4 m/s). Title and authors not visible to the tool.
- S13 Prins MR, van der Wurff P, Meijer OG, Bruijn SM, van Dieën JH. Mechanical perturbations of the walking surface reveal unaltered axial trunk stiffness in chronic low back pain patients. PLoS One 2016, doi 10.1371/journal.pone.0157253. https://pmc.ncbi.nlm.nih.gov/articles/PMC4911008 . "During all trials participants walked at 3.8 km/h (1.06 m/s)."
- S14 Huthwelker J et al. Reference values and functional descriptions of transverse plane spinal dynamics during gait based on surface topography. Hum Mov Sci 2023;88:103054. https://www.unimedizin-mainz.de/fileadmin/kliniken/physik_therapie/Dokumente/Praevention/IPTPR/Huthwelker_Reference_values_gait_HMS_2023.pdf . "a cohort of 201 healthy participants walking on a treadmill at a given walking speed of 5 km/h."
- S15 Yang, Yoshida, Hortobagyi, Suzuki. Interaction between thorax, lumbar, and pelvis movements in the transverse plane during gait at three velocities. J Appl Biomech 2013;29:261-269. https://research.rug.nl/en/publications/interaction-between-thorax-lumbar-and-pelvis-movements-in-the-tra/ . "angular displacement in the thorax and L1 decreased but increased at the pelvis and L5".
- S16 Prins MR, Bruijn SM, Meijer OG, van der Wurff P, van Dieën JH. Axial thorax-pelvis coordination during gait is not predictive of apparent trunk stiffness. Sci Rep 2019;9:1066. https://pmc.ncbi.nlm.nih.gov/articles/PMC6355803/ . "The average stiffness estimate as obtained by the forward dynamic model was 124 (SD 54) (Nm/rad)"; "...and that as obtained through inverse dynamics was 101 (SD 37) (Nm/rad)."
- S17 Wessel J, Pierrynowski MR, Pennell K, Woodhouse LJ. BMC Musculoskelet Disord 2013;14:345. https://bmcmusculoskeletdisord.biomedcentral.com/track/pdf/10.1186/1471-2474-14-345 .
- S18 James DC, Mileva KN, Cook DP. Low-frequency accelerations over-estimate impact-related shock during walking. J Electromyogr Kinesiol (accepted manuscript). https://openresearch.lsbu.ac.uk/download/cd0a6dc9f71b95d40eeb0f7336bfa350663ad49d730f58b78fcf575c695c00ab/861940/JEK-D-13-00246R1%20LSBU%20RO.pdf . "2.87 ± 1.2 vs. 1.58 ± 0.81g"; "0.59 ± 2.5 vs. 0.48 ± 0.24g" (SD as extracted; likely 0.25).
- S19 Busa MA, Lim J, van Emmerik REA, Hamill J. Head and tibial acceleration as a function of stride frequency and visual feedback during running. PLoS One 2016;11:e0157297. https://pmc.ncbi.nlm.nih.gov/articles/PMC4896625/ .
- S20 Zhang (Iowa State University thesis, 1988). https://behost.lib.iastate.edu/DR/Zhang_ISU-1988-Z61.pdf . "frequency components of up to 75 Hertz"; "less than five milliseconds"; "only high-frequency components were lost to a skin mounted transducer due to the soft tissue damping effect."
- S21 Folman Y, Wosk J, Voloshin A, et al. Cyclic impacts on heel strike... Arch Orthop Trauma Surg 1986;104:363-365. https://link.springer.com/article/10.1007/BF00454431 .
- S22 Mazzà C, Iosa M, Pecoraro F, Cappozzo A. Control of the upper body accelerations in young and elderly women during level walking. J Neuroeng Rehabil 2008;5:30. https://pmc.ncbi.nlm.nih.gov/articles/PMC2596778 .
- S23 Matsumoto Y. PhD thesis, University of Southampton, 1999. https://eprints.soton.ac.uk/164393/1/PhDthesis_ym_1999_unprotected1.pdf . Quote in table 4.
- S24 Moorhouse KM, Granata KP. Role of reflex dynamics in spinal stability: intrinsic muscle stiffness alone is insufficient for stability. J Biomech 2007;40(5):1058-1065. https://pmc.ncbi.nlm.nih.gov/articles/PMC1851677 .
- S25 Cholewicki J, McGill KC, Shah KR, Lee AS. The effects of a three-week use of lumbosacral orthoses on trunk muscle activity and on the muscular response to trunk perturbations. BMC Musculoskelet Disord 2010;11:154. https://pmc.ncbi.nlm.nih.gov/articles/PMC2912792 .
- S26 Winiarski S, Pietraszewska J, Pietraszewski B. Three-dimensional human gait pattern: reference data for young, active women walking with low, preferred, and high speeds. Biomed Res Int 2019. https://pmc.ncbi.nlm.nih.gov/articles/PMC6335661/ .
- S27 Kavanagh JJ. Lower trunk motion and speed-dependence during walking. J Neuroeng Rehabil 2009;6:9. https://pmc.ncbi.nlm.nih.gov/articles/PMC2674051 .
- S28 Costi JJ, Stokes IA, Gardner-Morse MG, Iatridis JC. Frequency-dependent behavior of the intervertebral disc in response to each of six degree of freedom dynamic loading. Spine 2008;33(16):1731-1738. https://www.uvm.edu/~istokes/pdfs/freq.pdf .
- S29 OpenStax Anatomy and Physiology, 7.4 The thoracic cage. https://openstax.org/books/anatomy-and-physiology/pages/7-4-the-thoracic-cage .
- S30 Liebsch C, Wilke HJ. Rib presence, anterior rib cage integrity, and segmental length affect the stability of the human thoracic spine: an in vitro study. Front Bioeng Biotechnol 2020;8:46. https://pmc.ncbi.nlm.nih.gov/articles/PMC7018667 .

## What could not be sourced

- Pearcy 1984 per-level flexion/extension split (8/5, 10/3, 12/1, 13/2, 9/5): its table exists in S1 but the OCR is unreadable
  through the fetch tool; no review, thesis or open chapter reproducing it was found. Remains `unsourced`. Cross-checks S2-S4
  support the shape (small mid-lumbar extension, larger flexion), not the exact numbers. A direct read of S1's scanned page
  (Table 5/6) would settle it if the host can be allowed.
- Pearcy and Tibrewal 1984 per-level AR: not reached; only S1's summary "approximately 2" per joint.
- Whether Li 2009 (S6) twist and Liebsch 2020 (S30) AR ROM are full L-R or one side.
- Voloshin and Wosk 1982, Light 1980, Shorten and Winslow 1992, Ratcliffe and Holt 1997: no values reached; tibia-to-head
  attenuation in WALKING not sourced (S18 gives shank-to-L3; S19 head/tibia is running).
- Standing whole-body damping ratio (Matsumoto and Griffin 1998/2003, ISO 5982): resonance 4-6 Hz sourced, damping not.
- A mechanical trunk pitch/roll natural frequency with damping ratio from perturbation studies; Gardner-Morse and Stokes trunk
  stiffness not reached (fetch budget).
- Costovertebral joint rotation range; twist the costal arch tolerates between T10 and the upper thorax; prevalence of a
  floating rib 10.
- Any quantitative visibility/palpability threshold for spinous-process rotation.
- Kengoro, Roboy, ECCE, tensegrity spines, cable-driven vertebral-disc unit (PMC11429531): titles only, not read.
- In vitro torsion stiffness was not rechecked (R1 values stand); per-level in vitro hysteresis energy ratios not found
  (S28 gives phase angle only).
