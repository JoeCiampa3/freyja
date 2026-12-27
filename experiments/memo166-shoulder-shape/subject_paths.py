"""Memo 166: the second human source, reduced to two mean curves in her frame. Input: the shoulder centre in the thorax of the rmr-solver recordings, already run through
Seth's model in OpenSim 4.6 (tsm.json in a scratch folder, made outside the repo: the recordings and model are other people's files and are not committed)."""
import json, sys
import numpy as np
from motion import NOTCH_TO_SHOULDER, HERE
d = json.load(open(sys.argv[1])); g = np.arange(0, 131, 10.0); out = {}
for name, key in (("forward_mm", "FLX"), ("sideways_mm", "ABD")):
    C = []
    for f in (k for k in d if k.startswith(key)):
        A = np.array(d[f]); e = np.degrees(np.arccos(np.clip(-A[:, 4], -1, 1))); top = int(np.argmax(e)); lo = int(np.argmin(e[:top])); A, e = A[lo:top + 1], e[lo:top + 1]
        order = np.argsort(e); P = A[order, :3] * 1000; P = np.c_[P[:, 0], -P[:, 2], P[:, 1]]            # OpenSim x forward, y up, z right -> forward, left, up
        rel = np.array([[np.median(P[abs(e[order] - t) < 4, i]) if (abs(e[order] - t) < 4).any() else np.nan for i in range(3)] for t in g]) - P[:5].mean(0)
        rel[g <= e.min()] = 0; C.append(rel)
    out[name] = np.nanmean(C, 0)
rest = np.mean([np.array(v)[:5, :3].mean(0) for v in d.values()], 0) * 1000 + [6.3, 6.9, 25.5]     # his shoulder centre from the notch: from the inner collarbone joint, plus that joint's place in the model
k = NOTCH_TO_SHOULDER / float(np.linalg.norm(rest))
out = {n: (v * k).round(2).tolist() for n, v in out.items()}
(HERE / "data/subject_paths.json").write_text(json.dumps({"elevation_deg": g.tolist(), "scale": k, "source": "Belli et al., rmr-solver (GitHub), abduction and flexion 01 to 03, no weight; Seth 2019 thoracoscapular model; OpenSim 4.6", **out}, indent=1))
print(k); print(out)
