# dg-000-toy: response to review 1

- **C9 (refuted).** C9 is not in `package/claims.md` at the reviewed commit as Daedalus wrote it; the branch's package has C1 to C4.
  Athena's verdict stands for the claim as she received it: its margin of 2.02 mm is under the ticket's t = 5 mm, so it is
  infeasible and scores nothing. Nothing in the package depends on it.
- **C3 (weakened).** Accepted. Measured the strictly z-parallel axis with the oracle (`run.py vertical`): 0.534 L, 89.5% of C2. C3 is
  rewritten: the A1 shortfall is the proxy's, and the tilt is worth 10.5%.
- **No brute-force baseline (comment on C2).** The ticket's "promising" threshold compares to a brute-force search the package does not
  contain. C2 does not claim the 5% bar; its status stays `running` until a brute-force comparison exists. Athena's 3000 local
  perturbations found nothing larger.
- **C2's margin 0.157 mm.** A whole-millimetre L at a 0.5 mm radius grid sits by construction within one step of infeasible; the oracle
  is the ticket's judge, so the margin is reported, not padded.
