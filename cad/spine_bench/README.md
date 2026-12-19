# Freyja L45 Bench

The L4/5 bench article's layout in Fusion (spine pivot CAD brief 1, adr-0056). Frame: x forward, y up (the L4/5 disc normal), z right, mm, origin the pivot centre; Fusion's default Y up.

1. Build it (Fusion running with its MCP server): `python tools/fy cad bench`. It opens a new document and fills it; nothing saves it.
2. Save that document once as **Freyja L45 Bench**, in any project folder.
3. Modify > Change Parameters lists the `l45_` parameters (comment `fy: ... [source]`): sizes (`l45_r_p`, `l45_seat_od`, `l45_plate_t`, ...) and every feature point as `l45_<name>_x`, `_y`, `_z`.
4. The browser shows one timeline group and sketch per feature group: pivot, plates, tendons, stops, facets, tabs, fixture. Each point is a construction point `l45 <name>` on three hidden planes, so editing a coordinate parameter moves it.
5. The L4 and L5 meshes sit in the base feature "bone meshes (bench frame)", already moved into the bench frame.
6. Model the solids here, or in a document that references this one. Snap to the `l45` points, and type parameter names into dimensions rather than numbers.
7. Do not edit an `l45_` parameter to change the design. The numbers come from `data/spine_bench/l45_layout.json`: change the layout, then rebuild in a fresh document.
8. The bone meshes are gitignored (`cad/spine_bench/mesh/`, BodyParts3D CC BY-SA 2.1 JP). `fy cad bench --dry-run` rewrites them from `cad/workbench/mesh/skeleton/` without Fusion. Regenerate that folder with `analysis/torso_skeleton_fit.py` if it is missing.
