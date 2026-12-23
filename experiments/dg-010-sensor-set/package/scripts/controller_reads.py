"""What the controller prototype reads from the simulator, counted from the vendored files and the model.

Writes data/results/controller_reads.json. Entry point: python controller_reads.py
"""
from __future__ import annotations

import re

import sensorlib as sl


def main() -> None:
    proto = (sl.CONTROLLER / "proto.py").read_text(encoding="utf-8")
    wbc = (sl.CONTROLLER / "wbc.py").read_text(encoding="utf-8")
    # the observation the harness hands the controller: the keys of the dict obs() returns
    body = proto[proto.index("def obs():"):]
    body = body[: body.index("def before")]
    obs_keys = sorted(set(re.findall(r'"([a-z_]+)":', body)))
    contract_line = next(line.strip() for line in wbc.splitlines() if "contract's obs only" in line)
    # every obs[...] the controller touches
    used = sorted(set(re.findall(r'obs(?:\.get\(|\[)"([a-z_]+)"', wbc)))

    mujoco, m, d = sl.load_model()
    h = sl.hinges(mujoco, m)
    gates = sl.controller_yaml("gates.yaml")
    stand = sl.controller_yaml("stand.yaml")
    step = sl.controller_yaml("step.yaml")
    j = gates["common"]["joints"]

    def expand(stems):
        out = []
        for s in stems:
            out += [n for n in h if n == s or any(n == f"{s}_{side}" for side in sl.SIDES)]
        return sorted(out)

    actuated, locked, passive = expand(j["actuated"]), expand(j["locked"]), expand(j["passive"])
    mass = float(m.body_mass.sum())
    bw = mass * sl.G
    params = stand["params"]
    sp = step["params"]
    sl.write("controller_reads.json", {
        "source_commit": "e6eb18007b93",
        "obs_keys": obs_keys,
        "obs_keys_used_by_wbc": used,
        "contract_line": contract_line,
        "model": {"nq": int(m.nq), "nv": int(m.nv), "hinges": len(h), "mass_kg": mass, "body_weight_n": bw,
                  "sensors_in_model": int(m.nsensor), "actuators_in_model": int(m.nu)},
        "joints": {"actuated": actuated, "locked": locked, "passive": passive,
                   "counts": {"actuated": len(actuated), "locked": len(locked), "passive": len(passive)}},
        "rates": {"control_hz": params["rate_hz"] if "rate_hz" in params else stand.get("rate_hz"),
                  "timestep_s": sl.controller_yaml("options.yaml").get("timestep_s")},
        "thresholds": {
            "loaded_foot_n": gates["standing_rules"]["loaded_foot_min_bw"] * bw,
            "loaded_foot_min_bw": gates["standing_rules"]["loaded_foot_min_bw"],
            "touchdown_n": sp.get("step_touchdown_n", params.get("step_touchdown_n")),
            "cop_margin_mm": gates["standing_rules"]["cop_margin_mm"],
            "contact_inset_m": params["contact_inset_m"],
            "range_overshoot_deg": j["range_overshoot_deg"],
            "initial_noise": gates["common"]["initial_noise"],
            "lipm_omega_per_s": gates["references"]["lipm_omega_per_s"],
            "torque_load_full_share": params.get("torque_load_full_share"),
        },
        "quantities": [
            {"id": "Q1", "what": "hinge angles", "size": len(h), "obs": "qpos[7:]"},
            {"id": "Q2", "what": "hinge speeds", "size": len(h), "obs": "qvel[6:]"},
            {"id": "Q3", "what": "base orientation", "size": 3, "obs": "qpos[3:7]"},
            {"id": "Q4", "what": "base angular velocity", "size": 3, "obs": "qvel[3:6]"},
            {"id": "Q5", "what": "base position", "size": 3, "obs": "qpos[0:3]"},
            {"id": "Q6", "what": "base linear velocity", "size": 3, "obs": "qvel[0:3]"},
            {"id": "Q7", "what": "floor force on each foot", "size": 6, "obs": "foot_force"},
            {"id": "Q8", "what": "time", "size": 1, "obs": "t"},
            {"id": "Q9", "what": "delivered joint torque (assumed equal to the command; not observed)", "size": len(actuated), "obs": None},
        ],
    }, "controller_reads.py")


if __name__ == "__main__":
    main()
