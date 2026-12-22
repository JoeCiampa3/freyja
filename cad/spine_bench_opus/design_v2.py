"""Version 2 of Opus's L4/5 bench rig, after Joe's review of version 1 (2026-12-22): the same kernel-neutral plan format, written to plan_v2.json.

What changed: side stop straps level with the pivot; two forward stop straps; one flat 10 mm aluminium frame plate a vertebra that carries every cable end
and strap; bolts at 1.5 diameters or more from an edge; each printed vertebra one extruded shape with its canal filled; a four-arm lever.
Outer plates lie parallel to the pivot plates, as on Joe's bench. Pivot, tendon mouths and tube directions are the layout's.

    python cad/spine_bench_opus/design_v2.py
"""
import json
import math

import design as V1
from design import (ALU, ALU2, BLADE as _B1, BORE, BRONZE, CUP_AX, CUP_BOT, DR, FACET_X, FACET_Z, FRONT, GAP, HERE, L, LAYOUT, M_ALU, M_PET, M_PETG,  # noqa: F401
                    M_ST, M_UH, PARTS, PET, PETG4, PETG5, PL_R, PL_X, PL_Z, PLT, PV, R_P, RIM_DROP, ROPE, S4L, S5U, SAG, SEAT_OD, SPIN_DROP, ST, STEEL, T_PL, TEN,
                    TN, UH, Y, Part, add, ball, cyl, cyl_at, dist, dot, frame, half, plan, prism, screw, strap, unit)

PARTS.clear()

# ------------------------------------------------------------------------------------------------------------------------- choices made here
FR_T = 10.0                                                        # frame plate thickness
T0, T1 = 17.25, 17.25 + FR_T                                       # L4's frame plate, underside and top: Joe's parallel outer plates (tube 8.00 mm)
B0, B1 = -26.45, -26.45 - FR_T                                     # L5's, top and underside (tube 8.70 mm)
PIV = [(x, z) for x in (-9.5, 9.5) for z in (-15.0, 15.0)]         # M3 through bolts: pivot plate, print, tapped frame plate
TOW = [(x, z) for x in (-13.0, 13.0) for z in (-8.0, 8.0)]         # M5, lever tower to L4's frame plate
RIS = [(x, z) for x in (-13.0, 9.0) for z in (-8.0, 8.0)]          # M5, riser to L5's frame plate: clear of the front cable terminals
CLAD4, CLAD5 = [(-26.0, -15.0), (-26.0, 15.0)], [(-21.0, -17.0), (-21.0, 17.0)]      # M3 into threaded inserts in the print
SIDE_Z = 46.0                                                      # side strap, sideways from the pivot; it is level with the pivot fore and aft
FWD_X, FWD_Z = -64.0, 15.0                                         # forward straps
FIN, SLOT, POST = 2.0, 4.0, 15.0                                   # L4 stop fin half thickness; L5 back block: slot and block half widths
PAD_AP = 98.2 / (2 * FIN)                                          # the spinous pad keeps its area
Y_L4PAD, Y_L5PAD = V1.Y_L4PAD, V1.Y_L5PAD
XS = ST["spinous"]["centre"][0]
SETBACK = 5.2479                                                   # both front mouths at the layout's larger setback
BASE_Y, DECK_Y = -85.0, 112.0
R = ST["ranges_deg"]
mir = lambda pts: [*pts, *[(x, -z) for x, z in pts][::-1]]         # a half outline (z > 0, front to back) to a whole one    # noqa: E731
rr = lambda r: [*r, *r[::-1]]                                      # noqa: E731


def turned(p, fwd, side):
    """L4's point p after side bend, then forward bend."""
    a, b = -math.radians(fwd), math.radians(side)
    x, y, z = p[0], p[1] * math.cos(b) - p[2] * math.sin(b), p[1] * math.sin(b) + p[2] * math.cos(b)
    return [x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z]


PATH = {}
for t in TN:
    q = TEN["paths"][t]
    m4, m5, d4, d5 = q["l4_mouth"], q["l5_mouth"], q["l4_tube_dir"], q["l5_tube_dir"]
    at = lambda p, d, y: add(p, d, (y - p[1]) / d[1])                                                      # noqa: E731
    if t.startswith("front"):
        m4, m5 = at(m4, d4, SETBACK), at(m5, d5, -SETBACK)
    PATH[t] = {"m4": m4, "o4": at(m4, d4, T1), "m5": m5, "o5": at(m5, d5, B1)}

