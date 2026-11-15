"""The three families as configurations of one generic builder: a three-joint chain about the HJC with a bearing station per joint, one drive per joint, and a
star of members per level from that level's root (the body anchor, or the shaft of the joint above it) to every housing and actuator it carries.

Families (memo 1 states the reasoning for each):
  A  Joe's earlier concept as a family: a1 in the transverse plane at psi from anterior toward medial (45 nominal: anteromedial), a2 the transverse normal, a3 the rotation
     axis. M1 (pelvis) drives J2 and M2 (on link 2, which rides with the thigh in flexion and adduction) drives J1, each cable crossing the other joint over an idler coaxial
     with it: both actuators move both axes (the 45/45 differential), coupling E[t, m] = +-r_idler / R_drum, the sign set by the routing (figure-8 or open).
  B  serial, the model's own axis order (flexion, adduction, rotation): each actuator on the proximal side of its joint, coaxial with it or driving a drum on it by cable.
  C  thigh-borne serial (mine): the same axes as B, both AKH70 on link 2 below the hip, the flexion drive crossing the adduction joint over an idler (coupled); the pelvis
     carries only the first bearing station and the flexion drum.

Discrete choices are integer genes (scipy's `integrality`): the actuator variant, the bearing row of each joint, coaxial or cable mode (B), which side of the pulley plane
the motor body lies, the crossing signs and the routing.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import yaml

from . import candidate as cd
from . import kinematics, paths

PELVIS_ANCHOR = (-15.0, -70.0, -50.0)     # [design] pelvis model frame: the posterior right pelvis behind spine modules 1 and 2 (skin depth > 15 mm, asserted by test); where a pelvis torque box (not modelled) would take the load
THIGH_ANCHOR = (15.0, -10.0, -200.0)      # [design] thigh model frame: on the thigh's section centre line 200 mm below the HJC; the thigh member runs along the thigh axis from here
PART_CLEARANCE_MM = 2.0                   # [design] rigid part to rigid part, and cables: machining and assembly slack at this scale, not a deflection allowance (loads are not modelled)
SHAFT_WALL_MM = 3.0                       # [design] hollow shafts at the minimum wall
FLANGE_MM = 1.0                           # [design] the side flange of a capstan, drum or idler, each side


@lru_cache(maxsize=1)
def catalog() -> dict:
    return yaml.safe_load(paths.CATALOG.read_text(encoding="utf-8"))


def actuator(aid):
    return next(a for a in catalog()["actuators"] if a["id"] == aid)


def bearings():
    return catalog()["bearings"]


@dataclass
class Param:
    name: str
    lo: float
    hi: float
    integer: bool = False


def _basis(a):
    ref = np.array([0.0, 0.0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(a, ref)
    e1 /= np.linalg.norm(e1)
    return e1, np.cross(a, e1)


def _tangents(c1, r1, c2, r2, n):
    """The two external tangent segments of coplanar circles (centres c1, c2, radii r1, r2, plane normal n): (p1, p2) pairs."""
    d = c2 - c1
    L = max(float(np.linalg.norm(d)), abs(r2 - r1) + 1e-6)
    u = d / max(np.linalg.norm(d), 1e-9)
    v = np.cross(n, u)
    k = (r2 - r1) / L
    out = []
    for sgn in (1.0, -1.0):
        nn = k * u + sgn * np.sqrt(max(0.0, 1 - k * k)) * v
        out.append((c1 - r1 * nn, c2 - r2 * nn))
    return out


# ---- the generic chain ----------------------------------------------------------------------------------------------------------------------------------------------

@dataclass
class Drive:
    name: str
    target: int            # physical joint index 0..2 (joint k connects level k and k+1)
    level: int             # the level carrying the actuator
    variants: tuple        # catalog ids allowed
    coax_allowed: bool = False


FAMILIES = {
    "A": {"axes": "transverse", "drives": [Drive("M2", 0, 2, ("AKH70-48", "AKH70-16")), Drive("M1", 1, 0, ("AKH70-48", "AKH70-16")),
                                           Drive("MR", 2, 2, ("AK70-10", "AK80-9", "AKH70-16"))]},
    "B": {"axes": "model", "drives": [Drive("MF", 0, 0, ("AKH70-48", "AKH70-16"), True), Drive("MA", 1, 1, ("AKH70-48", "AKH70-16"), True),
                                      Drive("MR", 2, 2, ("AK70-10", "AK80-9", "AKH70-16"), True)]},
    "C": {"axes": "model", "drives": [Drive("MF", 0, 2, ("AKH70-48", "AKH70-16")), Drive("MA", 1, 2, ("AKH70-48", "AKH70-16")),
                                      Drive("MR", 2, 3, ("AK70-10", "AK80-9", "AKH70-16"))]},
}


def crossing(d: Drive):
    """(drum level, crossed joint or None) of a drive: the drum sits on the far side of the target joint from the actuator."""
    if d.level <= d.target:
        drum_level, crossed = d.target + 1, list(range(d.level, d.target))
    else:
        drum_level, crossed = d.target, list(range(d.target + 1, d.level))
    if len(crossed) > 1:
        raise ValueError(f"{d.name}: crosses {len(crossed)} joints; one is supported")
    return drum_level, (crossed[0] if crossed else None)


def params(family: str) -> list:
    f = FAMILIES[family]
    nb = len(bearings())
    P = []
    if f["axes"] == "transverse":
        P.append(Param("psi_deg", 30.0, 60.0))
    for k in range(3):
        P += [Param(f"j{k}_bearing", 0, nb - 1, True), Param(f"j{k}_s_mm", -90.0, 90.0), Param(f"j{k}_wall_mm", 2.0, 8.0)]
    P += [Param("member_r_mm", 6.0, 15.0), Param("member_wall_mm", 2.0, 6.0)]
    for d in f["drives"]:
        n = d.name
        _, m = crossing(d)
        P += [Param(f"{n}_variant", 0, len(d.variants) - 1, True)]
        if d.coax_allowed:
            P.append(Param(f"{n}_cable", 0, 1, True))
        P += [Param(f"{n}_rho_mm", 40.0, 180.0), Param(f"{n}_phi_deg", 0.0, 360.0), Param(f"{n}_side", 0, 1, True),
              Param(f"{n}_rc_mm", 18.0, 40.0), Param(f"{n}_R_mm", 20.0, 80.0)]
        if m is None:
            P.append(Param(f"{n}_s_mm", -90.0, 90.0))
        else:
            P += [Param(f"{n}_ri_mm", 18.0, 60.0), Param(f"{n}_sig1", 0, 1, True), Param(f"{n}_sig2", 0, 1, True), Param(f"{n}_routing", 0, 1, True)]
    return P


def decode(family: str, x) -> dict:
    out = {}
    for p, v in zip(params(family), x):
        out[p.name] = int(round(float(np.clip(v, p.lo, p.hi)))) if p.integer else float(np.clip(v, p.lo, p.hi))
    return out


def axes_of(family: str, q: dict, kin) -> np.ndarray:
    return kinematics.transverse_axes(q["psi_deg"], kin) if FAMILIES[family]["axes"] == "transverse" else kin.model_axes


def build(family: str, x, kin) -> cd.Candidate:
    q = decode(family, x)
    cat = catalog()
    cable = cat["transmission"]["cable"]
    dc, pitch = cable["diameter_mm"], cable["pitch_factor"] * cable["diameter_mm"]
    rho_al = cat["materials"]["aluminium"]["density_g_cm3"] * 1e-6          # kg/mm3
    fill = cat["materials"]["structure_fill"]
    hjc = kin.hjc
    A = axes_of(family, q, kin)
    chain = kin.chain(A)
    parts, limits, joins = [], [], set()
    E = np.eye(3)
    acts = []
    axis_items = {k: [] for k in range(3)}         # (lo, hi) axial extents of the coaxial pieces on each axis, for the shaft
    join = lambda a, b: joins.add(frozenset((a, b)))

    # bearing stations
    rows, hous = {}, {}
    for k in range(3):
        b = bearings()[q[f"j{k}_bearing"]]
        nrow = 1 if b["id"].endswith("-DB") else 2
        w = q[f"j{k}_wall_mm"]
        width = nrow * b["B"] + w
        s = q[f"j{k}_s_mm"]
        name = f"J{k + 1}_housing"
        vol = np.pi / 4 * ((b["D"] + 2 * w) ** 2 - b["D"] ** 2) * nrow * b["B"] + np.pi / 4 * (b["D"] + 2 * w) ** 2 * w
        parts.append(cd.Part(name=name, level=k, shape={"type": "cylinder", "diameter": b["D"] + 2 * w, "length": width}, R=cd.rot_z_to(A[k]), t=hjc + s * A[k],
                             clearance_mm=PART_CLEARANCE_MM, role="housing", wall_mm=w, mass_kg=vol * rho_al + nrow * b["mass_kg"],
                             note=f"{nrow} x {b['id']} ({b['series']}), C {nrow * b['C_kN'] if nrow == 2 else b['C_kN']} kN"))
        rows[k] = (b, nrow)
        hous[k] = name
        axis_items[k].append((s - width / 2, s + width / 2))

    # drives
    for d in FAMILIES[family]["drives"]:
        n = d.name
        spec = actuator(d.variants[q[f"{n}_variant"]])
        drum_level, m = crossing(d)
        t = d.target
        coax = d.coax_allowed and q.get(f"{n}_cable", 1) == 0
        if coax:
            s = q[f"{n}_s_mm"]
            parts.append(cd.Part(name=f"{n}_actuator", level=d.level, shape={"type": "cylinder", "diameter": spec["diameter_mm"], "length": spec["length_mm"]},
                                 R=cd.rot_z_to(A[t]), t=hjc + s * A[t], clearance_mm=PART_CLEARANCE_MM, role="actuator", mass_kg=spec["mass_kg"], note=spec["id"]))
            axis_items[t].append((s - spec["length_mm"] / 2, s + spec["length_mm"] / 2))
            join(f"{n}_actuator", f"J{t + 1}_shaft")
            acts.append({"name": n, "catalog": spec["id"], "peak_nm": spec["peak_nm"], "ratio": 1.0, "joint": t, "coupled_to": None, "mode": "coaxial"})
            continue
        rc, R = q[f"{n}_rc_mm"], q[f"{n}_R_mm"]
        drum_r = R
        if m is None:
            af, sf, r1 = A[t], q[f"{n}_s_mm"], R
            p_cap = chain.p_deg[:, t] * R / rc
        else:
            ri = q[f"{n}_ri_mm"]
            sig1 = 1.0 if q[f"{n}_sig1"] else -1.0
            sig2 = 1.0 if q[f"{n}_sig2"] else -1.0
            route = 1.0 if q[f"{n}_routing"] else -1.0                  # 1: open, -1: figure-8 (the sign of the coupling)
            af, sf, r1 = A[m], sig1 * R, ri
            E[t, m] = route * ri / R
            p_cap = (chain.p_deg[:, t] * R + route * ri * chain.p_deg[:, m]) / rc
            # idler on the crossed axis, tangent to the drum at the crossing point (memo 1: the cable passes from one to the other with no free span)
            iw = 4 * pitch + 2 * FLANGE_MM
            parts.append(cd.Part(name=f"{n}_idler", level=d.level if d.level in (m, m + 1) else m, shape={"type": "cylinder", "radius": ri + dc, "length": iw},
                                 R=cd.rot_z_to(A[m]), t=hjc + sf * A[m], clearance_mm=PART_CLEARANCE_MM, role="idler", mass_kg=np.pi * (ri + dc) ** 2 * iw * fill * rho_al))
            axis_items[m].append((sf - iw / 2, sf + iw / 2))
            join(f"{n}_idler", f"J{m + 1}_shaft")
            join(f"{n}_idler", f"{n}_drum")
            limits.append(cd.Limit("transmission", f"{n} idler D/d", 2 * ri / dc, cable["D_over_d_min"], dc, "Loos & Co 7x19 table, D/d about 24"))
        # drum on the target axis
        drum_s = sig2 * q[f"{n}_ri_mm"] if m is not None else q[f"{n}_s_mm"]
        rng_t = chain.range_deg(t)
        dw = 2 * (rng_t / 360.0 + 0.5) * pitch + 2 * FLANGE_MM
        parts.append(cd.Part(name=f"{n}_drum", level=drum_level, shape={"type": "cylinder", "radius": drum_r + dc, "length": dw}, R=cd.rot_z_to(A[t]), t=hjc + drum_s * A[t],
                             clearance_mm=PART_CLEARANCE_MM, role="drum", mass_kg=np.pi * (drum_r + dc) ** 2 * dw * fill * rho_al))
        axis_items[t].append((drum_s - dw / 2, drum_s + dw / 2))
        join(f"{n}_drum", f"J{t + 1}_shaft")
        if drum_level == t:
            # fixed to the housing's side of its joint: a hub on the axis carries it to the housing (around the shaft, which is the other level's)
            b_t, nrow_t = rows[t]
            s_h, w_t = q[f"j{t}_s_mm"], q[f"j{t}_wall_mm"]
            lo, hi = sorted((drum_s, s_h))
            hub_d = b_t["d"] + 2 * w_t
            parts.append(cd.Part(name=f"{n}_hub", level=t, shape={"type": "cylinder", "diameter": hub_d, "length": max(hi - lo, 1.0)}, R=cd.rot_z_to(A[t]),
                                 t=hjc + (lo + hi) / 2 * A[t], clearance_mm=PART_CLEARANCE_MM, role="housing", wall_mm=w_t,
                                 mass_kg=np.pi / 4 * (hub_d ** 2 - b_t["d"] ** 2) * max(hi - lo, 1.0) * rho_al))
            for o in (f"{n}_drum", hous[t], f"J{t + 1}_shaft"):
                join(f"{n}_hub", o)
        # capstan and actuator, parallel to the first pulley's axis, in its plane
        e1, e2 = _basis(af)
        ph = np.radians(q[f"{n}_phi_deg"])
        cpl = hjc + sf * af
        cc = cpl + q[f"{n}_rho_mm"] * (np.cos(ph) * e1 + np.sin(ph) * e2)
        turns = float(np.ptp(p_cap)) / 360.0 + cable["dead_wraps"]
        cw = turns * pitch + 2 * FLANGE_MM
        side = 1.0 if q[f"{n}_side"] else -1.0
        parts.append(cd.Part(name=f"{n}_capstan", level=d.level, shape={"type": "cylinder", "radius": rc + dc, "length": cw}, R=cd.rot_z_to(af), t=cc,
                             clearance_mm=PART_CLEARANCE_MM, role="capstan", mass_kg=np.pi * (rc + dc) ** 2 * cw * fill * rho_al))
        ac = cc + side * af * (cw / 2 + spec["length_mm"] / 2)      # the capstan bolts to the output face; the drawing's 1 mm step is read as inside the 81.5 mm (reading error ~1 mm)
        parts.append(cd.Part(name=f"{n}_actuator", level=d.level, shape={"type": "cylinder", "diameter": spec["diameter_mm"], "length": spec["length_mm"]}, R=cd.rot_z_to(af), t=ac,
                             clearance_mm=PART_CLEARANCE_MM, role="actuator", mass_kg=spec["mass_kg"], note=spec["id"]))
        join(f"{n}_capstan", f"{n}_actuator")
        for i, (p1, p2) in enumerate(_tangents(cc, rc, cpl, r1, af)):
            sp = cd.segment_part(f"{n}_span{i}", d.level, p1, p2, dc / 2, PART_CLEARANCE_MM, "cable", kind="flexible")
            parts.append(sp)
            join(sp.name, f"{n}_capstan")
            join(sp.name, f"{n}_idler" if m is not None else f"{n}_drum")
        ratio = R / rc
        limits += [cd.Limit("transmission", f"{n} ratio R/r", ratio, 1.0, rc, "brief: torque ratio at least 1, no speed-up stage"),
                   cd.Limit("transmission", f"{n} capstan D/d", 2 * rc / dc, cable["D_over_d_min"], dc, "Loos & Co 7x19 table, D/d about 24"),
                   cd.Limit("transmission", f"{n} drum D/d", 2 * R / dc, cable["D_over_d_min"], dc, "Loos & Co 7x19 table, D/d about 24"),
                   cd.Limit("transmission", f"{n} span geometry", q[f"{n}_rho_mm"], rc + r1 + 2 * dc, 1.0, "[design] the capstan and the first pulley must not overlap: centre distance above the sum of radii"),
                   cd.Limit("rom", f"{n} drum travel", cat["transmission"]["drum_usable_wrap_deg"], rng_t, np.pi / 180 * R, "[design] usable wrap of a full drum")]
        acts.append({"name": n, "catalog": spec["id"], "peak_nm": spec["peak_nm"], "ratio": ratio, "joint": t, "coupled_to": m, "mode": "cable"})

    # shafts: the distal level's journal on each axis, spanning every coaxial piece and its exit point
    rm, mw = q["member_r_mm"], q["member_wall_mm"]
    roots = {}
    for k in range(3):
        b, nrow = rows[k]
        s = q[f"j{k}_s_mm"]
        w_h = nrow * b["B"] + q[f"j{k}_wall_mm"]
        ex = 1.0 if s >= 0 else -1.0
        exit_s = s + ex * (w_h / 2 + rm + PART_CLEARANCE_MM)
        lo = min([e[0] for e in axis_items[k]] + [exit_s])
        hi = max([e[1] for e in axis_items[k]] + [exit_s])
        L = hi - lo
        parts.append(cd.Part(name=f"J{k + 1}_shaft", level=k + 1, shape={"type": "cylinder", "diameter": b["d"], "length": L}, R=cd.rot_z_to(A[k]), t=hjc + (lo + hi) / 2 * A[k],
                             clearance_mm=PART_CLEARANCE_MM, role="shaft",
                             mass_kg=np.pi / 4 * (b["d"] ** 2 - max(0.0, b["d"] - 2 * SHAFT_WALL_MM) ** 2) * L * rho_al))
        join(f"J{k + 1}_shaft", hous[k])
        roots[k + 1] = (f"J{k + 1}_shaft", hjc + exit_s * A[k])
    roots[0] = (None, np.asarray(PELVIS_ANCHOR, float))
    thigh_anchor = hjc + np.asarray(THIGH_ANCHOR, float)

    # members: a star per level from its root
    for lev in range(4):
        root_part, root_pt = roots[lev] if lev < 3 else (None, thigh_anchor)
        nodes = [(hous[lev], parts_by(parts, hous[lev]).t)] if lev < 3 else [(roots[3][0], roots[3][1])]
        nodes += [(p.name, p.t) for p in parts if p.level == lev and p.role == "actuator"]
        names = []
        for node, pt in nodes:
            nm = f"L{lev}_member_{node}"
            mp = cd.segment_part(nm, lev, root_pt, pt, rm, PART_CLEARANCE_MM, "member", wall_mm=mw)
            L = mp.shape["length"]
            mp.mass_kg = np.pi / 4 * ((2 * rm) ** 2 - max(0.0, 2 * rm - 2 * mw) ** 2) * L * rho_al
            parts.append(mp)
            join(nm, node)
            if root_part:
                join(nm, root_part)
            for o in names:
                join(nm, o)
            names.append(nm)
    # actuators driving a joint through the shaft they sit on, and coaxial pieces through their shaft, are joined above; record the coupling
    coupled = not np.allclose(E, np.eye(3))
    c = cd.Candidate(parts=parts, axes=A, joins=joins, limits=limits, coupling=E if coupled else None, actuators=acts, family=family, params=q,
                     meta={"bearings": {f"J{k + 1}": {"id": rows[k][0]["id"], "rows": rows[k][1], "C_kN": rows[k][0]["C_kN"], "C0_kN": rows[k][0]["C0_kN"],
                                                       "unsourced": bool(rows[k][0].get("unsourced"))} for k in range(3)},
                           "anchors": {"pelvis_model_mm": list(PELVIS_ANCHOR), "thigh_model_mm": list(THIGH_ANCHOR)}})
    return c


def parts_by(parts, name):
    return next(p for p in parts if p.name == name)


# ---- reported quantities -----------------------------------------------------------------------------------------------------------------------------------------

def reported(c: cd.Candidate, kin) -> dict:
    """Mass, each model DOF's peak torque capacity at the worst point of the sweep, and the bearings' ratings."""
    chain = kin.chain(c.axes)
    E = c.coupling if c.coupling is not None else np.eye(3)
    Cm = np.zeros((3, 3))
    peaks = np.zeros(3)
    for a in c.actuators:
        Cm[a["joint"], a["joint"]] = 1.0 / a["ratio"]
        peaks[a["joint"]] = a["peak_nm"]
    J = chain.M @ np.linalg.inv(E) @ Cm                     # model joint rates per actuator rate
    with np.errstate(divide="ignore"):
        cap = np.where(np.abs(J) > 1e-9, peaks[None, None, :] / np.abs(J), np.inf).min(axis=2)    # (S, dof)
    return {"mass_kg": float(sum(p.mass_kg for p in c.parts)), "actuator_mass_kg": float(sum(p.mass_kg for p in c.parts if p.role == "actuator")),
            "torque_capacity_nm": {n: float(cap[:, i].min()) for i, n in enumerate(kin.joint_names)}, "bearings": c.meta.get("bearings", {}),
            "actuators": c.actuators}
