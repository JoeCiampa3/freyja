"""Memo 156, fall load paths: does Joe's split hold (side falls through the collarbone, front and back falls through a sternum-to-spine strut)?

1. The collarbone's push at the sternum, resolved, and the moment it puts on whatever joins the sternum to the spine (hand arithmetic on repo geometry).
2. A strut's stress in that sideways bending, against its end-on stress.
3. The arm hanging at her side: how far the joint can move in before the arm's hard core meets the ribs, by how far the arm is held out.
4. The cable length change between a chest-fixed motor and the joint over the reserved fall movements.
Writes data/fall_paths.json.
"""
import json
import math

import numpy as np

from places import HERE, Room, SIZES, lay, sc

CAP_KN, RATING = 20.0, 1.5                      # adr-0025 D7(b), D7(e)
STRUTS = {"CFRP-size tube 30 x 2": (30.0, 2.0), "tube 40 x 3": (40.0, 3.0), "tube 50 x 4": (50.0, 4.0)}   # mm, [design]; the first is docs/levers.md's
STRUT_END_KN = 40.0                             # docs/levers.md's front-to-back figure
ARM_REACH_MM = 250.0                            # joint to just above the elbow [design]; only the first contact matters


def main():
    room = Room()
    s = room.s
    push = -s.uc / abs(s.uc[1])                 # member force per unit of sideways force (the reaction is along the member)
    # the spine column's centre line at the pivot's height: the middle of the reserved room there
    xs = np.arange(-90.0, 60.0, 0.5)
    P = np.column_stack([xs, np.zeros_like(xs), np.full_like(xs, s.pivot[2])])
    inside = np.min([f(P) for f, _ in s.spine], axis=0) < 0
    spine_x = float(xs[inside].mean())
    lever = float(s.pivot[0] - spine_x)
    F = CAP_KN * RATING
    M = F * lever                               # N m (kN x mm)
    out = {"collarbone": {"direction_joint_to_sternum": (-s.uc).round(3).tolist(), "side_force_kN": F, "forward_kN": F * push[0], "up_kN": F * push[2],
                          "sternum_pivot_x_mm": float(s.pivot[0]), "spine_centre_x_mm": spine_x, "lever_mm": lever, "moment_about_the_vertical_Nm": M}}
    st = {}
    for k, (d, t) in STRUTS.items():
        i = d - 2 * t
        A, Z = math.pi / 4 * (d ** 2 - i ** 2), math.pi / 32 * (d ** 4 - i ** 4) / d
        st[k] = {"end_on_MPa_at_40kN": STRUT_END_KN * 1e3 / A, "sideways_bending_MPa": M * 1e3 / Z}
    out["strut_as_the_only_link"] = st
    arm = []
    for deg in (0, 10, 20, 30, 45):
        a = math.radians(deg)
        d = np.array([0.0, -math.sin(a), -math.cos(a)])
        c = s.sjc + (s.R_B + ARM_REACH_MM) / 2 * d
        X = s.cylinder_points(c, d, sc.R_ARM_COLUMN, ARM_REACH_MM - s.R_B, step=5.0)
        hit = None
        for m in np.arange(0.0, 60.5, 1.0):
            w = s.wall(X - m * s.uc) - 0.0
            if w.min() < 0:
                hit = {"joint_travel_mm": float(m), "contact_below_the_joint_mm": float(s.sjc[2] - (X - m * s.uc)[int(np.argmin(w))][2])}
                break
        arm.append({"arm_out_deg": deg, "first_rib_contact": hit})
    out["arm_against_the_ribs_in_a_side_fall"] = arm
    out["cable_change_mm"] = {}
    for f in sorted((HERE / "data/places").glob("fixed-*.json")):
        b = json.loads(f.read_text())
        if not b["best"]:
            continue
        for i, m in enumerate(b["best"]["motors"]):
            c = np.array(m["centre"])
            L = [float(np.linalg.norm(c - (R @ s.sjc + t)) - np.linalg.norm(c - s.sjc)) for R, t in room.moves(60.0)]
            out["cable_change_mm"][f"{f.stem} motor {i + 1} ({m['unit']}, {SIZES[m['unit']][0]:.0f} mm)"] = {"side_fall": L[12], "arm_falls_min": min(L[13:]), "arm_falls_max": max(L[13:])}
    (HERE / "data/fall_paths.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items()}, indent=0)[:3800])


if __name__ == "__main__":
    main()