# ------------------------------------------------------------------------------------------------------------------------- pivot
for nm, seat, moves in (("dome plate", S4L, True), ("cup plate", S5U, False)):
    p = Part(nm, "pivot", M_ALU, moves, ALU, seat.outline()).add(seat.tab())
    if moves:
        p.add(ball([0, 0, 0], R_P)).cut(half([0, 9.25, 0], Y), half([0, -PV["bore_edge_below_centre"], 0], [0, -1, 0]))
    else:
        rim = add([0, 0, 0], CUP_AX, -math.sqrt(R_P ** 2 - PV["r_rim"] ** 2) - RIM_DROP)
        p.add(cyl([0, -CUP_BOT - 1, 0], [0, 2, 0], SEAT_OD / 2)).cut(half(rim, CUP_AX), cyl([0, -CUP_BOT, 0], [0, 6, 0], R_P))
    p.cut(seat.hole(0, 0, BORE / 2, -30, 30))
    for x, z in PIV:
        p.cut(seat.hole(x, z, 1.7, -T_PL - 1, 1), seat.hole(x, z, 3.0, -3.2, 1))
Part("cup", "pivot", M_PET, False, PET, cyl([0, -CUP_BOT, 0], [0, 6, 0], R_P)).cut(half(V1.mouth, CUP_AX), ball([0, 0, 0], R_P + DR), cyl([0, -20, 0], [0, 6, 0], BORE / 2))
Part("centre tube L4", "pivot", M_ALU, True, ALU2, cyl([0, 9.25, 0], [0, T0, 0], 8.0)).cut(cyl([0, 0, 0], [0, 30, 0], 6.5))
Part("centre tube L5", "pivot", M_ALU, False, ALU2, cyl([0, B0, 0], [0, -CUP_BOT - T_PL, 0], 8.0)).cut(cyl([0, -40, 0], [0, 0, 0], 6.5))

# ------------------------------------------------------------------------------------------------------------------------- frame plates: flat, one outline each
hole = lambda x, z, r, y0, y1: cyl([x, y0, z], [x, y1, z], r)                                              # noqa: E731


def frame_plate(name, moves, front, y0, y1, bolts, clad, end):
    out = [(front, 17.5), (18, 17.5), (15, 25), (11.5, 31), (11.5, SIDE_Z + 8.5), (-11.5, SIDE_Z + 8.5), (-11.5, 31), (-19, 23.5), (-74.5, 23.5)]
    p = Part(name, "frame", M_ALU, moves, ALU2, plan(mir(out), y0, y1, rr([7, 5, 4, 5, 8, 8, 6, 5, 8]))).cut(hole(0, 0, BORE / 2, -60, 60))
    for t in TN:
        a, b = PATH[t]["m4" if moves else "m5"], PATH[t][end]
        d = unit(add(b, a, -1))
        p.cut(cyl_at(b, d, 3.05, -40, 5), cyl_at(b, d, 3.95, -5.0, 5), cyl_at(b, d, 6.15, -1.0, 14))
    lo, hi = min(y0, y1), max(y0, y1)
    p.cut(*[hole(x, z, 2.1, lo - 1, hi + 1) for x, z in bolts])
    p.cut(*[hole(x, z, 1.25, *((T0 - 1, T0 + 7.5) if moves else (B0 - 7.5, B0 + 1))) for x, z in PIV])
    p.cut(*[hole(x, z, 1.7, lo - 1, hi + 1) for x, z in clad])
    if not moves:                                                  # heads sunk: the riser's flange passes under them
        p.cut(*[hole(x, z, 3.1, y0 - 1, y0 + 3.2) for x, z in clad])
    return p


fr4 = frame_plate("L4 frame plate", True, 36.5, T0, T1, TOW, CLAD4, "o4")
fr5 = frame_plate("L5 frame plate", False, 33.5, B1, B0, RIS, CLAD5, "o5")

