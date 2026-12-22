"""Opus's own design of the L4/5 single-pivot bench rig, as a kernel-neutral plan: parts built from prisms, cylinders, spheres and lofts.

An experiment (Joe, 2026-12-22): a second, independent model to set beside the one Joe is making. It never touches "Freyja L45 Bench".
Reads only data/spine_bench/l45_layout.json. Writes plan.json, which occ.py builds and checks offline and fusion_build.py builds natively in Fusion.
Bench frame: mm, x forward, y up, z right, origin the pivot centre.

    python cad/spine_bench_opus/design.py
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAYOUT = HERE.parents[1] / "data/spine_bench/l45_layout.json"


def values(o):
    if isinstance(o, dict):
        return values(o["value"]) if "value" in o else {k: values(v) for k, v in o.items()}
    return o


L = values(json.loads(LAYOUT.read_text()))


# ------------------------------------------------------------------------------------------------------------------------- vectors
def add(a, b, k=1.0):
    return [a[i] + k * b[i] for i in range(3)]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def unit(a):
    n = math.sqrt(dot(a, a))
    return [x / n for x in a]


def dist(a, b):
    return math.dist(a, b)


# ------------------------------------------------------------------------------------------------------------------------- solids
def frame(o, x, n):
    """A sketch plane: origin, x direction, normal; the plane's second axis is n cross x."""
    n = unit(n)
    x = unit(add(x, n, -dot(x, n)))
    return {"o": list(o), "x": x, "n": n}


SAG = frame([0, 0, 0], [1, 0, 0], [0, 0, 1])       # (x, y), extruded along z
PLAN = frame([0, 0, 0], [0, 0, 1], [0, 1, 0])      # (z, x), extruded along y
FRONT = frame([0, 0, 0], [0, 1, 0], [1, 0, 0])     # (y, z), extruded along x


def prism(fr, pts, d0, d1, r=0.0):
    """A closed polygon on a plane, its corners rounded by r (one number or one a corner), extruded from d0 to d1 along the normal."""
    return {"kind": "prism", "frame": fr, "pts": [list(p) for p in pts], "r": r if isinstance(r, list) else [r] * len(pts), "d": [d0, d1]}


def plan(pts, y0, y1, r=0.0):
    """A plan outline given as (x, z)."""
    return prism(PLAN, [(z, x) for x, z in pts], y0, y1, r)


def cyl(p0, p1, r):
    return {"kind": "cyl", "p0": list(p0), "p1": list(p1), "r": r}


def cyl_at(p, d, r, h0, h1):
    d = unit(d)
    return cyl(add(p, d, h0), add(p, d, h1), r)


def ball(c, r):
    return {"kind": "ball", "c": list(c), "r": r}


def loft(sections):
    """Closed splines through points on horizontal planes, lofted upward. Each section is (y, [(x, z), ...])."""
    return {"kind": "loft", "sections": [{"y": y, "pts": [list(p) for p in pts]} for y, pts in sections]}


def half(p, n, size=400.0):
    """Everything on the side of the plane (p, n) that n points to, as a large block."""
    x = [1, 0, 0] if abs(unit(n)[0]) < 0.9 else [0, 1, 0]
    s = size / 2
    return prism(frame(p, x, n), [(-s, -s), (s, -s), (s, s), (-s, s)], 0, size)


PARTS = []


class Part:
    def __init__(self, name, group, material, moves, colour, first):
        self.d = {"name": name, "group": group, "material": material, "moves_with_l4": moves, "colour": colour, "ops": [["new", first]]}
        PARTS.append(self.d)

    def add(self, *s):
        self.d["ops"] += [["join", x] for x in s]
        return self

    def cut(self, *s):
        self.d["ops"] += [["cut", x] for x in s]
        return self

    def keep(self, s):
        self.d["ops"].append(["common", s])
        return self


def bought(name, group, material, moves, colour, first):
    p = Part(name, group, material, moves, colour, first)
    p.d["bought"] = True
    return p


ALU, ALU2, PET, UH, PETG4, PETG5, STEEL, ROPE, BRONZE = ([184, 190, 198], [122, 140, 160], [232, 226, 208], [245, 245, 245], [226, 160, 96],
                                                         [112, 160, 196], [90, 94, 100], [60, 62, 66], [176, 128, 60])
M_ALU, M_PET, M_UH, M_PETG, M_ST = "6061-T6", "PET-P (Ertalyte TX)", "UHMW-PE", "PETG", "stainless"

# ------------------------------------------------------------------------------------------------------------------------- numbers from the layout
PV, PLT, TEN, ST = L["pivot"], L["plates"], L["tendons"], L["stops"]
R_P, BORE, CUP_BOT, SEAT_OD = PV["r_p"], PV["bore_d"], PV["cup_bottom_below_centre"], PV["seat_od"]
T_PL = PLT["thickness"]
CUP_AX, Y = PV["cup_axis"], [0.0, 1.0, 0.0]
TN = ("back_L", "back_R", "front_L", "front_R", "side_L", "side_R")

