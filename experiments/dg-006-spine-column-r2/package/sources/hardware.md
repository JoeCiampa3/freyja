# Hardware sources: dg-006 spine column, round 2

Date: 2026-12-14. Sourcing worker, no commit.

How the sources were read: `curl` was refused by the container's proxy (HTTP 403 CONNECT) for every host tried
(skf.com, schaeffler.com, igus.com, mcmaster.com, misumi-ec.com, huco.com, sdp-si.com, docs.rs-online.com,
cdn.skfmediahub.skf.com, tech.thk.com, cdn.shopify.com). No `pdf-text` read was possible; `/tmp/src-hardware/` holds
nothing. Every number below is `fetch-summary`: a summarising WebFetch tool asked for exact table rows. Where the
tool said it quoted, the quote is given; otherwise the value is the tool's reading of a table, which is weaker. The shared
WebFetch budget (100/h across agents) ran out part-way through; topics 5 to 7 rest on search-result titles only
(`search-title`, weakest) or are unsourced. Prices are indicative, vendor and retrieval date as given, ex VAT.

Tilt check used throughout: need +12.7/-2 deg (14.7 deg total span; centred +-7.35 deg if mounted pre-tilted by
5.35 deg) and +-5.7 deg sideways at the worst level. A spherical bearing's tilt alpha is symmetric about any axis.

## 1. Bored spherical pivots under axial load (KEY)

### 1a. Radial spherical plain bearings

| part | d x D x B (inner) x C (outer), dk | ratings Cr / C0r | tilt alpha | price | src | how read |
|---|---|---|---|---|---|---|
| INA GE12-UK (PTFE composite, maint.-free) | 12 x 22 x 10 (B) | C0r 28 400 N | not on page | GBP 20.18 (RS UK) | S6 | fetch-summary |
| INA GE15-UK | 15 x 26 x 12 x 9, dk 22 | 17 800 / 44 600 N | 8 deg | - | S3 | fetch-summary |
| SKF GE 15 C (PTFE composite) | 15 x 26 x 12 | C 18 kN (description); "Static Load Rating - Axial 45kN" (RS mislabel: SKF C0 is radial) | not on page | GBP 18.48 (RS UK, 2026-10) | S4 | fetch-summary |
| SKF GEH 15 C (wide inner ring) | 15 x 30 x 16 | 22.4 / 56 kN | not on page | USD 31.43 (Acorn) | S11 | fetch-summary |
| INA GE17-UK | 17 x 30 x 14 x 10, dk 25 | 22 500 / 56 300 N | 10 deg | - | S5 | fetch-summary |
| SKF GEH 17 C | 17 x 35 x 20 | 31.5 kN / 78 kN (RS labels swapped axial/radial) | not on page | NOK 493 (RS NO) | S10 | fetch-summary |
| INA GE20-UK | 20 x 35 x 16 | 31 300 / 78 300 N | not on page | GBP 26.99 (RS UK) | S7, S8 | fetch-summary |
| SKF GE 20 C | 20 x 35 x 16 | 31.5 kN dyn; "78kN" static | not on page | GBP 24.51 (RS UK, 2026-10) | S9 | fetch-summary |
| INA GE20-FW (series G, wide inner ring, PTFE composite, hard-chromed ball) | 20 x 42 x 25 x 16, dk 35.5 | 51 100 / 128 000 N | **17 deg** | - | S12 | fetch-summary |
| INA GE25-UK | 25 x 42 x 20 | 51 100 / 128 000 N | 7 deg ("accommodates a tilt angle of 7 degrees") | EUR 42.84 (RS BE) | S13 | fetch-summary |
| SKF GE 20 ES (steel/steel, needs grease) | 20 x 35 x 16 | "146 kN" static | 9 deg ("9° angular alignment") | GBP 18.99 (RS UK) | S14 | fetch-summary |
| SKF GEG 20 ES (wide series, steel/steel) | 20 x 35 x ? | 146 kN static | not on page | GBP 23.30/unit in 10-pack | S15 | fetch-summary |

