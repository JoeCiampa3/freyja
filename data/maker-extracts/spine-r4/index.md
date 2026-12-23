# Maker extracts for spine round 4: sources

These are the maker data that memo 124, question 5, asked for, to size the spine's bearings, shaft, pads, springs and cable.
All sources were read on 2026-12-16. Each topic file cites the ids below, with the page. The PDFs are kept outside the repo.

| Topic | File | Maker data | Gap |
|---|---|---|---|
| Bearings 6805 / 6806 / 6905 (and 6906) | `bearings.md` | NSK, NTN, SKF, Misumi | SKF 6805 is listed as 61805 only (no 6805 designation); NSK contact-sealed DDU masses not on NSK's site |
| Hollow shaft 25 x 16 (and 30) | `shaft.md` | Misumi | no price; no D30 shaft with a 16 mm bore (D30 bore is 17 or 12) |
| Plastics POM-C, PET-P, PET-P + PTFE, bearing PEEK, UHMW-PE | `plastics.md` | MCAM, Ensinger | no creep or long-term compressive limit from either maker; no Ensinger UHMW-PE read |
| Springs, compression and disc | `springs.md` | Lee Spring, Misumi, Schnorr | Misumi SW tables give no solid length; no Mubea maker copy found |
| Cable 7x19 and Bowden housing | `cable.md` | Loos, Carl Stahl Technocables, KIPP | no cable bend radius from any maker; no metric 7x19; no PTFE-lined spiral housing |
| Prices | `prices.md` | none | no single-quantity price readable from any maker page |

## Sources

