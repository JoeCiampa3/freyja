"""Version 3 of Opus's L4/5 level: version 2 pulled inside the body, on the cable positions Joe settled on 2026-12-23 (memo 144's 12 mm option).

What changed: back cables 41.2 mm behind the pivot and 13 mm either side, front 20.2 and 6, side 29.3; two side cables a side; the cable mouths sit in
aluminium ears of the pivot plates; the stop straps anchor inside each vertebra's own height, so nothing stands up into L3; nothing passes the back skin;
the spinous processes are separate printed tips that end where the bone does. The fixture stays, so the same parts still make a bench rig.

    python cad/spine_bench_opus/design_v3.py
"""
import json
import math

import design as V1
from design import (ALU, ALU2, BORE, BRONZE, CUP_AX, CUP_BOT, DR, FACET_X, GAP, HERE, L, LAYOUT, M_ALU, M_PET, M_PETG, M_ST, M_UH, PARTS, PET, PETG4, PETG5, PV,
                    R_P, RIM_DROP, ROPE, SAG, SEAT_OD, ST, STEEL, T_PL, UH, Y, Part, add, ball, cyl, cyl_at, dist, dot, half, plan, prism, screw, strap, unit)

PARTS.clear()

# ------------------------------------------------------------------------------------------------------------------------- cables
# memo 144, option sturdy_12 (experiments/dg-013-spine-construction/package/data/frontier.json): levers behind, before and beside each pivot
LEVERS = {"L3/4": (40.8421, 20.0126, 24.55, 6.0), "L4/5": (41.246, 20.2106, 29.3, 6.0), "L5/S1": (39.65, 19.4285, 31.6, 9.0)}      # back, front, side, front half spacing
BACK_Z = 13.0
SIDE_X = 6.5                                                       # the two side cables of a side, fore and aft of the pivot: bush flanges 12 mm across, 1 mm apart
SET = {"front": 5.25}                                              # mouth setback from the pivot plane; 4.25 for the others
TN = ("back_L", "back_R", "front_L", "front_R", "side_L1", "side_L2", "side_R1", "side_R2")


def level_frames():
    """Each neighbouring disc's pivot and axes (ap, normal, ml) in the bench frame."""
    root = HERE.parents[1] / "experiments/dg-007-spine-column-r3/package"
    lv = {x["level"]: x for x in json.loads((root / "r2/package/data/levels.json").read_text())["levels"]}
    shift = {x["level"]: x["chosen"]["ap_mm"] for x in json.loads((root / "data/detail.json").read_text())["pivot_fit"]["levels"]}
    rot, o = L["frame"]["rotation"], L["frame"]["pivot_workbench"]
    turn = lambda v: [dot(r, v) for r in rot]                                                                 # noqa: E731
    out = {}
    for k in LEVERS:
        f = lv[k]["frame"]
        c = add(add(lv[k]["disc"]["centre_mm"], o, -1), f["ap"], shift[k])
        out[k] = (turn(c), turn(f["ap"]), turn(f["n"]), turn(f["ml"]))
    return out


FRAMES = level_frames()


def lever_point(level, t, up):
    """Where cable t crosses `up` mm above a level's pivot plane."""
    c, ap, n, ml = FRAMES[level]
    b, f, s, fz = LEVERS[level]
    side = 1 if "_R" in t else -1
    x, z = {"b": (-b, BACK_Z), "f": (f, fz), "s": (SIDE_X if t.endswith("1") else -SIDE_X, s)}[t[0]]
    return add(add(add(c, ap, x), ml, side * z), n, up)


