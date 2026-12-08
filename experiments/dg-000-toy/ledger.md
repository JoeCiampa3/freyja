# dg-000-toy: ledger

Daedalus's attempt log. Athena never reads it.

1. P1 bound from upper_arm_R_sections.csv: expected 0.4-0.6 L. (15 min)
2. J1 card posted (A1 then A2 recommended). Joe asleep; proceeding on the recommended order per the thread rule, J1 block left for his answer.
3. A1 first run: 0.283 L, r 24.5, L 150, 6 s. Under the bound. Debug: section deepest points drift ~9 mm in y over s 90-270, so a z-parallel axis binds early. Not a bug.
4. A2 v1 (full grid tilts x shifts x radii x bisection, centre z fixed at A1's): estimated 34k oracle calls at 0.019 s, and z fixed at A1's off-centre -173 would cap L. Replaced before running by a compass search with z free, 9 starts (tilts -4/0/4). 8,355 calls, 86 s: 0.597 L, tilt (-2, 2).
