# Sources read by the trunk helper, all on 2026-12-22

Direct downloads were refused by the container's network (HTTP 403 at the proxy), so every web number is `fetch-summary` (WebFetch). None is `maker`.
25 fetches, the whole share. "Stored copy" = the fetch said it served one.

| URL | Numbers taken |
|---|---|
| https://mjbots.github.io/moteus/reference/hardware | absolute maximum voltage and cells: c1 51 V, r4 44 V, x1 and n1 54 V (12S or less); peak 20 / 100 / 120 / 100 A; power derating above 44 V (x1 500 W, n1 667 W). No sizes on the page |
| https://reach.dog/shop/mjbots-robotic-systems/products/moteus-x1 | reseller: x1 56 x 56 x 10 mm, 23.7 g, USD 175, 25 A / 62 A continuous, 120 A peak (stored copy) |
| https://docs.odriverobotics.com/v/latest/hardware/odrive-comparison.html | S1 50.5 V, 40 / 80 A, 66 x 50 mm, 35 g; Micro 28 V; Pro 58 V (stored copy) |
| https://docs.odriverobotics.com/v/latest/hardware/pro-datasheet.html | Pro 15 to 58 V, 20 A free air, 80 A cooled, 100 A for 3 s, 51 x 64 x 17.5 mm, 140 g cased, 72 g spreader, 32 g bare; silent on parallel motors (stored copy) |
| https://shop.odriverobotics.com/products/odrive-pro | USD 229 for one; 12 to 56 V operation, 58 V max; 70 A continuous (stored copy) |
| https://odriverobotics.com/shop/odrive-pro | redirect only |
| https://www.cubemars.com/product/driver-board-v3-0.html | 12 boards and the units each fits: AK80-4830-1C-A4 for AKE90-8 (76.33 x 85 mm), AK60-4820-1C-A2 for AKE80-8; one price, USD 59.90; no RI or RO kit named |
| https://www.cubemars.com/images/file/202511/DRV80-4830-1C-A4%20Driver%20Installation%20Instructions.pdf | 18 to 52 V, 30 A RMS, 90 A maximum, hardware AK-DRV-12S-30A (stored copy) |
| https://www.cubemars.com/images/file/202511/AK54-4810-1C-A2%20Driver%20Installation%20Instructions.pdf | 18 to 52 V, 10 A RMS, 30 A maximum, hardware AK-DRVs-12S |
| https://robotshop.com/products/solo-motor-controllers-solo-pico-58v-16a-dc-bldc-pmsm-acim-motor-controller | PICO USD 150, 8 to 58 V |
| https://www.robotshop.com/products/solo-motor-controllers-solo-uno-58v-32a-dc-bldc-pmsm-acim-motor-controller | UNO USD 340, 8 to 58 V |
| https://shop.mev-elektronik.com/wp-content/uploads/SOLO-MotorControllers_overview.pdf | PICO 11.5 A RMS / 16 A, 20 x 68 x 57 mm, 28 g; UNO 22.5 / 32 A, 38 x 89 x 68 mm, 99 g |
| https://flipsky.net/collections/v75-series | names and prices only; not used |
| https://flipsky.net/products/mini-fsesc6-7-pro-70a | 14 to 60 V, 4 to 13 cells ("4S to 12S safe"), 70 A, 200 A instantaneous, 67 x 39 x 18.7 mm, 130 g, USD 57 (stored copy) |
| https://www.maxongroup.com/medias/sys_master/root/9567255691294/EPOS4-Feature-Chart-En.pdf | EPOS4 Module 50/5, 50/8, 50/15, 60/20: voltages, currents, sizes, masses (stored copy) |
| https://discourse.odriverobotics.com/t/driving-inline-motors/3263 | user opinion: two motors on one shaft need separate control or careful calibration |
| https://harmonicdrive.de/fileadmin/user_upload/2014_12_ED_1019642_CSG_2UH.pdf | CSG-20, 25, 32-2UH: rated, average, repeated peak and momentary torque by ratio, mass 0.98 / 1.5 / 3.2 kg, input speeds and inertia, output bearing ratings. Diameters 93 / 107 / 138 mm come from the motor flange table; length and efficiency are drawings and graphs, not read (stored copy) |
| https://www.fsaeonline.com/content/Molicel-TDS--INR-21700-P50B-80122.pdf | cell 21.55 x 70.15 mm max, 71 g max, 5.0 Ah, 18.0 Wh typical, 2.5 to 4.2 V, 60 A (a copy of the maker's sheet on another site; stored copy) |
| https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-thor.md | T5000 100 x 87 mm, 40 to 130 W, transfer plate built in; developer kit 243.19 x 112.40 x 56.88 mm; T4000 40 to 70 W. No heights for the module, no masses (stored copy) |
| https://www.cnx-software.com/2025/12/23/auvidea-x242-an-nvidia-jetson-thor-t5000-industrial-carrier-board-with-dual-10gbe-pcie-x16-csi-2-camera-support/ | X242 125 x 104.6 mm, 24 to 48 V, EUR 599 to 799 (news page; stored copy) |
| https://www.evwest.com/support/p105.pdf | Gigavac P105: 50 A continuous, 100 g, 48 V coil (64 V max, 45 mA), drawing figures 78.74 / 69.3 / 45.97 mm, unlabelled (stored copy) |
| https://bravoelectro.com/rsd-200c-24.html | RSD-200C-24: 33.6 to 62.4 V in, 24 V 8.4 A, 7.52 x 3.39 x 1.57 in, USD 116.30 |
| https://robu.in/?p=1045707 | nothing: the page held no product data (BMS stays an estimate) |
| https://uk.rs-online.com/p/locking-bushes/7542570 | Trantorque GT 25 mm clamp hub (6202825UP): 390 N m, OD 45, L 47.6 mm, GBP 65.42 ex VAT. Read by dg-008 on 2026-12-22 (`vendor/dg-008-spine-drive/sources/parts.md` P6), not reopened here |

The robotshop pages were cut off before their size tables.

Repo: `decisions/0009`, `0049`; `sim/benchmarks/spine_articulation.json`; `bodyplan/` (allowances, splits, placement); memo 136; `docs/levers.md`; `data/skeleton/*.json`; `catalog/`;
`data/maker-extracts/spine-r4/bearings.md`. Other branches: memo 137 and `experiments/dg-008-spine-drive` (`origin/claude/project-thread-he1d85`, vendored in `vendor/dg-008-spine-drive/`),
memo 139 (`origin/claude/project-thread-gw7nuv`, vendored in `vendor/dg-010-sensor-set/`). Project memory: `supplier-questions.md` (CubeMars has no repeated-peak rating for the AKE90-8; 170 N m is instantaneous, under 3 s; asked whether stacked kits can share a driver, no answer recorded).