# ------------------------------------------------------------------------------------------------------------------------- choices made here
FR_T = 10.0                                                        # the bench's outer plates: the cables end on them here, which they do not in a column
T0, T1 = 17.25, 17.25 + FR_T
B0, B1 = -26.45, -26.45 - FR_T
PIV = [(x, z) for x in (-9.5, 9.5) for z in (-15.0, 15.0)]         # M3 through bolts: pivot plate, print, tapped outer plate
UPR = [(-15.0, -7.5), (-15.0, 7.5), (0.0, -15.0), (0.0, 15.0)]     # M5 from inside each outer plate into the tower or the riser
CLAD4, CLAD5 = [(-26.0, -15.0), (-26.0, 15.0)], [(-20.0, -20.5), (-20.0, 20.5)]
EAR = 5.5                                                          # metal round a cable: 8 mm bush and 1.5 mm wall
SIDE_Z = 43.0                                                      # side strap, level with the pivot fore and aft
EAR_T = 12.25                                                      # top of the thickened side ear of the dome plate
FWD_U, FWD_L = (-51.5, 13.0, 9.0), (-54.0, B0, 11.0)               # forward straps: seat on L4's tail, seat under L5's block
LEDGE4 = (5.0, 13.0, -57.5, 15.5)                                  # L4's tail ledge: bottom, top, back, half width
LEDGE5 = (B0, -17.5, -59.3, 17.7)
TIP4, TIP5 = -59.2, -60.8                                          # where the bone's own spinous tips end
FIN, SLOT, POST = 4.5, 7.0, 18.2                                   # stop fin half thickness; L5 back block: slot and block half widths
PAD_AP = 98.2 / (2 * FIN)
Y_L4PAD, Y_L5PAD = ST["spinous"]["l4_face"][1], ST["spinous"]["l5_face"][1]      # the wider back pair needs no 4.75 mm drop
XS = ST["spinous"]["centre"][0]
OUT = 1.5                                                          # facet pads this much further out than in version 2, clear of the back ears
FACET_Z = V1.FACET_Z + OUT
BASE_Y, DECK_Y = -85.0, 112.0
FL = 7.0                                                           # flange of the tower and of the riser
R = ST["ranges_deg"]
mir = lambda pts: [*pts, *[(x, -z) for x, z in pts][::-1]]         # noqa: E731
rr = lambda r: [*r, *r[::-1]]                                      # noqa: E731
hole = lambda x, z, r, y0, y1: cyl([x, y0, z], [x, y1, z], r)      # noqa: E731
rect = lambda x0, x1, b: [(x1, -b), (x1, b), (x0, b), (x0, -b)]    # noqa: E731


def turned(p, fwd, side):
    """L4's point p after side bend, then forward bend."""
    a, b = -math.radians(fwd), math.radians(side)
    x, y, z = p[0], p[1] * math.cos(b) - p[2] * math.sin(b), p[1] * math.sin(b) + p[2] * math.cos(b)
    return [x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z]


PATH = {}
for t in TN:
    s = SET.get(t.split("_")[0], 4.25)
    m4, m5 = lever_point("L4/5", t, s), lever_point("L4/5", t, -s)
    d4, d5 = unit(add(lever_point("L3/4", t, -s), m4, -1)), unit(add(lever_point("L5/S1", t, s), m5, -1))
    at = lambda p, d, y: add(p, d, (y - p[1]) / d[1])                                                          # noqa: E731
    PATH[t] = {"m4": m4, "o4": at(m4, d4, T1), "m5": m5, "o5": at(m5, d5, B1)}
CX, FX, SZ = LEVERS["L4/5"][0], LEVERS["L4/5"][1], LEVERS["L4/5"][2]


def bores(part, tag, end, depth=60):
    """Every cable's liner bore, bush seat and flange recess at the mouths of one vertebra."""
    for t in TN:
        p, d = PATH[t][tag], unit(add(PATH[t][end], PATH[t][tag], -1))
        part.cut(cyl_at(p, d, 3.05, -5, depth), cyl_at(p, d, 3.95, -5, 5.0), cyl_at(p, d, 6.15, -14, 1.0))


# ------------------------------------------------------------------------------------------------------------------------- pivot plates with ears
SX = SIDE_X + EAR + 1.5                                            # half length of a side ear
dome = Part("dome plate", "pivot", M_ALU, True, ALU, plan(mir([
    (FX + EAR, 6.0 + EAR), (15, 20.5), (SX, 24), (SX, SIDE_Z + 6), (-SX, SIDE_Z + 6), (-SX, 24), (-19, BACK_Z + EAR), (-CX - EAR, BACK_Z + EAR), (-CX - EAR, BACK_Z - EAR), (-19, BACK_Z - EAR)]),
    4.25, 9.25, rr([5, 4, 3, 5, 5, 3, 4, 5, 5, 3])))