| Id | Maker | Title | Date or revision | URL | Topics |
|---|---|---|---|---|---|
| B1 | NSK | Deep Groove Ball Bearings (Americas brochure), pp. 11-12 | SRDG/APB/25, (c) 2025 | https://www.nsk.com/content/dam/nsk/am/en_us/documents/bearings-americas/Deep-Groove-Ball-Bearings.pdf | bearings |
| B2 | NSK | per-part pages 6805, 6805ZZ, 6805VV, 6805ZZC2, 6806, 6806ZZ, 6806VV, 6905ZZ, 6905DDU, 6906DDU (6805DDU and 6806DDU return 404) | live pages, undated | https://www.nsk.com/engineering/<part>-apn.html (e.g. https://www.nsk.com/engineering/6805zzc2-apn.html) | bearings |
| B3 | NTN | Ball and Roller Bearings, CAT. No. 2203/E, pp. B-24 and B-25 | imprint AE81 CAT.No.2203/E 20.09.06 | https://ntnamericas.com/wp-content/uploads/2020/12/2203E_Web.pdf | bearings |
| B4 | SKF | Rolling bearings, PUB BU/P1 17000/1 EN, pp. 272 and 324 | October 2018 | https://www.skf.com/binaries/pub12/Images/0901d196802809de-Rolling-bearings---17000_1-EN_tcm_12-121486.pdf | bearings |
| B5 | Misumi | FA mechanical components catalogue (US), pp. 1018 and 1026 | 2019 | https://mx.misumi-ec.com/en/pdf/fa/2019/2019_US_1018.pdf and https://mx.misumi-ec.com/en/pdf/fa/2019/2019_US_1026.pdf | bearings |
| S1 | Misumi | FA catalogue (US), hollow shafts SPJ / SSPJ / PSPJ / RSPJ, pp. 276-277 | 2019 | https://mx.misumi-ec.com/en/pdf/fa/2019/2019_US_0276.pdf | shaft |
| S2 | Misumi | FA catalogue (US), hollow shafts FSPJ / FPSPJ, pp. 288-289 | 2019 | https://mx.misumi-ec.com/en/pdf/fa/2019/2019_US_0288.pdf | shaft |
| P1 | Mitsubishi Chemical Advanced Materials | Product datasheet, Ertalyte TX PET | issue 28/09/2026 | https://www.mcam.com/mam/54372/GEP-Ertalyte™%20TX%20PET_en_US.pdf | plastics |
| P2 | Mitsubishi Chemical Advanced Materials | Product datasheet, Ertalyte PET | issue 20/10/2026 | https://www.mcam.com/mam/54370/GEP-Ertalyte™%20PET_en_US.pdf | plastics |
| P3 | Mitsubishi Chemical Advanced Materials | Product datasheet, Ertacetal C POM-C | issue / revision 30/06/2026 | https://www.mcam.com/mam/63654/GEP-Ertacetal™%20C%20POM-C_en_US.pdf | plastics |
| P4 | Mitsubishi Chemical Advanced Materials | Product datasheet, Ketron HPV PEEK | issue 20/10/2026 | https://www.mcam.com/mam/54313/AEP-Ketron™%20HPV%20PEEK_en_US.pdf | plastics |
| P5 | Mitsubishi Chemical Advanced Materials | Product datasheet, TIVAR 1000 Virgin UHMW-PE | issue 02/12/2026 | https://www.mcam.com/mam/54452/PE-TIVAR™%201000%20Virgin%20UHMW-PE_en_US.pdf | plastics |
| P6 | Ensinger | Datasheet TECAPET TF grey (stock shapes) | 2023/07/19, ver. AD | https://www.ensinger-online.com/modules/public/sheet/createsheet.php?SID=832&FL=0&FILENAME=TECAPET_TF_grey_0.PDF | plastics |
| P7 | Ensinger | Datasheet TECAPET white (stock shapes) | 2023/07/19, ver. AE | https://www.ensinger-online.com/modules/public/sheet/createsheet.php?SID=830&FL=0&FILENAME=TECAPET_white_0.PDF | plastics |
| P8 | Ensinger | Datasheet TECAFORM AH natural (stock shapes) | 2023/07/19, ver. AF | https://www.ensinger-online.com/modules/public/sheet/createsheet.php?SID=1344&FL=0&FILENAME=TECAFORM_AH_natural_0.PDF | plastics |
| P9 | Ensinger | Datasheet TECAPEEK PVX black (stock shapes) | 2023/07/19, ver. AE | https://www.ensinger-online.com/modules/public/sheet/createsheet.php?SID=672&FL=0&FILENAME=TECAPEEK_PVX_black_0.PDF | plastics |
| P10 | Ensinger Inc. (US) | Datasheet TECAPEEK PVX black (stock shapes), US units | 2017/09/19, ver. A2 | https://www.ensinger-online.com/modules/public/sheet/createsheet.php?SID=1640&FL=14&FILENAME=TECAPEEK_PVX_black_14.PDF | plastics |
| L1 | Lee Spring | Lee Spring catalogue (US), compression springs PDF pp. 135-151, HEFTY die springs PDF pp. 183-198 | PDF created 2025-10-08 | https://www.leespring.com/download/lee-spring-catalog-us.pdf | springs |
| L2 | Lee Spring | Product page, compression spring LCM200LM03M, music wire | live page | https://www.leespring.com/product/compression-spring-lcm200lm03m-music-wire | springs, prices |
| M1 | Misumi | Press die components: coil springs SWL / SWM / SWH / SWB, pp. 2-367 to 2-370 | P2_0369-0370_F37_en, file dated 2018-02-26 | https://de.misumi-ec.com/files/images/products/docs/springs.pdf | springs |
| D1 | SCHNORR | Product range EN, disc springs standard material, PDF pp. 10-18 | 2017-03 | https://www.schnorr-group.com/fileadmin/user_upload/Produktbroschuere_EN_2017-03.pdf | springs |
| C1 | Loos & Co. | Nylon-coated stainless cable 7x19, Military | live page | https://loosco.com/product/coated-cable/nylon-coated-stainless-cable-7x19-military/ | cable |
| C2 | Loos & Co. | Stainless cable, nylon-coated 7x19, Commercial | live page | https://loosco.com/product/coated-cable/stainless-steel-cable-nylon-coated-7x19-commercial/ | cable |
| C3 | Loos & Co. | Stainless cable, bare 7x19, Military (bend radius looked for at https://loosco.com/pulleys-and-sheaves/) | live page | https://loosco.com/product/aircraft-cable/stainless-steel-cable-bare-7x19-military/ | cable |
| C4 | Carl Stahl Technocables | Edelstahlseil (stainless rope) | live page | https://www.carlstahl-technocables.com/de/de/produkte/drahtseile-und-litzen/edelstahlseil/ | cable |
| C5 | Carl Stahl Technocables | Spiralhüllen Bowdenzug (spiral housings) | live page | https://www.carlstahl-technocables.com/de/de/produkte/bowdenzug/spiralhuellen-bowdenzug/ | cable |
| C6 | Carl Stahl Technocables | Konkavex-System | live page | https://www.carlstahl-technocables.com/de/de/produkte/bowdenzug/konkavex-system/ | cable |
| C7 | KIPP | K1646 Bowden cables, catalogue p. 864 (KIPP sheet on a distributor's host) | PDF created 2023-08-15, modified 2026-02-25 | https://www.marek.eu/data/katalogove-listy/kipp/K1646.pdf | cable |

## Looked for and not used

| Source | Why not used |
|---|---|
| Lee Spring compression spring catalogue (US), 2021 | superseded by L1 |
| misumiusa.com product pages (bearings, shafts, prices) | HTTP 403 to automated reads |
| Misumi 2019 US pp. 198-199 | HTTP 404 |
| SKF live product pages | served a script shell, no data |
| Loos 2023 catalogue PDF | HTTP 404; the HTML product pages C1 to C3 were read instead |
| Mubea disc spring catalogue | only copy found is on a third-party host |
| KIPP product pages | served no data to a fetch; the K1646 sheet C7 was read instead |
