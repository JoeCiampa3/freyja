# Sources read by the leg helper, 2026-12-22

The container's network refused direct downloads from the maker sites tried, so every web number is `fetch-summary` (WebFetch). None is `maker`.
Rows marked "address not kept" were read, but the exact link was lost with my session history; nothing in the component list rests on them.

| Page | Numbers taken |
|---|---|
| https://buyrexroth.com/product/R150201063 | FEM-E-B 16 x 5: C 14.8 kN, C0 16.1 kN, 28 mm body, 38 mm long, flange 48 mm, 0.259 kg, USD 396.30, 33 in stock |
| https://www.steinmeyer.com/fileadmin/media/downloads/en/Steinmeyer_Catalogue_Large_Ball_Screws_16-125_EN.pdf | Series 1416: 16 x 4, 3 / 4 circuits: C 8.9 / 11.4 kN, C0 11.4 / 15.2, length 49 / 53 mm; 16 x 5: 10.1 / 12.9, 12.0 / 16.0, 54 / 59 mm; body 28 mm. No price |
| https://www.nsk.com/my-en/engineering/7201bwp6-apn.html | 12 x 32 x 10, C 8.15 kN, C0 3.75 kN, 0.038 kg |
| https://uk.rs-online.com/web/p/rod-ends/1852469 | LDK, female M10, 10 mm bore, 56 mm long, 26 mm across (uncertain), static 16.6 kN, dynamic 7.5 kN, GBP 10.39, single |
| https://cdn.neugart.com/fileadmin/user_upload/Downloads/Catalog_Chapters/11_2025/PLE/PLE_2025_11_TR.pdf | PLE080, 3 / 4 / 5 / 7:1: 37 / 82 / 84 / 55 N m continuous, 105 / 140 / 175 / 104 largest; 80 mm, 133.5 mm long, 2.1 to 2.2 kg, 98 % |
| https://infosys.beckhoff.com/content/1033/ag2250_ba/8411886091.html | PLE080 by Beckhoff: 85 / 115 / 110 / 65 N m, 96 to 98 %, 2.1 kg, under 7 arcmin, 30,000 h |
| https://docs.odriverobotics.com/v/latest/hardware/pro-datasheet.html | read by the trunk helper (`data/drivers.yaml`) |
| RS 232-2781, SKF SIKB rod end (address not kept) | bore 10, M10 female, 14 mm inner ring, 59 mm long, C0 14.3 kN, C 9.8 kN, GBP 37.38, single |
| KHK 2025 spur gear catalogue and KSG2-20 page (address not kept) | KSG2-20: 44 mm, 20 wide, 0.24 kg, 82.6 N m bending, 44.0 surface; KSG2-40: 84 mm, 1.20 kg, 201 / 217 N m. The page's price was a placeholder and is not used |
| MISUMI BSST and BSSC pages, 2019 US catalogue (address not kept) | BSST2005 6.2 / 14.7 kN: too weak for the ankle (life 1.86). BSSC2005 6.6 / 14.05 kN |
| HIWIN ball screw catalogue (address not kept) | 16-5C1 1260 kgf; not used |
| Eltra Trade R151201023 (address not kept) | same ratings as R150201063; not used |
| RS 481-2699, Ewellix 16 x 5 nut (address not kept) | 32.5 x 42 mm, GBP 137.33, no rating; not used |
| Harmonic Drive CSG sheet (address not kept) | size 25 mass 1.1 kg; table unreadable, not used |

A web search, not a page read, shows RS listing NTN's 7201B (722-579); its rating and price were not read.
Pages that gave nothing: two MISUMI detail pages, sp-spareparts.de.

From the repo: `data/shoulder/inputs/packaging.yaml` (Marlow D12 DM20 rope), `data/maker-extracts/spine-r4/bearings.md` (6805, 6905), `catalog/actuators/`,
the three earlier goals' `sources.md` (in `vendor/`), memo 139's `sensor-allowances.yaml` and `sensor-list.md`.
