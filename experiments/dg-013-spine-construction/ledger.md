# dg-013-spine-construction: ledger

Daedalus's attempt log. Athena never reads it.

- P1 (25 min): proposal, scorer S1 to S8, approaches A0 to A11. J1 answered by Daedalus.
- A0 baseline: reproduced round 3 (canal -1.17, cable 4.63, flares 5, pads 8); reach 18.5 vs 17.9 from denser sampling.
- Search v1 (largest feasible lever per level, Gauss-Seidel): ragged columns, dropped for the least-move rule.
- Search v2: KD queries too slow; cached 0.5 mm distance field, exact KD only for the back group and final scores.
- Skin: spurious negative gaps from the sign test far from the skin; sign trusted within 15 mm only.
- Joined layouts: first join had 9 flares short; added the zigzag cap (after seeing it) and the sum rule.
- final.py run 1: repair shortened L3/4 four times, cable factor 3.92 < 4.0. Added the cable bar to the repair rule; run 2: 4.001.
- ears.py run 1: in-section distance, 20 back arms without a path. Wrong measure (bone just above the plane); run 2 in 3D: 8.
- Not done: a designed back bracket, a designed T9 to L2 joint, a rerun of memo 137's solver on the new L5/S1 levers.
