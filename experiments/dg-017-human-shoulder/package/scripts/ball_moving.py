"""dg-017, stage 3: dg-016's cable-driven ball and socket again, with the socket and the chest ends of the cables riding on the turning carrier.

The search, the capacity test and the rules are dg-016's own (ball_socket.py); only the poses change: each is seen from the carrier (hinge.py, rhythm.py). `fixed` is dg-016's case, run here with the same effort so
that the two compare. Variants: strict = a cable may bend over the ball but not cut through the arm bone; drum = it may wind round the bone; _psi0 = the arm's twist has its own motor. Ends searched where they are clear
at rest. Usage: ball_moving.py <variant> <cables> <fixed|hinge> <seed>; writes data/ball/<args>.json."""
import json, sys
import numpy as np
from paths import PKG, ROOT
sys.path[:0] = [str(ROOT / "experiments/dg-016-shoulder-rework/package/scripts")]
import ball_socket as bs
from scipy.spatial import cKDTree
import rhythm
from rhythm import AXIS, rot, angle
k = [json.loads((PKG / "data/rhythm.json").read_text())[q] for q in ("a", "b", "lag_deg")]


def turned(poses):
    def f(D, psis):
        R = poses(D, psis); e = np.degrees(np.arccos(np.clip(-D[:, 2], -1, 1))); p = np.degrees(np.arctan2(D[:, 0], -D[:, 1])); t = np.radians(angle(e, p, k) - angle(0, 0, k)); B = np.repeat(np.array([rot(AXIS, x) for x in t]), len(psis), 0); return np.einsum("nji,njk->nik", B, R)
    return f


def main(a):
    variant, n, carrier, seed = a[0], int(a[1]), a[2], int(a[3]); D, box, *_ = bs.required(); Q, s = bs.room(); bs._G.update(D=D, box=box, Q=Q, tree=cKDTree(Q), sjc=s.sjc)
    if carrier == "hinge":
        bs.poses = turned(bs.poses)
    _, (cov, lay) = bs.job((variant, n, bs.R_BALL, seed, [])); R = bs.poses(D, bs.psi_grid(box, bs.N_PSI, variant)); M, bad, ln, wrap, bt, gam, T = bs.full_eval(lay, R, bs.R_BALL, variant); ok = ~bad.any(1); el = np.repeat(np.degrees(np.arccos(np.clip(-D[:, 2], -1, 1))), len(R) // len(D))
    out = {"case": a, "held_at_2000N_pct": round(100 * float((ok & (T <= 2000)).mean()), 1), "held_at_1000N_pct": round(100 * float((ok & (T <= 1000)).mean()), 1), "held_at_2000N_below_108deg_pct": round(100 * float((ok & (T <= 2000))[el <= 108].mean()), 1), "chest_ends_from_centre_mm": np.round(lay[0], 1).tolist()}
    p = PKG / "data/ball"; p.mkdir(exist_ok=True); (p / ("-".join(a) + ".json")).write_text(json.dumps(out, indent=1)); print({k_: v for k_, v in out.items() if "ends" not in k_}, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
