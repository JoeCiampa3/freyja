"""Record 0040 (proposed): standing statics, design stance against sculpt stance.

    python analysis/sculpt_stance_statics.py            # print and write data/envelope/sculpt_stance_statics.json

Both stances are stand_static's: the rigid lean about the ankle that puts the whole-body CoM over it (com_x_rel_ankle_m 0.0, sim/scenarios/stand_static.yaml), then
sim/scripts/statics.solve_static (mj_inverse at rest, contacts off, the ground force at the CoM's projection). The design stance is ADR 0004's (pelvis tilt, hips flexed,
lumbosacral extended by it). The sculpt stance adds the trunk segment angles of data/envelope/trunk_joints.json. Nothing in the model, the scenarios or the runs changes.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "sim" / "scripts"))
from envelope import offsets, trunk_joints  # noqa: E402

RESULT_PATH = "data/envelope/sculpt_stance_statics.json"
JOINTS = ("lsj_fe", "tj_fe", "cj_fe", "hip_fe_right", "knee_right", "ankle_pdflex_right")


def _row(model, pose: dict) -> dict:
    import mujoco
    import leanpose
    import statics
    lean = leanpose.solve_lean(model, 0.0, offsets.FEET, leanpose.pose_offsets(model, pose))
    d = mujoco.MjData(model)
    d.qpos[:] = lean.qpos
    mujoco.mj_forward(model, d)
    r = statics.solve_static(model, d)
    bid = lambda n: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, n)  # noqa: E731
    hjc = d.xpos[bid("thigh_right")] * 1000.0
    ankle = d.xpos[bid("foot_right")] * 1000.0
    com = d.subtree_com[0] * 1000.0
    trunk = d.subtree_com[bid("abdomen")] * 1000.0
    jid = lambda n: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)  # noqa: E731
    return {"pose": pose, "torque_nm": {j: round(float(r.torque[j]), 3) for j in JOINTS}, "feasible": bool(r.feasible),
            "ankle_pdflex_deg": round(float(np.degrees(lean.qpos[model.jnt_qposadr[jid("ankle_pdflex_right")]])), 3),
            "com_x_rel_ankle_mm": round(float(com[0] - ankle[0]), 3), "com_x_rel_hjc_mm": round(float(com[0] - hjc[0]), 3),
            "above_pelvis_com_x_rel_hjc_mm": round(float(trunk[0] - hjc[0]), 3), "support_margin_mm": round(float(r.support_margin_m * 1000.0), 3)}


def compare(root: Path = REPO) -> dict:
    model = offsets.load_model()
    tj = json.loads((Path(root) / trunk_joints.RESULT_PATH).read_text(encoding="utf-8"))
    tilt = tj["angles_deg"]["pelvis_tilt_deg"]
    return {"design_stance": _row(model, {"pelvic_tilt_deg": tilt, "lsj_fe_deg": -tilt}), "sculpt_stance": _row(model, tj["sculpt_stance"]["pose"])}


def main() -> int:
    rows = compare(REPO)
    for k, r in rows.items():
        print(k, r["torque_nm"], "CoM x rel HJC", r["com_x_rel_hjc_mm"], "above-pelvis CoM x rel HJC", r["above_pelvis_com_x_rel_hjc_mm"])
    import hashlib
    h = hashlib.sha256((REPO / "sim/models/freyja.xml").read_bytes() + (REPO / trunk_joints.RESULT_PATH).read_bytes()).hexdigest()[:12]
    doc = {"generated_by": "python analysis/sculpt_stance_statics.py; do not edit, rerun", "schema": "sculpt-stance-statics/1",
           "inputs": f"the model and data/envelope/trunk_joints.json (inputs sha256:{h})",
           "note": "torques in the model's sign convention, N m; both stances leaned about the ankle so the CoM is over it (stand_static)", "stances": rows}
    p = REPO / RESULT_PATH
    p.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print("wrote", RESULT_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