# ------------------------------------------------------------------------------------------------------------------------- back stop: a fin under L4 and a slotted block on L5
Y_FIN = Y_L4PAD + 2.0
FB, FF = XS - PAD_AP / 2, XS + PAD_AP / 2
FIN_M4 = [(-33.0, 0.0), (-64.2, 0.0)]
FINP = [(-27, T0), (-70.2, T0), (-70.2, 7.25), (-59.5, 7.25), (FB, 3.0), (FB, Y_FIN), (FF, Y_FIN), (FF, 4.5), (-27, 7.25)]
fin = Part("L4 stop fin", "stops", M_ALU, True, ALU, prism(SAG, FINP, -FIN, FIN, [0, 0, 3, 4, 4, 0, 0, 3, 1]))
for x0, x1 in ((-39, -27), (-70.2, -58.2)):
    fin.add(plan([(x1, 6.5), (x1, -6.5), (x0, -6.5), (x0, 6.5)], 7.25, T0, 1.5))
fin.cut(*[hole(x, z, 1.65, 7, T0 + 1) for x, z in FIN_M4])
fr4.cut(*[hole(x, z, 2.2, T0 - 1, T1 + 1) for x, z in FIN_M4])

BK_X0, BK_X1 = -56.5, -27.0
BLK_M5, BLK_M3 = [(-34.6, 7.5), (-34.6, -7.5)], [(-51.5, 0.0)]
Y_FLOOR = Y_L5PAD - 3.0                                            # a 2 mm pad on a 1 mm shim
block = Part("L5 back block", "stops", M_ALU, False, ALU, plan([(BK_X1, POST), (BK_X0, POST), (BK_X0, -POST), (BK_X1, -POST)], B0, -4.25, [2, 5, 5, 2]))
block.cut(prism(SAG, [(-80, Y_FLOOR), (-20, Y_FLOOR), (-20, 5), (-80, 5)], -SLOT, SLOT))
for t in ("back_L", "back_R"):
    p, d = PATH[t]["m5"], unit(add(PATH[t]["o5"], PATH[t]["m5"], -1))
    block.cut(cyl_at(p, d, 3.05, -5, 40), cyl_at(p, d, 3.95, -5, 5), cyl_at(p, d, 6.15, -14, 1.0))
block.cut(*[hole(x, z, 2.1, B0 - 1, Y_FLOOR - 0.1) for x, z in BLK_M5], *[hole(x, z, 1.25, B0 - 1, B0 + 4.4) for x, z in BLK_M3])
fr5.cut(*[hole(x, z, 2.7, B1 - 1, B0 + 1) for x, z in BLK_M5], *[hole(x, z, 4.65, B1 - 1, B1 + 5.0) for x, z in BLK_M5],
        *[hole(x, z, 1.7, B1 - 1, B0 + 1) for x, z in BLK_M3], *[hole(x, z, 3.1, B1 - 1, B1 + 3.2) for x, z in BLK_M3])
rect = lambda b: [(FF, -b), (FF, b), (FB, b), (FB, -b)]                                                    # noqa: E731
Part("spinous pad L4", "stops", M_UH, True, UH, plan(rect(FIN), Y_L4PAD, Y_L4PAD + 2))
BA = math.radians(R["back"])
lay = lambda x, y: [x * math.cos(BA) - y * math.sin(BA), x * math.sin(BA) + y * math.cos(BA), 0.0]         # noqa: E731
Part("spinous pad L5", "stops", M_UH, False, UH, plan(rect(3.4), Y_L5PAD - 2, Y_L5PAD + 2)).cut(half(lay(XS, Y_L4PAD), lay(0, 1)))
Part("spinous shim L5", "stops", M_ALU, False, ALU2, plan(rect(3.4), Y_FLOOR, Y_FLOOR + 1))

