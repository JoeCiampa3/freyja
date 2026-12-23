"""spineloads.py (dg-015): the rows of adr-0009 D4 for the spine base's two bend drives, for a cable stage and for a screw lying along a
tangent of a small arc on the shaft ("tangent screw").

Demand at the shaft, cables at Joe's settled places (memo 147, drive pulleys kept large; the fact sheet helper-notes/spine-drive.md,
section 3.2, with its sources):
    forward-back  rated 294.2 N m (the governing bend x 1.5 with pivot friction at its worst), hold 143.4 N m (payload, lean 90),
                  everyday brisk bend 175.8 N m, peak speed 1.98 rad/s, stroke +49.3 / -17.1 deg
    side          rated 187.3 N m, hold 72.4 N m, everyday 102.6 N m, 0.855 rad/s, +/-22.5 deg
Rule set R1 (in force): the rated torque against T_rep inside the unit's torque and speed boundary, the same against T_mom, and the hold
x 1.25 against T_cont (decisions/0049 D2: a hold is a continuous case). The motion is a bend over the whole stroke in 1 s on a minimum-jerk
profile, the rated torque held against it the whole way and the motor doing the work (the conservative sign).

A tangent screw: carriage force = torque / arc radius, the same at every angle; motor turns per shaft radian = arc radius x 2 pi / lead x
the belt's ratio. Efficiencies [design]: screw 0.90, toothed belt 0.95, cable stage 0.95 (memo 137 C20).
Screw: Steinmeyer 1416, 16 mm, 4 mm lead, Ca 8900 N, C0a 11400 N (dg-002-knee package/sources.md, read there through a fetch summary).
No screw of a finer lead has a rating in the project's sources: for leads of 2.5 and 2 mm the rows give the load rows and the ratings such
a screw would need, not a life.

Run from the repo root: python experiments/dg-015-hips-spine-base/package/scripts/spineloads.py
Writes package/data/spine_drives.json.
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
sys.path.insert(0, str(PKG / "vendor/dg-001-hip-arch"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hiparch import catalog, curves, rows  # noqa: E402
import hiploads as hl  # noqa: E402  (sets the catalog's paths)

AXES = {
    "forward-back": {"rated": 294.2, "hold": 143.4, "everyday": 175.8, "speed": 1.98, "stroke_deg": 49.3 + 17.1, "tendon_pull_n": 7137.0},
    "side": {"rated": 187.3, "hold": 72.4, "everyday": 102.6, "speed": 0.855, "stroke_deg": 45.0, "tendon_pull_n": 5617.0},
}
ETA_SCREW, ETA_BELT, ETA_CABLE = 0.90, 0.95, 0.95
SCREW = {"lead_mm": 4.0, "Ca_N": 8900.0, "C0a_N": 11400.0}
CABLE_BREAK_N = 7829.0            # 3.18 mm 7x19 steel (Loos, through dg-012's fetch summary)
BENDS_YEAR = 73000                # Joe's goal for a cable: a change once a year at 200 bends a day (project memory, 2026-12-23)


def bend(speed, n=400):
    """A 1 s minimum-jerk bend each way: the shaft's speed, scaled so that its peak is `speed`."""
    s = np.linspace(0, 1, n)
    v = 30 * s ** 2 * (1 - s) ** 2
    return np.concatenate([v, -v]) / v.max() * speed


def score(unit, k, G, eta, ax):
    """Rows for k motors of `unit` on one drive whose motor turns G times the shaft."""
    u = catalog.gang(unit, k) if k > 1 else unit
    w = bend(ax["speed"]) * G
    t = np.sign(w) * ax["rated"] / 1.5 / (G * eta)                 # unit_rows multiplies by 1.5 itself
    t = np.where(t == 0, ax["rated"] / 1.5 / (G * eta), t)
    r = rows.unit_rows(u, t[None, :], w[None, :], np.array([1.0]))
    hold = rows.FACTORS["thermal"] * ax["hold"] / (G * eta) / u.t_cont
    out = {"rated_against_T_rep_in_the_speed_boundary": r["u_envelope"], "rated_against_T_mom": r["u_tail_boundary"], "hold_against_T_cont": hold,
           "motor_rpm_peak": ax["speed"] * G * 60 / (2 * np.pi), "speed_share_of_no_load": r["u_speed"]}
    out["u"] = max(out["rated_against_T_rep_in_the_speed_boundary"], out["rated_against_T_mom"], out["hold_against_T_cont"])
    return {a: round(float(b), 3) for a, b in out.items()}


