# Prices for round 4: maker data

Spine round 4 primary source (memo 124, question 5). Read 2026-12-16. Source ids are those in `index.md`.

## Finding: no single-quantity price was obtained from any maker

No maker page read gave a price that a static fetch could read. No figure below is filled from a reseller, a search
snippet or memory.

| Topic | Maker, source | What the source gives | Single-quantity price | Currency | Date read |
|---|---|---|---|---|---|
| Bearings | NSK, B1 and B2 | no price; part pages say "Select a distributor" | not listed | | 2026-12-16 |
| Bearings | NTN, B3 | no price in the catalogue | not listed | | 2026-12-16 |
| Bearings | SKF, B4 | no price in the catalogue; the live product pages served a script shell to the fetch | not read | | 2026-12-16 |
| Bearings | Misumi, B5 | the 2019 catalogue refers to the web shop; misumiusa.com returned HTTP 403 | not read | | 2026-12-16 |
| Hollow shaft | Misumi, S1 and S2 | as B5: catalogue refers to the web shop, which returned HTTP 403 | not read | | 2026-12-16 |
| Plastics | MCAM, Ensinger, P1 to P10 | datasheets carry no price; stock shapes sell through distributors | not listed | | 2026-12-16 |
| Springs | Lee Spring, L1 and L2 | catalogue gives no price; the product page loads prices client-side and its static HTML shows $0.00 placeholders | not read | | 2026-12-16 |
| Springs | Misumi, M1 | catalogue gives no price | not listed | | 2026-12-16 |
| Springs | Schnorr, D1 | brochure gives no price | not listed | | 2026-12-16 |
| Cable | Loos, C1 to C3 | product pages show no price | not listed | | 2026-12-16 |
| Cable, housing | Carl Stahl Technocables, C4 to C6 | product pages show no price | not listed | | 2026-12-16 |
| Bowden assembly | KIPP, C7 | catalogue sheet gives no price; KIPP's site served no data to a fetch | not read | | 2026-12-16 |

"not listed" means the source read has no price field. "not read" means the maker publishes a price on a page this fetch
could not load. Reading those needs a browser session on Joe's side.
