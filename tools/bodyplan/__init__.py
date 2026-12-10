"""
Harmonia, the body plan library (body plans brief 1): fit-outs, splits and the level 0 budget check. `fy bodyplan` calls it.

- `load`      reads bodyplan/ (policy, allowances, split sets, fit-outs), the thread records it names, and the envelope ledgers and section
              tables; the one segment-to-ledger function (`ledger_stem`)
- `validate`  the schemas and the four rules; every problem names its file and key
- `level0`    the join into body plans, the volume, band, single-part screen and mass numbers, the rank, and level0.json
- `com`       the whole-body centre-of-mass shift; the only module that imports mujoco, through the checks' model loader
- `render`    bodyplan/STATUS.md (the board) and `fy bodyplan show`
- `cli`       validate | build | show

Reads only bodyplan/, thread/records/, data/envelope/<body>.yaml and <body>_sections.csv, and the model through checks/checklib.py. It
imports nothing from tools/envelope and reads no .npz (the brief's test cost rules).
"""
