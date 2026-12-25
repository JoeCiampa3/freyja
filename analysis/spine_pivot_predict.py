"""The L4/5 bench level's predictions (spine pivot CAD brief 1, T3), for adr-0056 D5 (b): what D6 tests the bench against.

Writes data/spine_bench/l45_predictions.json (`spine-bench-predictions/1`). Reads only the layout (data/spine_bench/l45_layout.json) and the
round 3 package; round 2's pivot function (`leadcheck.pivot_level`) is imported read-only from the package, as the layout script does.

Models (each stated again in the file):
- Tendons: six ropes, each straight from its adjuster seat (L4's top mouth) through L4's tube, across the free span between L4's lower and
  L5's upper mouths, and through L5's tube to its terminal seat (L5's bottom mouth). Frictionless tubes, so the rope's whole length
  stretches: k = EA / L, L the seat-to-seat length. Linear, elastic rope; seats, swages, bushes and the printed bone rigid. A tendon's tension
  is its preload plus k times the change of its free span; it cannot go below zero.
- The level: L4 turns about the pivot centre (the dome's sphere centre, the bench origin) as round 3's routing poses it; the pivot is a rigid,
  frictionless ball joint and the stops do not touch. The moment is what the fixture applies to hold L4 at an angle: minus the tendons'
  moment about the pivot. Stiffness is its slope at the layout's neutral; the moment at first slack is where the first tension reaches zero.
- 7-day preload loss: the cup creeps under the dome at the mean pressure; the loop of tendons and cup gives back the creep as lost squeeze,
  loss = delta K_t K_c / (K_t + K_c). No sourced creep curve for PET-P exists in the package; delta is bounded from the [design] long-term
  criterion in materials.json, linear in stress, at 10^4 h (7 days is 168 h, so the bound holds a fortiori).
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
sys.path.insert(0, str(ROOT / "tools"))

import spine_pivot_layout as LY  # noqa: E402  (helpers, the round 3 import and the pose convention; reads nothing of its own here)

OUT = "data/spine_bench/l45_predictions.json"
SCHEMA = "spine-bench-predictions/1"
LAYOUT = LY.OUT
R3 = LY.R3
DETAIL, BOM, MATERIALS, TARGETS = LY.DETAIL, LY.BOM, LY.MATERIALS, LY.TARGETS
SOURCES = (DETAIL, BOM, MATERIALS, TARGETS)
TENDONS = LY.TENDONS
LEVEL = LY.LEVEL
E = LY.E
src = LY.src

SCALES = (0.75, 1.0, 1.25)                    # adr-0056 D5 (b)
E_FACTORS = (0.7, 1.0, 1.3)                   # the brief: an unsourced modulus is reported at +-30 %
EXPECTED_RP_FZONE_MM = 30.9                   # the brief's expectation (adr-0056 A1)
EXPECTED_A1_NM = (13.6, 20.0)
B5_LOSS_LIMIT = 0.10                          # adr-0056 D6 B5: preload loss under 10 % in 7 days
H_DEG = 1e-3                                  # [design] central-difference step for the stiffness, deg
SLACK_SCAN_DEG = 0.002                        # [design] scan step before bisection for the first slack, deg
HOURS_7_DAYS = 168.0
HOURS_CRITERION = 1.0e4


def _load(root, rel):
    return json.loads((Path(root) / rel).read_text(encoding="utf-8"))


def input_files(root=ROOT) -> list:
    """The layout, the package files read here and the round 2 scripts and data the pivot function imports, and the two scripts."""
    root = Path(root)
    files = {LAYOUT, *SOURCES, "analysis/spine_pivot_predict.py", "analysis/spine_pivot_layout.py"}
    files |= {f"{LY.R3_SCRIPTS}/{n}" for n in ("detail_geom.py", "detail_route.py", "r2path.py")}
    for d in (f"{R3}/r2/package/data", LY.R2_SCRIPTS, f"{R3}/r2/inputs"):
        files |= {p.relative_to(root).as_posix() for p in (root / d).iterdir() if p.is_file() and p.suffix in (".json", ".py")}
    return sorted(files)


def inputs_hash(root=ROOT) -> str:
    h = hashlib.sha256()
    for rel in input_files(root):
        h.update(rel.encode() + b"\0" + hashlib.sha256((Path(root) / rel).read_bytes()).hexdigest().encode() + b"\n")
    return h.hexdigest()[:12]


# ------------------------------------------------------------------------------------------------------------------------- the level

class Level:
    """Six tendons on L4 (moving) and L5 (fixed), turned about the pivot."""

    def __init__(self, lay, t0, ea):
        P = lay["tendons"]["paths"]
        self.top = {t: np.array(P[t]["l4_top_mouth"]["value"]) for t in TENDONS}
        self.a = {t: np.array(P[t]["l4_mouth"]["value"]) for t in TENDONS}
        self.b = {t: np.array(P[t]["l5_mouth"]["value"]) for t in TENDONS}
        self.bot = {t: np.array(P[t]["l5_bottom_mouth"]["value"]) for t in TENDONS}
        self.L = {t: float(np.linalg.norm(self.top[t] - self.a[t]) + np.linalg.norm(self.a[t] - self.b[t]) + np.linalg.norm(self.b[t] - self.bot[t]))
                  for t in TENDONS}
        self.k = {t: ea / self.L[t] for t in TENDONS}
        self.t0 = dict(t0)
        self.s0 = {t: float(np.linalg.norm(self.a[t] - self.b[t])) for t in TENDONS}

    def tensions(self, R):
        out = {}
        for t in TENDONS:
            s = float(np.linalg.norm(R @ self.a[t] - self.b[t]))
            out[t] = self.t0[t] + self.k[t] * (s - self.s0[t])
        return out

    def moment(self, R, axis, clip=True):
        """The moment (N m) the fixture applies about `axis` to hold L4 at rotation R."""
        T = self.tensions(R)
        m = np.zeros(3)
        for t in TENDONS:
            a = R @ self.a[t]
            u = (self.b[t] - a) / np.linalg.norm(self.b[t] - a)
            m += np.cross(a, (max(T[t], 0.0) if clip else T[t]) * u)
        return -float(m @ axis) / 1000.0


AXES = {"forward_back": (np.array([0.0, 0.0, -1.0]), lambda d: LY.pose_R(fwd_deg=d)),
        "side": (np.array([1.0, 0.0, 0.0]), lambda d: LY.pose_R(side_deg=d))}
DIRECTIONS = (("forward", "forward_back", 1.0), ("back", "forward_back", -1.0), ("side_right", "side", 1.0), ("side_left", "side", -1.0))


def stiffness(lv, name):
    axis, pose = AXES[name]
    return (lv.moment(pose(H_DEG), axis) - lv.moment(pose(-H_DEG), axis)) / (2 * H_DEG)


def first_slack(lv, name, sign, limit_deg):
    """(angle, moment, tendon) where the first tension reaches zero turning in direction `sign`; None past the stop."""
    axis, pose = AXES[name]
    lo, d = 0.0, 0.0
    while d < limit_deg:
        d = min(d + SLACK_SCAN_DEG, limit_deg)
        T = lv.tensions(pose(sign * d))
        if min(T.values()) <= 0.0:
            hi = d
            for _ in range(60):
                mid = (lo + hi) / 2
                if min(lv.tensions(pose(sign * mid)).values()) <= 0.0:
                    hi = mid
                else:
                    lo = mid
            T = lv.tensions(pose(sign * hi))
            who = min(T, key=T.get)
            return sign * hi, lv.moment(pose(sign * hi), axis), who
        lo = d
    return None, None, None


# ------------------------------------------------------------------------------------------------------------------------- build

def build(root=ROOT) -> dict:
    root = Path(root)
    lay = _load(root, LAYOUT)
    det, bom, mat, tg = (_load(root, f) for f in SOURCES)
    DG, RT, L, LV = LY.r3_import(root)

    pre = det["headline"]["new_rule_j6"]["preload"]
    psrc = lambda k: src(DETAIL, "headline", "new_rule_j6", "preload", k)
    t0 = {"back_L": pre["back"] / 2, "back_R": pre["back"] / 2, "front_L": pre["front"] / 2, "front_R": pre["front"] / 2,
          "side_L": pre["side"], "side_R": pre["side"]}
    t0_src = {t: (f"[derived: {psrc(t.split('_')[0])} / 2, a pair total (adr-0056 D4)]" if t[:4] in ("back", "fron") else psrc("side")) for t in TENDONS}
    squeeze = det["headline"]["new_rule_j6"]["standing_squeeze_n"]

    e_gpa = tg["cable"]["steel_7x19"]["e_rope_gpa"]
    d = lay["tendons"]["rope_d"]["value"]
    area = math.pi * d ** 2 / 4
    ea = e_gpa * 1000.0 * area
    e_src = (f"{src(TARGETS, 'cable', 'steel_7x19', 'e_rope_gpa')} (round 2: {tg['cable']['steel_7x19']['source']}, a reseller page at "
             "fetch-summary, not EN 12385 or a maker sheet: tagged unsourced per the brief)")

    lv1 = Level(lay, t0, ea)
    tend = {
        "model": "frictionless tubes: the rope stretches seat to seat, k = EA / L; linear elastic rope, rigid seats, swages, bushes and bone",
        "preload_1_0": {t: E(t0[t], "N", t0_src[t]) for t in TENDONS},
        "rope": {"d_mm": E(d, "mm", "data/spine_bench/l45_layout.json#/tendons/rope_d"),
                 "e_gpa": E(e_gpa, "GPa", e_src), "e_tag": "unsourced", "modulus_factors": list(E_FACTORS),
                 "ea_n": E(ea, "N", "[derived: e_gpa x pi d^2 / 4, nominal area]", nd=2)},
        "seat_to_seat_mm": {t: E(lv1.L[t], "mm", "[derived: |top - a| + |a - b| + |b - bottom| from the layout's mouths]") for t in TENDONS},
        "k_n_per_mm": {t: E(lv1.k[t], "N/mm", "[derived: ea_n / seat_to_seat_mm]", nd=2) for t in TENDONS},
    }

    # ---- stiffness and first slack at the three preloads, each at the three moduli
    ranges = {k: lay["stops"]["ranges_deg"][k]["value"] for k in ("forward", "back", "side")}
    limit = {"forward": ranges["forward"], "back": ranges["back"], "side_right": ranges["side"], "side_left": ranges["side"]}
    srows, frows = [], []
    for sc in SCALES:
        ts = {t: sc * t0[t] for t in TENDONS}
        lvs = {f: Level(lay, ts, ea * f) for f in E_FACTORS}
        row = {"scale": sc}
        for name in AXES:
            axis, pose = AXES[name]
            kk = {f: stiffness(lvs[f], name) for f in E_FACTORS}
            row[name] = {"k_nm_per_deg": E(kk[1.0], "N m/deg", "[derived: central difference of the holding moment at neutral, step 1e-3 deg]", nd=3),
                         "k_nm_per_deg_e_0_7": E(kk[0.7], "N m/deg", "[derived: the same at 0.7 x the rope modulus]", nd=3),
                         "k_nm_per_deg_e_1_3": E(kk[1.3], "N m/deg", "[derived: the same at 1.3 x the rope modulus]", nd=3),
                         "moment_at_neutral_nm": E(lvs[1.0].moment(pose(0.0), axis), "N m",
                                                   "[derived: the holding moment at the layout's neutral; the preloads' levers do not balance]", nd=3)}
            row[name]["rest_angle_deg"] = E(-row[name]["moment_at_neutral_nm"]["value"] / kk[1.0], "deg",
                                            "[derived: where the unheld level settles, moment_at_neutral / k]", nd=5)
        srows.append(row)
        fr = {"scale": sc}
        for dname, name, sign in DIRECTIONS:
            res = {}
            for f in E_FACTORS:
                ang, mom, who = first_slack(lvs[f], name, sign, limit[dname])
                res[f] = (ang, mom, who)
            ang, mom, who = res[1.0]
            fr[dname] = {"tendon": who,
                         "angle_deg": E(ang, "deg", "[derived: first zero tension turning from neutral, scanned at 0.002 deg and bisected]", nd=5),
                         "moment_nm": E(mom, "N m", "[derived: the holding moment at that angle]", nd=3),
                         "moment_nm_e_0_7": E(res[0.7][1], "N m", "[derived: the same at 0.7 x the rope modulus]", nd=3),
                         "moment_nm_e_1_3": E(res[1.3][1], "N m", "[derived: the same at 1.3 x the rope modulus]", nd=3)}
        frows.append(fr)

    # ---- the pivot: r_p f_zone from round 2's pivot function at the laid-out geometry, and the A1 friction moment
    rp = lay["pivot"]["r_p"]["value"]
    lvr = next(x for x in L.lvls_() if x["level"] == LEVEL)
    bs = L.sl.body_sections()[LEVEL]
    peak = bom["test_plan"]["peak_squeeze_by_level_n"][LEVEL]
    rec = L.pivot_level(lvr, rp, squeeze, peak, bs, {}, {})
    fz = rec["f_zone"]
    rpfz = rp * fz
    mus = bom["test_plan"]["mu_range"]
    a1 = [mu * squeeze * rpfz / 1000.0 for mu in mus]
    fric = {
        "model": "round 2's leadcheck.pivot_level: friction moment = mu x squeeze x r_p x f_zone, f_zone = 2 (cos b_bore - cos b_rim) / (sin^2 b_rim - sin^2 b_bore)",
        "r_p_mm": E(rp, "mm", "data/spine_bench/l45_layout.json#/pivot/r_p"),
        "bore_mm": E(L.PIV["bore_mm"], "mm", src(TARGETS, "r2", "leadcheck", "pivot_custom", "bore_mm")),
        "tilt_need_deg": E(rec["tilt_need_pretilted_deg"], "deg", "[derived: leadcheck.tilt_need on round 3's L4/5 range, 12.7449 / 1.9551 / 4.3 deg]"),
        "f_zone": E(fz, "-", "[derived: leadcheck.pivot_level at r_p 12, bore 14 and the tilt need]", nd=6),
        "rp_f_zone_mm": E(rpfz, "mm", "[derived: r_p x f_zone]"),
        "expected_rp_f_zone_mm": E(EXPECTED_RP_FZONE_MM, "mm", "[source: spine pivot CAD brief 1, T3; adr-0056 A1]"),
        "matches_expected": bool(abs(rpfz - EXPECTED_RP_FZONE_MM) < 0.05),
        "expected_note": ("30.9 = 14 mm x 2.2072, round 2's chosen r_p 14 at its largest f_zone (T9/10), carried by leadcheck.pivot_friction_params; "
                          "at r_p 12 the column's largest f_zone is T9/10's 2.3465 (28.16 mm) and L4/5's is the value above"),
        "squeeze_n": E(squeeze, "N", src(DETAIL, "headline", "new_rule_j6", "standing_squeeze_n")),
        "mu": E(mus, "-", src(BOM, "test_plan", "mu_range")),
        "a1_moment_nm_mu_0_15": E(a1[0], "N m", "[derived: mu 0.15 x squeeze x rp_f_zone]", nd=3),
        "a1_moment_nm_mu_0_22": E(a1[1], "N m", "[derived: mu 0.22 x squeeze x rp_f_zone]", nd=3),
        "expected_a1_nm": E(list(EXPECTED_A1_NM), "N m", "[source: spine pivot CAD brief 1, T3; adr-0056 A1]"),
        "moments_match_expected": bool(abs(a1[0] - EXPECTED_A1_NM[0]) < 0.05 and abs(a1[1] - EXPECTED_A1_NM[1]) < 0.05),
        "round_3_expected_nm": E(bom["test_plan"]["friction_torque_expected_nm"], "N m", src(BOM, "test_plan", "friction_torque_expected_nm")),
        "round_3_rule": bom["test_plan"]["friction_rule"],
        "mu_read_low_if_30_9_used": E(EXPECTED_RP_FZONE_MM / rpfz, "-",
                                      "[derived: a measured moment read as mu = M / (squeeze x 30.9 mm) gives the true mu times rp_f_zone / 30.9; this is the inverse]"),
    }

    # ---- the cup under the dome
    pv = lay["pivot"]
    rb = pv["bore_d"]["value"] / 2
    zb = pv["bore_edge_below_centre"]["value"]
    zc = pv["cup_bottom_below_centre"]["value"]
    r_rim = pv["r_rim"]["value"]
    wall_axis = zc - zb
    wall_normal = wall_axis * rp / zb
    rho = np.linspace(rb, r_rim, 4001)
    h = zc - np.sqrt(rp ** 2 - rho ** 2)
    dA = 2 * math.pi * rho
    area_c = float(np.trapezoid(dA, rho))
    inv = float(np.trapezoid(dA / h, rho))
    h_harm = area_c / inv
    cup = {"along_axis_at_bore_edge_mm": E(wall_axis, "mm", "[derived: cup bottom below the centre - bore edge below the centre, layout pivot]"),
           "along_normal_at_bore_edge_mm": E(wall_normal, "mm", "[derived: along the sphere's normal at the bore edge, wall x r_p / bore-edge depth]"),
           "along_axis_at_rim_mm": E(float(h[-1]), "mm", "[derived: cup bottom below the centre - sqrt(r_p^2 - r_rim^2)]"),
           "harmonic_mean_mm": E(h_harm, "mm", "[derived: projected contact area / integral of dA / h over the bore edge to the rim]")}

    # ---- 7-day preload loss
    e_cup = mat["materials"]["pet_p_tx"]["props"]["tensile_modulus_mpa"]["value"]
    verdict = next(i for i, r in enumerate(mat["pivot_cup_verdict"]) if r.get("material", r.get("key", "")).startswith("pet_p"))
    allow = mat["pivot_cup_verdict"][verdict]["long_term_allow_mpa"]
    p_mean = squeeze / area_c
    eps_total = 0.01 * p_mean / allow
    eps_el = p_mean / e_cup
    eps_cr = eps_total - eps_el
    delta = eps_cr * h_harm
    kc = e_cup * inv
    kt = 0.0
    for t in TENDONS:
        span = lv1.a[t] - lv1.b[t]
        c = span[1] / np.linalg.norm(span)
        kt += lv1.k[t] * c ** 2
    loss = delta * kt * kc / (kt + kc)
    n_pom = mat["k_pom"]["n_creep"]
    t_ratio = (HOURS_7_DAYS / HOURS_CRITERION) ** n_pom
    eps_cr_7 = max(eps_total * t_ratio - eps_el, 0.0)
    loss_7 = eps_cr_7 * h_harm * kt * kc / (kt + kc)
    creep = {
        "model": ("cup creep delta = creep strain x the cup's harmonic-mean thickness (a rigid dome sinks uniformly); the tendons and the cup in a loop "
                  "give back loss = delta K_t K_c / (K_t + K_c); K_t = sum k_i c_i^2, c_i the free span's component along the disc normal; "
                  "K_c = E_cup x integral dA / h. Rope relaxation, cable bedding-in (round 2: unsourced), swage and seat settling and printed-bone creep under "
                  "the seats are not modelled and all add loss"),
        "sourced_creep_curve": False,
        "sourced_creep_note": "no PET-P (Ertalyte TX) creep curve is in the package: materials.json carries only the [design] long-term criterion and a borrowed allowable",
        "criterion": mat["criteria"]["long_term"],
        "long_term_allow_mpa": E(allow, "MPa", src(MATERIALS, "pivot_cup_verdict", verdict, "long_term_allow_mpa") + " (borrowed: ISO 604 1 % x K_POM, round 3)"),
        "cup_modulus_mpa": E(e_cup, "MPa", src(MATERIALS, "materials", "pet_p_tx", "props", "tensile_modulus_mpa", "value") + " (tensile, used in compression: [design])"),
        "mean_pressure_mpa": E(p_mean, "MPa", "[derived: squeeze / projected contact area, bore edge to rim]"),
        "cup_harmonic_thickness_mm": E(h_harm, "mm", "[derived: cup_wall.harmonic_mean_mm]"),
        "total_strain_bound": E(eps_total, "-", "[design: the criterion's 1 % at the allowable, scaled linearly to the mean pressure, at 10^4 h]", nd=6),
        "elastic_strain": E(eps_el, "-", "[derived: mean pressure / cup modulus]", nd=6),
        "creep_strain_bound": E(eps_cr, "-", "[design: total strain bound - elastic strain]", nd=6),
        "creep_bound_mm": E(delta, "mm", "[design: creep strain bound x harmonic thickness]", nd=5),
        "tendon_axial_stiffness_n_per_mm": E(kt, "N/mm", "[derived: sum k_i c_i^2 at the rope modulus]", nd=1),
        "cup_stiffness_n_per_mm": E(kc, "N/mm", "[derived: cup modulus x integral dA / h]", nd=1),
        "loss_bound_n": E(loss, "N", "[design: creep_bound x K_t K_c / (K_t + K_c)]", nd=2),
        "loss_bound_fraction": E(loss / squeeze, "-", "[design: loss bound / standing squeeze; 10^4 h bound used for 7 days]", nd=4),
        "b5_limit_fraction": E(B5_LOSS_LIMIT, "-", "[source: adr-0056 D6 B5]"),
        "bound_exceeds_b5": bool(loss / squeeze > B5_LOSS_LIMIT),
        "estimate_7_day_borrowed_fraction": E(loss_7 / squeeze, "-",
                                              f"[derived: total strain scaled by (168 / 10^4)^n with POM-C's n {n_pom} ({src(MATERIALS, 'k_pom', 'n_creep')}), borrowed, not PET-P's]", nd=4),
        "loss_bound_fraction_e_0_7": E(delta * 0.7 * kt * kc / (0.7 * kt + kc) / squeeze, "-", "[design: the bound at 0.7 x the rope modulus]", nd=4),
        "loss_bound_fraction_e_1_3": E(delta * 1.3 * kt * kc / (1.3 * kt + kc) / squeeze, "-", "[design: the bound at 1.3 x the rope modulus]", nd=4),
    }

    return {"schema": SCHEMA, "generated_by": "analysis/spine_pivot_predict.py", "inputs": "sha256:" + inputs_hash(root),
            "input_files": input_files(root), "level": LEVEL,
            "frame": "the bench frame of data/spine_bench/l45_layout.json; forward positive turns L4's front down (about -z), side positive bends right (about +x)",
            "for": "adr-0056 D5 (b): predictions D6 tests against",
            "tendons": tend,
            "stiffness": {"model": "the fixture's holding moment about the pivot from the six tendons, stops not touching, frictionless rigid pivot", "rows": srows},
            "first_slack": {"model": "turning from the layout's neutral, the first tendon whose tension reaches zero; the moment is the holding moment there", "rows": frows},
            "friction": fric, "cup_wall": cup, "preload_loss_7_day": creep,
            "not_predicted": {"cad_mass": "the article's CAD mass waits for the solids Joe models in the Freyja L45 Bench document (Part B)"}}


def render(result: dict) -> str:
    return json.dumps(result, indent=1, sort_keys=True, default=LY._default) + "\n"


def main(argv) -> int:
    if argv:
        print("usage: analysis/spine_pivot_predict.py", file=sys.stderr)
        return 2
    out = ROOT / OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(build(ROOT)))
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    from testkit import attest  # the run attests what it wrote, for the rebuild test (test economy brief 1, T12)
    sys.exit(attest.cli(main, __file__))
