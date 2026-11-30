"""The loads of a segment's characterization (docs/briefs/ariadne/upper-arm-characterization-brief.md, Group L: T8 to T10, as amended by Amendments 2
and 3; adr-0045 D1, D3(c), D5; adr-0008 D2 to D7; adr-0025 D6(e), D7). Segment-generic in its reading: the segment, its proximal and distal joints and
the bodies beyond the distal joint come from the thread's derived documents (through `geometry.Segment`); masses, centres of mass, inertias and body
positions from the snapshot; the payloads, swing rows, BSIP spread, fall contact points, ratings and flags from the authored inputs file; the fall
cases from the segment's derived `fall_cases` and `fall_contacts` (adr-0045 D5(c)); every value through `Reader` (an address), and nothing under catalog/
(adr-0045 D1). The distal joint's hinge axis and its clinical factor are read from the joint's derived document (`hinge_axes`, Amendment 4 T10a), which
`fy thread build` writes from the model and the polarity file; nothing here reads the model.

Frames and conventions. Every vector is in the segment's right-side CAD frame (geometry.to_cad: x anterior, y proximal, z lateral), positions in mm,
forces in N, moments in N m. The model's zero pose: every joint at 0 degrees, the wrist held at 0 (brief decision 5 holds the shoulder fixed; nothing in
the brief poses the wrist). The interface frames have the segment's axes; their origins are the proximal joint centre and the distal node. A wrench at an
interface is the resultant of the loads on everything distal of it (gravity, inertia, a contact force), reduced to the interface origin and expressed in
its frame: the interface carries it.

Gravity is free over the sphere (brief decision 4), so the gravity wrench is linear in the unit direction g^: F = A_F g^, M = A_M g^. The maximum of a
component over the sphere is the norm of its row, of the magnitude the largest singular value (`sphere_max`), exact (G-L2 checks it by sampling).
"""
from __future__ import annotations

import math

import numpy as np

from .geometry import SIDE, Segment, _r, to_cad
from .reader import CharacterizationError, Reader

GRAVITY_ADDR = "data/shoulder/inputs/demand.yaml#/gravity/value"     # 9.81 m/s^2, the model's option (that brief's G3 checks it); read, not typed
FALL_ROOM = "data/falls/room.json"                                     # memo 59's stations and normals (adr-0045 D5(d))
FALL_ARC_INPUTS = "data/shoulder/inputs/fall_arc.yaml"                 # adr-0025 D7(a)'s direction families (memo 71 inputs)
FIB_SAMPLES = 2000                                                     # G-L2's sampled cross-check, the brief's minimum
TAU_STEPS = 200                                                        # the swing rows' time grid per stroke, with the peak-speed and peak-acceleration instants added
BAND_STEPS = 141                                                       # G-L4's moment band: points over the bar, ends included (the moment is |linear| in the offset)
LEDGER_DIRS = {"ant": (1.0, 0.0, 0.0), "med": (0.0, 1.0, 0.0), "post": (-1.0, 0.0, 0.0), "lat": (0.0, -1.0, 0.0)}   # the ledgers' hw_ rays at 0, 90, 180, 270
#                                                                       degrees from +x towards +y (y left: medial on the right; analysis/elbow_flexion_clearance.SIDES)
BAR_AXES = {"anteroposterior": (1.0, 0.0, 0.0)}                        # a bar's direction word as a CAD axis
TIE = 1e-3                                                             # N or N m: governing values this close are a tie (the output rounds to 4 decimals)
COMPONENTS = ("force_x", "force_y", "force_z", "moment_x", "moment_y", "moment_z", "force_magnitude", "moment_magnitude")
STATIC_CLAIM_PAYLOAD = "beyond the claim outside the loaded arc, whose bounds are unsourced (adr-0008 D2): the payload is claimed across Morrey's arc only"
STATIC_CLAIM_SELF = "self-weight, claimed across the whole travel (adr-0008 D2)"


# ---- closed forms ------------------------------------------------------------------------------------------------------------------------

def rotation(axis, angle_rad: float) -> np.ndarray:
    """Rodrigues: the right-handed rotation by `angle_rad` about the unit vector `axis`."""
    k = np.asarray(axis, float)
    k = k / np.linalg.norm(k)
    K = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    return np.eye(3) + math.sin(angle_rad) * K + (1.0 - math.cos(angle_rad)) * (K @ K)


def skew(c) -> np.ndarray:
    c = np.asarray(c, float)
    return np.array([[0.0, -c[2], c[1]], [c[2], 0.0, -c[0]], [-c[1], c[0], 0.0]])


def sphere_max(A):
    """For x = A u over unit u: the largest |x_k| per component (the row norms), the largest |x| (the largest singular value), and per component the
    maximising u (the unit row; zero for a zero row)."""
    A = np.asarray(A, float)
    comp = np.linalg.norm(A, axis=1)
    dirs = np.array([A[k] / comp[k] if comp[k] > 0 else np.zeros(3) for k in range(3)])
    return comp, float(np.linalg.svd(A, compute_uv=False)[0]), dirs