Tilt fit: GE..UK / GE..C standard series (7 to 10 deg) cover the +-5.7 deg sideways and, mounted pre-tilted by
5.35 deg, the +-7.35 deg sagittal span only at 10 deg (GE17-UK) with 2.65 deg margin; GE15-UK (8 deg) has 0.65 deg
margin; GE25-UK (7 deg) fails even pre-tilted (0.35 deg short). Only the wide-inner-ring
series G (GE20-FW, 17 deg) covers +12.7/-2 deg without pre-tilt. Its D = 42 mm exceeds the 29 to 40 mm body depth at
every level but the deepest; GE17-FW / GE15-FW exist (S16, S11) but their dims were not retrieved.

Axial load statement (the crux). Makers:
- Schaeffler (S1): "zulässige Bereich für das Verhältnis Fa/Fr liegt bei Radial-Gelenklagern zwischen 0 und 0,3!"
  Above 0.3 use angular-contact (oblique) bearings, Fa/Fr up to 3. The dynamic rating "kann sie nur dann voll
  genutzt werden, wenn die Belastung rein radial wirkt." It warns that high axial load causes pressure peaks from
  elastic deformation and asks the user to consult Schaeffler. Maintenance-free page (S17) worked example checks
  0.29 against "0.3 or less" (paraphrase by tool).
- SKF catalogue (S2, p. 19): "Radial spherical plain bearings can accommodate a certain amount of axial load Fa";
  P = y Fr with y from Diagram 1 (needing maintenance) / Diagram 2 (maintenance-free); if Fa/Fr > 2 use a thrust
  spherical plain bearing. Diagram values not readable in the fetch.
- Consequence for the column: the squeeze is almost pure axial (Fa/Fr >> 2). Both makers say a radial GE is the wrong
  type for that; the axial-capacity number for a radial GE is not published. Use GE..AW / GX..F (1b) or a printed
  socket on a sphere.

Friction ranges (guideline values):
- SKF Table 1, p. 35 (S2): steel/steel 0.08-0.20; steel/bronze 0.10-0.25; steel/sinter bronze composite 0.05-0.25;
  **steel/PTFE fabric 0.03-0.15; steel/PTFE composite 0.05-0.20**. Caption: "Coefficients of friction for different
  sliding contact surface combinations (guideline values)."
- Schaeffler "Vergleich der Reibungskoeffizienten" (S18): ELGOGLIDE/hard chrome 0.02-0.2; ELGOGLIDE-W11 0.02-0.15;
  PTFE composite/hard chrome 0.05-0.2; PTFE foil/steel 0.05-0.2; E40/steel 0.03-0.25; E50 0.02-0.2; ELGOTEX 0.03-0.2;
  steel/steel 0.08-0.22; steel/bronze 0.1-0.25.
- SKF specific load factors (S2 Table 4): steel/steel K = 100, K0 = 500 N/mm2 (metric); maintenance-free rows scrambled.
  SKF TX liner (S19): "K = 300 N/mm² and Ko = 500 N/mm²".

### 1b. Axial (thrust) and angular-contact spherical plain bearings

