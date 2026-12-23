# Follow-up to memo 143: what an AKH70-48 can repeat on the spine bends

Asked by Joe on 2026-12-23. An estimate, not a rating; not refereed. `repeated_peak.py` writes `repeated_peak.json`; `figure.py` (needs matplotlib) draws it.

- Planning estimate 110 N m: catalogue practice gives 111 to 118 (Neugart PLQE T2max = 1.6 x T2N for 30,000 output revolutions; Harmonic Drive CSG
  repeated peak = 0.51 to 0.56 of momentary). Both read through a summarising fetch.
- Gear life, anchored to CubeMars's 1000 h at rated torque on an AKE90-8 and assumed to hold here: 113 to 200 N m for 10 years at 200 deep bends a day.
  Exponents 3, 6.2 and 8.7 are from memory of bearing practice and ISO 6336-3. Below the bending knee only; output revolutions stand in for tooth cycles.
- Heat: winding mass and thermal resistances are assumptions, so the hold times span about 20 times.
- Of the memo 147 cells only 294 N m (worst friction, 1.5 factor) is that memo's; the other three are scaled by 294.2 / 252.8.
- Record 0049's 1.5 factor and adr-0009's rule (repeated peak = rated) are unchanged.
- `one_motor.py`: forward-back on one motor, 1.5 factor against the momentary peak and the plain bend against the repeated torque (a proposal, not a rule).
  One AKE90-8 passes on its catalogue ratings alone from 4:1 up, at full bend speed, at 48 and 43.2 V. No room check.