# ------------------------------------------------------------------------------------------------------------------------- printed vertebrae: one outline each, canal filled
BODY4 = [(35.5, 16.5), (21, 18), (17.5, 25), (9.5, 28), (9.5, 38.8), (-9.5, 38.8), (-9.5, 28), (-17, 25), (-23, 23.6), (-45.5, 23.6), (-47, 17), (-57.5, 17), (-59.5, 9.8), (-73.8, 9.8)]
v4 = Part("L4 vertebra", "vertebrae", M_PETG, True, PETG4, plan(mir(BODY4), 4.25, T0, rr([7, 5, 4, 4, 8, 8, 4, 4, 3, 5, 3, 5, 3, 5])))
v4.add(prism(SAG, [(-59.6, 10), (-59.6, 1), (-66, -5), (-73.8, -3), (-73.8, 10)], -4.5, 4.5, [0, 3, 4, 3, 0]))          # the spinous process
v4.cut(prism(SAG, [(20, 0), (50, 0), (50, 22), (31.5 + 12, SETBACK + 11), (32.6, SETBACK), (20, SETBACK)], -60, 60))
for s in (1, -1):
    z0, z1 = sorted((s * 17.5, s * 23.6))
    v4.add(prism(SAG, [(-24.5, 10), (-24.5, -3), (-28, -7), (-42, -7), (-45.5, -3), (-45.5, 10)], z0, z1, [0, 3, 3, 3, 3, 0]))
v4.cut(prism(SAG, [(-26.9, T0 + 1), (-59.65, T0 + 1), (-59.65, 0), (-26.9, 0)], -FIN - 0.15, FIN + 0.15), plan([(-26.85, 6.65), (-26.85, -6.65), (-39.15, -6.65), (-39.15, 6.65)], 7.1, 30, 1.5), plan([(-58.05, 6.65), (-58.05, -6.65), (-70.35, -6.65), (-70.35, 6.65)], 7.1, 30, 1.5),
       prism(SAG, [(-41.5, 0), (-60, 0), (-60, 5.25), (-41.5, 5.25)], -4.5, 4.5))

BODY5 = [(34.0, 16.5), (21, 18), (17.5, 25.2), (9.5, 28), (9.5, 39.6), (-9.5, 39.6), (-9.5, 28), (-15, 25.2), (-20, 24.0)]
ARCH5 = [(-10, 24), (-19, 27.5), (-25, 36), (-45, 36), (-47, 19), (-55, 19), (-60.5, 11.5), (-61.5, 7), (-73.8, 7)]
v5 = Part("L5 vertebra", "vertebrae", M_PETG, False, PETG5, plan(mir(BODY5), B0, -4.25, rr([7, 5, 4, 4, 8, 8, 4, 4, 3])))
v5.cut(prism(SAG, [(20, 0), (50, 0), (50, -22), (32.0 + 12, -SETBACK - 11), (32.0, -SETBACK), (20, -SETBACK)], -60, 60))
v5.add(plan(mir(ARCH5), B0, -12.0, rr([0, 6, 7, 6, 3, 3, 2, 3, 4])))
for s in (1, -1):
    z0, z1 = sorted((s * 26.6, s * 36.0))
    v5.add(prism(SAG, [(-25, -20), (-25, 5), (-29, 10), (-41, 10), (-45, 5), (-45, -20)], z0, z1, [0, 4, 4, 4, 4, 0]))
e = 0.15                                                           # the arch wraps the aluminium block, one piece round it
v5.cut(plan([(BK_X1 + e, POST + e), (BK_X0 - e, POST + e), (BK_X0 - e, -POST - e), (BK_X1 + e, -POST - e)], -60, 5, [2, 5, 5, 2]),
       prism(SAG, [(-65, -12), (-76, -20), (-76, 0), (-65, 0)], -20, 20))

for part, seat, tag, end, lo, hi, clad in ((v4, S4L, "m4", "o4", 9.25, 25, CLAD4), (v5, S5U, "m5", "o5", -40, -17.7468, CLAD5)):
    part.cut(seat.outline(V1.FIT, -T_PL, 40), seat.tab(0.3, -T_PL, 40), cyl([0, lo - 1, 0], [0, hi + 1, 0], 8.15))
    part.cut(*[hole(x, z, 1.7, min(lo, hi) - 9, max(lo, hi) + 9) for x, z in PIV])
    part.cut(*[hole(x, z, 2.0, *((T0 - 6.5, T0 + 1) if part is v4 else (B0 - 1, B0 + 6.5))) for x, z in clad])
    for t in TN:
        if part is v5 and t.startswith("back"):
            continue
        p, d = PATH[t][tag], unit(add(PATH[t][end], PATH[t][tag], -1))
        part.cut(cyl_at(p, d, 3.05, -5, 60), cyl_at(p, d, 3.95, -5, 5.0), cyl_at(p, d, 6.15, -14, 1.0))