| part | dims | ratings | tilt | price | src | how read |
|---|---|---|---|---|---|---|
| INA GE10-AW (ELGOGLIDE, maint.-free, DIN ISO 12240-3) | d 10, D 30, B 7.9, C 6, T 9.5, dk 32, 38 g | Ca 73 200 N, C0a 122 000 N | 10 deg | - | S20 | fetch-summary |
| INA GE12-AW (ELGOGLIDE) | d 12, D 35, B 9.3, C 9, T 13, dk 37, 72 g | Ca 97 300 N, C0a 162 000 N | 9 deg | - | S21 | fetch-summary |
| INA GE15-AX (steel/steel) | d 15, D 42, B 10.7, C 11, T 15, dk 45 | Ca 67 900 N, C0a 261 000 N | 7 deg | - | S22 | fetch-summary |
| SKF GX 10 F (steel/steel) | 10 x 30 x 9.5 | not on page | - | USD 30.55 (MRO, MOQ 300) | S23 | fetch-summary |
| SKF GX 12 F | "12mm x 35mm x 9.3mm x 13mm" | page rows garbled (static "130 N", dk "38") - discard | "5" (no unit) | USD 94.95 (Global Industrial) | S24 | fetch-summary, unreliable |
| SKF GX 20 F (steel/PTFE FRP per RS) | 20 x 55 | 73.5 kN static axial | - | GBP 84.45/unit (20-pack) | S25 | fetch-summary |
| SKF GAC 25 F / INA GE25-SW (angular contact; smallest size) | 25 x 47 x 15 (search titles) | "38 kN" (RS title) | - | - | S26 | search-title |

Schaeffler caveat for GE..AW (S17, paraphrase): the housing disc spreads under load; full capacity needs a closed,
adequately sized surrounding structure, otherwise limit static axial load to 1.2 C. In a printed housing this applies.
Fit: GE12-AW bore 12 passes the 12 mm sheaf with zero clearance; GE10-AW does not. Tilt 9 to 10 deg: same pre-tilt
argument as 1a (+-7.35 deg needs pre-tilt 5.35 deg). D 35 mm fits bodies >= 35 mm deep. C0a 162 kN vs 5.5 kN peak: 29x.

### 1c. Spherical washers DIN 6319 (Ganter, S27)

| size | d1 C / D,G | d2 | d3 | d4 (G) | d5 | h1 | h2 | h3 | r |
|---|---|---|---|---|---|---|---|---|---|
| M10 | 10.5 / 12 | 21 | 21 | 30 | 18.5 | 0.8 | 4 | 4.2 | 15 |
| M12 | 13 / 14.2 | 24 | 24 | 36 | 20 | 1.1 | 4.6 | 5 | 17 |
| M16 | 17 / 19 | 30 | 30 | 44 | 26 | 1.3 | 5.3 | 6.2 | 22 |
| M20 | 21 / 23.2 | 36 | 36 | 50 | 31 | 2 | 6.3 | 7.5 | 27 |

Material: C/D "Case-hardened", "Hardness (550 +100) HV 10"; G "Tempered", "(350 +80) HV 30"; chemically blackened.
Tilt: Ganter gives none; "used for clamping on non-parallel surfaces". Allowed tilt is set by the bore clearance
d1(D) - bolt, i.e. small: by geometry (recalled, unsourced) about 2 to 3 deg. The M16 pair (bore 17/19) passes the
12 mm sheaf; M12 (13) passes with 0.5 mm radial clearance. Not a +-7 deg pivot; usable only as a seat for a
pre-tilt. Price: unsourced (Hoffmann and Mädler pages found, not fetched: S28).

### 1d. Polymer spherical bearings (igus igubal KGLM, flange/pillow housings)

| part | d x D | static axial / radial | tilt | price | src | how read |
|---|---|---|---|---|---|---|
| igus KGLM-12 | 12 x 26 | 1.5 kN / 5.4 kN | unsourced | - | S29 | search-title |
| igus KGLM-16 | 16 x 32 | 3 kN / 8 kN | not on page | GBP 9.11 (RS UK, 2026-10) | S30 | fetch-summary |
| igus KGLM-20 | 20 x 40 | 5 kN / 10 kN | not on page | GBP 12.77 (RS UK) | S31 | fetch-summary |
| igus ECLM-20-08-HD | 20 x 36 | 165 N axial / 3 kN radial | - | - | S29 | search-title |

KGLM-20's 5 kN static axial is below the 5.5 kN peak; KGLM-16 (3 kN) is below the 2.5 to 4.5 kN constant squeeze.
Rated -30 to +80 C. igus friction coefficient and pivot angle: unsourced (budget ran out before igus.eu/product/388).

