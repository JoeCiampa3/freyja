# Raw fetch extracts, dg-007 materials worker

Nothing here was downloaded. curl to every maker host tried (www.mcam.com, www-eng.lbl.gov) was refused by the proxy with
"connect_rejected, HTTP 403 (this session's network settings don't allow this host)". Every block below is the text the
summarising WebFetch tool returned for one URL, kept as returned (numbers and quotes as the tool gave them; the tool's prose
trimmed). Tag of every value: fetch-summary. Source ids match package/scripts/materials.py SOURCES.

---
URL: https://www-eng.lbl.gov/~shuman/NEXT/CURRENT_DESIGN/TP/MATERIALS/delrin_props.pdf (id DG3)
Document: "Delrin acetal resin Design Guide - Module III" (DuPont), undated; tool read characters 0 to 100000 of 120000.
- Table 2 p.6, ASTM D695, 1.3 mm/min, 23 C. Compressive stress at 1 % deflection, MPa (kpsi): Delrin 100 = 36 (5.2); 500 = 36
  (5.2); 900 = 34 (5.0); 1700 = 22 (3.2). At 10 % deflection: 100 = 124 (18.0); 500 = 124 (18.0); 900 = 121 (17.6); 1700 = 106 (15.3).
- p.7 specialty grades, 1 %: 107 = 36 (5.2); 500AF = 31 (4.5).
- Table 3 p.10, tensile stress at yield, MPa: 100P 70; 500P 68; 900P 67; 1700P 72. Tensile modulus, MPa: 100P 2900; 500P 3250;
  900P 3480; 1700P 3470.
- Table 2 p.6 flexural modulus, MPa: 100 = 2900; 500 = 2950; 900 = 2960; 1700 = 3000.
- Figs 11-14 pp.22-23: total strain vs stress, 1 h to 100,000 h, at 23, 45, 85, 100 C. Graphical only; no values extracted.
- Table 9 p.37, thrust washer, non-lubricated, 23 C, 2.1 MPa, 3 m/min, static / dynamic: Delrin 100, 500, 900 on steel 0.20 /
  0.35; 500CL on steel 0.10 / 0.20; Delrin AF on steel 0.08 / 0.14; Delrin 500 on Delrin 500 0.30 / 0.40; Delrin 500 on Zytel 101
  0.10 / 0.20.
- Table 2 p.8, ASTM D570: 24 h immersion 0.25 %; equilibrium 50 % RH 0.22 %; equilibrium immersion 0.90 %.
- p.21: "Moisture can change stiffness ±5% from 0% RH to 100% RH."
- Not found in the part read: PV limit, wear factor, allowable bearing pressure, loss factor.

---
URL: https://www.mcam.com/mam/61336/GEP-Ertacetal™ C FG POM-C_en_US.pdf (id MC-POMC)
Document: "Acetron GP FG / Ertacetal C FG POM-C" product datasheet, Mitsubishi Chemical Advanced Materials, date of issue 28/09/2026.
- "Compressive stress at 1 / 2 / 5 % nominal strain ISO 604 (10) MPa 23 / 40 / 72." Note 10: cylinders Ø 8 x 16 mm, 1 mm/min.
- "Compressive strength ASTM D695 (11) PSI 13,500."
- "Tensile strength ISO 527-1/-2 (7) MPa 66"; tensile strain at yield 15 %; "Tensile modulus of elasticity ... MPa 3,000."
- "Limiting PV at 100 FPM (safety factor 4) QTM 55007 (21) ft.lbs/in².min 2,700." "Limiting PV at 0.1 / 1 m/s cylindrical sleeve
  bearings MPa.m/s 0.16 / 0.1."
- "Wear rate ISO 7148-2 (18) µm/km 45." Note 18: pin-on-disk, 3 MPa, 0.33 m/s, 23 C, 50 % RH, steel Ra 0.7-0.9 µm. QTM 55010 200
  (journal bearing, 200 h, 118 ft/min, 42 psi).
- "Dynamic Coefficient of Friction (-) ISO 7148-2 (18) 0.3-0.45"; QTM 55007 0.25 against steel.
- Water absorption 24 h 0.24 %; saturation 0.80 %. Continuous service temperature in air (20,000 h) 100 C.