# ------------------------------------------------------------------------------------------------------------------------- straps
FWD = {s: ([FWD_X, T1, k * FWD_Z], [FWD_X, B1, k * FWD_Z]) for s, k in (("left", -1), ("right", 1))}
SID = {s: ([0.0, T1, k * SIDE_Z], [0.0, B1, k * SIDE_Z]) for s, k in (("left", -1), ("right", 1))}
STRAPS = {}
for s in ("left", "right"):
    u, lo = FWD[s]
    STRAPS[f"forward strap {s}"] = {"upper": u, "lower": lo, "taut": dist(turned(u, R["forward"], 0), lo)}
    u, lo = SID[s]
    STRAPS[f"side strap {s}"] = {"upper": u, "lower": lo, "taut": max(dist(turned(u, 0, k * R["side"]), lo) for k in (-1, 1))}
for nm, k in STRAPS.items():
    fwd = nm.startswith("forward")
    strap(nm, k["upper"], k["lower"], k["taut"] - dist(k["upper"], k["lower"]), 13.2 if fwd else 10.6, 2.0 if fwd else 1.5, 2.0 if fwd else 1.5, fr4, fr5, False)

# ------------------------------------------------------------------------------------------------------------------------- facet anti-twist pads
sq = lambda a, y0, y1: [(FACET_X - a, y0), (FACET_X + a, y0), (FACET_X + a, y1), (FACET_X - a, y1)]         # noqa: E731
for s, tag in ((1, "right"), (-1, "left")):
    span = lambda a, b: sorted((s * a, s * b))                                                             # noqa: E731
    Part(f"facet pad {tag} L4", "stops", M_PET, True, PET, prism(SAG, sq(7, -5.4, 6), *span(23.0, 26.0), 1)).keep(
        cyl([FACET_X - 20, 0, 0], [FACET_X + 20, 0, 0], FACET_Z)).cut(cyl([FACET_X, 0, s * 20], [FACET_X, 0, s * 24.2], 1.25))
    v4.cut(prism(SAG, sq(7.1, -9, 6.1), *span(23.0, 40.0), 0), cyl([FACET_X, 0, s * 12], [FACET_X, 0, s * 30], 1.7), cyl([FACET_X, 0, s * 12], [FACET_X, 0, s * 19.7], 3.1))
    zf = FACET_Z + GAP
    Part(f"facet face {tag} L5", "stops", M_ALU, False, ALU, prism(SAG, sq(7, -6, 8.5), *span(zf, zf + 2), 1)).cut(
        cyl([FACET_X, 0, s * (zf + 0.6)], [FACET_X, 0, s * 40], 1.25))
    v5.cut(prism(SAG, sq(7.1, -6.1, 8.6), *span(20, zf + 2), 1), cyl([FACET_X, 0, s * 26], [FACET_X, 0, s * 40], 1.7), cyl([FACET_X, 0, s * 33], [FACET_X, 0, s * 45], 3.1))
    screw(f"M3 facet {tag} L4", "screws", True, [FACET_X, 0, s * 19.7], [0, 0, s], 3, 4.3)
    screw(f"M3 facet {tag} L5", "screws", False, [FACET_X, 0, s * 33.0], [0, 0, -s], 3, 7.0)

