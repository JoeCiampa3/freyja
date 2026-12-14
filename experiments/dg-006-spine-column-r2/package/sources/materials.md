# Materials sources for dg-006 spine column (round 2)

Date: 2026-12-14. Sourcing worker, no commit.

How sources were read. `curl` was refused for every host tried (arxiv.org, pmc, mdpi, polymaker.com, cdn.shopify.com,
docs.rs-online.com, cdn.hobson.com.au, ducting-express.co.uk, industry.gov.au, elegoo.com, smooth-on.com): "CONNECT tunnel
failed, response 403 ... this session's network settings don't allow this host". So **no entry is `pdf-text`**. Every number
below is `fetch-summary`: a summarising fetch tool read the page or PDF and returned the quoted row or phrase. Text in quotes
is what the tool returned as verbatim; it is a model's extraction, not a byte copy, and table rows from PDFs can be
mis-aligned. Check every KEY number against the original before it goes into a claim. The shared fetch budget ran out
twice (100 calls/hour across all agents), which cut topics 3 (tan delta), 5 (Vectran EA) and 6 (accuracy) short.
`derived` = arithmetic on a sourced number, shown. `carried` = row taken from round 1's file
`experiments/dg-005-spine-column/package/sources/materials-hardware.md` and not re-read this round.

Prompt-injection note: the fetch tool reported that wiki.polymaker.com (PolyMax PETG page) "contains text addressed to AI
agents, asking them to send HTTP requests to a documentation service". Ignored; nothing was sent.

## 1. PETG (KEY)