# ------------------------------------------------------------------------------------------------------------------------- choices made here
RIM_DROP = 1.5                    # the metal rim stops this far below the cup's mouth: level with it the dome would clear the metal by 0.05 mm
DR = 0.05                         # cup radius over dome radius, the middle of 0 to 0.11
PL_X, PL_Z, PL_R = 14.5, 20.5, 6  # end plate half depth, half width, corner radius
FIT = 0.15                        # print pocket clearance a side
BOSS_R = 6.0                      # a boss as wide as its bush flange, so the flange lands flush and nothing stands proud into the gap
BLADE = 3.0                       # half thickness of the L4 blade and its pad: slides between L5's back tubes in side bend
SLOT = 4.7                        # half width of the slot between L5's back tubes
FACET_Z, FACET_X = 25.1, -35.0    # sagittal facet faces: their gap does not close when the level bends forward
SPIN_DROP = 4.75                  # adr-0056's accepted 4.75 mm drop of the spinous stop
PAD_AP = 98.2 / (2 * BLADE)       # the spinous pad keeps its area
Y_L4PAD = ST["spinous"]["l4_face"][1] - SPIN_DROP
Y_L5PAD = ST["spinous"]["l5_face"][1] - SPIN_DROP
FLEX_U, FLEX_L = ST["flexion_strap"]["upper_anchor"], ST["flexion_strap"]["lower_anchor"]
DECK_Y = 108.0                    # top of the lever deck, above the adjuster studs
BASE_Y = -75.0                    # top of the base plate
SCREW_A = [(x, z) for x in (-10.5, 10.5) for z in (-14.5, 14.5)]     # M3, pivot plates
SCREW_B = [(x, z) for x in (-4.0, 4.0) for z in (-16.0, 16.0)]       # M3, fixture plates: clear of A through 8 mm of print
FIX_M5 = [(x, z) for x in (-12.0, 12.0) for z in (-8.5, 8.5)]        # M5, fixture plates to lever tower and riser
DOWEL_A, DOWEL_B = [(-11.0, 0.0), (11.0, 0.0)], [(0.0, -12.0), (0.0, 12.0)]


# ------------------------------------------------------------------------------------------------------------------------- end plates
class Seat:
    """An end plate's place: outer face centre, normal pointing out of the vertebra, and the ap and ml directions in its plane."""

    def __init__(self, key, tab):
        p, f = PLT[key], L["tabs"]["faces"]
        self.key, self.c = key, p["outer_face_centre"]
        self.ap, self.ml = f[tab + "_front"]["ap_dir"], f[tab + "_front"]["ml_dir"]
        self.out = unit(add(p["outer_face_centre"], p["tube_face_centre"], -1))
        self.fr = frame(self.c, self.ap, self.out)
        self.s = 1 if dot(cross(self.fr["n"], self.fr["x"]), self.ml) > 0 else -1
        f0, b0 = f[tab + "_front"]["centre"], f[tab + "_back"]["centre"]
        self.front = dot(add(f0, self.c, -1), self.ap) + 3.0
        self.back = dot(add(b0, self.c, -1), self.ap) - 3.0

    def p(self, x, z, h=0.0):
        return add(add(add(self.c, self.ap, x), self.ml, z), self.out, h)

    def outline(self, g=0.0, h0=-T_PL, h1=0.0):
        x, z = PL_X + g, PL_Z + g
        return prism(self.fr, [(-x, -z), (x, -z), (x, z), (-x, z)], h0, h1, PL_R)

    def tab(self, g=0.0, h0=-T_PL, h1=0.0):
        w = 2.5 + g
        return prism(self.fr, [(self.back - g, -w), (self.front + g, -w), (self.front + g, w), (self.back - g, w)], h0, h1, 1.0)

    def hole(self, x, z, r, h0, h1):
        return cyl(self.p(x, z, h0), self.p(x, z, h1), r)


S4L, S4U, S5U, S5L = Seat("l4_lower", "l4_lower"), Seat("l4_upper", "l4_upper"), Seat("l5_upper", "l5_upper"), Seat("l5_lower", "l5_lower")


def plate(name, seat, group, moves, colour, screws, dowels, dome=False, cup=False, fixture=False):
    p = Part(name, group, M_ALU, moves, colour, seat.outline()).add(seat.tab())
    if dome:
        p.add(ball([0, 0, 0], R_P)).cut(half([0, 9.25, 0], Y), half([0, -PV["bore_edge_below_centre"], 0], [0, -1, 0]))
    if cup:
        rim = add([0, 0, 0], CUP_AX, -math.sqrt(R_P ** 2 - PV["r_rim"] ** 2) - RIM_DROP)
        p.add(cyl([0, -CUP_BOT - 1, 0], [0, 2, 0], SEAT_OD / 2)).cut(half(rim, CUP_AX), cyl([0, -CUP_BOT, 0], [0, 6, 0], R_P))
    p.cut(seat.hole(0, 0, BORE / 2, -30, 30))
    for x, z in screws:
        p.cut(seat.hole(x, z, 1.7, -T_PL - 1, 1), seat.hole(x, z, 3.0, -3.2, 1))
    for x, z in dowels:
        p.cut(seat.hole(x, z, 1.5, -T_PL - 1, -1.0))
    if fixture:
        for x, z in FIX_M5:
            p.cut(seat.hole(x, z, 2.1, -T_PL - 1, 1))
    return p


plate("dome plate", S4L, "pivot", True, ALU, SCREW_A, DOWEL_A, dome=True)
plate("cup plate", S5U, "pivot", False, ALU, SCREW_A, DOWEL_A, cup=True)
plate("L4 upper plate", S4U, "pivot", True, ALU, SCREW_B, DOWEL_B, fixture=True)
plate("L5 lower plate", S5L, "pivot", False, ALU, SCREW_B, DOWEL_B, fixture=True)