dome.add(plan([(SX, 22), (SX, SIDE_Z + 6), (-SX, SIDE_Z + 6), (-SX, 22)], 9.0, EAR_T, [0, 5, 5, 0]), plan([(SX, -22), (SX, -SIDE_Z - 6), (-SX, -SIDE_Z - 6), (-SX, -22)], 9.0, EAR_T, [0, 5, 5, 0]),
         ball([0, 0, 0], R_P)).cut(half([0, -PV["bore_edge_below_centre"], 0], [0, -1, 0]), prism(SAG, [(-12.5, 9.25), (12.5, 9.25), (12.5, 13), (-12.5, 13)], -13, 13))
cupp = Part("cup plate", "pivot", M_ALU, False, ALU, plan(mir([
    (FX + EAR, 6.0 + EAR), (15, 20.5), (SX, 24), (SX, SIDE_Z + 6), (-SX, SIDE_Z + 6), (-SX, 24), (-15.5, 20.5)]), -CUP_BOT - T_PL, -CUP_BOT, rr([5, 4, 3, 5, 5, 3, 5])))
cupp.add(cyl([0, -CUP_BOT - 1, 0], [0, 2, 0], SEAT_OD / 2), plan(mir([(FX + EAR, 6 + EAR), (FX - EAR, 6 + EAR)]), -CUP_BOT - 1, -SET["front"], rr([5, 5])))
rim = add([0, 0, 0], CUP_AX, -math.sqrt(R_P ** 2 - PV["r_rim"] ** 2) - RIM_DROP)
cupp.cut(half(rim, CUP_AX))
for k in (1, -1):
    z0, z1 = sorted((k * (SZ - EAR), k * (SZ + EAR)))
    cupp.add(plan([(SX - 1.5, z0), (SX - 1.5, z1), (-SX + 1.5, z1), (-SX + 1.5, z0)], -CUP_BOT - 1, -4.25, 5))
cupp.add(plan(mir([(FX + EAR, 6 + EAR), (FX - EAR, 6 + EAR)]), -CUP_BOT - 1, -SET["front"], rr([5, 5]))).cut(cyl([0, -CUP_BOT, 0], [0, 6, 0], R_P))
for p, face, away in ((dome, 4.25, 1), (cupp, -CUP_BOT, -1)):
    p.cut(hole(0, 0, BORE / 2, -30, 30))
    for x, z in PIV:
        a, b = sorted((face - away, face + away * (T_PL + 1)))
        c, e = sorted((face - away, face + away * 3.2))
        p.cut(hole(x, z, 1.7, a, b), hole(x, z, 3.0, c, e))
bores(dome, "m4", "o4")
bores(cupp, "m5", "o5")
Part("cup", "pivot", M_PET, False, PET, cyl([0, -CUP_BOT, 0], [0, 6, 0], R_P)).cut(half(V1.mouth, CUP_AX), ball([0, 0, 0], R_P + DR), cyl([0, -20, 0], [0, 6, 0], BORE / 2))
Part("centre tube L4", "pivot", M_ALU, True, ALU2, cyl([0, 9.25, 0], [0, T0, 0], 8.0)).cut(cyl([0, 0, 0], [0, 30, 0], 6.5))
Part("centre tube L5", "pivot", M_ALU, False, ALU2, cyl([0, B0, 0], [0, -CUP_BOT - T_PL, 0], 8.0)).cut(cyl([0, -40, 0], [0, 0, 0], 6.5))


# ------------------------------------------------------------------------------------------------------------------------- outer plates
def outer_plate(name, moves, out, radii, y0, y1, clad, end):
    """y0 the inner face, y1 the outer."""
    p = Part(name, "frame", M_ALU, moves, ALU2, plan(mir(out), min(y0, y1), max(y0, y1), rr(radii))).cut(hole(0, 0, BORE / 2, -60, 60))
    for t in TN:
        a, b = PATH[t]["m4" if moves else "m5"], PATH[t][end]
        d = unit(add(b, a, -1))
        p.cut(cyl_at(b, d, 3.05, -40, 5), cyl_at(b, d, 3.95, -5.0, 5), cyl_at(b, d, 6.15, -1.0, 14))
    k = 1 if y1 > y0 else -1
    for x, z in UPR:
        p.cut(hole(x, z, 2.7, y0 - 1, y1 + 1) if k > 0 else hole(x, z, 2.7, y1 - 1, y0 + 1), hole(x, z, 4.6, *sorted((y0 - k, y0 + 5.0 * k))))
    for x, z in PIV:
        p.cut(hole(x, z, 1.25, *sorted((y0 - k, y0 + 7.5 * k))))
    for x, z in clad:
        p.cut(hole(x, z, 1.7, min(y0, y1) - 1, max(y0, y1) + 1))
        if not moves:
            p.cut(hole(x, z, 3.1, y1 - 1, y1 + 3.2))
    return p