def fibonacci(n: int) -> np.ndarray:
    i = np.arange(n) + 0.5
    phi = np.arccos(1.0 - 2.0 * i / n)
    th = math.pi * (1.0 + 5.0 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], axis=1)


def minimum_jerk_constants() -> dict:
    """From s(tau) = 10 tau^3 - 15 tau^4 + 6 tau^5 (Flash and Hogan 1985): the peak of s' (at tau = 1/2) and of s'' (at the root of s''' in (0, 1/2))."""
    P = np.polynomial.Polynomial([0.0, 0.0, 0.0, 10.0, -15.0, 6.0])
    d1, d2, d3 = P.deriv(1), P.deriv(2), P.deriv(3)
    t_v = [r.real for r in d2.roots() if abs(r.imag) < 1e-12 and 0.0 < r.real < 1.0]
    t_a = [r.real for r in d3.roots() if abs(r.imag) < 1e-12 and 0.0 < r.real < 0.5]
    if len(t_v) != 1 or len(t_a) != 1:
        raise CharacterizationError(f"minimum jerk: expected one interior peak of speed and one of acceleration, found {t_v} and {t_a}")
    return {"peak_speed": float(d1(t_v[0])), "peak_speed_tau": float(t_v[0]), "peak_accel": float(d2(t_a[0])), "peak_accel_tau": float(t_a[0]),
            "s": P, "s1": d1, "s2": d2}


def miss_distance(point, line_through) -> float:
    """The distance of `point` from the line through the origin and `line_through` (mm in, mm out)."""
    w = np.asarray(line_through, float)
    return float(np.linalg.norm(np.cross(np.asarray(point, float), w)) / np.linalg.norm(w))


def travel_grid(lo: float, hi: float) -> list:
    """Every whole degree from lo to hi and both ends."""
    out = [float(lo)] + [float(a) for a in range(math.ceil(lo), math.floor(hi) + 1)] + [float(hi)]
    return sorted(set(out))


def _v(x, nd=6):
    return [_r(v, nd) for v in np.asarray(x, float)]


# ---- the bodies --------------------------------------------------------------------------------------------------------------------------

class Body:
    """A rigid body of the chain: mass (kg), centre of mass and inertia about it in its own frame (CAD axes, m, kg m^2), origin in its parent's (m)."""

    def __init__(self, rd: Reader, body: str):
        g = rd.get
        key = f"snapshot#/{body}_{SIDE}"
        self.name = body
        self.mass = float(g(f"{key}_mass"))
        M = to_cad(np.eye(3))                     # row i: the model's axis i in CAD
        self.com = to_cad([[float(g(f"{key}_com_{a}")) for a in "xyz"]])[0]
        self.pos = to_cad([[float(g(f"{key}_pos_{a}")) for a in "xyz"]])[0]
        i = {k: float(g(f"{key}_i{k}")) for k in ("xx", "yy", "zz", "xy", "xz", "yz")}
        I = np.array([[i["xx"], i["xy"], i["xz"]], [i["xy"], i["yy"], i["yz"]], [i["xz"], i["yz"], i["zz"]]])   # about the centre of mass, the body's model axes
        self.inertia = M.T @ I @ M


def hinge_address(joint: str, hinge: str) -> str:
    """The address of a hinge's axis and clinical factor in its joint's derived document (CONVENTIONS section 3, `hinge_axes`)."""
    return f"thread/derived/{joint}.json#/hinge_axes/{hinge}"


class Chain:
    """The segment and the bodies beyond its distal joint, posed by the distal hinge (the rest at 0)."""

    def __init__(self, rd: Reader, seg: Segment):
        g = rd.get
        self.seg = seg
        self.own = Body(rd, seg.body)
        self.distal = []
        joint = seg.distal
        while True:
            kids = g(f"thread/derived/{joint}.json#/child_segments")
            if not kids:
                break
            if len(kids) != 1:
                raise CharacterizationError(f"{joint} has child segments {kids}; the loads follow one chain")
            body = g(f"thread/derived/{kids[0]}.json#/body")
            self.distal.append(Body(rd, body))
            nxt = g(f"thread/derived/{kids[0]}.json#/joints_as_parent")
            if not nxt:
                break
            joint = nxt[0]
        hinges = g(f"{seg.distal}#/hinges")
        if len(hinges) != 1:
            raise CharacterizationError(f"{seg.distal} has hinges {hinges}; the loads pose a single hinge")
        self.hinge = f"{hinges[0]}_{SIDE}"
        self.hinge_address = hinge_address(seg.distal, self.hinge)
        entry = g(self.hinge_address)
        if entry.get("axis") is None or entry.get("clinical_factor") not in (1, -1):
            raise CharacterizationError(f"{self.hinge_address} is {entry}: the loads need the hinge's axis and its measured clinical factor")
        axis = to_cad([entry["axis"]])[0]
        self.factor = int(entry["clinical_factor"])
        self.axis_cad = axis
        self.k = axis * self.factor               # positive rotation about k is the clinical positive (flexion)
        self.E = 1000.0 * self.distal[0].pos      # the distal joint, mm (the forearm's origin in the segment's frame)

    def posed(self, theta_deg: float, offset=(0.0, 0.0, 0.0)):
        """[(name, mass, com mm, inertia in CAD at the pose)] of the distal bodies at the hinge angle; their origins chained from the distal joint
        (shifted by `offset`, mm, for the bar band). The hand's own origin is the next body's position in the forearm frame (the wrist node)."""
        R = rotation(self.k, math.radians(theta_deg))
        E = self.E + np.asarray(offset, float)
        out, origin = [], E.copy()
        for i, b in enumerate(self.distal):
            if i > 0:
                origin = origin + R @ (1000.0 * b.pos)
            out.append((b.name, b.mass, origin + R @ (1000.0 * b.com), R @ b.inertia @ R.T, origin.copy()))
        return out


