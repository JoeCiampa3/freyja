# dg-011-cfrp-method: ledger

Daedalus's attempt log. Athena never reads it.

## P1
- Ticket copied verbatim and committed first (2b85c6c8). Memo 140 and dg-011 unused on main and on 26 remote branches.
- Direct download of every report host is blocked (wichita.edu, ntrs.nasa.gov, rosap.ntl.bts.gov, lambolab.org). All reading is by
  summarising fetch. Four own fetches (NCAMP 8552 report, two Feraboli papers, one FAA report) gave the back-of-envelope numbers.
- catalog/ holds actuators, brakes and reducers only: no material stock entry exists yet.
- J1 answered by Daedalus (standing rule 2026-12-09): L3, L1, L2, L4, F1, G1, G2.

## P2
1. Three Opus helpers, one extract file each (laminates, forged and quality, fatigue and codes), 30 fetches each, shared schema.
   About 7 min wall clock, 331k helper tokens. Gaps: Germanischer Lloyd factors, AR-10/6 S-N tables, WWFE data, wet layup scatter.
2. score_laminates.py first run. Surprise: my P1 estimate for L3 (r 1.02 and 1.07 from the quasi-isotropic coupon) held for
   tension only. In compression the hard laminate fails at a lower strain than the quasi-isotropic one (r 0.74 on IM7/MTM45-1),
   so the transfer rule had to turn round: the hardest laminate stands in for softer ones, never the reverse.
3. L2 (fibre strain) is unsafe on IM7/8552 (0.77) and fine on IM7/MTM45-1 (0.96 to 1.37): the lamina value cannot tell which.
4. Point-stress distance: 0.71 to 1.12 mm over eight fits; carried across laminates it is unsafe (0.83). Dropped as a transferable
   rule. No second hole size exists in the laminate data, so the rule cannot be tested for hole size at all.
5. Forged: plain net-section rule fails in compression (0.78). Added F1n (notched coupon) before looking at design values; it is
   the only added rule. The paper's own d0 (4.9 mm) does not reproduce with my finite-width form (fit gives 6.98 mm); reported.
6. Fatigue: slopes fitted to AR-01/24 as an envelope; said so in the claims. Boursier's 60 % at 110 cycles is a survivor, not a
   failure (first read it as a failure and nearly wrote a steeper forged rule).
7. Reliability mapping: the scorer ran at 90 % coverage (B-basis) as the proposal fixed; the draft amendment uses adr-0019's own
   95 and 99 % classes. Both are in basis.json. A question for Joe.
8. Round 1 (Athena, Sonnet): 9 upheld, 5 weakened, 1 refuted, 1 untested. She broke the hole check: my draft never said where the
   strain is read, and with the hole in the model it counted the hole twice (r up to 4.99). My mistake: I scored a nominal rule
   and wrote a point-wise check. She also caught 90 % scores quoted for a 95/99 % method, four wrong percentages (I had written
   1 - r for "overpredicts by"), a frame size below my own 71.3 kN, and the silent drop of the shear check and of S3 and G2.
9. Round 2 work: found a hole-size series (Bristol, IM7/8552, 3.2 to 50.8 mm). It broke the draft a second time: the open-hole
   coupon value is unsafe for bigger holes (0.75). The stand-off read with d0 from the laminate's own two coupons follows the
   bigger holes within -0.1 / +3 %. Coverage sweep added; nothing turns unsafe, the transfer rule gets wasteful at 99 %.
   G2 scored (2.5 to 4.5, fails the "twice" bar). All percentages now computed by claims_numbers.py.
10. Round 2 (Athena): 13 upheld, 6 weakened, 1 refuted (the draft text). My mistakes: I rewrote the hole check as a strain read
    and scored the textbook stress form (5 % unsafe on its own coupon as worded); I applied a wet-Tg margin to dry onsets and
    used 2 of 4 hardener entries; the plan did not measure the compression modulus my scores used; I miscounted 6 for 5.
11. Round 3 work: strain read implemented and scored (d0 0.56 mm; 1.00 to 1.03 on the larger holes), one-modulus rescoring
    (own coupons 1.09 to 1.49 over the coverages; transfer max 2.91), temperature rule restated as an upper bound.
12. Round 3 (Athena, the cap): 16 upheld, 2 weakened (C8, C16), 1 refuted (C15), 1 untested (C14). Still wrong: no strain reading
    on the forged coupons; D6(e) percentages from the two-modulus scoring (34/18, should be 41/23); three wrong sentences in the
    plan; non-blind forged cases are 9, not 5. All corrected by script numbers after the round; not refereed. report.md written.

## Cost
Helpers 331k tokens. Own fetches 6.
