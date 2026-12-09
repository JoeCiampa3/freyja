"""Actuator capabilities from `catalog/actuators/<id>.md` (adr-0009 D6), read from the entry's front matter and never typed here.

D6's fields and what stands in for each where the datasheet is silent (D6, "Where the datasheet is silent"):
    T_cont  the entry's rated (continuous) torque at the output
    T_pk    the entry's peak torque
    T_mom   = T_pk (no momentary rating cited)
    T_rep   = T_cont for a geared unit (D6's first default; adr-0046 changes it only for gearless kits). `trep` lets a what-if state
            another T_rep; a what-if never makes a candidate promising (the ticket, Negotiable).
    boundary  two ways. "two_point" (the ticket's): [design, this goal] the straight line through the entry's two cited speed points at its rated voltage, (0 torque, no-load
            speed) and (rated torque, rated speed), extended to T_pk: w_max(T) = w_nl - (w_nl - w_r) T / T_r. In the braking quadrants
            the limit is the torque cap up to the no-load speed (D4, "The boundary": the current-limited torque up to its maximum speed;
            no entry cites a maximum speed, so the no-load speed stands in). "chart": for the units whose vendor test chart is in the catalog, the chart's speed trace
            (hiparch/curves.py) in the motoring quadrants; the braking quadrants keep the entry's no-load speed.
    K_m at the output = the motor's K_m times the ratio (the entry's convention, _SCHEMA.md); inertia = rotor inertia times ratio squared
            (gear inertia is not published: the figure is a lower bound); friction = the entry's back-drive torque, where it cites one.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import yaml

REPO = Path(__file__).resolve().parents[4]
CATALOG = REPO / "catalog" / "actuators"
RPM = 2.0 * math.pi / 60.0


@dataclass(frozen=True)
class Unit:
    id: str
    t_cont: float          # N m at the output
    t_pk: float
    w_rated: float         # rad/s at t_cont
    w_noload: float        # rad/s
    inertia: float         # kg m^2 at the output (rotor only)
    friction: float        # N m at the output (0 where the entry cites none)
    km: float              # N m / sqrt(W) at the output
    mass: float            # kg
    diameter: float        # mm
    length: float          # mm
    ratio: float
    voltage: float
    geared: bool
    driver: bool
    trep_rule: str = "t_cont"   # D6 default for a geared unit
    trep_value: float | None = None
    count: int = 1         # identical units ganged on one port with equal shares (a what-if: adr-0035 D2 needs a recorded sharing rule)
    curve: tuple | None = None   # the vendor chart's speed trace ((torque...), (speed...)) at the output (hiparch/curves.py); None: the two-point line

    @property
    def w_free(self) -> float:
        """The speed at which the motoring boundary reaches zero torque: the chart's zero-torque speed, or the entry's no-load speed."""
        return self.w_noload if self.curve is None else self.curve[1][0]

    @property
    def t_rep(self) -> float:
        return self.t_cont if self.trep_value is None else self.trep_value

    @property
    def t_mom(self) -> float:
        return self.t_pk

    def with_trep(self, value: float, rule: str) -> "Unit":
        return replace(self, trep_value=float(value), trep_rule=rule)

    def geared_by(self, n: float) -> "Unit":
        """The same unit seen through an ideal external ratio n (speed down, torque up); efficiency is the map's, not the unit's."""
        return replace(self, id=f"{self.id}x{n:g}", t_cont=self.t_cont * n, t_pk=self.t_pk * n, w_rated=self.w_rated / n, w_noload=self.w_noload / n,
                       inertia=self.inertia * n * n, friction=self.friction * n, km=self.km * n, ratio=self.ratio * n,
                       trep_value=None if self.trep_value is None else self.trep_value * n,
                       curve=None if self.curve is None else (tuple(t * n for t in self.curve[0]), tuple(w / n for w in self.curve[1])))

    def w_max(self, torque):
        """Boundary speed at |torque| in the motoring quadrants (may go negative: no speed is allowed there)."""
        return self.w_noload - (self.w_noload - self.w_rated) * torque / self.t_cont

    def t_boundary(self, speed):
        """Boundary torque at |speed| in the motoring quadrants, before any torque cap: the two-point line, or the chart's trace read the other way (the chart's largest torque
        below its slowest speed, zero above its zero-torque speed)."""
        if self.curve is None:
            return self.t_cont * (self.w_noload - speed) / (self.w_noload - self.w_rated)
        t, w = np.asarray(self.curve[0]), np.asarray(self.curve[1])
        return np.where(np.asarray(speed) > w[0], 0.0, np.interp(speed, w[::-1], t[::-1]))


def front_matter(path: Path) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", path.read_text(encoding="utf-8").replace("\r\n", "\n"), re.S)
    if not m:
        raise ValueError(f"{path.name}: no front matter")
    return yaml.safe_load(m.group(1))


BOUNDARY = "two_point"     # or "chart": use the vendor chart's speed trace for the units that have one (hiparch/curves.CALIB), at the chart's voltage


def load(unit_id: str, voltage: float | None = None, boundary: str | None = None) -> Unit:
    u = _load(unit_id, voltage)
    if (boundary or BOUNDARY) == "chart":
        from . import curves
        if unit_id in curves.CALIB and curves.CALIB[unit_id]["voltage"] == u.voltage:
            u = replace(u, curve=curves.read(unit_id))
    return u


def _load(unit_id: str, voltage: float | None = None) -> Unit:
    d = front_matter(CATALOG / f"{unit_id}.md")
    v = voltage if voltage is not None else d["nominal_voltage_v"]
    rating = next(r for r in d["ratings"] if r["voltage_v"] == v)
    need = {k: rating[k] for k in ("rated_torque_nm", "peak_torque_nm", "rated_speed_rpm", "no_load_speed_rpm")}
    if any(x is None for x in need.values()):
        raise ValueError(f"{unit_id}: the {v} V rating lacks {[k for k, x in need.items() if x is None]}")
    n = float(d["mechanical"]["reduction_ratio"])
    mo = d["motor"]
    return Unit(id=unit_id, t_cont=float(rating["rated_torque_nm"]), t_pk=float(rating["peak_torque_nm"]),
                w_rated=float(rating["rated_speed_rpm"]) * RPM, w_noload=float(rating["no_load_speed_rpm"]) * RPM,
                inertia=float(mo["rotor_inertia_gcm2"] or 0.0) * 1e-7 * n * n, friction=float(d["mechanical"].get("back_drive_torque_nm") or 0.0),
                km=float(mo["km_nm_per_sqrt_w"]) * n, mass=float(d["physical"]["mass_g"]) / 1000.0, diameter=float(d["physical"]["outer_diameter_mm"]),
                length=float(d["physical"]["length_mm"]), ratio=n, voltage=float(v), geared=bool(d["integration"]["gearbox"]),
                driver=bool(d["integration"]["driver"]))


def gang(u: Unit, k: int) -> Unit:
    """k identical units on one port, equal shares: torque capabilities, inertia, friction and mass times k; K_m times sqrt(k)."""
    return replace(u, id=f"{k}x{u.id}", t_cont=u.t_cont * k, t_pk=u.t_pk * k, inertia=u.inertia * k, friction=u.friction * k,
                   km=u.km * math.sqrt(k), mass=u.mass * k, count=u.count * k, trep_value=None if u.trep_value is None else u.trep_value * k,
                   curve=None if u.curve is None else (tuple(t * k for t in u.curve[0]), u.curve[1]))
