# Plastics for the pivot cup and stop pads: maker data

Spine round 4 primary source (memo 124, question 5). Read 2026-12-16. Source ids are those in `index.md`. Both makers say
their values are indicative, measured on dry specimens at 23 °C, and not for use as specification limits or alone as a basis
of design.

## Finding: no maker gives a creep or long-term compressive limit

None of the nine datasheets read states a creep modulus, a creep strain or a long-term compressive stress for any grade.
Ensinger's text calls PVX "high creep resistance", with no number. The short-term ISO 604 stresses at 1, 2 and 5 % strain
are the closest thing given. The two makers' ISO 604 values differ by up to about 1.8x for the same polymer, because their test
specimens and speeds differ (conditions below).

## Mitsubishi Chemical Group (MCAM), ISO and ASTM columns, 23 °C, dry

P1 to P5. Test conditions from each sheet's notes:
- ISO 604 compression: cylinders Ø 8 mm x 16 mm, 1 mm/min (note 10).
- ASTM D695: Ø 0.5" x 1" cylinders or 0.5" x 1" squares, 0.05"/min (note 11).
- ISO 7148-2 wear and friction: pin-on-disk, 3 MPa, 0.33 m/s, steel Ra 0.7–0.9 µm, 23 °C, 50 % RH (note 18).
- QTM 55007 dynamic COF: thrust washer on steel, 20 ft/min, 250 psi (note 20).
- Limiting PV at 100 FPM: thrust washer, pressure raised step by step until the plastic deforms or a temperature limit is
  reached, with a 4:1 safety factor applied to the posted value (note 21).
- Water absorption: ISO 62, discs Ø 50 x 3 mm; ASTM D570, 1/8" x 2" (notes 16, 17).

| Property | Method | Unit | Ertalyte TX PET-P (P1) | Ertalyte PET-P (P2) | Acetron GP / Ertacetal C POM-C (P3) | Ketron HPV PEEK (P4) | TIVAR 1000 Virgin UHMW-PE (P5) |
|---|---|---|---|---|---|---|---|
| Compressive stress at 1 / 2 / 5 % nominal strain | ISO 604 | MPa | 31 / 60 / 102 | 33 / 64 / 107 | 23 / 40 / 72 | 46 / 80 / 120 | 6.5 / 10.5 / 17 |
| Compressive strength | ASTM D695 | psi | 15,250 | 15,000 | 13,500 | 20,000 | 3,000 |
| Compressive modulus | — | — | not given | not given | not given | not given | not given |
| Tensile modulus | ISO 527-1/-2, 1 mm/min | MPa | 3,300 | 3,500 | 3,000 | 5,900 | 750 |
| Flexural modulus | ISO 178 | MPa | 3,160 | 3,300 | 2,660 | not given (ASTM D790: 1,100 ksi) | not given (ASTM D790: 87 ksi) |
| Shear strength | ASTM D732 | MPa | 59 | 55 | 55 | 69 | 33 |
| Dynamic coefficient of friction | ISO 7148-2 | – | 0.15-0.22 | 0.15-0.25 | 0.3-0.45 | 0.15-0.25 | 0.15-0.30 |
| Dynamic coefficient of friction | QTM 55007 | – | 0.19 | 0.2 | 0.25 | 0.21 | 0.12 |
| Wear rate | ISO 7148-2 | µm/km | 2 | 3 | 45 | 2 | 8 |
| Limiting PV at 100 FPM (SF 4) | QTM 55007 | ft.lbs/in².min | 6,000 | 2,800 | 2,700 | 20,000 | 3,000 |
| Limiting PV at 0.1 / 1 m/s, cylindrical sleeve bearings | — | MPa.m/s | 0.26 / 0.16 | 0.15 / 0.09 | 0.16 / 0.1 | 0.66 / 0.42 | 0.08 / 0.05 |
| Water absorption, 24 h at 23 °C | ISO 62 | % | 0.06 | 0.07 | 0.24 | 0.05 | 0.1 |
| Water absorption, saturation at 23 °C | ISO 62 | % | 0.47 | 0.50 | 0.80 | 0.35 | 0.1 |
| Heat deflection temperature, 1.8 MPa | ISO 75-1/-2 | °C | 75 | 80 | 100 | 195 | 42 |
| Continuous service temperature in air, 20,000 h | — | °C | 100 | 100 | 100 | 250 | 80 |
| Density | ISO 1183-1 | g/cm³ | 1.44 | 1.39 | 1.41 | (not read) | (not read) |
| Date of issue / revision (sheet footer) | | | 28/09/2026 | 20/10/2026 | 30/06/2026 | 20/10/2026 | 02/12/2026 |