fr4 = outer_plate("L4 frame plate", True, [(28.5, 14), (15.5, 21), (15.0, 34), (-13, 34), (-14, 23), (-24, 20.8), (-45.5, 20.8), (-45.5, 8.0), (-48.7, 5.0)],
                  [7, 3, 6, 6, 3, 3, 6, 2, 2], T0, T1, CLAD4, "o4")
fr5 = outer_plate("L5 frame plate", False, [(24, 16.5), (13, 22), (11.5, 37.4), (-16.5, 37.4), (-17, 27), (-27, 24.5), (-47.8, 19.8), (-47.8, 8.0), (-50.4, 5.0)],
                  [7, 3, 6, 6, 3, 3, 6, 2, 2], B0, B1, CLAD5, "o5")

# ------------------------------------------------------------------------------------------------------------------------- L4's tail: back stop fin and forward strap seat, one part
FB, FF = XS - PAD_AP / 2, XS + PAD_AP / 2
Y_FIN = Y_L4PAD + 2.0
TAIL_M4 = [(-31.2, 0.0), (-42.4, 0.0)]
y0, y1, xb, w = LEDGE4
tail = Part("L4 tail", "stops", M_ALU, True, ALU, prism(SAG, [(-25, T0), (-48.4, T0), (-48.4, 1.5), (FB, Y_FIN), (FF, Y_FIN), (FF, 2.0), (-31, 5.5), (-25, 7.0)], -FIN, FIN, [0, 0, 0, 0, 0, 3, 4, 0]))
tail.add(plan([(-25, 6.8), (-48.4, 6.8), (-48.4, -6.8), (-25, -6.8)], 5.0, T0, [2, 0, 0, 2]), plan([(-47.3, w), (xb, w), (xb, -w), (-47.3, -w)], y0, y1, [2, 5, 5, 2]))
tail.cut(*[hole(x, z, 1.65, T0 - 11, T0 + 1) for x, z in TAIL_M4], *[hole(FWD_U[0], k * FWD_U[2], 6.2, y1, 30) for k in (1, -1)])
fr4.cut(*[hole(x, z, 2.2, T0 - 1, T1 + 1) for x, z in TAIL_M4])

# ------------------------------------------------------------------------------------------------------------------------- L5's back block: cable mouths, back stop, forward strap seat
BK_X0, BK_X1 = -CX - EAR - 0.2, -23.4
BLK_M5 = [(-31.0, 8.5), (-31.0, -8.5), (-42.8, 0.0)]
Y_FLOOR = Y_L5PAD - 3.0
block = Part("L5 back block", "stops", M_ALU, False, ALU, plan(rect(BK_X0, BK_X1, POST), B0, -4.25, [2, 2, 5, 5]))
y0, y1, xb, w = LEDGE5
block.add(plan([(BK_X0 + 4, w), (xb, w), (xb, -w), (BK_X0 + 4, -w)], y0, y1, [0, 5, 5, 0]))
block.cut(prism(SAG, [(-80, Y_FLOOR), (-20, Y_FLOOR), (-20, 5), (-80, 5)], -SLOT, SLOT))
for t in ("back_L", "back_R"):
    p, d = PATH[t]["m5"], unit(add(PATH[t]["o5"], PATH[t]["m5"], -1))
    block.cut(cyl_at(p, d, 3.05, -5, 40), cyl_at(p, d, 3.95, -5, 5), cyl_at(p, d, 6.15, -14, 1.0))