# ---- the loads ---------------------------------------------------------------------------------------------------------------------------

class Loads:
    def __init__(self, rd: Reader, name: str):
        self.rd = rd
        self.seg = Segment(rd, name)
        self.chain = Chain(rd, self.seg)
        g = rd.get
        gv = np.asarray(g(GRAVITY_ADDR), float)
        self.g = float(np.linalg.norm(gv))
        inp = self.seg.input_entry
        self.payloads = {"design": float(inp("/payloads/design/value")), "nominal": float(inp("/payloads/nominal/value")), "none": 0.0}
        self.payload_at = inp("/payloads/design/at")
        self.bsip = float(inp("/bsip_spread/value"))
        self.tilt = float(self.seg.tilt_bound()["value_deg"])
        rom = self.seg.rom()
        self.lo, self.hi = float(rom["mechanism"]["min_deg"]), float(rom["mechanism"]["max_deg"])
        self.anchors = self.seg.anchors()
        names = list(self.anchors)
        self.origins = {names[0]: np.array(self.anchors[names[0]]["position"]["mm"]), names[1]: np.array(self.anchors[names[1]]["position"]["mm"])}
        self.ifs = names[:2]
        if not np.allclose(self.origins[names[1]], self.chain.E, atol=1e-6):
            raise CharacterizationError(f"the {names[1]} anchor {self.origins[names[1]]} is not the snapshot's distal joint {self.chain.E}")

    # -- points of the chain at a pose: (mass kg, position mm, inertia, moving) per body, the payload at the hand's centre of mass --

    def points(self, theta, payload_kg, interface, offset=(0.0, 0.0, 0.0)):
        posed = self.chain.posed(theta, offset)
        pts = [(m, c, I, True) for _, m, c, I, _ in posed]
        if payload_kg:
            pts.append((payload_kg, posed[-1][2], np.zeros((3, 3)), True))
        if interface == self.ifs[0]:
            pts.append((self.chain.own.mass, 1000.0 * self.chain.own.com, self.chain.own.inertia, False))
        return pts

    def gravity_maps(self, theta, payload_kg, interface):
        """A_F (N per unit g^) and A_M (N m per unit g^) at the interface origin."""
        pts = self.points(theta, payload_kg, interface)
        O = self.origins[interface]
        m = sum(p[0] for p in pts)
        c = sum(p[0] * (p[1] - O) for p in pts) / 1000.0      # kg m
        return m * self.g * np.eye(3), self.g * skew(c)

    def static(self):
        angles = travel_grid(self.lo, self.hi)
        rows, sample, worst, above = [], fibonacci(FIB_SAMPLES), 0.0, 0
        for interface in self.ifs:
            for payload, kg in self.payloads.items():
                r = {"interface": interface, "payload": payload, "payload_kg": kg, "claim": STATIC_CLAIM_SELF if kg == 0 else STATIC_CLAIM_PAYLOAD,
                     "angles_deg": angles, "max_force_n": [], "max_moment_nm": [], "max_force_mag_n": [], "max_moment_mag_nm": [], "governing_direction": [],
                     "bsip_spread_pct": self.bsip, "tilt_bound_deg": self.tilt}
                for a in angles:
                    AF, AM = self.gravity_maps(a, kg, interface)
                    fc, fm, _ = sphere_max(AF)
                    mc, mm_, md = sphere_max(AM)
                    r["max_force_n"].append(_v(fc, 4))
                    r["max_moment_nm"].append(_v(mc, 4))
                    r["max_force_mag_n"].append(_r(fm, 4))
                    r["max_moment_mag_nm"].append(_r(mm_, 4))
                    r["governing_direction"].append(_v(md[int(np.argmax(mc))], 6))
                    for A, comp, mag in ((AF, fc, fm), (AM, mc, mm_)):          # G-L2
                        X = sample @ A.T
                        s_comp, s_mag = np.abs(X).max(axis=0), float(np.linalg.norm(X, axis=1).max())
                        for an, sv in list(zip(comp, s_comp)) + [(mag, s_mag)]:
                            if sv > an * (1 + 1e-12) + 1e-12:
                                above += 1
                            if an > 0:
                                worst = max(worst, (an - sv) / an)
                rows.append(r)
        return rows, {"samples": FIB_SAMPLES, "above_analytic": above, "worst_shortfall_rel": worst, "tolerance_rel": 0.005}

    def hinge_torque_horizontal(self, kg):
        """G-L1: the moment about the hinge at the distal joint with the forearm horizontal (90 degrees from the hanging segment) and gravity down."""
        _, AM = self.gravity_maps(90.0, kg, self.ifs[1])
        down = np.array([0.0, -1.0, 0.0])
        return abs(float((AM @ down) @ self.chain.k))

    def inertia_about_hinge(self, kg):
        k = self.chain.k
        tot = 0.0
        for m, c, I, moving in self.points(0.0, kg, self.ifs[1]):
            r = (c - self.chain.E) / 1000.0
            tot += float(k @ I @ k) + m * float(np.linalg.norm(r - (r @ k) * k) ** 2)
        return tot

    def inertial_wrench(self, theta, w, al, kg, interface):
        """The wrench to accelerate the moving bodies at hinge rate w and acceleration al (rad/s, rad/s^2), at the interface origin."""
        k = self.chain.k
        O = self.origins[interface] / 1000.0
        E = self.chain.E / 1000.0
        om, alpha = w * k, al * k
        F, M = np.zeros(3), np.zeros(3)
        for m, c, I, moving in self.points(theta, kg, interface):
            if not moving:
                continue
            r = c / 1000.0
            rho = r - E
            a = np.cross(alpha, rho) + np.cross(om, np.cross(om, rho))
            F += m * a
            M += np.cross(r - O, m * a) + I @ alpha + np.cross(om, I @ om)
        return F, M

    def _rigid(self, kg, interface):
        """The interface's bodies as (mass, rho mm, inertia) of the moving ones about the distal joint in the zero pose, and the fixed first moment (kg mm) of the
        rest about the interface origin."""
        O = self.origins[interface]
        pts0 = self.points(0.0, kg, interface)
        moving = [(m, c - self.chain.E, I) for m, c, I, mv in pts0 if mv]
        fixed = sum((m * (c - O) for m, c, I, mv in pts0 if not mv), np.zeros(3))
        m_tot = sum(p[0] for p in pts0)
        return moving, fixed, m_tot

    def swing_samples(self, th, w, al, kg, interface):
        """Vectorised over samples (arrays of angle deg, rate, acceleration): the per-component gravity maximum (row norms of A_F and A_M) and the
        inertial wrench, at the interface origin. The same quantities as gravity_maps and inertial_wrench, one sample at a time."""
        moving, fixed, m_tot = self._rigid(kg, interface)
        k = self.chain.k
        K = skew(k)
        t = np.radians(np.asarray(th, float))
        R = np.eye(3)[None] + np.sin(t)[:, None, None] * K[None] + (1.0 - np.cos(t))[:, None, None] * (K @ K)[None]
        O = self.origins[interface]
        E = self.chain.E
        om = np.asarray(w, float)[:, None] * k[None]
        alpha = np.asarray(al, float)[:, None] * k[None]
        c = np.tile(fixed, (len(t), 1))
        F = np.zeros((len(t), 3))
        M = np.zeros((len(t), 3))
        for m, rho, I in moving:
            rr = np.einsum("nij,j->ni", R, rho)                     # mm
            c += m * (E - O + rr)
            r_m, rel_m = (E + rr) / 1000.0, (E + rr - O) / 1000.0
            rho_m = rr / 1000.0
            a = np.cross(alpha, rho_m) + np.cross(om, np.cross(om, rho_m))
            F += m * a
            Iw = np.einsum("nij,jk,nlk->nil", R, I, R)
            M += np.cross(rel_m, m * a) + np.einsum("nij,nj->ni", Iw, alpha) + np.cross(om, np.einsum("nij,nj->ni", Iw, om))
            del r_m
        c_m = c / 1000.0
        gF = np.full((len(t), 3), m_tot * self.g)
        gM = self.g * np.stack([np.hypot(c_m[:, 1], c_m[:, 2]), np.hypot(c_m[:, 0], c_m[:, 2]), np.hypot(c_m[:, 0], c_m[:, 1])], axis=1)
        cn = np.linalg.norm(c_m, axis=1)
        ch = c_m / np.where(cn > 0, cn, 1.0)[:, None]
        w_par = np.einsum("ni,ni->n", M, ch)
        w_perp = np.linalg.norm(M - w_par[:, None] * ch, axis=1)
        mag_F = m_tot * self.g + np.linalg.norm(F, axis=1)
        mag_M = np.sqrt(w_par ** 2 + (self.g * cn + w_perp) ** 2)
        return gF, gM, F, M, mag_F, mag_M

    def swing(self):
        mj = minimum_jerk_constants()
        rows, report = [], {"constants": {"peak_speed": mj["peak_speed"], "peak_accel": mj["peak_accel"], "peak_accel_tau": mj["peak_accel_tau"]},
                            "inertia_kgm2": {p: self.inertia_about_hinge(kg) for p, kg in self.payloads.items()}, "rows": {}}
        best = {}
        taus = np.array(sorted(set(np.linspace(0.0, 1.0, TAU_STEPS + 1).tolist() + [mj["peak_speed_tau"], mj["peak_accel_tau"], 1.0 - mj["peak_accel_tau"]])))
        s0_, s1_, s2_ = mj["s"](taus), mj["s1"](taus), mj["s2"](taus)
        rows_in = self.seg.input_entry("/swing_rows")
        for name in sorted(rows_in):
            e = rows_in[name]
            A, T, kg = float(e["amplitude"]["value"]), float(e["duration"]["value"]), float(e["payload"]["value"])
            Ar = math.radians(A)
            pay = next(p for p, v in self.payloads.items() if v == kg)
            inertia = self.inertia_about_hinge(kg)
            v_pk, a_pk = mj["peak_speed"] * Ar / T, mj["peak_accel"] * Ar / T ** 2
            report["rows"][name] = {"inertial_nm": inertia * a_pk, "with_static_nm": inertia * a_pk + self.hinge_torque_horizontal(kg), "peak_speed_rad_s": v_pk,
                                    "peak_accel_rad_s2": a_pk, "inertia_kgm2": inertia, "payload": pay}
            starts = travel_grid(self.lo, self.hi - A)
            th, w, al, tags = [], [], [], []
            for s0 in starts:
                for sense in (1, -1):
                    th.append(s0 + A * s0_ if sense == 1 else s0 + A - A * s0_)
                    w.append(sense * Ar / T * s1_)
                    al.append(sense * Ar / T ** 2 * s2_)
                    tags += [(s0, sense, float(tau) * T) for tau in taus]
            th, w, al = np.concatenate(th), np.concatenate(w), np.concatenate(al)
            for interface in self.ifs:
                gF, gM, F, M, mag_F, mag_M = self.swing_samples(th, w, al, kg, interface)
                fF, fM = gF + np.abs(F), gM + np.abs(M)
                for comp, arr in [(f"force_{'xyz'[j]}", fF[:, j]) for j in range(3)] + [(f"moment_{'xyz'[j]}", fM[:, j]) for j in range(3)] + \
                                 [("force_magnitude", mag_F), ("moment_magnitude", mag_M)]:
                    i = int(np.argmax(arr))
                    key = (interface, comp)
                    if arr[i] > best.get(key, (-1.0,))[0]:
                        s0, sense, ts = tags[i]
                        tag = f"{name}: start {s0:g} deg, {'flexing' if sense == 1 else 'extending'}, t {ts:.4f} s"
                        AF, AM = self.gravity_maps(float(th[i]), kg, interface)
                        Fi, Mi = self.inertial_wrench(float(th[i]), float(w[i]), float(al[i]), kg, interface)
                        if comp.endswith("magnitude"):
                            u, _ = _mag_max(AF, Fi) if comp.startswith("force") else _mag_max(AM, Mi)
                        else:
                            j = "xyz".index(comp[-1])
                            Ai, wi = (AF, Fi) if comp.startswith("force") else (AM, Mi)
                            n = np.linalg.norm(Ai[j])
                            u = Ai[j] / n * (1.0 if wi[j] >= 0 else -1.0) if n > 0 else np.zeros(3)
                        best[key] = (float(arr[i]), tag, AF @ u + Fi, AM @ u + Mi)
                rows.append({"row": name, "interface": interface, "amplitude_deg": A, "duration_s": T, "payload_kg": kg, "inertia_kgm2": _r(inertia, 6),
                             "peak_speed_rad_s": _r(v_pk, 6), "peak_accel_rad_s2": _r(a_pk, 6), "start_angles_deg": [starts[0], starts[-1]],
                             "max_force_n": _v(fF.max(axis=0), 4), "max_moment_nm": _v(fM.max(axis=0), 4), "bsip_spread_pct": self.bsip, "tilt_bound_deg": self.tilt,
                             "provisional": bool(e["amplitude"].get("provisional", True)), "basis": list(e["amplitude"]["source"])})
        return rows, report, best

    # -- falls --

    def fall_cases(self):
        g = self.rd.get
        sid = self.seg.id
        by = {"fall_cases": g(f"thread/derived/{sid}.json#/fall_cases"), "fall_contacts": g(f"thread/derived/{sid}.json#/fall_contacts")}
        cases = sorted(set(by["fall_cases"]) | set(by["fall_contacts"]))
        out, rep = [], {}
        for case in cases:
            flag = self.seg.input_entry(f"/fall_flags/{case}")
            cp = self.seg.input_entry(f"/fall_contact_points/{case}")
            entry = {"case": case, "reaches_by": [k for k in ("fall_cases", "fall_contacts") if case in by[k]],
                     "energy_j": g(f"{case}#/source/energy_j"), "direction": g(f"{case}#/source/direction"),
                     "flag": flag["value"], "basis": list(flag["source"]), "provisional": bool(flag.get("provisional", False))}
            rating = float(cp["rating"]["value"]) * {"kN": 1000.0, "N": 1.0}[cp["rating"]["unit"]]
            entry["rating"] = {"value_n": rating, "kind": cp["rating"]["direction"], "basis": list(cp["rating"]["source"])}
            contact = cp["contact"]["value"]
            if contact in self.anchors:
                entry.update(self._anchor_case(case, contact, rating, rep))
            elif str(contact).endswith("skin"):
                entry.update(self._skin_case(case, contact, rating, rep))
            else:
                raise CharacterizationError(f"{self.seg.inputs_path}: fall_contact_points/{case}/contact is {contact!r}, neither an anchor nor a skin contact")
            out.append(entry)
        return out, rep

    def _anchor_case(self, case, anchor, rating, rep):
        """A contact at a distal anchor (the wrist), the rating as compression along the line from it to the proximal joint centre at the extension stop."""
        th = self.lo
        def wrist(offset=(0.0, 0.0, 0.0)):
            posed = self.chain.posed(th, offset)
            names = list(self.anchors)
            idx = names.index(anchor) - 2          # the third anchor is the second distal body's origin
            return posed[idx + 1][4] if idx >= 0 else None
        W = wrist()
        if W is None:
            raise CharacterizationError(f"{case}: the contact anchor {anchor} is not beyond the distal joint")
        O = self.origins[self.ifs[0]]
        u = (O - W) / np.linalg.norm(O - W)
        F = rating * u
        E = self.origins[self.ifs[1]]
        M_sh = np.cross((W - O) / 1000.0, F)
        M_el = np.cross((W - E) / 1000.0, F)
        bar = self.anchors[self.ifs[1]]["position"]["bar"]
        axis = np.array(BAR_AXES[bar["direction"]])
        mags = []
        for d in np.linspace(-bar["value_mm"], bar["value_mm"], BAND_STEPS):
            off = d * axis
            Wd = wrist(off)
            ud = (O - Wd) / np.linalg.norm(O - Wd)
            mags.append(float(np.linalg.norm(np.cross((Wd - (E + off)) / 1000.0, rating * ud))))
        band = {"low": _r(min(mags), 4), "high": _r(max(mags), 4),
                "over": f"the {self.ifs[1]} node's {bar['value_mm']:g} mm {bar['direction']} bar (adr-0042 D2), the distal chain moving with the node"}
        miss = miss_distance(E, W)
        rep.setdefault("G-L4", {})[case] = {"extension_stop_deg": th, "miss_distance_mm": miss, "adr_0008_miss_mm": "about 10 (D6(f))",
                                            "moment_at_rating_nm": float(np.linalg.norm(M_el)), "band_nm": [band["low"], band["high"]],
                                            "adr_0008_moment_nm": 320, "adr_0008_inside_band": bool(band["low"] <= 320 <= band["high"]),
                                            "reach_mm": float(np.linalg.norm(W - O))}
        wb = self.anchors[anchor]["position"]["bar"]
        return {"contact": {"description": f"the {anchor} node, at the {self.ifs[1]}'s extension stop ({th:g} deg): the design reach (adr-0008 D5)",
                            "position": {"mm": _v(W, 4), "bar": wb}},
                "wrenches": {self.ifs[0]: {"case": case, "force_n": _v(F, 4), "moment_nm": _v(M_sh, 6), "tilt_bound_deg": self.tilt,
                                           "idealised": "zero: the hand-to-shoulder line passes through the shoulder joint centre by construction. The off-line moment "
                                                        "on the shoulder mounts (adr-0008 D6(h)) is open, owned by the shoulder detail design (adr-0025 D7(e))"},
                             self.ifs[1]: {"case": case, "force_n": _v(F, 4), "moment_nm": _v(M_el, 4), "moment_band_nm": band, "tilt_bound_deg": self.tilt}},
                "open": [{"quantity": "the off-line moment on the shoulder mounts (adr-0008 D6(h))",
                          "reason": "the force line's offset from the shoulder joint centre depends on the shoulder's hardware, which does not exist",
                          "waits_on": "the shoulder detail design (adr-0025 D7(e))"}]}

    def _skin_case(self, case, contact, rating, rep):
        """A contact on the segment's skin at memo 59's station (data/falls/room.json for the case's zone), the rating along the inward normal; and
        adr-0025 D7(a)'s direction family through the same point (Amendment 3, T7i)."""
        g = self.rd.get
        zone = g(f"{case}#/source/zone")
        st = g(f"{FALL_ROOM}#/zones/{zone}/station")
        station, normal_text = float(st["section_station_mm"]), st["normal"]
        src = [s for s in g(f"{FALL_ROOM}#/zones/{zone}/sources") if s["file"] == self.seg.csv]
        if len(src) != 1 or float(src[0]["station_mm"]) != station:
            raise CharacterizationError(f"{FALL_ROOM}: zone {zone} names {len(src)} sources in {self.seg.csv} at station {station}")
        column = src[0]["column"]
        side = column[len("hw_"):-len("_mm")]
        words = {"ant": "anterior", "post": "posterior", "med": "medial", "lat": "lateral"}
        if not column.startswith("hw_") or side not in LEDGER_DIRS or words[side] not in normal_text:
            raise CharacterizationError(f"{FALL_ROOM}: zone {zone}'s column {column} does not match its normal {normal_text!r}")
        key = next(r["s_mm"] for r in self.seg.rows if float(r["s_mm"]) == station)
        depth = float(g(f"{self.seg.csv}#/{key}/{column}"))
        out_cad = to_cad([LEDGER_DIRS[side]])[0]
        n_in = -out_cad
        P = np.array([0.0, self.seg.y_of(station), 0.0]) + depth * out_cad
        F = rating * n_in
        M = np.cross(P / 1000.0, F)
        fam_g = [float(x) for x in g(f"{FALL_ARC_INPUTS}#/directions/lateral/gamma/value")]
        gov = float(g(f"{FALL_ARC_INPUTS}#/directions/lateral/governing/value"))
        family = g(f"{FALL_ARC_INPUTS}#/directions/lateral/family")
        fam = []
        for gm in fam_g:
            a = math.radians(gm)
            f = to_cad([[0.0, math.cos(a), math.sin(a)]])[0]      # the family's f in the thorax model frame, parallel to the segment's at the zero pose
            Fg = rating * f
            Mg = np.cross(P / 1000.0, Fg)
            fam.append({"gamma_deg": gm, "governs": gm == gov, "direction_cad": _v(f, 12), "force_n": _v(Fg, 4), "moment_nm": _v(Mg, 4),
                        "moment_magnitude_nm": _r(np.linalg.norm(Mg), 4)})
        g0 = next(r for r in fam if r["governs"])
        if not np.allclose(g0["direction_cad"], n_in, atol=1e-12):
            raise CharacterizationError(f"{FALL_ARC_INPUTS}: the governing gamma's direction {g0['direction_cad']} is not the inward normal {list(n_in)}")
        bar = self.anchors[self.ifs[0]]["position"]["bar"]
        moment_label = ("carried by the upper arm's proximal structure and the gimbal bypass (adr-0025 D6(e)): the gimbal is a near-pin at fall "
                        "forces, so its actuators carry none of it")
        elbow_zero = "zero: the contact is proximal of the elbow, so no load of this case crosses it"
        rows = []
        for i, r in enumerate(fam):
            src_i = f"{FALL_ARC_INPUTS}#/directions/lateral/gamma/value/{i}"
            if float(g(src_i)) != r["gamma_deg"]:
                raise CharacterizationError(f"{src_i} is {g(src_i)}, not the family's gamma {r['gamma_deg']}")
            rows.append({"gamma_deg": r["gamma_deg"], "governs": r["governs"], "force_n": r["force_n"], "moment_nm": r["moment_nm"], "source": src_i})
        top = max(fam, key=lambda r: r["moment_magnitude_nm"])
        family = {"rows": rows, "worst": {"gamma_deg": top["gamma_deg"], "moment_magnitude_nm": top["moment_magnitude_nm"],
                                          "note": (f"the family's largest moment about the {self.ifs[0]} joint centre: the moment the upper arm's proximal structure's "
                                                   f"rating will need (Amendment 4, Q4). The case's wrenches are at the governing gamma {gov:g}, the inward normal "
                                                   f"(adr-0025 D7(a)); the moment is {moment_label}")}}
        rep["G-L6"] = {"case": case, "station_mm": station, "room_json_normal": normal_text, "room_json_address": f"{FALL_ROOM}#/zones/{zone}/station",
                       "skin_depth_mm": depth, "skin_depth_address": f"{self.seg.csv}#/{key}/{column}", "contact_mm": _v(P, 4),
                       "shoulder_moment_magnitude_nm": float(np.linalg.norm(M)),
                       "moment_label": moment_label,
                       "elbow": elbow_zero,
                       "gamma_family": fam, "family_formula": family, "family_source": f"{FALL_ARC_INPUTS}#/directions/lateral",
                       "max_family_moment_nm": max(r["moment_magnitude_nm"] for r in fam)}
        return {"contact": {"description": f"{contact} at memo 59's station (s = {station:g} mm), along its {words[side]} ray ({column}); the rating along the inward normal",
                            "station_mm": station, "position": {"mm": _v(P, 4), "bar": bar}, "normal": _v(n_in, 12), "skin_depth_mm": depth},
                "wrenches": {self.ifs[0]: {"case": case, "force_n": _v(F, 4), "moment_nm": _v(M, 4), "tilt_bound_deg": self.tilt, "note": f"the moment is {moment_label}"},
                             self.ifs[1]: {"case": case, "force_n": [0.0, 0.0, 0.0], "moment_nm": [0.0, 0.0, 0.0], "note": elbow_zero}},
                "direction_family": family,
                "open": []}

    # -- governing --

    def governing(self, static, best_swing, falls, with_falls=True):
        out = {}
        for interface in self.ifs:
            cand = {}
            for r in static:
                if r["interface"] != interface:
                    continue
                for a in r["angles_deg"]:
                    AF, AM = self.gravity_maps(a, r["payload_kg"], interface)
                    tag = f"static: {r['payload']} payload, {a:g} deg"
                    for j in range(3):
                        for kind, A in (("force", AF), ("moment", AM)):
                            n = np.linalg.norm(A[j])
                            u = A[j] / n if n > 0 else np.zeros(3)
                            _offer(cand, f"{kind}_{'xyz'[j]}", n, tag, AF @ u, AM @ u)
                    for kind, A in (("force", AF), ("moment", AM)):
                        u, val = _mag_max(A, np.zeros(3))
                        _offer(cand, f"{kind}_magnitude", val, tag, AF @ u, AM @ u)
            for (itf, comp), (val, tag, F, M) in best_swing.items():
                if itf == interface:
                    _offer(cand, comp, val, tag, F, M)
            if with_falls:
                for c in falls:
                    w = c["wrenches"][interface]
                    F, M = np.array(w["force_n"]), np.array(w["moment_nm"])
                    for j in range(3):
                        _offer(cand, f"force_{'xyz'[j]}", abs(F[j]), c["case"], F, M)
                        _offer(cand, f"moment_{'xyz'[j]}", abs(M[j]), c["case"], F, M)
                    _offer(cand, "force_magnitude", float(np.linalg.norm(F)), c["case"], F, M)
                    _offer(cand, "moment_magnitude", float(np.linalg.norm(M)), c["case"], F, M)
            out[interface] = {comp: {"case": cand[comp][1], "value": _r(cand[comp][0], 4), "force_n": _v(cand[comp][2], 4), "moment_nm": _v(cand[comp][3], 4),
                                     "tied_with": cand[comp][4]} for comp in COMPONENTS}
        return out


