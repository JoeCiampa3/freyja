# dg-002-knee: sources for numbers that are not in the repo

Each entry says what was read and how. "Read through a text extraction" means the number came from a machine reading of the page or PDF in
this session, not from the PDF's own table seen by eye; such numbers are to be checked against the original before a record that rests on
them is accepted.

## Walking data

- Camargo, Ramanathan, Flanagan, Young 2021, J. Biomech. 119:110320 (CC BY 4.0; data/camargo2021/ATTRIBUTION.md). The trials in
  `data/knee_trials_*.npy` are the repo's own gait pipeline (`walk_treadmill`, method A_filtered, rigid trunk) run on the PC by
  `emit_knee_trials.py`; `knee_trials.json` holds the commit, the model and snapshot hashes and each file's sha256.

## An independent walking measurement (a1_demand.py, C17)

- Lerner, Haight, DeMers, Board, Browning 2013, J. Appl. Biomech. 30(2):197-205, "The effects of walking speed on tibiofemoral loading estimated
  via musculoskeletal modeling", Table 2, 10 healthy adults, level walking, net muscle moments by inverse dynamics: peak knee extension moment
  0.32 (SE 0.10) N m/kg at 0.75 m/s, 0.57 (0.10) at 1.25 m/s, 0.77 (0.08) at 1.50 m/s. Read through a text extraction of the PMC copy
  (PMC4423394). Used: linear interpolation to 1.4 m/s (0.69 N m/kg), times 64.935 kg.

## Stairs and sit-to-stand (the `[design]` rows of a4_lever.py)

- Whatling, Holt 2010, Proc. IMechE Part H 224(9):1085-1093, stair climbing in 10 subjects, step 0.16 m. Peak knee flexion moment, two reported
  values each: ascent 0.86 +- 0.18 and 0.79 +- 0.21 N m/kg; descent (second peak) 0.97 +- 0.19 and 1.17 +- 0.25 N m/kg; peak knee flexion 88 to
  90 degrees. Read through a text extraction of the author manuscript. Used: the higher descent value, mean + 1.645 SD = 1.58 N m/kg, times
  64.935 kg = 102.6 N m, required over 40 to 90 degrees of flexion because the paper's angle at the peak was not read. `[design]`: the choice
  of the higher value, of the 95th percentile and of the angle band.
- Yoshioka, Nagano, Himeno, Fukashiro 2007, BioMed. Eng. OnLine 6:26, sit-to-stand from a 0.40 m seat by computed strategies: the peak knee
  moment per leg runs from 0.51 to 1.97 N m/kg with the strategy; the hip and knee peaks sum to about 1.53 N m/kg at the least. Read through a
  text extraction. Used: 1.0 N m/kg per knee = 64.9 N m over 85 to 100 degrees, `[design]`: a value inside the cited range, chosen as a
  knee-and-hip-shared rise, not measured.
- Lin, Lu, Hsu 2004, Biomed. Eng. Appl. Basis Commun. 16(2):101-108: stair ascent 15.6 % and descent 13.3 % of body weight times leg length.
  Read through a text extraction; the normalisation was not confirmed, so it is a cross-check only and no number here uses it.
- Riener, Rabuffetti, Frigo 2002 (cited in the project's notes for stairs) was not read. `[source needed]` wherever it would be cited.

## The screw (a4_lever.py)

- Steinmeyer, catalogue "Large ball screws 16 - 125 mm", positioning ball screws, single nut, nominal diameter 16 mm (catalogue page 90):
  series 1416, lead 4 mm, 3 circuits: Ca 8.9 kN, C0a 11.4 kN; lead 5 mm, 3 circuits: Ca 10.1 kN, C0a 12.0 kN; nut body 28 mm, flange 48 mm,
  length 49 to 54 mm; 4 circuits: 11.4 and 12.9 kN. Read through a text extraction of the PDF; the extraction itself warns that its column
  assignment should be checked against the original.
- Life: L10 = (Ca / F_m)^3 x 1e6 revolutions with F_m the cubic mean load weighted by revolutions: the standard rolling-contact life relation
  (ISO 3408-5), stated here from general knowledge, not read from a source in this session: `[source needed]`.
- Screw efficiency 0.90, sensitivity 0.85: `[est.]`. Lug radius 8 mm and width 16 mm, the housing allowances of `kneegeom.housing`, the nut
  tube's 2 mm wall, the roll-up's `[est.]` masses: `[est.]`, each named where it is used.

## The stand-in reducer (a5_a6_checks.py)

- Harmonic Drive CSG-25-50, from the vendor's CSG LW brochure: rated 51 N m at 2000 rpm, repeated-peak limit 127 N m, average-torque limit
  72 N m, momentary-peak limit 242 N m, 1.1 kg for the lightweight unit (1.5 kg standard). Read through a text extraction that assigned the
  table's rows by position; to be checked against the PDF.

## Repo inputs

- Fall basis: decisions/0037 (knee row: 260 J, s_res 55 / 28 / 14 mm at 10 / 20 / 40 kN), decisions/0044 (the knee concept record owns the knee
  zone), data/falls/room.json and memo 59 (the anterior ray reading, 51.03 mm).
- Sizing rows: decisions/0009 D3, D4, D6; decisions/0046 D1 (T_rep of a gearless entry). Working life: decisions/0019 (5e7 strides).
- Envelope: data/envelope/cache/thigh_R.npz and shank_R.npz (release envelope-cache-d06247595f10), through tools/envelope.