The continuous service temperature row is the 20,000 h value at which tensile strength (measured at 23 °C) has fallen to
about 50 % (note 3).

## Ensinger, ISO, 23 °C

P6 to P9: Ensinger EU stock-shape datasheets, each dated 2023/07/19. Compression tests on 10 x 10 x 10 mm specimens at
5 mm/min for strength; compression modulus on 10 x 10 x 50 mm specimens, between 0.5 and 1 % compression. Water absorption
on Ø ca. 50 mm, h = 13 mm.

| Property | Method | Unit | TECAPET TF grey, PET + PTFE (P6, ver. AD) | TECAPET white, PET (P7, ver. AE) | TECAFORM AH natural, POM-C (P8, ver. AF) | TECAPEEK PVX black, PEEK + CF, PTFE, graphite (P9, ver. AE) |
|---|---|---|---|---|---|---|
| Compression strength at 1 / 2 / 5 % | EN ISO 604, 5 mm/min | MPa | 21/38/86 | 19/35/83 | 20/35/68 | 22/43/102 |
| Compression modulus | EN ISO 604, 5 mm/min | MPa | 2700 | 2700 | 2300 | 4000 |
| Tensile modulus | DIN EN ISO 527-2, 1 mm/min | MPa | 3200 | 3100 | 2800 | 5500 |
| Flexural modulus | DIN EN ISO 178, 2 mm/min | MPa | 3300 | 3200 | 2600 | 6000 |
| Water absorption 24 h / 96 h (23 °C) | DIN EN ISO 62 | % | 0.02 / 0.03 | 0.02 / 0.03 | 0.05 / 0.1 | 0.02 / 0.03 |
| Service temperature long term | — | °C | 110 | 110 | 100 | (not read) |
| Density | — | g/cm³ | 1.43 | 1.36 | 1.41 | 1.44 |

The EU sheets give no friction coefficient or PV. Ensinger has no UHMW-PE (TECAFINE PE 10) sheet at the URLs tried.

P10: Ensinger Inc. (US) TECAPEEK PVX black stock shapes, 2017/09/19, version A2, at 73 °F:

| Property | Condition | Value | Method |
|---|---|---|---|
| Compression strength | at 10 % strain | 16,500 psi | ASTM D 695 |
| Compression modulus | | 330,000 psi | ASTM D 695 |
| Tensile modulus | | 800,000 psi | ASTM D 638 (injection-moulded, public source) |
| Coefficient of friction, static | 68 °F, 40 psi | 0.18 | ASTM D 3702 |
| Coefficient of friction, dynamic | 68 °F, 40 psi, 50 fpm | 0.20 | ASTM D 3702 |
| Wear rate | 68 °F, 40 psi, 50 fpm | 10 x 10^-10 in³-min/ft-lb-hr | ASTM D 3702 |
| Limiting PV | 68 °F | 500000 (unit not printed) | ASTM D 3702 |
| Moisture absorption, 24 h / saturation, 73 °F | | 0.02 / 0.03 % | ASTM D 570 |
| Service temperature, max continuous | | 500 °F | – |

## Differences between makers

- PET-P at 1 / 2 / 5 %: MCAM Ertalyte 33 / 64 / 107 MPa against Ensinger TECAPET 19 / 35 / 83 MPa, ratios 1.74, 1.83 and 1.29.
  Lubricated grades: Ertalyte TX 31 / 60 / 102 against TECAPET TF 21 / 38 / 86.
- POM-C: MCAM 23 / 40 / 72 against Ensinger 20 / 35 / 68 MPa.
- Bearing PEEK: MCAM Ketron HPV 46 / 80 / 120 against Ensinger PVX 22 / 43 / 102 MPa.
- The tests differ: MCAM used Ø 8 x 16 mm cylinders at 1 mm/min, Ensinger 10 mm cubes at 5 mm/min. Neither sheet says which
  geometry applies to a thin pad, so the numbers are not interchangeable.