mouth = add([0, 0, 0], CUP_AX, -math.sqrt(R_P ** 2 - PV["r_rim"] ** 2))
Part("cup", "pivot", M_PET, False, PET, cyl([0, -CUP_BOT, 0], [0, 6, 0], R_P)).cut(
    half(mouth, CUP_AX), ball([0, 0, 0], R_P + DR), cyl([0, -20, 0], [0, 6, 0], BORE / 2))

for name, a, b, moves in (("centre tube L4", S4L, S4U, True), ("centre tube L5", S5U, S5L, False)):
    pa, pb = PLT[a.key]["tube_face_centre"], PLT[b.key]["tube_face_centre"]
    d = unit(add(pb, pa, -1))
    Part(name, "pivot", M_ALU, moves, ALU2, cyl(add(pa, d, -10), add(pb, d, 10), 8.0)).cut(
        cyl(add(pa, d, -11), add(pb, d, 11), 6.5), half(pa, a.out), half(pb, b.out))


# ------------------------------------------------------------------------------------------------------------------------- printed vertebrae
def body_section(front, back, hw):
    """A vertebral body's outline as (x, z) points for a closed spline: round in front, near flat at the canal."""
    return [(front, 0), (front - 1.4, 0.40 * hw), (front - 6.5, 0.77 * hw), (front - 15.0, hw), (back + 7.5, 0.98 * hw), (back + 1.2, 0.72 * hw),
            (back, 0.36 * hw), (back + 0.8, 0), (back, -0.36 * hw), (back + 1.2, -0.72 * hw), (back + 7.5, -0.98 * hw), (front - 15.0, -hw),
            (front - 6.5, -0.77 * hw), (front - 1.4, -0.40 * hw)]


def tubes(part, a, b):
    """Bosses round the tendon tubes from mouth a to mouth b, webbed to the body, and the bores: bush seats at both mouths, flange flush."""
    bosses, bores = [], []
    for t in TN:
        p, q = TEN["paths"][t][a], TEN["paths"][t][b]
        d, n = unit(add(q, p, -1)), dist(p, q)
        bosses.append(cyl_at(p, d, BOSS_R, 1.0, n - 1.0))
        if not t.startswith("back"):
            inward = [-1, 0, 0] if t.startswith("front") else [0, 0, -1 if p[2] > 0 else 1]
            f = frame(p, inward, d)
            bosses.append(prism(f, [(0, -5.0), (13, -5.0), (13, 5.0), (0, 5.0)], 1.0, n - 1.0))
        bores += [cyl_at(p, d, 3.05, -5, n + 5), cyl_at(p, d, 3.95, -5, 5.0), cyl_at(p, d, 3.95, n - 5.0, n + 5), cyl_at(p, d, 6.15, -14, 1.0),
                  cyl_at(p, d, 6.15, n - 1.0, n + 14)]
    part.add(*bosses)
    return bores


def tube_hole(a, b):
    """The centre tube's clearance hole, run out into both plate pockets."""
    p, q = PLT[a]["tube_face_centre"], PLT[b]["tube_face_centre"]
    d = unit(add(q, p, -1))
    return cyl(add(p, d, -8.0), add(q, d, 8.0), 8.1)


def pockets(seat, screws, dowels, out):
    c = [seat.outline(FIT, -T_PL, out), seat.tab(0.3, -T_PL, out)]
    c += [seat.hole(x, z, 2.0, -T_PL - 5.2, -T_PL + 1) for x, z in screws]
    return c + [seat.hole(x, z, 1.5, -T_PL - 4.2, -T_PL + 1) for x, z in dowels]


mir = lambda pts: [(x, -z) for x, z in pts]                                                             # noqa: E731
TOP4 = add(S4U.c, S4U.out, 9.50)                       # L4's top bone face, the cup recess of spec 4.3 above the plate
v4 = Part("L4 vertebra", "vertebrae", M_PETG, True, PETG4, loft([(0, body_section(18.8, -17.3, 25.6)), (17, body_section(17.4, -16.0, 24.0)),
                                                                 (40, body_section(18.4, -16.6, 25.4))]))
v4.cut(half([0, 4.25, 0], [0, -1, 0]), half(TOP4, S4U.out))
PIL4 = [(-10, 28.5), (-28, 27.0), (-33.5, 21.5), (-33.5, 9.0), (-42.2, 5.5), (-42.2, -6.0), (-28.2, -6.0), (-26.5, 3.5), (-20, 7.5), (-10, 7.5)]
for s in (1, -1):
    z0, z1 = sorted((s * 11.0, s * 24.0))
    v4.add(prism(SAG, PIL4, z0, z1, [0, 6, 4, 4, 3, 2, 2, 4, 4, 0]))
    ax, az = (ST["side_straps"]["right" if s > 0 else "left"]["upper_anchor"][i] for i in (0, 2))
    v4.add(prism(FRONT, [(28.0, s * 20), (24.0, az - s * 9.5), (18.0, az - s * 6.8), (18.0, az + s * 6.6), (10.4, az + s * 6.6), (13.2, s * 33), (13.2, s * 20)],
                 ax - 6.6, ax + 6.6, [0, 6, 2, 1.5, 4, 3, 0]))
v4.add(plan([(-26.0, 17), (-31.5, 8), (-31.5, -8), (-26.0, -17), (-33.4, -20), (-44, -10), (-44, 10), (-33.4, 20)], 1.0, 24.0, [2, 3, 3, 2, 2, 5, 5, 2]))
v4.add(prism(SAG, [(-33, 24.4), (-50, 23.8), (-62.5, 18.5), (-62.5, 8.8), (-52, 5.2), (-33, 1.2)], -10, 10, [2, 5, 4, 3, 4, 2]))
bores4 = tubes(v4, "l4_mouth", "l4_top_mouth")

