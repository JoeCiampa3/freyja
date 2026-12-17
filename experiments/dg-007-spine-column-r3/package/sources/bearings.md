# Bearing sources for the twist joint (dg-007 part B)

Tags as in the goal's conventions. No maker PDF could be downloaded: curl to nsk.com, skf.com, schaeffler.com, kaydonbearings.com,
misumi-ec.com, ntnglobal.com, koyo.jtekt.co.jp, mcmaster.com and docs.rs-online.com was refused by the session proxy (HTTP 403). Every
row below therefore came through the WebFetch tool, which summarises the page: tag `fetch-summary`, never `primary`. Rows not fetched are
recalled typical maker values with ISO 15 boundary dimensions: tag `unsourced`. 14 WebFetch calls (2 failed at the site, 1 returned only a redirect, 2 returned no table) and 3 web searches were used.

## Deep-groove ball bearings (NSK product pages)

Each page lists one designation; the fetch quoted the row of boundary dimensions, Cr, C0r, limiting speeds, f0 and mass.

| Id | Designation | d x D x B, mm | Cr, N | C0r, N | f0 | Mass, kg | URL |
|---|---|---|---|---|---|---|---|
| B1 | 6905 | 25 x 42 x 9 | 7750 | 4550 | 15.4 | 0.042 | https://www.nsk.com/engineering/6905-dgbb-sr.html (via oss.nsk.com redirect) |
| B2 | 6805 | 25 x 37 x 7 | 4950 | 3150 | 16.1 | 0.021 | https://www.nsk.com/engineering/6805-dgbb-sr.html |
| B3 | 6908 | 40 x 62 x 12 | 15000 | 10000 | 15.7 | 0.112 | https://www.nsk.com/engineering/6908-dgbb-sr.html |
| B4 | 6806N | 30 x 42 x 7 | 5200 | 3650 | 16.4 | 0.024 | https://www.nsk.com/engineering/6806n-dgbb-sr-n.html |
| B5 | 6808N | 40 x 52 x 7 | 7000 | 5550 | 17 | 0.031 | https://www.nsk.com/engineering/6808n-dgbb-sr-n.html |
| B6 | 6906 | 30 x 47 x 9 | 7950 | 5000 | 15.8 | 0.052 | https://www.nsk.com/engineering/6906-dgbb-sr.html |
| B7 | 6006 | 30 x 55 x 13 | 14600 | 8300 | 14.7 | 0.116 | https://www.nsk.com/engineering/6006-dgbb-sr.html |

The N suffix is the snap-ring-groove variant; the page gives one ratings row for the series, used for the plain 6806 and 6808.
Prices: none read (Misumi and RS hosts blocked; search results gave RS page titles only). Joe's usual source is Misumi; these are
ISO-standard sizes stocked by every maker, so any maker's equivalent row applies once read.

Not fetched, `unsourced` in `bearing_catalogue.json`: 6803, 6804, 6807, 6903, 6904, 6907, 6003, 6004, 6005.

## Thin-section four-point ring

| Id | Item | Quoted | URL |
|---|---|---|---|
| B8 | Kaydon KA020XP0 (Reali-Slim type X, 2.000 x 2.500 x 0.250 in) | bore 2 in, OD 2.5 in, width 1/4 in; "Static load rating (max)" 1710 lbf; dynamic 790 lbf; weight 0.1 lb; radial, thrust and moment capacities not listed separately; price unavailable, online ordering restricted | https://www.applied.com/c-kaydon-bearing-ka020xp0/p/102129376 |
| B9 | Kaydon Reali-Slim type X catalogue excerpt | table rows not in the text; notes: capacities not simultaneous; dynamic capacities at 1 million revolutions L10; "Static capacities are non-brinell limits based on rigid support from the shaft and housing" | https://pdf.directindustry.com/pdf/kaydon/o-pen-r-eali-s-lim-bearing-selections-type-x/14280-379677.html |

No moment rating for KA020XP0 or KA025XP0 (INA CSXA020 / CSXA025) was read. A Scribd copy of Kaydon catalogue 300 and the RBC X-type
PDF could not be fetched. The thin-ring check in `twist_design.py` therefore uses an unsourced composite rule (see the script's
`thin_ring` docstring) against the single listed static rating; KA025XP0's rating is scaled from KA020XP0 by pitch diameter (unsourced).

## Static safety factor (chosen before computing)

| Id | Quoted | URL |
|---|---|---|
| B10 | Guideline s0 for ball bearings: high certainty ("gravity loading and no vibration") 0.5 / 1 / 2 for continuous motion with permanent deformation acceptable yes / some / no, 0.4 for infrequent motion; low certainty ("peak loading") >= 1.5 / >= 1.5 / >= 2, >= 1 infrequent. Roller bearings 1 / 1.5 / 3 / 0.8 and >= 2.5 / >= 3 / >= 4 / >= 2. General P0 = X0 Fr + Y0 Fa, factors per product chapter (not given) | https://coolenbearings.com/tech/rolling-bearings/bearing-size/bearing-size-selection-based-static-load (a bearing maker's page whose table matches the layout of SKF's current guideline table; no catalogue named) |

Requirement used: s0 >= 1.5 on loads already multiplied by 1.5 (ball bearing, peak loading, continuous slow motion, some permanent
deformation acceptable because the joint needs no quiet running). s0 >= 2 (no deformation acceptable) is reported beside it.

## Recalled, `unsourced`

- B11: oscillating bearings, equivalent rotational speed n = n_osc x 2 gamma / 180 for an oscillation of amplitude +-gamma (SKF rule of
  thumb). Used for the walking life check.
- ISO 76 static equivalent load of a radial ball bearing: P0 = 0.6 Fr + 0.5 Fa, and P0 = Fr if that is larger.
- Largest static axial load of a deep-groove ball bearing about 0.5 C0 (as round 2's hardware.md section 3).
- Permissible misalignment of a deep-groove ball bearing 2 to 10 arcmin; friction coefficient 0.0015 (simplified method).
- Shaft materials (6061-T6, 7075-T6, C45): E, yield and fatigue strength are handbook values in `twist_design.py` C["materials"].
- Four-point ring: peak ball load from a moment 4.37 M / (Z Dpw) (slewing-ring practice) and Stribeck's 5 Fr / Z.
