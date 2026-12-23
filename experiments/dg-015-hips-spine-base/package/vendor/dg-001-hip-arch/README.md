Vendored for dg-012 by helper leg from `origin/exp/daedalus-dg-001-hip-arch`, commit c0eda4c47c20059ea99e9b8dfa448b5d1684a098,
`experiments/dg-001-hip-arch/package/`. `hiparch/*.py` and `results/*.json` are byte copies. `data/trials_walk_1p4.*` is cut from
`data/trials_walk_treadmill.*` (469 strides at 1.4 m/s, 24 hip channels, values unchanged; the 1.6 and 0.5 m/s strides are left out:
record 0050). The scripts here compute repo paths from their old depth; `scripts/leg_map_hip.py` resets them after import.
Data: Camargo et al. 2021, CC BY 4.0 (`data/camargo2021/ATTRIBUTION.md`).

Added by helper r1: `results/fit_packs.json`, copied unchanged from the same commit (`experiments/dg-001-hip-arch/package/results/fit_packs.json`): the earlier goal's placement searches of the three hip cans with a 35, 45 and 55 mm joint ball (`packs/hip~1ake90-8x2+ak80-64~1PC~1none~1turn-27`, `.../rj35`, `.../rj55`).