block.cut(*[hole(x, z, 2.1, B0 - 1, B0 + 8.6) for x, z in BLK_M5])
fr5.cut(*[hole(x, z, 2.7, B1 - 1, B0 + 1) for x, z in BLK_M5], *[hole(x, z, 4.65, B1 - 1, B1 + 5.0) for x, z in BLK_M5])
Part("spinous pad L4", "stops", M_UH, True, UH, plan(rect(FB, FF, FIN), Y_L4PAD, Y_L4PAD + 2))
BA = math.radians(R["back"])
lay = lambda x, y: [x * math.cos(BA) - y * math.sin(BA), x * math.sin(BA) + y * math.cos(BA), 0.0]             # noqa: E731
Part("spinous pad L5", "stops", M_UH, False, UH, plan(rect(FB, FF, SLOT - 0.6), Y_L5PAD - 2, Y_L5PAD + 2)).cut(half(lay(XS, Y_L4PAD), lay(0, 1)))
Part("spinous shim L5", "stops", M_ALU, False, ALU2, plan(rect(FB, FF, SLOT - 0.6), Y_FLOOR, Y_FLOOR + 1))

# ------------------------------------------------------------------------------------------------------------------------- printed parts: the vertebra between the plates, and the spinous tips
e = 0.15
BODY4 = [(27, 13), (13.5, 20), (13.5, 34), (-13.5, 34), (-13.5, 25.1), (-24, 25.1), (-45.6, 25.1), (-45.6, 5)]
v4 = Part("L4 vertebra", "vertebrae", M_PETG, True, PETG4, plan(mir(BODY4), 9.25, T0, rr([7, 0, 6, 6, 0, 0, 1, 0])))
for k in (1, -1):
    z0, z1 = sorted((k * 19.6, k * 25.1))
    v4.add(prism(SAG, [(-24, T0 - 1), (-24, -2.5), (-28, -7), (-42, -7), (-45.2, -3), (-45.2, T0 - 1)], z0, z1, [0, 3, 3, 3, 3, 0]))
    z0, z1 = sorted((k * 21.85, k * 60))
    v4.cut(plan([(SX + e, z0), (SX + e, z1), (-SX - e, z1), (-SX - e, z0)], 9, EAR_T + e, 0))
v4.cut(plan(rect(-60, -24.8, 6.95), -20, 40), plan(rect(-60, -43.0, 8.2), 0, 40, 0), *[hole(FWD_U[0], k * FWD_U[2], 6.7, 9, 30) for k in (1, -1)])

BODY5 = [(24, 15.5), (14, 20), (12, 24), (11.5, 37), (-15.5, 37), (-17, 26), (-22, 27.5), (-26, 37.5), (-45, 37.5), (-46.5, 20)]
v5 = Part("L5 vertebra", "vertebrae", M_PETG, False, PETG5, plan(mir(BODY5), B0, -CUP_BOT - T_PL, rr([7, 3, 3, 6, 6, 3, 4, 5, 3, 3])))
for k in (1, -1):
    z0, z1 = sorted((k * 28.1, k * 37.5))
    v5.add(prism(SAG, [(-25, B0 + 1), (-25, 5), (-29, 10), (-41, 10), (-45, 5), (-45, B0 + 1)], z0, z1, [0, 4, 4, 4, 4, 0]))
    z0, z1 = sorted((k * (POST + 1.4), k * 30.0))
    v5.add(plan([(-26, z0), (-26, z1), (-45, z1), (-45, z0)], B0, -12.0, 1))
v5.cut(plan(rect(BK_X0 - 20, BK_X1 + e, POST + e), -60, 5), *[hole(0, k * SIDE_Z, 6.2, -60, -10) for k in (1, -1)])

y0, y1, xb, w = LEDGE4
tip4 = Part("L4 spinous tip", "vertebrae", M_PETG, True, PETG4, prism(SAG, [(TIP4, 13), (TIP4, -9), (-56, -13.1), (-51.5, -12.2), (-49.9, -5), (-49.9, y0 - 0.05), (-57.55, y0 - 0.05), (-57.55, 13)], -4.2, 4.2, [1, 4, 3, 2, 0, 0, 0, 0]))
tip4.cut(hole(-53.0, 0, 2.0, y0 - 7, y0 + 1))
tail.cut(hole(-53.0, 0, 1.7, y0 - 1, y1 + 1), hole(-53.0, 0, 3.1, y1 - 3.2, y1 + 1))
y0, y1, xb, w = LEDGE5
tip5 = Part("L5 spinous tip", "vertebrae", M_PETG, False, PETG5, prism(SAG, [(TIP5, y1), (TIP5, -32), (-57.5, -37), (-52.5, -36.5), (-50.8, -31), (-50.8, y0 - 0.05), (xb - 0.05, y0 - 0.05), (xb - 0.05, y1)], -4.2, 4.2, [0.7, 4, 3, 3, 0, 0, 0, 0]))
tip5.cut(hole(-54.8, 0, 2.0, y0 - 7, y0 + 1))
block.cut(hole(-54.8, 0, 1.7, y0 - 1, y1 + 1), hole(-54.8, 0, 3.1, y1 - 3.2, y1 + 1))