---
URL: https://www.mcam.com/mam/54379/GEP-Ertalyte™ TX FG PET-P_en_US.pdf (id MC-ETX)
Document: "Ertalyte TX FG PET-P" product datasheet, date of issue 28/09/2026.
- "Compressive stress at 1 / 2 / 5 % nominal strain ISO 604 (10) MPa 31 / 60 / 102."
- "Compressive strength ASTM D695 (11) PSI 15,250."
- Tensile strength 76 MPa (ISO 527); tensile modulus 3,300 MPa.
- Limiting PV QTM 55007 6,000 ft.lb/in².min; "Limiting PV at 0.1 / 1 m/s cylindrical sleeve bearings MPa.m/s 0.26 / 0.16."
- "Wear rate ISO 7148-2 (18) µm/km 2"; QTM 55010 35 (1e-10 in³.min/ft.lb.hr).
- "Dynamic Coefficient of Friction (-) ISO 7148-2 (18) 0.15-0.22"; QTM 55007 0.19.
- Water absorption 24 h 0.06 %; saturation 0.47 %. Service temperature 100 C (20,000 h).

---
URL: https://www.mcam.com/mam/54314/AEP-Ketron™ Sterra™ HPV PEEK_en_US.pdf (id MC-PEEK)
Document: Ketron Sterra HPV PEEK datasheet, date of issue 20/10/2026.
- Compressive stress at 1 / 2 / 5 % nominal strain (ISO 604): 46 / 80 / 120 MPa. Compressive strength (D695): 20,000 psi.
- Tensile strength 78 MPa; tensile modulus 5,900 MPa.
- Limiting PV QTM 55007 20,000; sleeve bearing at 0.1 / 1 m/s: 0.66 / 0.42 MPa.m/s.
- Wear rate ISO 7148-2: 2 µm/km (3 MPa, 0.33 m/s, steel Ra 0.7-0.9); QTM 55010: 100.
- Dynamic CoF ISO 7148-2 0.15-0.25; QTM 55007 0.21. Water absorption saturation 0.35 % (ISO), 0.3 % (ASTM). Service 250 C.

---
URL: https://mcam.com/mam/51243/Bronymec-PE-TIVAR® 1000 UHMW-PE colors_en_US.pdf (id MC-UHMW)
Document: TIVAR 1000 colors UHMW-PE datasheet, issue 04/12/2024.
- Compressive stress at 1 / 2 / 5 % nominal strain (ISO 604): 6.5 / 10.5 / 17 MPa. Compressive strength (D695): 3000 psi.
- Tensile modulus 750 MPa; no yield point.
- Limiting PV QTM 55007 3000; sleeve bearing at 0.1 / 1 m/s: 0.08 / 0.05 MPa.m/s.
- Wear rate ISO 7148-2: 8 µm/km (3 MPa, 0.33 m/s, steel). Dynamic CoF 0.15-0.30; QTM 0.12. Water 0.1 %. Service 80 C.

---
URL: https://download.basf.com/p1/8a8082587fd4b608017fd65db3bb5ac0/en/ULTRAFORM%25C2%25AE_H4320_AT_R01 (id BASF-H4320)
Document: Ultraform H4320 AT R01 product information, BASF, 09/2026.
- "Tensile creep modulus, 1000 h, strain <= 0,5%, 23°C ISO 899-1 MPa 1300"
- "Tensile creep modulus (1h) ISO 899-1 MPa 1800"
- "Tensile modulus ISO 527-1/-2 MPa 2400"; "Yield stress, 50 mm/min ... MPa 60"; "Yield strain ... % 11"
- Water absorption equilibrium in water 1 %; CLTE (23-55 C) 120 E-6/K. No compressive, damping, friction or wear rows.

---
URL: https://www.igus.eu/info/plain-bearings-iglidur-j-material-data (id IGUS-J)
- "Maximum recommended surface pressure as a function of temperature (35MPa at +20°C)"; about 20 MPa at +90 C.
- "With a maximum recommended surface pressure of 35MPa, iglidur J plain bearings are not suitable for extreme loads."
- Surface speed permanent: rotating 1.5, oscillating 1.1, linear 8 m/s.
- Friction: dry 0.06-0.18; greases 0.09; oil 0.04; water 0.04.
- Diagram 06: wear tested on shafts including "aluminium, hard-anodised" at 1 MPa, 0.3 m/s; values in a bar chart only.
- No PV, modulus, creep or bar-stock data on the page.