# the L4 blade: 6061, carries the flexion strap and the spinous pad in metal back to the arch
HEAD_T = 9.0
Y_BL = Y_L4PAD + 2.0
XF, XB = ST["spinous"]["centre"][0] + PAD_AP / 2, ST["spinous"]["centre"][0] - PAD_AP / 2
BL = [(-35.5, 17), (-55, 17), (-61.4, 16), (-61.4, 9.6), (-51.6, 9.6), (-51.6, FLEX_U[1]), (-66.4, FLEX_U[1]), (-66.4, FLEX_U[1] - HEAD_T),
      (-55.0, FLEX_U[1] - HEAD_T), (XB, Y_BL), (XF, Y_BL), (-35.5, -4)]
BLADE_BOLTS = [(-39.2, 11.0), (-57.0, 13.2)]


def grown(g):
    """The blade's slot in the print: everything above the lamina's underside, g wider all round."""
    return prism(SAG, [(-35.5 + g, 17 + g), (-55, 17 + g), (-70, 17 + g), (-70, 9.6 - g), (-51.6 - g, 9.6 - g), (-51.6 - g, -30), (XF + 3 * g, -30), (XF + 3 * g, Y_BL), (-35.5 + g, -4 - g)],
                 -BLADE - g, BLADE + g)


v4.cut(grown(FIT / 2 + 0.03), *bores4, *pockets(S4L, SCREW_A, DOWEL_A, 10), *pockets(S4U, SCREW_B, DOWEL_B, 30))
v4.cut(tube_hole("l4_lower", "l4_upper"), prism(S4U.fr, [(-PL_X - FIT, -PL_Z - FIT), (PL_X + FIT, -PL_Z - FIT), (PL_X + FIT, PL_Z + FIT), (-PL_X - FIT, PL_Z + FIT)], 0, 30, 1.0))
v4.cut(*[S4U.hole(x, z, 4.9, 6.5, 30) for x, z in FIX_M5])
for x, y in BLADE_BOLTS:
    v4.cut(cyl([x, y, -30], [x, y, 30], 2.6), cyl([x, y, 10], [x, y, 30], 4.7), cyl([x, y, -30], [x, y, -10], 4.7))
blade = Part("L4 blade", "stops", M_ALU, True, ALU2, prism(SAG, BL, -BLADE, BLADE, [2, 6, 1, 1, 0, 1.5, 1, 1, 2, 0, 0, 0]))
blade.add(prism(SAG, [(-66.4, FLEX_U[1]), (-56.6, FLEX_U[1]), (-56.6, FLEX_U[1] - HEAD_T), (-66.4, FLEX_U[1] - HEAD_T)], -7, 7, 1.0))
blade.cut(*[cyl([x, y, -10], [x, y, 10], 2.6) for x, y in BLADE_BOLTS])

v5 = Part("L5 vertebra", "vertebrae", M_PETG, False, PETG5, loft([(-45, body_section(20.2, -17.6, 27.0)), (-18, body_section(18.2, -17.0, 25.0)),
                                                                  (0, body_section(19.2, -17.4, 26.2))]))
v5.cut(half([0, -4.25, 0], Y), half(S5L.c, S5L.out))
Y_UP = Y_L5PAD - 4.0                                   # the arch plate's top: pad 2 on a 2 mm shim
WING = {1: [(-8, 26.2), (-12, 36), (-20, 49), (-20.3, 60.4), (-32.9, 60.4), (-39, 47), (-43, 37), (-43, 26.2)],
        -1: [(-8, -26.2), (-14, -36), (-25.8, -47), (-26.2, -57.5), (-38.8, -57.5), (-42.5, -46), (-43, -37), (-43, -26.2)]}
for s in (1, -1):
    z0, z1 = sorted((s * 11.0, s * 28.0))
    v5.add(prism(SAG, [(-10, -10.0), (-43, -10.0), (-43, Y_UP), (-10, Y_UP)], z0, z1, [0, 2, 0, 0]))
    v5.add(plan(WING[s], ST["side_straps"]["right"]["lower_anchor"][1], -4.25, [0, 8, 5, 5, 5, 6, 3, 0]))
    z0, z1 = sorted((s * 26.2, s * 35.0))
    v5.add(prism(SAG, [(-42.5, 8.5), (-27.5, 8.5), (-23.0, -10), (-23.0, Y_UP), (-42.5, Y_UP)], z0, z1, [4, 4, 5, 2, 2]))
    v5.add(plan([(-33.8, s * 8), (-33.8, s * 20), (-42, s * 22), (-54.2, s * 14), (-54.6, s * 7.5), (-51, s * SLOT), (-37, s * SLOT)], Y_UP, -9.8,
                [2, 0, 4, 4, 2, 1, 2]))
bores5 = tubes(v5, "l5_mouth", "l5_bottom_mouth")
ARCH_M5 = [(-24.0, -17.5), (-24.0, 17.5), (-37.0, -17.5), (-37.0, 17.5)]
v5.cut(prism(SAG, [(-34, 20), (-70, 20), (-70, Y_UP), (-34, Y_UP)], -SLOT, SLOT), *bores5, *pockets(S5U, SCREW_A, DOWEL_A, 30), *pockets(S5L, SCREW_B, DOWEL_B, 10),
       tube_hole("l5_upper", "l5_lower"), *[cyl([x, Y_UP - 1, z], [x, Y_UP + 10, z], 3.2) for x, z in ARCH_M5])
