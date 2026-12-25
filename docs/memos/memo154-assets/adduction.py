# Scratch check for memo 154, kept for the record: the adduction lines with the arm shifted. Needs branch claude/project-thread-kg3aae checked out at /tmp/wt with the envelope cache.
import sys,os,numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path[:0]=['/tmp/wt/analysis','/tmp/wt/tools']
import shoulder_adduction_map as A
def run(dx):
    s=A.settings(); aa=A.aa_values(s); sc=A.make_scene(s); 
    sc.model.pos['upper_arm_right']=sc.model.pos['upper_arm_right']+np.array([dx,0,0])
    fe=[0,45,90,135]; P=np.array([sc.pairs(f,aa) for f in fe]); L=A.lines(aa,P,s)
    return dx,sc.keepout,{k:np.round(np.asarray(v,float),1).tolist() for k,v in L.items() if np.ndim(v)==1 and k in('free','hard','free_deg','hard_deg')},list(L)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(run,[0.,3.25,-30.0]):print(r,flush=True)
