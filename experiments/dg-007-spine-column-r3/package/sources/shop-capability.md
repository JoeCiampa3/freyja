# Shop capability for the spine column (dg-007)

Read in full: decisions/0021-process-plan.md (adr-0021), decisions/0022-dmc2-qualification-protocol.md (adr-0022),
decisions/0024-provisional-design-rules.md (adr-0024), data/design_rules/rules.yaml, and section 4 of Joe's review of round 1
(round2 folder of the project files). These are repo records and Joe's own text, so every line here is `primary`. The numbers
are in `package/data/materials.json` under `shop` (keys named in brackets), made by `package/scripts/materials.py`.

## The short version

- **No lathe.** A soft rule (adr-0021 D3b). Round features are milled (interpolated or reamed), bought, or outsourced on bench
  evidence or Joe's ruling for that part (D4a). A lathe is considered when outsourced turning spend nears its cost (D4b).
  [`shop.machines.lathe` = false]
- **One mill, not yet qualified.** The DMC2 Mini, 3-axis, 24,000 rpm, flood. It has cut only its own bed (adr-0022 Context).
  Until T0 to T4 pass, a design may assume adr-0024 D2's bands and must tag anything tighter (adr-0024 D8).
- **Mill tolerance a design may assume today** [`shop.capability_assumed_now`]: position +/-0.05 mm in one setup, +/-0.1 mm
  between setups; interpolated bore +/-0.03 mm, roundness 0.02 mm; reamed H7 at 3 and 5 mm only; flat 0.05 mm per 100 mm;
  Ra 3.2 um general, Ra 1.6 um on seats; untoleranced ISO 2768-mK (+/-0.2 mm for 6 to 30 mm). Source adr-0024 D1, D2.
- **What the mill must show first** [`shop.qualification_thresholds_adr0022`], half of each band: repeatability 0.01 mm,
  backlash 0.02 mm after compensation, position +/-0.025 mm over 75 mm, flatness 0.025 mm per 100 mm, bores +/-0.015 mm and
  roundness 0.01 mm (at 22 and 42 mm), coaxial 0.02 mm in one setup and 0.05 mm across a flip, walls +/-0.05 mm, hole pattern
  +/-0.025 mm. Source adr-0022 D5 to D8.
- **No heat treatment, no hardened steel made in house.** Only a propane forge and an untrusted IR pyrometer (Joe's review
  section 4). Hardened dowels, shafts and bearings are bought (adr-0021 D2a, adr-0024 D5b).
- **Printer:** Elegoo Neptune 4 Plus, PLA and PETG today. A printed functional part waits on rm.v1-printing-qualified
  (adr-0021 D5b). PA12-CF would need a hardened nozzle and an enclosure (round 2 sources, not re-read).
