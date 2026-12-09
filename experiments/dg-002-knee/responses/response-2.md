# dg-002-knee: response to review 2

Review 2: 12 upheld (C1 to C7, C11 to C14, C16), 6 weakened (C8, C9, C10, C15, C17, C18), none refuted. C5, C7 and C12 moved from weakened to
upheld. Each remaining weakening is accepted. What changed for round 3:

- **C8** (three bodies sit at or above the 3 mm kill line; the sideways offset rests on an unsourced reducer width). Correct, and my round 2
  wording leaned on the wrong disproof condition. Rewritten on the ticket's second condition: the only body that keeps the scorer's 5 mm on
  the knee axis is the RI70, and it fails the rows on both bases. The claim now says fit alone does not remove the RI85-PH, the AKE80-8 or
  the RO80 lite, and the sideways numbers are marked as information with no sourced width.
- **C9** (the flexed room is constant by construction; only a linear radial stroke was examined). Both stated in the claim now: the 49.75 and
  45.0 mm are a mesh measurement at the zero pose only, the flexed values are the swept rule and not a measurement, and the other mechanisms
  adr-0044 D2 admits were not examined.
- **C10** (D only; in-sample best of many; no stroke home or load path). The claim says "on basis D only" in its first sentence and that its
  figures are in-sample. The out-of-sample check is the new C20 (`a4_holdout.py`). The stroke home and load path are the new C19.
- **C17** (margin against the standard error; one speed; a human reference). The claim now carries the standard errors: basis D is 0.2 SE above
  the literature mean, basis A 3.2 to 4.1 SE above. It also says what the comparison cannot do: both the paper and basis D are human moments
  scaled by mass.
- **C18** (unsourced shares; standing missing). Standing added with its cited load (1.5 N m, stand_static). The stair and sit-to-stand shares
  are now presented as proposals with no source, for Joe to accept or replace. It stays a classification without a script.
- **C15** is unchanged. Its weakening stands: the reducer's limits are an unchecked extraction, and A6 was abandoned on it, not decided on it.

New claims:

- **C19** names the knee zone's stroke home and says exactly what is shown (40 kN, including the 0.55 m sensitivity, given a joint core within
  35.8 mm, respectively 30.8 mm) and what is not (20 kN; the absorber; the core itself).
- **C20** is a subject split. It found something I had not seen: the speed margin does not generalise across subject groups unless the fastest
  subjects are in the picking set, while the torque rows do.

The ticket items the review lists as open (the adr-0037 D5 load path, the 0.55 m drop costed against a concept, a named stroke home) are what
C19 addresses.