for part, tag, end, lo, hi, clad in ((v4, "m4", "o4", 5, 25, CLAD4), (v5, "m5", "o5", -40, -12, CLAD5)):
    part.cut(cyl([0, lo - 1, 0], [0, hi + 1, 0], 8.15), *[hole(x, z, 1.7, lo - 9, hi + 9) for x, z in PIV])
    part.cut(*[hole(x, z, 2.0, *((T0 - 5.5, T0 + 1) if part is v4 else (B0 - 1, B0 + 6.5))) for x, z in clad])
    for t in TN:
        if part is v5 and t.startswith("back"):
            continue
        p, d = PATH[t][tag], unit(add(PATH[t][end], PATH[t][tag], -1))
        part.cut(cyl_at(p, d, 3.05, -5, 60), cyl_at(p, d, 3.95, -5, 5.2))

# ------------------------------------------------------------------------------------------------------------------------- straps
STRAPS = {}
for s, k in (("left", -1), ("right", 1)):
    u, lo = [FWD_U[0], FWD_U[1], k * FWD_U[2]], [FWD_L[0], FWD_L[1], k * FWD_L[2]]
    STRAPS[f"forward strap {s}"] = {"upper": u, "lower": lo, "taut": dist(turned(u, R["forward"], 0), lo)}
    u, lo = [0.0, EAR_T, k * SIDE_Z], [0.0, -CUP_BOT - T_PL, k * SIDE_Z]
    STRAPS[f"side strap {s}"] = {"upper": u, "lower": lo, "taut": max(dist(turned(u, 0, j * R["side"]), lo) for j in (-1, 1))}
for nm, k in STRAPS.items():
    fwd = nm.startswith("forward")
    a, b = (tail, block) if fwd else (dome, cupp)
    strap(nm, k["upper"], k["lower"], k["taut"] - dist(k["upper"], k["lower"]), 12.0 if fwd else 10.6, 2.0 if fwd else 1.5, 2.0 if fwd else 1.5, a, b, False)

# ------------------------------------------------------------------------------------------------------------------------- facet anti-twist pads, as version 2 but OUT further out
sq = lambda a, y0, y1: [(FACET_X - a, y0), (FACET_X + a, y0), (FACET_X + a, y1), (FACET_X - a, y1)]             # noqa: E731
for s, tag in ((1, "right"), (-1, "left")):
    span = lambda a, b: sorted((s * (a + OUT), s * (b + OUT)))                                                 # noqa: E731
    pt = lambda z: [FACET_X, 0, s * (z + OUT)]                                                                 # noqa: E731
    Part(f"facet pad {tag} L4", "stops", M_PET, True, PET, prism(SAG, sq(7, -5.4, 6), *span(23.0, 26.0), 1)).keep(
        cyl([FACET_X - 20, 0, 0], [FACET_X + 20, 0, 0], FACET_Z)).cut(cyl(pt(20), pt(24.2), 1.25))
    v4.cut(prism(SAG, sq(7.1, -9, 6.1), *span(23.0, 40.0), 0), cyl(pt(12), pt(30), 1.7), cyl(pt(12), pt(20.7), 3.1))
    zf = FACET_Z - OUT + GAP
    Part(f"facet face {tag} L5", "stops", M_ALU, False, ALU, prism(SAG, sq(7, -6, 8.5), *span(zf, zf + 2), 1)).cut(cyl(pt(zf + 0.6), pt(40), 1.25))
    v5.cut(prism(SAG, sq(7.1, -6.1, 8.6), *span(20, zf + 2), 1), cyl(pt(26), pt(40), 1.7), cyl(pt(33), pt(45), 3.1))
    screw(f"M3 facet {tag} L4", "screws", True, pt(20.7), [0, 0, s], 3, 3.3)
    screw(f"M3 facet {tag} L5", "screws", False, pt(33.0), [0, 0, -s], 3, 7.0)