### 1e. Other hollow ball-and-socket

Not searched to a source (budget). Candidates to check: levelling-foot ball joints with bore, GN/Ganter
self-aligning thrust washers: unsourced.

## 2. Universal joints and zero-backlash couplings (KEY)

| part | OD x L, bore | torque | angle | backlash | price | src | how read |
|---|---|---|---|---|---|---|---|
| Ruland US10 (Belden-made, friction bearing, alloy steel) | OD 15.7, L 57.2, max bore 8 | "Rated Torque 135 in-lb (15.3 Nm)", "Peak Torque 675 in-lb (76.3 Nm)" | "Max Operating Angle 45°" | not given | USD 161.99 (Zoro) | S32, S33 | fetch-summary (quoted) |
| Ruland US14 | OD 22.1, L 76.2, bore 12/11 | rated 28.2 Nm, peak 142.4 Nm | 45 deg | not given | - | S34 | fetch-summary (quoted) |
| HPC JCS02/SS (stainless, single) | OD 16, bore 8, L 58 | 8.6 Nm @100 rpm, 6.0 @200, 3.1 @800 (at 10 deg) | angle factor table | not in table | 34.31 (cur. "F"?) | S35 | fetch-summary (reconstructed) |
| HPC JCS01/SS | OD 13, bore 6, L 50 | 4.4 Nm @100 rpm | - | - | 34.31 | S35 | fetch-summary |
| HPC U813A / U816A (economy) | OD 13 / 16, L 42 / 52 | not readable | - | column "45', 40', 32', 28'" not mapped to size | 13.26 | S35 | fetch-summary, alignment uncertain |
| HPC U813C / U816C (double) | OD 13 / 16, L 60 / 74 | - | - | "1°30', 1°20', 1°04', 0°56'" unmapped | 22.37 / 21.44 | S35 | fetch-summary |
| HPC H02-A-8/8 (needle) | OD 16, L 52 | 5.8 Nm @2000 rpm | - | - | 44.68 | S35 | fetch-summary |
| SDP-SI A 5Y 8MDM06 / 08 (short, solid) | D 12.5 L 40 / D 16 L 50 | "max torque" 13 / 25 Nm | - | - | - | S36 | fetch-summary, columns uncertain |
| Huco-Pol 103.13 (acetal, OD 14.3, L 46.2, bore <= 6.35) | | peak 4.5? / static break 18? (row "13 0.85 4.5 3.2 18 45 67") | 45 deg @1000 rpm | "Backlash-free up to 108 turns" (as fetched) | - | S37 | fetch-summary, columns uncertain |
| Lovejoy D-1 (smallest) | OD 0.56 in? row "D-1 D-1B 1.75 .88 .56 .19 ..." | "Static* Breaking Torque" 110 in-lb / 12 Nm, "*not a recommended operating torque" | - | none | - | S38 | fetch-summary |
| Ruland MBC15 / MBC19 bellows (stainless bellows) | OD 15 L 25 / OD 19 L 30 | static 2.5 / 4.5 Nm | 1.5 deg | none given | - | S39 | fetch-summary |

Torque versus angle (only real rule found): HPC (S35): "The torques below are given for a 10° angle. For other
angles, the appropriate factor from this table should be applied": 5 deg 1.25, 10 deg 1.00, 20 deg 0.75, 30 deg
0.45, 40 deg 0.30. Applied to the best 16 mm OD joint (JCS02/SS, 8.6 Nm at 100 rpm, 10 deg): 8.6 x 1.25 = 10.8 Nm at
5 deg vs 16.9 Nm needed (0.64x). Lowest speed listed is 100 rpm; no near-static value. SDP-SI (S36) uses correction
factors on design torque for "less than 15 minutes" and "15 minutes to 8 hours" running, then "Resulting number must
be smaller than the breaking torque"; factor cells unreadable. Belden needle joints: no curve, smallest OD 0.745 in
(18.9 mm) (S40). Belden range page: operating torque 3 to 2486 Nm vs breaking 20 to 12 429 Nm across 9.4 to 100 mm OD
(S41), i.e. rated about 1/6 to 1/5 of break, consistent with Ruland 15.3/76.3 = 0.20.

