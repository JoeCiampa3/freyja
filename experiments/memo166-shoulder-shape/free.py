"""Memo 166b: does the arm turn freely past the parts fixed in the chest, over every direction the arm needs? Hard parts, then the soft arm round them."""
import json

import numpy as np

from mech import A2, AX, HERE, U, ring, robot_fast
from load import load
from motion import direction
d=load(); s=d["room"].s; b=json.load(open(HERE / 'data/slim-0-25-0-1.json')); c1,c2=np.array(b['pitch_axis_mm']),np.array(b['roll_axis_mm']); S=b['fixed']+b['carried']
D=np.vstack([[0,0,-1.],d["D"]]); q=AX.q_of(D); t=np.arange(0,121,3.); rad=np.where(t<45,12.,22.); G=[];F=[]
def pts(lo,hi,r):
    a,bb=A2,np.cross(U,A2); k=ring(r,(hi-lo)/2,4.); return c1+k[:,:1]*a+k[:,1:2]*bb+(k[:,2:]+(lo+hi)/2)*U
P=np.vstack([pts(*x) for x in b['fixed']])
for i,dd in enumerate(D):
    R1,R=AX.Rp(q[0][i]),AX.R(q[0][i],q[1][i]); top=robot_fast(R1,R,c1,c2); X=top-c1+t[:,None]*dd; ax=X@U; rr=np.linalg.norm(X-ax[:,None]*U,axis=1)
    G.append(min((np.hypot(np.maximum(0,rr-r),np.maximum(0,np.maximum(lo-ax,ax-hi)))-rad).min() for lo,hi,r in S))
    F.append(s.sd_arm((P-top)@R+s.sjc).max())
G=np.array(G);F=np.array(F); print(len(D),'gap arm hard parts to fixed parts: hanging',G[0].round(1),'min',G.min().round(1),D[G.argmin()].round(2),'neg share',(G<0).mean())
print('wheel into the arm flesh from the skin: hanging',F[0].round(1),'max',F.max().round(1),D[F.argmax()].round(2),'share>0',(F>0).mean().round(2),'share>5',(F>5).mean().round(2))
for n,(e,p) in {'walk back':(20,-100),'walk fwd':(25,80),'table':(45,70),'face':(60,70),'reach':(90,80),'side':(90,10),'overhead':(150,45)}.items():
    dd=direction(e,p); qq=AX.q_of(dd); R1,R=AX.Rp(float(qq[0][0])),AX.R(float(qq[0][0]),float(qq[1][0])); top=robot_fast(R1,R,c1,c2); print(n,s.sd_arm((P-top)@R+s.sjc).max().round(1))