# ------------------------------------------------------------------------------------------------------------------------- bushes, liners, tendons
for t in TN:
    P = PATH[t]
    for a, b, moves, lab in (("m4", "o4", True, "L4"), ("m5", "o5", False, "L5")):
        d, n = unit(add(P[b], P[a], -1)), dist(P[a], P[b])
        Part(f"liner {t} {lab}", "tendons", "PTFE", moves, UH, cyl_at(P[a], d, 3.0, 0, n)).cut(cyl_at(P[a], d, 2.25, -1, n + 1)).d["bought"] = True
        for m, k, w in ((P[a], d, "mouth"), (P[b], unit(add([0, 0, 0], d, -1)), "outer")):
            q = Part(f"bush {t} {lab} {w}", "tendons", "bronze", moves, BRONZE, cyl_at(m, k, 6.0, 0, 1)).add(cyl_at(m, k, 3.95, 0.5, 5)).cut(cyl_at(m, k, 3.0, -1, 6))
            q.d["bought"] = True
            if t.startswith("back") and lab == "L5" and w == "mouth":                                      # flats filed on the flanges, flush with the slot
                side = 1 if m[2] > 0 else -1
                q.cut(prism(frame([0, 0, side * SLOT], [1, 0, 0], [0, 0, -side]), [(-90, -90), (90, -90), (90, 90), (-90, 90)], 0, 30))
    up4, dn5 = unit(add(P["o4"], P["m4"], -1)), unit(add(P["o5"], P["m5"], -1))
    top, bot = P["o4"], P["o5"]
    Part(f"rope {t} L4", "tendons", M_ST, True, ROPE, cyl_at(P["m4"], up4, 2.0, 0, dist(P["m4"], top) + 4)).d["bought"] = True
    Part(f"rope {t} L5", "tendons", M_ST, False, ROPE, cyl_at(P["m5"], dn5, 2.0, 0, dist(P["m5"], bot) + 3.5)).d["bought"] = True
    Part(f"rope {t} gap", "tendons", M_ST, False, ROPE, cyl(P["m5"], P["m4"], 2.0)).d.update(bought=True, bridge=[P["m5"], P["m4"]])
    Part(f"terminal {t}", "tendons", M_ST, False, STEEL, cyl_at(bot, dn5, 5.8, 0, 1.5)).add(cyl_at(bot, dn5, 4.0, 1.0, 15)).d["bought"] = True
    Part(f"adjuster sleeve {t}", "fixture", M_ALU, True, ALU, cyl_at(top, up4, 6.0, 0, 44)).cut(cyl_at(top, up4, 4.4, -1, 45))
    Part(f"adjuster {t}", "tendons", M_ST, True, STEEL, cyl_at(top, up4, 3.7, 4, 40)).add(
        cyl_at(top, up4, 2.95, 38, 58), cyl_at(top, up4, 5.9, 44, 45.5), cyl_at(top, up4, 5.4, 45.4, 50.5)).d["bought"] = True

# ------------------------------------------------------------------------------------------------------------------------- fixture
box = lambda x0, x1, y0, y1, z0, z1, r=0: prism(SAG, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, r)   # noqa: E731
FT = T1 + 7.0                                                      # top of the tower's lower flange
tower = Part("lever tower", "fixture", M_ALU, True, ALU, prism(SAG, [
    (-20.5, T1), (20.5, T1), (20.5, FT), (7.4, FT), (7.4, DECK_Y - 12), (24, DECK_Y - 12), (24, DECK_Y), (-24, DECK_Y), (-24, DECK_Y - 12), (-7.4, DECK_Y - 12), (-7.4, FT), (-20.5, FT)],
    -24, 24, [0, 0, 0, 3, 5, 0, 0, 0, 0, 5, 3, 0]))
tower.cut(box(-40, 40, T1 - 1, FT + 2, 19, 30), box(-40, 40, T1 - 1, FT + 2, -30, -19), box(-40, 40, FT + 0.01, DECK_Y - 12, 11.5, 30, 0), box(-40, 40, FT + 0.01, DECK_Y - 12, -30, -11.5, 0),
          cyl([0, T1 - 1, 0], [0, DECK_Y + 1, 0], 4.7), cyl([0, T1 - 1, 0], [0, T1 + 3, 0], 9.0))
tower.cut(*[hole(x, z, 2.7, T1 - 1, FT + 1) for x, z in TOW], *[hole(x, z, 4.6, FT, FT + 8) for x, z in TOW])
LEV = [(a, b) for a in (-16, 16) for b in (-16, 16)]
tower.cut(*[hole(x, z, 2.1, DECK_Y - 11, DECK_Y + 1) for x, z in LEV])

