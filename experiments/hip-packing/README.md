# Hip packing search (experiment)

Branch `exp/hippack-<label>` only; nothing here merges to main. Brief: `docs/briefs/experiments/hip-packing-search-brief.md` (on main). Memos: `memos/`.

The question: can the hand loop of packing the hip actuation module (choose bearings, transmission, structure; place; find a clash; change one thing) be written as a search?
A candidate is a set of oracle primitives on the links of a three-joint hip chain; one number scores it against the body envelope and the occupied space; seeded scipy
optimizers search each architecture family. Nothing here checks strength, stiffness, fatigue or life, and the envelope is advisory geometry (adr-0007).

| Module | What it does |
|---|---|
| `hippack/paths.py` | where the model, the reserved registry and the gitignored envelope cache are (the cache is read from the main checkout, or `HIPPACK_CACHE_DIR`) |
| `hippack/kinematics.py` | the 590-pose sweep and thigh orientations from `tools/envelope/foreign.py`; any orthonormal chain decomposed onto them; level rotations; M = dq/dp |
| `hippack/envelope.py` | the pelvis + thigh union skin query (the arithmetic of `oracle.clearance_union`), the reserved spine modules |
| `hippack/candidate.py` | parts, limits, candidates; surface sampling at any spacing |
| `hippack/scoring.py` | the score: eight hard terms in mm, the surrogate pair distance (branch and bound, exact to 2 mm sampling) |
| `hippack/families.py` | the generic chain builder; families A (45/45 differential), B (serial), C (thigh-borne serial); reported mass, torque capacity, bearing ratings |
| `hippack/oracle_bridge.py` | the oracle as judge: registries and pose files written out, `clearance_union` and `component_margins` at 1 mm |
| `hippack/search.py` | seeded `differential_evolution` with integer genes, archive of every evaluation |
| `catalog.yaml` | every part type with its citation, or tagged `unsourced` |
| `scripts/gp0.py` | gate G-P0: oracle and surrogate timing, agreement on 50 random candidates |

Tests: `python -m pytest experiments/hip-packing/tests` from the worktree root (the repo's own suite is not run on this branch).