---
URL: https://ggbearings.com/sites/default/files/2024-12/GGB-DU-Metal-Polymer-Anti-Friction-Plain-Bearings-Datasheet.pdf (id GGB-DU)
Document: DU Data Sheet, revision 003, December 2022.
- Max load: static 250 N/mm², dynamic 140 N/mm². Max speed dry 2.5 m/s. pU dry 1.8 (unit garbled in extraction); oil 5.0.
- Friction dry 0.02-0.25, oil 0.02-0.12 ("Depending on operating conditions"). Temperature -200 to 280 C.
- Shaft Ra dry 0.3-0.5 µm; "Shaft surface hardness HB > 200".
- Structure: steel backing, porous bronze sinter, PTFE + fillers. Forms: bushes, flanged bushes, thrust washers, flanged washers,
  sliding plates. Aluminium counterfaces not mentioned.

---
URL: https://www.aerospacemetals.com/wp-content/uploads/2023/06/Aluminum-6061-T6-6061-T651.pdf (id ASM-6061)
- UTS 310 MPa; tensile yield 276 MPa; elongation 12 % (1/16 in), 17 % (1/2 in dia); E 68.9 GPa; Poisson 0.33 (estimated).
- Fatigue strength 96.5 MPa at 500,000,000 cycles, completely reversed, R.R. Moore.
- Shear strength 207 MPa. Bearing ultimate 607 MPa, bearing yield 386 MPa, e/D = 2.0. Brinell 95.
- Density 2.7 g/cc; CTE 23.6 µm/m-C (20-100 C). Values marked "AA; Typical"; page states Aluminum Association data are "NOT FOR
  DESIGN".

---
URL: https://materialsdata.nist.gov/bitstream/handle/11115/177/Mecnanical%20Properties%20Data.pdf?sequence=3 (id NIST-LIU)
Document: Liu, Mechanics and Mechanisms of Fracture (ASM 2005), Appendix 7.
- Table A7.3 (credit Childree 1998): 6061-T6 tensile 331 MPa, yield 297 MPa, elongation 14 %, HRB 60.
- Table A7.1 (credit Scarich and Pretz, Northrop 1985): 7075-T651 ultimate 552 MPa, yield 476 MPa, elongation 7 %, shear ultimate
  311 MPa, E 71,070 MPa; fatigue 159 MPa at 5e8 cycles (Kt 1, R -1).

---
URL: https://www.langmanropes.com/product/stainless-steel-wire-rope-7x19/ (id LANGMAN)
- AISI 316, 1570 N/mm². Rows (diameter mm, weight kg per 100 m, breaking force kg): 3, 3.35, 478; 4, 5.65, 850; 5, 9.3, 1330.
- Standard and core type not stated.

---
URL: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11644159/ (id XIAN2024)
Xian, Qi, Guo, Tian, Xiao, Li, "Friction Behaviors and Wear Mechanisms of Carbon Fiber Reinforced Composites for Bridge Cable",
Polymers 16 (2024). Counterface Q235 steel ball 6.35 mm, NOT self-mated CFRP. Reciprocating, 10,000 cycles, along fibres.
- Friction: 0.04-0.12 at 500 g; 0.03-0.07 at 2000 g; 0.05-0.09 at 120 mm/s.
- Wear rate (1e-6 mm³/N m): 15.2 (500 g) to 38.9 (2000 g); 13.6 (60 mm/s) to 24.2 (120 mm/s); 14.2 (RT) to 29.7 (120 C);
  water 6.1 (RT) to 16.2 (95 C).
- Mechanisms: fibre breakage under the transfer film at high load; fibre pull-out, matrix plastic deformation, interface
  debonding; fatigue wear at 100-120 C.

---
Tried and not usable:
- https://link.springer.com/content/pdf/10.1007/s10853-005-1171-0.pdf (Wan et al. 2005, J Mater Sci 40:4475): abstract only,
  CFRP vs steel, lubricated; no numbers.
- https://pmc.ncbi.nlm.nih.gov/articles/PMC9505286 : the tool failed twice (answer dropped); content unknown.
- Search for POM and urethane loss factors returned only patents; nothing read.
