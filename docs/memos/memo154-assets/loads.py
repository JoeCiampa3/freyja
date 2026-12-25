# Scratch check for memo 154, kept for the record: spine loads with the shoulder moved (writes and removes two copies of the model). Run from the repo root.
import sys,re,json,time,numpy as np
from pathlib import Path
sys.path[:0]=['sim/scripts','tools','analysis']
import mujoco, spine_loads as S
th=np.radians(3.81936); s,k=np.sin(th),np.cos(th)
d=np.array([15.52-49.241,1349.26-1434.053]); o=np.array([d[0]*k-d[1]*s, d[0]*s+d[1]*k]); print('sh_off in thorax frame now 13.82,-77.63 ->',o)
src=Path('sim/models/freyja.xml').read_text()
def var(x,z,out):
    n=0
    def r(m):
        return m.group(1)+f'{x/1000:.9f} {m.group(3)} {z/1000:.9f}"'
    t,n=re.subn(r'(<body name="upper_arm_(?:right|left)" pos=")(\S+) (\S+) (\S+)"',lambda m:m.group(1)+f'{x/1000:.9f} {m.group(3)} {z/1000:.9f}"',src); assert n==2,n
    Path(out).write_text(t)
base=Path('sim/models/freyja.xml'); p2=Path('sim/models/_tmp_sjc.xml'); p3=Path('sim/models/_tmp_sjc_z.xml')
var(o[0],o[1],p2); var(o[0],-77.626,p3)
import copy
def rows(p):
    a=S._articulators(p); hang=a['hang']; m=hang.m if hasattr(hang,'m') else hang.model
    out={}
    st=S.static_cases(a)
    return a,st
try:
    for name,p in(('base',base),('shoulder moved',p2),('moved x only',p3)):
        t=time.time(); m=mujoco.MjModel.from_xml_path(str(p)); da=mujoco.MjData(m); mujoco.mj_forward(m,da)
        j=lambda n:da.xanchor[mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_JOINT,n)]
        print(name,'CoM rel hip x mm',round(1e3*(da.subtree_com[0]-j('hip_fe_right'))[0],2),'mass',m.body_subtreemass[0])
        doc=S.articulation(p) if p==base else None
        a=S._articulators(p); st=S.static_cases(a); mv=[S.move_rows(a[sp['arms']],mm,sp) for mm in S.MOVES for sp in S.SPEEDS] if hasattr(S,'MOVES') and hasattr(S,'SPEEDS') else None
        print(json.dumps(S.summarise_static(st))[:1500]); 
        if mv: print(json.dumps(S.summarise_moves(mv))[:1500])
        print(round(time.time()-t,1),'s')
finally:
    p2.unlink();p3.unlink()