v5.cut(plan([(-18.9, 26), (-70, 26), (-70, -26), (-18.9, -26)], -60, Y_UP))

# the arch plate: 6061, one piece under L5's arch. Seats the back tendons, the spinous pad and the flexion strap
half_arch = [(-19, 11.5), (-19, 24.5), (-43, 24.5), (-54.5, 15), (-58, 7), (-67.5, 7)]
arch = [*half_arch, *mir(half_arch)[::-1], (-31, -11), (-34, -6), (-34, 6), (-31, 11)]
ap = Part("L5 arch plate", "stops", M_ALU, False, ALU2, plan(arch, FLEX_L[1], Y_UP, [2, 4, 8, 5, 4, 3, 3, 4, 5, 8, 4, 2, 3, 3, 3, 3]))
for t in ("back_L", "back_R"):
    p, d = TEN["paths"][t]["l5_bottom_mouth"], TEN["paths"][t]["l5_tube_dir"]
    ap.cut(cyl_at(p, d, 6.3, -2.0, 0.3), cyl_at(p, d, 2.6, -3, 20), cyl_at([p[0], 0, p[2]], [0, -1, 0], 5.8, -(FLEX_L[1] + 5.2), 60))
ap.cut(*[cyl([x, -60, z], [x, 0, z], 2.6) for x, z in ARCH_M5], *[cyl([x, -60, z], [x, FLEX_L[1] + 5.0, z], 4.6) for x, z in ARCH_M5])
v5.cut(*[cyl_at(TEN["paths"][t]["l5_bottom_mouth"], TEN["paths"][t]["l5_tube_dir"], 6.2, -1.0, 6) for t in ("back_L", "back_R")])

# ------------------------------------------------------------------------------------------------------------------------- stops
xs = ST["spinous"]["centre"][0]
rect = lambda a, b: [(xs - a, -b), (xs + a, -b), (xs + a, b), (xs - a, b)]                                # noqa: E731
Part("spinous pad L4", "stops", M_UH, True, UH, plan(rect(PAD_AP / 2, BLADE), Y_L4PAD, Y_L4PAD + 2, 1))
# L5's pad is faced to the angle L4's pad has at the back stop, so they meet flat. Parallel at neutral they would meet at the rear edge, 0.3 deg early
BK = math.radians(ST["ranges_deg"]["back"])
turn = lambda x, y: [x * math.cos(BK) - y * math.sin(BK), x * math.sin(BK) + y * math.cos(BK), 0.0]       # noqa: E731
Part("spinous pad L5", "stops", M_UH, False, UH, plan(rect(PAD_AP / 2, BLADE), Y_L5PAD - 2, Y_L5PAD + 2, 1)).cut(half(turn(xs, Y_L4PAD), turn(0, 1)))
Part("spinous shim L5", "stops", M_ALU, False, ALU, plan(rect(PAD_AP / 2, BLADE), Y_L5PAD - 4, Y_L5PAD - 2, 1))


def strap(name, up, lo, slack, pad_d, t_up, t_lo, top_part, low_part, backed):
    """A 3 mm rope between two seats: swaged stop on the upper pad, M5 stud and nut under the lower one, so the stop angle can be set."""
    d = unit(add(lo, up, -1))
    n = dist(up, lo)
    for part in (top_part, low_part):
        part.cut(cyl_at(up, d, 2.6, -12, n + 12))
    b = 2.0 if backed else 0.0
    for tag, seat_p, k, moves, t in (("upper", up, [0, 1, 0], True, t_up), ("lower", lo, [0, -1, 0], False, t_lo)):
        if backed:
            Part(f"{name} backing {tag}", "stops", M_ALU, moves, ALU, cyl_at(seat_p, k, pad_d / 2, 0, b)).cut(cyl_at(up, d, 2.6, -12, n + 12))
        Part(f"{name} pad {tag}", "stops", M_UH, moves, UH, cyl_at(seat_p, k, pad_d / 2, b, b + t)).cut(cyl_at(up, d, 2.6, -12, n + 12))
    h = b + t_up
    Part(f"{name} stop", "stops", M_ST, True, STEEL, cyl_at(add(up, [0, h, 0]), [0, 1, 0], 4.5, 0, 1.5)).add(
        cyl_at(add(up, [0, h, 0]), [0, 1, 0], 3.2, 1.0, 11.5)).d["bought"] = True
    Part(f"{name} rope", "stops", M_ST, True, ROPE, cyl_at(up, d, 1.5, -h, n + b + t_lo + slack - 3)).d["bought"] = True
    g = n + b + t_lo + slack
    Part(f"{name} stud and nut", "stops", M_ST, True, STEEL, cyl_at(up, d, 2.45, g - 4, g + 14)).add(
        cyl_at(up, d, 5.0, g, g + 1.2), cyl_at(up, d, 4.4, g + 1.0, g + 9)).d["bought"] = True


strap("flexion strap", FLEX_U, FLEX_L, ST["flexion_strap"]["slack_at_neutral"], 13.2, 2.0, 2.0, blade, ap, False)
for s in ("left", "right"):
    k = ST["side_straps"][s]
    strap(f"side strap {s}", k["upper_anchor"], k["lower_anchor"], k["slack_at_neutral"], 10.6, 1.5, 1.5, v4, v5, True)