# ------------------------------------------------------------------------------------------------------------------------- bushes, liners, tendons
FT = T1 + FL
SLEEVE = {}
for t in TN:
    P = PATH[t]
    for a, b, moves, lab in (("m4", "o4", True, "L4"), ("m5", "o5", False, "L5")):
        d, n = unit(add(P[b], P[a], -1)), dist(P[a], P[b])
        Part(f"liner {t} {lab}", "tendons", "PTFE", moves, UH, cyl_at(P[a], d, 3.0, 0, n)).cut(cyl_at(P[a], d, 2.25, -1, n + 1)).d["bought"] = True
        for m, k, w in ((P[a], d, "mouth"), (P[b], unit(add([0, 0, 0], d, -1)), "outer")):
            Part(f"bush {t} {lab} {w}", "tendons", "bronze", moves, BRONZE, cyl_at(m, k, 6.0, 0, 1)).add(cyl_at(m, k, 3.95, 0.5, 5)).cut(cyl_at(m, k, 3.0, -1, 6)).d["bought"] = True
    up4, dn5 = unit(add(P["o4"], P["m4"], -1)), unit(add(P["o5"], P["m5"], -1))
    lift = FL / up4[1] + 0.8 if t.startswith("side") else 0.0       # the side cables end on the tower's flange
    top, bot = add(P["o4"], up4, lift), P["o5"]
    SLEEVE[t] = (top, up4)
    Part(f"rope {t} L4", "tendons", M_ST, True, ROPE, cyl_at(P["m4"], up4, 2.0, 0, dist(P["m4"], top) + 4)).d["bought"] = True
    Part(f"rope {t} L5", "tendons", M_ST, False, ROPE, cyl_at(P["m5"], dn5, 2.0, 0, dist(P["m5"], bot) + 3.5)).d["bought"] = True
    Part(f"rope {t} gap", "tendons", M_ST, False, ROPE, cyl(P["m5"], P["m4"], 2.0)).d.update(bought=True, bridge=[P["m5"], P["m4"]])
    Part(f"terminal {t}", "tendons", M_ST, False, STEEL, cyl_at(bot, dn5, 5.8, 0, 1.5)).add(cyl_at(bot, dn5, 4.0, 1.0, 15)).d["bought"] = True
    Part(f"adjuster sleeve {t}", "fixture", M_ALU, True, ALU, cyl_at(top, up4, 5.8, 0, 44)).cut(cyl_at(top, up4, 4.4, -1, 45))
    Part(f"adjuster {t}", "tendons", M_ST, True, STEEL, cyl_at(top, up4, 3.7, 4, 40)).add(
        cyl_at(top, up4, 2.95, 38, 58), cyl_at(top, up4, 5.7, 44, 45.5), cyl_at(top, up4, 5.4, 45.4, 50.5)).d["bought"] = True

# ------------------------------------------------------------------------------------------------------------------------- fixture
box = lambda x0, x1, y0, y1, z0, z1, r=0: prism(SAG, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, r)       # noqa: E731
tower = Part("lever tower", "fixture", M_ALU, True, ALU, plan(mir([(14.0, 20), (14.0, 33), (-12.0, 33), (-12.0, 20), (-22.5, 15)]), T1, FT, rr([1, 5, 5, 1, 3])))
tower.add(prism(SAG, [(7.4, FT - 1), (7.4, DECK_Y - 12), (24, DECK_Y - 12), (24, DECK_Y), (-24, DECK_Y), (-24, DECK_Y - 12), (-7.4, DECK_Y - 12), (-7.4, FT - 1)], -11.5, 11.5, [0, 5, 0, 0, 0, 0, 5, 0]),
          box(-24, 24, DECK_Y - 12, DECK_Y, -24, 24))