# the lever: a cross-shaped hub plate with four bought 20 x 40 extrusions, after Joe's own rig
HB, HR = 80.0, 20.0
hubp = [(HB, HR), (HR + 4, HR), (HR + 4, HR + 4), (HR, HR + 4), (HR, HB), (-HR, HB), (-HR, HR + 4), (-HR - 4, HR + 4), (-HR - 4, HR), (-HB, HR)]
hub = Part("lever hub", "fixture", M_ALU, True, ALU2, plan(mir(hubp), DECK_Y, DECK_Y + 12, rr([5, 0, 0, 0, 5, 5, 0, 0, 0, 5])))
hub.cut(hole(0, 0, 16.5, DECK_Y - 1, DECK_Y + 13), *[hole(x, z, 2.7, DECK_Y - 1, DECK_Y + 13) for x, z in LEV])
LX, YA = L["fixture"]["lever_arm"], DECK_Y + 12
for nm, (ux, uz) in (("front", (1, 0)), ("back", (-1, 0)), ("right", (0, 1)), ("left", (0, -1))):
    pr = lambda r0, r1, w, y0, y1: plan([(ux * r0 + uz * w, uz * r0 + ux * w), (ux * r1 + uz * w, uz * r1 + ux * w), (ux * r1 - uz * w, uz * r1 - ux * w), (ux * r0 - uz * w, uz * r0 - ux * w)], y0, y1)   # noqa: E731,E501
    arm = Part(f"lever arm {nm}", "fixture", "6063 extrusion 20 x 40", True, ALU, pr(36, LX + 15, 10, YA, YA + 40))
    arm.cut(pr(30, LX + 20, 3.1, YA - 1, YA + 6), pr(30, LX + 20, 3.1, YA + 34, YA + 41), hole(ux * LX, uz * LX, 4.2, YA - 2, YA + 42)).d["bought"] = True
    for i, r in enumerate((48.0, 68.0)):
        hub.cut(hole(ux * r, uz * r, 2.7, DECK_Y - 1, DECK_Y + 13))
        screw(f"M5 arm {nm} {i + 1}", "screws", True, [ux * r, DECK_Y, uz * r], Y, 5, 17)
Part("drop link", "fixture", M_ST, True, STEEL, cyl([LX, -6, 0], [LX, YA + 52, 0], 4.0)).add(
    cyl([LX, YA - 6, 0], [LX, YA, 0], 7.0), cyl([LX, YA + 40, 0], [LX, YA + 46, 0], 7.0), cyl([LX, 0, -7], [LX, 0, 7], 9.0)).cut(cyl([LX, 0, -8], [LX, 0, 8], 5.0)).d["bought"] = True

FB5 = B1 - 7.0
riser = Part("riser", "fixture", M_ALU, False, ALU, prism(SAG, [
    (-20.5, B1), (16.5, B1), (16.5, FB5), (4.2, FB5), (4.2, BASE_Y + 10), (30, BASE_Y + 10), (30, BASE_Y), (-34, BASE_Y), (-34, BASE_Y + 10), (-8.2, BASE_Y + 10), (-8.2, FB5), (-20.5, FB5)],
    -23, 23, [0, 0, 0, 2, 5, 1, 0, 0, 1, 5, 2, 0]))
riser.cut(cyl([0, B1 + 1, 0], [0, BASE_Y + 12, 0], 3.2), box(-40, 40, FB5 - 24, FB5, -11, 11, 0))
riser.cut(*[hole(x, z, 2.7, FB5 - 1, B1 + 1) for x, z in RIS], *[hole(x, z, 4.6, FB5 - 8, FB5) for x, z in RIS])
FOOT = [(-2 + a, b) for a in (-22, 22) for b in (-13, 13)]
riser.cut(*[hole(x, z, 3.3, BASE_Y - 1, BASE_Y + 20) for x, z in FOOT])
base = Part("base plate", "fixture", M_ALU, False, ALU2, plan([(105, -65), (105, 65), (-95, 65), (-95, -65)], BASE_Y - 12, BASE_Y, 12))
base.cut(*[hole(x, z, 2.55, BASE_Y - 13, BASE_Y + 1) for x, z in FOOT], *[hole(x, z, 4.5, BASE_Y - 13, BASE_Y + 1) for x in (-80, 90) for z in (-50, 50)])