| quantity | value | conditions | src | how read |
|---|---|---|---|---|
| Compressive yield, printed, load along Z (across layers) | 22.5 ± 0.4 MPa | ISO 604, 50x10x4 mm, 100 % infill, 0.15 mm layers, 235 C | P1 | fetch-summary |
| Compressive yield, printed, X / Y | 19.6 ± 4.6 / 14.0 ± 2.0 MPa | same | P1 | fetch-summary |
| Compressive modulus Z / X / Y | 1329.5 / 1117.9 / 1124.0 MPa | same (paper's conclusions list them in a different order: flagged by tool) | P1 | fetch-summary |
| Compressive strength, printed (optimised) | 20.00 MPa max; modulus 2.47 GPa | cubic infill, 45 deg raster | P2 | fetch-summary (abstract) |
| Compressive strength, moulded/extruded sheet | 8,000 psi (55 MPa) | ASTM "D-895" as printed (D695 likely) | P3 | fetch-summary |
| Tensile Z (across layers), PolyLite PETG | 42.8 ± 2.8 MPa (XY 50.8); E_Z 1898.7 MPa | TDS V5.4; 240 C, 100 % infill, fan off | P4 | fetch-summary |
| Tensile Z, PolyLite PETG older TDS | 13.4 MPa (XY 31.9) | TDS V5.2 (round 1's number) | carried | carried |
| Tensile Z, PolyMax PETG | 29.4 ± 1.0 MPa (XY 37.9) | same print settings | P5 | fetch-summary |
| Tg | 81 C (PolyLite, DSC 10 C/min); 79 C (PolyMax); 80 C (Skygreen S2008, P6); 178 F = 81 C (Vivak sheet) | — | P4, P5, P6, P3 | fetch-summary |
| HDT | 75 C at 1.8 MPa, 78 C at 0.45 MPa (PolyLite, ISO 75); 72 / 76 C (PolyMax); 157 F (69 C) at 264 psi, 164 F (73 C) at 66 psi (Vivak) | — | P4, P5, P3 | fetch-summary |
| Creep compliance model, printed PETG | D(t) = D0 + D1 t^m, t in s, 1/MPa; master curve at 23 C: D0 = 6.68e-4, D1 = 1.49e-7, m = 0.574 | pellet-printed PETG, 3-point bend creep, tests up to about 22 h; 23, 45, 55, 60, 65 C | P6 | fetch-summary |
| Same, 45 C fit | D0 7.33e-4, D1 2.31e-7, m 0.566; a(T) 1.8251 | 65 C samples: two of three broke; 70 C failed after about 16 min | P6 | fetch-summary |
| Linear-viscoelastic limit used for creep load | DMA end of linear range 6.46 MPa average (5.32 to 8.03) | flexural | P6 | fetch-summary |
| Apparent modulus from P6 master curve (no ageing credit) | 1461 MPa at 1 h; 1113 at 100 h; 653 at 1000 h; 256 at 10^4 h | 23 C; extrapolated beyond 22 h of data | P6 | derived |
| Stress for 1 % creep strain, from same | 11.1 MPa at 100 h; 6.5 MPa at 1000 h; 2.6 MPa at 10^4 h. At 45 C: 5.2 MPa at 1000 h; 2.0 MPa at 10^4 h | linear viscoelastic; >10^3 h is extrapolation | P6 | derived |
| Ageing effect | "ageing shift rate ... 0.9582"; authors extrapolate an aged sample to "3.88 years", beyond 10 years "acceptable" but not tested | physical ageing slows creep, so the momentary curve above is conservative | P6 | fetch-summary |
| Tensile creep, printed PETG, 1 week | loaded at about 25 % of ultimate; "most of the deformation occurred in the initial moments"; no strain values in text (Fig. 7b only) | 23 C, 50 % RH, +/-45 raster | P7 | fetch-summary |

Assessment (worker's, not a source). Round 1 used the wrong property: a column vertebra loaded along Z is in **compression
across the layers**, which closes the interfaces; across-layer tensile strength (13.4 MPa) governs peel/bending, not
squeeze. The right short-term property is Z compressive yield, 22.5 MPa (P1, one paper, thin 4 mm specimens; P2 gives
about 20 MPa; moulded PETG 55 MPa is the ceiling). The 13.4 MPa figure is also superseded by Polymaker's own V5.4 TDS (42.8
MPa Z). Long-term, **creep governs, not strength**. The only quantified printed-PETG creep law found (P6) gives 1 % strain
at about 6.5 MPa over 1000 h and about 2.6 MPa over 10^4 h at 23 C, lower at 45 C. A defensible decades-class allowable on
these sources is **about 2.5 to 3 MPa at 23 C, about 2 MPa at 45 C**, basis: 1 % creep strain at 10^4 h from P6 with no
ageing credit; it is an extrapolation of 22 h tests and is flexural, not compressive. "25 % of short-term strength" (5.6
MPa on 22.5) is above that. No source was found for printed-PETG compressive creep or creep rupture.

Sources
- P1. https://pmc.ncbi.nlm.nih.gov/articles/PMC7600181/ "Experimental and Numerical Analysis for the Mechanical
  Characterization of PETG Polymers Manufactured with FDM Technology under Pure Uniaxial Compression Stress States for
  Architectural Applications", Mercado-Colmenero et al., Polymers 2020, 12(10):2202. Tables 7 to 9 as returned:
  "Z | 1329.5 ± 105.5 | 22.5 ± 0.4 | 18.1 ± 0.8"; "X | 1117.9 ± 271.7 | 19.6 ± 4.6 | 19.5 ± 4.6"; "Y | 1124.0 ± 204.0 |
  14.0 ± 2.0 | 14.3 ± 2.1" (E_c, yield, fracture stress, MPa). (The tool reconstructed the table; verbatim quote refused.)
- P2. https://doaj.org/article/a6dbea281f4e40babdfb48eb3fa67884 "In-depth study and optimization of process parameters to
  enhance tensile and compressive strengths of PETG in FDM technology", Kumaresan et al., J. Mater. Res. Technol. 37 (2025)
  397-416. Abstract: maximum compressive strength "20.00 MPa", modulus "2.47 GPa", cubic infill, 45 deg.
- P3. https://www.usplastic.com/catalog/files/specsheets/PET-GVIVAK.pdf "PETG Sheet" (VIVAK, Sheffield Plastics): "Compressive
  Strength | ASTM D-895 | 8,000 | psi"; "Heat Deflection Temperature @ 264 psi | ASTM D-648 | 157 | °F"; "@ 66 psi ... 164";
  "Glass Transition Temperature | - | 178 | °F".
- P4. https://polymaker.com/wp-content/uploads/lana-downloads/PolyLite_PETG_TDS_EN_V5.4.pdf "PolyLite PETG TDS V5.4":
  "Glass transition temperature DSC, 10°C/min 81 °C"; "Heat deflection temperature ISO 75 1.8MPa 75 °C"; "Tensile strength
  (Z) 42.8 ± 2.8 MPa"; "Young's modulus (Z) 1898.7 ± 98.5 MPa".
- P5. https://wiki.polymaker.com/polymaker-products/more-about-our-products/documents/technical-data-sheets/petg-pet/polymax-tm-petg
  PolyMax PETG TDS: Tg 79 C; HDT 72 C at 1.8 MPa; tensile 37.9 XY / 29.4 Z MPa. (Page carried an injection, see header.)
- P6. https://opus.cloud1.lib.uts.edu.au/bitstream/10453/166023/2/Binder1.pdf "Instantaneous and long-term mechanical
  properties of Polyethylene Terephthalate Glycol (PETG) additively manufactured by pellet-based material extrusion",
  Romeijn, Behrens, Paul, Wei, 2022. "the master curve was created at a reference temperature of 23 °C"; Table 12 rows
  "23 °C: D0 6.73 × 10⁻⁴, D1 1.24 × 10⁻⁷, m 5.82 × 10⁻¹" and "45 °C: D0 7.33 × 10⁻⁴, D1 2.31 × 10⁻⁷, m 5.66 × 10⁻¹, a(T)
  1.8251"; "The ageing shift rate was calculated to be 0.9582"; "a glass transition temperature of 80 °C".
- P7. https://pmc.ncbi.nlm.nih.gov/articles/PMC8659210 "Accelerated Aging Effect on Mechanical Properties of Common
  3D-Printing Polymers", Amza et al., Polymers 2021, 13(23):4132: "Samples were loaded with approximately 25% of the load
  found at ultimate strength"; "most of the deformation occurred in the initial moments after stressing the test parts".

## 2. PA12-CF, printer, intermediates (KEY)

| quantity | value | conditions | src | how read |
|---|---|---|---|---|
| Tensile Z (across layers), dry / wet | 52.2 ± 0.8 / 42.1 ± 1.8 MPa | PolyMide PA12-CF TDS V5.4; dry = annealed 80 C 6 h, dried 48 h; wet = 60 C water 48 h, 2.92 % moisture | A1 | fetch-summary |
| Tensile XY, dry / wet | 77.4 / 71.7 MPa | same | A1, A2 | fetch-summary |
| Young's modulus Z, dry / wet | 1807 / 1622 MPa (XY 3311 / 3132) | same | A1, A2 | fetch-summary |
| Tg / Tm | 55 C / 171 C | DSC | A1, A2 | fetch-summary |
| HDT | 105 C at 1.8 MPa; 131 C at 0.45 MPa | ISO 75, annealed | A1, A2 | fetch-summary |
| Equilibrium water absorption | about 1.5 % | — | A1, A2 | fetch-summary |
| Nozzle temperature | 260 to 300 C (PolyMide); 280 to 300 C (Fiberon PA12-CF10) | 0.4 mm nozzle | A1; A2 | fetch-summary |
| Bed | 25 to 50 C (PolyMide); 40 to 50 C (Fiberon) | — | A1; A2 | fetch-summary |
| Nozzle | hardened steel or ruby recommended; "a brass nozzle lasts about 9h" | — | A1 | fetch-summary |
| Enclosure | "Chamber Needed (ambient temperature)" (PolyMide); Fiberon lists chamber "Room Temp." | — | A1; A2 | fetch-summary |
| Drying / storage | 100 C for 8 h (PolyMide); keep below 20 % RH (Fiberon) | — | A1; A2 | fetch-summary |
| Compressive strength, PA12-CF printed | not found | — | — | unsourced |
| Creep, PA12-CF | CF-reinforced PA12 had "the highest creep resistance" of neat / CF / glass-bubble PA12 (abstract, no numbers) | — | A3 | fetch-summary |
| Creep, PA6-CF (PAHT-CF) vs PC vs PLA | PAHT-CF best stage-II creep resistance; 35 kg load, about 45 C, 60 min | — | A4 | fetch-summary |
| Neptune 4 Plus nozzle max | "300 °C" | Elegoo product page spec table | N1, N2 | fetch-summary |
| Neptune 4 Plus bed max | "100 °C" (Elegoo spec table) vs "110°C / 230°F" (Tom's Hardware review) | disagree | N1, N3 | fetch-summary |
| Neptune 4 Plus enclosure | no enclosure row; frame "CNC machined aluminium extrusion"; "ABS and ASA ... recommended to be used in conjunction with a 3D Printer Enclosure" | open frame | N1, N2 | fetch-summary |
| Neptune 4 Plus filament list | "PLA / TPU / PETG / ABS / ASA / Nylon" | CF not listed | N1, N2 | fetch-summary |
| Stock nozzle material | not stated (page mentions "brass heating block") | — | N1 | unsourced |
| Hardened nozzle kit | Elegoo sells "Hardened Steel Nozzle Kit for Neptune 4 Series", "for ... abrasive filaments", "Neptune 4 Plus/4 Max: Compatible" | — | N4 | fetch-summary |
| Creep ranking across filaments (3-pt bend, 29 C, 168 h, load across layers) | best to worst: PC HT LCF, GreenTEC Pro Carbon, ASA+CF, ABS+CF, PLA, ABS, GreenTEC Pro, ASA. Deflection start/end mm: ASA 4.0 / 14.5 at 96 h; PLA 2.1 / 3.0; ASA+CF 1.5 / 2.2; PC HT LCF 1.0 / 1.0 | 5 kg, 10x4 mm section, 65 mm span. PETG and PA not tested | X1 | fetch-summary |
| CF-PET tensile creep | strain at 25 MPa, 3000 s: 0.00561 (0 deg), 0.00372 (90 deg); 0 deg ruptured at 30 MPa | 15 wt % CF in PET, up to 3 h | X2 | fetch-summary |

Assessment. The Neptune 4 Plus meets PA12-CF's nozzle window only at its 300 C ceiling (Fiberon asks 280 to 300 C), and
needs (a) Elegoo's hardened nozzle kit, (b) an enclosure (PolyMide: "Chamber Needed"; the printer is open frame), (c) a
filament dryer/dry box (100 C 8 h; <20 % RH). As shipped: no (stock nozzle material unsourced; CF not on Elegoo's list).
**PA12-CF's Tg is 55 C**: a torso at 40 to 50 C sits just below it, which matters for creep more than the 105 C HDT
suggests. No compressive or quantitative creep number for printed PA12-CF was found. PETG-CF and PCTG creep: unsourced.
ASA+CF crept far less than plain ASA in X1, the only cross-filament creep comparison found.

Sources
- A1. https://polymaker.com/wp-content/uploads/lana-downloads/PolyMide_PA12_CF_TDS_V5.4.pdf "PolyMide PA12-CF TDS V5.4":
  "Tensile strength ... Z: 52.2 ± 0.8 MPa" (dry), "42.1 ± 1.8 MPa" (wet); "Glass transition: 55°C"; "1.8 MPa 105°C";
  "Nozzle temperature: 260 – 300 (℃)"; "Chamber Needed (ambient temperature)"; "100˚C for 8h"; "Annealing: 80˚C for 6 h".
- A2. https://fiberon.polymaker.com/wp-content/uploads/TDS_FIBERON-PA12-CF10_V1.1_EN.pdf "FIBERON PA12-CF10 TDS V1.1": same
  property numbers; "A wear-resistance nozzle, such as hardened steel and ruby nozzle, is highly recommended"; nozzle
  280-300 C; anneal "100°C for 16 hours"; dry/wet block assignment uncertain in extraction (A1 labels them).
- A3. https://doaj.org/article/091672c080a8437880cd4238a1ec92e5 "Mechanical performance of non-reinforced, carbon fiber
  reinforced and glass bubbles reinforced 3D printed PA12 polyamide", Polymer Testing, Jan 2023 (abstract only).
- A4. https://link.springer.com/10.1007/s11665-024-09144-9 "Mechanical Characterization of Polylactic Acid, Polycarbonate, and
  Carbon Fiber-Reinforced Polyamide Specimens Fabricated by Fused Deposition Modeling", Dimitrellou et al., JMEP 33 (2024).
- N1. https://elegoo.com/products/neptune-4-plus-fdm-3d-printer Elegoo, "Neptune 4 Plus": "Max. Nozzle Temperature: 300 °C";
  "Max. Hot bed Temperature: 100 °C"; "Filament Compatibility: PLA / TPU / PETG / ABS / ASA / Nylon".
- N2. https://us.elegoo.com/products/neptune-4-plus-fdm-3d-printer?utm_id=n4pl Elegoo US page: "300 °C High-Temp Nozzle";
  "ABS and ASA filament materials are recommended to be used in conjunction with a 3D Printer Enclosure".
- N3. https://tomshardware.com/3d-printing/elegoo-neptune-4-plus-3d-printer-review Tom's Hardware review: "Max. Bed
  Temperature: 110°C / 230°F"; nozzle ".4mm".
- N4. https://us.elegoo.com/products/hardened-steel-nozzle-kit-for-neptune-4-plus-4-max "Hardened Steel Nozzle Kit for Neptune
  4 Series": "flawless 3D printing with abrasive filaments"; "Neptune 4 Plus/4 Max: Compatible with both Ribbon-Cable and
  Type-C versions".
- X1. https://www.degruyterbrill.com/document/doi/10.1515/eng-2024-0084/html "Evaluation of the creep strength of samples
  produced by fused deposition modeling", Hausler et al., Open Engineering 14 (2024): "loaded perpendicular to the printed
  layers"; chamber 29 C, 10 % RH; Table 6 deflections as above.
- X2. https://acris.aalto.fi/ws/portalfiles/portal/164003634/1-s2.0-S2666682024000999-main.pdf Gebrehiwot et al.,
  "Experimental investigation and modelling of the nonlinear creep behaviour of additive-manufactured carbon
  fibre-reinforced polyethylene terephthalate (CF-PET)", Composites Part C 15 (2024) 100530.

## 3. Cast polyurethane (KEY)

| quantity | value | conditions | src | how read |
|---|---|---|---|---|
| Max compressive strain, 80A | static long-term 15 %; 0.32 Hz 20 %; 0.16 Hz 35 % | "approximations for 'average' service" | U1 | fetch-summary |
| Max compressive strain, 85A | 15 / 15 / 25 % | same | U1 | fetch-summary |
| Max compressive strain, 90A | **10 / 15 / 25 %** | same | U1 | fetch-summary |
| Max compressive strain, 95A | 10 / 10 / 20 % | same | U1 | fetch-summary |
| Max compressive strain, 60D / 75D | 5 / 5 / 10 %; 2 / 5 / 5 % | same | U1 | fetch-summary |
| Young's modulus | 80A 27.6; 85A 32.4 to 33.8; **90A 35.2 (5,100 psi, GC 1090)**; 95A 69.0; 60D 207; 71D 434.7 MPa | compound table | U1 | fetch-summary |
| Rebound resilience (ASTM D2632) | 80A 30 %; 85A 40 to 50 %; 90A 45 %; 95A 40 %; 60D 42 %; 71D 50 % | — | U1 | fetch-summary |
| Compression set, D395 Method B | 80A 30 %; 85A 27 to 35 %; 90A 27 %; 95A 25 % | 22 h at 70 C, 25 % deflection | U1 | fetch-summary; 60D/71D values mis-aligned in extraction |
| Loss factor tan delta by hardness | not found | — | — | unsourced. Rebound R relates roughly as R ≈ exp(-π tan δ) (recalled, unsourced): R 30 to 50 % gives tan δ about 0.2 to 0.4 at the rebound test's impact rate, room temperature |
| Creep / stress relaxation under constant compression | none numeric; guide says "compressive stress relaxation versus time is to be avoided" | — | U1 | fetch-summary |
| PMC-790 (RT cure) | Shore 90A; tensile 2,000 psi (13.8 MPa); 100 % modulus 640 psi; elongation 550 %; tear 300 pli; mixed viscosity 3,000 cps; pot life 20 min; cure 48 h at 23 C; compression set not listed | ASTM D2240/D412/D624 | U2 | fetch-summary |
| PMC-790 processing | vacuum degassing "will further reduce entrapped air"; post-cure 65 C 4 to 8 h "will increase physical properties"; do not cure below 18 C; moisture sensitive | — | U2 | fetch-summary |
| Simpact 85A | 85A; tensile 1573 psi (10.8 MPa); mixed viscosity 1100 cps; **pot life 4 min**; demould 2 h; full cure 48 h | Simpact 80A-II: 80A, 2295 psi, 2000 cps, pot life 15 min (extraction shows identical modulus/elongation/tear for both: suspect) | U3 | fetch-summary |
| Simpact processing | vacuum degassing "will further reduce entrapped air"; "Heat cure casting at 140°F/60°C for 6 hours" | rebound and compression set not listed | U3 | fetch-summary |

Assessment. Gallagher's 90A row (round 1 did not read it): static 10 %, 0.32 Hz 15 %, 0.16 Hz 25 %, E 35.2 MPa. Gallagher's
compounds are hot-cast systems; Smooth-On publishes no compression set or rebound for PMC-790 or Simpact, so whether RT-cure
urethane reaches 25 to 30 % compression set is **unsourced**. Both Smooth-On sheets recommend a 60 to 65 C post-cure for full
properties, which PETG moulds (HDT 69 to 75 C) may survive and PLA moulds (Tg about 60 C, recalled, unsourced) may not.
Simpact 85A's 4 min pot life leaves no time to degas; PMC-790 (20 min) does. BJB, Polytek, Task series: not reached.

Sources
- U1. https://gallaghercorp.com/wp-content/uploads/2017/06/Gallagher-knowledge-center-6-6-17.pdf "Polyurethane Technical
  Data & Design Guide", Gallagher Corp. (2016): "Static Load, Long Term 15% 15% 15% 15% 10% 10% 5% 2%"; "Dynamic Service
  (0.32Hz) 25% 20% 20% 15% 15% 10% 5% 5%"; "Dynamic Service (0.16Hz) 35% 35% 35% 25% 25% 20% 10% 5%" under header "Hardness
  60A 75A 80A 85A 90A 95A 60D 75D"; "These are approximations for "average" service conditions."
- U2. https://www.smooth-on.com/tb/files/PMC-790_Shore_90A.pdf PMC-790 technical bulletin: "Mixed Viscosity (cps): 3,000";
  "Pot Life: 20 minutes (73°F/23°C)"; "Tensile Strength (psi): 2,000"; "heating the rubber to 150°F (65°C) for 4 to 8 hours
  will increase physical properties and performance".
- U3. https://www.smooth-on.com/tb/files/SIMPACT_SERIES_TB.pdf Simpact series TB: "Simpact™ 85A 85A:100B N/A 1100 cps 1.09
  25.4 4 min. 2 hrs. 85A 1573 1213 164% 182 Off-White"; "Heat cure casting at 140°F/60°C for 6 hours".

## 4. Wire rope 7x19 (KEY)

| quantity | value | conditions | src | how read |
|---|---|---|---|---|
| Galvanized 7x19, MBL 3 / 4 / 5 mm | 5.77 / **10.25** / 16.02 kN | 1770 MPa grade, wire strand core | W1 | fetch-summary |
| Stainless 7x19 (AISI 316, 1.4401), MBL 3 / 4 / 5 mm | 4.69 / **8.34** / 13.0 kN | BS MA 29; S3i | W2 | fetch-summary |
| Stainless 7x19 (316, EN 12385), MBL 3.2 / 4.0 / 5.0 mm | 5.83 / **9.10** / 14.23 kN | Hobson; "typical reduction of 10%" for swaged ends | W3 | fetch-summary |
| Rope modulus 7x19, on nominal area | 47.5 GPa (1x19 107.5; 7x7 57.3) | S3i | carried (W4) | carried |
| EA 7x19 at 47.5 GPa | 3 mm 336 kN; 4 mm 597 kN; 5 mm 933 kN | πd²/4 | W4 | derived |
| Min pulley D/d | 7x19: 25 d (S3i); 24:1 (Loos, 1/8 in on 3 in) | — | carried (W4, W5) | carried |
| Second galvanized source | not reached (budget) | — | — | unsourced |

Note: round 1's "8.34 kN" is the S3i **4 mm** stainless row, not a 3 mm row. Two stainless sources give 8.34 and 9.10 kN at 4
mm (spread 9 %); only one galvanized source (10.25 kN).

Sources
- W1. https://ducting-express.co.uk/attachments/product/2531/GS7190400100_7X19_Galvanised_Wire_Strand_Core.pdf "7X19
  GALVANISED WIRE STRAND CORE", Ducting Express: rows "3 0.034 5.77 588", "4 0.061 10.25 1,045", "5 0.095 16.02 1,633"
  (mm, kg/m, kN, kg), header "1770 Mpa". Reseller sheet, no standard named.
- W2. https://www.s3i.co.uk/7x19.php "7x19 Stainless Steel Wire Rope | S3i Group": "4mm 7x19 - Per Metre | 4 | 8.34 | 850 |
  141 | 5.95"; "5mm 7x19 - Per Metre | 5 | 13 | 1330 | 221 | 9.30"; "AISI 316 stainless steel grade 1.4401".
- W3. https://cdn.hobson.com.au/category/stainless-hardware/hsd-hrw16-wire-rope-316-211115.pdf "316 Stainless EN12385 Wire
  Ropes" (Hobson 211115DS): "HRW1671904.0 305 4.0 9.10"; "HRW1671905.0 305 5.0 14.23"; "A typical reduction of 10% shall be
  used for any swaged terminations."
- W4. https://www.s3i.co.uk/wire-rope-technical.php (carried from round 1). W5. https://loosco.com/recommended-wire-rope-bend-radius/ (carried).

## 5. Synthetic tendons

| quantity | value | conditions | src | how read |
|---|---|---|---|---|
| AmSteel-Blue (100 % Dyneema, 12-strand) 1/8 in (3 mm) | avg 2,500 lb (11.1 kN), min 2,300 lb | — | S1 | fetch-summary |
| AmSteel-Blue 5/32 in (4 mm) | avg 4,000 lb (17.8 kN), min 3,600 lb | — | S1 | fetch-summary |
| AmSteel-Blue 3/16 in (5 mm) | avg 5,400 lb, min 4,900 lb | — | S1 | fetch-summary |
| AmSteel-Blue elongation at % of break | 10 %: 0.46 %; 20 %: 0.70 %; 30 %: 0.96 % | fibre grade (SK75/78) not stated | S1 | fetch-summary |
| EA, 4 mm AmSteel-Blue | secant to 20 % break: about 510 kN; tangent 10 to 30 %: about 710 kN (vs 597 kN for 4 mm 7x19 steel) | from avg strength | S1 | derived |
| EA, 3 mm AmSteel-Blue | secant to 20 %: about 320 kN | — | S1 | derived |
| Marlow D12 78 (SK78) | creep bettered only by DM20; >80 C permanent strength loss; melts 140 C | no size table on sheet | S2 | fetch-summary |
| Dyneema creep at 20 % load | SK75 about 0.1 %/month; SK78 about 1/3 of that | carried from round 1 (Samson TB) | carried | carried |
| Vectran 12-strand MBL, Marlow V12 3 / 4 / 5 mm | min 8.8 / 14.8 / 21.2 kN (avg 9.7 / 16.5 / 23.6) | — | S3 | fetch-summary |
| Vectran 12-strand MBL, Teufelberger V-12 3 / 4 / 5 mm | min 1,600 / 2,800 / 3,500 lb (7.1 / 12.5 / 15.6 kN) | "No creep" (marketing) | S4 | fetch-summary |
| Vectran HT fibre | initial modulus 530 cN/dtex, density 1.40, break elongation 3.6 %, tenacity 24.3 cN/dtex | 1670 dtex yarn | S5 | fetch-summary |
| Vectran HT fibre modulus | about 74 GPa (530 cN/dtex × 0.1 × 1.40) | — | S5 | derived |
| Vectran rope EA / elongation at working load | not found | — | — | unsourced |
| D/d for HMPE / Vectran small braid | not found this round | — | — | unsourced |

Sources
- S1. https://images.boatid.com/samson-rope/items/pdf/amsteel-blue-product-information.pdf "AmSteel-Blue" (Samson, code 872):
  "5/32" 15/32" 0.75 4,000 3,600 4 12 1.1 1,800 1,600 1.8"; "At % of break strength": "10%..............0.46%",
  "20%..............0.70%", "30%..............0.96%"; "100% Dyneema® fiber".
- S2. https://shop.marlowropes.com/content/files/datasheets/defence/datasheets%20with%20iso%2014001/d12%2075%20and%2078%202024.pdf "D12 75 & D12 78 Datasheet".
- S3. https://shop.marlowropes.com/content/files/datasheets/leisure%20marine/v12%20ma%20da%20064a.pdf "V12 VECTRAN": 4 mm
  average "1680" kg / "16.5" kN, min "1510" kg / "14.8" kN.
- S4. https://www.teufelberger.com/media/contentmanager/content/downloads/Data-Sheet-V12_2.pdf Teufelberger V-12 spec sheet.
- S5. https://vectran.kuraray.com/en/properties/basic-physical-properties/ Kuraray: "| Initial modulus | (cN/dtex) | 530 | 740
  | 490 | 781 |" (HT, UM, aramid reg., aramid HM).

## 6. Measuring cable tension at home

| quantity | value | src | how read |
|---|---|---|---|
| Loos PT-1 fits | 3/32, 1/8, 5/32 in (2.4 to 4 mm); PT-2 3/16 to 1/4 in | T1 | fetch-summary |
| Loos calibration basis | "All readings are based on 302/304 1×19 S.S breaking strengths" (not 7x19) | T1 | fetch-summary |
| Loos PT-1 / PT-2 range | 70 to 800 lb / 180 to 2000 lb | T2 | search-result titles only (weakest) |
| Loos accuracy | only "Higher accuracy and easier to use than standard models"; no % | T1 | unsourced as a number |
| Pluck method | T = 4 μ L² f² (fundamental, ideal string); bending stiffness of a short stiff cable raises f | — | recalled, unsourced |
| In-line luggage/crane scale accuracy | not searched (budget) | — | unsourced |

Sources: T1. https://fisheriessupply.com/loos-and-co-professional-tension-gauge (Loos Professional Tension Gauge listing).
T2. https://zoro.com/locoloc-tension-gauge-70-to-800-lb-pt-1/i/G6231005 and https://zoro.com/locoloc-tension-gauge-180-to-2000-lb-pt-2/i/G6218292 (titles only).

## 7. 17-4 PH

| quantity | value | src | how read |
|---|---|---|---|
| H900 cycle | 900 F (482 C) ±15 F, 1 h, air cool | H1 | fetch-summary |
| Condition A typical | UTS 160 ksi (1103 MPa); YS 115 ksi (793 MPa); HRC 35 | H1 | fetch-summary |
| H900 typical | UTS 200 ksi (1379 MPa); YS 185 ksi (1275 MPa); 9 %; HRC 45 | H1 | fetch-summary |
| H900 minimum (sheet/strip) | UTS 190 ksi (1310 MPa); YS 170 ksi (1172 MPa); HRC 40 to 48 | H1 | fetch-summary |
| Dimensional change A → H900 | contraction 0.00045 in/in | H1 | fetch-summary |
| Machinability, Condition A | not in this bulletin | — | unsourced |

H1. https://d1io3yog0oux5.cloudfront.net/_7ce3a04c09e74bf31ff5f89fc888db25/clevelandcliffs/db/1190/10503/file/CLF_ProductData_17-4-PHSS_052021.pdf
Cleveland-Cliffs "17-4 PH Stainless Steel" product data bulletin (05/2021): Table 1 "H 900 900 °F (482 °C) 1 Air"; Table 10
H 900 contraction "0.00045".

## 8. Friction (carried from round 1, not re-read)

| quantity | value | src |
|---|---|---|
| PTFE on steel | 0.06 to 0.1; dry case 0.071 (Bi and Mueller, Friction 7(3) 2019) | https://link.springer.com/content/pdf/10.1007/s40544-018-0224-8.pdf |
| Steel on PTFE, static | 0.05 to 0.2 | https://blog.misumiusa.com/coefficient-of-friction/ |
| Steel on steel greased, static | 0.16; oiled kinetic 0.081 to 0.084 | same |
| Steel cable in PTFE liner | not found | unsourced |

## What could not be sourced

- PDF text: none; every host refused curl. All entries are fetch-summary; KEY rows need a human check of the PDF.
- Printed-PETG **compressive** creep, creep rupture, and any isochronous curve; the allowable above extrapolates 22 h
  flexural tests (P6). No 40 C compressive data.
- PA12-CF compressive strength and any creep number; PETG-CF and PCTG creep; stock Neptune 4 Plus nozzle material.
- Cast PU tan delta by hardness and frequency (only rebound, which is an impact measure); PU creep/stress relaxation
  numbers; compression set and rebound for RT-cure urethanes (Smooth-On publishes neither; BJB, Polytek, Task not reached).
- Second galvanized 7x19 sheet (one source only); 7x19 modulus re-read (carried).
- Vectran rope elongation at working load / EA; DM20 vs SK78 vs Vectran creep numbers this round; D/d for small synthetic braid.
- Tension measurement accuracy for Loos (as a %), pluck method and luggage scales.
- PTFE liner against steel cable friction; 17-4 machinability in Condition A.