tower.cut(cyl([0, T1 - 1, 0], [0, DECK_Y + 1, 0], 4.7), cyl([0, T1 - 1, 0], [0, T1 + 3, 0], 9.0), *[hole(x, z, 2.1, T1 - 1, T1 + 6.0) for x, z in UPR])
for t in TN:
    if t.startswith("side"):
        top, up4 = SLEEVE[t]
        tower.cut(cyl_at(top, up4, 3.05, -20, 1), cyl_at(top, up4, 6.4, 0, 30), cyl_at(top, up4, 6.4, 28, 62), cyl_at(PATH[t]["o4"], up4, 6.4, -2, 0.05))
LEV = [(a, b) for a in (-16, 16) for b in (-16, 16)]
tower.cut(*[hole(x, z, 2.1, DECK_Y - 11, DECK_Y + 1) for x, z in LEV])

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

FB5 = B1 - FL
riser = Part("riser", "fixture", M_ALU, False, ALU, prism(SAG, [
    (-22.5, B1), (9.5, B1), (9.5, FB5), (4.2, FB5), (4.2, BASE_Y + 10), (30, BASE_Y + 10), (30, BASE_Y), (-34, BASE_Y), (-34, BASE_Y + 10), (-8.2, BASE_Y + 10), (-8.2, FB5), (-22.5, FB5)],
    -23, 23, [0, 0, 0, 2, 5, 1, 0, 0, 1, 5, 2, 0]))
riser.cut(cyl([0, B1 + 1, 0], [0, BASE_Y + 12, 0], 3.2), box(-40, 40, FB5 - 24, FB5, -11, 11, 0), *[hole(x, z, 2.1, B1 - 6.0, B1 + 1) for x, z in UPR])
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
    screw(f"M3 through L4 {i + 1}", "screws", True, [x, 4.25 + 3.2, z], Y, 3, 16)
    screw(f"M3 through L5 {i + 1}", "screws", False, [x, -CUP_BOT - 3.2, z], DN, 3, 16)
for i, (a, b) in enumerate(zip(CLAD4, CLAD5)):
    screw(f"M3 clad L4 {i + 1}", "screws", True, [a[0], T1, a[1]], DN, 3, 14)
    screw(f"M3 clad L5 {i + 1}", "screws", False, [b[0], B1 + 3.2, b[1]], Y, 3, 12)
for i, (x, z) in enumerate(UPR):
    screw(f"M5 upright {i + 1}", "screws", True, [x, T0 + 5.0, z], Y, 5, 10)
    screw(f"M5 pedestal {i + 1}", "screws", False, [x, B0 - 5.0, z], DN, 5, 10)
for i, (x, z) in enumerate(BLK_M5):
    screw(f"M5 block {i + 1}", "screws", False, [x, B1 + 5.0, z], Y, 5, 13)
for i, (x, z) in enumerate(TAIL_M4):
    Part(f"M4 tail {i + 1}", "screws", "steel 12.9", True, STEEL, cyl([x, T1, z], [x, T1 + 4, z], 3.5)).add(cyl([x, T1 - 20, z], [x, T1 + 1, z], 1.95)).cut(
        cyl([x, T1 + 2, z], [x, T1 + 5, z], 1.7)).d["bought"] = True
screw("M3 tip L4", "screws", True, [-53.0, LEDGE4[1] - 3.2, 0], DN, 3, 10)
screw("M3 tip L5", "screws", False, [-54.8, LEDGE5[1] - 3.2, 0], DN, 3, 11)
for i, (x, z) in enumerate(LEV):
    screw(f"M5 lever {i + 1}", "screws", True, [x, DECK_Y + 12, z], DN, 5, 22)
for i, (x, z) in enumerate(FOOT):
    screw(f"M6 foot {i + 1}", "screws", False, [x, BASE_Y + 10, z], DN, 6, 20)

if __name__ == "__main__":
    doc = {"schema": "spine-bench-opus/1", "generated_by": "cad/spine_bench_opus/design_v3.py", "layout_inputs": json.loads(LAYOUT.read_text())["inputs"],
           "name": "Freyja L45 Bench (Opus v3)", "ranges_deg": R, "straps": STRAPS, "paths": PATH, "parts": PARTS}
    (HERE / "plan_v3.json").write_text(json.dumps(doc, separators=(",", ":"), default=float) + "\n", newline="\n")
    print(len(PARTS), "parts,", sum(len(p["ops"]) for p in PARTS), "operations", {k: round(v["taut"] - dist(v["upper"], v["lower"]), 2) for k, v in STRAPS.items()})