def tangent(ax, R_mm, belt, lead=None):
    """A tangent screw's gearing and what it asks of the screw. Life is counted only for the 4 mm lead, the one screw with a sourced
    rating; for any lead the dynamic rating a year of bends needs is given (L10 = (Ca / F)^3 x 1e6 turns at the everyday force)."""
    lead = SCREW["lead_mm"] if lead is None else lead
    G = R_mm / lead * 2 * np.pi * belt
    F = ax["rated"] / (R_mm * 1e-3)
    stroke = np.radians(ax["stroke_deg"]) * R_mm
    fm = ax["everyday"] / (R_mm * 1e-3)
    turns_a_year = BENDS_YEAR * 2 * stroke / lead
    out = {"lead_mm": lead, "carriage_force_rated_n": round(F), "stroke_mm": round(float(stroke), 1),
           "screw_dynamic_rating_needed_for_one_year_n": round(float(fm * (turns_a_year / 1e6) ** (1 / 3))),
           "screw_static_rating_needed_n": round(F),
           "band_as_three_3.18_cables_share": round(2 * F / (3 * CABLE_BREAK_N), 3), "cable_D_over_d": round(2 * R_mm / 3.18, 1),
           "shaft_bearing_load_n": {"pull opposing the tendons": round(abs(ax["tendon_pull_n"] - F)), "pull adding to them": round(ax["tendon_pull_n"] + F)}}
    if lead == SCREW["lead_mm"]:
        revs = (SCREW["Ca_N"] / fm) ** 3 * 1e6
        out.update({"screw_static_share": round(F / SCREW["C0a_N"], 3), "screw_life_bends": int(revs / (2 * stroke / lead)),
                    "screw_life_years_at_200_a_day": round(revs / (2 * stroke / lead) / BENDS_YEAR, 1)})
    return G, out


def main() -> int:
    doc = {"schema": "dg-015-spine-drives/1", "generated_by": "experiments/dg-015-hips-spine-base/package/scripts/spineloads.py",
           "axes": AXES, "eta": {"screw": ETA_SCREW, "belt": ETA_BELT, "cable": ETA_CABLE}, "screw": SCREW, "drives": {}}
    for volts in (48.0, 43.2):
        ake = hl.slow(catalog.load(hl.AKE90, 48, "chart"), volts)
        akh = hl.slow(catalog.load("cubemars-akh70-48-v1-kv41", 48, "two_point"), volts)
        kits = {n: hl.slow(catalog.load(uid, 48, "two_point").with_trep(catalog.load(uid, 48, "two_point").t_pk, "adr-0046"), volts)
                for n, uid in (("RI85", hl.RI85), ("RO60 lite", hl.RO60))}
        d = doc["drives"][f"{volts:g} V"] = {}
        fe, sd = AXES["forward-back"], AXES["side"]
        for n in (4.0, 5.65):
            d[f"forward-back: AKE90-8, cable stage {n}:1"] = score(ake, 1, n, ETA_CABLE, fe)
        d["side: AKH70-48, cable stage 3:1"] = score(akh, 1, 3.0, ETA_CABLE, sd)
        for label, ax, R, cases in (("forward-back", fe, 50.0, (("RO60 lite", 2, 2.0), ("RO60 lite", 3, 1.5), ("RI85", 1, 1.5), ("RI85", 1, 1.0))),
                                    ("forward-back", fe, 40.0, (("RO60 lite", 2, 1.0), ("RO60 lite", 2, 2.5), ("RI85", 1, 1.0))),
                                    ("side", sd, 45.0, (("RO60 lite", 1, 2.0), ("RO60 lite", 2, 1.0), ("RI85", 1, 1.0))),
                                    ("side", sd, 35.0, (("RO60 lite", 1, 1.0), ("RO60 lite", 2, 1.0), ("RO60 lite", 1, 2.5)))):
            for kit, k, belt in cases:
                G, extra = tangent(ax, R, belt)
                key = f"{label}: tangent screw on a {R:g} mm arc, {k} x {kit}, belt {belt:g}:1"
                d[key] = {**score(kits[kit], k, G, ETA_SCREW * ETA_BELT, ax), "motor_turns_per_shaft_radian": round(float(G), 1), **extra}
        # the motor in line with the screw (no belt), by arc and lead: the form the fit search likes best
        for label, ax, Rs, cases in (("forward-back", fe, (36.0, 40.0, 50.0), (("RO60 lite", 2), ("RI85", 1))),
                                     ("side", sd, (30.0, 35.0, 45.0), (("RO60 lite", 1), ("RO60 lite", 2)))):
            for R, lead, (kit, k) in itertools.product(Rs, (4.0, 2.5, 2.0), cases):
                G, extra = tangent(ax, R, 1.0, lead)
                key = f"{label}: tangent screw on a {R:g} mm arc, {k} x {kit}, in line, lead {lead:g} mm"
                d[key] = {**score(kits[kit], k, G, ETA_SCREW, ax), "motor_turns_per_shaft_radian": round(float(G), 1), **extra}
    (PKG / "data/spine_drives.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    for v, d in doc["drives"].items():
        for k, r in d.items():
            print(f"{v:7s} {k:66s} u {r['u']:6.3f}  rep {r['rated_against_T_rep_in_the_speed_boundary']:6.3f} hold {r['hold_against_T_cont']:6.3f} rpm {r['motor_rpm_peak']:6.0f}"
                  + (f"  F {r['carriage_force_rated_n']} N, Ca for a year {r['screw_dynamic_rating_needed_for_one_year_n']} N"
                     + (f", life {r['screw_life_years_at_200_a_day']} y" if "screw_life_years_at_200_a_day" in r else "") if "carriage_force_rated_n" in r else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
