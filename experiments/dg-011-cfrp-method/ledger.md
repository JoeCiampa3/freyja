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

## Cost
Helpers 331k tokens. Own fetches 6.