- **Casting:** urethane at room temperature in printed PLA/PETG moulds, degassed with the vacuum pump. Heated cures need a
  mould material above the cure temperature (adr-0021 D5c; Joe's review section 4).
- **Composites:** planned, not qualified. No in-house composite in a functional part until rm.v1-composites-qualified; forged
  CF is for non-structural shells and covers (adr-0021 D6b, D6e). No CFRP cutting on the DMC2 until a dust plan exists (D7).

## Machines and tools

| item | what | source |
|---|---|---|
| mill | Shariff DMC2 Mini, 3-axis, spindle to 24,000 rpm, flood coolant (mist declined), unheated barn below freezing in winter | adr-0021 Context and Rejected; adr-0022 Context |
| envelope | X 304.8, Y 177.8, Z 139.7 mm; 158.75 mm table to spindle; vise opening 101.6 mm, jaws about 73.7 mm [`shop.machines.envelope_mm`] | adr-0024 D7(a) |
| tooling | 3-flute carbide 1 to 6 mm (Al); 4-flute coated 1 to 6 mm (steel); 4 mm ball mills; 4 mm chamfer; 10 mm insert mill; 3 and 5 mm reamers | adr-0024 Context; Joe's review s4 |
| threads | hand tapped today, thread milling later; M2.5 to M6, 6H; 2 x D engagement in 6061; helical inserts or through-bolts on load paths | adr-0024 D6 |
| metrology | calipers, 0.0001 in dial indicator, spindle magnetic base, 1-2-3 blocks; a 0-1 in digital micrometer (0.00005 in), a 1-2 in vernier micrometer and a metric pin set 1.725 to 6.025 mm | adr-0022 Context; Joe's review s4 |
| printer | Elegoo Neptune 4 Plus, PLA and PETG | adr-0021 Context; Joe's review s4 |
| other | vacuum pump (composites), drill press, arbor press, propane forge, IR pyrometer (untrusted) | adr-0021 Context; Joe's review s4 |

## Design rules for small aluminium and plastic parts (adr-0024) [`shop.dfm_rules`]

| rule | value | clause |
|---|---|---|
| smallest general tool | 3 mm, so internal corners R >= 1.6 mm | D7(b) |
| 1 and 2 mm tools | local features only, depth <= 2 x D until the cut test | D7(b) |
| pocket depth | <= 4 x tool diameter | D7(c) |
| drilled depth | <= 6 x hole diameter | D7(c) |
| walls | >= 1.5 mm; 1.0 mm locally where short | D7(c) |
| undercuts | none, except what a slot, keyseat or chamfer cutter reaches | D7(d) |
| setups | normally <= 3, datums A/B/C first | D7(e) |
| location | two dowels per interface (one hole, one slot or diamond pin), 3 or 5 mm, H7 reamed, bought hardened | D5 |
| seats | clearance fit plus anaerobic retainer; press and transition fits wait for rm.v1-press-fits; axial position by shoulders | D3 |
| temperature | every fit checked at 10 and 40 C | D3(e) |
| waits for the qualified mill | interference or transition fits; bores tighter than +/-0.03 mm; coaxial bores across setups; position tighter than +/-0.05 mm; any dimension metrology cannot resolve to a tenth of its tolerance [`shop.waits_for_qualification`] | D8 |

## Not available [`shop.not_available`]

Lathe (soft rule); heat treatment and hardened steel parts; grinding, honing and lapping equipment (none listed); functional
prints before rm.v1-printing-qualified; in-house composites in functional parts before rm.v1-composites-qualified; CFRP cutting
on the DMC2 before a dust plan; heated urethane cures in PLA/PETG moulds; bore gauging to 0.001 mm (to buy under adr-0022 D9).

Small finding [`shop.finding`]: adr-0022 D9 lists micrometers as "to buy", while Joe's review section 4 (2026-12-14) lists a
0-1 in digital micrometer and a 1-2 in vernier micrometer on hand. Probably bought since; not a conflict for this goal.

## Making the dome and cup on a 3-axis mill [`scallop`]

Geometry, not a source. A ball-end mill surfacing a sphere of radius R = 12 mm with stepover s leaves cusps of height h.
Flat: h = r - sqrt(r^2 - (s/2)^2), about s^2 / (8 r). On the dome (convex) about s^2/8 x (1/r + 1/R); in the cup (concave,
needs r < R) about s^2/8 x (1/r - 1/R). The script uses the exact two-ball construction.

| ball dia | stepover | flat | dome | cup | key |
|---|---|---|---|---|---|
| 4 mm (on hand) | 0.1 mm | 0.6251 um | 0.7293 um | 0.5209 um | `scallop.rows[0]` |
| 4 mm | 0.05 mm | 0.1563 um | 0.1823 um | 0.1302 um | `scallop.rows[1]` |
| 4 mm | 0.02 mm | 0.025 um | 0.02917 um | 0.02083 um | `scallop.rows[2]` |
| 6 mm (not on hand) | 0.1 mm | 0.4167 um | 0.5209 um | 0.3125 um | `scallop.rows[3]` |
| 6 mm | 0.05 mm | 0.1042 um | 0.1302 um | 0.07813 um | `scallop.rows[4]` |
| 6 mm | 0.02 mm | 0.01667 um | 0.02083 um | 0.0125 um | `scallop.rows[5]` |

Reading: at 0.1 mm stepover the cusps are under 1 um with either ball, well below adr-0024's Ra 1.6 um seat finish, so the
scallop is not what limits the sphere. Form error comes from the machine (position +/-0.05 mm today, +/-0.025 mm after T1) and
tool deflection. The 4 mm ball (on hand) reaches a cup of radius 12 mm; the brief's 6 mm ball is not in the shop's list.
Lapping dome and cup together is common practice for spherical seats (unsourced: no maker note or paper reached). With a POM or
PET-P cup there is no need to lap the pair: the plastic beds in. Polish the aluminium dome, then anodise.