# Facet anti-twist: sagittal faces, so bending forward slides them without closing the gap. L4's pad is crowned to an arc about the pivot's
# fore-aft axis, so side bending rolls it without closing the gap either. The layout's oblique flat faces close by about 0.5 mm at the forward stop.
GAP = math.radians(L["facets"]["play_deg"]) * abs(FACET_X)
sq = lambda a, y0, y1: [(FACET_X - a, y0), (FACET_X + a, y0), (FACET_X + a, y1), (FACET_X - a, y1)]         # noqa: E731
for s, tag in ((1, "right"), (-1, "left")):
    span = lambda a, b: sorted((s * a, s * b))                                                             # noqa: E731
    Part(f"facet pad {tag} L4", "stops", M_PET, True, PET, prism(SAG, sq(7, -5.4, 6), *span(23.0, 26.0), 1)).keep(
        cyl([FACET_X - 20, 0, 0], [FACET_X + 20, 0, 0], FACET_Z)).cut(cyl([FACET_X, 0, s * 20], [FACET_X, 0, s * 24.2], 1.25))
    v4.cut(prism(SAG, sq(7.1, -6.6, 6.1), *span(23.0, 40.0), 1), cyl([FACET_X, 0, s * 8], [FACET_X, 0, s * 30], 1.7), cyl([FACET_X, 0, s * 5], [FACET_X, 0, s * 17], 3.1))
    zf = FACET_Z + GAP
    Part(f"facet face {tag} L5", "stops", M_ALU, False, ALU, prism(SAG, sq(7, -6, 8.5), *span(zf, zf + 2), 1)).cut(
        cyl([FACET_X, 0, s * (zf + 0.6)], [FACET_X, 0, s * 40], 1.25))
    v5.cut(prism(SAG, sq(7.1, -6.1, 9), *span(20, zf + 2), 0), cyl([FACET_X, 0, s * 26], [FACET_X, 0, s * 40], 1.7), cyl([FACET_X, 0, s * 32], [FACET_X, 0, s * 45], 3.1))

# ------------------------------------------------------------------------------------------------------------------------- bushes, liners, tendons
for t in TN:
    P = TEN["paths"][t]
    for a, b, moves, lab in (("l4_mouth", "l4_top_mouth", True, "L4"), ("l5_mouth", "l5_bottom_mouth", False, "L5")):
        d, n = unit(add(P[b], P[a], -1)), dist(P[a], P[b])
        Part(f"liner {t} {lab}", "tendons", "PTFE", moves, UH, cyl_at(P[a], d, 3.0, 0, n)).cut(cyl_at(P[a], d, 2.25, -1, n + 1)).d["bought"] = True
        for m, k, w in ((P[a], d, "mouth"), (P[b], unit(add([0, 0, 0], d, -1)), "outer")):
            q = Part(f"bush {t} {lab} {w}", "tendons", "bronze", moves, BRONZE, cyl_at(m, k, 6.0, 0, 1)).add(cyl_at(m, k, 4.0, 0.5, 5)).cut(cyl_at(m, k, 3.0, -1, 6))
            q.d["bought"] = True
            if t.startswith("back") and lab == "L5":        # flats filed on the two back flanges, so the L4 blade passes between them
                side = 1 if m[2] > 0 else -1
                q.cut(prism(frame([0, 0, side * SLOT], [1, 0, 0], [0, 0, -side]), [(-90, -90), (90, -90), (90, 90), (-90, 90)], 0, 30))
    up4, dn5 = unit(add(P["l4_top_mouth"], P["l4_mouth"], -1)), unit(add(P["l5_bottom_mouth"], P["l5_mouth"], -1))
    low = 6.5 if t.startswith("back") else 1.5         # the back pair seats in the arch plate's counterbores
    top, bot = P["l4_top_mouth"], P["l5_bottom_mouth"]
    Part(f"rope {t} L4", "tendons", M_ST, True, ROPE, cyl_at(P["l4_mouth"], up4, 2.0, 0, dist(P["l4_mouth"], top) + 4)).d["bought"] = True
    Part(f"rope {t} L5", "tendons", M_ST, False, ROPE, cyl_at(P["l5_mouth"], dn5, 2.0, 0, dist(P["l5_mouth"], bot) + low + 2)).d["bought"] = True
    q = Part(f"rope {t} gap", "tendons", M_ST, False, ROPE, cyl(P["l5_mouth"], P["l4_mouth"], 2.0))
    q.d.update(bought=True, bridge=[P["l5_mouth"], P["l4_mouth"]])
    if t.startswith("back"):                           # square seat for the terminal: the counterbore in the arch plate
        yb = FLEX_L[1] + 5.2
        s0 = add(bot, dn5, (bot[1] - yb) / -dn5[1])
        Part(f"terminal {t}", "tendons", M_ST, False, STEEL, cyl_at(s0, [0, -1, 0], 5.4, 0, 1.5)).add(cyl_at(s0, dn5, 4.0, 1.0, 15)).d["bought"] = True
    else:
        Part(f"terminal {t}", "tendons", M_ST, False, STEEL, cyl_at(bot, dn5, 5.8, 0, 1.5)).add(cyl_at(bot, dn5, 4.0, 1.0, 15)).d["bought"] = True
    Part(f"adjuster sleeve {t}", "fixture", M_ALU, True, ALU, cyl_at(top, up4, 6.0, 0, 44)).cut(cyl_at(top, up4, 4.4, -1, 45))
    Part(f"adjuster {t}", "tendons", M_ST, True, STEEL, cyl_at(top, up4, 3.7, 4, 40)).add(
        cyl_at(top, up4, 2.95, 38, 58), cyl_at(top, up4, 5.9, 44, 45.5), cyl_at(top, up4, 5.4, 45.4, 50.5)).d["bought"] = True