Verdict: a 16 mm OD catalogue joint is rated 15.3 Nm (Ruland US10, angle and speed basis not stated) or 10.8 Nm at
5 deg (HPC). Neither reaches 16.9 Nm at rated level; both exceed it at peak/break (76.3 Nm). The 22 mm OD US14 (28.2
Nm) does. Round 1's Huco 13 mm "65 N m static break" remains unsourced here.

Backlash: the only numbers are HPC's unmapped column (28' to 45' single, 0°56' to 1°30' double) and HPC's
"0,2 / 0,4 / 1,0 / 1,7" row (unit unclear). "Zero backlash" claims: SDP-SI miniature ball-and-socket ("Zero backlash
through use of precision balls and burnished sockets"), SDP-SI inverted design ("Elastic preload between components
eliminates all clearances"), Belden needle ("near-zero torsional backlash"), Huco-Pol acetal, McMaster acetal
"precision" joints. None has a stated torque near 16.9 Nm at 16 mm OD. Bellows couplings at 15 to 19 mm OD carry 2.5
to 4.5 Nm static at 1.5 deg: an order of magnitude short in torque and 3x short in angle.

Telescopic/splined versions: unsourced (budget).

## 3. Bearings for the driven twist joint

| part | dims | ratings | price | src | how read |
|---|---|---|---|---|---|
| SKF 61806 (thin DGBB) | 30 x 42 x 7 | C 4.1 kN, C0 2.9 kN (radial) | GBP 28.16 (RS UK, 2026-10) | S42 | fetch-summary |
| INA AXK2542 (needle thrust cage) | 25 x 42, "Race Width 2mm" | Ca 14 800 N, C0a 58 000 N | GBP 4.31 (RS UK, 2026-10) | S43 | fetch-summary |
| INA AS2542 washer | 25 x 42 | - | unsourced (fetch refused) | S44 | search-title only |
| McMaster thin-profile crossed roller 1378N31 | 20 x 31 x 5 | dyn 310 lbf, static 290 lbf (1.29 kN), combined | not shown | S45 | fetch-summary |
| McMaster 1378N32 | 30 x 41 x 5 | 390 / 440 lbf | - | S45 | fetch-summary |
| McMaster high-load face-mount 2010N12 | 20 x 70 x 12 | 1700 / 1850 lbf (8.2 kN) | - | S45 | fetch-summary |
| McMaster 2010N13 | 25 x 80 x 12 | 1900 / 2350 lbf | - | S45 | fetch-summary |
| THK RB series | RB2008, RB2508 listed | series range C 3.23-1350 kN, C0 3.1-3970 kN; size rows behind login | - | S46 | fetch-summary |

61806: C0 2.9 kN radial; axial static of a DGBB is a fraction of that (rule of thumb 0.5 C0, recalled, unsourced),
so it cannot carry 2.5 to 5.5 kN. AXK2542 + 2 x AS2542 (washer thickness unsourced; recalled, unsourced: 1 mm each, so
4 mm stack) carries the squeeze at 10x margin but no moment: pair it with a radial guide or a second thrust bearing to
react 60 to 90 Nm. Four-point-contact thin section and IKO CRBH rows: unsourced. PTFE-lined thrust washers: unsourced.

## 4. Hollow studs, tube, retaining rings, washers (KEY)

DIN 471 external rings, McMaster (S47), thrust load capacity as listed (lbf; kN converted by me):

| shaft | groove dia | ring t | thrust load | part (phosphate steel) |
|---|---|---|---|---|
| 15 mm | 14.3 | 1 | 1550 lbf (6.9 kN) | 98541A410 |
| 17 mm | 16.2 | 1 | 1790 lbf (8.0 kN) | 98541A420 |
| 20 mm | 19 | 1.2 | 3840 lbf (17.1 kN) | 98541A123 |

McMaster's ratings are ring-limited ratings on a hardened shaft (recalled, unsourced: groove-wall capacity in a soft
or thin-walled shaft can be lower). A 15 x 12 tube leaves 1.5 mm wall; with a 14.3 mm groove the wall under the groove
is 1.15 mm. 15 mm ring at 6.9 kN vs 5.5 kN peak: 1.25x. 17 mm (on 17 x 13 tube, wall 2 mm, 1.6 under groove): 1.45x.
Precision tube 15 x 12 / 17 x 13 / 20 x 16: suppliers found (E355 EN 10305-1 hydraulic tube; Van Leeuwen, Tubes
International HPS, RS 4325741) but sizes not confirmed in any fetched row: unsourced. Hollow shoulder screws and
hardened fender washers: unsourced.

