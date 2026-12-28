"""dg-017, memo 167b: gap between her hanging arm and her chest skin, mm, for the joint 0/10/17/25 mm further in and the arm 0 to 13.6 deg out from vertical. Rigid skin, sculpt mesh; near the armpit the sculpt has a web that would fold, so gaps are pessimistic. Run from the repo root."""
import re,numpy as np
src=open('docs/memos/memo154-assets/positions.py').read(); exec(src[:src.index('th=np.radians')])
S=np.array([15.5,1349.3,192.5]);E=np.array([25.45,1145.56,345.8]);Wr=np.array([200.9,1007.9,478.4]);u=(E-S)/np.linalg.norm(E-S)
a=np.degrees(np.arctan2(u[2],-u[1]));print('arm out',a.round(1))
# arm skin points from 60 mm below the joint to the elbow; swing about the joint in the frontal plane to hang
r=W[(W[:,2]>120)]; t=(r-S)@u; rad=np.linalg.norm((r-S)-np.outer(t,u),axis=1); arm=r[(t>90)&(t<255)&(rad<70)]
torso=W[(abs(W[:,2])<200)&(W[:,1]>1080)&(W[:,1]<1290)]
torso=torso[((torso-S)@u<0)|(np.linalg.norm((torso-S)-np.outer((torso-S)@u,u),axis=1)>75)]
def gap(din,down):
    A=np.radians(a-down); R=np.array([[1,0,0],[0,np.cos(A),-np.sin(A)],[0,np.sin(A),np.cos(A)]])
    v=R@u
    if abs(np.degrees(np.arctan2(v[2],-v[1]))-down)>1: R=R.T
    P=(arm-S)@R.T+S-[0,0,din]; g=[]
    for y in range(1095,1260,15):
        for x in range(-40,60,15):
            p=P[(abs(P[:,1]-y)<10)&(abs(P[:,0]-x)<12)]; q=torso[(abs(torso[:,1]-y)<10)&(abs(torso[:,0]-x)<12)&(torso[:,2]>0)]
            if len(p) and len(q): g.append((p[:,2].min()-q[:,2].max(),y))
    return np.round(min(g),0),len(g)
for din in (0,10,17,25):
    print(din,{d:gap(din,d) for d in (0,5,8,10,13.6)})
