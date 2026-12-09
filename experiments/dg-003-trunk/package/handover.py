"""dg-003-trunk approach B4: the CAD hand-over for the spine-module placement in Fusion.

Reads `data/candidates.json` and `data/tube_trade.json`, takes the named shortlist below and writes, under `data/handover/`:

    shortlist.json            the shortlist with every score, in the oracle frame and in workbench coordinates
    fusion_parameters.csv     user parameters for Fusion's Parameters dialog (Import): module centres as expressions of the workbench's `hjc_x` and `cjc_z`,
                              the sculpt-stance spine joints, the module size. Comments start "dg-003:", never "fy:", so the workbench add-in leaves them alone
    keepouts.csv              the keep-out primitives (shoulder channel, clavicle member, spine tube) as capsules, and the breast cap line
    sections.csv              skin and inner-shell (5 mm) outlines of the trunk every 20 mm, workbench coordinates
    sections_3d.dxf           the same outlines as 3D polylines (mm)
    shortlist.png             side and front views of each shortlisted arrangement inside the skin
  and with --mesh DIR, outside the repo: trunk_skin.obj and trunk_shell.obj, the skin and the 5 mm inner shell as meshes in workbench coordinates (mm).

Workbench coordinates (cad/workbench, memo 100: zero-pose world, origin on the floor under the LJC) = oracle + (hjc_x, 0, cjc_z). Everything fixed to the skin
keeps its oracle x when the HJC moves (adr-0047), so every x is written as `hjc_x + constant`.

    python experiments/dg-003-trunk/package/handover.py [--mesh DIR]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import trunkfit  # noqa: E402
from trunkfit import Trunk  # noqa: E402

OUT = HERE / "data" / "handover"
# id -> (file, exact name in that file, one-line description)
SHORTLIST = {
    "t3": ("candidates.json", "S1 thorax mid + thorax pair, axes y/y [g2_lumbar_tube]",
           "three in the thorax, lateral axes: one on the midline at mid chest, a pair side by side above it"),
    "m2p": ("candidates.json", "S2 midline thorax+thorax+pelvis, axes y/y/y [g2_lumbar_tube]",
            "midline stack, lateral axes: two in the thorax, one in the pelvis; both flanks of the thorax stay free"),
    "tp": ("candidates.json", "S1 pelvis mid + thorax pair, axes y/y [g3_full_tube]",
           "a thorax pair either side of the spine line and one on the pelvis midline: keeps a 56 mm tube free from the LJC to the CJC"),
    "t3t": ("tube_trade.json", "R 12: S1 thorax mid + thorax pair, axes x/z",
            "three in the thorax around a 24 mm tube on the spine line: a vertical pair behind, one fore-aft module low in front"),
    "p3": ("candidates.json", "S1 pelvis mid + pelvis pair, axes z/z [g2_lumbar_tube]",
           "three in the pelvis, vertical: one on the midline in front, a pair behind the hips; clear of the lumbosacral joint by 28 mm"),
}
REFERENCE = {"committed_pelvis": "committed pelvis (fy envelope reserve)", "committed_thorax": "committed thorax (fy envelope reserve)"}
STATION_STEP = 20.0
AXIS_WORD = {(0, 1, 0): "lateral (y)", (0, -1, 0): "lateral (y)", (1, 0, 0): "fore-aft (x)", (0, 0, 1): "vertical (z)"}
INK, MUTED, C_MODULE, C_KEEP, C_SPINE = "#191919", "#666666", "#257de0", "#f47230", "#00b894"


def load_shortlist() -> dict:
    docs = {f: json.loads((HERE / "data" / f).read_text(encoding="utf-8")) for f in ("candidates.json", "tube_trade.json")}
    byname = {c["name"]: c for c in docs["candidates.json"]["candidates"]}
    byname.update({r["name"]: r for r in docs["tube_trade.json"]["rows"]})
    out = {}
    for cid, (_, name, desc) in SHORTLIST.items():
        out[cid] = dict(byname[name], id=cid, description=desc)
    for cid, name in REFERENCE.items():
        out[cid] = dict(byname[name], id=cid, description="reference: the placement on main today")
    return out


def expr(base: str, off: float) -> str:
    return f"{base} {'+' if off >= 0 else '-'} {abs(off):.2f} mm"


ISB_AXIS_WORD = {"y": "z", "z": "y"}         # a z-up axis letter in the ISB workbench (x anterior, y up, z right)


def parameter_rows(T: Trunk, short: dict, isb: bool = False) -> list:
    """Rows for Fusion's parameter import. isb=False: the workbench as merged in PR 98 (x forward, y left, z up; heights from `cjc_z`, `hjc_z`).
    isb=True: the workbench after its switch to ISB axes (x forward, y up, z right; heights from `cjc_y`, `hjc_y`; lateral is z, with right positive),
    as the CAD workbench thread described it on 2026-12-09 before its pull request existed: a point (x, y, z) here becomes (x, z, -y) there."""
    if isb:
        out = []
        for n, u, e, v, c in parameter_rows(T, short, isb=False):
            if n.endswith("_z"):                                                 # a height: the name ends _y and the base parameter is *_y
                n, e = n[:-2] + "_y", e.replace("cjc_z", "cjc_y").replace("hjc_z", "hjc_y")
                c = c.replace("centre z", "centre y (up)")
            elif n.endswith("_y"):                                               # a lateral position: the name ends _z and the sign flips
                n, v = n[:-2] + "_z", 0.0 - v
                e, c = f"{v:.2f} mm", c.replace("centre y", "centre z (right positive)")
            for a, b in (("axis lateral (y)", "axis lateral (z)"), ("axis vertical (z)", "axis vertical (y)")):
                c = c.replace(a, b)
            out.append((n, u, e, v, c))
        return out
    rows = [("sp_dia", "mm", f"{2 * T.R:g} mm", 2 * T.R, "dg-003: spine module diameter (data/envelope/reservations.yaml)"),
            ("sp_len", "mm", f"{T.L:g} mm", T.L, "dg-003: spine module length"),
            ("sp_clear", "mm", f"{T.clearance:g} mm", T.clearance, "dg-003: clearance kept around a spine module")]
    hz = "hjc_z"
    hjc_z = T.cjc_z - float(T._tj["zero_pose"]["stack"]["cjc"][1])
    pred = T.stack_for(43.47)
    for k in ("ljc", "tjc", "cjc"):
        p = T.stack[k]
        up = p[2] + float(T._tj["zero_pose"]["stack"]["cjc"][1])                # height above the HJC
        note = f"dg-003: sculpt-stance {k.upper()} in the skin (adr-0040, data/envelope/trunk_joints.json); after adr-0047 about hjc_x {pred[k][0]:+.1f} mm"
        rows.append((f"ss_{k}_x", "mm", expr("hjc_x", p[0]), T.hjc_x + p[0], note))
        rows.append((f"ss_{k}_z", "mm", expr(hz, up), hjc_z + up, f"dg-003: sculpt-stance {k.upper()}, height"))
    for cid, c in short.items():
        if cid in REFERENCE:
            continue
        for i, m in enumerate(c["modules"], 1):
            cx, cy, cz = m["centre_mm"]
            ax = AXIS_WORD.get(tuple(int(round(v)) for v in m["axis"]), str(m["axis"]))
            base = f"dg-003: candidate {cid} module {i} ({m['body']}), axis {ax}"
            rows.append((f"sp_{cid}_m{i}_x", "mm", expr("hjc_x", cx), T.hjc_x + cx, base + ", centre x"))
            rows.append((f"sp_{cid}_m{i}_y", "mm", f"{cy:.2f} mm", cy, base + ", centre y"))
            rows.append((f"sp_{cid}_m{i}_z", "mm", expr("cjc_z", cz), T.cjc_z + cz, base + ", centre z"))
    return rows


def keepout_rows(T: Trunk) -> list:
    """Capsules: name, x1 (from hjc_x), y1, z1 (from cjc_z), x2, y2, z2, radius, note."""
    rows = []
    for s, side in ((1.0, "right"), (-1.0, "left")):
        m = np.array([1.0, s, 1.0])
        a, b, n = T.sjc * m, T.channel_end * m, T.node * m
        rows.append((f"shoulder_channel_{side}", *a, *b, T.R_B, "adr-0025 D8(a): the ball swept 60 mm medially along the member; keep modules 5 mm clear (ticket gate 3)"))
        rows.append((f"clavicle_member_{side}", *n, *a, T.r_member_off, "adr-0025 D6(b), c = 25 mm: the member capsule the skin allows (room.json, off state)"))
    for k1, k2 in (("ljc", "tjc"), ("tjc", "cjc")):
        rows.append((f"spine_tube_{k1}_{k2}", *T.stack[k1], *T.stack[k2], 28.0, "[design] 28 mm tube on the sculpt-stance joint line (adr-0040); the committed corridor's 56 mm diameter"))
    p = T.stack_for(43.47)
    rows.append(("spine_tube_ljc_tjc_after_adr0047", *p["ljc"], *p["tjc"], 28.0, "predicted with the HJC 13.47 mm back (adr-0047), until fy envelope trunk-joints is rerun"))
    return rows


def section_loops(T: Trunk) -> list:
    """(level name, z, loop index, (n, 2) xy) for the skin (sd = 0) and the inner shell (sd = 5) at every station."""
    from contourpy import contour_generator
    U = T.U
    cx, cy, cz = (U.centres(i) for i in range(3))
    sd = np.where(U.region, U.sd, -10.0)
    out = []
    lo = T.band["pelvis"][0]
    for z in np.arange(-10.0, lo, -STATION_STEP):
        k = (z - cz[0]) / U.h
        k0 = int(np.floor(k))
        w = k - k0
        sl = (1 - w) * sd[:, :, k0] + w * sd[:, :, k0 + 1]
        gen = contour_generator(x=cx, y=cy, z=sl.T)
        for name, lev in (("skin", 0.0), ("shell", trunkfit.SHELL_MM)):
            for j, line in enumerate(gen.lines(lev)):
                if len(line) >= 8:
                    out.append((name, float(z), j, np.asarray(line)))
    return out


def marching_tets(sd, o, h, level, step=2):
    """A triangle mesh of {sd = level} by marching tetrahedra on every `step`-th lattice point (inside is sd > level). Returns vertices (n, 3) and faces (m, 3), outward."""
    g = sd[::step, ::step, ::step].astype(np.float32) - level
    hs = h * step
    nx, ny, nz = g.shape
    idx = np.arange(nx * ny * nz).reshape(g.shape)
    corners = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
    cube = [idx[dx:nx - 1 + dx, dy:ny - 1 + dy, dz:nz - 1 + dz].ravel() for dx, dy, dz in corners]
    tets = [(0, 5, 1, 6), (0, 1, 2, 6), (0, 2, 3, 6), (0, 3, 7, 6), (0, 7, 4, 6), (0, 4, 5, 6)]
    flat = g.ravel()
    X, Y, Z = np.meshgrid(o[0] + h * (np.arange(nx) * step + 0.5), o[1] + h * (np.arange(ny) * step + 0.5), o[2] + h * (np.arange(nz) * step + 0.5), indexing="ij")
    P = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
    tris = []
    one = {1: (0, 1, 2, 3), 2: (1, 0, 3, 2), 4: (2, 0, 1, 3), 8: (3, 0, 2, 1)}                  # the lone vertex first, then the other three
    two = {3: (0, 1, 2, 3), 5: (0, 2, 3, 1), 9: (0, 3, 1, 2)}                                    # the pair on one side, then the other pair
    for t in tets:
        I = np.column_stack([cube[c] for c in t])
        V = flat[I]
        mask = (V > 0) @ np.array([1, 2, 4, 8])
        for mk in range(1, 15):
            sel = np.flatnonzero(mask == mk)
            if not len(sel):
                continue
            inv = mk not in one and mk not in two
            key = 15 - mk if inv else mk
            Is, Vs = I[sel], V[sel]

            def cut(a, b):
                va, vb = Vs[:, a], Vs[:, b]
                w = (va / (va - vb))[:, None]
                return P[Is[:, a]] * (1 - w) + P[Is[:, b]] * w
            if key in one:
                a, b, c, d = one[key]
                quads = [(cut(a, b), cut(a, c), cut(a, d))]
                inside_c = P[Is[:, a]] if not inv else (P[Is[:, b]] + P[Is[:, c]] + P[Is[:, d]]) / 3
                outside_c = (P[Is[:, b]] + P[Is[:, c]] + P[Is[:, d]]) / 3 if not inv else P[Is[:, a]]
            else:
                a, b, c, d = two[key]
                p1, p2, p3, p4 = cut(a, c), cut(a, d), cut(b, d), cut(b, c)
                quads = [(p1, p2, p3), (p1, p3, p4)]
                ab, cd = (P[Is[:, a]] + P[Is[:, b]]) / 2, (P[Is[:, c]] + P[Is[:, d]]) / 2
                inside_c, outside_c = (ab, cd) if not inv else (cd, ab)
            for q1, q2, q3 in quads:
                n = np.cross(q2 - q1, q3 - q1)
                flip = np.einsum("ij,ij->i", n, outside_c - inside_c) < 0
                q2f = np.where(flip[:, None], q3, q2)
                q3f = np.where(flip[:, None], q2, q3)
                tris.append(np.stack([q1, q2f, q3f], axis=1))
    Tm = np.concatenate(tris)
    Vu, inv_idx = np.unique(np.round(Tm.reshape(-1, 3), 3), axis=0, return_inverse=True)
    F = inv_idx.reshape(-1, 3)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return Vu, F


def write_obj(path: Path, V, F, comment: str):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# {comment}\n")
        for v in V:
            f.write(f"v {v[0]:.2f} {v[1]:.2f} {v[2]:.2f}\n")
        for t in F + 1:
            f.write(f"f {t[0]} {t[1]} {t[2]}\n")


def write_csv(path: Path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def write_dxf(path: Path, loops, T: Trunk, isb: bool = False):
    """ASCII DXF (R12): one closed 3D polyline per outline, layers SKIN and SHELL, workbench mm (isb: x forward, y up, z right)."""
    L = ["0", "SECTION", "2", "ENTITIES"]
    for name, z, _, xy in loops:
        L += ["0", "POLYLINE", "8", name.upper(), "66", "1", "70", "9"]
        for x, y in xy:
            wx, wy, wz = (x + T.hjc_x, z + T.cjc_z, -y) if isb else (x + T.hjc_x, y, z + T.cjc_z)
            L += ["0", "VERTEX", "8", name.upper(), "10", f"{wx:.2f}", "20", f"{wy:.2f}", "30", f"{wz:.2f}", "70", "32"]
        L += ["0", "SEQEND"]
    L += ["0", "ENDSEC", "0", "EOF"]
    path.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")


def figure(path: Path, T: Trunk, short: dict):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Rectangle
    U = T.U
    cx, cy, cz = (U.centres(i) for i in range(3))
    sd = np.where(U.region, U.sd, -10.0)
    jmid = int(np.argmin(np.abs(cy)))
    ids = [c for c in short if c not in REFERENCE] + list(REFERENCE)
    fig, axs = plt.subplots(2, len(ids), figsize=(2.9 * len(ids), 9.6), dpi=110)
    for col, cid in enumerate(ids):
        c = short[cid]
        for row, (ax, plane) in enumerate(zip(axs[:, col], ("side", "front"))):
            if plane == "side":
                ax.contour(cx, cz, sd[:, jmid, :].T, levels=[0.0], colors=[MUTED], linewidths=1.0)
                ax.contour(cx, cz, sd[:, jmid, :].T, levels=[5.0], colors=[MUTED], linewidths=0.5, linestyles="dotted")
                st = np.array([T.stack[k] for k in ("ljc", "tjc", "cjc")])
                ax.plot(st[:, 0], st[:, 2], color=C_SPINE, lw=2, marker="o", ms=4)
                ax.add_patch(Circle((T.sjc[0], T.sjc[2]), T.R_B, fill=False, ec=C_KEEP, lw=1.5))
            else:
                xs = float(np.mean([m["centre_mm"][0] for m in c["modules"]]))
                i0 = int(np.argmin(np.abs(cx - xs)))
                ax.contour(cy, cz, sd[i0, :, :].T, levels=[0.0], colors=[MUTED], linewidths=1.0)
                ax.contour(cy, cz, sd[i0, :, :].T, levels=[5.0], colors=[MUTED], linewidths=0.5, linestyles="dotted")
                ax.plot([0, 0], [T.stack["ljc"][2], T.stack["cjc"][2]], color=C_SPINE, lw=2)
                for s in (1.0, -1.0):
                    ax.plot([T.sjc[1] * s, T.channel_end[1] * s], [T.sjc[2], T.channel_end[2]], color=C_KEEP, lw=1.5)
                    ax.add_patch(Circle((T.sjc[1] * s, T.sjc[2]), T.R_B, fill=False, ec=C_KEEP, lw=1.5))
            for m in c["modules"]:
                a = np.abs(np.asarray(m["axis"], float))
                x0, y0, z0 = m["centre_mm"]
                h, v = (x0, 0) if plane == "side" else (y0, 1)
                along = int(np.argmax(a))
                if along == (0 if plane == "side" else 1):          # the axis lies in the view, horizontal
                    ax.add_patch(Rectangle((h - T.L / 2, z0 - T.R), T.L, 2 * T.R, fc=C_MODULE, ec="white", lw=1, alpha=0.85))
                elif along == 2:                                    # vertical axis
                    ax.add_patch(Rectangle((h - T.R, z0 - T.L / 2), 2 * T.R, T.L, fc=C_MODULE, ec="white", lw=1, alpha=0.85))
                else:                                               # the axis points at the viewer
                    ax.add_patch(Circle((h, z0), T.R, fc=C_MODULE, ec="white", lw=1, alpha=0.85))
            ax.set_aspect("equal")
            ax.set_ylim(T.band["pelvis"][0] - 5, 15)
            ax.set_xlim((-135, 165) if plane == "side" else (-215, 215))
            ax.tick_params(labelsize=7, colors=MUTED, length=2)
            for sp in ax.spines.values():
                sp.set_color("#d0d0d0")
            for zb in (T.band["thorax"][0], T.band["abdomen"][0]):
                ax.axhline(zb, color="#d0d0d0", lw=0.6)
            if row == 0:
                ax.set_title(f"{cid}\nskin margin {c['s1_skin_margin_mm']:.1f} mm", fontsize=9, color=INK)
            if col == 0:
                ax.set_ylabel(("side view, midline section" if plane == "side" else "front view, section at the modules") + "\nz below the CJC plane, mm", fontsize=8, color=INK)
            ax.set_xlabel("x from the hip line, mm (front is right)" if plane == "side" else "y, mm", fontsize=7, color=MUTED)
    a0 = axs[0, 0]
    a0.annotate("spine joint line\n(LJC, TJC, CJC)", (T.stack["tjc"][0], T.stack["tjc"][2] + 60), (60, -300), fontsize=7, color=INK, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.6})
    a0.annotate("shoulder ball", (T.sjc[0], T.sjc[2]), (-125, -20), fontsize=7, color=INK, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.6})
    m0 = short[ids[0]]["modules"][0]["centre_mm"]
    a0.annotate("spine module", (m0[0], m0[2]), (60, -180), fontsize=7, color=INK, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.6})
    a0.text(30, -545, "solid: skin\ndotted: 5 mm shell\ngrey lines: body planes", fontsize=6.5, color=MUTED)
    fig.suptitle("dg-003-trunk: the shortlisted spine-module arrangements and the two on main, in the skin (oracle frame)", fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(path)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mesh", default=None, help="a directory outside the repo for trunk_skin.obj and trunk_shell.obj")
    a = ap.parse_args(argv)
    T = Trunk()
    OUT.mkdir(parents=True, exist_ok=True)
    short = load_shortlist()
    trunkfit.dump(OUT / "shortlist.json", {"generated_by": "experiments/dg-003-trunk/package/handover.py", "hjc_x_mm": T.hjc_x, "cjc_z_mm": T.cjc_z,
                                           "frame": "centre_mm: oracle (x from the mesh hip line, z from the zero-pose CJC plane); workbench_mm = oracle + (hjc_x, 0, cjc_z)",
                                           "shortlist": short})
    write_csv(OUT / "fusion_parameters.csv", ("Name", "Unit", "Expression", "Value", "Comments", "Favorite"),
              [(n, u, e, f"{v:.3f}", c, "false") for n, u, e, v, c in parameter_rows(T, short)])
    write_csv(OUT / "keepouts.csv", ("name", "x1_from_hjc_x_mm", "y1_mm", "z1_from_cjc_z_mm", "x2_from_hjc_x_mm", "y2_mm", "z2_from_cjc_z_mm", "radius_mm", "note"),
              [(r[0], *(f"{float(v):.2f}" for v in r[1:8]), r[8]) for r in keepout_rows(T)])
    cz = np.arange(-10.0, T.band["thorax"][0], -STATION_STEP)
    write_csv(OUT / "breast_cap.csv", ("z_from_cjc_z_mm", "midline_front_skin_x_from_hjc_x_mm", "cap_x_from_hjc_x_mm"),
              [(f"{z:.1f}", f"{float(T.cap_x(z)):.2f}", f"{float(T.cap_x(z)) - trunkfit.SHELL_MM:.2f}") for z in cz])
    loops = section_loops(T)
    rows = []
    for name, z, j, xy in loops:
        for i, (x, y) in enumerate(xy):
            rows.append((name, f"{z:.1f}", j, i, f"{x:.2f}", f"{y:.2f}", f"{x + T.hjc_x:.2f}", f"{y:.2f}", f"{z + T.cjc_z:.2f}"))
    write_csv(OUT / "sections.csv", ("surface", "z_from_cjc_z_mm", "loop", "point", "x_from_hjc_x_mm", "y_mm", "workbench_x_mm", "workbench_y_mm", "workbench_z_mm"), rows)
    write_dxf(OUT / "sections_3d.dxf", loops, T)
    # the same two imports for the workbench on ISB axes (see parameter_rows)
    write_csv(OUT / "fusion_parameters_isb.csv", ("Name", "Unit", "Expression", "Value", "Comments", "Favorite"),
              [(n, u, e, f"{v:.3f}", c, "false") for n, u, e, v, c in parameter_rows(T, short, isb=True)])
    write_dxf(OUT / "sections_3d_isb.dxf", loops, T, isb=True)
    figure(OUT / "shortlist.png", T, short)
    print(f"shortlist {len(short)}, parameters {len(parameter_rows(T, short))}, outlines {len(loops)}, section points {len(rows)}")
    if a.mesh:
        d = Path(a.mesh)
        d.mkdir(parents=True, exist_ok=True)
        sd = np.where(T.U.region, T.U.sd, -10.0)
        wb = np.array([T.hjc_x, 0.0, T.cjc_z])
        for name, lev in (("trunk_skin", 0.0), ("trunk_shell", trunkfit.SHELL_MM)):
            V, F = marching_tets(sd, T.U.o, T.U.h, lev)
            write_obj(d / f"{name}.obj", V + wb, F, f"dg-003-trunk {name}: sd = {lev:g} mm of the union trunk field, workbench coordinates, mm (x = oracle x + hjc_x {T.hjc_x:.3f})")
            W = V + wb
            write_obj(d / f"{name}_isb.obj", np.column_stack([W[:, 0], W[:, 2], -W[:, 1]]), F,
                      f"dg-003-trunk {name}: the same surface for the workbench on ISB axes (x forward, y up, z right), mm")
            print(f"{name}: {len(V)} vertices, {len(F)} triangles")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