## 5. Cable hardware

Unsourced as numbers. Pages found (not fetched, budget): Nicopress stop sleeves W6-871-19-M, W7-878-5-M (S48);
ETC "Nic-Cat No 5 Material Selection and Rated Breaking Strength" PDF (S49); McMaster stop sleeves and MIL-spec swage
fittings (S50). Swaged-fitting efficiency on 7x19 (recalled, unsourced): about 100 % of cable MBL for properly swaged
MIL-spec fittings, Nicopress sleeves rated near cable strength. Tag: recalled, unsourced.

## 6. Connectors for a 12 mm sheaf

Unsourced as numbers. Pages found: Phoenix Contact SACC-M12MS-8QO (S51), Helukabel M11024556 (S52). Recalled,
unsourced: M8 coupling-nut OD about 10 mm; M12 overmoulded about 14.5 to 20 mm.

## 7. Grease covers

Unsourced as numbers. McMaster rod boots / CV boots / bellows boots catalogue pages found (S53), RS CV boot 2645481.

## Source list

- S1 Schaeffler medias, "Load carrying capacity and life" (DE), https://medias-at.schaeffler.com/de/knowledge-center/plain-bearings/load-carrying-capacity-and-life - Fa/Fr 0 to 0.3 quote above.
- S2 SKF "Spherical plain bearings and rod ends" catalogue (copy on SlideShare), https://www.slideshare.net/slideshow/sphericalplain/13583852 - Table 1 p. 35, p. 19 axial text, Table 4.
- S3 Schaeffler medias GE15-UK, https://medias-at.schaeffler.com/en/product/rotary/roulements-et-paliers-lisses/paliers-lisses/rotules/ge15-uk/p/347248
- S4 RS UK SKF GE 15 C, https://uk.rs-online.com/web/p/plain-bearings/2176688
- S5 Schaeffler medias GE17-UK, https://medias-at.schaeffler.com/en/product/rotary/waelz--und-gleitlager/gleitlager/gelenklager/ge17-uk/p/347250
- S6 RS UK INA GE12-UK, https://uk.rs-online.com/web/p/plain-bearings/2600291
- S7 RS UK INA GE20-UK, https://uk.rs-online.com/web/p/plain-bearings/2600294
- S8 ABF GE20-UK, https://www.abf.store/s/en/bearings/GE20-UK-INA/495227 (Cr 31300, C0r 78300)
- S9 RS UK SKF GE 20 C, https://uk.rs-online.com/web/p/plain-bearings/2176699 ("31.5kN dynamic load rating ...")
- S10 RS NO SKF GEH 17 C, https://no.rs-online.com/web/p/plain-bearings/2176767
- S11 Acorn SKF GEH 15 C / INA GE 15 FW, https://acorn-ind.co.uk/p/geh15c-skf
- S12 Schaeffler medias GE20-FW, https://medias-at.schaeffler.com/en/product/rotary/waelz--und-gleitlager/gleitlager/gelenklager/ge20-fw/p/347140
- S13 RS BE INA GE25-UK, https://befr.rs-online.com/web/p/plain-bearings/2600295
- S14 RS UK SKF GE 20 ES, https://uk.rs-online.com/web/p/plain-bearings/2176700
- S15 RS UK SKF GEG 20 ES, https://uk.rs-online.com/web/p/plain-bearings/0588230
- S16 ABF GE17-FW (no dims on page), https://abf.store/s/en/bearings/GE17-FW-INA/495220
- S17 Schaeffler medias "maintenance free" (DE), https://medias-at.schaeffler.com/de/knowledgebase/spherical-plain-bearing/maintenance-free
- S18 Schaeffler medias "Friction and increase in temperature", https://medias-at.schaeffler.com/knowledgebase/friction-and-increase-in-temperature
- S19 SKF Evolution, TX-line article, https://evolution.skf.com/tx-line-spherical-plain-bearings-for-maintenance-free-operation/
- S20 Schaeffler medias GE10-AW, https://medias-at.schaeffler.com/en/product/rotary/roulements-et-paliers-lisses/paliers-lisses/rotules/ge10-aw-a/p/347606
- S21 Schaeffler medias GE12-AW, https://medias-at.schaeffler.com/en/product/rotary/rolling-and-plain-bearings/plain-bearings/spherical-plain-bearings/ge12-aw-a/p/347610 - "Axial spherical plain bearing, maintenance-free, DIN ISO 12240-3"
- S22 Schaeffler medias GE15-AX, https://medias-at.schaeffler.com/en/product/rotary/waelz--und-gleitlager/gleitlager/gelenklager/ge15-ax/p/348314
- S23 MRO Supply SKF GX 10 F, https://www.mrosupply.com/products/321451/as-markdown/
- S24 Global Industrial GX 12F, https://www.globalindustrial.com/p/gx-12f-spherical-plain-thrust-bearing-metric-high-capacity
- S25 RS UK SKF GX 20 F, https://uk.rs-online.com/web/p/plain-bearings/0588232
- S26 RS IE SKF GAC 25 F (title "25 mm Bore Spherical Bearing, 38 kN, 47 mm OD"), https://ie.rs-online.com/web/p/plain-bearings/2176673
- S27 Ganter DIN 6319, https://www.ganternorm.com/en/products/3.2-Mounting-Positioning-Leveling-with-Retaining-Cables-Screws-Clamping-and-Supporting-Elements/Washers/DIN-6319-Spherical-Washers-Dished-Washers-Steel
- S28 Hoffmann DIN 6319 C M12/M16, https://www.hoffmann-group.com/US/en/hus/p/375350-M16 ; Mädler via Bernard Sanders https://www.bernardsanders.com/a/753020/ (not fetched)
- S29 RS search titles igus KGLM-12 ("1500N Axial Load Rating, 5400N Radial Load Rating, 26mm O.D"), https://uk.rs-online.com/web/p/plain-bearings/4884919 ; ECLM-20-08-HD https://uk.rs-online.com/web/p/plain-bearings/7777836
- S30 RS UK igus KGLM-16, https://uk.rs-online.com/web/p/plain-bearings/4884925
- S31 RS UK igus KGLM-20, https://uk.rs-online.com/web/p/spherical-bearings/4884931/
- S32 Ruland US10-XX-XX-F datasheet (RS), https://docs.rs-online.com/3c33/A700000013994655.pdf
- S33 Zoro Ruland US10-8MM-8MM-F, https://www.zoro.com/ruland-single-u-joint-8-mm-x-8-mm-bores-157-mm-od-steel-us10-8mm-8mm-f/i/G000673447/
- S34 Ruland US14-12MM-11MM-SS datasheet (RS), https://docs.rs-online.com/9970/A700000013995575.pdf
- S35 HPC Europe "Universal joints" PDF, https://www.hpceurope.com/docFichesTechniques/UniversalJoints.pdf
- S36 SDP-SI D815 Metric Section 7, https://sdp-si.com/D815/D815-Metric-Section7-Universal-Joints.pdf
- S37 Huco-Pol datasheet (Farnell), https://www.farnell.com/datasheets/3622276.pdf ; Huco UJ catalogue https://theengineer.markallengroup.com/production/content/uploads/2012/05/universal_joints.pdf
- S38 Timken/Lovejoy UJ catalogue, https://www.timken.com/resources/lovejoy-universal-joints-product-catalog/
- S39 Ruland bellows coupling datasheet B-122906 (RS), https://docs.rs-online.com/0b70/0900766b8002ee8a.pdf - static torque "at maximum misalignment", divide by 2 (non-reversing) or 4 (reversing).
- S40 Belden needle bearing joints, https://beldenuniversal.com/node/128
- S41 Belden high strength single joints, https://beldenuniversal.com/high-strength-single-universal-joints
- S42 RS UK SKF 61806, https://uk.rs-online.com/web/p/ball-bearings/2076957
- S43 RS UK INA AXK2542-A/0-10, https://uk.rs-online.com/web/p/roller-bearings/2600106
- S44 RS IE INA AS2542 (not fetched), https://ie.rs-online.com/web/p/bearing-accessories/2600010
- S45 McMaster crossed-roller bearings, https://www.mcmaster.com/crossed-roller-bearings
- S46 THK RB series page, https://www.thk.com/jp/en/products/cross_roller_ring/cross_roller_ring/rb/rb/
- S47 McMaster DIN 471 retaining rings, https://www.mcmaster.com/products/din-471-retaining-rings/
- S48 Nicopress, https://www.nicopress.com/products/w6-871-19-m
- S49 ETC Nic-Cat No 5, https://support.etcconnect.com/@api/deki/files/14857/Nic-Cat_No_5_Material_Selection_and_Rated_Breaking_Strength.pdf?revision=1
- S50 McMaster stop sleeves, https://www.mcmaster.com/stop-sleeves
- S51 Phoenix Contact 1424433, https://www.phoenixcontact.com/product/1424433
- S52 Helukabel M11024556, https://assets-cdn.helukabel.com/suppliers/Helukabel/documents/db/HELUKABEL_M11024556_EN_GB.pdf
- S53 McMaster rod boots, https://www.mcmaster.com/rod-boots ; CV boots https://www.mcmaster.com/products/cv-boots/

## What could not be sourced

- Any `pdf-text` read: curl refused on every host. All values are fetch-summary; none verified against a PDF page.
- SKF product-table rows (dk, alpha) for GE 12/15/17/20/25 C, GE..TXE-2LS, GEH..C tilt; SKF Diagram 2 y-values.
- A maker's numeric axial capacity for a radial GE bearing (both makers give only a ratio limit: Schaeffler Fa/Fr <= 0.3; SKF Fa/Fr <= 2).
- GE15-FW / GE17-FW dims and tilt; IKO GE..EC rows; GX 12 F / GX 15 F / GX 17 F reliable rows.
- DIN 6319 allowed tilt and price. igus pivot angle and friction coefficient.
- A U-joint torque-vs-angle curve at near-static speed; per-size backlash in degrees from any maker; Huco 13 mm steel joint 65 Nm break (round 1) and its 0.5 to 1.0 deg backlash; telescopic/splined lengths; disc and beam coupling rows.
- Four-point-contact thin section, IKO CRBH, THK RA/RB size rows; AS2542 thickness; PTFE thrust washers.
- Tube sizes, hollow shoulder screws, hardened fender washers.
- Topics 5, 6, 7: all numbers.
