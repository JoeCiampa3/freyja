"""
zero_torque: a proto/1 controller (controller prototype brief 1, section 2) that applies no torque at all. Gate M0's
negative control: through the harness it must fall in the 10 s stand (brief section 5).

params: rate_hz (optional; default one call per simulation step).
"""
import numpy as np

CONTRACT = "proto/1"
VERSION = "1"

_state = {"n": 0}


def reset(model, params):
    _state["n"] = len(params["actuated"])
    return {"rate_hz": float(params.get("rate_hz", 1.0 / float(params["dt"])))}


def act(obs):
    return np.zeros(_state["n"])
