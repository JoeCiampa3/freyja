"""dg-017, stage 1: 18 recordings of one man's shoulder, reduced to bone positions in his chest's frame.

Input (not committed): github.com/ComputationalBiomechanicsLab/rmr-solver (Belli et al. 2023; data and models CC BY 4.0), inverse kinematics of abduction
(ABD), flexion (FLX) and shrugging (SHRUG), empty hand (0x) and 2 kg (2x), three repeats each, run through Seth's thoracoscapular model in OpenSim 4.6.
Usage: extract_recordings.py <clone> <out.json> ; data/recordings.json is its output. Chest frame, right side: x forward, y left, z up (OpenSim x forward, y up, z right), mm."""
import json, sys
from pathlib import Path
import numpy as np
import opensim as osim
root = Path(sys.argv[1]); out = {}
P = lambda v: [v.get(0), -v.get(2), v.get(1)]                                     # noqa: E731
osim.Logger.setLevelString("Off")
m = osim.Model(str(root / "OpenSim Models/for RMR solver/TSM_subject_noWeight.osim")); s = m.initSystem()
B = {b: m.getBodySet().get(b) for b in ("thorax", "clavicle", "scapula", "humerus")}
J = {j.getName(): j for j in (m.getJointSet().get(i) for i in range(m.getJointSet().getSize()))}
info = {"joints": {k: [j.getParentFrame().getName(), j.getChildFrame().getName()] for k, j in J.items()}, "masses_kg": {m.getBodySet().get(i).getName(): m.getBodySet().get(i).getMass() for i in range(m.getBodySet().getSize())}}
names = [m.getMarkerSet().get(i).getName() for i in range(m.getMarkerSet().getSize())]; info["markers"] = names
AC_C, AC_S = osim.Vec3(-0.0378874, 0.018924, 0.135987), osim.Vec3(-0.0118287, 0.000106018, -0.0145474)   # the model's AC point constraint, on each bone
info["markers_mm"] = {n: [m.getMarkerSet().get(n).getParentFrameName(), (1000 * np.array(P(m.getMarkerSet().get(n).get_location()))).round(1).tolist()] for n in names}
C = m.getCoordinateSet(); cn = [C.get(i).getName() for i in range(C.getSize())]
for f in sorted((root / "Results/IK solutions").glob("*.mot")):
    L = f.read_text().splitlines(); h = next(i for i, x in enumerate(L) if x.startswith("time")); cols = L[h].split("\t"); A = np.array([[float(v) for v in x.split("\t")] for x in L[h + 1:] if x.strip()])
    A = A[::5]; rows = []                                                          # 100 Hz to 20 Hz; the marker filter is far below 10 Hz
    for r in A:
        for c, v in zip(cols[1:], r[1:]):
            q = C.get(c); q.setValue(s, v if q.getMotionType() == 2 else np.radians(v), False)
        m.realizePosition(s); T = B["thorax"]
        def pt(j, which="child"):
            fr = J[j].getChildFrame() if which == "child" else J[j].getParentFrame()
            return P(fr.findStationLocationInAnotherFrame(s, osim.Vec3(0), T))
        def rot(b):
            R = B[b].findTransformBetween(s, T).R(); M = np.array([[R.asMat33().get(i, k) for k in range(3)] for i in range(3)]); S = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]); return (S @ M @ S.T).round(5).ravel().tolist()
        rows.append({"t": r[0], "gh": pt("GlenoHumeral"), "sc": pt("sternoclavicular"), "ac": P(B["clavicle"].findStationLocationInAnotherFrame(s, AC_C, T)), "ac_scap": P(B["scapula"].findStationLocationInAnotherFrame(s, AC_S, T)), "clav": rot("clavicle"), "scap": rot("scapula"), "hum": rot("humerus")})
    out[f.stem] = {k: ([x[k] for x in rows] if k == "t" or k in ("clav", "scap", "hum") else np.round(1000 * np.array([x[k] for x in rows]), 2).tolist()) for k in rows[0]} | {"coords_deg": {c: np.round(A[:, i + 1], 3).tolist() for i, c in enumerate(cols[1:]) if "ground" not in c}}
    print(f.stem, len(rows))
json.dump({"info": info, "rec": out}, open(sys.argv[2], "w"))
