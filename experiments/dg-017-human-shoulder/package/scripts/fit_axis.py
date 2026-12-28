"""dg-017, memo 167d: fit.py with the pitch axis held at a given direction. Usage: fit_axis.py x,y,z <seed> <name>; writes data/fit/<name>.json in the view."""
import json, sys
from fit import *
from scipy.optimize import differential_evolution, minimize
u=np.array([float(x) for x in sys.argv[1].split(',')]); u/=np.linalg.norm(u); seed=int(sys.argv[2]); th=np.arccos(u[2]); ph=np.arctan2(u[1],u[0]); lim=10
f=Fit(True,disc=(40.,52.,26.)); F_=lambda v:np.r_[v,th,ph]
c=lambda v,e:f.evaluate(F_(v),every=e)
r=differential_evolution(lambda v:c(v,5),[(-lim,lim)]*3+[(-95,60),(-45,45)],seed=seed,maxiter=30,popsize=7,polish=False); r=minimize(lambda v:c(v,1),r.x,method='Nelder-Mead',options={'maxiter':160})
o=f.evaluate(F_(r.x),full=True); (PKG / f'data/fit/{sys.argv[3]}.json').write_text(json.dumps({'case':['hinge','axis given'],'v':F_(r.x).tolist(),'pitch_axis':u.tolist(),**{k:v for k,v in o.items()}},default=str))
print(sys.argv[3],seed,{k:o[k] for k in('skin_out_worst_mm','skin_out_hanging_mm','directions_lost_pct','rib_dent_worst_mm','parts_overlap_mm','least_angle_arm_to_pitch_axis_deg')},{k:v for k,v in o['poses_mm']['group'].items()},flush=True)
