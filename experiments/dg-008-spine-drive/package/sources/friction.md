# Friction of idlers and conduits

## What this supports and what is still missing

- Supports: measured loss of small 7x19 stainless over ball-bearing pulleys as a function of D/d, a 2 % maker allowance for bearing sheaves, and mu for Teflon-lined and unlined conduit.
- Idler loss: 0.24 to 1.3 % per roughly 85 degree wrap across D/d 37 to 12 (F1). This was measured at up to 33 N, so use at 1 kN is an extrapolation.
- Bowden: 0.075 to 0.10 with a Teflon liner, 0.15 with bare steel. One total turn of 180 degrees at mu 0.10 keeps 73 % (computed, exp(-mu theta)).
- Missing: any measured mu for a POM liner; any mu for bare steel 7x19 in PTFE at hundreds of newtons; any conduit compliance at our size.
- PTFE liners wear: unfilled PTFE failed at about 40,000 cycles under a 25 lb load in one patent test.

Every row is tagged `fetch-summary`: downloads were blocked in this container, so no number here was read from the file itself. Text in double quotes was returned as a quotation by the fetch; other entries in the quote column are its paraphrase of the row. Some fetches were stored copies. All read 2026-12-22.

| Id | What | Value | Unit | Tag | Quote or row | URL | Read |
|---|---|---|---|---|---|---|---|
| F1 | 0.61 mm 7x19 304 stainless on aluminium pulleys with rolling bearings, up to 33 N. Includes rope bending loss. D/d computed | c1 0.0128 (D/d 12.5), 0.00416 (25.6), 0.00239 (37.5) | fraction of tension per pulley at about 85 deg wrap | `fetch-summary` | Table 2.1: radius 3.80, 7.82, 11.45 mm; Fp = n_p ((c1 + c3 (theta - 85 deg)) T + c2) | https://digital.lib.washington.edu/researchworks/bitstreams/56475589-298c-4f02-9e10-62adc15af09c/download | 2026-12-22 |
| F2 | Crosby line-pull ratio per sheave. Worst is F4 at D/d 10 (2.1 % loss); neither is an upper bound for a bad bearing or groove | nominal 0.98, worst 0.979 | - | `fetch-summary` | Ratio B, anti-friction bearing sheaves: 0.98 (1 part), 1.94, 2.88, 3.81 | https://www.thecrosbygroup.com/wp-content/uploads/catalog/2022/en-US/443.pdf | 2026-12-22 |
| F3 | Plain bushed sheave | 0.96 | - | `fetch-summary` | Ratio A, bronze bushed sheaves: 0.96 (1 part), 1.87, 2.75, 3.59 | https://www.thecrosbygroup.com/wp-content/uploads/catalog/2022/en-US/443.pdf | 2026-12-22 |
| F4 | Force to drive rope over one sheave | 2.1 at D/d 10, 0.8 at 20, 0.5 at 30 | % of rope tension | `fetch-summary` | estimates based on work by Hind, not measured in the report | https://apps.dtic.mil/sti/pdfs/ADA001673.pdf | 2026-12-22 |
| F5 | 7x19 on a 24 mm sheave, under 500 N | 0.0053, against 0.001 to 0.0015 catalogue | - | `fetch-summary` | the authors attribute the excess mainly to cable bending | https://link.springer.com/article/10.1007/s11340-024-01097-3 | 2026-12-22 |
| F6 | Teflon tube liner, braided Dyneema cable. 0.10 is implied by the 0.53 (computed) | 0.075 to 0.10 | - | `fetch-summary` | "A friction coefficient was determined to 0.075"; "The transmission efficiency changes from 1 to 0.53 as the sheath bends from 0 to 2pi" | http://www.cs.cmu.edu/~cga/c/0273.pdf | 2026-12-22 |
| F7 | Prosthesis cable with Teflon liner; measured dynamic efficiency 80 to 84 % at up to 90 deg, below the static expectation of over 90 % | 0.092 | - | `fetch-summary` | "The coefficient of friction was reported to be 0.092" | https://core.ac.uk/download/74244327.pdf | 2026-12-22 |
| F8 | Bare 7x19 in a close-wound stainless conduit, 1.29 mm bore | 0.147 measured, 0.156 fitted | - | `fetch-summary` | "0.52 mm in diameter, uncoated stainless steel 7x19 wire rope"; cable-conduit value 0.147 | https://engineering.purdue.edu/~byao/Papers/TRO_Modeling_2010.pdf | 2026-12-22 |
| F9 | 7x7 stainless cable, 1.57 mm, 5 lb dead weight | PTFE 71.0, failed at 40,183 cycles; polyimide-filled 73.5 to 74.0, 64.5 held to 525,000 | % | `fetch-summary` | low-load S-test, 120 deg; the page labels this example both low load and high load | https://patents.google.com/patent/US6040384 | 2026-12-22 |
| F10 | Same patent, higher load | PTFE 82.0, failed at 39,700; 3 % polyimide in the 120 deg test 92.5, over 90 to 1,500,000 | % | `fetch-summary` | high-load tests, 25 lb (111 N) | https://patents.google.com/patent/US6040384 | 2026-12-22 |
| F11 | Nylon-coated cable in HDPE liner, values fitted to a model | 0.21 dynamic, 0.63 static | - | `fetch-summary` | "a 7x19 stranded stainless steel core coated in nylon"; "wound steel wire sheath with HDPE liner" | https://par.nsf.gov/servlets/purl/10311509 | 2026-12-22 |
| F12 | Flexible exoskeleton Bowden; sheath material not stated | 0.10, 0.17, 0.19; bench efficiency 67.8 to 78.5 % | - | `fetch-summary` | "mu1 = f1/N1 = 0.1, (b) mu2 = f2/N2 = 0.17, and (c) mu3 = f3/N3 = 0.19" | https://pmc.ncbi.nlm.nih.gov/articles/PMC9352506 | 2026-12-22 |
| F13 | 1 m cable, 90 deg bend, 2.5 mm bore. The same paper simulates with mu 0.5 | about +/-3 after adjustment | mm | `fetch-summary` | "the backlash could be reduced to around +/-3 mm after adjustment" | https://www.mdpi.com/2072-666X/13/10/1674 | 2026-12-22 |
| F14 | Patent description of a conventional Bowden cable | about 96 at 0 deg, about 47 at 360 deg | % | `fetch-summary` | read from Figure 4, approximate; "can be as low as 25% for large-angle bends" | https://patents.google.com/patent/US10443646B2/en | 2026-12-22 |
| F15 | HMPE coefficient of friction; the counterface was not captured, so it is not a value for aluminium or steel | 0.05 to 0.07 (Samson manual) | - | `fetch-summary` | HMPE: 0.05 - 0.07 | https://manualzilla.com/doc/5865173/the-rope-user-s-manual | 2026-12-22 |
| F16 | Dyneema friction as listed in the robot paper | 0.05 to 0.08 | - | `fetch-summary` | "from 0.05 to 0.08" | https://arxiv.org/pdf/1806.10632 | 2026-12-22 |

## Computed from the rows above (not sourced)

| Conduit | mu | efficiency at 90 deg | at 180 deg |
|---|---|---|---|
| Teflon, low | 0.075 | 0.89 | 0.79 |
| Teflon, reported | 0.092 | 0.87 | 0.75 |
| bare steel | 0.15 | 0.79 | 0.62 |

## Doubts
- F6 contradicts itself: mu 0.075 gives 0.62 at 2 pi, not the quoted 0.53, which implies mu 0.10. Its cable is Dyneema, not steel.
- F9 and F10: the S fixture is described as about 120 degree radii; whether the total wrap is 120 or 240 degrees was not settled, so no mu is derived.
- F13's mu of 0.5 is a simulation input, not a measurement; do not use it as a bound.
## Not read
- Kaneko 1991, Palli and Melchiorri 2006, Schiele 2006, Chen 2014: no readable copy found. ResearchGate characterisation of Bowden friction: fetch failed. ETH Hofmann: metadata only. US6646204 (porous PTFE duct): rate-limited twice. HAL 05175570: bot wall.