def _offer(cand, comp, val, tag, F, M):
    """Keep the largest; a value within TIE of it is a tie, named but not chosen (the first offered, in case order, stays)."""
    cur = cand.get(comp)
    if cur is None or val > cur[0] + TIE:
        cand[comp] = (float(val), tag, np.asarray(F, float), np.asarray(M, float), [])
    elif abs(val - cur[0]) <= TIE and tag != cur[1]:
        cur[4].append(tag)


def _mag_max(A, w):
    """max over unit u of |A u + w| for A = a I (a force map) or A = a [c]x (a moment map), exactly, and the maximising u."""
    A, w = np.asarray(A, float), np.asarray(w, float)
    if np.allclose(A, A[0, 0] * np.eye(3)):
        a = abs(A[0, 0])
        u = w / np.linalg.norm(w) if np.linalg.norm(w) > 0 else np.array([0.0, -1.0, 0.0])
        return u * (1.0 if A[0, 0] >= 0 else -1.0), a + float(np.linalg.norm(w))
    c = np.array([A[2, 1], A[0, 2], A[1, 0]])              # A = [c]x
    cn = np.linalg.norm(c)
    if cn == 0:
        return np.zeros(3), float(np.linalg.norm(w))
    ch = c / cn
    w_par = (w @ ch) * ch
    w_perp = w - w_par
    t = w_perp / np.linalg.norm(w_perp) if np.linalg.norm(w_perp) > 0 else np.cross(ch, [1.0, 0.0, 0.0]) if abs(ch[0]) < 0.9 else np.cross(ch, [0.0, 1.0, 0.0])
    t = t / np.linalg.norm(t)
    u = np.cross(t, ch)                                    # [c]x u = c x u = cn (ch x (t x ch)) = cn t
    return u, float(math.sqrt(float(w_par @ w_par) + (cn + float(np.linalg.norm(w_perp))) ** 2))


