# Cable and Bowden housing for round 4: maker data

Spine round 4 primary source (memo 124, question 5). Read 2026-12-16. Source ids are those in `index.md`. The figures are
verbatim from the maker's page, with the maker's units. The N columns are computed here as lb x 4.44822 and are marked as such.

## Finding

| Item asked | Maker data found | Not on any maker page read |
|---|---|---|
| 7x19 stainless, 1.0 to 2.0 mm, breaking load | Loos (US, inch sizes 1/16 and 3/32 in = 1.59 and 2.38 mm) | metric 7x19 from a European maker: Carl Stahl lists 6x19 WSC, not 7x19 |
| 7x19 coated | Loos nylon-coated, Mil-Spec and commercial | |
| minimum bend radius of the cable | none | not on any Loos or Carl Stahl rope page; Loos's pulley page gives no sheave ratio |
| PTFE-lined Bowden housing, ID / OD / bend radius | Carl Stahl Konkavex (fluoropolymer liner, ID 1.3 and 1.65; housing bend radius 40 and 50 mm) | a plain PTFE-lined spiral housing: Carl Stahl's spiral housings are POM-lined or unlined, and Kipp's is plastic-coated steel wire |

## C1 Loos & Co., nylon-coated stainless 7x19, Military (Mil-Spec-DTL-83420)

C1, https://loosco.com/product/coated-cable/nylon-coated-stainless-cable-7x19-military/. Type 302/304 stainless. The page
states no test standard for the breaking strength beyond the Mil-Spec.

| Part | Bare / coated diameter in | Breaking strength lb (min) | N (computed) | Weight lb/100 ft |
|---|---|---|---|---|
| SF0637901 | .0625 / .0937 | 480 | 2135 | 0.93 |
| SF0637902 | .0625 / .1250 | 480 | 2135 | 1.20 |
| SF0947901 | .0937 / .1250 | 920 | 4092 | 2.00 |
| SF0947902 | .0937 / .1560 | 920 | 4092 | 2.30 |
| SF1257901 | .1250 / .1875 | 1,760 | 7829 | 3.90 |

## C2 Loos & Co., nylon-coated stainless 7x19, Commercial

C2, https://loosco.com/product/coated-cable/stainless-steel-cable-nylon-coated-7x19-commercial/.

| Part | Bare / coated diameter in | Breaking strength lb | N (computed) | Weight lb/100 ft |
|---|---|---|---|---|
| SC0637910 | .0625 / .0937 | 480 | 2135 | 0.93 |
| SC0637911 | .0625 / .1250 | 480 | 2135 | 1.20 |
| SC1257917 | .1250 / not captured | 1,760 | 7829 | not captured |

## C3 Loos & Co., bare stainless 7x19, Military

C3, https://loosco.com/product/aircraft-cable/stainless-steel-cable-bare-7x19-military/. The page has no 3/64 in or 5/64 in
row (1.19 and 1.98 mm).

| Part | Diameter in | mm (computed) | Breaking strength lb (min) | N (computed) | Weight lb/100 ft |
|---|---|---|---|---|---|
| SF06379 | 1/16 | 1.59 | 480 | 2135 | 0.75 |
| SF09479 | 3/32 | 2.38 | 920 | 4092 | 1.70 |
| SF12579 | 1/8 | 3.18 | 1,760 | 7829 | 2.90 |

Bend radius: no figure on C1 to C3, and none on https://loosco.com/pulleys-and-sheaves/.

## C4 Carl Stahl Technocables, stainless rope (Edelstahlseil), 6x19 WSC

C4, https://www.carlstahl-technocables.com/de/de/produkte/drahtseile-und-litzen/edelstahlseil/. Material 1.4401. Minimum
breaking force, strength class 1770 N/mm² unless stated. No 7x19 construction is listed in 1.0 to 2.0 mm.

| Nominal diameter mm | Construction | Minimum breaking force N | Article |
|---|---|---|---|
| 1.00 | 6x19 WSC | 765 | SE000026 |
| 1.20 | 6x19 WSC | 976 | |
| 1.35 | 6x19 WSC | 1227 | |
| 1.50 | 6x19 WSC | 1590 | SE000029 |
| 1.75 | 6x19 WSC | 2020 | |
| 2.00 | 6x19 WSC | 2768 | SE000031 |

Coated versions on the same page:

| Nominal / outer diameter mm | Coating | Construction | Minimum breaking force N | Strength class N/mm² |
|---|---|---|---|---|
| 1.00 / 1.25 | PA12 | 6x19 WSC | 765 | 1570 |
| 1.20 / 1.50 | PA12 | 6x19 WSC | 976 | 1570 |
| 1.50 / 1.75 | PA12 | 6x19 WSC | 1590 | 1570 |
| 2.00 / 2.40 | PA12 | 6x19 WSC | 2768 | 1570 |
| 1.20 / 1.60 | FEP | 6x19 WSC | 1220 | not captured |

Bend radius: not on C4.

## C5 Carl Stahl Technocables, spiral housings (Spiralhüllen) for Bowden cables

C5, https://www.carlstahl-technocables.com/de/de/produkte/bowdenzug/spiralhuellen-bowdenzug/. The page heads its columns
øA / øB / øC without naming them; by the drawing they read as inner, wire-coil outer and coated outer diameter. That
reading is an inference here. Liner is POM, not PTFE. No bend radius is listed.

| Type | øA mm | øB mm | øC mm | Article |
|---|---|---|---|---|
| POM-lined | 1.50 | 3.90 | 4.70 | SP000015 |
| POM-lined | 2.20 | 4.00 | 4.90 | SP000002 |
| POM-lined | 2.70 | 5.00 | 6.00 | |
| POM-lined | 3.00 | 5.90 | 6.80 | |
| flat wire, unlined | 1.50 | 3.50 | 4.00 | |

## C6 Carl Stahl Technocables, Konkavex low-friction housing system

C6, https://www.carlstahl-technocables.com/de/de/produkte/bowdenzug/konkavex-system/. Rope 1.2 to 1.5 mm (overview text).
Housing of aluminium elements over a fluoropolymer liner.

| Element | Outer diameter mm | Minimum bend radius mm | Article |
|---|---|---|---|
| aluminium element | 5.0 | 50 | NK000001 |
| aluminium element | 5.0 | 40 | NK000002 |

| Liner | Inner diameter mm | Mass g/m | Temperature range |
|---|---|---|---|
| fluoropolymer | 1.65 | 6.5 | −200 to +260 °C |
| fluoropolymer | 1.3 | 8.5 | −200 to +260 °C |

The page does not pair liner to element, give a liner outer diameter, or give a friction figure.

## C7 KIPP K1646 Bowden cable assembly

C7, KIPP catalogue page 864, product K1646, as a maker PDF at https://www.marek.eu/data/katalogove-listy/kipp/K1646.pdf (a
distributor's host; the PDF is KIPP's own sheet; KIPP's site served no data to a fetch). Steel-wire sheath with inner
and outer plastic coating, POM sleeve. Not PTFE-lined.

| Part | Cable D mm | Cable | Sheath outer D4 mm | Length L mm | Minimum bend radius R mm | Tensile force max N |
|---|---|---|---|---|---|---|
| K1646.11X0500 | 1.5 | 1x19 stainless | 4.8 | 500 | 65 | 1000 |
| K1646.11X1000 | 1.5 | 1x19 stainless | 4.8 | 1000 | 65 | 1000 |

Price: not obtained (see `prices.md`).
