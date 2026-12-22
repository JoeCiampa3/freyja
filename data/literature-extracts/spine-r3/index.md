# Spine round 3: literature extracts, index

Extracts of tables and key numbers from the PDFs in `data/literature` (a gitignored folder on Joe's PC), made for the cloud run
dg-007-spine-column-r3, which cannot see that folder. Each extract quotes tables and numbers with page and table references and
states the conditions (in vivo or cadaver, sample, load, posture). Running text is limited to about a sentence of context per
table. Where a value was read from a page image instead of the text layer, the extract says so. Ambiguities are stated, not
resolved.

Tools: poppler `pdftotext -layout` and `pdftoppm` (render at 100-220 dpi) on Joe's PC. Nothing was added to the repo's
dependencies.

## The five topics: what the folder holds

| Topic | Data? | Where |
|---|---|---|
| 1. Per-level ROM, T1-S1 | Yes | Thoracic in vivo: [fujimori-2012](fujimori-2012.md) (axial rotation, T1-L1), [fujimori-2014](fujimori-2014.md) (lateral bending each way, T1-L1). Lumbar in vivo: [pearcy-1984](pearcy-1984.md) (axial rotation and lateral bending each way, L1-S1). Compilations: [white-panjabi-1990](white-panjabi-1990.md) Tables 2-1 to 2-5; [widmer-2019](widmer-2019.md) Fig. 3 pooled lumbar means. Thoracic flexion and extension per level only in White and Panjabi Table 2-3 (combined, "representative"). |
| 2. Trunk motion in walking | Thin | [crosbie-1997](crosbie-1997.md): peak-to-peak lower thoracic, lumbar and pelvis per axis, 108 adults at 1.3 m/s. No per-direction peaks printed. Huthwelker 2023 is not in the folder. |
| 3. Axis of axial rotation | Qualitative only | [white-panjabi-1990](white-panjabi-1990.md) Fig. 2-20 (thoracic) and lumbar text; [widmer-2019](widmer-2019.md) (one in vivo lumbar study, Xia 2010: axis ventral to the vertebral body); [crosbie-1997](crosbie-1997.md) (a cited assumption, about T7). No coordinates for any thoracic or thoracolumbar level. |
| 4. Motion segment and ligament stiffness | Regional only | [white-panjabi-1990](white-panjabi-1990.md) Table 1-8 (thoracic and lumbar FSU stiffness per direction, N m/deg and N/mm), Table 1-1 (disc), Table 1-9 (neutral zones), Tables 1-3 and 1-4 (ligament failure load and deformation, ligamentum flavum). No per-level stiffness, no stiffness of single ligaments in N/mm, no follower-load data. [widmer-2019](widmer-2019.md) lists only the moments and preloads of in vitro studies. |
| 5. Rib motion with twist or breathing | Yes, partial | [beyer-2017](beyer-2017.md) (breathing, in vivo, ribs 1 and 7 relative to the sternum), [liebsch-2019](liebsch-2019.md) (cadaver, 5 Nm spinal moments, text numbers only), [white-panjabi-1990](white-panjabi-1990.md) Tables 1-10 and 1-11 (rib and rib joint stiffness, cadaver). Luu 2021 is not in the folder. |

## Every file in `data/literature`

39 files: 38 PDFs and `desktop.ini`. Titles were checked on the title page of each file, not taken from the file name.

| File | Actual title (year) | Extract |
|---|---|---|
| `Beyer 2014.pdf` | Beyer et al., In-vivo analysis of sternal angle, sternal and sternocostal kinematics in supine humans during breathing, J Biomech 64:32-40 (2017). Misnamed: this is the Beyer 2017 paper. | [beyer-2017](beyer-2017.md) |
| `Chiu 1998.pdf` | Chiu and Robinovitch, Prediction of upper extremity impact forces during falls on the outstretched hand, J Biomech 31 (1998) | No relevant data (falls, wrist impact) |
| `Chou 2001.pdf` | Chou et al., Elbow load with various forearm positions during one-handed pushup exercise (2001) | No relevant data (elbow loads) |
| `Crosbie, Vachalathiti and Smith 1997, Patterns of spinal motion during walking.pdf` | Crosbie, Vachalathiti and Smith, Patterns of spinal motion during walking, Gait & Posture 5:6-12 (1997) | [crosbie-1997](crosbie-1997.md) |
| `Dumas 2015.pdf` | Dumas et al., Thorax and abdomen body segment inertial parameters adjusted from McConville et al. and Young et al. (2015) | No relevant data (segment inertia) |
| `Dumas et al 2007 BSIP Data.pdf` | Dumas, Cheze and Verriest, Adjustments to McConville et al. and Young et al. body segment inertial parameters, J Biomech 40 (2007) | No relevant data (segment inertia) |
| `Feldman and Robinovitch 2007.pdf` | Feldman and Robinovitch, Reducing hip fracture risk during sideways falls, J Biomech 40 (2007) | No relevant data (falls) |
| `Flash and Hogan 1985.pdf` | Flash and Hogan, The coordination of arm movements, J Neurosci 5 (1985) | No relevant data (arm trajectories) |
| `Fujimori 2012, thoracic twist in vivo.pdf` | Fujimori et al., Kinematics of the thoracic spine in trunk rotation: in vivo 3D analysis, Spine 37 (2012) | [fujimori-2012](fujimori-2012.md) |
| `Fujimori et al. 2014, thoracic spine in trunk lateral bending.pdf` | Fujimori et al., Kinematics of the thoracic spine in trunk lateral bending: in vivo 3D analysis, Spine J (2014). The real 2014 side-bend paper, not a copy of 2012 (checked: different title, text and hash). | [fujimori-2014](fujimori-2014.md) |
| `Fujiwara 2003.pdf` | Fujiwara et al., The first human-size humanoid that can fall over safely and stand-up again, IROS (2003) | No relevant data (robot falls) |
| `Gates 2016.pdf` | Gates et al., Range of motion requirements for upper-limb activities of daily living, AJOT (2016) | No relevant data (upper-limb joints) |
| `Hara 2016.pdf` | Hara et al., Predicting the location of the hip joint centres, impact of age group and sex, Sci Rep (2016) | No relevant data (hip joint centre) |
| `Kajita 2016.pdf` | Kajita et al., Impact acceleration of falling humanoid robot with an airbag, Humanoids (2016) | No relevant data (robot falls) |
| `Liebsch et al. 2019, rib cage kinematics in vitro.pdf` | Liebsch, Graf and Wilke, In vitro analysis of kinematics and elastostatics of the human rib cage during thoracic spinal movement, J Biomech 94 (2019) | [liebsch-2019](liebsch-2019.md) |
| `Lindenmann 2022, cervical motion review.pdf` | Lindenmann et al., Kinematics of the cervical spine under healthy and degenerative conditions: a systematic review, Ann Biomed Eng 50 (2022) | No T1-S1 data: cervical only (C7-T1 is its lowest level); not extracted |
| `Lo 2003.pdf` | Lo et al., On reducing hand impact force in forward falls, Clin Biomech 18 (2003) | No relevant data (falls) |
| `Magermans et al 2005 Requirements for upper extremity motions during.pdf` | Magermans et al., Requirements for upper extremity motions during activities of daily living, Clin Biomech 20 (2005) | No relevant data (shoulder and arm) |
| `Meyn's and Brujin 2013.pdf` | Meyns, Bruijn and Duysens, The how and why of arm swing during human walking, Gait & Posture (2013) | No relevant data: a review of arm swing; trunk and pelvis rotation discussed without numbers |
| `Olivieri 2019.pdf` | Olivieri et al., Experimental evaluation and modeling of passive falls in humanoid robots, Humanoids (2019) | No relevant data (robot falls) |
| `Pearcy and Tibrewal 1984, lumbar side bend and twist in vivo.pdf` | Pearcy and Tibrewal, Axial rotation and lateral bending in the normal lumbar spine measured by three-dimensional radiography, Spine 9(6):582-587 (1984). Scan, read from page images. Does not contain the per-level flexion/extension split (that is Pearcy, Portek and Shepherd 1984, Spine 9:294, not in the folder). | [pearcy-1984](pearcy-1984.md) |
| `Peeters Getting to the Point.pdf` | Peeters et al., Getting to the point: the influence of communicative intent on the kinematics of pointing gestures (conference paper) | No relevant data (pointing gestures) |
| `Robinovitch 1991.pdf` | Robinovitch, Hayes and McMahon, Prediction of femoral impact forces in falls on the hip, J Biomech Eng (1991) | No relevant data (falls) |
| `STM32F446 Reference Manual.pdf` | ST, STM32F446xx reference manual | No relevant data (microcontroller) |
| `Sabick 1999.pdf` | Sabick et al., Active responses decrease impact forces at the hip and shoulder in falls to the side, J Biomech 32 (1999) | No relevant data (falls) |
| `Schwarz 2022.pdf` | Schwarz et al., Characterization of stroke-related upper limb motor impairments across various upper limb activities, JNER 19 (2022) | No relevant data (upper limb) |
| `Simon-Martinez 2018.pdf` | Simon-Martinez et al., Age-related changes in upper limb motion during typical development, PLoS One (2018) | No relevant data (upper limb) |
| `The Journal of Bone and Joint Surgery  1979-07_ Vol 61 Iss 5.pdf` | JBJS American Volume 61-A(5), July 1979, whole issue (scan, 313 PDF pages). Contents checked on its contents pages; its range-of-motion paper, Boone and Azen, Normal range of motion of joints in male subjects (p 756), measures extremity joints only (checked). | No relevant data |
| `Valevicius 2019 Open Manuscript.pdf` | Valevicius et al., Characterization of normative angular joint kinematics during two functional upper limb tasks, Gait & Posture (2019) | No relevant data for the five topics: whole-trunk ROM during upper-limb object-transfer tasks only, not walking and not per level |
| `Widmer et al. 2019, lumbar kinematics systematic review.pdf` | Widmer et al., Kinematics of the spine under healthy and degenerative conditions: a systematic review, Ann Biomed Eng (2019) | [widmer-2019](widmer-2019.md) |
| `van-den-Kroonenberg-1995.pdf` | van den Kroonenberg, Dynamic models of human falls for prediction of hip fracture risk, PhD thesis, MIT (1995); scan, 158 PDF pages; title page checked | No relevant data (falls) |
| `desktop.ini` | Windows folder settings file, not a paper | n/a |
| `Books/Bioinspired Legged Locomotion_ Models, Concepts, C -- 2017 -- 40957801 -- 27e2d00c306d459429fd9b9aa337ec45 -- Anna’s Archive.pdf` | Sharbafi and Seyfarth (eds.), Bioinspired Legged Locomotion: Models, Concepts, Control and Applications, Elsevier (2017). Image-only scan with no text layer; the contents pages (v-xx) are missing from the PDF. | Not searched: no text to search and no contents to check; the subject (legged robot models and control) makes T1-S1 data unlikely, but that is not verified |
| `Books/Clinical Biomechanics of the Spine (2nd Edition).pdf` | White and Panjabi, Clinical Biomechanics of the Spine, 2nd ed., Lippincott (1990) | [white-panjabi-1990](white-panjabi-1990.md) |
| `Books/Make_ Electronics_ Learning by Discovery_ A hands-on primer -- Charles Platt -- ... -- Anna’s Arc.pdf` (full name truncated here; the path exceeds 260 characters) | Platt, Make: Electronics, 3rd ed. (2020) | No relevant data (electronics; text searched for the topic keywords, no spine data) |
| `Books/Modern Robotics (Mechanics, Planning, and Control) -- Kevin M_ Lynch, Frank C_ Park -- ... -- Ann.pdf` (full name truncated; path over 260 characters) | Lynch and Park, Modern Robotics, Cambridge (2017) | No relevant data (robot kinematics; screw axes, no human spine) |
| `Books/Shigley's mechanical engineering design (11th Ed_).pdf` | Shigley's Mechanical Engineering Design, 11th ed. | No relevant data (machine design) |
| `Books/The Art of Electronics (3rd edition) -- Horowitz, Paul, Hill, Winfield -- ... -- Anna’s Archive.pdf` (full name truncated; path over 260 characters) | Horowitz and Hill, The Art of Electronics, 3rd ed., Cambridge (2016) | No relevant data (electronics) |
| `Books/Winter's Biomechanics and Motor Control of Human Movement.pdf` | Winter, Biomechanics and Motor Control of Human Movement | No relevant data for the five topics: sagittal 2D walking marker data (Appendix A, rib cage and limb markers), no trunk angles per axis |

Note on the three long book names: their full paths exceed the Windows 260-character limit, so poppler could not open them in
place; they were copied to short names in a scratch folder and searched there.

## Named in the job but not in the folder

Searched by title on every file's first page; none is present under any name:

- Morita et al. 2013 (named in the job for topic 1).
- Fujii et al. 2007 (named in the job for topic 1).
- Huthwelker et al. 2023 (trunk motion in walking).
- Luu et al. 2021 (rib motion).
- Beyer 2017 is present, filed as `Beyer 2014.pdf`. Beyer et al. 2014 and 2015 (costovertebral joint kinematics, cited by it) are
  not.
- Pearcy, Portek and Shepherd 1984, Spine 9:294-297 (the per-level lumbar flexion and extension split). Only its
  flexion-plus-extension sums appear, in White and Panjabi Table 2-5.

Cited in the extracts, not in the folder, and likely useful for the open topics: Xia et al. 2010, J Biomech 43:1905-1909 (in vivo
lumbar axis of axial rotation; topic 3); Panjabi, Oxland, Yamamoto and Crisco 1994, JBJS Am 76:413 (lumbar load-displacement per
level; topic 4); Schultz, Benson and Hirsch 1974, J Biomech 7:303 (ribs; topic 5); Duprey et al. 2010 (costovertebral joint
stiffness; topic 5); Gregersen and Lucas 1967, JBJS Am 49:247 (thoracolumbar axial rotation in vivo, including walking; topics 1
and 2); Willems et al. (thoracic in vivo, skin sensors); Oxland et al. (thoracolumbar T11-L1, cadaver, 7.5 Nm). Years for
Willems and Oxland are not given in the text read and are left out.