def loads(rd: Reader, name: str) -> dict:
    """The load cases (static, inertial, fall; segment-characterization/1's `load_cases`), the governing wrench per interface and component (the
    interfaces' `wrenches`), and a `report` of what the checkpoint memo states (the reproductions G-L1 to G-L6, the hinge, the masses)."""
    L = Loads(rd, name)
    static, gl2 = L.static()
    inertial, gl3, best = L.swing()
    falls, rep = L.fall_cases()
    gov = L.governing(static, best, falls)
    gov_nf = L.governing(static, best, falls, with_falls=False)
    interfaces = {i: [{"case": v["case"], "governs": comp, "force_n": v["force_n"], "moment_nm": v["moment_nm"], "bsip_spread_pct": L.bsip,
                       "tilt_bound_deg": L.tilt} for comp, v in gov[i].items()] for i in L.ifs}
    rating = max(c["rating"]["value_n"] for c in falls) if falls else None
    report = {"hinge": {"joint": L.chain.hinge, "axis_cad": [float(x) for x in L.chain.axis_cad], "clinical_factor": L.chain.factor,
                        "address": L.chain.hinge_address, "note": "read by address from the joint's derived document (hinge_axes, Amendment 4 T10a)"},
              "g_m_s2": L.g, "gravity_address": GRAVITY_ADDR, "masses_kg": {L.chain.own.name: L.chain.own.mass, **{b.name: b.mass for b in L.chain.distal}},
              "payload_at": L.payload_at, "travel_deg": [L.lo, L.hi],
              "G-L1": {p: {"hinge_torque_nm": L.hinge_torque_horizontal(kg)} for p, kg in L.payloads.items()},
              "G-L2": gl2, "G-L3": gl3,
              "G-L4": {**rep.get("G-L4", {}), "tilt_transverse_kn": (rating * math.sin(math.radians(L.tilt)) / 1000.0) if rating else None,
                       "tilt_deg": L.tilt},
              "G-L6": rep.get("G-L6"),
              "governing": gov, "governing_without_falls": gov_nf}
    return {"segment": L.seg.id, "load_cases": {"static": static, "inertial": inertial, "fall": falls}, "interfaces": interfaces, "report": report}