# ------------------------------------------------------------------------------------------------------------------------- fixture
def local(seat, x, y):
    """World (x, y) into a seat's (ap, out) coordinates, at its mid-plane."""
    q = [x - seat.c[0], y - seat.c[1], 0.0]
    n = unit([seat.out[0], seat.out[1], 0])
    a = unit([seat.ap[0], seat.ap[1], 0])
    return dot(q, a), dot(q, n)


def ibeam(seat, world_pts, radii):
    """A side-on I profile standing on an end plate, given partly in the seat's own (u, v) and partly in world (x, y) coordinates, extruded across."""
    n = cross(seat.ap, seat.out)
    fr = frame(seat.c, seat.ap, n)
    k = 1 if dot(cross(fr["n"], fr["x"]), seat.out) > 0 else -1
    pts = [(u, k * v) for u, v in (p[1:] if p[0] == "s" else local(seat, p[1], p[2]) for p in world_pts)]
    return prism(fr, pts, -20, 20, radii)


xd = 2.7                                               # deck centre, over the plate
tower = Part("lever tower", "fixture", M_ALU, True, ALU, ibeam(S4U, [
    ("s", -14, 0), ("s", 14, 0), ("s", 14, 7), ("s", 7.4, 7), ("w", xd + 7.5, 97), ("w", xd + 20, 97), ("w", xd + 20, 112), ("w", xd - 20, 112), ("w", xd - 20, 97),
    ("w", xd - 7.5, 97), ("s", -7.4, 7), ("s", -14, 7)], [0, 0, 1, 4, 5, 1, 0, 0, 1, 5, 4, 1]))
tower.cut(half([0, DECK_Y, 0], Y))
box = lambda x0, x1, y0, y1, z0, z1, r=0: prism(SAG, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, r)   # noqa: E731
tower.cut(box(-40, 45, 32, 97, 12, 30, 3), box(-40, 45, 32, 97, -30, -12, 3), cyl(S4U.c, [xd, DECK_Y + 1, S4U.c[2]], 4.7), cyl_at(S4U.c, S4U.out, 9.0, -1, 3.0))
for x, z in FIX_M5:
    tower.cut(S4U.hole(x, z, 2.7, -1, 20), S4U.hole(x, z, 4.65, 7.0, 15))
LEV = [(xd + a, b) for a in (-15, 15) for b in (-15, 15)]
tower.cut(*[cyl([x, DECK_Y - 12.5, z], [x, DECK_Y + 1, z], 2.1) for x, z in LEV])

LX = L["fixture"]["lever_arm"]
lever = Part("lever", "fixture", M_ALU, True, ALU2, plan([(xd - 21, -21), (xd + 21, -21), (xd + 34, -11), (LX + 11, -11), (LX + 11, 11), (xd + 34, 11), (xd + 21, 21),
                                                          (xd - 21, 21)], DECK_Y, DECK_Y + 12, [4, 6, 10, 8, 8, 10, 6, 4]))
lever.cut(cyl([xd, 100, S4U.c[2]], [xd, 130, S4U.c[2]], 16.5), cyl([LX, 100, 0], [LX, 130, 0], 4.1), *[cyl([x, 100, z], [x, 130, z], 2.7) for x, z in LEV],
          *[cyl([x, 100, 0], [x, 130, 0], 7.0) for x in (70, 95, 120, 145, 170, 195, 220)])
Part("drop link", "fixture", M_ST, True, STEEL, cyl([LX, -6, 0], [LX, DECK_Y + 22, 0], 4.0)).add(
    cyl([LX, DECK_Y - 6, 0], [LX, DECK_Y, 0], 7.0), cyl([LX, DECK_Y + 12, 0], [LX, DECK_Y + 18, 0], 7.0), cyl([LX, 0, -7], [LX, 0, 7], 9.0)).cut(cyl([LX, 0, -8], [LX, 0, 8], 5.0))

yf = BASE_Y
xr = S5L.c[0]
riser = Part("riser", "fixture", M_ALU, False, ALU, ibeam(S5L, [
    ("s", -14, 0), ("s", 14, 0), ("s", 14, 7), ("s", 7.4, 7), ("w", xr + 7.5, yf + 10), ("w", xr + 31, yf + 10), ("w", xr + 31, yf - 8), ("w", xr - 31, yf - 8),
    ("w", xr - 31, yf + 10), ("w", xr - 7.5, yf + 10), ("s", -7.4, 7), ("s", -14, 7)], [0, 0, 1, 4, 5, 2, 0, 0, 2, 5, 4, 1]))
riser.cut(half([0, yf, 0], [0, -1, 0]), prism(S5L.fr, [(-30, -11), (30, -11), (30, 11), (-30, 11)], 7.0, 29.0, 4.0), cyl_at(S5L.c, S5L.out, 10.6, -1, 8))
for x, z in FIX_M5:
    riser.cut(S5L.hole(x, z, 2.7, -1, 12), S5L.hole(x, z, 4.65, 7.0, 15))