# ------------------------------------------------------------------------------------------------------------------------- phase A: the centre tie, load cell in its line
Part("tie guide", "phase A", "bronze", True, BRONZE, cyl([0, T1 + 0.2, 0], [0, T1 + 2.8, 0], 8.8)).add(cyl([0, T1 - 4, 0], [0, T1 + 1, 0], 6.8)).cut(cyl([0, 0, 0], [0, 60, 0], 2.7))
Part("tie rope", "phase A", M_ST, True, ROPE, cyl([0, FB5 - 10, 0], [0, DECK_Y - 40, 0], 2.5)).d.update(bought=True, tie=True)
Part("tie lower stop", "phase A", M_ST, False, STEEL, cyl([0, FB5 - 4.02, 0], [0, FB5 - 0.02, 0], 7.5)).add(cyl([0, FB5 - 20, 0], [0, FB5 - 3, 0], 5.0)).d["bought"] = True
Part("tie stud", "phase A", M_ST, True, STEEL, cyl([0, DECK_Y - 42, 0], [0, DECK_Y + 56, 0], 4.0)).add(cyl([0, DECK_Y + 40, 0], [0, DECK_Y + 48, 0], 7.0)).d["bought"] = True
for nm, y0, h, ro, ri, mat, col in (("load cell", 0.05, 16, 16.0, 5.0, "bought, not chosen", [60, 110, 170]), ("disc springs", 18.1, 18, 15.5, 6.0, "spring steel", STEEL),
                                    ("tie washer lower", 16.05, 2, 15.5, 4.3, M_ST, ALU), ("tie washer upper", 36.1, 3.8, 15.5, 4.3, M_ST, ALU)):
    Part(nm, "phase A", mat, True, col, cyl([0, DECK_Y + y0, 0], [0, DECK_Y + y0 + h, 0], ro)).cut(cyl([0, DECK_Y - 1, 0], [0, DECK_Y + 70, 0], ri)).d["bought"] = True

# ------------------------------------------------------------------------------------------------------------------------- screws
DN = [0.0, -1.0, 0.0]
for i, (x, z) in enumerate(PIV):
    screw(f"M3 through L4 {i + 1}", "screws", True, S4L.p(x, z, -3.2), Y, 3, 16)
    screw(f"M3 through L5 {i + 1}", "screws", False, S5U.p(x, z, -3.2), DN, 3, 16)
for i, (a, b) in enumerate(zip(CLAD4, CLAD5)):
    screw(f"M3 clad L4 {i + 1}", "screws", True, [a[0], T1, a[1]], DN, 3, 16)
    screw(f"M3 clad L5 {i + 1}", "screws", False, [b[0], B1 + 3.2, b[1]], Y, 3, 12)
for i, (a, b) in enumerate(zip(TOW, RIS)):
    screw(f"M5 tower {i + 1}", "screws", True, [a[0], FT, a[1]], DN, 5, 16)
    screw(f"M5 riser {i + 1}", "screws", False, [b[0], FB5, b[1]], Y, 5, 16)
for i, (x, z) in enumerate(BLK_M5):
    screw(f"M5 block {i + 1}", "screws", False, [x, B1 + 5.0, z], Y, 5, 9.9)
for x, z in BLK_M3:
    screw("M3 block", "screws", False, [x, B1 + 3.2, z], Y, 3, 10)
for i, (x, z) in enumerate(FIN_M4):
    Part(f"M4 fin {i + 1}", "screws", "steel 12.9", True, STEEL, cyl([x, T1, z], [x, T1 + 4, z], 3.5)).add(cyl([x, T1 - 18, z], [x, T1 + 1, z], 1.95)).cut(
        cyl([x, T1 + 2, z], [x, T1 + 5, z], 1.7)).d["bought"] = True
for i, (x, z) in enumerate(LEV):
    screw(f"M5 lever {i + 1}", "screws", True, [x, DECK_Y + 12, z], DN, 5, 22)
for i, (x, z) in enumerate(FOOT):
    screw(f"M6 foot {i + 1}", "screws", False, [x, BASE_Y + 10, z], DN, 6, 20)

if __name__ == "__main__":
    doc = {"schema": "spine-bench-opus/1", "generated_by": "cad/spine_bench_opus/design_v2.py", "layout_inputs": json.loads(LAYOUT.read_text())["inputs"],
           "name": "Freyja L45 Bench (Opus v2)", "ranges_deg": R, "straps": STRAPS, "parts": PARTS}
    (HERE / "plan_v2.json").write_text(json.dumps(doc, separators=(",", ":"), default=float) + "\n", newline="\n")
    print(len(PARTS), "parts,", sum(len(p["ops"]) for p in PARTS), "operations", {k: round(v["taut"] - dist(v["upper"], v["lower"]), 2) for k, v in STRAPS.items()})
