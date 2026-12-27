"""dg-017, stage 1: where a woman's shoulder joint sits, against where Freyja's is. Nothing here changes the model: it is a finding for Joe. Inputs in the table are cited in human_shoulder.yaml.
Writes data/joint_centre.json."""
import json
import numpy as np
from paths import PKG, SJC
REC = json.loads((PKG / "data/recordings.json").read_text())["rec"]; hers = abs(float(SJC[1])); H = 1700.0
stern = np.mean([np.linalg.norm(np.array(r["gh"]) - np.array(r["sc"]), axis=1).mean() for r in REC.values()]); rng = [float(min(np.linalg.norm(np.array(r["gh"]) - np.array(r["sc"]), axis=1).min() for r in REC.values())), float(max(np.linalg.norm(np.array(r["gh"]) - np.array(r["sc"]), axis=1).max() for r in REC.values()))]
gh_lat = float(np.mean([abs(np.array(r["gh"])[0, 1]) for r in REC.values()])); acr = float(np.mean([abs(np.array(r["ac"])[0, 1]) for r in REC.values()]))
half = 365.0 / 2 * H / 1626                                                       # ANSUR II women: biacromial 365 mm median, stature 1626 mm
out = {"freyja_joint_from_midline_mm": round(hers, 1), "recorded_man": {"joint_from_midline_mm": round(gh_lat, 1), "breastbone_joint_to_shoulder_centre_mm": round(float(stern), 1), "over_all_recordings_mm": [round(x, 1) for x in rng]},
       "women_half_shoulder_width_at_170_cm_mm": round(half, 1), "acromion_tip_to_joint_sideways_mm_assumed": 17.0, "expected_from_widths_mm": round(half - 17, 0), "body_mesh_own_rig_joint_mm": 158.9, "too_far_out_mm": [round(hers - (half - 17), 0), round(hers - 158.9, 0)]}
(PKG / "data/joint_centre.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