FOOT = [(xr + a, b) for a in (-22, 22) for b in (-13, 13)]
riser.cut(*[cyl([x, yf - 1, z], [x, yf + 20, z], 3.3) for x, z in FOOT], *[cyl([x, yf + 10, z], [x, yf + 24, z], 5.4) for x, z in FOOT])
base = Part("base plate", "fixture", M_ALU, False, ALU2, plan([(-95, -65), (105, -65), (105, 65), (-95, 65)], yf - 12, yf, 12))
base.cut(*[cyl([x, yf - 13, z], [x, yf + 1, z], 2.55) for x, z in FOOT], *[cyl([x, yf - 13, z], [x, yf + 1, z], 4.5) for x in (-83, 93) for z in (-53, 53)])

# ------------------------------------------------------------------------------------------------------------------------- phase A: the centre tie, with the load cell in its line
c4, c5 = L["centre_tie"]["top_anchor"], L["centre_tie"]["bottom_anchor"]
td = unit(add(c4, c5, -1))
z4 = c4[2]
Part("tie guide", "phase A", "bronze", True, BRONZE, cyl_at(S4U.c, S4U.out, 8.8, 0.2, 2.8)).add(cyl_at(S4U.c, S4U.out, 6.8, -4, 1)).cut(
    cyl_at(c4, td, 2.7, -20, 20))
Part("tie rope", "phase A", M_ST, True, ROPE, cyl(add(c5, td, -10), c4, 2.5)).add(cyl(c4, [xd, DECK_Y - 40, z4], 2.5)).d.update(bought=True, tie=True)
Part("tie lower stop", "phase A", M_ST, False, STEEL, cyl_at(S5L.c, S5L.out, 10.0, 0, 4)).add(cyl_at(c5, unit(add([0, 0, 0], td, -1)), 5.0, 3.0, 24)).d["bought"] = True
Part("tie stud", "phase A", M_ST, True, STEEL, cyl([xd, DECK_Y - 42, z4], [xd, DECK_Y + 56, z4], 4.0)).add(cyl([xd, DECK_Y + 40, z4], [xd, DECK_Y + 48, z4], 7.0)).d["bought"] = True
for nm, y0, h, ro, ri, mat, col in (("load cell", 0.05, 16, 16.0, 5.0, "bought, not chosen", [60, 110, 170]), ("disc springs", 18.1, 18, 15.5, 6.0, "spring steel", STEEL),
                                    ("tie washer lower", 16.05, 2, 15.5, 4.3, M_ST, ALU), ("tie washer upper", 36.1, 3.8, 15.5, 4.3, M_ST, ALU)):
    Part(nm, "phase A", mat, True, col, cyl([xd, DECK_Y + y0, z4], [xd, DECK_Y + y0 + h, z4], ro)).cut(cyl([xd, DECK_Y - 1, z4], [xd, DECK_Y + 70, z4], ri)).d["bought"] = True


# ------------------------------------------------------------------------------------------------------------------------- screws
def screw(name, group, moves, head, d, m, length, head_h=None):
    """A socket screw: `head` the seat under the head, `d` pointing to the tip."""
    hd = {3: (2.75, 3.0), 5: (4.25, 5.0), 6: (5.0, 6.0)}[m]
    Part(name, group, "steel 12.9", moves, STEEL, cyl_at(head, d, hd[0], -hd[1], 0)).add(cyl_at(head, d, m / 2 - 0.05, -0.5, length)).cut(
        cyl_at(head, d, {3: 1.3, 5: 2.2, 6: 2.7}[m], -hd[1] - 1, -hd[1] / 2)).d["bought"] = True


for seat, holes, moves in ((S4L, SCREW_A, True), (S4U, SCREW_B, True), (S5U, SCREW_A, False), (S5L, SCREW_B, False)):
    for i, (x, z) in enumerate(holes):
        screw(f"M3 {seat.key} {i + 1}", "screws", moves, seat.p(x, z, -3.2), unit(add([0, 0, 0], seat.out, -1)), 3, 6)
for seat, moves, nm in ((S4U, True, "tower"), (S5L, False, "riser")):
    for i, (x, z) in enumerate(FIX_M5):
        screw(f"M5 {nm} {i + 1}", "screws", moves, seat.p(x, z, 7.0), unit(add([0, 0, 0], seat.out, -1)), 5, 11.5)
for i, (x, z) in enumerate(ARCH_M5):
    screw(f"M5 arch {i + 1}", "screws", False, [x, FLEX_L[1] + 5.0, z], Y, 5, 13)
for i, (x, z) in enumerate(LEV):
    screw(f"M5 lever {i + 1}", "screws", True, [x, DECK_Y + 12, z], [0, -1, 0], 5, 22)
for i, (x, z) in enumerate(FOOT):
    screw(f"M6 foot {i + 1}", "screws", False, [x, yf + 10, z], [0, -1, 0], 6, 20)
for i, (x, y) in enumerate(BLADE_BOLTS):
    Part(f"M5 blade {i + 1}", "screws", "steel 12.9", True, STEEL, cyl([x, y, -14], [x, y, 15], 2.45)).add(cyl([x, y, 10], [x, y, 15], 4.25), cyl([x, y, -14], [x, y, -10], 4.4)).d["bought"] = True

R = ST["ranges_deg"]
plan_doc = {"schema": "spine-bench-opus/1", "generated_by": "cad/spine_bench_opus/design.py", "layout_inputs": json.loads(LAYOUT.read_text())["inputs"],
            "ranges_deg": R, "parts": PARTS}
if __name__ == "__main__":
    (HERE / "plan.json").write_text(json.dumps(plan_doc, indent=None, separators=(",", ":"), default=float) + "\n", newline="\n")
    print(len(PARTS), "parts,", sum(len(p["ops"]) for p in PARTS), "operations")
