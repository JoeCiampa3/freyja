"""Bus load at the controller's rate, per bus, for classic CAN and CAN FD.

Frame times are textbook approximations, tagged unsourced: a classic CAN data frame with an 11-bit identifier and 8 data bytes is
111 bits and at most 135 with stuffing; a CAN FD frame is taken as 32 bits at the nominal rate plus (8 x bytes + 36) x 1.2 bits at
the data rate. The traffic is [design]: per control step one command and one reply per driver, and one frame per sensor board.

Writes data/results/bus_load.json. Entry point: python bus_load.py
"""
from __future__ import annotations

import sensorlib as sl

NOMINAL_BPS = 1_000_000
DATA_BPS = 5_000_000            # data/sensors/drivers.yaml, the moteus boards' bus_bitrate_mbps
COMMAND_BYTES = 8               # [design]: a torque command and a mode
REPLY_BYTES = 16                # [design]: motor angle, speed, current, joint encoder angle, temperature, fault
SENSOR_BYTES = 16               # [design]: four cell readings at 3 bytes and a status, or six force-torque axes at 2 bytes


def classic_frame_s(n_bytes: int) -> float:
    frames = -(-n_bytes // 8)
    return frames * 135 / NOMINAL_BPS


def fd_frame_s(n_bytes: int) -> float:
    return 32 / NOMINAL_BPS + (8 * n_bytes + 36) * 1.2 / DATA_BPS


def main() -> None:
    S = sl.sets()
    rate = S["design"]["control_rate_hz"]
    limit = S["design"]["bus_load_limit"]
    # [design] the buses: one per limb, one for the trunk
    buses = {"leg (each)": {"drivers": 6, "sensor_boards": {"none": 0, "load-cells": 1, "six-axis": 1}},
             "arm (each)": {"drivers": 4, "sensor_boards": {"none": 0, "load-cells": 0, "six-axis": 0}},
             "trunk": {"drivers": 3, "sensor_boards": {"none": 0, "load-cells": 0, "six-axis": 0}}}
    out = {"rate_hz": rate, "limit": limit, "frame_us": {
        "classic_command": classic_frame_s(COMMAND_BYTES) * 1e6, "classic_reply": classic_frame_s(REPLY_BYTES) * 1e6,
        "fd_command": fd_frame_s(COMMAND_BYTES) * 1e6, "fd_reply": fd_frame_s(REPLY_BYTES) * 1e6,
        "fd_sensor": fd_frame_s(SENSOR_BYTES) * 1e6}, "sets": {}, "bus_count": 5,
        "one_bus_for_everything": {}}
    for sid, s in S["sets"].items():
        rows = {}
        for bname, b in buses.items():
            nb = b["sensor_boards"][s["foot"]] * s.get("converters_per_foot", 1) + (1 if (bname.startswith("leg") and s["imu_extra"]) else 0)
            classic = (b["drivers"] * (classic_frame_s(COMMAND_BYTES) + classic_frame_s(REPLY_BYTES)) + nb * classic_frame_s(SENSOR_BYTES)) * rate
            fd = (b["drivers"] * (fd_frame_s(COMMAND_BYTES) + fd_frame_s(REPLY_BYTES)) + nb * fd_frame_s(SENSOR_BYTES)) * rate
            rows[bname] = {"drivers": b["drivers"], "sensor_boards": nb, "classic_can_load": classic, "can_fd_load": fd,
                           "classic_passes": bool(classic <= limit), "fd_passes": bool(fd <= limit)}
        out["sets"][sid] = {"buses": rows, "passes_on_can_fd": bool(all(r["fd_passes"] for r in rows.values())),
                            "passes_on_classic_can": bool(all(r["classic_passes"] for r in rows.values()))}
    drivers = 23
    out["one_bus_for_everything"] = {
        "drivers": drivers,
        "can_fd_load": drivers * (fd_frame_s(COMMAND_BYTES) + fd_frame_s(REPLY_BYTES)) * rate,
        "classic_can_load": drivers * (classic_frame_s(COMMAND_BYTES) + classic_frame_s(REPLY_BYTES)) * rate}
    out["two_buses"] = {"what": "the computer's two controllers: both legs and their foot boards on one, arms and trunk on the other",
                        "arms_trunk_can_fd_load": 11 * (fd_frame_s(COMMAND_BYTES) + fd_frame_s(REPLY_BYTES)) * rate, "legs_can_fd_load": {}}
    for sid, s in S["sets"].items():
        boards = 2 * buses["leg (each)"]["sensor_boards"][s["foot"]] * s.get("converters_per_foot", 1) + (2 if s["imu_extra"] else 0)
        load = (12 * (fd_frame_s(COMMAND_BYTES) + fd_frame_s(REPLY_BYTES)) + boards * fd_frame_s(SENSOR_BYTES)) * rate
        out["two_buses"]["legs_can_fd_load"][sid] = {"load": load, "passes": bool(load <= limit)}
    out["not_counted"] = ("the two IMUs (serial lines to the computer, not on a bus); the toes' chips (read by the foot's board, in its "
                          "frame); the locked joints' chips (read by four reader boards on the trunk's and the arms' buses: review 3 puts those buses at 26 and 29 % with them)")
    sl.write("bus_load.json", out, "bus_load.py")


if __name__ == "__main__":
    main()
